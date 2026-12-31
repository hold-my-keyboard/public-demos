"""Pumps, alternator, oil, water and hydraulics: the systems around the W16.

Bugatti hangs the auxiliaries on a frame of their own behind the engine, away from the turbochargers.
The cooling drawings place the rest: oil tank and oil cooler behind the left door, hydraulics and
gearbox cooler behind the right one, a white expansion tank behind the engine, and two pipes in each
sill that carry water to the radiators in the nose.
"""
import numpy as np

from kernel.curves import ellipse, path, rounded
from kernel.mesh import join
from kernel.solids import box, extrude, frame, lathe, rotation, rounded_rect, text, tube
from shape import blueprint as bp

from .fittings import along, around, band, belt, canister, core, fan, grooved, hull, plug, ribbed, ringed, studs, wire
from .w16 import CRANK, REAR

FORE = np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]])      # XY drawing facing the nose
AFT = np.array([[-1.0, 0, 0], [0, 0, 1], [0, 1, 0]])       # and the tail.
BELT_Y = 2622.0
# x, z and radius of every pulley on the belt.
PULLEYS = {'drive': (0, 352, 74), 'alternator': (164, 566, 31), 'pump': (112, 744, 46), 'compressor': (-128, 730, 58), 'water': (-146, 528, 50)}
TENSIONER = (52, 474, 30)


def frame_(car):
    """Cast carrier with its cut-outs, the ribbed belt and five pulleys."""
    name = 'Ancillaries'
    ring = around([(164, 566, 88), (112, 744, 62), (-128, 730, 76), (-146, 528, 70)])
    holes = [ellipse(34, 34, 28, (164, 566)), rounded(np.array([(-70, 590), (70, 560), (60, 690), (-50, 690)], float), 18),
             ellipse(24, 24, 24, (112, 744)), ellipse(30, 30, 28, (-128, 730)), ellipse(26, 26, 24, (-146, 528))]
    # Drawn mirrored, because it is turned to face the tail.
    flip = np.array([-1.0, 1])
    plate = extrude(ring * flip, 16, 3, 2, holes=[h * flip for h in holes]).turn(AFT).move((0, BELT_Y + 22, 0))
    webs = []
    for a, b in (((164, 566), (-128, 730)), ((-146, 528), (112, 744)), ((164, 566), (-146, 528))):
        a, b = np.array(a, float), np.array(b, float)
        d = (b - a) / np.linalg.norm(b - a)
        turn = np.array([[d[0], 0, -d[1]], [0, 1, 0], [d[1], 0, d[0]]])
        webs.append(box((np.linalg.norm(b - a) - 120, 14, 11), 2, 1).turn(turn).move(((a + b)[0] / 2, BELT_Y + 43, (a + b)[1] / 2)))
    # Triangular ribs stand on the rim and carry the machines.
    fin = np.array([(0, 0), (52, 0), (0, 70)], float)
    rim = path(ring, n=15, closed=True, smooth=False)
    heart = ring.mean(0)
    for x, z in rim:
        d = (heart - (x, z)) / np.linalg.norm(heart - (x, z))
        turn = np.stack([(0, 1.0, 0), (d[0], 0, d[1]), np.cross((0, 1.0, 0), (d[0], 0, d[1]))], 1)
        webs.append(extrude(fin, 8, 1.6, 1).turn(turn).move((x + d[0] * 5, BELT_Y + 36, z + d[1] * 5)))
    car.add('Ancillaries | Frame', join([plate, *webs]), 'Metal | Cast', name)
    edge = np.array([(x, BELT_Y + 38, z) for x, z in path(ring, n=12, closed=True, smooth=False)])
    middle = edge.mean(0)
    car.add('Ancillaries | Bolts', studs(middle + (edge - middle) * [.92, 1, .90], (0, 1, 0), 6, 6), 'Metal | Steel', name)

    spin = lambda m, x, z: m.turn(FORE).move((x, BELT_Y, z))
    wheels = [spin(grooved(r, 27, 6, spokes=5 if r > 45 else 0), x, z) for x, z, r in PULLEYS.values()]
    idler = spin(lathe([(-13, 0), (-13, TENSIONER[2]), (13, TENSIONER[2]), (13, 20), (9, 18), (9, 0)], 40, 'z'), *TENSIONER[:2])
    car.add('Ancillaries | Pulleys', join([*wheels, idler]), 'Metal | Steel', name)
    arm = extrude(hull(np.vstack([ellipse(17, 17, 24), ellipse(12, 12, 20, (58, 26))])), 14, 2, 1).turn(FORE).move((TENSIONER[0], BELT_Y + 32, TENSIONER[1]))
    drive = lathe([(0, 24), (BELT_Y - REAR + 13, 24)], 28, 'y').move((0, REAR, CRANK[2]))
    car.add('Ancillaries | Tensioner', join([arm, drive]), 'Metal | Satin', name)
    loop = around(list(PULLEYS.values()))
    car.add('Ancillaries | Belt', belt(loop, BELT_Y, 25), 'Rubber | Seal', name)


