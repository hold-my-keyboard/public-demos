"""The way of the air: filters in the scoops, turbochargers, charge coolers, manifolds and exhaust.

Bugatti's drawing of the system gives the order and the layout. Each filter feeds two turbochargers
through two ducts. The compressors blow forwards and up, round the front of the engine, into the
front of the charge coolers. The air leaves at the back, turns round in a wide bend and runs through
a throttle body into the plenum above the vee.
"""
import numpy as np

from kernel.curves import ellipse, path, rounded, unit
from kernel.mesh import grid, join
from kernel.solids import box, cap, extrude, lathe, rotation, rounded_rect, sweep, text, tube

from .fittings import along, band, clipped, plug, ringed, studs, vband, wire
from .kit import bolt, emblem, expanded_metal
from .w16 import CYLINDERS, HALF, bank, bank_point

# Lettering is laid out to be read from behind the car: right is -X, up is -Y.
READ = np.array([[-1.0, 0, 0], [0, -1, 0], [0, 0, 1]])
COOLER = np.array([203.0, 2235.0, 948.0])
PLENUM_X, PLENUM_Z, PLENUM_R = 66.0, 934.0, 43.0
# Turbocharger centres, on a shaft along the car. Compressors look forwards.
TURBOS = ((352.0, 2066.0, 392.0), (376.0, 2296.0, 446.0))
DUCTS = ((448.0, 1978.0), (448.0, 2098.0))


def _solid(m, centre):
    return m if ((m.v - centre) * m.n).sum() > 0 else m.flip()


def _pose(sx):
    """Charge cooler frame: leaning outwards and falling a little towards the tail."""
    return rotation((0, 1, 0), sx * 4) @ rotation((1, 0, 0), -2.4), COOLER * [sx, 1, 1]


# Charge coolers -------------------------------------------------------------------------

