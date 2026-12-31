"""The engine bay: assemblies of the W16, the carbon structure around it and the cover above."""
import numpy as np

from kernel.curves import ellipse, rounded, unit
from kernel.mesh import Mesh, grid, join, offset, vertex_normals
from kernel.solids import box, cap, extrude, frame, lathe, rounded_rect, tube

from . import ancillaries, block, breathing, crank, gearbox
from .fittings import studs
from .kit import Caster

# Every assembly of the engine and how far it moves when the car is taken apart, on the left side.
PAIRS = {'Head': ('Engine', (175, 0, 175)), 'Cam cover': ('Head.L', (125, 0, 125)), 'Valve gear': ('Head.L', (42, 0, 42)), 'Manifold': ('Engine', (16, 0, 330)),
         'Charge cooler': ('Engine', (215, 0, 450)), 'Bend': ('Engine', (90, 330, 400)), 'Air filter': ('Engine', (400, 0, 420)),
         'Turbo': ('Engine', (330, -30, -40)), 'Exhaust': ('Engine', (170, 250, -120))}
SINGLE = {'Internals': ('Engine', (0, 0, 0)), 'Block': ('Engine', (0, 0, 0)), 'Sump': ('Engine', (0, 0, -255)), 'Ancillaries': ('Engine', (0, 380, 90)),
          'Reservoirs': ('Engine', (0, 470, 330)), 'Oil system': ('Chassis', (430, 0, 120)), 'Hydraulics': ('Chassis', (-430, 0, 120)),
          'Plumbing': ('Chassis', (0, 0, 0)), 'Gearbox': ('Chassis', (0, 0, 0))}


def assemblies(car):
    for name, (parent, way) in PAIRS.items():
        car.pair(name, parent=parent, explode=way)
    for name, (parent, way) in SINGLE.items():
        car.joint(name, parent=parent, explode=way)


def bay(car, shell):
    """Two tapered carbon members, the panel that joins them behind the engine, and the closing panels.

    Bugatti leaves out any brace above the engine, so that it can be seen.
    """
    for side, sx in (('L', 1), ('R', -1)):
        # Drawn as (distance along the car, height). The holes show the intake ducts behind them.
        outline = rounded(np.array([(1843, 300), (1843, 900), (2100, 870), (2600, 844), (2912, 806), (2912, 676), (2560, 640), (2330, 500), (2120, 330)], float), [20, 14, 60, 60, 16, 30, 60, 60, 60])
        slot = rounded_rect(236, 104, 52, 8, (2040, 668))
        holes = [slot, ellipse(38, 38, 32, (1892, 520)), ellipse(30, 30, 28, (2230, 560)), ellipse(26, 26, 24, (2400, 690))]
        turn = np.array([[0, 0, 1.0], [1, 0, 0], [0, 1, 0]])
        plate = extrude(outline, 14, 2, 1, holes=holes).turn(turn).move((492 if sx > 0 else -506, 0, 0))
        rims = [tube(np.column_stack([np.full(len(h), sx * 499.0), h]), 9, 8, closed=True) for h in holes]
        car.add('Bay | Member.' + side, join([plate, *rims]), 'Carbon')
        y = np.linspace(1843, 2912, 30)
        top = np.interp(y, [1843, 2100, 2600, 2912], [900, 870, 844, 806])
        lip = np.array([np.column_stack([np.full(30, sx * x), y, top + dz]) for x, dz in ((466, -8), (466, 0), (470, 3), (512, 3))])
        g = grid(lip)
        car.add('Bay | Lip.' + side, g.two_sided(1.2), 'Carbon')
        car.add('Bay | Member bolts.' + side, studs([(sx * 480, q, np.interp(q, y, top) + 3) for q in np.linspace(1880, 2880, 11)], (0, 0, 1), 5, 4), 'Metal | Steel')
        # Ledge that closes the gap from the member to the quarter panels.
        ledge = np.array([[(sx * x, y0, z) for y0 in (1838, 2300, 2700, 2962)] for x, z in ((506, 848), (560, 852), (640, 868))], float)
        g = grid(ledge)
        car.add('Bay | Ledge.' + side, g if g.n[:, 2].mean() > 0 else g.flip(), 'Trim | Black')
    panel = rounded(np.array([(-496, 660), (-300, 560), (-210, 470), (210, 470), (300, 560), (496, 660), (496, 806), (300, 772), (-300, 772), (-496, 806)], float), 26)
    window = rounded(np.array([(-190, 530), (190, 530), (210, 700), (-210, 700)], float), 30)
    fore = np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]])
    car.add('Bay | Cross panel', extrude(panel, 12, 2, 1, holes=[window]).turn(fore).move((0, 2926, 0)), 'Carbon')
    # Heat shield, open over the gearbox and behind the window.
    arch = [(176 * np.cos(t), 350 + 176 * np.sin(t)) for t in np.radians(np.linspace(8, 172, 18))]
    shield = np.array([(-640, 300), *[(x, z) for x, z in arch[::-1]], (640, 300), (642, 420), (636, 1040), (560, 1108), (-560, 1108), (-636, 1040), (-642, 420)], float)
    hole = rounded([(-274, 986), (274, 986), (292, 1122), (-292, 1122)], 22)
    hole = np.minimum(hole, [1e9, 1100])
    car.add('Bay | Heat shield', extrude(shield, 6, 0, holes=[hole]).turn(fore).move((0, 1842, 0)), 'Trim | Black')
    foil = [extrude(rounded(np.array([(sx * 60, 560), (sx * 330, 560), (sx * 330, 930), (sx * 60, 930)][::sx], float), 26), 4, 1.5, 1).turn(np.array([[-1.0, 0, 0], [0, 0, 1], [0, 1, 0]])).move((0, 1842, 0))
            for sx in (1, -1)]
    car.add('Bay | Foil', join(foil), 'Metal | Heat')
    floor = np.array([(-600, 1840, 176), (600, 1840, 176), (600, 2980, 176), (-600, 2980, 176)], float)
    car.add('Bay | Floor', cap(floor, (0, 0, 1)), 'Trim | Chassis')
    subframe(car)