def _finned(r, length, ribs):
    """Machine housing around +Y with cooling grooves."""
    p = [(0, 0), (0, r - 10), (8, r)]
    for y in np.linspace(18, length - 24, ribs):
        p += [(y, r), (y + 1, r - 4), (y + 5, r - 4), (y + 6, r)]
    return lathe([*p, (length - 10, r), (length, r - 12), (length + 3, r - 30), (length + 3, 0)], 48, 'y', sharp=24)


def machines(car):
    name = 'Ancillaries'
    y = BELT_Y + 38
    at = lambda key, dy=0.0: np.array([PULLEYS[key][0], y + dy, PULLEYS[key][1]])
    # Alternator: slotted end bell, terminal post and a black cover.
    alternator = _finned(70, 128, 4).move(at('alternator'))
    slots = [box((5, 3, 24), .6, 1, (0, 128, 46)).turn(rotation((0, 1, 0), a)).move(at('alternator')) for a in np.arange(0, 360, 22.5)]
    lugs = [lathe([(8, 0), (8, 12), (46, 12), (46, 0)], 18, 'y').move(at('alternator') + [x, 0, z]) for x, z in ringed(3, 78, 40)]
    car.add('Alternator | Body', join([alternator, *lugs]), 'Metal | Cast', name)
    car.add('Alternator | Slots', join(slots), 'Trim | Black', name)
    end = join([canister(30, 13, 3, 30).turn(np.array([[1.0, 0, 0], [0, 0, 1], [0, -1, 0]])).move(at('alternator', 129)),
                lathe([(0, 6), (20, 6), (20, 0)], 6, 'y').move(at('alternator', 126) + [34, 0, 22])])
    car.add('Alternator | End', end, 'Trim | Black', name)
    cable = wire([at('alternator', 146) + [34, 0, 22], at('alternator', 170) + [52, 0, 40], (300, 2752, 640), (420, 2690, 700), (489, 2660, 716)], 7, 34, 12)
    # Air conditioning compressor with two hoses, power steering pump and its valve block.
    comp = _finned(58, 150, 2).move(at('compressor'))
    head = box((74, 40, 34), 7, 2, at('compressor', 122) + [0, 0, 62])
    car.add('Compressor | Body', join([comp, head]), 'Metal | Cast', name)
    lines = [ribbed([at('compressor', 122) + [x, 0, 76], at('compressor', 124) + [x, 0, 112], (-250 + x, 2752, 850), (-380 + x * .4, 2690, 820), (-440, 2600, 700)], r, 46, sides=16)
             for x, r in ((-20, 10), (18, 14))]
    pump = join([_finned(44, 86, 1).move(at('pump')), box((96, 74, 52), 9, 2, at('pump', 64) + [18, 0, 42]), box((58, 48, 40), 7, 2, at('pump', 96) + [34, 0, 8])])
    car.add('Hydraulic pump | Body', pump, 'Metal | Satin', name)
    valves = [lathe([(0, 11), (30, 11), (33, 8), (33, 0)], 20, 'z').move(at('pump', dy) + [dx, 0, 66]) for dx, dy in ((-10, 44), (18, 44), (46, 44), (4, 82), (32, 82))]
    car.add('Hydraulic pump | Valves', join(valves), 'Trim | Black', name)
    car.add('Hydraulic pump | Bolts', studs([at('pump', dy) + [dx, 0, 68] for dx, dy in ((-24, 34), (60, 34), (-24, 94), (60, 94))], (0, 0, 1), 5, 5), 'Metal | Steel', name)
    # Water pump, thermostat housing and the oil module with its black filter.
    snail = tube(path([at('water', 30) + [56 * np.cos(t), 0, 56 * np.sin(t)] for t in np.linspace(-1.2, 3.4, 16)] + [at('water', 30) + [-116, 0, 26]], n=50), np.linspace(12, 24, 50), 18)
    water = join([_finned(46, 58, 1).move(at('water')), snail])
    car.add('Water pump | Body', water, 'Metal | Cast', name)
    module = [box((120, 88, 66), 12, 3, (226, 2650, 452)), box((60, 60, 90), 10, 2, (196, 2642, 508)), *[box((6, 90, 72), 1.5, 1, (x, 2650, 452)) for x in (186, 206, 246, 266)]]
    car.add('Oil module | Housing', join(module), 'Metal | Cast', name)
    grip = [lathe([(0, 0), (0, 44), (6, 47), (112, 47), (120, 40), (124, 26), (124, 0)], 48, 'y').move((236, 2694, 452)),
            lathe([(122, 17), (138, 17), (138, 0)], 6, 'y').move((236, 2694, 452)),
            *[box((4, 40, 5), 1, 1, (0, 92, 46.5)).turn(rotation((0, 1, 0), a)).move((236, 2694, 452)) for a in np.arange(0, 360, 24)]]
    car.add('Oil filter', join(grip), 'Trim | Gloss', name)
    car.add('Ancillaries | Hoses', join([cable, *lines]), 'Rubber | Seal', name)
    car.add('Ancillaries | Plugs', join([plug(at('alternator', 110) + [-30, 0, 62], (0, .4, 1)), plug(at('compressor', 60) + [-60, 0, 22], (-1, 0, .3)),
                                         plug((290, 2650, 470), (1, .2, 0))]), 'Trim | Black', name)


