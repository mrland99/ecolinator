# ecolinator
Workspace to retrofit 3d printer to pick colony.

Turns a Prusa i3 MK3S into a bacterial colony picker. See
`docs/colony-picker-plan.pdf` for the plan and `CLAUDE.md` for the motion
safety rules.

## Quick start

```bash
python -m ecolinator.printer
```

Clear the LCD prompt on the printer when asked; it then homes (`G28 W`, empty
bed, pin off) and parks high. Standard library only; tested on macOS.
