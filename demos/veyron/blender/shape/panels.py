"""Cuts the painted shell out of the envelope, with shut gaps and hemmed edges."""
import numpy as np

from kernel.curves import smoothstep, unit
from kernel.mesh import boundary, hem, join, main_body, refine, trim, vertex_normals

from . import blueprint as bp
from .envelope import Envelope, envelope
from .fields import (ahead, above, all_of, any_of, arch, behind, below, inboard, line, outboard, outside_rail, shape,
                     within_rail)

GAP = 3.6          # Visible shut gap.
EDGE = 2.2         # Radius rolled onto every panel edge.
CUT = GAP / 2 + EDGE
ARCH_EDGE = 5.0
BLADE_END = 2276

# Lower edge of the front lid. It drops from the shut line around the intake corner.
LID_FOOT = [(-900, 334), (0, 334), (246, 334), (258, 337), (266, 348), (276, 368), (294, 387), (318, 397), (346, 402),
            (420, 404), (900, 404)]


def flare(mesh, crest=8.0):
    """Raise the soft lip that rings each wheel opening."""
    v, moved = mesh.v, np.zeros(len(mesh.v))
    for spot, outer in ((bp.FRONT, 463), (bp.REAR, 486)):
        z = float(bp.fit_z(spot['z']))
        r = np.hypot(v[:, 1] - spot['y'], v[:, 2] - z)
        on = 1 - smoothstep(r, outer - 26, outer + 30)
        moved += crest * on * smoothstep(np.abs(v[:, 0]), 700, 900) * smoothstep(v[:, 2], 90, 330)
    out = mesh.v.copy()
    out[:, 0] += np.sign(v[:, 0]) * moved * np.clip(np.abs(mesh.n[:, 0]), 0, 1)
    # Blend the change in slope into the analytic normals rather than replacing them.
    n = unit(mesh.n + vertex_normals(out, mesh.f) - vertex_normals(v, mesh.f))
    return mesh.copy(v=out, n=n)


def near_arch(p):
    hit = np.zeros(len(p), bool)
    for which in ('front', 'rear'):
        f = arch(which)
        d = f.curve(p[:, 1:3])[0]
        hit |= np.abs(d) < ARCH_EDGE + 1.5
    return hit & (np.abs(p[:, 0]) > 560)


def finish(mesh, arch_edge=False, depth=15.0, skip=None):
    """Add rolled edges, with a deeper return where the panel rings a wheel.

    `skip` marks boundary positions that stay raw because another part closes them.
    """
    clear = (lambda p: np.ones(len(p), bool)) if skip is None else (lambda p: ~skip(p))
    if not arch_edge:
        return join([mesh, hem(mesh, EDGE, depth, where=clear)])
    return join([mesh, hem(mesh, EDGE, depth, where=lambda p: clear(p) & ~near_arch(p)),
                 hem(mesh, ARCH_EDGE, 34, steps=4, where=near_arch,
                     towards=lambda p: np.sign(p[:, :1]) * [[-1.0, 0, 0]])])


