"""The W16 in its bay: charge coolers, inlet tubes, heads, four turbochargers, exhaust."""
import numpy as np

from kernel.curves import ellipse, path, rounded, unit
from kernel.mesh import Mesh, autosmooth, grid, join, offset, vertex_normals
from kernel.solids import box, cap, extrude, frame, lathe, place, rotation, rounded_rect, text, tube

from .kit import Caster, bolt, emblem

# Lettering is laid out to be read from behind the car: right is -X, up is -Y.
READ = np.array([[-1.0, 0, 0], [0, -1, 0], [0, 0, 1]])
ORIGIN = np.array([0.0, 2235.0, 948.0])


def _solid(m, centre):
    return m if ((m.v - centre) * m.n).sum() > 0 else m.flip()


def _pose(sx):
    """Plenum frame: leaning outwards and falling a little towards the tail."""
    return rotation((0, 1, 0), sx * 7) @ rotation((1, 0, 0), -2.4), ORIGIN + [sx * 222, 0, 0]


def plenum(car, side, sx):
    turn, at = _pose(sx)
    put = lambda m: m.turn(turn).move(at)
    # Sections along the car: rounded box that necks down into a round outlet.
    stations = [(-246, 48, 26, 3.0, -40), (-243, 62, 44, 3.6, -40), (-232, 73, 56, 4.5, -40), (-205, 79, 63, 5.5, -41),
                (-120, 81, 65, 6, -42), (60, 81, 65, 6, -42), (130, 80, 64, 5.4, -43), (172, 76, 61, 4, -46), (208, 67, 57, 2.6, -52),
                (236, 58, 54, 2.0, -58), (262, 55, 52, 2.0, -62), (276, 55, 52, 2.0, -64)]
    rings = [np.column_stack([ellipse(w, h, 64, (0, dz), power=p)[:, 0], np.full(64, y), ellipse(w, h, 64, (0, dz), power=p)[:, 1]])
             for y, w, h, p, dz in stations]
    body = _solid(grid(np.array(rings), wrap_u=True), (0, 0, -45))
    front = cap(rings[0], (0, -1, 0))
    car.add('Charge cooler | Housing.' + side, put(join([body, front])), 'Metal | Cast')
    lip = lathe([(272, 50), (270, 57), (276, 60), (284, 60), (288, 57), (286, 50), (262, 48)], 56, 'y')
    car.add('Charge cooler | Outlet.' + side, put(_solid(lip.move((0, 0, -64)), (0, 276, -64))), 'Metal | Satin')
    car.add('Charge cooler | Bore.' + side, put(cap(np.column_stack([ellipse(52, 50, 40)[:, 0], np.full(40, 270), ellipse(52, 50, 40)[:, 1] - 64]), (0, 1, 0))), 'Trim | Black')

    # Machined frame around a perforated insert with two moulded ribs.
    top = 23.0
    frame_ = extrude(rounded_rect(124, 262, 14), 7, 2.2, holes=[rounded_rect(99, 232, 6)]).move((0, -58, top - 1))
    car.add('Charge cooler | Frame.' + side, put(frame_), 'Metal | Satin')
    insert = extrude(rounded_rect(101, 234, 6), 3, .4).move((0, -58, top - 2))
    ribs = [tube(path([(x, -166, top + 1), (x, -150, top + 6), (x, -60, top + 4), (x, 52, top + 1)], n=24), np.interp(np.linspace(0, 1, 24), [0, .10, .22, 1], [10, 13, 7, 6]), 16) for x in (-17, 17)]
    car.add('Charge cooler | Insert.' + side, put(join([insert, *ribs])), 'Metal | Graphite')
    i, j = np.meshgrid(np.arange(-7, 8), np.arange(-17, 18))
    dots = np.column_stack([(i + (j % 2) * .5).ravel() * 6.6, j.ravel() * 6.4 - 58])
    keep = (np.abs(dots[:, 0]) < 45) & (np.abs(np.abs(dots[:, 0]) - 17) > 9) & (np.abs(dots[:, 1] + 58) < 108)
    disc = np.column_stack([ellipse(2.2, 2.2, 7), np.zeros(7)])
    holes = join([cap(disc + [x, y, top + 1.2], (0, 0, 1)) for x, y in dots[keep]])
    car.add('Charge cooler | Perforation.' + side, put(holes), 'Trim | Black')
    corners = [(-52, -204), (52, -204), (-66, 112), (66, 112)]
    screws = [bolt(6.4, 6).move((x, y, 18.5 if y < 0 else 15.5)) for x, y in corners]
    bosses = [lathe([(-14, 11), (0, 11), (2, 9.4), (2, 0)], 24, 'z').move((x, y, 18.5 if y < 0 else 15.5)) for x, y in corners]
    car.add('Charge cooler | Screws.' + side, put(join(screws)), 'Metal | Steel')
    car.add('Charge cooler | Bosses.' + side, put(join(bosses)), 'Metal | Cast')

    # Name tablet: EB on the left bank, 16.4 on the right.
    tablet = extrude(rounded_rect(78, 40, 5), 5, 1.4, holes=[rounded_rect(68, 30, 3)]).move((0, 108, top - 1.5))
    car.add('Charge cooler | Tablet.' + side, put(tablet), 'Metal | Satin')
    car.add('Charge cooler | Tablet field.' + side, put(extrude(rounded_rect(69, 31, 3), 1).move((0, 108, top - .3))), 'Trim | Black')
    mark = emblem(25, 3.2, .4) if sx > 0 else text('16\u00b74', 31, 3.2, .022, .3, 1.02, stretch=.98)
    car.add('Charge cooler | Name.' + side, put(mark.turn(READ).move((0, 108, top + .6))), 'Metal | Satin')
    for x in (-38, 34):
        a = at + turn @ np.array([x, -238, -36])
        hose = path([a, a + [0, -44, 2], a + [sx * 6, -92, -14], a + [sx * 14, -128, -70]], n=24)
        car.add(f'Coolant hose {side}{"ab"[x > 0]}', tube(hose, 23, 20), 'Rubber | Seal')
        clip = lathe([(-9, 23.5), (-9, 26), (9, 26), (9, 23.5)], 28, 'z')
        car.add(f'Hose clip {side}{"ab"[x > 0]}', place(clip, a + [0, -24, 1], (0, -1, .05)), 'Metal | Steel')


