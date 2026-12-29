"""Tall service boots with a continuous last, toe caps, stirrups and cut soles."""

from math import cos, sin, pi, copysign, tau
from mathutils import Vector

from wardrobe.geometry import Piece, bell, profile, ramp, steps

from .hardware import plaque


# Depth from chin, outside half-width, front, rear, superellipse exponent.
last = profile([
    (108, 6.58, -6.9, 8.72, 1),
    (110, 6.86, -6.57, 9.3, 1),
    (114, 6.94, -5.78, 10.37, 1),
    (118, 6.76, -5.14, 10.98, 1),
    (122, 6.28, -4.65, 10.39, 1),
    (129, 5.16, -3.78, 9.24, 1),
    (134, 4.77, -3.4, 8.14, 1),
    (138, 4.67, -3.91, 8.14, 1),
    (141, 4.75, -5.6, 8.33, .93),
    (143, 4.93, -8.04, 8.36, .83),
    (144.8, 5.05, -12.52, 8.21, .75),
    (145.9, 5.27, -17.13, 7.97, .68),
    (146.95, 5.46, -18.75, 7.83, .65),
    (148.7, 5.55, -19.13, 7.76, .62),
    (150.7, 5.54, -19.02, 7.75, .63),
])


def power(v, e):
    return copysign(abs(v) ** e, v)


def local(z, a, r=0):
    width, front, rear, power_y = last(min(z, 150.35))
    t = power(sin(a), power_y)
    vamp = ramp(z, 140, 148)
    y = (rear + front + (rear - front) * t) / 2
    # Narrow heel and asymmetric toe box form the shoe last.
    width *= 1 - vamp * (.19 * ramp(y, -9, -2) - .035 * ramp(y, 0, 4))
    x = width * power(cos(a), power_y) - .7 * vamp * ramp(-y, 8, 19)
    wr = .26 * bell(z - 136, 4.6) * sin(1.8 * z + 2.3 * sin(2 * a))
    wr += .2 * bell(z - 132, 4) * cos(1.3 * z - 1.2 * sin(3 * a))
    wr += .13 * bell(z - 144.5, 1.42) * bell(a + pi / 2, .81) * sin(7 * z + 4 * a)
    # Slightly rolled toe and lifted instep.
    rise = (.88 * ramp(-y, 13, 19) + 1.18 * bell(y + 2, 4.3)) * vamp
    return Vector((x + cos(a) * (wr + r), y + sin(a) * (wr + r), -z + rise))


