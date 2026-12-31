"""Horseshoe grille, front intakes, headlamps and the engine-turned details around them."""
import numpy as np

from kernel.curves import ellipse, path, unit
from kernel.mesh import grid, hem, join, offset, trim
from kernel.solids import box, cap, extrude, lathe, place, rotation, sweep, text
from shape import blueprint as bp
from shape.fields import above, outboard, shape
from shape.panels import CUT, EDGE

from .kit import Caster, emblem, expanded_metal

INNER_INTAKE = [(309, 330), (306, 290), (312, 258), (340, 246), (450, 243), (560, 244), (680, 250), (742, 261),
                (783, 286), (799, 322), (793, 362), (768, 387), (728, 399), (640, 401), (480, 400), (372, 396),
                (338, 380), (318, 356)]
LAMPS = [(545, 613, 50, 37), (672, 612, 36, 36), (771, 607, 27, 27)]


def _polar(points, centre, angles):
    """Radius of a star-shaped outline at given bearings."""
    d = np.asarray(points, float) - centre
    a, r = np.arctan2(d[:, 1], d[:, 0]), np.hypot(*d.T)
    k = np.argsort(a)
    return np.interp(angles, a[k], r[k], period=2 * np.pi)


class Nose:
    """The bare front surface, extended smoothly across its openings."""

    def __init__(self, shell):
        half = shell.sheet['nose']
        self.cast = Caster(half, half.mirror())

    def __call__(self, xz, back=0.0):
        p, n = self.cast.from_front(xz)
        p[:, 1] += back
        return p, n


def horseshoe(car, nose):
    ring = lambda pts: path(bp.front([*pts, *[(-x, z) for x, z in pts[::-1] if x > 0]]), n=400, closed=True)
    outer, mouth = ring(bp.HORSESHOE), ring(bp.HORSESHOE_MOUTH)
    centre = np.array([0, float(bp.fit_z(395))])
    a = np.linspace(-np.pi, np.pi, 220, endpoint=False)
    ro, rm = _polar(outer, centre, a) - 2.5, _polar(mouth, centre, a)
    ray = np.stack([np.cos(a), np.sin(a)], 1)
    # A small keel rises in the middle of the lower edge.
    keel = 15 * np.exp(-(rm * ray[:, 0] / 8.5) ** 2) * (ray[:, 1] < 0)
    rm = rm - keel
    share = [0, 0, .03, .09, .18, .27, .35, .41, .44, .47, .60, .76, .90, 1.0, 1.02]
    proud = [-14, 0, 8, 13.5, 16.5, 16, 12.5, 7, 4, .5, -11, -25, -37, -45, -58]
    rows = []
    for t, h in zip(share, proud):
        xz = centre + ray * (ro + (rm - ro) * t)[:, None]
        p, _ = nose(xz, -h)
        rows.append(p)
    rows = np.array(rows)
    # Smooth the ray-cast depth along the ring before shading it.
    for _ in range(3):
        rows[..., 1] = (np.roll(rows[..., 1], 1, 1) + 2 * rows[..., 1] + np.roll(rows[..., 1], -1, 1)) / 4
    bead = grid(rows[:9], wrap_u=True)
    band = grid(rows[8:], wrap_u=True)
    front = lambda m: m if m.n[:, 1].mean() < 0 else m.flip()
    car.add('Horseshoe | Bead', front(bead), 'Metal | Polished')
    car.add('Horseshoe | Band', front(band), 'Metal | Satin')

    edge = centre + ray * (rm + 7)[:, None]
    net = expanded_metal(edge, lambda q: nose(q, 45), 21, 9.6, 2.3, 2.2, slack=5)
    car.add('Horseshoe | Mesh', net, 'Metal | Mesh')
    back = nose(edge, 95)[0]
    flat = np.column_stack([back[:, 0], np.full(len(back), float(bp.fit_y(-655))), back[:, 2]])
    car.add('Horseshoe | Shroud', join([cap(flat, (0, -1, 0)), grid(np.array([rows[-1], flat]), wrap_u=True).two_sided()]),
            'Trim | Black')
    radiator(car, -690, 190, 560, 180)
    badge(car, nose)


def radiator(car, y, low, high, half):
    """Fine cooling fins just visible through the mesh."""
    y = float(bp.fit_y(y))
    fins = [box((2 * half, 10, 2.2), .6, 1, (0, y + 6, z)) for z in np.arange(low, high, 11)]
    tubes = [box((5, 8, high - low), .8, 1, (x, y + 9, (low + high) / 2)) for x in np.linspace(-half, half, 9)]
    car.add('Radiator', join(fins + tubes), 'Trim | Chassis')