def inlet_tubes(car):
    """Twin graphite runners down the middle, with their bolted valley."""
    for side, sx in (('L', 1), ('R', -1)):
        x, z = sx * 66, 934
        t = np.linspace(0, np.pi / 2, 8)
        nose = [(1978 - 30 * np.cos(a) + 0, 50 * np.sin(a)) for a in t]
        body = lathe([*nose, (1984, 50), (2470, 50), (2476, 48)], 56, 'y', sharp=60).move((x, 0, z))
        car.add('Inlet tube | Runner.' + side, _solid(body, (x, 2200, z)), 'Metal | Graphite')
        collar = lathe([(2440, 51), (2440, 60), (2443, 62), (2476, 62), (2479, 60), (2479, 55), (2500, 55), (2500, 66), (2504, 69), (2544, 69), (2548, 66), (2548, 50)], 56, 'y', sharp=28)
        car.add('Inlet tube | Collar.' + side, _solid(collar.move((x, 0, z)), (x, 2490, z)), 'Metal | Cast')
        ears, screws = [], []
        for a in np.radians((38, 142, 90)):
            c = np.array([x + 66 * np.cos(a), 2459, z + 66 * np.sin(a)])
            ears.append(lathe([(-17, 0), (-17, 10), (17, 10), (17, 0)], 20, 'y').move(c))
            screws.append(place(bolt(5.4, 5), c + [0, 17, 0], (0, 1, 0)))
        car.add('Inlet tube | Ears.' + side, join(ears), 'Metal | Cast')
        car.add('Inlet tube | Ear screws.' + side, join(screws), 'Metal | Steel')
        # Gussets that hand each cylinder's runner to the tube, with their cap screws.
        gussets, bolts = [], []
        for y in np.linspace(2030, 2420, 8) + (0 if sx > 0 else 24):
            plate = rounded([(0, -17), (22, -5), (22, 5), (0, 17)], 3)
            gussets.append(extrude(plate, 6, 1).turn(np.diag([-sx, 1.0, 1])).move((sx * 31, y, z + 6)))
            bolts.append(bolt(5.2, 9).move((sx * 15.5, y, z + 11)))
        car.add('Inlet tube | Gussets.' + side, join(gussets), 'Metal | Graphite')
        car.add('Inlet tube | Gusset screws.' + side, join(bolts), 'Metal | Steel')
    car.add('Valley cover', box((74, 520, 26), 5, 2, (0, 2225, 910)), 'Metal | Cast')