def charge_cooler(car, side, sx):
    name = 'Charge cooler.' + side
    turn, at = _pose(sx)
    put = lambda m: m.turn(turn).move(at)
    # Sections along the car: rounded box that necks down into a round outlet.
    stations = [(-246, 58, 30, 3.4, -42), (-243, 70, 46, 4.2, -42), (-232, 79, 57, 5.2, -42), (-205, 84, 64, 6.2, -43),
                (-120, 86, 66, 7, -44), (60, 86, 66, 7, -44), (118, 85, 65, 6, -45), (158, 81, 62, 4.6, -48), (196, 72, 58, 3.0, -54),
                (226, 60, 54, 2.2, -60), (252, 53, 51, 2.0, -64), (272, 52, 50, 2.0, -66)]
    rings = [np.column_stack([ellipse(w, h, 72, (0, dz), power=p)[:, 0], np.full(72, y), ellipse(w, h, 72, (0, dz), power=p)[:, 1]])
             for y, w, h, p, dz in stations]
    body = _solid(grid(np.array(rings), wrap_u=True), (0, 0, -45))
    front = cap(rings[0], (0, -1, 0))
    def section(y):
        """Half width, half height, height of the centre and squareness of the housing at a distance along it."""
        at_ = [s[0] for s in stations]
        w, h, p, dz = [np.interp(y, at_, [s[k] for s in stations]) for k in (1, 2, 3, 4)]
        return w, h, dz, p

    def crown(x, y):
        w, h, dz, p = section(y)
        return dz + h * (1 - np.abs(np.asarray(x, float) / w) ** p) ** (1 / p)

    def strap(y0, y1, grow, bevel, down=-30):
        """Band that follows the housing over its top and shoulders."""
        w, h, dz, p = section((y0 + y1) / 2)
        a = ellipse(w + grow, h + grow, 96, (0, dz), power=p)
        a = a[a[:, 1] > down]
        a = a[np.argsort(-np.arctan2(a[:, 1] - dz, a[:, 0]))]
        b = ellipse(w - 6, h - 6, 96, (0, dz), power=p)
        b = b[b[:, 1] > down]
        b = b[np.argsort(np.arctan2(b[:, 1] - dz, b[:, 0]))]
        half = extrude(np.vstack([a, b]), (y1 - y0) / 2, bevel, 3)
        aft = np.array([[1.0, 0, 0], [0, 0, 1], [0, 1, 0]])
        middle = (y0 + y1) / 2
        return join([half.turn(aft).move((0, middle, 0)), half.turn(aft @ np.diag([1.0, 1, -1])).move((0, middle, 0))])

    # A band across the front with a dome over the head of each rib, and an arch that carries the badge.
    domes = [lathe([(-6, 13.5), (0, 13.5), (6, 11.7), (10.4, 6.8), (12, 0)], 32, 'z').turn(np.diag([1, 1.5, 1.0])).move((x, -160, 17.5)) for x in (-27, 27)]
    curve = np.radians(np.linspace(22, 158, 18))
    arch = np.vstack([[(-50, 30), (50, 30), (50, -12)], np.column_stack([54 * np.cos(curve), 8 - 53 * np.sin(curve) ** .8])[1:-1], [(-50, -12)]])
    arch = extrude(arch, 9, 3.4, 3).move((0, 104, 17.4))
    pads = [box((5, 44, 12), 2, 2).turn(rotation((0, 1, 0), s * 38)).move((s * 61, 196, float(crown(61, 196)) - 3)) for s in (-1, 1)]
    ridge = strap(160, 165, 1.6, 1.2, -60)
    car.add('Charge cooler | Housing.' + side, put(join([body, front, strap(-226, -176, 5.5, 3.6), strap(74, 136, 3.2, 2.6), arch, ridge, *domes, *pads])), 'Metal | Cast', name)
    lip = lathe([(262, 51), (264, 57), (270, 58), (276, 58), (280, 55)], 56, 'y').move((0, 0, -66))
    car.add('Charge cooler | Outlet.' + side, put(_solid(lip, (0, 271, -66))), 'Metal | Satin', name)

    # Pressed grille with two moulded ribs, let into a frame.
    top = 22.5
    rim = extrude(rounded_rect(143, 258, 12), 6, 2.4, holes=[rounded_rect(126, 240, 7)]).move((0, -54, top - 3.6))
    car.add('Charge cooler | Frame.' + side, put(rim), 'Metal | Cast', name)
    insert = extrude(rounded_rect(128, 242, 7), 3, .4).move((0, -54, top - 2.4))
    car.add('Charge cooler | Backing.' + side, put(insert), 'Trim | Black', name)
    bars = [tube(np.array([(x, y, top - 1.2) for y in np.linspace(-160, 68, 12)]), 7.6, 18) for x in (-27, 27)]
    level = lambda q: (np.column_stack([q, np.full(len(q), top + .7)]), np.tile([0, 0, 1.0], (len(q), 1)))
    nets = [expanded_metal(rounded_rect(w, 214, 3, 3, (x, -46)), level, 8.4, 6.8, 2.6, 1.5, slack=1) for x, w in ((-46.5, 25), (0, 38), (46.5, 25))]
    car.add('Charge cooler | Insert.' + side, put(join([*bars, *nets])), 'Metal | Graphite', name)
    corners = [(s * x, y, float(crown(x, y)) + lift, s * lean) for s in (-1, 1) for x, y, lift, lean in ((69, -201, 5, 34), (67, 106, 2.4, 26))]
    stand = lambda m, x, y, z, lean: m.turn(rotation((0, 1, 0), lean)).move((x, y, z))
    car.add('Charge cooler | Screws.' + side, put(join([stand(bolt(6.6, 5), *c) for c in corners])), 'Metal | Steel', name)
    car.add('Charge cooler | Bosses.' + side, put(join([stand(lathe([(-9, 11), (-.6, 11), (.8, 9.6), (.8, 0)], 24, 'z'), *c) for c in corners])),
            'Metal | Cast', name)

    # Name tablet: EB on the left bank, 16.4 on the right.
    # Wider towards the back, like a keystone.
    stone = lambda grow: rounded(np.array([(-33 - grow, -21 - grow), (33 + grow, -21 - grow), (37 + grow, 22 + grow), (-37 - grow, 22 + grow)], float), 3)
    top = 26.4
    tablet = extrude(stone(3), 2.4, 1.1, holes=[stone(0)]).move((0, 104, top - .2))
    car.add('Charge cooler | Tablet.' + side, put(tablet), 'Metal | Satin', name)
    car.add('Charge cooler | Tablet field.' + side, put(extrude(stone(.6), .8).move((0, 104, top - .2))), 'Metal | Graphite', name)
    mark = emblem(34, 3.0, .4) if sx > 0 else text('16\u00b74', 39, 3.0, .022, .3, 1.0, stretch=.92)
    car.add('Charge cooler | Name.' + side, put(mark.turn(READ).move((0, 104, top + .5))), 'Metal | Polished', name)

    # Water unions of the low-temperature circuit and the charge pressure sensor.
    unions = [tube(path([(sx * x, y, -96), (sx * x, y, -128), (sx * (x - 14), y + s * 24, -140)], n=14), 11, 14) for x, y, s in ((58, -196, -1), (58, 176, 1))]
    car.add('Charge cooler | Unions.' + side, put(join(unions)), 'Metal | Satin', name)
    car.add('Charge cooler | Sensor.' + side, put(plug((-sx * 62, 178, -2), (-sx * .5, .3, 1), (16, 12, 20))), 'Trim | Black', name)