def subframe(car):
    """Stainless triangles beside the engine, ending in the carrier of the rear axle."""
    bar = lambda points, w=30, h=34: _beam(points, w, h)
    parts = []
    for sx in (1, -1):
        parts += [bar([(sx * 466, 1850, 206), (sx * 452, 2200, 210), (sx * 412, 2530, 226)]), bar([(sx * 466, 1850, 300), (sx * 460, 2150, 268), (sx * 412, 2530, 232)]),
                  bar([(sx * 462, 2030, 210), (sx * 462, 2030, 282)], 26, 26)]
        for z in (222, 478):
            parts.append(bar([(sx * 336, 2520, z), (sx * 336, 2900, z)], 28, 30))
        for y in (2532, 2638, 2796, 2886):
            parts.append(bar([(sx * 336, y, 222), (sx * 336, y, 478)], 26, 26))
        parts.append(bar([(sx * 336, 2532, 226), (sx * 412, 2530, 226)], 28, 30))
    parts += [bar([(-336, 2886, 478), (336, 2886, 478)], 28, 34), bar([(-336, 2886, 222), (-200, 2886, 196), (200, 2886, 196), (336, 2886, 222)], 26, 26)]
    car.add('Bay | Subframe', join(parts), 'Metal | Cast')


def _beam(points, w, h):
    """Welded box section through a line of corners."""
    p = np.array(points, float)
    parts = []
    for a, b in zip(p[:-1], p[1:]):
        d = b - a
        up = (0, 1, 0) if abs(unit(d)[1]) < .5 else (0, 0, 1)
        parts.append(box((w, h, np.linalg.norm(d) + 6), 3, 1).turn(frame(d, up)).move((a + b) / 2))
    return join(parts)


def cover(car, shell):
    """Inside of the lifting engine cover, its frame, and the fairings on its rear edge."""
    pivot = (0, 1858, 1146)
    car.joint('Deck', pivot=pivot, axis=(1, 0, 0), kind='hinge', travel=(0, 46), label='Engine cover', explode=(0, 200, 1330))
    skin = shell.deck()
    inner = offset(skin, -20)
    inner = Mesh(inner.v, inner.f, vertex_normals(inner.v, inner.f)).flip()
    car.add('Engine cover | Liner', inner, 'Carbon', 'Deck')
    gas_struts(car, skin)


def gas_struts(car, skin):
    """Telescoping stays: a cylinder on the bay rim and a rod under the cover, each aimed at the other."""
    low = np.array([600.0, 2700, 880])
    high = Caster(skin).from_above([(604, 2250)])[0][0] - [0, 0, 34]
    car.pair('Strut base', pivot=tuple(low), kind='aim', target='Strut rod.L')
    car.pair('Strut rod', parent='Deck', pivot=tuple(high), kind='aim', target='Strut base.L')
    d = unit(high - low)
    length = np.linalg.norm(high - low)
    cylinder = lathe([(0, 0), (0, 9), (6, 11), (350, 11), (356, 9), (357, 0)], 28, 'z')
    rod = lathe([(-(length - 24), 0), (-(length - 24), 5), (0, 5), (0, 0)], 22, 'z')
    ball = lathe([(9 * np.sin(t), 9 * np.cos(t)) for t in np.linspace(-np.pi / 2, np.pi / 2, 15)], 24, 'z')
    turn = frame(d, (1, 0, 0))
    car.add('Engine cover | Strut cylinder', cylinder.turn(turn).move(low), 'Trim | Gloss', 'Strut base', both=True)
    car.add('Engine cover | Strut rod', rod.turn(turn).move(high), 'Metal | Polished', 'Strut rod', both=True)
    # Ball studs on small plates, one screwed to the bay ledge and one to the cover.
    stud = lambda at, face: join([ball.move(at), tube([at, at + face * 14], 4.5, 14)])
    down, up = np.array([0, 0, -1.0]), np.array([0, 0, 1.0])
    foot = join([stud(low, down), box((34, 46, 5), 2, 1, low + [0, 0, -16])])
    head = join([stud(high, up), box((34, 46, 5), 2, 1, high + [0, 0, 14])])
    car.add('Bay | Strut foot', foot, 'Metal | Steel', both=True)
    car.add('Engine cover | Strut head', head, 'Metal | Steel', 'Deck', both=True)


def build(car, shell):
    assemblies(car)
    block.build(car)
    crank.build(car)
    breathing.build(car)
    ancillaries.build(car)
    gearbox.build(car)
    bay(car, shell)
    cover(car, shell)
