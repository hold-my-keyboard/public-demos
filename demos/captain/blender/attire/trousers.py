"""The two half patterns unfold into leg tubes at the saddle."""

from math import cos, pi, sin, tau
from mathutils import Vector

import bmesh

from wardrobe.geometry import Piece, bell, profile, ramp, steps

from .hardware import plaque


# Downward distance, outer silhouette, inside silhouette, depth centre, depth radius.
cut = profile([
    (48, 13.5, 0, 0, 9.7),
    (51, 14.6, 0, .1, 10.45),
    (55, 16.5, 0, .45, 11.55),
    (61, 18.7, 0, 1.05, 12),
    (65, 19.45, 0, 1.25, 12.1),
    (69, 19.75, 0, 1.24, 11.9),
    (72, 19.6, 0, 1.1, 11.44),
    (74, 19.4, .55, .95, 11),
    (80, 18.9, 1.9, .56, 10),
    (87, 18.4, 3.65, .5, 8.7),
    (96, 18.1, 5.45, .1, 7.2),
    (100, 18.2, 5.55, -.1, 7.25),
    (104, 18.25, 5.9, .08, 7),
    (107, 18.55, 6.45, .7, 7.35),
    (110, 18.25, 6.8, 1.33, 6.95),
    (113, 18, 7.35, 1.65, 6),
])


def folds(side, z, theta):
    # Slanted tensions radiate from the hip, knee and boot cuff.
    a = theta + pi / 2
    b = theta - pi / 2
    dr = .07 * (sin(9 * theta + z / 7) + .5 * sin(23 * theta + z / 3))
    dr += .22 * bell(a - .04, .09) * ramp(z, 68, 76) * (1 - ramp(z, 95, 104))
    dr += .14 * bell(b + .02, .105) * ramp(z, 70, 78)
    for center, slope, amplitude, thickness in (
            (67.5, -3.2, .39, 1.35), (71, -4, .46, 1.55), (74, -1.5, .26, 1.4),
            (96, 2.4, .31, 1.25), (102, -1.75, .4, 1.2), (105.5, 1.6, .52, 1.3),
            (108, -1.3, .61, 1.25)):
        width = 1.3 if center > 90 else .81
        pos = -.65 if center < 90 else .3 * sin(center)
        k = z - center + side * .58 - slope * a + cos(2 * theta + .11 * z) * .64
        dr += amplitude * bell(a - pos, width) * (
            bell(k, thickness) - .75 * bell(k - 1.22 * thickness, thickness * .56))
    dr += .3 * bell(b, 1) * bell(z - 101, 6) * sin(1.6 * z - 3.4 * b + side)
    dr += .45 * bell(b + .7, .85) * bell(z - 74 - 2 * b, 1.5)
    return dr


def point(side, z, theta, loft=0):
    outer, inner, mid, radius = cut(z)
    inner = max(0, inner)
    split = ramp(z, 56, 72) ** 2.3
    # Bring the pattern ends together just below the seat.
    width = (outer - inner) * .5
    x = (1 - split) * outer * cos(theta * .5) + split * (inner + width * (1 + cos(theta)))
    angle = theta * (.5 + split * .5)
    y = mid + radius * sin(angle)
    dr = folds(side, z, theta) * ramp(pi - abs(theta), .02, .35) + loft
    shift = -.42 * side * ramp(z, 72, 100)
    return Vector((side * (x + dr * cos(angle)), y + dr * sin(angle) + shift, -z))


