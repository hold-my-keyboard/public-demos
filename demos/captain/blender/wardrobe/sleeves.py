"""Set-in sleeves with an elliptical armscye and folded elbow gathers."""

from math import cos, pi, sin

from mathutils import Vector

from .geometry import Piece, bell, profile, ramp, steps
from .tailoring import bodice, felled_seam


def _sleeve(a):
    # The inner end of the sleeve seam sits considerably lower than the shoulder cap.
    c, s = cos(a), sin(a)
    shoulder = bodice(pi / 2 - .578 * s, 16.62 - 7.5 * c, .016)
    gusset = ramp(-c, .47, .98)
    return profile([
        (9, *shoulder),
        (12, 17.31 + 1.86 * c - .64 * s * s + .46 * gusset,
         .63 - 6.77 * s, -17.55 + 7 * c - .34 * gusset),
        (16, 18.64 + 3.48 * c - .33 * s * s, .64 - 6.6 * s, -19.98 + 5.69 * c),
        (21, 19.39 + 4.36 * c, .58 - 6.09 * s, -23.19 + 3.81 * c),
        (28, 20.17 + 4.81 * c, .76 - 5.67 * s, -28.82 + .61 * c),
        (34, 21.53 + 4.67 * c, 1.19 - 5.34 * s, -34),
        (39.4, 22.53 + 4.09 * c, 1.72 - 4.88 * s, -39.4),
        (43, 23 + 3.94 * c, 2.09 - 4.73 * s, -43),
        (48, 23.85 + 4.16 * c, 1.21 - 4.84 * s, -48),
        (53, 24.56 + 3.91 * c, .08 - 4.53 * s, -53),
        (59.5, 25.49 + 3.46 * c, -1.37 - 4.07 * s, -59.5),
        (62.6, 25.84 + 3.30 * c, -1.83 - 3.96 * s, -62.6),
        (64, 26 + 3.25 * c, -2 - 3.9 * s, -64),
        (67, 26 + 3.25 * c, -2 - 3.9 * s, -67),
    ])


def _folds(a, t, side):
    # Bias seams and folds run diagonally where the cloth meets the armpit.
    c, s = cos(a), sin(a)
    r = .137 * sin(t * .75 + 4 * a) * bell(t - 23, 10)
    d = t + (c - .2) * 8.82 - s * .6
    r += (.4 * bell(d - 20.3, 1.4) - .5 * bell(d - 21.9, .99)
          + .3 * bell(d - 23.45, 1.61) - .2 * bell(d - 24, .66)) * bell(c + .28, .69)
    d = t - 4.21 * c
    r += (.21 * bell(d - 16.84, 1.56) - .27 * bell(d - 18.44, 1.13)) * bell(c - .27, .59)
    bias = t - 15.4 - 10.8*(c-.3) + .47*side
    r += (.145*bell(bias+.94,.74) - .183*bell(bias,.51)
          + .089*bell(bias-1.33,.88))*bell(a-1.22,.55)
    # Ease the sleeve cap into the smaller armhole. The short radial folds
    # stop under the shoulder board and broaden where the arm drops.
    cap = bell(a-.83,.86)*bell(t-13.6,3.2)
    r += cap*(.114*sin(10*a + .38*t + .45*side) + .048*sin(19*a-.7*t))
    # Fold pairs start at the inside edge, then run out over the biceps.
    for start, pitch, width, depth in ((14.5,2.7,.51,.18), (16.2,4.35,.44,.21),
                                       (18.75,6.85,.7,.18), (23.76,5.68,.51,.23),
                                       (26.37,3.41,.87,.28)):
        d = t - start + pitch*(a-1.91) + .79*sin(2*a+side+.13*start)
        r += depth * bell(a-1.78,.67) * (
            .64*bell(d+.84,1.24*width) - bell(d,width) + .3*bell(d-1.13,1.62*width))
    r += .081*bell(t-24.7,7.83)*sin(11*a-1.02*t+.31*side)
    r += .115 * sin(7 * a + t * .27) * bell(t - 31, 12)
    # Sleeves bunch at the inside of the elbow and along the cuff line.
    d = t + 1.41 * cos(2 * a + .3) + .33 * sin(6 * a + side)
    r += (.35 * bell(d - 39.5, 1.71) - .29 * bell(d - 41, .73)
          + .35 * bell(d - 42.22, .65) - .38 * bell(d - 43.7, .72)
          + .17 * bell(d - 44.83, .99)) * ramp(s, -.87, .6)
    d = t + 1.8 * c - 1.13 * s
    r += (.22 * bell(d - 46.91, 1.0) - .22 * bell(d - 48.51, 1.0)) * bell(s - .28, .64)
    r += .112 * sin(5 * a + .22 * t) * bell(t - 56, 6)
    r += .15 * sin(2.1 * t + 3 * a + side) * bell(t - 60, 2.44)
    return r * ramp(t, 9, 11) * ramp(t, 63.2, 61.1)


