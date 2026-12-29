"""Tailored front and seat arcs joined by an eight-panel saddle."""

from math import acos, cos, pi, sin, tau
from mathutils import Vector

import bmesh

from wardrobe.geometry import Piece, bell, profile, ramp, steps

from .hardware import plaque


# Depth from the chin, outer hip, inseam, front face and rear face.
cut = profile([
    (48, 13.5, 0, -9.7, 9.7),
    (51, 14.93, 0, -10.37, 10.85),
    (55, 16.88, 0, -10.94, 12.71),
    (59, 18.45, 0, -10.91, 14.72),
    (63, 19.32, 0, -10.52, 15.58),
    (66, 19.54, 0, -10.21, 15.07),
    (69, 19.40, 0, -10.05, 13.81),
    (72, 19.15, 0, -9.77, 11.92),
    (75, 18.92, .68, -9.65, 10.52),
    (79, 18.48, 1.39, -9.31, 9.82),
    (86, 17.56, 2.68, -8.47, 8.64),
    (93, 16.67, 3.74, -7.51, 7.33),
    (98, 16.39, 4.32, -7.03, 6.85),
    (102, 16.4, 4.52, -6.91, 6.83),
    (105, 16.51, 4.84, -6.29, 7.10),
    (108, 16.4, 5.2, -5.62, 7.38),
    (113, 16, 6, -4.45, 7.12),
])

# At the rise, the rear dart rounds into the seat well before the front
# opens. Reserve the last four segments on each side for the flat saddle.
_bridge = pi * 8 / 9
_rise = profile([
    (48, pi/2, pi/2), (54, pi/2, 1.76), (59, 1.60, 2.00),
    (63, 1.77, 2.09), (66, 1.98, 2.19), (69, 2.31, 2.40),
    (72, _bridge, _bridge),
])


def folds(side, z, theta):
    # Slanted tensions radiate from the hip, knee and boot cuff.
    a = theta + pi / 2
    b = theta - pi / 2
    dr = .066 * (sin(9 * theta + z / 7) + .5 * sin(23 * theta + z / 3))
    dr += .21 * bell(a - .04, .089) * ramp(z, 68, 76) * (1 - ramp(z, 95, 104))
    dr += .14 * bell(b + .02, .105) * ramp(z, 70, 78)
    for center, slope, amplitude, thickness in (
            (66.6, -3.3, .28, 1.13), (69.94, -4, .37, 1.23), (73.8, -1.5, .21, 1.4),
            (96, 2.4, .31, 1.25), (102, -1.75, .4, 1.2), (105.5, 1.6, .52, 1.3),
            (108, -1.3, .61, 1.25)):
        width = 1.3 if center > 90 else .81
        pos = -.65 if center < 90 else .3 * sin(center)
        k = z - center + side * .58 - slope * a + cos(2 * theta + .11 * z) * .64
        dr += amplitude * bell(a - pos, width) * (
            bell(k, thickness) - .75 * bell(k - 1.22 * thickness, thickness * .56))
    dr += .3 * bell(b, 1) * bell(z - 101, 6) * sin(1.6 * z - 3.4 * b + side)
    seat = z - 73.4 + 1.35*b - .37*side + .51*sin(3.4*b - .42*side)
    dr += bell(b - .37, .79) * (.24 * bell(seat - 1.32, 1.2) - .33 * bell(seat, .81))
    dr += bell(b - .48, .65) * .13 * bell(seat - 3.7 + 1.88*b, .87)
    dr += .11 * bell(b + .69, .86) * bell(z - 52.5, 3.5) * sin(12*b + .6*z + side*.24)
    return dr * ramp(z, 48, 53) * ramp(z, 108.5, 104.7)


