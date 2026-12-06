"""Safe-motion wrapper for the Prusa i3 MK3S colony picker.

Rules enforced here (callers never send raw G1 moves):
  * Every XY move is lift -> travel -> lower: the head rises to TRAVEL_Z
    (or the target Z if higher) before any X/Y motion, and only descends
    once it is over the target.
  * Rest position is high (PARK, Z ~180 mm).
  * Every target is bounds-checked against the bed volume.
  * Absolute moves are refused until the printer has been homed (G28 W).
  * Heaters are forced off; no extrusion commands exist in this module.

Opening the serial port reboots the Einsy board, which loses homing and
brings back an LCD prompt ("paused for user"). Open ONE connection per
session and keep it.

No dependencies beyond the standard library (macOS / Linux termios).
"""

import os
import select
import termios
import time

PORT = "/dev/cu.usbmodem2101"
BAUD = termios.B115200

# --- Deck config (mm, pin-tip coordinates once the pin is taught) ----------
TRAVEL_Z = 150.0          # all XY travel happens at or above this; set to tallest item + ~10 mm
PARK = (240.0, 105.0, 180.0)  # X, Y, Z: head to the right side, high up
LIMITS = {"X": (0.0, 250.0), "Y": (-4.0, 210.0), "Z": (0.0, 200.0)}
XY_FEED = 3000            # mm/min
Z_FEED = 600              # mm/min


class PrinterError(RuntimeError):
    pass


class Printer:
    def __init__(self, port=PORT, log=print):
        self.log = log
        self.fd = os.open(port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        a = termios.tcgetattr(self.fd)
        a[0] = 0
        a[1] = 0
        a[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
        a[3] = 0
        a[4] = a[5] = BAUD
        termios.tcsetattr(self.fd, termios.TCSANOW, a)
        self.homed = False
        self.pos = None  # (x, y, z) in printer coordinates, known after homing

    # --- low level ---------------------------------------------------------
    def _read(self, seconds):
        out = b""
        end = time.time() + seconds
        while time.time() < end:
            r, _, _ = select.select([self.fd], [], [], 0.1)
            if r:
                try:
                    out += os.read(self.fd, 4096)
                except BlockingIOError:
                    pass
        return out.decode(errors="replace")

    def send(self, cmd, timeout=10.0):
        """Send one G-code line and wait for its 'ok'. Returns the reply text."""
        os.write(self.fd, (cmd + "\n").encode())
        reply = ""
        end = time.time() + timeout
        while time.time() < end:
            reply += self._read(0.3)
            lines = reply.splitlines()
            if any(l.startswith("ok") for l in lines):
                return reply
            if any("Error" in l or "!!" in l for l in lines):
                raise PrinterError(f"{cmd}: {reply.strip()}")
        raise PrinterError(f"{cmd}: no 'ok' within {timeout}s (got {reply.strip()!r})")

    def wait_ready(self, timeout=600.0):
        """Wait for boot and for the LCD prompt to be cleared."""
        self._read(6)
        end = time.time() + timeout
        while time.time() < end:
            try:
                if "FIRMWARE_NAME" in self.send("M115", timeout=3):
                    self.send("M104 S0")
                    self.send("M140 S0")
                    return
            except PrinterError:
                pass  # still "busy: paused for user"
        raise PrinterError("printer never became ready (clear the LCD prompt)")

    def close(self):
        os.close(self.fd)

    # --- motion ------------------------------------------------------------
    def _check(self, x, y, z):
        for axis, v in zip("XYZ", (x, y, z)):
            lo, hi = LIMITS[axis]
            if not lo <= v <= hi:
                raise PrinterError(f"{axis}={v} outside {lo}..{hi}")

    def _g1(self, **axes):
        feed = Z_FEED if set(axes) == {"Z"} else XY_FEED
        words = " ".join(f"{k}{v:.2f}" for k, v in axes.items())
        self.send(f"G1 {words} F{feed}")

    def _wait_moves(self):
        self.send("M400", timeout=120)

    def raise_unhomed(self, dz):
        """Relative Z-up move, the only motion allowed before homing."""
        if dz <= 0:
            raise PrinterError("raise_unhomed only moves up")
        self.send("G91")
        self.send(f"G1 Z{dz:.2f} F{Z_FEED}")
        self.send("G90")
        self._wait_moves()

    def home(self):
        """G28 W on an empty bed with the pin OFF, then hold motors all session."""
        self.send("M104 S0")
        self.send("M140 S0")
        self.send("G28 W", timeout=300)
        self.send("M84 S0")  # never let steppers time out and lose position
        self.send("G90")
        self.homed = True
        self.pos = self.position()

    def position(self):
        reply = self.send("M114")
        line = next(l for l in reply.splitlines() if l.startswith("X:"))
        parts = dict(p.split(":") for p in line.split(" Count")[0].split())
        return float(parts["X"]), float(parts["Y"]), float(parts["Z"])

    def move_to(self, x, y, z):
        """Safe absolute move: lift to travel height, move XY, then lower."""
        if not self.homed:
            raise PrinterError("home() first; absolute moves need a homed printer")
        self._check(x, y, z)
        cx, cy, cz = self.pos
        if (round(cx, 2), round(cy, 2)) != (round(x, 2), round(y, 2)):
            safe_z = max(TRAVEL_Z, z)
            self._check(x, y, safe_z)
            self._g1(Z=safe_z)          # straight up first (or down to travel if higher)
            self._g1(X=x, Y=y)          # horizontal travel only at safe height
        self._g1(Z=z)                   # final approach is vertical only
        self._wait_moves()
        self.pos = (x, y, z)

    def park(self):
        self.move_to(*PARK)


def main(argv=None):
    """Wait for the printer, optionally raise Z (--raise MM), home on an empty bed and park high."""
    import sys
    argv = sys.argv[1:] if argv is None else argv
    p = Printer()
    try:
        print("Waiting for printer (clear the LCD prompt if shown)...", flush=True)
        p.wait_ready()
        if "--raise" in argv:
            dz = float(argv[argv.index("--raise") + 1])
            print(f"Raising Z by {dz} mm before homing", flush=True)
            p.raise_unhomed(dz)
        print("Homing (G28 W)...", flush=True)
        p.home()
        print("Homed at", p.pos, flush=True)
        print("Parking at", PARK, flush=True)
        p.park()
        print("Parked at", p.position(), flush=True)
    finally:
        p.close()


if __name__ == "__main__":
    main()