def charge_feeds(car, side, sx):
    """Two rubber elbows into the front of each cooler."""
    turn, at = _pose(sx)
    ends = []
    for k, x in enumerate((38, -38)):
        a = at + turn @ np.array([sx * x, -240, -42])
        hose = path([a, a + [0, -26, 0], a + [0, -56, -14], a + [0, -72, -50], a + [0, -73, -84]], n=26)
        car.add(f'Charge feed | Hose {k + 1}.{side}', tube(hose, 25, 22), 'Rubber | Seal', 'Charge cooler.' + side)
        clips = [band(*along(hose, f), 25) for f in (.08, .93)]
        car.add(f'Charge feed | Clips {k + 1}.{side}', join(clips), 'Metal | Steel', 'Charge cooler.' + side)
        ends.append(hose[-1])
    return ends


# Plenums, throttles and the bends that join them to the coolers ---------------------------

def manifold(car, side, sx):
    name = 'Manifold.' + side
    x, z, r = sx * PLENUM_X, PLENUM_Z, PLENUM_R
    t = np.linspace(0, np.pi / 2, 8)
    nose = [(1960 - 24 * np.cos(a), r * np.sin(a)) for a in t]
    body = lathe([*nose, (1966, r), (2462, r)], 60, 'y', sharp=60).move((x, 0, z))
    skirt = lathe([(2446, r), (2446, r + 4), (2462, r + 4), (2462, r)], 60, 'y').move((x, 0, z))
    car.add('Inlet manifold | Plenum.' + side, _solid(join([body, skirt]), (x, 2200, z)), 'Metal | Graphite', name)
    # Eight runners sweep out of the vee to the inlet ports, tapering from round to oval.
    ours = sorted((c for c in CYLINDERS if c.side == sx), key=lambda c: c.y)
    runners, foot = [], []
    n = 22
    for c in ours:
        a = bank_point(-HALF - 7, c.y, 296, sx)
        out = bank(sx) @ np.array([-1.0, 0, 0])
        spine = path([a, a + out * 34, a + out * 78 + [0, 0, 22], (x + sx * 6, c.y, z - 78), (x, c.y, z - r * .55)], n=n)
        s = np.linspace(0, 1, n)
        runners.append(sweep(spine, ellipse(1, 1, 22, power=2.5), up=(0, 1, 0),
                             scale=np.stack([np.interp(s, [0, .35, 1], [19, 24, 29]), np.interp(s, [0, .35, 1], [25, 24, 27])], 1)))
        # Moulded webs stiffen each runner under the plenum.
        web = rounded(np.array([(0, 0), (30, 8), (30, 74), (12, 78)], float), 4)
        foot.append(extrude(web, 5, 1, 1).turn(np.array([[sx * -1.0, 0, 0], [0, 0, 1], [0, 1, 0]])).move((x + sx * 6, c.y - 2.5, z - 112)))
    car.add('Inlet manifold | Runners.' + side, join([*runners, *foot]), 'Metal | Graphite', name)
    strip = np.array([(-300, -27), (300, -27), (300, 27), (-300, 27)], float)
    turn = np.stack([(0, 1.0, 0), bank(sx) @ np.array([0, 0, 1.0]), bank(sx) @ np.array([-1.0, 0, 0])], 1)
    turn = turn if np.linalg.det(turn) > 0 else turn @ np.diag([-1.0, 1, 1])
    middle = np.mean([c.y for c in ours])
    base = extrude(rounded(strip, 12), 9, 2, 2).turn(turn).move(bank_point(-HALF - 6.5, middle, 296, sx))
    car.add('Inlet manifold | Base.' + side, base, 'Metal | Cast', name)
    nuts = [bank_point(-HALF - 15.5, y, 296 + s * 20, sx) for y in np.linspace(middle - 292, middle + 292, 9) for s in (-1, 1)]
    car.add('Inlet manifold | Nuts.' + side, studs(nuts, bank(sx) @ np.array([-1.0, 0, 0]), 4.4, 5), 'Metal | Steel', name)
    # Screwed gussets along the valley, as they show between the two tubes.
    gussets, bolts = [], []
    for y in np.linspace(1996, 2424, 9):
        plate = rounded(np.array([(-10, -22), (20, -6), (23, 0), (20, 6), (-10, 22)], float), 3)
        gussets.append(extrude(plate, 7, 1.4).turn(np.diag([-sx, 1.0, 1])).move((sx * 29, y, z - 2)))
        bolts.append(lathe([(0, 7.2), (1.4, 7.2), (1.4, 0)], 18, 'z').move((sx * 14, y, z + 5)))
        bolts.append(bolt(5.2, 8).move((sx * 14, y, z + 6)))
    car.add('Inlet manifold | Gussets.' + side, join(gussets), 'Metal | Graphite', name)
    car.add('Inlet manifold | Gusset screws.' + side, join(bolts), 'Metal | Polished', name)


