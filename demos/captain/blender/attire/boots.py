"""Fitted calfskin service boots on a straight, almond-toed riding last."""

from math import acos, cos, sin, pi, copysign

from mathutils import Vector

from wardrobe.geometry import Piece, bell, profile, ramp, steps

from .hardware import plaque


# Chin depth, half-width, front and rear of each section, roundness.
last = profile([
    (105, 6.20, -6.30, 8.00, 1),
    (108, 6.16, -6.22, 7.98, 1),
    (111, 5.91, -5.34, 8.33, 1),
    (115, 5.98, -4.57, 9.42, 1),
    (118, 5.91, -4.05, 9.81, 1),
    (121, 5.51, -3.53, 9.42, 1),
    (126, 4.66, -2.88, 7.87, 1),
    (131, 3.91, -2.38, 6.65, 1),
    (135, 3.52, -2.21, 6.10, 1),
    (137, 3.44, -2.52, 6.07, 1),
    (139, 3.50, -3.34, 6.28, .99),
    (141, 3.64, -4.65, 6.57, .95),
    (143, 3.75, -6.27, 7.04, .91),
    (145, 3.88, -8.92, 7.47, .85),
    (146.5, 4.16, -12.21, 7.61, .83),
    (147.4, 4.39, -15.96, 7.58, .85),
    (148.35, 4.58, -18.34, 7.45, .84),
    (149.35, 4.67, -19.01, 7.33, .82),
    (150.50, 4.66, -19.22, 7.21, .81),
    (151.90, 4.61, -19.18, 7.16, .81),
])


def power(value, exponent):
    return copysign(abs(value)**exponent, value)


def arch(y):
    """Toe spring and shank lift, meeting a level heel seat."""
    return 1.46*ramp(-y, 13.9, 20.9) + 2.87*ramp(y, -8.6, .06)


def local(z, a, off=0):
    width, front, rear, roundness = last(min(z, 151.75))
    s, c = sin(a), cos(a)
    y = (rear + front + (rear - front) * power(s, roundness)) / 2
    shoe = ramp(z, 140, 148)
    # The waist of the shoe is narrower than the ball. Slightly fuller
    # inside edge at the big toe, with no rotation of the foot axis.
    width *= 1 - shoe*(.25*ramp(y, -9, -1) - .14*ramp(y, 1, 6))
    width *= 1 + shoe*(.052*bell(y+11, 3.4) - .105*ramp(-y, 13, 18))
    x = width*power(c, roundness) - .32*shoe*bell(y+14, 3.7)
    x -= .25*bell(z-117, 4.55)*ramp(s, -.6, .54)

    # Fold the front of the ankle in shallow diagonal creases. Keep the
    # leg above it smooth so a long highlight can run down the shaft.
    crease = z + .62*c + .26*sin(3*a)
    folds = (.14*bell(crease-133.1, .92) - .10*bell(crease-134.1, .51)
             + .20*bell(crease-135.4, .68) - .15*bell(crease-136.2, .47)
             + .13*bell(crease-136.9, .66))
    folds *= .22 + .78*ramp(-s, -.66, .98)
    folds += .09*bell(z-139, 3)*ramp(s, 0, 1)*sin(3.1*z-2*c)
    rise = arch(y)*ramp(z, 141, 151.4)
    return Vector((x+c*(folds+off), y+s*(folds+off), -z+rise))


def _shaft(p, m, angles):
    def cuff(a, delta, r):
        # Spanish top, high outside the knee and cut away behind it.
        height = 107.55 - 2.15*bell(a, .94) + .95*sin(a)
        return local(height+delta, a, r)

    edge = ((.39, -.96), (.02, -.32), (0, .07), (.10, .21), (.25, .23),
            (3.44, .15), (3.57, .08), (3.61, -.09))
    p.panel([[cuff(a, z, r) for a in angles] for z, r in edge], m.polish, wrap=True, closed=True)
    p.cord([cuff(a, .2, .20) for a in angles], m.polish, .092, 6, True)
    p.stitches([cuff(a, 3.24, .177) for a in angles+[pi]], m.thread, .46, .017)

    # Bound back seam, twin rows of saddle stitch and a calfskin keeper.
    levels = steps(109, 145, 48)
    def backing(z, w):
        return local(z, pi/2 + w/last(z)[0], .098-.146*(w/.735)**8)

    p.panel([[backing(z, w) for w in steps(-.735, .735, 10)] for z in levels], m.polish)
    for w in (-.52, .52):
        p.stitches([backing(z, w) for z in levels], m.thread, .5, .016)
    p.cord([backing(z, 0) for z in levels], m.graphite, .051, 5)
    plaque(p, m.polish, (0, 8.0, -109.85), (0, 1, 0), 1.64, 2.82, .41, .33)
    plaque(p, m.graphite, (0, 8.38, -110.3), (0, 1, 0), .72, .72, .15, .35)

    # Polished counter wrapped up the heel, with a swept edge into the vamp.
    def counter(a, t, r):
        top = 144.1 + 6.96*(1-sin(a))**1.45
        return local(top+(151.84-top)*t, a, r)

    back = steps(.035, pi-.035, 44)
    section = ((0,-.03), (.016,.058), (.05,.1), (.32,.096), (.66,.08), (1,.06))
    p.panel([[counter(a, t, r) for a in back] for t,r in section], m.polish)
    p.stitches([counter(a, .082, .106) for a in back], m.thread, .44, .016)