def reservoirs(car):
    """Expansion tank behind the engine, and the small one of the intercooler circuit at its right."""
    name = 'Reservoirs'
    c = np.array([0, 2812.0, 812.0])
    body = [box((252, 164, 66), 20, 4, c + [0, 0, 33]), box((252, 164, 66), 20, 4, c + [0, 0, -31])]
    lip = extrude(rounded_rect(268, 180, 24), 5, 1.6).move(c + [0, 0, -1])
    ribs = [box((9, 168, 128), 3, 1, c + [x, 0, 1]) for x in (-68, 0, 68)]
    neck = lathe([(60, 30), (82, 30), (82, 0)], 36, 'z').move(c)
    car.add('Expansion tank | Body', join([*body, lip, *ribs, neck]), 'Plastic | Natural', name)
    a = np.linspace(0, 2 * np.pi, 96, endpoint=False)
    grip = np.column_stack([np.cos(a), np.sin(a)]) * (34 - 1.6 * (np.sin(a * 16) > 0))[:, None]
    bar = box((52, 9, 10), 3, 2, c + [0, 0, 108])
    cap_ = extrude(grip, 22, 3, 2).move(c + [0, 0, 80])
    car.add('Expansion tank | Cap', join([cap_, bar]), 'Plastic | Blue', name)
    small = [lathe([(-50, 0), (-50, 30), (-42, 38), (26, 38), (36, 26), (52, 20), (52, 0)], 36, 'z').move((-424, 2640, 786)), box((44, 60, 60), 9, 2, (-424, 2674, 776))]
    car.add('Intercooler tank | Body', join(small), 'Plastic | Natural', name)
    car.add('Intercooler tank | Cap', canister(25, 20, 3, 28).move((-424, 2640, 836)), 'Trim | Black', name)
    straps = [box((10, 172, 4), 1, 1, c + [x, 0, 69]) for x in (-88, 88)]
    feet = [box((24, 22, 70), 3, 1, c + [x, y, -96]) for x in (-108, 108) for y in (-78, 78)]
    car.add('Expansion tank | Brackets', join([*straps, *feet]), 'Metal | Satin', name)
    hoses = [tube(path(p, n=44), r, 18) for p, r in (
        ([c + [86, -60, -58], c + [92, -96, -90], (150, 2660, 640), (30, 2636, 590), (6, 2590, 566)], 15),
        ([c + [-112, -40, 22], c + [-150, -60, 26], (-262, 2664, 842), (-272, 2560, 800), (-236, 2490, 752)], 8),
        ([c + [112, -40, 22], c + [150, -60, 26], (258, 2664, 842), (274, 2560, 800), (236, 2490, 752)], 8),
        ([(-424, 2640, 738), (-420, 2640, 690), (-380, 2620, 620), (-250, 2622, 560)], 10))]
    car.add('Reservoirs | Hoses', join(hoses), 'Rubber | Seal', name)
    marks = [text('MAX', 11, .5, .02, 0, 1.05).turn(np.array([[-1.0, 0, 0], [0, 0, 1], [0, 1, 0]])).move(c + [86, 82.4, 20]),
             text('MIN', 11, .5, .02, 0, 1.05).turn(np.array([[-1.0, 0, 0], [0, 0, 1], [0, 1, 0]])).move(c + [86, 82.4, -20]),
             *[box((30, .8, 1.4), .2, 1, c + [54, 82.4, z]) for z in (20, -20)]]
    car.add('Expansion tank | Marks', join(marks), 'Trim | Black', name)


