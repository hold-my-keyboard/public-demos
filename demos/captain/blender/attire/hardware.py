"""Rounded rectangular profile for inset metal fittings."""

from math import cos, pi, sin
from mathutils import Vector

from wardrobe.geometry import steps


def plaque(piece, material, center, normal, width, height, thickness, radius):
    out = Vector(normal).normalized()
    up = Vector((0, 0, 1))
    right = up.cross(out)
    bevel = min(thickness * .35, radius * .55)
    rows = []
    for depth, inset in ((0, bevel), (bevel, 0), (thickness - bevel, 0),
                         (thickness - .28 * bevel, .28 * bevel), (thickness, bevel)):
        row = []
        for i, (u, v) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
            for t in steps(i * pi / 2, (i + 1) * pi / 2, 3):
                x = u * (width / 2 - radius) + (radius - inset) * cos(t)
                z = v * (height / 2 - radius) + (radius - inset) * sin(t)
                row.append(Vector(center) + out * depth + right * x + up * z)
        rows.append(row)
    piece.panel(rows, material, wrap=True, reverse=True, ends=True)
