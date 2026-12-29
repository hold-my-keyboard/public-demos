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
    (15, 16.76, 8.99, 10.0, .54),
    (19, 16.93, 9.77, 10.61, .28),
    (23.4, 17.05, 10.55, 10.84, .12),
    (27.8, 17.18, 10.72, 10.69, .06),
    (30, 16.93, 10.59, 10.55, .05),
    (34, 15.88, 10.13, 10.41, .18),
    (37, 15.14, 9.98, 10.22, .17),
    (43, 14.05, 9.87, 10.1, .0),
    (46.8, 14.02, 9.94, 10, .0),
    (49, 14, 10, 10, 0),
])


def _neckline(a):
    return 3.35 + 6.07 * bell(a, 1.19)


def _dart(t, front=True):
    # A princess line starts under the front corner of the epaulette and
    # curves towards the bust point before assuming the waist suppression.
    if front:
        return .815 - .283*ramp(t, 8, 24.8) + .038*ramp(t, 30, 46)
    return 2.52 + .14*ramp(t, 9, 30)


def _yoke(t):
    # Shoulder facing from the collar foot to the point where the dart
    # emerges from underneath the shoulder board.
    return .535 + (_dart(11.52)-.535)*((t-6.7)/4.82)**2.15


def felled_seam(piece, m, stations, surface, reverse):
    """Turn the overlap down on one side of the seam and topstitch the free edge."""
    # Cross section in centimetres. The deep line between the two welts
    # remains shaded even when viewed head-on in the browser.
    section = ((-.17,-.04,.62), (-.10,.037,.88), (-.05,.042,.91),
               (.015,.005,.35), (.054,.097,.78), (.124,.105,1.02),
               (.257,.054,.84), (.308,.038,.72), (.375,.026,.92), (.45,-.04,.73))
    rows, shadow = [], []
    for t in stations:
        draw = .012*sin(9.4*t) + .007*sin(17.35*t+.2)
        rows.append([surface(t, w, lift + draw * bell(w-.27,.14)) for w, lift, _ in section])
        shadow.append([ao for _, _, ao in section])
    piece.panel(rows, m.navy, reverse=reverse, shade=shadow)
    piece.stitches([surface(t,.27,.063) for t in stations], m.thread, .298, .02)


def _relief(a, t):
    """Darts, underarm gathers and folds compressed by the waistband."""
    dart = a - _dart(t, a < pi / 2)
    d = (-.045 * bell(dart, .028) + .037 * bell(dart - .044, .041)) * ramp(t, 8, 12)
    d += .028*sin(3.72*t+8*dart)*bell(dart-.018,.082)*ramp(t,8,13)
    d -= .075 * bell(a, .028) * ramp(t, 20, 10)
    # Strain fans outward from the top of the side panel towards the armhole.
    seam = t - 16.8 + 9.8*(a-.73) + 1.45*sin(4.1*a)
    d += (.125*bell(seam+1.25,.95) - .153*bell(seam,.62)
          + .081*bell(seam-1.21,.81))*bell(a-.87,.23)
    d += .063*sin(27*a + .46*t)*bell(a-.82,.38)*bell(t-13.9,3.61)
    # Wrinkles propagate from the bottom of the armhole. Narrow scooped
    # valleys separate the two broad rolls, dying out at the dart.
    for start, slope, width, amplitude in ((19.8, 6.3, .65, .18),
                                          (21.6, 1.8, .56, .29),
                                          (23.3, -2.3, .69, .245),
                                          (25.5, -5.6, .79, .18)):
        arc = t - start - slope*(a-1.12) + 2.8*(a-.98)**2
        spread = bell(a-1.046,.36) * ramp(a,.49,.76)
        d += spread * amplitude * (.79*bell(arc+1.33*width,1.32*width)
                                   - bell(arc,width) + .19*bell(arc-1.21*width,.81*width))
    # Tension at the clavicle and a small return at the front placket.
    d += .065*bell(t-11.4,2.6)*bell(a-.48,.34)*sin(23*a-1.22*t)
    d += .043*bell(t-17.5,5)*bell(a-.37,.19)*sin(31*a+1.86*t)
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
    # The pressed front bridges the sternum. The side panels contour the
    # rib cage, then release into the waist darts below the bust line.
    if c > 0:
        span = abs(x)
        rise = t - 26.9 + .038 * (span-7.6)**2
        volume = bell(rise, 8.2 if rise < 0 else 5.58)
        support = 3.73 * bell(span-7.9, 6.25) + 1.69 * bell(x, 4.85)
        y -= volume * support * c
        # Pull the lining taut over the sternum instead of bending the tape
        # independently of the jacket. Pin the throat and waistband.
        tension = ramp(t,6.7,20)*ramp(t,47,28)*ramp(a, .97, .48)
        x -= 1.04*tension
        y -= .51*tension*bell(span,5.9)
        tension = t - 32.4 + .038*(span-8.2)**2
        y += (.18*bell(tension,.73)-.09*bell(tension-1,.8))*bell(span-9.4,4.4)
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
    panel = 1 - .36 * bell(a - _dart(t, a < pi / 2), .036)
    valleys = max(.28, 1 + 1.29 * min(_relief(a, t), 0))
    shoulder_seam = 1 - .43*bell(a-_yoke(t), .026) if t <= 11.52 else 1.
    collar = 1 - .5 * bell(t - 6.7, 1.1)
    shoulder = 1 - .62 * bell(a - pi / 2, .67) * bell(t - 9.8, 3.5)
    facing = 1 - .41*bell(a-.191,.031)*ramp(t,8,12)*ramp(t,46,28)
    return center * arm * panel * collar * shoulder * valleys * shoulder_seam * facing


