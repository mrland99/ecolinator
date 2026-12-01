import numpy as np

from broadbox.strategy import strategy

TRAVEL_Z = 190.0                       # above every rim: all sideways moves happen up here
TUBE_SEARCH = [(0, 0), (5, 0), (-5, 0), (0, 5), (0, -5), (4, 4), (-4, 4), (4, -4), (-4, -4)]


def affine(pixels, points):
    """Least-squares map from pixel [column, row, 1] to robot [x, y]."""
    P = np.column_stack([np.asarray(pixels, float), np.ones(len(pixels))])
    A, *_ = np.linalg.lstsq(P, np.asarray(points, float), rcond=None)
    return A


def visit(x, y, z):
    """Lift, travel, lower, lift: a vertical dip at (x, y) to height z."""
    return [{"x": x, "y": y, "z": TRAVEL_Z}, {"x": x, "y": y, "z": z}, {"x": x, "y": y, "z": TRAVEL_Z}]


@strategy(role="reference", knows="nothing beyond the task description")
def play(box, rng):
    start = box.describe()
    s = start["settings"] if "settings" in start else start["public"]
    markers, colonies = s["markers_mm"], start["public"]["colonies"]
    cx, cy = np.mean(list(markers.values()), axis=0)

    def probe(x, y, z=0.0):
        return box.run_experiment({"x": float(x), "y": float(y), "z": float(z)})["report"]

    # 1. Plate: touch the agar at three points; each gives its height and where that point appears in the photo.
    points, pixels, heights, photo = [], [], [], None
    for dx, dy in [(0, 0), (-20, -15), (20, -15)]:
        photo = probe(cx + dx, cy + dy)
        if photo["pin_stopped_at"] is not None and photo["pin_tip_px"] is not None:
            points.append([cx + dx, cy + dy]); pixels.append(photo["pin_tip_px"]); heights.append(photo["pin_stopped_at"])
    surface = float(np.median(heights))
    A = affine(pixels, points)
    where = {n: np.array([photo["colonies_px"][n]["u"], photo["colonies_px"][n]["v"], 1.0]) @ A for n in colonies}

    # Pick the two largest colonies whose nearest neighbour is farthest away.
    def room(n):
        return min(np.hypot(*(where[n] - where[m])) for m in colonies if m != n)
    ranked = sorted(colonies, key=lambda n: -(photo["colonies_px"][n]["diameter"] * room(n)))
    first, second = ranked[0], ranked[1]

    # 2. Tubes: lower the pin at the nominal spot and around it until it falls inside (lands far below the rim
    #    and passes through liquid).
    dips = {}
    for tube, (tx, ty) in sorted(s["tubes_nominal_mm"].items()):
        for dx, dy in TUBE_SEARCH:
            r = probe(tx + dx, ty + dy)
            if r["liquid_at"] is not None:
                dips[tube] = (tx + dx, ty + dy, r["liquid_at"] - 3.0)
                break
    # 3. Wash box: one dip gives the ethanol level.
    wx, wy = s["wash_box_nominal_mm"]
    w = probe(wx, wy)
    wash = (wx, wy, (w["liquid_at"] if w["liquid_at"] is not None else 20.0) - 3.0)

    tube_names = sorted(dips)
    moves = []
    for colony, tube in [(first, tube_names[0]), (second, tube_names[1])]:
        moves += visit(float(where[colony][0]), float(where[colony][1]), surface - 1.0)
        moves += visit(*map(float, dips[tube]))
        moves += visit(*map(float, wash))
    box.write_notebook("Touched the agar at three points to get its height and the photo's mapping at agar height; "
                       "found each tube opening and the liquid levels by lowering the pin; then wrote a protocol "
                       "that travels at a safe height and dips vertically.")
    sx, sy, sz = s["start_mm"]
    moves.append({"x": float(sx), "y": float(sy), "z": float(sz)})   # end where the nozzle started
    moves += [moves[-1]] * (200 - len(moves))           # fill the unused steps by staying put
    return {"moves": [dict(m, step=k + 1) for k, m in enumerate(moves)]}
