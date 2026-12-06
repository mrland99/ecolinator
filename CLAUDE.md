# Ecolinator: Prusa MK3S colony picker

## Printer connection
- Prusa i3 MK3S at `/dev/cu.usbmodem2101`, 115200 baud, firmware 3.14.1.
- Opening the port reboots the board, loses homing and brings back an LCD
  "paused for user" prompt that a person must clear. Open ONE connection per
  session and keep it open.

## Motion safety rules (mandatory)
All printer motion goes through `src/ecolinator/printer.py`. Never send raw
`G0`/`G1` moves or write a separate serial script that moves axes.
If a new motion feature is needed, add it to `printer.py` so it keeps these rules:

1. **Lift, travel, lower.** Any XY move first rises to `TRAVEL_Z` (or the
   target Z if higher), moves XY at that height, and only then descends
   vertically. No horizontal motion below `TRAVEL_Z`.
2. **Park high.** Resting position is `PARK` (Z ~180 mm, head to the side,
   out of the camera's view).
3. **Bounds-check every target** against `LIMITS` before sending it.
4. **No absolute moves until homed.** Before `G28 W` only relative Z-up
   moves (`raise_unhomed`) are allowed.
5. **Home only on an empty bed with the pin off** (`G28 W`, then `M84 S0`
   so motors hold position all session).
6. **Never heat or extrude.** Hotend and bed targets are forced to 0; no
   `E` moves, no `M104/M140/M109/M190` with non-zero temps.
7. Ask max before running any motion on the real printer that they haven't
   asked for.

Deck heights and positions (`TRAVEL_Z`, `PARK`, zone coordinates) live as
constants at the top of `printer.py`; update them there, not in callers.

## Layout
- `src/ecolinator/printer.py`: the only module that talks to the printer.
  Run `python src/scripts/home_and_park.py` to wait for the LCD prompt, home and park.
- `src/ecolinator/sim/`: the simulator (no hardware). `demo_deck.json` holds the
  public demo settings; the hidden scoring settings are never committed.
- `demo.ipynb`: walkthrough of the simulator. Re-run it with
  `jupyter nbconvert --to notebook --execute --inplace demo.ipynb` after changing the simulator.
- `src/scripts/`: command-line entry points.
- `docs/SPECIFICATION.md`: the simulator's design. `docs/colony-picker-plan.pdf`:
  the original pre-hackathon plan, partly superseded. `src/media/`: README figures.
