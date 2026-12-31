"""Layout of the W16: the published numbers, and where they put every cylinder.

Bugatti gives 86 x 86 mm for bore and stroke, 73 mm between cylinders, 90 degrees between the
banks, 15 degrees inside each, eight crankpins with two rods apiece and an engine 710 mm long.
Numbering follows DIN 73021: from the free end, the bank on the left first. Rod length, crank height
and the offset of the bores are not published. They are read off Bugatti's cutaway drawing.
"""
import numpy as np

BORE, STROKE, PITCH = 86.0, 86.0, 73.0
SPLIT = np.radians(7.5)             # Each bank is a VR8 with its two rows 15 degrees apart.
FIRING = (1, 14, 9, 4, 7, 12, 15, 6, 13, 8, 3, 16, 11, 2, 5, 10)
CRANK = np.array([0.0, 2235.0, 352.0])
THROW, ROD, OFFSET = STROKE / 2, 155.0, 12.5
CROWN = 33.0                        # Piston pin to crown.
DECK, HEAD, COVER = 232.0, 362.0, 407.0     # Joint faces, measured from the crank along the bank.
HALF = 118.0                        # Half width of a head.
FRONT, REAR = 1900.0, 2610.0        # 710 mm from the gearbox flange to the damper.
LIFT = 10.0                         # Valve lift.
EXHAUST_PEAK, INTAKE_PEAK = 250.0, 470.0    # Crank degrees after firing at full lift.


def bank(sx):
    """Columns: down the bank's outer side, along the car, and up the bank away from the crank."""
    k = np.sqrt(.5)
    return np.array([[sx * k, 0, sx * k], [0, 1.0, 0], [-k, 0, k]])


def on_bank(m, sx):
    """Stand a part drawn as (outwards, along the car, up the bank) on its bank."""
    return m.turn(bank(sx)).move(CRANK * [1, 0, 1])


def bank_point(a, y, d, sx):
    return bank(sx) @ np.array([a, y, d], float) + CRANK * [1, 0, 1]


class Cylinder:
    """One of the sixteen, with its bore line and its slider crank."""

    def __init__(self, number):
        self.number = number
        self.side = 1 if number <= 8 else -1
        k = (number - 1) % 8
        self.throw = k
        self.phase = FIRING.index(number) * 45.0
        # The two rods of a pin sit side by side, so one bank stands a rod's width further back.
        self.pin_y = CRANK[1] + PITCH * (3.5 - k)
        self.y = self.pin_y + 9 * self.side
        # Paired cylinders lean the same way round the crank: outer row on the left, inner on the right.
        self.turn = 1 if k % 2 == 0 else -1
        self.row = self.turn * self.side              # +1 is the outer row of its bank.
        self.lean = self.side * np.pi / 4 + self.turn * SPLIT
        self.axis = np.array([np.sin(self.lean), 0, np.cos(self.lean)])
        self.across = np.array([np.cos(self.lean), 0, -np.sin(self.lean)])
        self.base = CRANK * [1, 0, 1] + [0, self.y, 0] + self.across * self.turn * OFFSET
        self.top = self.lean + self.turn * np.arcsin(OFFSET / (THROW + ROD))    # Crankpin angle at top dead centre.

    @property
    def pin_angle(self):
        """Crankpin with cylinder 1 firing. The crank turns clockwise seen from the free end."""
        return self.top + np.radians(self.phase)

    def slider(self, crank=0.0):
        """Height of the piston pin above the crank along the bore, and the lean of the rod."""
        d = self.pin_angle - np.radians(crank) - self.lean
        aside = THROW * np.sin(d) - self.turn * OFFSET
        return THROW * np.cos(d) + np.sqrt(ROD ** 2 - aside ** 2), np.arcsin(aside / ROD)

    def at(self, height):
        return self.base + self.axis * height

    def on_deck(self, d=DECK):
        """Outward position on the bank where the bore line passes a given height."""
        return self.row * (OFFSET / np.cos(SPLIT) + d * np.tan(SPLIT))

    def frame(self, tilt=0.0):
        """Columns across, along the car and up the bore, leaned over by `tilt`."""
        a = self.lean + tilt
        return np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])


CYLINDERS = [Cylinder(n) for n in range(1, 17)]


def crankpins():
    """Angle and position of the eight pins. Both cylinders on a pin have to agree about it."""
    pins = []
    for k in range(8):
        a, b = CYLINDERS[k], CYLINDERS[k + 8]
        gap = np.degrees(a.pin_angle - b.pin_angle) % 360
        assert min(gap, 360 - gap) < 1e-6, f'cylinders {k + 1} and {k + 9} cannot share a crankpin'
        pins.append((a.pin_angle, a.pin_y))
    return pins
