"""Officer tunic. Stations run downward from the throat to the belt line."""

from math import asin, atan2, cos, pi, sin

from mathutils import Vector

from .geometry import Piece, bell, profile, ramp, steps


# Station, half width, front depth, back depth, sagittal centre.
_jacket = profile([
    (6.7, 6.35, 6.12, 6.12, .9),
    (7.25, 8.05, 6.6, 6.6, .9),
    (8.1, 11.7, 7.20, 7.4, .8),
    (9.45, 15.05, 7.68, 8.07, .74),
    (11.7, 16.5, 8.10, 9.2, .68),
    (15, 16.64, 8.95, 10.0, .54),
    (19, 16.17, 10.0, 10.6, .3),
    (23.4, 15.65, 10.97, 10.7, .18),
    (27.8, 16.5, 11.8, 10.64, .1),
    (30, 16.3, 11.4, 10.65, .05),
    (37, 14.8, 9.9, 10.6, .05),
    (43, 14.05, 9.87, 10.1, .0),
    (46.8, 14.02, 9.94, 10, .0),
    (49, 14, 10, 10, 0),
])


def _neckline(a):
    return 3.35 + 6.07 * bell(a, 1.19)


def _dart(t, front=True):
    return .68 - .18 * ramp(t, 9, 25) + .065 * ramp(t, 30, 46) if front else 2.52 + .14 * ramp(t, 9, 30)


def _relief(a, t):
    """Darts, underarm gathers and folds compressed by the waistband."""
    dart = a - _dart(t, a < pi / 2)
    d = (-.065 * bell(dart, .014) + .037 * bell(dart - .031, .031)) * ramp(t, 8, 12)
    d -= .075 * bell(a, .028) * ramp(t, 20, 10)
    s = t + 9 * (a - .87) ** 2
    d += bell(a - .98, .36) * (
        .19 * bell(s - 21.6, .9) - .35 * bell(s - 22.8, .67)
        + .24 * bell(s - 24.2, .78) - .13 * bell(s - 25.65, .64)
    )
    d += (.29 * bell(t - 21 + (a - 1.4) * 4, 1.2)
          - .36 * bell(t - 22.5 + (a - 1.4) * 4, 1.05)) * bell(a - 2.03, .45)
    d += .11 * sin(12 * a + .27 * t) * bell(t - 32, 9) * bell(a - 1.33, .61)
    d += .14 * sin(13 * a - .07 * t) * bell(a - 2.54, .44) * bell(t - 32, 8)
    s = t + sin(4 * a + 1.45) * 1.18 + .46 * sin(9 * a)
    d += (.32 * bell(s - 41.8, .95) - .21 * bell(s - 43.2, .72)
          + .31 * bell(s - 44.23, .82)) * bell(a - 1.64, 1.02)
    return d * ramp(t, 6.7, 8) * ramp(t, 47, 45)


def bodice(angle, t, inset=0):
    a = abs(angle)
    c, s = cos(angle), sin(angle)
    width, front, back, center = _jacket(t)
    x = s * width
    y = -c * (front if c > 0 else back)
    # Shape the chest under a layer of heavy cloth with a little bridge at the sternum.
    if c > 0:
        y -= bell(t - 26.55, 6.85) * (3.12 * bell(abs(x) - 7.9, 5.45)
                                     + .99 * bell(x, 4.1)) * c
    y *= 1 + .26 * s * s * ramp(t, 6.7, 13) * ramp(t, 45, 29)
    r = _relief(a, t) + inset
    # Return to the shoulder slope before the inner edge of the epaulette.
    rise = _neckline(a) - 6.7
    depth = t + rise * ramp(t, 8.68 + 13.32 * ramp(rise, -.45, .52), 6.7)
    return Vector((x + s * r, y + center - c * r, -depth))


def _occlusion(a, t):
    a = abs(a)
    center = 1 - .29 * bell(a, .055) * ramp(t, 17, 8)
    arm = 1 - (.62 * bell(a - pi / 2, .59) * ramp(t, 11, 20) * ramp(t, 47, 27))
    panel = 1 - .19 * bell(a - _dart(t, a < pi / 2), .049)
    collar = 1 - .5 * bell(t - 6.7, 1.1)
    shoulder = 1 - .62 * bell(a - pi / 2, .67) * bell(t - 9.8, 3.5)
    return center * arm * panel * collar * shoulder


def _front(x, t, lift):
    return bodice(asin(x / _jacket(t)[0]), t, lift)