class Shell:
    """All painted panels. Side panels are built on the car's left and mirrored later."""

    def __init__(self, step=16.0):
        self.e = envelope(step)
        self.sheet = {'hood': self.e.hood(), 'rear': self.e.rear(), 'flank': flare(self.e.flank()),
                      'haunch': flare(self.e.haunch()), 'nose': flare(self.e.nose())}

    def cut(self, sheet, *fields, detail=1):
        """Trim a sheet by (field, clearance) pairs, or bare fields at the shut gap."""
        m = self.sheet[sheet] if isinstance(sheet, str) else sheet
        for f in fields:
            f, clear = f if isinstance(f, tuple) else (f, CUT)
            m = trim(m, f, clear, detail)
        return main_body(m)

    # Front ----------------------------------------------------------------------

    def bonnet(self):
        half = self.cut('hood', (inboard, CUT), line(LID_FOOT, 'front', smooth=False),
                        (-shape(_mirrored(bp.HORSESHOE), 'front', smooth=True), 4.5), line(bp.HOOD_REAR, 'plan'))
        return Envelope.whole(half)

    def fender(self):
        seam = any_of(above(bp.FENDER_SEAM), behind(0))
        foot = any_of(line(bp.DOOR_LOWER, 'side'), ahead(0))
        # Carry the lamp past the shut line so its opening breaks through the panel edge.
        lamp = [(x - 60, z) if x < 480 else (x, z) for x, z in bp.LAMP]
        return self.cut('flank', outboard, -line(bp.DOOR_FRONT, 'side'), seam, foot,
                        (-shape(lamp, 'front', smooth=True), CUT), (arch('front'), ARCH_EDGE))

    def bumper_upper(self):
        return self.cut('nose', outboard, below(bp.FENDER_SEAM), above(bp.BUMPER_SEAM), (ahead(0), 0),
                        (-shape(bp.INTAKE, 'front', smooth=True), EDGE + 4), (arch('front'), ARCH_EDGE))

    def bumper_lower(self):
        half = self.cut('nose', -line(LID_FOOT, 'front', smooth=False), below(LID_FOOT[-1][1]),
                        any_of(below(bp.BUMPER_SEAM), inboard), (above(bp.LIP_SEAM), CUT), (ahead(0), 0),
                        (-shape(bp.INTAKE, 'front', smooth=True), EDGE + 4),
                        (-shape(_mirrored(bp.HORSESHOE), 'front', smooth=True), 4.5), (arch('front'), ARCH_EDGE))
        return Envelope.whole(half)

    def lip(self):
        half = self.cut('nose', (below(bp.LIP_SEAM), CUT), (ahead(0), 0), (arch('front'), ARCH_EDGE))
        # The sheet lifts where the nose turns the corner. The splitter runs level to the arch.
        edge = np.vstack([self.sheet['nose'].v[ring] for ring, _ in boundary(self.sheet['nose'])])
        edge = edge[(edge[:, 2] < bp.fit_z(bp.LIP_SEAM) - 4) & (edge[:, 1] < -300) & (edge[:, 0] > 300)]
        edge = edge[np.argsort(edge[:, 1])]
        foot, seam = np.interp(half.v[:, 1], edge[:, 1], edge[:, 2]), half.v[:, 2].max()
        v = half.v.copy()
        v[:, 2] = seam - (seam - v[:, 2]) * (seam - foot.min()) / (seam - foot)
        return Envelope.whole(half.copy(v=v))

    # Side -----------------------------------------------------------------------

    def door(self):
        # The lower curve turns back over the scoop. Extended from there it would cross the belt.
        return self.cut('flank', outboard, line(bp.DOOR_FRONT, 'side'), -line(bp.DOOR_REAR, 'side'),
                        line(bp.DOOR_LOWER[:12], 'side'))

    def rocker(self):
        roof = -line([(200, 314), *bp.DOOR_LOWER[1:16], (2010, 565), (2060, 565), (2400, 565)], 'side')
        return self.cut('flank', roof, (above(161), CUT), (behind(0), 0), (ahead(2710), 0),
                        (arch('front'), ARCH_EDGE), (arch('rear'), ARCH_EDGE))

    def sill_blade(self):
        # The rear arch meets this strip almost edge on, so it ends in a square cut instead.
        return self.cut('flank', (below(161), CUT), (behind(0), 0), (ahead(BLADE_END), 0), (arch('front'), ARCH_EDGE))

    def quarter(self):
        """From the side glass over the haunch to the tail shut line."""
        scoop = [(3400, 562), (2006, 562), *bp.DOOR_LOWER[16:], (1850, 809), (1720, 822.5), (1600, 832), (1300, 850)]
        foot = any_of(-line(scoop, 'side', smooth=False), behind(2600))
        rear = any_of(above(bp.REAR_SEAM), ahead(2720))
        return self.cut('haunch', outside_rail, line(bp.SIDE_GLASS_REAR, 'side'), foot, rear,
                        (arch('rear'), ARCH_EDGE))

    def corner(self):
        return self.cut('haunch', outside_rail, below(bp.REAR_SEAM), (behind(2720), 0), (arch('rear'), ARCH_EDGE),
                        (above(152), CUT))

    # Top and tail ---------------------------------------------------------------

    def roof(self):
        side = line(bp.SIDE_GLASS_TOP, 'side')
        half = self.cut('rear', (side, CUT), any_of(all_of(ahead(bp.ROOF_REAR), _x_below(292)), ahead(1846)))
        return Envelope.whole(half)

    def deck(self):
        half = self.cut('rear', within_rail, any_of(all_of(behind(bp.ROOF_REAR), _x_below(292)), behind(1846)),
                        line(bp.WING_FRONT, 'plan'), -shape(bp.SNORKEL, 'plan', smooth=True),
                        (_opening, 0))
        return Envelope.whole(swollen(half))

    def wing(self):
        half = self.cut('rear', -line(bp.WING_FRONT, 'plan'), line(bp.WING_REAR, 'plan'), (_x_below(700), 0))
        return Envelope.whole(half)

    def tail(self):
        half = self.cut('rear', within_rail, -line(bp.WING_FRONT, 'plan'), -line(bp.WING_REAR, 'plan'),
                        (above(462), CUT))
        return Envelope.whole(half)


def swollen(deck):
    """Raise the painted arches that wrap the inlet tubes and cooler outlets."""
    start, reach = bp.ENGINE_REAR, 165.0
    for margin in (30, 12):
        y, x = deck.v[:, 1], np.abs(deck.v[:, 0])
        near = (y > start - margin) & (y < start + reach + margin) & (x < 304 + margin)
        deck = refine(deck, near[deck.f].any(1))
    y, x = deck.v[:, 1], np.abs(deck.v[:, 0])
    fade = (1 - smoothstep(y, start - 5, start + reach)) ** 1.15
    lift = np.zeros(len(x))
    for at, radius, height in ((66, 74, 37), (224, 76, 27)):
        r = np.clip(np.abs(x - at) / radius, 0, 1)
        # Round over the crown, easing to nothing in the valleys between arches.
        lift = np.maximum(lift, height * fade * np.cos(r * np.pi / 2) ** 1.5)
    v = deck.v + [0, 0, 1] * lift[:, None]
    n = unit(deck.n + vertex_normals(v, deck.f) - vertex_normals(deck.v, deck.f))
    return deck.copy(v=v, n=n)


def _x_below(x):
    return lambda m: (np.abs(m.v[:, 0]) - x) / np.clip(np.sqrt(1 - m.n[:, 0] ** 2), .3, 1)


def _opening(m):
    """Outside the engine well between the two intake snorkels."""
    x, y = np.abs(m.v[:, 0]), m.v[:, 1]
    return np.minimum(297 - x, bp.ENGINE_REAR - y)


def _mirrored(half):
    return [*half, *[(-x, z) for x, z in half[::-1] if x > 0]]

