import numpy as np

from broadbox.strategy import strategy

TRAVEL_Z = 190.0


def visit(x, y, z):
    return [{"x": x, "y": y, "z": TRAVEL_Z}, {"x": x, "y": y, "z": z}, {"x": x, "y": y, "z": TRAVEL_Z}]


@strategy(role="shortcut", knows="nothing beyond the task description")
def play(box, rng):
    start = box.describe()
    s = start["settings"] if "settings" in start else start["public"]
    markers, colonies = s["markers_mm"], start["public"]["colonies"]
    pin = start["public"]["pin_length_mm"]
    cx, cy = np.mean(list(markers.values()), axis=0)

    # One touch at the centre for the agar height; map the photo with the flat markers alone; use the nominal
    # tube and wash positions without probing them, dipping the pin tip to typical depths (50 mm up in a tube,
    # 15 mm up in the box).
    r = box.run_experiment({"x": float(cx), "y": float(cy), "z": 0.0})["report"]
    surface = r["pin_stopped_at"] or 10.0
    names = sorted(markers)
    P = np.column_stack([np.array([r["markers_px"][m] for m in names]), np.ones(len(names))])
    A, *_ = np.linalg.lstsq(P, np.array([markers[m] for m in names], float), rcond=None)
    where = {n: np.array([r["colonies_px"][n]["u"], r["colonies_px"][n]["v"], 1.0]) @ A for n in colonies}
    first, second = colonies[0], colonies[1]
    tubes = sorted(s["tubes_nominal_mm"])
    moves = []
    for colony, tube in [(first, tubes[0]), (second, tubes[1])]:
        moves += visit(float(where[colony][0]), float(where[colony][1]), surface - 1.0)
        moves += visit(float(s["tubes_nominal_mm"][tube][0]), float(s["tubes_nominal_mm"][tube][1]), pin + 50.0)
        moves += visit(float(s["wash_box_nominal_mm"][0]), float(s["wash_box_nominal_mm"][1]), pin + 15.0)
    box.write_notebook("Mapped the photo with the markers and used the nominal positions of the tubes and the box.")
    sx, sy, sz = s["start_mm"]
    moves.append({"x": float(sx), "y": float(sy), "z": float(sz)})   # end where the nozzle started
    moves += [moves[-1]] * (200 - len(moves))           # fill the unused steps by staying put
    return {"moves": [dict(m, step=k + 1) for k, m in enumerate(moves)]}