def injection(car, side, sx):
    """Fuel rail along the inlet side with one injector for every cylinder."""
    name = 'Manifold.' + side
    ours = sorted((c for c in CYLINDERS if c.side == sx), key=lambda c: c.y)
    line = lambda y: bank_point(-HALF - 60, y, 336, sx)
    rail = tube([line(1958), line(2520)], 9, 16)
    ends = [lathe([(-7, 12), (7, 12), (7, 0)], 6, 'y').move(line(y)) for y in (1958, 2520)]
    bodies, sockets = [], []
    for c in ours:
        tip = bank_point(-HALF - 16, c.y, 318, sx)
        d = unit(line(c.y) - tip)
        size = np.linalg.norm(line(c.y) - tip)
        bodies.append(lathe([(0, 0), (0, 6), (14, 6), (14, 9.5), (32, 9.5), (32, 7), (size, 7), (size, 0)], 18, d, tip))
        sockets.append(plug(tip + d * 24, unit(np.cross(d, (0, 1, 0)) * -sx + [0, 0, .2]), (14, 11, 15), up=(0, 1, 0)))
    car.add('Fuel rail | Tube.' + side, join([rail, *ends]), 'Metal | Polished', name)
    car.add('Fuel rail | Injectors.' + side, join(bodies), 'Metal | Satin', name)
    car.add('Fuel rail | Plugs.' + side, join(sockets), 'Trim | Black', name)
    feed = wire([line(1958), line(1940) + [0, 0, 10], (sx * 150, 1920, 700), (sx * 210, 1908, 600), (sx * 250, 1900, 470)], 5, 34, 10)
    car.add('Fuel rail | Feed.' + side, feed, 'Metal | Steel', name)


def throttle(car, side, sx):
    """Square throttle body behind each plenum. Both carry their motor on the car's left."""
    name = 'Manifold.' + side
    x, z = sx * PLENUM_X, PLENUM_Z
    at = np.array([x, 2462.0, z])
    bore = PLENUM_R - 2
    spots = [(a * 43, b * 43) for a in (-1, 1) for b in (-1, 1)]
    square = rounded_rect(104, 104, 15)
    up = np.array([[-1.0, 0, 0], [0, 0, 1], [0, 1, 0]])
    lay = lambda m, y: m.turn(up).move((x, y, z))
    rear = extrude(square, 13, 2.4, 2, holes=[ellipse(bore, bore, 44)])
    collar = lathe([(10, bore), (10, bore + 7), (62, bore + 7), (62, bore)], 48, 'z')
    parts = [lay(rear, 2462), lay(collar, 2462), lay(rear, 2520)]
    # Flat-topped shroud between the flanges, as seen from above.
    parts.append(lay(extrude(rounded(np.array([(-46, 14), (46, 14), (46, 44), (34, 54), (-34, 54), (-46, 44)], float), 7), 50, 5, 2), 2472))
    motor = [box((46, 56, 54), 11, 3, (x + 66, 2497, z - 2)), lathe([(0, 21), (26, 21), (30, 17), (30, 0)], 28, 'y').move((x + 62, 2524, z - 14))]
    car.add('Throttle | Body.' + side, join([*parts, *motor]), 'Metal | Cast', name)
    ears = [lay(join([lathe([(-6, 9.5), (15, 9.5), (15, 0)], 20, 'z').move((*p, 0)) for p in spots]), y) for y in (2462, 2520)]
    car.add('Throttle | Ears.' + side, join(ears), 'Metal | Cast', name)
    car.add('Throttle | Screws.' + side, join([bolt(5.4, 6).turn(up).move((x - a, y, z + b)) for a, b in spots for y in (2535,)]
                                              + [bolt(5.4, 6).turn(up @ np.diag([1.0, -1, -1])).move((x - a, 2456, z + b)) for a, b in spots]),
            'Metal | Steel', name)
    blade = extrude(ellipse(bore - .6, bore - .6, 40), 2.4, .4, 1).turn(rotation((1, 0, 0), 14)).turn(up).move((x, 2500, z))
    axle = tube([(x - bore, 2500, z), (x + bore, 2500, z)], 4, 12)
    car.add('Throttle | Butterfly.' + side, join([blade, axle]), 'Metal | Gold', name)
    lead = plug((x + 70, 2556, z - 20), (0, 1, -.15), (22, 14, 16))
    car.add('Throttle | Plug.' + side, lead, 'Trim | Black', name)


