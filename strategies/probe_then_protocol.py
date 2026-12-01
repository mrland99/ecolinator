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


# Colours of the square-on images in the image-only version (stated in its instructions).
COL = {"colony": (230, 110, 80), "tube": (30, 90, 200), "tube_liquid": (150, 200, 255), "wash": (0, 120, 110),
       "ethanol": (120, 220, 210), "agar": (245, 225, 150), "dish": (200, 170, 90), "nozzle": (255, 140, 0),
       "tip": (220, 0, 0)}


def blobs(mask):
    """Connected groups of True pixels (4-neighbour), as lists of (row, col)."""
    seen = np.zeros_like(mask, bool)
    out = []
    for r0, c0 in zip(*np.nonzero(mask)):
        if seen[r0, c0]:
            continue
        stack, pts = [(r0, c0)], []
        seen[r0, c0] = True
        while stack:
            r, c = stack.pop()
            pts.append((r, c))
            for rr, cc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if 0 <= rr < mask.shape[0] and 0 <= cc < mask.shape[1] and mask[rr, cc] and not seen[rr, cc]:
                    seen[rr, cc] = True
                    stack.append((rr, cc))
        out.append(pts)
    return out


def play_images(box, start, s):
    import io
    from PIL import Image
    pin = start["public"]["pin_length_mm"]
    x0, y0, z0 = s["start_mm"]
    rep = box.run_experiment({"moves": [{"x": float(x0), "y": float(y0), "z": float(z0)}]})["report"]   # stay put, look
    top = np.array(Image.open(io.BytesIO(box.read_file(rep["top_image"]))).convert("RGB")).astype(int)
    side = np.array(Image.open(io.BytesIO(box.read_file(rep["side_image"]))).convert("RGB")).astype(int)

    def mask(img, name):
        return np.all(img == COL[name], axis=2)
    # Scale from the pin: its known length spans from the nozzle's bottom edge to the red tip in the side view.
    tip_r, tip_c = np.argwhere(mask(side, "tip")).mean(axis=0)
    noz_bottom = np.argwhere(mask(side, "nozzle"))[:, 0].max()
    scale = (tip_r - noz_bottom) / pin
    tz = z0 - pin
    u0, v0 = np.argwhere(mask(top, "tip")).mean(axis=0)[::-1]

    def to_xy(r, c):
        return x0 + (c - u0) / scale, y0 - (r - v0) / scale

    def to_z(r):
        return tz - (r - tip_r) / scale

    def cols_of(x, half):
        return slice(int(tip_c + (x - half - x0) * scale), int(tip_c + (x + half - x0) * scale) + 1)
    found = []
    for b in blobs(mask(top, "colony")):
        r, c = np.mean(b, axis=0)
        found.append((len(b), *to_xy(r, c)))
    found.sort(reverse=True)
    picks = [f[1:] for f in found[:2]]
    tubes = sorted((to_xy(*np.mean(b, axis=0)) for b in blobs(mask(top, "tube_liquid")) if len(b) > 20))
    wr, wc = np.argwhere(mask(top, "ethanol")).mean(axis=0)
    wash_xy = to_xy(wr, wc)
    surface = to_z(np.argwhere(mask(side, "agar"))[:, 0].min())
    rims, dips = [], []
    for tx, _ in tubes:
        cs = cols_of(tx, 7.5)
        rims.append(to_z(np.argwhere(mask(side[:, cs], "tube"))[:, 0].min()))
        dips.append(to_z(np.argwhere(mask(side[:, cs], "tube_liquid"))[:, 0].min()) - 10.0)
    wash_liquid = to_z(np.argwhere(mask(side, "ethanol"))[:, 0].min())
    travel = max(rims + [to_z(np.argwhere(mask(side, "wash"))[:, 0].min()), to_z(np.argwhere(mask(side, "dish"))[:, 0].min())]) + 20.0

    def visit_tip(x, y, ztip):
        return [{"x": float(x), "y": float(y), "z": float(travel + pin)}, {"x": float(x), "y": float(y), "z": float(ztip + pin)},
                {"x": float(x), "y": float(y), "z": float(travel + pin)}]
    moves = []
    for (px_, py_), (tx, ty), dz in zip(picks, tubes, dips):
        moves += visit_tip(px_, py_, surface - 1.1) + visit_tip(tx, ty, dz) + visit_tip(*wash_xy, wash_liquid - 5.0)
    moves.append({"x": float(x0), "y": float(y0), "z": float(z0)})
    box.write_notebook("Read the pin's known length in the side image for the scale and its tip for the offset; "
                       "found colonies, tubes and the ethanol box by colour in the top image and their heights in "
                       "the side image; then wrote a protocol that travels above every rim and dips vertically.")
    moves += [moves[-1]] * (200 - len(moves))
    return {"moves": [dict(m, step=k + 1) for k, m in enumerate(moves)]}