def badge(car, nose):
    """The red enamel oval with raised lettering."""
    p, n = nose(bp.front([(0, 508)]), 38)
    p, n = p[0], unit(n[0] * [0, 1, 1])
    stand = lambda m: place(m, p, n)
    car.add('Badge | Rim', stand(extrude(ellipse(46, 23.5, 72), 5.5, 1.6)), 'Metal | Satin')
    car.add('Badge | Field', stand(extrude(ellipse(42.5, 20.2, 72), 6.4, .5).move((0, 0, 0))), 'Badge | Enamel')
    word = text('BUGATTI', 17.5, 1.1, .018, .12, 1.02, stretch=.86)
    car.add('Badge | Name', stand(word.move((0, -2.6, 6.3))), 'Badge | White')
    car.add('Badge | Cipher', stand(emblem(8.2, .7, .1).move((0, 10.6, 6.3))), 'Trim | Black')
    dots = np.linspace(0, 2 * np.pi, 56, endpoint=False)
    beads = join([lathe([(0, .75), (.6, .55), (.8, 0)], 8, 'z').move((44.3 * np.cos(t), 21.9 * np.sin(t), 5.4))
                  for t in dots])
    car.add('Badge | Beading', stand(beads), 'Badge | White')


def intakes(car, nose):
    outer = path(bp.front(bp.INTAKE), n=150, closed=True)
    inner = path(bp.front(INNER_INTAKE), n=150, closed=True)
    centre = bp.front([(535, 322)])[0]
    a = np.linspace(-np.pi, np.pi, 150, endpoint=False)
    ray = np.stack([np.cos(a), np.sin(a)], 1)
    ro, ri = _polar(outer, centre, a) - EDGE - 1.5, _polar(inner, centre, a)
    rows = []
    for t, back in ((0, 1.5), (.10, 8), (.35, 24), (.70, 42), (1, 54), (1.0, 120)):
        rows.append(nose(centre + ray * (ro + (ri - ro) * t)[:, None], back)[0])
    duct = grid(np.array(rows), wrap_u=True)
    if duct.n[:, 1].mean() > 0:
        duct = duct.flip()
    car.add('Intake | Duct', duct, 'Paint | Primary', both=True)
    edge = centre + ray * (ri + 5)[:, None]
    net = expanded_metal(edge, lambda q: nose(q, 50), 20, 9.2, 2.2, 2.0, slack=4)
    car.add('Intake | Mesh', net, 'Metal | Mesh', both=True)
    back = nose(edge, 118)[0]
    flat = np.column_stack([back[:, 0], back[:, 1], back[:, 2]])
    lid = grid(np.array([flat, flat.mean(0) + (flat - flat.mean(0)) * .02]), wrap_u=True)
    car.add('Intake | Back', lid if lid.n[:, 1].mean() < 0 else lid.flip(), 'Trim | Black', both=True)


# Headlamps ------------------------------------------------------------------------------

