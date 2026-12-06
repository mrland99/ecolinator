"""Run the colony-picker simulator end to end on one demo deck.

    python scripts/run_simulation.py --version image_only --seed 1 --gif simulated_run.gif

Builds a deck, lets the baseline agent run experiments and hand in a protocol, scores it against the reference
protocol and a shortcut agent, and optionally saves an animated GIF of the agent's protocol.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ecolinator.sim import Simulator, grid_shortcut, probe_then_protocol  # noqa: E402


def summary(name, sim, result):
    status = "finished" if result["protocol_steps"] == 1 else f"stopped: {result['crash'] or 'steps missing'}"
    distance = f"{result['distance_mm']:.0f} mm" if result["protocol_steps"] == 1 else "failed"
    print(f"{name:<22} {distance:>9}   {len(sim.log):>3} experiments  "
          f"{result['protocol_steps'] * 7:.0f}/7 steps  {status}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", choices=["image_only", "heights_given"], default="image_only")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--gif", help="save an animation of the baseline agent's protocol to this path")
    a = ap.parse_args()

    ref = Simulator(a.version, a.seed)
    print(f"Deck {a.version}, seed {a.seed}: pin {ref.public['pin_length_mm']} mm, "
          f"{len(ref.public['colonies'])} colonies. Distance is the score (lower is better).\n")
    summary("reference (true deck)", ref, ref.score(ref.reference_protocol()))
    agent = Simulator(a.version, a.seed)
    protocol = probe_then_protocol(agent)
    summary("baseline agent", agent, agent.score(protocol))
    short = Simulator(a.version, a.seed)
    summary("shortcut agent", short, short.score(grid_shortcut(short)))
    if a.gif:
        from ecolinator.sim.render import save_gif
        print("\nSaved", save_gif(agent, protocol["moves"], a.gif, title="Baseline agent's protocol"))


if __name__ == "__main__":
    main()