def _point(a, t, side, relief=0, shape=None):
    v = (shape or _sleeve(a))(t)
    r = _folds(a, t, side) + relief
    return Vector((side * (v.x + r * cos(a)), v.y - r * sin(a), v.z))


def _shadow(a, t, side):
    inside = 1 - .66 * ramp(-cos(a), .08, .99) * ramp(t, 58, 22)
    armor = 1 - .67 * bell(t - 11.65, 5.6) * ramp(cos(a), -.18, .88)
    seam = 1 - .62 * bell(t - 9, .86)
    cuff = 1 - .31 * bell(t - 63, 1.1)
    crease = max(.31,1 + .98*min(.0, _folds(a,t,side)))
    yoke = 1 - .42*bell(a-_yoke(t), .059)
    # The heavier sleeve cloth has a darker nap than the pressed chest.
    nap = .85 - .19*ramp(t, 10, 23) + .06*ramp(t, 34, 57)
    return nap * inside * armor * seam * cuff * crease * yoke


def _yoke(t):
    return 1.76 + .119*ramp(t, 9, 13) - .536*ramp(t, 14, 28) - .24*ramp(t, 31, 57)


def sleeves(m):
    piece = Piece("Officer • inset sleeves and rank cuffs")
    angles = steps(-pi, pi, 90)[:-1]
    stations = steps(9, 30, 77)[:-1] + steps(30, 63.1, 90)
    shapes = [_sleeve(a) for a in angles]
    for side in (-1, 1):
        surface = [[_point(a, t, side, shape=s) for a, s in zip(angles, shapes)] for t in stations]
        piece.panel(surface, m.navy, wrap=True, reverse=side == 1,
                    shade=[[_shadow(a, t, side) for a in angles] for t in stations])
        piece.cord(surface[0], m.graphite, .107, closed=True)
        piece.stitches(surface[2] + [surface[2][0]], m.thread)
        # The double-stitched sleeve yoke curves away from the front armhole.
        def yoke(t, width, lift):
            return _point(_yoke(t) - width/(6.1-2.9*ramp(t,20,63)), t, side, lift)
        felled_seam(piece, m, stations, yoke, side < 0)
        for a in (-1.22, 2.47):
            path = [_point(a, t, side, .016) for t in stations]
            piece.cord(path, m.graphite, .046)
            piece.stitches([_point(a - .052, t, side) for t in stations], m.thread)

        def band(t, r):
            return [Vector((side * (26 + (3.25 + r) * cos(a)), -2 - (3.9 + r) * sin(a), -t))
                    for a in angles]
        for fabric, cut in (
            (m.graphite, [(62.8, -.06), (62.78, .07), (62.86, .15), (63, .18),
                          (66.77, .19), (66.97, .12), (67, 0), (67, -.56), (66.96, -.6), (64, -.6)]),
            (m.cream, [(63.42, .11), (63.46, .231), (63.74, .234), (63.8, .135)]),
            (m.cream, [(64.15, .12), (64.19, .234), (64.53, .234), (64.56, .14)]),
            (m.rank, [(64.91, .12), (64.96, .228), (65.88, .228), (65.96, .1)]),
        ):
            piece.panel([band(t, r) for t, r in cut], fabric, wrap=True, reverse=side == 1)
        for t in (63.11, 66.44):
            path = band(t, .19)
            piece.stitches(path + [path[0]], m.thread)
    return piece.finish()