def point(side, z, theta, loft=0):
    outer, inner, front, back = cut(z)
    mid = (front+back) * .5 - 1.1 * bell(z-63, 6.8)
    radius = mid-front if theta < 0 else back-mid
    if z < 72:
        inner = 0
        angle = _rise(z)[int(theta > 0)]
        t = abs(theta) / _bridge
        ratio = (cos(angle*t) - cos(angle)) / (1-cos(angle))
        # Soften the centre seam without losing the rounded projection on
        # either side. A narrow seam below the lumbar panel takes up slack.
        eased = t + (1-t) * bell(1-t, .125) * ramp(z, 72, 66)
        phase = angle * eased * (-1 if theta < 0 else 1)
    else:
        # The two upper patterns share a longitudinal strip at the inseam.
        # Close its flat edge into an oval over the first few leg loops.
        phase = theta
        edge = cos(_bridge + (pi-_bridge)*ramp(z, 72, 75))
        ratio = max(0, (cos(theta)-edge)/(1-edge))
    x = inner + (outer-inner) * ratio
    y = mid + radius * sin(phase)
    y -= .25 * bell(x, .48) * bell(z-62, 6.5) * ramp(y, 6, 12)
    y -= .42 * side * ramp(z, 72, 100)
    dr = folds(side, z, phase) * ramp(x, .15, 2.1) * ramp(pi-abs(phase), .01, .31) + loft
    return Vector((side * (x + dr * cos(phase)), y + dr * sin(phase), -z))


def _rear_welt(detail, side, m):
    # Cut the pocket across the upper seat. Solve for its pattern coordinate
    # at each station so the dart and piping follow the expanding back panel.
    def rear(x, z, loft):
        arc = _rise(z)[1]
        angle = acos(cos(arc) + x/cut(z)[0] * (1-cos(arc)))
        return point(side, z, angle * _bridge / arc, loft)

    def slit(t, d, loft):
        bevel = ramp(abs(t), .95, 1)
        return rear(8.62 + 4.97*t, 56.9 - .48*t + d, loft * (1-bevel) - .02*bevel)

    span = [-1] + steps(-.95, .95, 24) + [1]
    edges = [(-.6, 0), (-.45, .118), (-.19, .18), (-.06, .145),
             (0, .047), (.095, .16), (.46, .122), (.61, -.04)]
    detail.panel([[slit(t, d, r) for t in span] for d, r in edges], m.gabardine, reverse=side > 0)
    detail.cord([slit(t, 0, .15) for t in span], m.welt, .082)
    for d in (-.39, .36):
        detail.stitches([slit(t, d, .149) for t in span], m.thread, .42, .016)
    detail.cord([rear(7.88 + .67*t, 50.6 + 5.9*t, 0) for t in steps(0, 1, 18)], m.welt, .039)


def main(m):
    body = Piece("Trousers | pressed fronts and saddle")
    detail = Piece("Trousers | braid and pocket welts")
    trunk = steps(48, 72, 44)
    legs = steps(72, 113, 73)
    z_grid = trunk[:-1] + legs
    for side in (-1, 1):
        for levels, angles in ((trunk, steps(-_bridge, _bridge, 64)), (legs, steps(-pi, pi, 72))):
            rows = [[point(side, z, t) for t in angles] for z in levels]
            shade = [[1 - .29 * bell(z - 51, 1) - .33 * ramp(abs(t), 2, pi) * bell(z - 75, 10)
                      - .28 * bell(z - 110, 1.5) - .15 * bell(t, .21) for t in angles] for z in levels]
            body.panel(rows, m.gabardine, reverse=side < 0, shade=shade)

        widths = {}
        for z in z_grid:
            centre = point(side, z, 0).y
            for sign in (-1, 1):
                widths[z, sign] = .01 / abs(point(side, z, .01*sign).y - centre)

        def braid(z, width, raise_by):
            return point(side, z, width * widths[z, 1 if width > 0 else -1], raise_by)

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
        _rear_welt(detail, side, m)
        for sign in (-1, 1):
            seam = [point(side, z, sign * (pi - .018), .018) for z in steps(74, 111, 49)]
            detail.cord(seam, m.welt, .052)

    mesh = body.finish().data
    # Stitch the rise and inseams. Shared vertices give a continuous soft normal.
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=.0005)
    saddle = [v for v in bm.verts if abs(v.co.x) < 3 and abs(v.co.z+72) < 3.5]
    for _ in range(4):
        bmesh.ops.smooth_vert(bm, verts=saddle, factor=.54, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.to_mesh(mesh)
    bm.free()
    flap = steps(50, 67, 25)
    detail.cord([point(1, z, -_bridge + .2 * (1 - ramp(z, 64, 67)), .03) for z in flap], m.welt, .04)
    detail.cord([point(1, z, _bridge, .035) for z in steps(51, 68, 36)], m.welt, .042)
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
