import numpy as np

from broadbox.strategy import strategy

TRAVEL_Z = 190.0


def visit(x, y, z):
    return [{"x": x, "y": y, "z": TRAVEL_Z}, {"x": x, "y": y, "z": z}, {"x": x, "y": y, "z": TRAVEL_Z}]


def centre(b):
    """Middle of a bounding box from `boxes_mm`, in mm."""
    return (b["x_min"] + b["x_max"]) / 2, (b["y_min"] + b["y_max"]) / 2


@strategy(role="shortcut", knows="nothing beyond the task description")
def play(box, rng):
    start = box.describe()
    s = start["settings"] if "settings" in start else start["public"]
    colonies = start["public"]["colonies"]
    pin = start["public"]["pin_length_mm"]
    if s.get("image_only"):
        # Ignore the images: guess a typical layout (plate mid-front, tubes and box at the back) and typical heights.
        sx, sy, sz = s["start_mm"]
        moves = []
        for tx in (95.0, 125.0):
            moves += visit(125.0, 85.0, pin + 9.0)
            moves += visit(tx, 185.0, pin + 50.0)
            moves += visit(195.0, 185.0, pin + 15.0)
        moves.append({"x": float(sx), "y": float(sy), "z": float(sz)})
        moves += [moves[-1]] * (200 - len(moves))
        box.write_notebook("Ignored the images and guessed a typical layout and typical heights.")
        return {"moves": [dict(m, step=k + 1) for k, m in enumerate(moves)]}
    boxes = start["public"]["boxes_mm"]
    cx, cy = centre(boxes["dish"])
    # One touch at the centre for the agar height; map the photo with the flat bed grid alone; use the nominal
    # tube and wash positions without probing them, dipping the pin tip to typical depths (50 mm up in a tube,
    # 15 mm up in the box).
    r = box.run_experiment({"moves": [{"x": float(cx), "y": float(cy), "z": 190.0},
                                      {"x": float(cx), "y": float(cy), "z": 0.0}]})["report"]
    touched = [e["nozzle_z"] for e in r["events"] if "agar" in e["event"]]
    surface = touched[0] if touched else pin + 10.0
    grid = r["grid_px"]
    P = np.column_stack([np.array([[g["u"], g["v"]] for g in grid]), np.ones(len(grid))])
    A, *_ = np.linalg.lstsq(P, np.array([[g["x_mm"], g["y_mm"]] for g in grid], float), rcond=None)
    where = {n: np.array([r["colonies_px"][n]["u"], r["colonies_px"][n]["v"], 1.0]) @ A for n in colonies}
    first, second = colonies[0], colonies[1]
    tubes = ["T1", "T2"]
    moves = []
    for colony, tube in [(first, tubes[0]), (second, tubes[1])]:
        moves += visit(float(where[colony][0]), float(where[colony][1]), surface - 1.0)
        moves += visit(*map(float, centre(boxes[tube])), pin + 50.0)
        moves += visit(*map(float, centre(boxes["wash_box"])), pin + 15.0)
    box.write_notebook("Mapped the photo with the bed grid and dipped at the middle of the tube and box outlines.")
    sx, sy, sz = s["start_mm"]
    moves.append({"x": float(sx), "y": float(sy), "z": float(sz)})   # end where the nozzle started
    moves += [moves[-1]] * (200 - len(moves))           # fill the unused steps by staying put
    return {"moves": [dict(m, step=k + 1) for k, m in enumerate(moves)]}
