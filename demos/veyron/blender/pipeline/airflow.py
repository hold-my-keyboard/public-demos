"""Streamlines over the closed car, sampled from its own surface for the web viewer."""
import json

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from kernel.blend import world

SPAN = (-3900, 6900)
SKIP = ('Glass', 'Metal | Mesh', 'Trim | Chassis')


def _smooth(z, rounds):
    for _ in range(rounds):
        z = np.convolve(np.pad(z, 2, mode='edge'), [.1, .22, .36, .22, .1], 'valid')
    return z


def _reach(z, width):
    """Bridge gaps such as wheel openings from the high points either side."""
    pad = np.pad(z, width, mode='edge')
    return np.max([pad[k:k + len(z)] for k in range(2 * width + 1)], axis=0)


def _leave(z, y, steep, relax, steady):
    """Let a line part from the body where it falls away too quickly to follow."""
    slope = np.gradient(z, y)
    away = np.flatnonzero((y > 1500) & ((slope < -steep) | (y > 3440)))
    k = away[0] if len(away) else len(y) - 1
    fall = np.clip(slope[max(k - 6, 0):k].mean(), -steady, 0)
    out = z.copy()
    out[k:] = z[k - 1] + fall * relax * (1 - np.exp(-(y[k:] - y[k - 1]) / relax))
    return out


def trace(pieces, place, path):
    """Drape lines over the top and around both sides of the shut car."""
    v, f, base = [], [], 0
    for piece in pieces:
        for joint in piece.joints:
            turn, shift = place(joint, piece.local)
            q = piece.mesh.v @ turn.T + shift
            v.append(q)
            f.append(piece.mesh.f + base)
            base += len(q)
    tree = BVHTree.FromPolygons([Vector(p) for p in np.vstack(v)], np.vstack(f).tolist())
    y = np.linspace(*SPAN, 150)
    lines = []
    for x in (-860, -700, -540, -380, -220, -75, 75, 220, 380, 540, 700, 860):
        z = np.array([_down(tree, x, b) for b in y])
        free = 340 + 80 * np.cos(x / 420)
        # Air parts ahead of the nose, hugs the body, then sinks slowly behind the tail.
        first = np.flatnonzero(z > 250)[0]
        z[:first] = free + (max(z[first], 560) - free) * np.exp((y[:first] - y[first]) / 520)
        z = _smooth(_leave(_smooth(z, 2), y, .5, 1100, .24), 5) + 26
        lines.append(np.column_stack([np.full(len(y), x) * (1 + .06 * np.exp(-((y + 900) / 420) ** 2)), y, z]))
    for side in (1, -1):
        for z0 in (330, 520, 700):
            x = np.array([_across(tree, side, b, z0) for b in y])
            first = np.flatnonzero(x > 0)[0]
            x[:first] = 300 + (x[first] - 300) * np.exp((y[:first] - y[first]) / 460)
            x = _smooth(_leave(_smooth(_reach(x, 4), 2), y, .5, 1500, .20), 6) + 30
            lines.append(np.column_stack([side * x, y, np.full(len(y), z0, float)]))
    data = [[[round(float(c), 3) for c in (p[0], p[2], -p[1])] for p in world(line)] for line in lines]
    path.write_text(json.dumps({'lines': data}, separators=(',', ':')) + '\n')


def _down(tree, x, y):
    hit = tree.ray_cast(Vector((x, y, 2600)), Vector((0, 0, -1)), 2590)[0]
    return hit[2] if hit else 0.0


def _across(tree, side, y, z):
    hit = tree.ray_cast(Vector((side * 1800, y, z)), Vector((-side, 0, 0)), 1750)[0]
    return abs(hit[0]) if hit else 0.0