def _strap(p, m, angles):
    # Sloping spur strap follows the instep. Feed it through a small
    # rectangular frame on the outside, with a pin and adjacent keeper.
    def point(a, q, r):
        return local(139.52-1.02*sin(a)+q, a, r)

    edge = ((-.86, -.05), (-.86, .108), (-.81, .19), (-.7, .21),
            (.7, .21), (.81, .19), (.86, .108), (.86, -.05))
    p.panel([[point(a, q, r) for a in angles] for q, r in edge], m.polish, wrap=True, closed=True)
    for q in (-.62, .62):
        p.stitches([point(a, q, .226) for a in angles+[pi]], m.thread, .45, .015)
    for material, x, w, h, depth, radius in (
            (m.graphite, 3.41, 2.82, 2.12, .41, .25),
            (m.steel, 3.79, 2.74, 2.06, .11, .23),
            (m.polish, 3.87, 2.39, 1.66, .092, .13),
            (m.graphite, 3.94, .26, 1.88, .115, .11)):
        plaque(p, material, (x, 1.51, -139.56), (1, 0, 0), w, h, depth, radius)
    plaque(p, m.steel, (3.98, .98, -139.58), (1, 0, 0), 1.21, .13, .105, .06)
    rows = [[point(a, q, r) for a in steps(.39, .51, 4)]
            for q,r in ((-.93, .04),(-.91,.31),(-.8,.38),(.8,.38),(.91,.31),(.93,.04))]
    p.panel(rows, m.polish, closed=True)


def _toe(p, m):
    # Cut the polished toe across the vamp. Solve for the seam angle on
    # each section so both edges meet on the same transverse plane.
    depth = 146.28
    seam_y = last(depth)[1]
    def cap(z, u):
        _, front, rear, exponent = last(z)
        span = acos(min(1, ((rear+front-2*seam_y)/(rear-front))**(1/exponent)))
        a = -pi/2 + span*u
        rise = .073 * ramp(z, 150.8, 147.6)
        return local(z,a,.059) + Vector((0,0,rise))

    levels = [depth+.001+(151.6-depth)*t**1.63 for t in steps(0,1,25)]
    p.panel([[cap(z, u) for u in steps(-1,1,26)] for z in levels], m.polish)
    line = [cap(z,-1) for z in reversed(levels)] + [cap(z,1) for z in levels]
    p.cord(line,m.polish,.068,6)
    p.stitches([v+Vector((0,-.193,0)) for v in line],m.thread,.43,.017)


_ANGLES = steps(-pi, pi, 56)[:-1]
_OUTSOLE = ((151.7,.23),(151.84,.33),(152.1,.34),(152.2,.29),
            (152.78,.26),(152.94,.19),(153,.096))
_HEEL_CAP = ((152.34,.915),(152.43,.936),(152.83,.934),(153,.902))


def contact_profile():
    """Lateral silhouette samples before the foot's side-dependent Y shift."""
    for z, off in _OUTSOLE:
        for a in _ANGLES:
            _, y, h = local(z, a, off)
            yield y,h
    for z,scale in _HEEL_CAP:
        yield 3.64+3.66*scale+.13, -z


def _sole(p, m, angles):
    # Continuous welt follows the full last around the elevated arch.
    def band(stations, material, closed=False):
        rows = [[local(z, a, off) for a in angles] for z,off in stations]
        p.panel(rows, material, wrap=True, ends=not closed, closed=closed)

    band(((151.36,-.05),(151.41,.16),(151.48,.34),(151.71,.35),
          (151.78,.28),(151.8,-.08)), m.polish, True)
    p.stitches([local(151.44, a, .226) for a in angles+[pi]], m.thread, .46, .02)
    band(_OUTSOLE, m.rubber)
    band(((151.85,.306),(151.88,.36),(152.04,.36),(152.08,.32)), m.black, True)

    def heel(z, scale, inset):
        result = []
        for a in angles:
            y = power(sin(a), .51 if sin(a)>0 else .24)
            width = (3.53-.34*ramp(y, -.45, .5))*scale
            y = 3.64 + 3.66*scale*y + inset
            x = width*power(cos(a), .81 if sin(a)>0 else .42)
            result.append(Vector((x, y, -z)))
        return result

    section = ((149.68, .97, 0), (150.13, 1, 0), (150.21, 1, 0),
               (150.36, .993, .03),(152.27, .932, .13),(152.42, .928, .13))
    p.panel([heel(*s) for s in section], m.black, wrap=True, ends=True)
    for z in (150.65,151.15,151.65,152.15):
        p.cord(heel(z, .986-(z-150.65)*.028, .085), m.polish, .037, 4, True)
    p.panel([heel(z, s, .13) for z,s in _HEEL_CAP], m.rubber, wrap=True, ends=True)


def make(side, m):
    p = Piece("Boot | " + ("starboard" if side < 0 else "port"))
    angles = _ANGLES
    levels = steps(108.75, 129, 12)[:-1]+steps(129, 142, 31)[:-1]+steps(142, 151.8, 29)
    p.panel([[local(z,a) for a in angles] for z in levels], m.black, wrap=True,
            shade=[[1-.33*bell(z-111, 1.4)-.23*bell(z-139.52,1.04)
                    -.34*bell(z-151.6, .74) for _ in angles] for z in levels])
    _shaft(p, m, angles)
    _strap(p, m, angles)
    _toe(p, m)
    _sole(p, m, angles)

    # Bring each cuff under its trouser hem. Keep the entire shoe facing
    # straight forward below the ankle, including the heel and welt.
    for i, (x, y, z) in enumerate(p.points):
        center = 10.8 + 1.7*ramp(-z, 108, 140)
        p.points[i] = (side*(center+x), y-.42*side, z)
    if side < 0:
        p.faces = [face[::-1] for face in p.faces]
    p.finish()
