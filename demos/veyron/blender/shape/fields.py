"""Signed distances measured along a curved surface from curves drawn in one view."""
import numpy as np

from kernel.curves import Divider, Outline

from . import blueprint as bp

AXES = {'side': (1, 2), 'plan': (1, 0), 'front': (0, 2)}


class Field:
    """A view curve as a distance over the surface. Negative means keep."""

    def __init__(self, curve, view, mirror=True, sign=1.0):
        self.curve, self.view, self.mirror, self.sign = curve, view, mirror, sign

    def __call__(self, mesh):
        v, n = mesh.v, mesh.n
        q = v[:, AXES[self.view]].copy()
        across = 1 if self.view == 'plan' else 0 if self.view == 'front' else None
        flip = np.ones(len(v))
        if self.mirror and across is not None:
            flip = np.where(q[:, across] < 0, -1.0, 1.0)
            q[:, across] = np.abs(q[:, across])
        d, g = self.curve(q)
        full = np.zeros_like(v)
        full[:, AXES[self.view]] = g
        full[:, 0] *= flip
        # A tilted surface stretches the drawing, so divide by the slope of the view.
        run = np.linalg.norm(full - (full * n).sum(1)[:, None] * n, axis=1)
        return self.sign * d / np.clip(run, .3, 1)

    def __neg__(self):
        return Field(self.curve, self.view, self.mirror, -self.sign)


def line(points, view, smooth=True):
    """Keep the left-hand side of an open curve given in raw drawing units."""
    return Field(Divider(getattr(bp, view)(points), smooth=smooth), view)


def shape(points, view, smooth=False, step=4):
    """Keep the inside of a closed curve given in raw drawing units."""
    return Field(Outline(getattr(bp, view)(points), smooth=smooth, step=step), view)


def above(z):
    z = float(bp.fit_z(z))
    return lambda m: (z - m.v[:, 2]) / np.clip(np.sqrt(1 - m.n[:, 2] ** 2), .3, 1)


def below(z):
    keep = above(z)
    return lambda m: -keep(m)


def behind(y):
    y = float(bp.fit_y(y))
    return lambda m: (y - m.v[:, 1]) / np.clip(np.sqrt(1 - m.n[:, 1] ** 2), .3, 1)


def ahead(y):
    keep = behind(y)
    return lambda m: -keep(m)


def outboard(m):
    """Keep what lies outside the belt line."""
    return -m.fields['belt']


def inboard(m):
    return m.fields['belt']


_RAIL = bp.fit(bp.CANT_RAIL)
_TURN = float(bp.fit_y(3200))
_UPPER = _RAIL[_RAIL[:, 1] <= _TURN]
_LOWER = _RAIL[np.argmax(_RAIL[:, 1] >= _TURN):][::-1]


def rail_x(v):
    """Half-width of the shut line between quarter panel and centre section."""
    along = np.interp(v[:, 1], _UPPER[:, 1], _UPPER[:, 0])
    down = np.interp(v[:, 2], _LOWER[:, 2], _LOWER[:, 0])
    return np.where(v[:, 1] < _TURN, along, down)


def within_rail(m):
    """Keep the centre section, between the two long rear shut lines."""
    return (np.abs(m.v[:, 0]) - rail_x(m.v)) / np.clip(np.sqrt(1 - m.n[:, 0] ** 2), .3, 1)


def outside_rail(m):
    return -within_rail(m)


def any_of(*fields):
    """Union: keep whatever at least one field keeps."""
    return lambda m: np.min([f(m) for f in fields], axis=0)


def all_of(*fields):
    return lambda m: np.max([f(m) for f in fields], axis=0)


def _arch(centre, z, radius, front_foot, rear_foot):
    a = np.radians(np.linspace(180, 0, 61))
    ring = np.column_stack([centre + radius * np.cos(a), z + radius * np.sin(a)])
    return np.vstack([front_foot, ring, rear_foot])


FRONT_ARCH = _arch(0, 340, 387, [(-340, 60), (-355, 132), (-373, 200), (-383, 265)],
                   [(383, 268), (374, 200), (362, 132), (348, 60)])
REAR_ARCH = _arch(2710, 355, 414, [(2312, 60), (2328, 132), (2312, 200), (2301, 275)],
                  [(3121, 285), (3113, 215), (3097, 150), (3080, 60)])


def arch(which, grow=0.0):
    """Outside a wheel opening, in the side view."""
    ring = bp.side(FRONT_ARCH if which == 'front' else REAR_ARCH)
    f = -Field(Outline(ring), 'side')
    return f if not grow else (lambda m: f(m) + grow)
