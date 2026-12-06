# Ecolinator: a 3D printer that picks bacterial colonies

Ecolinator turns a stock Prusa i3 MK3S into a bacterial colony picker. A steel pin hangs below the nozzle. It touches
a colony on an agar plate, inoculates a culture tube, rinses in ethanol, then repeats for a second colony.
Dedicated colony-picking robots are expensive, while a 3D printer costs a few hundred dollars and already moves with
sub-millimetre precision.

The repo has two parts:

1. **Hardware control**: a safe-motion driver for the printer (`src/ecolinator/printer.py`).
2. **A simulator** (`src/ecolinator/sim/`, demo in [`demo.ipynb`](demo.ipynb)): a virtual copy of the deck where an AI agent has to work out where
   everything is from pictures and a few test moves. It then hands in a crash-free picking protocol.

| The real printer (4x speed) | The simulated protocol |
|:---:|:---:|
| <img src="src/media/printer_run.gif" width="240" alt="Prusa printer dipping a pin into culture tubes"> | <img src="src/media/simulated_run.gif" width="520" alt="Simulated top and side view of a successful picking protocol"> |

Built at the BroadBox science-sandbox hackathon (December 2026).

## Hardware: making a printer safe around labware

Tubes, plates and an ethanol box sit on the bed, so one careless move means a broken tube or a bent pin.
Every motion command goes through a single module, `src/ecolinator/printer.py`, and it enforces a few rules:

- **Lift, travel, lower.** Every XY move first rises to a safe travel height, crosses at that height, and only then
  descends vertically.
- **Bounds-check every target** against the machine limits before it is sent.
- **No absolute moves until homed.** Before homing, only relative moves upward are allowed.
- **Never heat or extrude.** Heater targets are forced to zero and extruder moves are refused.
- **One serial connection per session.** Opening the port reboots the printer's board and loses homing, so the
  driver keeps a single connection open.

## Simulator: can an AI agent learn to drive the robot?

`src/ecolinator/sim/` is a simulated copy of the deck. An AI agent has to work out where everything is from a few
experiments, then hand in a picking protocol. Each deck is randomised from a seed: the dish, colonies, tubes and
ethanol box sit a little differently, and the heights, camera and pin length all change. The agent has to:

1. Run up to 20 experiments. Each one is a list of nozzle moves that is replayed until it finishes or the pin hits
   something. Back come pictures of the deck (or camera pixel positions), the height where the pin stopped, and any
   liquid its tip is in.
2. Turn those observations into millimetre coordinates for each colony, tube opening and the ethanol bath.
3. Hand in one protocol: pick a colony, dip it into tube 1, rinse, pick a different colony, dip it into tube 2,
   rinse, and return to the start.

The main score is the distance the nozzle travels, and only protocols that finish without a crash count. Touching a
tube, the dish, the rack or the bed, going more than 2 mm into the agar, or dragging sideways through it all count as
crashes.

There are two versions:

- **`image_only`**: the agent gets only the bed grid and the pin length in millimetres. Everything else has to come
  from two pictures that share an unknown scale and offset.
- **`heights_given`**: the labware positions and heights are given, but colonies appear only as camera pixels. The
  camera's height and position are hidden, so mapping the photo with the flat bed grid alone lands picks off their
  colonies.

<img src="src/media/agent_inputs.png" width="900" alt="What the agent is given in each version: labware boxes and camera pixels (heights given), or top and side pictures (image only)">

**[`demo.ipynb`](demo.ipynb)** walks through one deck: the true layout, the exact text and numbers the agent is
given, an experiment with its camera pictures, a baseline agent's protocol, and how it scores against a protocol
planned with the true deck. The baseline agent finishes 14 of 20 image-only demo decks and 20 of 20 heights-given
ones.

The decks in this repo come from public demo settings (`src/ecolinator/sim/demo_deck.json`). The settings used to
score agents at the hackathon are kept private, so the benchmark stays fair. The simulator began as a
[BroadBox](https://github.com/BroadSandbox/broadbox-starter) science sandbox, and the git history keeps that
version.

### Results from frontier AI agents

Overnight at the hackathon, AI agents from several model families (Claude, GPT, Gemini, DeepSeek and others)
ran both versions on the hidden decks, each with a budget of 20 experiments. Each row below is one run. Each cell is
one experiment, shaded by how many of the 7 protocol steps it reached, and a cross marks a crash. The right column is
the distance of the protocol handed in. Of 31 runs, 25 handed in a protocol, and all 25 finished every step without a
crash. The shortest travelled 967 mm, against 1,475 mm for our first reference protocol.

<img src="src/media/overnight_runs.png" width="900" alt="Grid of experiments per AI agent run in both versions, with the distance each protocol travelled">

On day two the team extended it with a nozzle-mounted camera, a step verifier and scored AI-agent trials, mostly
built by Talha, on [this branch](https://github.com/mrland99/broadbox-starter/tree/talha/nozzle-camera).

## A real run

This follows one run on the real printer, from photos to cultured tubes.

**1. Real-world input.** The agent is given photos of the deck: the agar plate, the two culture tubes in their
printed holders, and the ethanol wash.

<img src="src/media/real_deck.jpg" width="720" alt="Photos of the printer deck with an agar plate, two culture tubes and an ethanol box">

**2. Agent analysis.** The agent picks colonies to target and corrects for the camera angle so that distances in the
photo map to true distances on the bed.

<img src="src/media/tubes_and_colony.png" width="720" alt="Camera views of the culture tubes and the agar plate with selected colonies">

**3. Extra calibration.** Colony picking needed one more step. The pin pokes three dimples into the agar, and their
pixel and millimetre positions fix the mapping from camera pixels to a pick target.

<img src="src/media/dimple_calibration.png" width="640" alt="Three dimples poked into agar map pixels to millimetres">

**4. The agent in action,** in the GIF at the top (real footage, sped up 4x). The pin picks a colony, dips it into
a tube, rinses in ethanol, and repeats for the second tube.

**5. Success.** We cultured the tubes overnight and then centrifuged them. The bacterial pellets show the picked
colonies grew.

<img src="src/media/cultured_tubes.jpg" width="560" alt="Culture tubes after overnight growth and centrifuging">

## Repo layout

```
demo.ipynb                      walkthrough of the simulator
src/ecolinator/printer.py       safe-motion printer driver (standard library only)
src/ecolinator/sim/world.py     deck generator, physics, cameras and scoring
src/ecolinator/sim/simulator.py one deck as a session: agent inputs, experiments, score
src/ecolinator/sim/baselines.py baseline agents
src/ecolinator/sim/render.py    deck plots and GIFs
src/scripts/                    command-line entry points
src/media/                      README figures and GIFs
CLAUDE.md                       motion-safety rules for AI coding agents working on the printer
```

## Quick start

```bash
pip install -e ".[notebook]"
jupyter notebook demo.ipynb
```

Or run one deck from the command line, and save the baseline agent's protocol as a GIF:

```bash
python src/scripts/run_simulation.py --version image_only --seed 1 --gif run.gif
```

To drive the real printer, run `python src/scripts/home_and_park.py`. It waits for you to clear the LCD prompt, homes on
an empty bed with the pin off, and parks high.

## Credits

By Max Land, Meril Takizawa and Talha Rehman. Thanks to the BroadBox hackathon organisers for the sandbox
framework it started in.

## License

MIT. See [LICENSE](LICENSE).