def oil(car):
    """Dry sump tank under the left filler, with the oil cooler in the airflow behind it."""
    name = 'Oil system'
    ring = rounded(np.array([(560, 330), (690, 330), (716, 470), (700, 700), (650, 742), (572, 742)], float), 26)
    tank = extrude(ring, 176, 14, 3).turn(FORE).move((0, 2046, 0))
    swages = [extrude(ring * [1.0, 1.0] + [2.5, 0], 9, 3, 1).turn(FORE).move((0, y, 0)) for y in (1920, 1966, 2012)]
    cap_yz = bp.side([bp.FILLER_CAP])[0]
    neck = tube(path([(640, 1960, 730), (690, 1964, 800), (740, cap_yz[0], cap_yz[1] - 24), (772, cap_yz[0], cap_yz[1])], n=26), 30, 24)
    car.add('Oil tank | Body', join([tank, *swages]), 'Metal | Graphite', name)
    car.add('Oil tank | Neck', neck, 'Rubber | Seal', name)
    fins, tray = core((210, 262, 52), 20)
    turn = frame((.62, -.70, .20))
    put = lambda m: m.turn(turn).move((640, 2160, 470))
    car.add('Oil cooler | Fins', put(fins), 'Trim | Chassis', name)
    car.add('Oil cooler | Tray', put(tray), 'Metal | Graphite', name)
    lines = [tube(path(p, n=60), 13, 16) for p in (
        [(566, 1980, 380), (520, 1980, 330), (480, 2060, 240), (440, 2300, 222), (350, 2520, 380), (290, 2620, 440)],
        [(610, 2190, 356), (560, 2230, 300), (470, 2330, 236), (400, 2500, 300), (330, 2560, 420), (290, 2636, 480)],
        [(560, 2150, 352), (510, 2180, 290), (452, 2320, 262), (380, 2510, 330), (320, 2584, 460), (270, 2640, 540)])]
    car.add('Oil system | Lines', join(lines), 'Rubber | Seal', name)
    clips = [band(*along(p, f), 13.4, 10) for p in (path([(566, 1980, 380), (520, 1980, 330), (480, 2060, 240)], n=20),) for f in (.2, .8)]
    car.add('Oil system | Clips', join(clips), 'Metal | Steel', name)