def crossover(car, side, sx):
    """Cast bend from the cooler outlet to the throttle body, split by a clamp at its crown."""
    name = 'Bend.' + side
    turn, at = _pose(sx)
    a = at + turn @ np.array([0, 272, -66])
    b = np.array([sx * PLENUM_X, 2538.0, PLENUM_Z])
    mid = (a + b) / 2
    spine = path([a, a + [0, 34, 0], a + [sx * -3, 78, 4], (mid[0] + sx * 34, 2634, mid[2] - 4), (mid[0] - sx * 26, 2638, mid[2] + 14), b + [sx * 5, 62, 0],
                  b + [0, 30, 0], b], n=72)
    s = np.linspace(0, 1, 72)
    r = np.interp(s, [0, .2, .5, .8, 1], [50, 47, 45, 44, 43])
    car.add('Charge bend | Pipe.' + side, tube(spine, r, 40), 'Metal | Satin', name)
    joints = [band(*along(spine, f), q, 12) for f, q in ((.035, 49.5), (.97, 43.5))]
    crown, d = along(spine, .56)
    cuff = lathe([(-19, 45), (-19, 47.6), (-15, 48.4), (15, 48.4), (19, 47.6), (19, 45)], 44, d, crown)
    car.add('Charge bend | Sleeve.' + side, cuff, 'Rubber | Seal', name)
    joints += [band(crown + d * k, d, 48.2, 8) for k in (-11, 11)]
    car.add('Charge bend | Clamps.' + side, join(joints), 'Metal | Steel', name)
    probe, d = along(spine, .78)
    car.add('Charge bend | Sensor.' + side, plug(probe + [0, 0, 42], (0, .2, 1), (15, 12, 18)), 'Trim | Black', name)


# Filters and intake ducts ----------------------------------------------------------------

def filters(car, side, sx):
    """Filter box under each roof scoop: ribbed lid, four clips and a tray with two outlets."""
    name = 'Air filter.' + side
    x, z, y0, y1 = 420.0, 930.0, 1928.0, 2352.0
    put = lambda m: (m if sx > 0 else m.turn(np.diag([-1.0, 1, 1])))
    arch = np.radians(np.linspace(0, 180, 26))
    lid = np.vstack([[(84, 34)], np.column_stack([80 * np.cos(arch), 42 + 56 * np.sin(arch) ** .72]), [(-84, 34)]])
    shell = extrude(lid, y1 - y0, 5, 2).turn(np.array([[1.0, 0, 0], [0, 0, 1], [0, 1, 0]])).move((x, y0, z))
    hoops = [extrude(lid * [1.02, 1.0] + [0, 1.6], 7, 1, 1).turn(np.array([[1.0, 0, 0], [0, 0, 1], [0, 1, 0]])).move((x, y, z))
             for y in np.linspace(y0 + 40, y1 - 47, 6)]
    car.add('Air filter | Lid.' + side, put(join([shell, *hoops])), 'Trim | Black', name)
    pleats = [box((160, 3.4, 13), 1, 1, (x, y, z + 28)) for y in np.arange(y0 + 6, y1 - 4, 8.0)]
    car.add('Air filter | Element.' + side, put(join(pleats)), 'Filter', name)
    tray = [box((176, y1 - y0 + 8, 10), 3, 2, (x, (y0 + y1) / 2, z + 17)), box((150, y1 - y0 - 14, 36), 12, 3, (x, (y0 + y1) / 2, z - 4))]
    car.add('Air filter | Tray.' + side, put(join(tray)), 'Trim | Black', name)
    clips = []
    for y in np.linspace(y0 + 48, y1 - 48, 5):
        for s in (-1, 1):
            clips.append(sweep(path([(x + s * 87, y, z + 8), (x + s * 92, y, z + 22), (x + s * 88, y, z + 42), (x + s * 78, y, z + 46)], n=12), rounded_rect(14, 2.4, 1), up=(0, 1, 0)))
    car.add('Air filter | Clips.' + side, put(join(clips)), 'Metal | Steel', name)
    meter = plug((x - 40, y1 + 4, z - 2), (0, 1, 0), (24, 14, 20))
    car.add('Air filter | Meter.' + side, put(meter), 'Trim | Black', name)

    dark, rubber, pipes, steel = [], [], [], []
    for k, ((dx, dy), (tx, ty, tz)) in enumerate(zip(DUCTS, TURBOS)):
        upper = path([(dx - 18, dy, z - 14), (dx - 6, dy, z - 60), (dx, dy, 820), (dx, dy, 690)], n=24)
        dark.append(tube(upper, np.interp(np.linspace(0, 1, 24), [0, .25, 1], [46, 39, 36]), 26))
        for f in (.45, .78):
            c, d = along(upper, f)
            dark.append(lathe([(-3, 36), (-3, 41), (3, 41), (3, 36)], 28, d, c))
        dark.append(box((26, 20, 34), 4, 2, (dx + 34, dy + 14, 700)))
        a, b = clipped([(dx, dy, 700), (dx, dy, 668), (dx, dy, 636)], 38)
        rubber.append(a)
        steel.append(b)
        inlet = np.array([tx, ty - 74, tz])
        # Down past the turbocharger, round in a deep bend and up into its nose.
        run = path([(dx, dy, 646), (dx, dy, 520), (dx - 2, dy - 16, 380), (dx - 16, dy - 52, 300), (dx - 52, dy - 80, 284), (tx + 10, dy - 84, 334), (tx, inlet[1] - 58, tz - 6), inlet + [0, -22, 0]]
                   if k == 0 else
                   [(dx, dy, 646), (dx, dy, 500), (dx + 4, dy + 12, 392), (dx + 8, dy + 46, 340), (dx - 2, dy + 78, 354), (dx - 30, dy + 76, 412), (tx + 14, inlet[1] - 40, tz - 2), inlet + [0, -22, 0]], n=60)
        pipes.append(tube(run, 34, 28))
        # Black elbow from the lowest point of the bend up to the turbocharger, clamped at both ends.
        rise = run[34 if k else 38:56]
        rubber.append(tube(rise, np.r_[35.5, np.full(len(rise) - 2, 37.4), 35.5], 26))
        steel += [band(rise[j], unit(rise[j + 1] - rise[j - 1]), 37.4, 11) for j in (2, len(rise) - 3)]
        a, b = clipped([inlet + [0, -40, 0], inlet + [0, -18, 0], inlet + [0, 6, 0]], 36.5)
        rubber.append(a)
        steel.append(b)
    car.add('Intake duct | Upper.' + side, put(join(dark)), 'Trim | Black', name)
    car.add('Intake duct | Couplings.' + side, put(join(rubber)), 'Rubber | Seal', 'Turbo.' + side)
    car.add('Intake duct | Clips.' + side, put(join(steel)), 'Metal | Steel', 'Turbo.' + side)
    car.add('Intake duct | Pipes.' + side, put(join(pipes)), 'Metal | Satin', 'Turbo.' + side)