def make(side, m):
    p = Piece("Boot | " + ("starboard" if side < 0 else "port"))
    angles = steps(-pi, pi, 48)[:-1]

    def band(stations, mat, closed=False):
        rows = [[local(z, a, off) for a in angles] for z, off in stations]
        p.panel(rows, mat, wrap=True, closed=closed)

    levels = (steps(108, 126, 11)[:-1] + steps(126, 141, 26)[:-1] + steps(141, 150.6, 27))
    p.panel([[local(z, a) for a in angles] for z in levels], m.black, wrap=True,
            shade=[[1 - .38 * bell(z - 112, 1.5) - .24 * bell(z - 140, 1.6)
                    - .26 * bell(z - 150.2, 1) for _ in angles] for z in levels])

    # Cuff with a raised outside edge and piping.
    def cuff(z, a, offset):
        return local(z - 1.52 * bell(a, 1), a, offset)

    cuff_edge = ((108.4, -1.3), (107.7, -.55), (107.68, .25), (107.88, .52),
                 (108.2, .53), (111.4, .45), (111.62, .37), (111.75, .17), (111.75, -.21))
    p.panel([[cuff(z, a, r) for a in angles] for z, r in cuff_edge], m.polish, wrap=True, closed=True)
    p.cord([cuff(108.2, a, .52) for a in angles], m.braid, .135, 6, True)
    p.stitches([cuff(111.25, a, .5) for a in angles + [pi]], m.thread, .55, .021)
    for a in (-2.5, -.61, .57, 1.56):
        p.cord([local(z, a, .035) for z in steps(110, 140.85, 44)], m.polish, .093, sides=4)

    # Raised front shin panel follows the wrinkle field at the ankle.
    def pad(z, u):
        return local(z, -pi / 2 + u * (.6 + .12 * sin(z / 7)), .17 - .21 * u ** 12)

    heights = steps(110.1, 140.37, 45)
    p.panel([[pad(z, u) for u in steps(-1, 1, 12)] for z in heights], m.black)
    for u in (-.94, .94):
        p.cord([pad(z, u) for z in heights], m.polish, .067, 4)
    # Split ankle strap, nickel retention buckle, and a keeper.
    band(((138.53, -.08), (138.64, .31), (138.78, .44), (139.36, .43), (140.5, .4),
          (141.09, .36), (141.22, .17), (141.26, -.05)), m.polish, True)
    for z in (138.91, 140.85):
        p.stitches([local(z, a, .46) for a in angles + [pi]], m.thread, .5, .017)
    for mat, x, w, h, depth in ((m.graphite, 4.7, 4.15, 3.04, .82),
                                (m.steel, 5.47, 3.85, 2.8, .2),
                                (m.polish, 5.64, 3.27, 2.21, .18),
                                (m.graphite, 5.78, .64, 2.31, .22)):
        plaque(p, mat, (x, 1.8, -139.85), (1, 0, 0), w, h, depth, .25)

    # Toe cap seam is an isocontour of depth across the instep.
    def cap(z, u):
        span = min(1.12, ((z - 144.47) * .41) ** .57)
        return local(z, -pi / 2 + u * span, .115 if abs(u) < .99 else -.025)

    toe_rows = steps(144.48, 150.45, 24)
    p.panel([[cap(z, u) for u in steps(-1, 1, 24)] for z in toe_rows], m.polish)
    piped = [cap(z, -.98) for z in reversed(toe_rows)] + [cap(z, .98) for z in toe_rows]
    p.cord(piped, m.polish, .104)
    p.stitches([cap(z, -.925) for z in reversed(toe_rows)] + [cap(z, .925) for z in toe_rows],
               m.thread, .44, .02)

    # Multi-layer welt, midsole and outsole.
    band(((149.68, -.1), (149.76, .43), (149.9, .69), (150.28, .69), (150.52, .42),
          (150.52, -.06)), m.polish, True)
    p.stitches([local(149.79, a, .52) for a in angles + [pi]], m.thread, .52, .028)
    rows = [[local(z, a, off) for a in angles] for z, off in (
        (150.39, .39), (150.52, .58), (150.72, .64), (151.74, .6), (152.04, .39), (152.08, .2))]
    p.panel(rows, m.rubber, wrap=True, ends=True)
    band(((150.61, .55), (150.64, .695), (150.85, .695), (150.9, .55)), m.graphite, True)
    for y0, y1, half_width in ((-17.8, -16.1, 3.4), (-15.73, -14, 4.67), (-13.7, -11.85, 5.17),
                               (-11.47, -9, 5.54), (-8.6, -6.7, 5.25), (-6.25, -4.73, 4.75),
                               (.25, 2.5, 4.34), (2.9, 5, 4.27), (5.4, 7.28, 3.35)):
        rows = []
        for z, scale in ((150.67, .93), (152.73, 1), (153, .93)):
            row = []
            for a in steps(0, tau, 16)[:-1]:
                y = (y0 + y1) * .5 + .5 * (y1 - y0) * power(sin(a), .3) * scale
                x = half_width * scale * power(cos(a), .35) - .7 * ramp(-y, 8, 19)
                row.append(Vector((x, y, -z + .56 * ramp(-y, 13, 19))))
            rows.append(row)
        p.panel(rows, m.rubber, wrap=True, ends=True, flat=True)

    # Independent boot splay, aligned to the shin centre.
    angle = .122 if side > 0 else .182
    for i, (x, y, z) in enumerate(p.points):
        x0 = 12.45 + 1.92 * ramp(-z, 108, 140)
        p.points[i] = (side * (x0 + x * cos(angle) - y * sin(angle)),
                       x * sin(angle) + y * cos(angle) - .42 * side, z)
    if side < 0:
        p.faces = [f[::-1] for f in p.faces]
    p.finish()
