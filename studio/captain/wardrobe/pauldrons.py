"""Layered ceramic shoulder insignia formed over the shoulder's double curve."""

from math import sqrt

from mathutils import Vector

from .geometry import Piece, steps


def _shell(x, y, h, side):
    run = x - 11
    depth = y - .56
    rise = (.043 + .00285 * run) * depth ** 2 + .00047 * depth ** 4
    z = -(7.94 + .324 * run + rise - .095 * depth)
    normal = Vector((side * (.324 + .00285 * depth ** 2),
                     2 * (.043 + .00285 * run) * depth + .00188 * depth ** 3 - .095, 1)).normalized()
    return Vector((side * (x - .02 * depth ** 2), y, z)) + normal * h


def _tile(piece, side, mat, x, y, width, length, bottom, top, bevel, corner, count=6):
    # Sweep a softly rounded rectangle through the bevel. Keep the same sampling
    # along each perimeter so the inset components share the shell's curvature.
    u = steps(-1, 1, count)
    v = steps(-1, 1, max(4, int(length * 2.4)))
    border = []
    for inset, h in (
        (bevel, top), (.29 * bevel, top - .29 * bevel), (0, top - bevel),
        (0, bottom + bevel), (.29 * bevel, bottom + .29 * bevel), (bevel, bottom),
    ):
        half_x, half_y = width / 2 - inset, length / 2 - inset
        r = max(.01, corner - inset)
        grid = []
        for t in v:
            dy = t * half_y
            arc = max(0, abs(dy) - half_y + r)
            dx = half_x - r + sqrt(max(0, r * r - arc * arc))
            grid.append([_shell(x + s * dx, y + dy, h, side) for s in u])
        if inset == bevel:
            piece.panel(grid, mat, reverse=(h == top) == (side == 1))
        border.append(grid[0] + [row[-1] for row in grid[1:-1]] +
                      grid[-1][::-1] + [row[0] for row in grid[-2:0:-1]])
    piece.panel(border, mat, wrap=True, reverse=side < 0)


def pauldrons(m):
    piece = Piece("Officer • ceramic epaulettes")
    for side in (-1, 1):
        def plate(material, *dimensions):
            _tile(piece, side, material, *dimensions)

        plate(m.graphite, 15.61, .32, 8.68, 10.21, -1.25, .23, .16, .65, 10)
        plate(m.gunmetal, 15.62, .32, 9.09, 10.8, .13, .46, .10, .62, 10)
        plate(m.ceramic, 15.62, .32, 9.19, 10.99, .43, 1.11, .208, .75, 14)

        plate(m.rank, 15.68, .51, 5.69, 4.41, 1.066, 1.147, .031, .145, 8)
        plate(m.gunmetal, 16.72, -3.90, 1.78, .49, 1.082, 1.167, .032, .135)
        plate(m.light, 16.72, -3.90, 1.53, .317, 1.141, 1.215, .025, .096)

        for i in range(3):
            plate(m.gunmetal, 17.18 + i * .51, 4.56, .19, .99, 1.08, 1.14, .025, .07, 2)
        for x in (11.94, 19.32):
            for y in (-4.24, 4.86):
                plate(m.gunmetal, x, y, .278, .278, 1.087, 1.135, .016, .138, 3)
                plate(m.steel, x, y, .19, .19, 1.118, 1.16, .016, .09, 3)
    return piece.finish()