# Turbochargers and exhaust ----------------------------------------------------------------

def _volute(r0, r1, big, start, turns=310, n=56, reach=54):
    """Scroll in the XZ plane that swells round its housing and leaves on a tangent."""
    a = np.radians(np.linspace(start, start + turns, n))
    t = np.linspace(0, 1, n)
    r = r0 + (r1 - r0) * t
    radius = big + r * .55
    p = np.column_stack([radius * np.cos(a), np.zeros(n), radius * np.sin(a)])
    d = np.array([-np.sin(a[-1]), 0, np.cos(a[-1])])
    p = np.vstack([p, p[-1] + d * reach * .45, p[-1] + d * reach])
    return tube(p, np.r_[r, r1, r1 * 1.04], 24), p[-1], d


def turbos(car, side, sx):
    name = 'Turbo.' + side
    flip = np.diag([sx, 1.0, 1.0])
    group = {key: [] for key in ('Metal | Cast', 'Metal | Titanium', 'Metal | Steel', 'Trim | Black', 'Metal | Polished', 'Metal | Satin')}
    mouths = []
    for k, centre in enumerate(TURBOS):
        c = np.array(centre)
        cold, mouth, d = _volute(11, 23, 40, 96 if k == 0 else 90, 318, reach=46)
        snout = lathe([(2, 26), (-6, 31), (-22, 32), (-48, 33), (-50, 36), (-56, 36), (-58, 33), (-56, 30.5), (-30, 27), (-12, 25)][::-1], 44, 'y')
        shroud = lathe([(18, 0), (18, 46), (12, 54), (-6, 50), (-10, 33)][::-1], 44, 'y')
        group['Metal | Cast'] += [m.move(c + [0, -24, 0]) for m in (cold, _solid(snout, (0, -30, 0)), _solid(shroud, (0, 4, 0)))]
        mouths.append((c + [0, -24, 0] + mouth, d))
        blades = [box((1.5, 16, 20), .4, 1, (0, 0, 13)).turn(rotation((0, 0, 1), 34)).turn(rotation((0, 1, 0), a)).move((0, -30, 0)) for a in np.arange(0, 360, 30)]
        nut = lathe([(-46, 0), (-44, 5), (-34, 7), (-26, 11), (-22, 11)], 20, 'y')
        group['Metal | Polished'].append(join([*blades, _solid(nut, (0, -30, 0))]).move(c + [0, -8, 0]))
        # Bearing housing with its oil and water unions, then the turbine side.
        core = lathe([(-8, 40), (0, 42), (6, 42), (10, 28), (34, 28), (38, 40), (44, 40)], 36, 'y')
        group['Metal | Steel'] += [_solid(core, (0, 18, 0)).move(c), vband(c + [0, 44, 0], (0, 1, 0), 42)]
        hot, throat, way = _volute(12, 23, 36, -38, 300, reach=30)
        case = lathe([(-16, 26), (-14, 45), (10, 47), (18, 36), (40, 35), (42, 42), (50, 42), (50, 30)], 40, 'y')
        group['Metal | Titanium'] += [m.move(c + [0, 66, 0]) for m in (hot, _solid(case, (0, 14, 0)))]
        group['Metal | Steel'] += [studs([c + [x, 5, z] for x, z in ringed(6, 37)], (0, -1, 0), 3.4, 3), lathe([(0, 8), (12, 8), (12, 0)], 6, 'z').move(c + [0, 22, 26])]
        # Boost actuator on a bracket, with its rod to the wastegate lever.
        can = c + [52, -8, -34]
        body = lathe([(0, 0), (0, 19), (5, 23), (24, 23), (30, 18), (44, 16), (46, 0)], 30, (0.1, 1, .1), can)
        group['Trim | Black'] += [body, plug(can + [6, 50, 6], (.2, 1, .2), (20, 15, 18))]
        rod_ = tube([can + [2, 4, 8], c + [50, 58, 2], c + [40, 84, 8]], 2.6, 8)
        lever = extrude(rounded(np.array([(-7, -7), (7, -7), (5, 24), (-5, 24)], float), 5), 5, 1, 1).turn(np.array([[0, 0, 1.0], [1, 0, 0], [0, 1, 0]])).move(c + [38, 84, -14])
        bracket = extrude(rounded(np.array([(-26, -14), (26, -14), (20, 26), (-20, 26)], float), 6), 4, 1, 1, holes=[ellipse(9, 9, 18)]).turn(np.array([[0, 0, 1.0], [1, 0, 0], [0, 1, 0]])).move(can + [-27, 12, 8])
        group['Metal | Satin'] += [rod_, lever, bracket]
        # Oil feed over the top, oil drain down to the sump, and water in and out.
        feed = wire([c + [0, 22, 40], c + [-14, 22, 74], (c[0] - 78, c[1] + 30, 474), (212, c[1] + 40, 420)], 4, 26)
        drain = tube(path([c + [0, 20, -30], c + [-20, 20, -66], (236, c[1] + 24, 296), (186, c[1] + 26, 272)], n=20), 10, 14)
        water = [wire([c + [s * 24, 26, 18], c + [s * 44, 40, 40], (c[0] - 58, c[1] + s * 26 + 20, 482), (230, c[1] + s * 30 + 20, 436)], 6, 24, 10) for s in (-1, 1)]
        group['Metal | Steel'] += [feed, *water]
        group['Metal | Satin'].append(drain)
    for finish, parts in group.items():
        if parts:
            car.add(f'Turbo | {finish.split(" | ")[1]}.{side}', join(parts).turn(flip), finish, name)

    # Compressor outlets, up and forwards round the front of the engine to the charge coolers.
    feeds = charge_feeds(car, side, sx)
    ends = [e * [sx, 1, 1] for e in feeds]
    (m0, d0), (m1, d1) = mouths
    # The front turbocharger feeds the inner elbow. The rear one rises behind the intake ducts to the outer elbow.
    routes = [[m0 - d0 * 8, m0 + d0 * 24, (404, 1978, 520), (404, 1912, 610), (366, 1878, 706), (268, 1868, 742), (192, 1870, 772), ends[1] + [0, 0, -24], ends[1] + [0, 0, 12]],
              [m1 - d1 * 8, m1 + d1 * 24, (404, 2206, 580), (410, 2180, 664), (384, 2116, 746), (332, 2026, 782), (276, 1944, 776), ends[0] + [2, 0, -26], ends[0] + [0, 0, 12]]]
    pipes, soft, clips = [], [], []
    for k, route in enumerate(routes):
        p = path(route, n=80)
        pipes.append(tube(p, 23, 22))
        for f in ((.10, .50) if k == 0 else (.62,)):
            c, d = along(p, f)
            soft.append(lathe([(-26, 23), (-26, 26), (-20, 27.5), (20, 27.5), (26, 26), (26, 23)], 28, d, c))
            clips += [band(c + d * q, d, 26.6) for q in (-17, 17)]
        if k:
            # A long black hose takes up the movement of the engine.
            soft.append(tube(p[4:33], np.r_[25, 28, np.full(25, 28.5), 28, 25], 24))
            clips += [band(p[j], unit(p[j + 1] - p[j - 1]), 28.4) for j in (6, 30)]
    car.add('Charge pipe | Tubes.' + side, join(pipes).turn(flip), 'Metal | Satin', name)
    car.add('Charge pipe | Couplings.' + side, join(soft).turn(flip), 'Rubber | Seal', name)
    car.add('Charge pipe | Clips.' + side, join(clips).turn(flip), 'Metal | Steel', name)


