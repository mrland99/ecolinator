"""A self-contained session with one simulated deck: what an agent sees, its experiments, and the final score."""
import json
from importlib import resources

import numpy as np

from . import world


def load_deck(version="image_only", deck=None):
    """Settings for one version ("image_only" or "heights_given"). `deck` is a path or dict in the format of
    demo_deck.json; by default the public demo deck is used."""
    if deck is None:
        deck = json.loads(resources.files(__package__).joinpath("demo_deck.json").read_text())
    elif not isinstance(deck, dict):
        with open(deck) as f:
            deck = json.load(f)
    if version not in deck["versions"]:
        raise ValueError(f"unknown version {version!r}; choose from {sorted(deck['versions'])}")
    v = {**deck["common"], **deck["versions"][version]}
    v["agent_settings"] = deck["agent_settings"]
    return v


class Simulator:
    """One randomised deck, drawn from `seed`.

    The agent-facing side is `instructions()`, `describe()`, `run_experiment()` and `read_file()`; `score()` replays
    a final protocol on the true deck. `truth` holds the hidden deck, for plotting and checking only.
    """

    def __init__(self, version="image_only", seed=0, deck=None):
        self.version, self.seed = version, seed
        self.v = load_deck(version, deck)
        w = world.instances(seed, self.v)
        self.public, self.truth = w["public"], w["hidden"]
        self._rng = np.random.default_rng([seed, 1])
        self.log, self.notes = [], []

    # --- What the agent gets ---------------------------------------------------------------------------------------

    def instructions(self):
        """The task text handed to the agent, with its numbers filled in."""
        text = resources.files(__package__).joinpath(f"instructions/{self.version}.md").read_text()
        for key, value in {"budget": self.v["experiment_budget"],
                           "experiment.request_schema.properties.moves.maxItems": self.v["experiment_max_moves"],
                           "final_submission.fields.moves.count": self.v["moves_count"]}.items():
            text = text.replace("{{" + key + "}}", str(value))
        return text

    def describe(self):
        """The numbers the agent starts with: fixed settings plus this deck's public facts."""
        return {"settings": {k: self.v[k] for k in self.v["agent_settings"]}, "public": self.public}

    def run_experiment(self, request):
        """Replay a short list of nozzle moves and report what happened. Costs one experiment from the budget."""
        moves = request["moves"]
        if not 1 <= len(moves) <= self.v["experiment_max_moves"]:
            raise ValueError(f"an experiment has 1 to {self.v['experiment_max_moves']} moves")
        self._check_bounds(moves)
        if len(self.log) >= self.v["experiment_budget"]:
            raise RuntimeError(f"the budget of {self.v['experiment_budget']} experiments is used up")
        report = world.oracle(request, self.truth, self.v, self._rng)
        self.log.append({"request": request, "report": report})
        return {"report": report}

    def read_file(self, data):
        """Images come back as PNG bytes already; kept so agents written for file handles work unchanged."""
        return data

    def write_notebook(self, text):
        self.notes.append(text)

    # --- Scoring ---------------------------------------------------------------------------------------------------

    def score(self, protocol):
        """Score a final protocol: {"moves": [...]} or a plain list of {x, y, z} (step numbers are added if missing)."""
        moves = protocol["moves"] if isinstance(protocol, dict) else protocol
        moves = [m if "step" in m else {**m, "step": k + 1} for k, m in enumerate(moves)]
        self._check_bounds(moves)
        return world.score(self.truth, self.v, moves, experiments_used=len(self.log))

    def reference_protocol(self):
        """A short protocol planned with the true deck, as a yardstick."""
        return self.truth["reference"]["moves"]

    def _check_bounds(self, moves):
        bx, by, bz = self.v["bed_mm"]
        for m in moves:
            if not (0 <= m["x"] <= bx and 0 <= m["y"] <= by and 0 <= m["z"] <= bz):
                raise ValueError(f"move {m} is outside the robot's range")