def headlamps(car, shell, nose):
    lamp = shape(bp.LAMP, 'front', smooth=True)
    clear = shell.cut('nose', (outboard, CUT + .4), (lamp, CUT + .4), (above(bp.FENDER_SEAM), CUT + .4))
    car.add('Lamp | Lens', join([clear, hem(clear, 1.6, 6)]), 'Glass | Lens', both=True)
    walls = hem(clear, .8, 64)
    car.add('Lamp | Case', walls.two_sided(.3), 'Trim | Gloss', both=True)

    tubes = [bp.front([(x, z)])[0] for x, z, _, _ in LAMPS]

    def around(m):
        gaps = [np.hypot((m.v[:, 0] - c[0]) / (rx + 7), (m.v[:, 2] - c[1]) / (rz + 7)) * 40 - 40
                for c, (_, _, rx, rz) in zip(tubes, LAMPS)]
        return -np.min(gaps, axis=0)

    floor = offset(clear, -36)
    bezel = trim(floor, around, 0, 1, 10)
    car.add('Lamp | Bezel', join([bezel, hem(bezel, 1.5, 22)]), 'Metal | Satin', both=True)
    aim = rotation((1, 0, 0), -4) @ rotation((0, 0, 1), 9) @ np.array([0, -1.0, 0])
    for k, ((_, _, rx, rz), c) in enumerate(zip(LAMPS, tubes)):
        p, _ = nose([c], 24)
        stretch = np.diag([rx / rz, 1, 1])
        put = lambda m: place(m, (0, 0, 0), aim).turn(stretch).move(p[0])
        r = rz
        ring = lathe([(-26, r + 1), (-2, r + 4), (2, r + 5.5), (5, r + 3), (4, r), (-3, r - 2)], 64, 'z')
        car.add(f'Lamp | Ring {k + 1}', put(ring), 'Metal | Polished', both=True)
        if k == 2:
            cup = lathe([(-34, 0), (-32, r * .5), (-20, r * .86), (-3, r - 2)], 48, 'z').flip()
            car.add('Lamp | Turn cup', put(cup), 'Metal | Satin', both=True)
            ribs = [box((2 * np.sqrt(max((r - 5) ** 2 - h * h, 1)), 1.8, 3), .6, 1, (0, h, -5))
                    for h in np.arange(-r + 7, r - 5, 3.6)]
            car.add('Lamp | Turn', put(join(ribs)), 'Light | Turn', both=True)
            continue
        depth = 52 if k == 0 else 40
        s = np.linspace(0, 1, 14)
        bowl = lathe([(-depth + (depth - 3) * t ** 2, r * (.26 + .72 * t)) for t in s], 72, 'z', sharp=80).flip()
        car.add(f'Lamp | Reflector {k + 1}', put(bowl), 'Metal | Polished', both=True)
        if k == 0:
            bulb = lathe([(-depth, 9), (-18, 9), (-11, 7.4), (-7, 4), (-6, 0)], 32, 'z')
            hood = lathe([(-9, 10.5), (-4, 11), (1, 9), (3.5, 4.5), (4, 0)], 32, 'z')
            legs = [box((2 * (r - 5), 2.4, 1.6), .5, 1, (0, 0, -7)).turn(rotation((0, 0, 1), t)) for t in (30, 90, 150)]
            car.add('Lamp | Bulb', put(bulb), 'Light | Head', both=True)
            car.add('Lamp | Bulb shield', put(join([hood, *legs])), 'Metal | Polished', both=True)
        else:
            q = np.linspace(0, np.pi / 2, 12)
            ball = lathe([(-16 + 21 * np.sin(t), r * .74 * np.cos(t)) for t in q], 56, 'z', sharp=80)
            car.add('Lamp | Projector', put(ball), 'Glass | Lens', both=True)
            car.add('Lamp | Projector core', put(lathe([(-24, r * .70), (-15, r * .64), (-13, 0)], 40, 'z')),
                    'Light | Head', both=True)
            car.add('Lamp | Projector collar', put(lathe([(-26, r * .96), (-15, r * .92), (-13, r * .80),
                                                          (-17, r * .72)], 56, 'z')), 'Trim | Gloss', both=True)

    # Slim light bar along the foot of the lamp, interrupted by the washer cover.
    bars, rails = [], []
    for x0, x1 in ((420, 561), (665, 820)):
        line_ = lambda grow, n: bp.front(np.column_stack([np.linspace(x0 - grow, x1 + grow, n), np.full(n, 557.0)]))
        bars.append(sweep(nose(line_(0, 40), 17)[0], [(-1.5, -2.2), (1.5, -2.2), (1.5, 2.2), (-1.5, 2.2)], up=(0, 0, 1)))
        rails.append(sweep(nose(line_(4, 40), 20)[0], [(-1.5, -6), (1.5, -6), (1.5, 6), (-1.5, 6)], up=(0, 0, 1)))
    car.add('Lamp | Light bar', join(bars), 'Light | Day', both=True)
    car.add('Lamp | Light bar rail', join(rails), 'Trim | Gloss', both=True)
    t = np.radians(np.linspace(0, 180, 40))
    # A pointed arch, like the real cover, rather than a half disc.
    rim = bp.front(np.column_stack([613 + 43 * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** 1.12, 546.5 + 40 * np.sin(t) ** 1.18]))
    rows = []
    for k, back in ((1.0, 12), (.99, 4), (.93, 1.5), (.7, -.8), (.4, -1.6), (.02, -1.8)):
        mid = np.array([rim[:, 0].mean(), rim[0, 1]])
        rows.append(nose(mid + (rim - mid) * k, back + 2.4)[0])
    dome = grid(np.array(rows))
    car.add('Lamp | Washer cover', dome if dome.n[:, 1].mean() < 0 else dome.flip(), 'Metal | Satin', both=True)


def build(car, shell):
    nose = Nose(shell)
    horseshoe(car, nose)
    intakes(car, nose)
    headlamps(car, shell, nose)