def exhaust(car, side, sx):
    """Two four-into-one manifolds, two catalysts and one large pipe under the drive shaft."""
    name = 'Exhaust.' + side
    flip = np.diag([sx, 1.0, 1.0])
    ours = sorted((c for c in CYLINDERS if c.side == sx), key=lambda c: c.y)
    tubes, flanges, nuts = [], [], []
    out = bank(1) @ np.array([1.0, 0, 0])
    for k, group in enumerate((ours[:4], ours[4:])):
        c = np.array(TURBOS[k]) + [0, 66, 0]
        _, throat, way = _volute(12, 23, 36, -38, 300, reach=30)
        inlet = c + throat
        for j, cyl in enumerate(group):
            a = bank_point(HALF + 6, cyl.y, 286, 1)
            side_ = (j - 1.5) / 1.5
            merge = inlet + way * 16 + [0, side_ * 11, 0]
            tubes.append(tube(path([a, a + out * 26, (a + out * 46) * .55 + merge * .45, merge, inlet - way * 6], n=26), np.interp(np.linspace(0, 1, 26), [0, .7, 1], [18, 17, 15]), 18))
            plate = extrude(rounded(np.array([(-31, -20), (31, -20), (31, 20), (-31, 20)], float), 12), 9, 1.6, 1)
            turn = np.stack([(0, 1.0, 0), np.cross(out, (0, 1.0, 0)), out], 1)
            flanges.append(plate.turn(turn).move(a))
            nuts += [bolt(5, 7, False, 6).turn(turn).move(a + turn @ np.array([s * 25, s * 12, 9])) for s in (-1, 1)]
        flanges.append(lathe([(-5, 28), (5, 28), (5, 0)], 30, way, inlet + way * 2))
    car.add('Exhaust manifold | Tubes.' + side, join(tubes).turn(flip), 'Metal | Heat', name)
    car.add('Exhaust manifold | Flanges.' + side, join(flanges).turn(flip), 'Metal | Titanium', name)
    car.add('Exhaust manifold | Nuts.' + side, join(nuts).turn(flip), 'Metal | Steel', name)

    (x1, y1, z1), (x2, y2, z2) = TURBOS
    # The front turbine exhausts below the rear turbocharger. Both catalysts join at one clamp.
    low = path([(x1, y1 + 114, z1), (x1 - 4, y1 + 146, z1 - 40), (x1 - 8, y1 + 200, 308), (x1 - 12, 2360, 304), (x1 - 22, 2480, 304), (318, 2560, 326), (302, 2612, 330)], n=60)
    s = np.linspace(0, 1, 60)
    cans = [tube(low, np.interp(s, [0, .22, .30, .62, .72, 1], [34, 34, 50, 50, 37, 40]), 32)]
    high = path([(x2, y2 + 114, z2), (x2 - 4, y2 + 146, z2 - 4), (x2 - 16, y2 + 200, z2 - 22), (324, 2570, 366), (302, 2612, 334)], n=50)
    cans.append(tube(high, np.interp(np.linspace(0, 1, 50), [0, .12, .24, .66, .82, 1], [35, 36, 55, 55, 42, 42]), 34))
    seams = [lathe([(-2, r), (-2, r + 3), (2, r + 3), (2, r)], 34, d, c) for p, f, r in ((low, .31, 50), (low, .61, 50), (high, .26, 55), (high, .64, 55)) for c, d in [along(p, f)]]
    car.add('Catalyst | Cans.' + side, join([*cans, *seams]).turn(flip), 'Metal | Titanium', name)
    probes, cords = [], []
    for p, f, r in ((low, .27, 46), (high, .20, 50)):
        c, d = along(p, f)
        n = unit(np.array([.8, 0, .5]))
        n = unit(n - d * (n @ d))
        probes.append(lathe([(r - 6, 9), (r + 6, 9), (r + 6, 7), (r + 34, 7), (r + 38, 3), (r + 38, 0)], 14, n, c))
        tip = c + n * (r + 38)
        cords.append(wire([tip, tip + n * 22, tip + n * 26 + [0, -40, 30], (430, c[1] - 90, 560)], 2.6, 22, 7))
    car.add('Catalyst | Probes.' + side, join(probes).turn(flip), 'Metal | Steel', name)
    car.add('Catalyst | Leads.' + side, join(cords).turn(flip), 'Rubber | Seal', name)
    pipe = path([(302, 2612, 331), (276, 2652, 296), (254, 2704, 244), (250, 2790, 234), (258, 2866, 250), (318, 2956, 290), (396, 3034, 356), (450, 3110, 448), (468, 3166, 502), (452, 3194, 519), (398, 3194, 520)], n=120)
    car.add('Exhaust pipe | Tube.' + side, tube(pipe, np.interp(np.linspace(0, 1, 120), [0, .12, .3, 1], [47, 50, 53, 53]), 34).turn(flip), 'Metal | Titanium', name)
    c0, d0 = along(pipe, .02)
    c1, d1 = along(pipe, .55)
    car.add('Exhaust pipe | Clamps.' + side, join([vband(c0, d0, 48), vband(c1, d1, 53.5), vband(np.array([424.0, 3194, 520]), (1, 0, 0), 55)]).turn(flip), 'Metal | Steel', name)


def build(car):
    for side, sx in (('L', 1), ('R', -1)):
        charge_cooler(car, side, sx)
        manifold(car, side, sx)
        injection(car, side, sx)
        throttle(car, side, sx)
        crossover(car, side, sx)
        filters(car, side, sx)
        turbos(car, side, sx)
        exhaust(car, side, sx)
    # Cast floor of the vee, seen between the plenums.
    car.add('Valley | Plate', box((44, 540, 8), 3, 2, (0, 2228, 896)), 'Metal | Cast', 'Manifold.L')