def block(car):
    """Ninety-degree block, heads and covers beneath the charge coolers."""
    section = rounded([(-128, 262), (128, 262), (176, 420), (322, 640), (214, 760), (0, 590), (-214, 760), (-322, 640), (-176, 420)], 16)
    turn = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.]])
    core = extrude(section, 610, 6).turn(turn).move((0, 2560, 0))
    car.add('Engine | Block', core, 'Metal | Cast')
    ribs = [extrude(section * [1.02, 1.012] + [0, -4], 9, 2).turn(turn).move((0, y, 0)) for y in np.linspace(1990, 2540, 7)]
    car.add('Engine | Ribs', join(ribs), 'Metal | Cast')
    sump = box((250, 560, 74), 14, 3, (0, 2255, 240))
    car.add('Engine | Sump', sump, 'Metal | Cast')
    pulley = lathe([(0, 86), (6, 92), (12, 88), (18, 92), (24, 88), (30, 92), (36, 84), (36, 30), (44, 26), (44, 0)], 56, 'y').flip()
    car.add('Engine | Damper', _solid(pulley.move((0, 2562, 380)), (0, 2580, 380)), 'Metal | Steel')
    for side, sx in (('L', 1), ('R', -1)):
        lean = rotation((0, 1, 0), sx * 45)
        c = np.array([sx * 296, 2255, 726])
        head = box((190, 580, 96), 12, 3).turn(lean).move(c)
        cover = box((168, 560, 46), 16, 4).turn(lean).move(c + lean @ np.array([0, 0, 66]))
        car.add('Engine | Head.' + side, head, 'Metal | Cast')
        car.add('Engine | Cam cover.' + side, cover, 'Metal | Graphite')
        coils, screws = [], []
        for y in np.linspace(-236, 236, 8):
            coils.append(box((38, 44, 30), 6, 2, (0, y, 96)))
            coils.append(lathe([(86, 13), (112, 13), (116, 10), (116, 0)], 20, 'z').move((0, y, 6)))
            screws += [bolt(4.6, 6, True, 12).move((x, y + 30, 89)) for x in (-66, 66)]
        car.add('Engine | Coils.' + side, join(coils).turn(lean).move(c), 'Trim | Black')
        car.add('Engine | Cover screws.' + side, join(screws).turn(lean).move(c), 'Metal | Steel')
        loom = path([(sx * 344, 2005, 806), (sx * 356, 2120, 812), (sx * 350, 2380, 812), (sx * 330, 2520, 800)], n=40)
        car.add('Engine | Loom.' + side, tube(loom, 9, 10), 'Rubber | Seal')


def _scroll(r0, r1, big, turns=300, n=52, start=0):
    """Volute that swells around its housing and leaves on a tangent."""
    a = np.radians(np.linspace(start, start + turns, n))
    t = np.linspace(0, 1, n)
    tube_r = r0 + (r1 - r0) * t
    radius = big + tube_r * .55
    p = np.column_stack([np.zeros(n), radius * np.cos(a), radius * np.sin(a)])
    d = np.array([0, -np.sin(a[-1]), np.cos(a[-1])])
    p = np.vstack([p, p[-1] + d * 26, p[-1] + d * 58])
    return tube(p, np.r_[tube_r, r1, r1 * 1.04], 22), p[-1], d


def turbos(car):
    for side, sx in (('L', 1), ('R', -1)):
        for k, y in enumerate((2110, 2404)):
            c = np.array([sx * 408, y, 412.0])
            flip = np.diag([sx, 1.0, 1.0])
            put = lambda m: m.turn(flip).move(c)
            cold, mouth, d = _scroll(12, 25, 40, start=100)
            snout = lathe([(-8, 46), (10, 46), (18, 40), (34, 33), (46, 33), (50, 36), (52, 34), (50, 29), (20, 26)], 48, 'x')
            car.add(f'Turbo {side}{k + 1} | Compressor', put(join([cold.move((8, 0, 0)), snout])), 'Metal | Cast')
            blades = join([box((3, 26, 1.6), .4, 1, (0, 13, 0)).turn(rotation((0, 1, 0), 38)).turn(rotation((1, 0, 0), a)).move((30, 0, 0))
                           for a in np.arange(0, 360, 36)] + [lathe([(18, 10), (38, 6), (43, 0)], 24, 'x')])
            car.add(f'Turbo {side}{k + 1} | Wheel', put(blades), 'Metal | Polished')
            hot, _, _ = _scroll(13, 24, 38, start=-60)
            core = lathe([(-74, 44), (-60, 46), (-46, 30), (-14, 30), (-8, 46)], 40, 'x')
            car.add(f'Turbo {side}{k + 1} | Turbine', put(join([hot.move((-66, 0, 0)), core])), 'Metal | Titanium')
            can = lathe([(0, 0), (0, 19), (4, 22), (26, 22), (30, 19), (34, 6), (36, 0)], 32, 'y').move((34, 74, 34))
            car.add(f'Turbo {side}{k + 1} | Wastegate', put(join([can, tube([(34, 74, 34), (10, 20, 46)], 3, 8)])), 'Metal | Steel')
            # Charge pipe up to the cooler, and four short primaries down from the head.
            out = c + flip @ (mouth + [8, 0, 0])
            rise = path([out, out + flip @ (d * 60), [sx * 452, y - 40, 640], [sx * 430, y - 60, 790], [sx * 372, y - 70, 850]], n=40)
            car.add(f'Turbo {side}{k + 1} | Charge pipe', tube(rise, 25, 20), 'Metal | Satin')
            for j in range(4):
                y0 = y - 106 + j * 70
                run = path([(sx * 336, y0, 640), (sx * 372, y0, 604), (sx * 380, y0 * .5 + y * .5, 540), (sx * 344, y, 470)], n=22)
                car.add(f'Turbo {side}{k + 1} | Primary {j + 1}', tube(run, 15.5, 16), 'Metal | Titanium')
        down = path([(sx * 336, 2110, 400), (sx * 318, 2260, 372), (sx * 322, 2480, 366), (sx * 330, 2700, 392), (sx * 318, 2860, 500)], n=50)
        wide = np.interp(np.linspace(0, 1, 50), [0, .42, .5, .74, .82, 1], [34, 34, 58, 58, 38, 38])
        car.add('Exhaust | Catalyst.' + side, tube(down, wide, 32), 'Metal | Titanium')


