"""Connect to the real printer, home it on an empty bed and park the head high.

    python scripts/home_and_park.py [--raise MM]

Clear the LCD prompt on the printer when asked. See CLAUDE.md for the motion rules.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ecolinator.printer import main  # noqa: E402

if __name__ == "__main__":
    main()
