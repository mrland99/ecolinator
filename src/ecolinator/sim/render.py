"""Plots of the true deck and a protocol's path: a top view and a front (side) view, plus an animated GIF."""
import io

import numpy as np

from . import world

STEPS = ["pick a colony", "dip in T1", "rinse", "pick another colony", "dip in T2", "rinse", "return"]


def tip_path(sim, moves):
    """Pin-tip positions along the protocol, starting from the start position, in protocol order."""
    pin = sim.truth["pin"]
    pts = [np.array(sim.v["start_mm"], float)]
    for m in sorted(moves, key=lambda m: m.get("step", 0)):
        p = np.array([m["x"], m["y"], m["z"]], float)
        if np.linalg.norm(p - pts[-1]) > 1e-6:
            pts.append(p)
    return np.array(pts) - [0, 0, pin]


def draw_deck(sim, moves=None, upto=None, title=None):
    """A matplotlib figure of the true deck; with `moves`, the pin-tip path (up to point `upto`)."""
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle, Rectangle

    h, v = sim.truth, sim.v
    fig, (top, side) = plt.subplots(1, 2, figsize=(11, 4.4))
    top.set_facecolor("#3e483e")
    for gx in v["grid_x_mm"]:
        top.axvline(gx, color="#cdd2c3", lw=0.6, ls="--")
    for gy in v["grid_y_mm"]:
        top.axhline(gy, color="#cdd2c3", lw=0.6, ls="--")
    rx0, ry0, rx1, ry1 = v["rack"]
    top.add_patch(Rectangle((rx0, ry0), rx1 - rx0, ry1 - ry0, color="#969696"))
    for name, t in sorted(h["tubes"].items()):
        top.add_patch(Circle(t["xy"], v["tube_outer_radius_mm"], color="#1e5ac8"))
        top.add_patch(Circle(t["xy"], v["tube_inner_radius_mm"], color="#96c8ff"))
        top.text(*t["xy"], name, ha="center", va="center", fontsize=8)
    w, (hx, hy) = h["wash"], v["wash_half_size_mm"]
    top.add_patch(Rectangle((w["xy"][0] - hx, w["xy"][1] - hy), 2 * hx, 2 * hy, color="#78dcd2", ec="#00786e", lw=2))
    top.text(*w["xy"], "ethanol", ha="center", va="center", fontsize=8)
    top.add_patch(Circle(h["dish"], v["dish_radius_mm"] + v["dish_wall_mm"], color="#c8aa5a"))
    top.add_patch(Circle(h["dish"], v["dish_radius_mm"], color="#f5e196"))
    for c in h["colonies"].values():
        top.add_patch(Circle((c["x"], c["y"]), max(c["r"], 1.2), color="#e66e50"))
    top.set(xlim=(0, 250), ylim=(0, 210), aspect="equal", title="Top view (mm)")

    side.add_patch(Rectangle((rx0, 0), rx1 - rx0, v["rack_top_mm"], color="#cfd4dc", ec="#8a8f99"))
    for name, t in sorted(h["tubes"].items()):
        ro, ri = v["tube_outer_radius_mm"], v["tube_inner_radius_mm"]
        side.add_patch(Rectangle((t["xy"][0] - ri, max(t["bottom"], 0)), 2 * ri, t["liquid"] - max(t["bottom"], 0),
                                 color="#96c8ff"))
        side.add_patch(Rectangle((t["xy"][0] - ro, max(t["bottom"], 0)), 2 * ro, t["rim"] - max(t["bottom"], 0),
                                 fill=False, ec="#1e5ac8", lw=1.5))
        side.text(t["xy"][0], t["rim"] + 3, name, ha="center", fontsize=8)
    side.add_patch(Rectangle((w["xy"][0] - hx, 0), 2 * hx, w["liquid"], color="#78dcd2"))
    side.add_patch(Rectangle((w["xy"][0] - hx, 0), 2 * hx, w["rim"], fill=False, ec="#00786e", lw=1.5))
    r_out = v["dish_radius_mm"] + v["dish_wall_mm"]
    side.add_patch(Rectangle((h["dish"][0] - r_out, 0), 2 * r_out, h["dish_rim"], fill=False, ec="#a08850"))
    side.add_patch(Rectangle((h["dish"][0] - v["dish_radius_mm"], 0), 2 * v["dish_radius_mm"], h["surface"],
                             color="#f5e196"))
    side.axhline(0, color="#5a5a5a", lw=2)
    side.set(xlim=(0, 250), ylim=(-2, 200), title="Front view: heights (mm)")

    if moves is not None:
        path = tip_path(sim, moves)
        k = len(path) - 1 if upto is None else upto
        p = path[: k + 1]
        top.plot(p[:, 0], p[:, 1], color="#ff8c00", lw=1.2)
        side.plot(p[:, 0], p[:, 2], color="#ff8c00", lw=1.2)
        x, y, z = p[-1]
        top.plot(x, y, "o", color="#dc0000", ms=6)
        side.plot([x, x], [z, z + sim.truth["pin"]], color="#3c3c3c", lw=2)
        side.add_patch(Rectangle((x - 5, z + sim.truth["pin"]), 10, 8, color="#ff8c00"))
        side.plot(x, z, "o", color="#dc0000", ms=4)
    if title:
        fig.suptitle(title)
    fig.tight_layout()
    return fig


def save_gif(sim, moves, path, title="Simulated protocol", ms=250):
    """Animate the pin moving through a protocol, one frame per move."""
    import matplotlib.pyplot as plt
    from PIL import Image

    frames = []
    for k in range(len(tip_path(sim, moves))):
        fig = draw_deck(sim, moves, upto=k, title=f"{title} (move {k} of {len(tip_path(sim, moves)) - 1})")
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=70)
        plt.close(fig)
        frames.append(Image.open(buf).convert("P", palette=Image.Palette.ADAPTIVE))
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=ms, loop=0)
    return path


def camera_images(report):
    """The PIL images in an experiment report (image_only version)."""
    from PIL import Image
    return [Image.open(io.BytesIO(report[k])) for k in ("top_image", "side_image") if k in report]


__all__ = ["STEPS", "tip_path", "draw_deck", "save_gif", "camera_images", "world"]