def hydraulics(car):
    """Reservoir, twin accumulators and gearbox cooler behind the right door."""
    name = 'Hydraulics'
    base = [box((140, 150, 90), 12, 3, (-640, 1950, 420)), box((96, 110, 70), 9, 2, (-650, 1954, 500)), box((120, 26, 120), 5, 2, (-640, 1866, 440))]
    car.add('Hydraulics | Block', join(base), 'Metal | Cast', name)
    jars = [canister(42, 150, 14, 40).move((-660 + x, 1920 + y, 520)) for x, y in ((0, 0), (12, 88))]
    lids = [lathe([(0, 44), (16, 44), (20, 38), (20, 0)], 40, 'z').move((-660 + x, 1920 + y, 664)) for x, y in ((0, 0), (12, 88))]
    car.add('Hydraulics | Accumulators', join(jars), 'Trim | Gloss', name)
    car.add('Hydraulics | Lids', join(lids), 'Metal | Graphite', name)
    solenoids = [lathe([(0, 13), (34, 13), (38, 9), (38, 0)], 20, 'x').turn(np.diag([1.0, 1, 1])).move((-572, 1900 + k * 30, 424)) for k in range(4)]
    car.add('Hydraulics | Solenoids', join(solenoids), 'Trim | Black', name)
    fins, tray = core((210, 262, 52), 20)
    turn = frame((-.62, -.70, .20))
    put = lambda m: m.turn(turn).move((-640, 2160, 470))
    car.add('Gearbox cooler | Fins', put(fins), 'Trim | Chassis', name)
    car.add('Gearbox cooler | Tray', put(tray), 'Metal | Graphite', name)
    pipes = [tube(path(p, n=60), 11, 14) for p in (
        [(-600, 2190, 356), (-540, 2150, 290), (-480, 2020, 230), (-330, 1900, 226), (-150, 1800, 240)],
        [(-560, 2150, 352), (-500, 2100, 300), (-450, 1990, 262), (-320, 1880, 262), (-150, 1770, 280)])]
    steel = [wire(p, 4, 50, 10) for p in (
        [(-600, 1890, 470), (-520, 1870, 520), (-506, 2300, 640), (-470, 2640, 690), (-300, 2700, 760), (-60, 2690, 800), (100, 2690, 810)],
        [(-600, 1880, 440), (-530, 1866, 500), (-516, 2300, 622), (-486, 2650, 672), (-484, 2860, 700), (-486, 2912, 742)])]
    car.add('Hydraulics | Hoses', join(pipes), 'Rubber | Seal', name)
    car.add('Hydraulics | Steel lines', join(steel), 'Metal | Steel', name)