def main(m):
    body = Piece("Trousers | pressed fronts and saddle")
    detail = Piece("Trousers | braid and pocket welts")
    z_grid = steps(48, 72, 40)[:-1] + steps(72, 113, 68)
    angles = steps(-pi, pi, 68)
    for side in (-1, 1):
        rows = [[point(side, z, t) for t in angles] for z in z_grid]
        shade = [[1 - .29 * bell(z - 51, 1) - .44 * ramp(abs(t), 1.8, 3.14) * bell(z - 75, 12)
                  - .28 * bell(z - 110, 1.5) - .15 * bell(t, .21) for t in angles] for z in z_grid]
        body.panel(rows, m.gabardine, reverse=side < 0, shade=shade)

        def braid(z, width, raise_by):
            local_radius = cut(z)[-1] * (.5 + .5 * ramp(z, 56, 72) ** 2.3)
            return point(side, z, width / local_radius, raise_by)

        for mat, w, offset in ((m.welt, .91, .07), (m.braid, .46, .13)):
            rows = [[braid(z, u * w, offset * h)
                     for u, h in ((-1, -.2), (-.94, .87), (0, 1), (.94, .87), (1, -.2))]
                    for z in z_grid]
            detail.panel(rows, mat, reverse=side < 0)
        for sign in (-1, 1):
            detail.stitches([braid(z, sign * .68, .1) for z in z_grid], m.thread, .54, .018)
        pocket = steps(0, 1, 20)
        def slit(s, w):
            return point(side, 51 + s * 13, -.95 + .63 * s + .085 * w, .16 - .15 * w ** 2)

        detail.panel([[slit(s, w) for w in (-1, -.72, .65, 1)] for s in pocket],
                     m.welt, reverse=side < 0)
        detail.cord([slit(s, -.24) for s in pocket], m.rubber, .108)
        detail.stitches([slit(s, .55) for s in pocket], m.thread, .4, .022)
        for sign in (-1, 1):
            seam = [point(side, z, sign * (pi - .018), .018) for z in steps(74, 111, 49)]
            detail.cord(seam, m.welt, .052)

    mesh = body.finish().data
    # Stitch the rise and inseams. Shared vertices give a continuous soft normal.
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=.0005)
    bm.to_mesh(mesh)
    bm.free()
    flap = steps(50, 67, 25)
    detail.cord([point(1, z, -pi + .2 * (1 - ramp(z, 64, 67)), .03) for z in flap], m.welt, .04)
    detail.finish()


def belt(m):
    p = Piece("Belt | bound leather and enamel clasp")
    def place(theta, z, offset=0):
        h = (z - 47) / 4
        return Vector(((14.67 + .62 * h + offset) * sin(theta),
                       -(10.65 + .59 * h + offset) * cos(theta), -z))

    angles = steps(0, tau, 72)[:-1]
    section = [(47.05, -1), (46.89, -.22), (46.95, -.06), (47.08, 0), (47.4, 0),
               (50.6, 0), (50.93, 0), (51.06, -.05), (51.14, -.21), (51, -1)]
    p.panel([[place(t, z, off) for t in angles] for z, off in section], m.black, wrap=True, closed=True)
    for z in (47.23, 50.76):
        p.cord([place(t, z, .018) for t in angles], m.polish, .074, closed=True)
        p.stitches([place(t, z + (.22 if z < 49 else -.22), .028) for t in angles + [tau]],
                   m.thread, pitch=.52, radius=.019)

    for side in (-1, 1):
        for a in (.37, 1.27, 2.58):
            section = ((46.92, -.86), (46.74, .15), (46.86, .3),
                       (51.07, .3), (51.25, .16), (51.16, -.7))
            rows = [[place(side * a + t, z, r) for z, r in section] for t in steps(-.065, .065, 5)]
            p.panel(rows, m.polish, wrap=True, ends=True, reverse=True)

    out = (0, -1, 0)
    for mat, depth, w, h, d, r in (
            (m.graphite, 10.16, 7.7, 4.57, 1.25, .48),
            (m.steel, 11.35, 7.45, 4.34, .25, .45),
            (m.polish, 11.54, 6.75, 3.75, .19, .36),
            (m.graphite, 11.67, 6.4, 3.42, .16, .25)):
        plaque(p, mat, (0, -depth, -49), out, w, h, d, r)

    for z in (-48.27, -49.24):
        lines = [[Vector((x, -11.87, z + abs(x) * .44 - .15 - offset)) for x in (-1.55, 0, 1.55)]
                 for offset in (0, .54)]
        p.panel(lines, m.inlay, flat=True)
    for x in (-2.66, 2.66):
        plaque(p, m.steel, (x, -11.77, -49), out, .36, .36, .15, .172)
    p.finish()