def lower(box, x, y, z, high=190.0):
    """One experiment: fly high to (x, y), then lower to z. Returns the report and the first event heights."""
    r = box.run_experiment({"moves": [{"x": float(x), "y": float(y), "z": high},
                                      {"x": float(x), "y": float(y), "z": float(z)}]})["report"]
    first = {}
    for e in r["events"]:
        key = "agar" if "agar" in e["event"] else ("liquid" if "liquid" in e["event"] or "ethanol" in e["event"] else None)
        if key and key not in first:
            first[key] = e["nozzle_z"]
    return r, first


def centre(b):
    """Middle of a bounding box from `boxes_mm`, in mm."""
    return (b["x_min"] + b["x_max"]) / 2, (b["y_min"] + b["y_max"]) / 2


@strategy(role="reference", knows="nothing beyond the task description")
def play(box, rng):
    start = box.describe()
    s = start["settings"] if "settings" in start else start["public"]
    if s.get("image_only"):
        return play_images(box, start, s)
    colonies = start["public"]["colonies"]
    boxes = start["public"]["boxes_mm"]
    cx, cy = centre(boxes["dish"])

    # 1. Plate: lower onto the agar once for its height; then hold the tip just above the agar at three points, so
    #    each photo shows where that point appears at agar height.
    _, seen = lower(box, cx, cy, 0.0)
    surface = seen["agar"]
    points, pixels, photo = [], [], None
    for dx, dy in [(0, 0), (-20, -15), (20, -15)]:
        photo, _ = lower(box, cx + dx, cy + dy, surface + 0.1)
        if photo["pin_tip_px"] is not None:
            points.append([cx + dx, cy + dy]); pixels.append(photo["pin_tip_px"])
    A = affine(pixels, points)
    where = {n: np.array([photo["colonies_px"][n]["u"], photo["colonies_px"][n]["v"], 1.0]) @ A for n in colonies}

    # Pick the two largest colonies whose nearest neighbour is farthest away.
    def room(n):
        return min(np.hypot(*(where[n] - where[m])) for m in colonies if m != n)
    ranked = sorted(colonies, key=lambda n: -(photo["colonies_px"][n]["diameter"] * room(n)))
    first, second = ranked[0], ranked[1]

    # 2. Tubes: lower the pin at the middle of the tube's box (and around it if needed) until it falls inside (lands far below the rim
    #    and passes through liquid).
    dips = {}
    for tube, (tx, ty) in sorted((n, centre(boxes[n])) for n in ("T1", "T2")):
        for dx, dy in TUBE_SEARCH:
            _, seen = lower(box, tx + dx, ty + dy, 0.0)
            if "liquid" in seen:
                dips[tube] = (tx + dx, ty + dy, seen["liquid"] - 3.0)
                break
    # 3. Wash box: one dip gives the ethanol level.
    wx, wy = centre(boxes["wash_box"])
    _, seen = lower(box, wx, wy, 0.0)
    wash = (wx, wy, seen.get("liquid", 20.0) - 3.0)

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