def bay(car, shell):
    """Carbon longerons, air boxes, the heat shield and the closing panels of the well."""
    for side, sx in (('L', 1), ('R', -1)):
        y = np.linspace(1840, 2960, 40)
        top = np.interp(y, [1840, 2100, 2600, 2960], [905, 872, 846, 806])
        low = np.interp(y, [1840, 2100, 2600, 2960], [520, 700, 716, 650])
        rows = np.array([np.column_stack([np.full(40, sx * x), y, z]) for x, z in ((402, low), (402, top), (440, top + 6), (468, top), (468, low))])
        m = grid(rows)
        beam = _solid(autosmooth(m.v, m.f, 40), (sx * 435, 2400, 760))
        car.add('Bay | Longeron.' + side, beam.copy(uv=beam.v[:, 1:] / 60), 'Carbon')
        filter_ = box((150, 330, 112), 26, 4, (sx * 432, 2110, 936))
        car.add('Bay | Air box.' + side, filter_, 'Trim | Black')
        car.add('Bay | Air box clips.' + side, join([box((8, 26, 16), 2, 1, (sx * 354, y0, 960)) for y0 in (2010, 2110, 2210)]), 'Metal | Steel')
        # Ledge that closes the gap from the well to the quarter panels.
        ledge = np.array([[(sx * x, y0, z) for y0 in (1838, 2300, 2700, 2962)] for x, z in ((470, 846), (560, 852), (640, 868))], float)
        g = grid(ledge)
        car.add('Bay | Ledge.' + side, g if g.n[:, 2].mean() > 0 else g.flip(), 'Trim | Black')
    shield = rounded([(-642, 420), (642, 420), (636, 1040), (560, 1108), (-560, 1108), (-636, 1040)], 24)
    window = rounded([(-274, 986), (274, 986), (292, 1122), (-292, 1122)], 22)
    wall = extrude(shield, 6, 0, holes=[window]).turn(np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.]])).move((0, 1836, 0))
    car.add('Bay | Heat shield', wall, 'Trim | Black')
    bar = tube(path([(-398, 1880, 880), (-200, 1892, 892), (200, 1892, 892), (398, 1880, 880)], n=30), 15, 18)
    car.add('Bay | Cross brace', bar, 'Carbon')
    rear = tube(path([(-400, 2632, 838), (0, 2650, 852), (400, 2632, 838)], n=20), 17, 18)
    car.add('Bay | Rear brace', rear, 'Carbon')
    floor = np.array([(-600, 1840, 196), (600, 1840, 196), (600, 2980, 196), (-600, 2980, 196)], float)
    car.add('Bay | Floor', cap(floor, (0, 0, 1)), 'Trim | Chassis')


def cover(car, shell):
    """Inside of the lifting engine cover, its frame, and the fairings on its rear edge."""
    pivot = (0, 1858, 1146)
    car.joint('Deck', pivot=pivot, axis=(1, 0, 0), kind='hinge', travel=(0, 46), label='Engine cover', explode=(0, 60, 620))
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
    for side, sx in (('L', 1), ('R', -1)):
        plenum(car, side, sx)
    inlet_tubes(car)
    block(car)
    turbos(car)
    bay(car, shell)
    cover(car, shell)