def cooling(car):
    """Sill pipes of both water circuits and the fans behind the nose radiators."""
    name = 'Plumbing'
    main_left = [(-60, 1884, 520), (60, 1868, 470), (240, 1862, 430), (440, 1850, 330), (640, 1840, 238), (800, 1780, 214), (836, 1640, 212), (836, 700, 212), (820, 560, 214),
                 (700, 470, 236), (600, 380, 262), (548, 120, 292), (520, -300, 300), (470, -560, 300), (330, -628, 300)]
    main_right = [(-250, 2600, 560), (-430, 2560, 420), (-486, 2300, 262), (-520, 2020, 226), (-700, 1860, 216), (-812, 1770, 214), (-836, 1640, 212), (-836, 700, 212), (-820, 560, 214),
                  (-700, 470, 236), (-600, 380, 262), (-548, 120, 292), (-520, -300, 300), (-470, -560, 300), (-330, -628, 300)]
    cool_left = [(150, 2016, 838), (300, 1880, 640), (470, 1856, 420), (660, 1838, 280), (806, 1770, 256), (842, 1640, 254), (842, 700, 254), (826, 556, 256), (690, 455, 278),
                 (590, 360, 300), (560, 110, 326), (548, -300, 336), (500, -600, 340), (330, -676, 350)]
    pipes, rubber, clips = [], [], []
    for route, r in ((main_left, 22), (main_right, 22), (cool_left, 14), ([(-x, y, z) for x, y, z in cool_left], 14)):
        p = path(route, n=170)
        # Between engine and heat shield there is only just room, so keep clear of the wall.
        behind = (p[:, 2] > 300 - r) & (p[:, 1] > 1700)
        p[behind, 1] = np.maximum(p[behind, 1], 1845 + r)
        pipes.append(tube(p, r, 16))
        for f in (.10, .26, .40, .62, .80, .94):
            c, d = along(p, f)
            rubber.append(lathe([(-34, r), (-34, r + 3), (34, r + 3), (34, r)], 22, d, c))
            clips += [band(c + d * q, d, r + 3) for q in (-24, 24)]
    car.add('Plumbing | Pipes', join(pipes), 'Metal | Satin', name)
    car.add('Plumbing | Sleeves', join(rubber), 'Rubber | Seal', name)
    car.add('Plumbing | Clips', join(clips), 'Metal | Steel', name)
    # Behind the fans the pipes branch: across to both side radiators, to two electric pumps and back to the heater.
    branches, joints_, pumps = [], [], []
    for sx in (1, -1):
        runs = [([(330, -628, 300), (392, -596, 262), (470, -548, 246), (556, -520, 262)], 15), ([(520, -300, 300), (560, -380, 356), (590, -470, 384), (588, -524, 380)], 15),
                ([(330, -676, 350), (300, -596, 392), (180, -566, 398), (0, -560, 398)], 13), ([(470, -560, 300), (380, -500, 250), (270, -478, 236), (206, -470, 240)], 12),
                ([(150, -470, 244), (90, -474, 262), (30, -500, 300), (0, -520, 340), (0, -560, 396)], 12), ([(206, -452, 256), (300, -400, 288), (380, -240, 318), (420, -40, 352), (430, 120, 420), (426, 186, 520)], 9),
                ([(486, -430, 300), (430, -420, 262), (300, -392, 232), (150, -388, 226), (0, -388, 226)], 10)]
        for points, r in runs:
            p = path([(sx * x, y, z) for x, y, z in points], n=46)
            branches.append(tube(p, r, 14))
            joints_ += [band(*along(p, f), r + .4, 8) for f in (.06, .94)]
        pumps += [lathe([(-34, 0), (-34, 22), (-28, 27), (20, 27), (26, 20), (34, 18), (34, 0)], 30, 'x').move((sx * 176, -468, 246)), plug((sx * 176, -444, 262), (0, 1, .4))]
        joints_.append(box((44, 40, 6), 2, 1, (sx * 176, -468, 216)))
    car.add('Plumbing | Branches', join(branches), 'Rubber | Seal', name)
    car.add('Plumbing | Pumps', join(pumps), 'Trim | Black', name)
    car.add('Plumbing | Branch clips', join(joints_), 'Metal | Steel', name)
    # One thin line runs back under the floor to the gearbox end of the engine.
    line = [(486, -430, 300), (476, -250, 262), (520, 80, 236), (640, 380, 200), (742, 560, 182), (768, 760, 180), (768, 1560, 180), (700, 1760, 184), (520, 1856, 226), (330, 1866, 330), (214, 1872, 440)]
    car.add('Plumbing | Return line', wire(line, 7, 110, 12), 'Rubber | Seal', name)
    fins, tray, wheels = [], [], []
    for size, at, facing, fans in (((500, 230, 34), (0, -636, 300), (0, -1, .10), ((-122, 0), (122, 0))),
                                   ((196, 210, 30), (570, -560, 300), (.30, -1, 0), ((0, 0),)), ((196, 210, 30), (-570, -560, 300), (-.30, -1, 0), ((0, 0),))):
        turn = frame(facing)
        a, b = core(size, 18)
        fins.append(a.turn(turn).move(at))
        tray.append(b.turn(turn).move(at))
        wheels += [fan(96 if len(fans) == 1 else 106).move((x, y, -38)).turn(turn).move(at) for x, y in fans]
    car.add('Radiators | Fins', join(fins), 'Metal | Graphite', name)
    car.add('Radiators | Trays', join(tray), 'Trim | Black', name)
    car.add('Radiators | Fans', join(wheels), 'Trim | Chassis', name)


def harness(car):
    """Main looms along the bay, with the two engine computers on the bulkhead."""
    name = 'Ancillaries'
    looms = [ribbed(p, 9, 90) for p in (
        [(330, 1872, 800), (300, 1866, 690), (250, 1872, 560), (120, 1880, 545), (0, 1886, 556), (-120, 1880, 545), (-250, 1872, 560), (-300, 1866, 690), (-330, 1872, 800)],
        [(330, 2560, 640), (300, 2610, 660), (230, 2632, 690), (180, 2640, 830), (60, 2662, 850), (-90, 2660, 850), (-210, 2640, 830), (-300, 2610, 660), (-330, 2560, 640)])]
    car.add('Harness | Looms', join(looms), 'Rubber | Seal', name)
    boxes, plugs = [], []
    for sx in (1, -1):
        c = np.array([sx * 392, 1862.0, 830])
        boxes += [box((120, 24, 104), 4, 2, c), *[box((112, 5, 4), 1, 1, c + [0, 13, z]) for z in np.linspace(-38, 38, 7)]]
        plugs += [plug(c + [x, 8, -52], (0, .2, -1), (44, 18, 22)) for x in (-28, 28)]
    car.add('Harness | Computers', join(boxes), 'Metal | Satin', name)
    car.add('Harness | Plugs', join(plugs), 'Trim | Black', name)


def build(car):
    frame_(car)
    machines(car)
    reservoirs(car)
    oil(car)
    hydraulics(car)
    cooling(car)
    harness(car)