def _front(x, t, lift):
    drift = (.31 + .22*bell(t-15,4.2))*ramp(t,46,26)
    # The top facing is cut on the bias. Keep the lower end centred on the clasp.
    depth = t + (.143*x - .32 + .021*x*x)*ramp(t,14,9)
    a = asin((x-drift) / _jacket(depth)[0])
    return bodice(a, depth, lift)


def _placket(piece, m):
    # Round over the lip of the placket at the two top corners.
    top = 9
    depths = [top + d for d in (0, .04, .09, .17, .26, .44, .57, .69, .8, .94, 1.13)]
    depths += steps(top + 1.4, 49, 115)
    def edge(t):
        return 3.19 - .34 * (1 - ramp(t, top, top + .39)) - .29 * ramp(t, 30, 46)

    def lip(t, x):
        w = edge(t) - abs(x)
        fold = .099*bell(t-top-.23,.27) - .065*bell(t-top-.71,.12)
        fold += .016*sin(t*6.9+x*1.43)*bell(w-.44,.38)
        return (.078 + ramp(w,0,.125)*(.127+fold) + .046*bell(w-.132,.091)
                - .033*bell(w-.295,.081))

    rows, shade = [], []
    for t in depths:
        w = edge(t)
        selvedge = [w-d for d in (0, .045, .115, .20, .29, .379)]
        cuts = [-x for x in selvedge] + steps(-w + .48, w - .48, 17) + selvedge[::-1]
        rows.append([_front(x, t, lip(t, x)) for x in cuts])
        shade.append([1 - .17*bell(t-top-.71,.13) - .25*bell(abs(x)-w,.092)
                      - .16*bell(abs(x)-w+.29,.06) - .14*bell(t-top,.109)
                      + .018*sin(5*x + .66*t) for x in cuts])
    piece.panel(rows, m.cream, shade=shade)
    for side in (-1, 1):
        piece.panel([[_front(side * edge(t), t, lift) for lift in (-.05, .115)] for t in depths],
                    m.cream, reverse=side == 1)
        piece.stitches([_front(side * (edge(t) - .29), t, lip(t, edge(t)-.29)+.016)
                        for t in depths], m.light_thread, .316, .028)
        piece.cord([_front(side*edge(t), t, .012) for t in depths], m.graphite, .065)
    piece.stitches([_front(x, top+.72, .14) for x in steps(-2.9, 2.9, 18)],
                   m.light_thread, .32, .022)
    piece.panel([[_front(x, top, lift) for x in steps(-edge(top), edge(top), 12)]
                 for lift in (-.055, .115)], m.cream)
    for t in (15.62, 19.52):
        def stripe(x, d):
            y = t + d + (1 - abs(x) / 2.67) * 2.61 + .072*x
            edge_dist = min(2.67-abs(x), d, 1.72-d)
            return _front(x, y, lip(y, x) + .016 + .095*ramp(edge_dist,0,.115))
        span = [-2.67,-2.61] + steps(-2.54, 2.54, 26) + [2.61,2.67]
        heights = (0,.051,.122,.24,.54,.86,1.18,1.48,1.60,1.67,1.72)
        fabric = [[stripe(x, d) for x in span] for d in heights]
        tint = [[.65+.35*ramp(min(2.67-abs(x),d,1.72-d),0,.124) for x in span]
                for d in heights]
        piece.panel(fabric, m.rank, shade=tint)
        for d in (.15, 1.57):
            piece.stitches([stripe(x,d) for x in span[2:-2]],m.russet,.245,.025)
    for side in (-1, 1):
        line = [bodice(side * .022, t, .008) for t in steps(6.7, top + .1, 9)]
        piece.cord(line, m.edge, .05)