def _placket(piece, m):
    # Round over the lip of the placket at the two top corners.
    top = 9
    depths = [top + d for d in (0, .05, .11, .25, .4, .6)] + steps(top + .8, 49, 95)
    def edge(t):
        return 3.12 - .29 * (1 - ramp(t, top, top + .37)) - .22 * ramp(t, 30, 46)

    def lip(t, x):
        return .115 + .055 * ramp(t, top, top + .4) * ramp(abs(x), edge(t), edge(t) - .23)

    rows = []
    for t in depths:
        w = edge(t)
        cuts = [-w, -w + .08] + steps(-w + .23, w - .23, 12) + [w - .08, w]
        rows.append([_front(x, t, lip(t, x)) for x in cuts])
    piece.panel(rows, m.cream)
    for side in (-1, 1):
        piece.panel([[_front(side * edge(t), t, lift) for lift in (-.05, .115)] for t in depths],
                    m.cream, reverse=side == 1)
        piece.stitches([_front(side * (edge(t) - .17), t, .164) for t in depths], m.light_thread)
    piece.panel([[_front(x, top, lift) for x in steps(-edge(top), edge(top), 12)]
                 for lift in (-.055, .115)], m.cream)
    for t in (16.12, 20.02):
        def stripe(x, d):
            return _front(x, t + d + (1 - abs(x) / 2.48) * 2.65, .218)
        span = steps(-2.48, 2.48, 18)
        piece.panel([[stripe(x, d) for x in span] for d in steps(0, 1.66, 5)], m.rank)
        for d in (0, 1.66):
            piece.cord([stripe(x, d) for x in span], m.rank, .034)
    for side in (-1, 1):
        line = [bodice(side * .022, t, .008) for t in steps(6.7, top + .1, 9)]
        piece.cord(line, m.edge, .05)


def _seams(piece, m):
    stations = steps(6.75, 49, 98)
    for side in (-1, 1):
        for front in (True, False):
            def line(delta, lift):
                return [bodice(side * (_dart(t, front) + delta), t, lift) for t in stations]
            piece.cord(line(0, .017), m.graphite, .054)
            piece.stitches(line(.021, .009), m.thread)
        for front, end in ((True, .66), (False, 2.52)):
            path = [bodice(side * a, 7.9 + .91 * abs(a - end), .016)
                    for a in steps(end, pi / 2, 30)]
            piece.cord(path, m.graphite, .05)
        for t in (9.3, 9.55):
            path = [bodice(side * a, t + 1.25 * (a - 2.53), .012) for a in steps(2.53, pi, 24)]
            if t == 9.3:
                piece.cord(path, m.graphite, .063)
            else:
                piece.stitches(path, m.thread)
    piece.cord([bodice(pi, t, .013) for t in stations], m.graphite, .057)


def tunic(m):
    piece = Piece("Officer • tailored service coat")
    angles = steps(-pi, pi, 160)[:-1]
    stations = steps(6.7, 10, 14)[:-1] + steps(10, 49, 95)
    rows = [[bodice(a, t) for a in angles] for t in stations]
    dye = [[_occlusion(a, t) for a in angles] for t in stations]
    piece.panel(rows, m.navy, wrap=True, shade=dye)
    _placket(piece, m)
    _seams(piece, m)
    return piece.finish()


def _stand(u, v, relief=0):
    """Separate collar facing and lining with a widening throat opening."""
    gap = .024 + .067 * (1 - v)
    a = u * (pi - gap) + gap
    signed = atan2(sin(a), cos(a))
    width = 6.19 + .38 * v
    depth = 6.15 + .14 * v
    top = -.18 + 5.15 * bell(signed, 1.23) + .82 * bell(signed + 1.65, .74)
    bottom = _neckline(signed) + .09
    return Vector(((width + relief) * sin(a), .9 - (depth + relief) * cos(a),
                   -top * (1 - v) - bottom * v))


def collar(m):
    piece = Piece("Officer • oxblood stand collar")
    span = steps(0, 2, 88)
    layers = [(1, -.37), (.2, -.37), (.02, -.37), (-.012, -.33), (-.026, -.19),
              (-.015, -.066), (0, -.018), (.028, 0), (.19, 0), (.47, 0),
              (.9, 0), (.986, -.014), (1.01, -.075), (1.03, -.29)]
    rows, shadow = [], []
    for v, depth in layers:
        rows.append([_stand(u, v, depth) for u in span])
        value = (.43 if depth < -.3 else 1) * (1 - .25 * ramp(v, .85, 1))
        shadow.append([value] * len(span))
    piece.panel(list(zip(*rows)), m.red, shade=list(zip(*shadow)), wrap=True, reverse=True, ends=True)
    for v in (.06, .931):
        piece.stitches([_stand(u, v) for u in span], m.russet, .37, .015)
    for u in (.012, 1.988):
        piece.stitches([_stand(u, v) for v in steps(.06, .96, 18)], m.russet, .37, .015)
    piece.cord([_stand(u, .995) for u in span], m.graphite, .078)
    piece.cord([_stand(1, v) for v in steps(0, 1, 14)], m.rank, .041)
    piece.finish()
