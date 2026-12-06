# Ecolinator: a 3D printer that picks bacterial colonies

Ecolinator turns a stock Prusa i3 MK3S into a bacterial colony picker. A steel pin hangs below the nozzle. It touches
a colony on an agar plate, inoculates a culture tube, rinses in ethanol, then repeats for a second colony.
Dedicated colony-picking robots are expensive, while a 3D printer costs a few hundred dollars and already moves with
sub-millimetre precision.

The repo has two parts:

1. **Hardware control**: a safe-motion driver for the printer (`ecolinator/printer.py`).
2. **A simulation sandbox** (`sandbox/`): a virtual copy of the deck where an AI agent has to work out where
   everything is from pictures and a few test moves. It then hands in a crash-free picking protocol.

| The real printer | The simulated protocol |
|:---:|:---:|
| <img src="docs/media/printer_run.gif" width="240" alt="Prusa printer dipping a pin into culture tubes"> | <img src="docs/media/simulated_run.gif" width="520" alt="Simulated top and side view of a successful picking protocol"> |

Built at the BroadBox science-sandbox hackathon (December 2026).

## Hardware: making a printer safe around labware

Tubes, plates and an ethanol box sit on the bed, so one careless move means a broken tube or a bent pin.
Every motion command goes through a single module, `ecolinator/printer.py`, and it enforces a few rules:

- **Lift, travel, lower.** Every XY move first rises to a safe travel height, crosses at that height, and only then
  descends vertically.
- **Bounds-check every target** against the machine limits before it is sent.
- **No absolute moves until homed.** Before homing, only relative moves upward are allowed.
- **Never heat or extrude.** Heater targets are forced to zero and extruder moves are refused.
- **One serial connection per session.** Opening the port reboots the printer's board and loses homing, so the
  driver keeps a single connection open.

To map camera pixels to printer millimetres, the pin pokes three dimples into the agar. Their pixel and millimetre
positions fix the mapping, which turns any colony seen by the camera into a pick target:

<img src="docs/media/dimple_calibration.png" width="640" alt="Three dimples poked into agar map pixels to millimetres">

<img src="docs/media/tubes_and_colony.png" width="640" alt="Camera views of the culture tubes and the agar plate">

The original pre-hackathon plan (deck layout, Z calibration and pin head designs) is in
[`docs/colony-picker-plan.pdf`](docs/colony-picker-plan.pdf). The build changed along the way: culture tubes replaced
the 96-well plate, and the bed's printed grid and pin dimples replaced the ArUco markers.

## Simulation sandbox: can an AI agent learn to drive the robot?

`sandbox/` is a [BroadBox](https://github.com/BroadSandbox/broadbox-starter) science sandbox: a hidden, randomised
world that an AI agent explores through a budget of experiments. Each world places the dish, colonies, tubes and
ethanol box a little differently and gives the pin a different length. The agent has to:

1. Run up to 20 experiments. Each one is a list of nozzle moves that is replayed until it finishes or the pin hits
   something. Back come pictures of the deck (or camera pixel positions), the height where the pin stopped, and any
   liquid its tip is in.
2. Turn those observations into millimetre coordinates for each colony, tube opening and the ethanol bath.
3. Hand in one protocol: pick a colony, dip it into tube 1, rinse, pick a different colony, dip it into tube 2,
   rinse, and return to the start.

The main score is the distance the nozzle travels, and only protocols that finish without a crash count. Moves used,
experiments used, steps completed and whether each tube got exactly one colony are reported beside it. Touching a
tube, the dish, the rack or the bed, going more than 2 mm into the agar, or dragging sideways through it all count as
crashes.

There are two versions:

- **`image_only`**: the agent gets only the bed grid and the pin length in millimetres. Everything else has to come
  from two pictures that share an unknown scale and offset.
- **`heights_given`**: the labware positions and heights are given, but colonies appear only as camera pixels. The
  camera's height and position are hidden, so mapping the photo with the flat bed grid alone lands picks off their
  colonies.

The full design is in [`sandbox/SPECIFICATION.md`](sandbox/SPECIFICATION.md), and the agent's exact instructions are
in `sandbox/instructions-*.md`. Two baseline strategies are in `sandbox/strategies/`. The built-in reference protocol
finishes all seven steps without a crash in about 1,450 to 1,480 mm of travel.

The parameter ranges that generate the hidden worlds are kept out of this repo, so the sandbox can still be used as
a fair test.

On day two the team extended the sandbox with a nozzle-mounted camera, a step verifier and scored AI-agent trials,
mostly built by Talha, on [this branch](https://github.com/mrland99/broadbox-starter/tree/talha/nozzle-camera).

## Repo layout

```
ecolinator/printer.py    safe-motion printer driver (standard library only)
sandbox/sandbox.py       world generator, simulator, renderer and scorer
sandbox/SPECIFICATION.md what the agent must discover and how it is scored
sandbox/strategies/      baseline agent strategies
sandbox/examples/        example requests, reports and submissions
docs/                    original hardware plan and README figures
CLAUDE.md                motion-safety rules for AI coding agents working on the printer
```

## Quick start

Drive the printer. It waits for you to clear the LCD prompt, homes on an empty bed with the pin off, and parks high:

```bash
python -m ecolinator.printer
```

The sandbox runs inside the BroadBox framework. Install
[broadbox-starter](https://github.com/BroadSandbox/broadbox-starter), then `pip install -r sandbox/requirements.txt`.

## Credits

Sandbox specification by Max Land, Meril and Talha. Thanks to the BroadBox hackathon organisers for the sandbox
framework.

## License

MIT. See [LICENSE](LICENSE).