def _seams(piece, m):
    stations = steps(6.75, 49, 169)
    for side in (-1, 1):
        for front in (True, False):
            def panel(t, shift, height):
                return bodice(side * (_dart(t, front) + shift / _jacket(t)[0]), t, height)
            levels = steps(11.52,49,150) if front else stations
            felled_seam(piece, m, levels, panel, side < 0)
        def facing(t, shift, height):
            return bodice(side*(_yoke(t)+shift/_jacket(t)[0]),t,height)
        felled_seam(piece,m,steps(6.76,11.52,34),facing,side < 0)
        for end, start, slope in ((_dart(11.52), 11.52, -2.92), (2.52, 7.9, .91)):
            path = [bodice(side * a, start + slope * abs(a - end), .016)
                    for a in steps(end, pi / 2, 30)]
            piece.cord(path, m.graphite, .05)
            piece.stitches([bodice(side*a, start+.21+slope*abs(a-end), .023)
                            for a in steps(end,pi/2,30)], m.thread, .31, .022)
        for t in (9.3, 9.55):
            path = [bodice(side * a, t + 1.25 * (a - 2.53), .012) for a in steps(2.53, pi, 24)]
            if t == 9.3:
                piece.cord(path, m.graphite, .063)
            else:
                piece.stitches(path, m.thread)
    piece.cord([bodice(pi, t, .013) for t in stations], m.graphite, .057)


def tunic(m):
    piece = Piece("Officer • tailored service coat")
    angles = steps(-pi, pi, 224)[:-1]
    stations = steps(6.7, 10, 14)[:-1] + steps(10, 31, 81)[:-1] + steps(31,49,48)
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


def _facing(piece, span, m):
    """Turn the collar lining inward, including the gap behind the placket."""
    rows, shade = [], []
    # The outer turn overlaps the inside wall of the stand. Its inner hem
    # sits inside the moving neck, even when the head turns away.
    for v, inset, drop, ao in (
        (.056, .29, .00, .56), (.065, .43, .00, .56),
        (.087, .62, .03, .52), (.118, .97, .11, .43),
        (.15, 1.45, .25, .34), (.20, 2.05, .41, .28),
        (.30, 3.55, .61, .20), (.94, 3.55, .31, .17),
        (1.02, 1.72, .13, .21), (.995, .28, .05, .32),
    ):
        ring = [_stand(u, v, -inset) - Vector((0, 0, drop)) for u in span]
        rows.append(ring)
        shade.append([ao]*len(ring))
    piece.panel(rows, m.red, wrap=True, closed=True, reverse=True, shade=shade)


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
    _facing(piece, span, m)
    for v in (.06, .931):
        piece.stitches([_stand(u, v) for u in span], m.russet, .37, .015)
    for u in (.012, 1.988):
        piece.stitches([_stand(u, v) for v in steps(.06, .96, 18)], m.russet, .37, .015)
    piece.cord([_stand(u, .995) for u in span], m.graphite, .078)
    piece.cord([_stand(1, v) for v in steps(0, 1, 14)], m.rank, .041)
    piece.finish()
