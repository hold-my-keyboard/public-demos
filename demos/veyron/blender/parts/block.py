"""Crankcase, cylinder heads and cam covers: the castings that hold the W16 together."""
import numpy as np

from kernel.curves import ellipse, path, rounded
from kernel.mesh import grid, join
from kernel.solids import box, cap, extrude, frame, lathe, place, rounded_rect, tube

from .fittings import hull, plug, ribbed, ringed, studs, wire
from .kit import bolt
from .w16 import BORE, COVER, CRANK, CYLINDERS, DECK, FRONT, HALF, HEAD, PITCH, REAR, SPLIT, bank_point, on_bank

Y0, Y1 = FRONT + 35, REAR - 75           # Heads and decks. The chain case and the damper sit beyond them.
MID, LONG = (Y0 + Y1) / 2, Y1 - Y0
# An XY drawing stood up across the car, facing the nose.
FORE = np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]])


def _corner(a, d, sx):
    p = bank_point(a, 0, d, sx)
    return p[0], p[2]


def silhouette():
    """Section through the crankcase, clockwise from the inner edge of the left deck."""
    left = [_corner(-HALF, DECK, 1), _corner(HALF, DECK, 1), (205, 408), (172, 388), (166, 330), (178, 318), (178, 286)]
    right = [(-x, z) for x, z in left[::-1]]
    return left + right + [(-34, 512), (34, 512)]


def crankcase(car):
    ring = np.array(silhouette(), float)
    n = len(ring)
    strips = []
    for k in range(n):
        a, b = ring[k], ring[(k + 1) % n]
        if np.allclose(sorted([a[0], b[0]]), sorted([_corner(-HALF, DECK, 1)[0], _corner(HALF, DECK, 1)[0]])) or \
           np.allclose(sorted([a[0], b[0]]), sorted([_corner(-HALF, DECK, -1)[0], _corner(HALF, DECK, -1)[0]])):
            continue
        y = np.linspace(Y0, Y1, 2)
        g = grid(np.array([[(a[0], q, a[1]) for q in y], [(b[0], q, b[1]) for q in y]]))
        out = np.array([b[1] - a[1], 0, -(b[0] - a[0])])
        area = np.sum(ring[:, 0] * np.roll(ring[:, 1], -1) - ring[:, 1] * np.roll(ring[:, 0], -1))
        out = out * np.sign(area)
        strips.append(g if (g.n @ out).mean() > 0 else g.flip())
    walls = [cap(np.column_stack([ring[:, 0], np.full(n, y), ring[:, 1]]), (0, s, 0)) for y, s in ((Y0, -1), (Y1, 1))]
    car.add('Block | Case', join([*strips, *walls]), 'Metal | Cast', 'Block')

    # Drilled decks with their liners. Only seen with the heads off.
    plates, liners, jackets = [], [], []
    for sx in (1, -1):
        ours = [c for c in CYLINDERS if c.side == sx]
        outline = np.array([(-HALF, Y0), (HALF, Y0), (HALF, Y1), (-HALF, Y1)], float)
        holes = [ellipse(BORE / 2 / np.cos(SPLIT), BORE / 2, 44, (c.on_deck(), c.y)) for c in ours]
        water = [ellipse(5, 9, 12, (s * 104, y)) for s in (-1, 1) for y in np.linspace(Y0 + 40, Y1 - 40, 8)]
        face = cap(np.column_stack([outline, np.full(4, DECK)]), (0, 0, 1),
                   [np.column_stack([h, np.full(len(h), DECK)])[::-1] for h in [*holes, *water]])
        plates.append(on_bank(face, sx))
        jackets += [on_bank(cap(np.column_stack([h, np.full(len(h), DECK - 5)]), (0, 0, 1)), sx) for h in water]
        jackets += [on_bank(lathe([(DECK - .3, 6), (DECK + .4, 6), (DECK + .4, 0)], 10, 'z', (s * 88, y, 0)), sx)
                    for s in (-1, 1) for y in np.linspace(Y0 + 6, Y1 - 6, 9)]
        for c in ours:
            tube_ = lathe([(86, BORE / 2), (DECK + 5, BORE / 2)], 44, 'z').flip()
            v = tube_.turn(c.frame()).move(c.base)
            liners.append(v)
    car.add('Block | Decks', join(plates), 'Metal | Satin', 'Block')
    car.add('Block | Liners', join(liners), 'Metal | Polished', 'Block')
    car.add('Block | Passages', join(jackets), 'Trim | Black', 'Block')

    # Skirt: a buttress at every main bearing, a round pocket between them, and the bolted bedplate.
    ribs, pockets, heads = [], [], []
    pitch = np.linspace(Y0 + 18, Y1 - 18, 9)
    for sx in (1, -1):
        for y in pitch:
            fin = np.array([(sx * 170, 322), (sx * 196, 392), (sx * 238, 428), (sx * 214, 398), (sx * 200, 322)][::sx], float)
            ribs.append(extrude(fin, 9, 1, 1).turn(FORE).move((0, y + 4.5, 0)))
            heads.append(place(bolt(7, 7, False, 6), (sx * 194, y, 296), (0, 0, -1)))
            ribs.append(lathe([(276, 0), (276, 13), (326, 13), (326, 9), (326, 0)], 18, 'z').move((sx * 194, y, 0)))
        for a, b in zip(pitch[:-1], pitch[1:]):
            at = np.array([sx * 188, (a + b) / 2, 398])
            pockets.append(lathe([(-2, 19), (5, 19), (5, 14), (1, 12), (1, 0)], 28, 'z').turn(frame((sx * .77, 0, -.64))).move(at))
        ribs.append(box((34, LONG, 18), 4, 2, (sx * 190, MID, 304)))
        pipe = tube([(sx * 214, Y0 + 10, 424), (sx * 214, Y1 - 10, 424)], 11, 16)
        ribs.append(pipe)
    car.add('Block | Skirt', join(ribs), 'Metal | Cast', 'Block')
    car.add('Block | Core plugs', join(pockets), 'Metal | Steel', 'Block')
    bed = [box((356, LONG, 34), 8, 2, (0, MID, 270)), *[box((372, 24, 26), 4, 1, (0, y, 268)) for y in pitch]]
    car.add('Sump | Bedplate', join([*bed]), 'Metal | Satin', 'Sump')
    car.add('Sump | Bolts', join(heads), 'Metal | Steel', 'Sump')
    pan = [box((318, LONG - 16, 22), 9, 3, (0, MID, 246)), *[box((250, 7, 10), 2, 1, (0, y, 233)) for y in np.linspace(Y0 + 40, Y1 - 40, 9)],
           lathe([(0, 13), (8, 13), (8, 0)], 6, 'z').turn(np.diag([1.0, 1, -1])).move((90, MID, 236))]
    car.add('Sump | Pan', join(pan), 'Metal | Cast', 'Sump')


def ends(car):
    """Chain case at the gearbox end, water pump cover and damper at the free end."""
    top = [_corner(a, d, sx) for sx in (1, -1) for a, d in ((-HALF + 8, COVER - 6), (HALF - 8, COVER - 6), (HALF - 8, 250))]
    ring = [(150, 262), (178, 292), (188, 350), top[2], top[1], top[0], (52, 560), (-52, 560), top[3], top[4], top[5], (-188, 350), (-178, 292),
            (-150, 262)]
    outline = rounded(np.array(ring, float), 22)
    case = extrude(outline, 31, 5, 2).turn(FORE).move((0, Y0, 0))
    ribs = [box((8, 5, r), 1.5, 1, (0, 0, r / 2 + 84)).turn(np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])).move((0, FRONT + 3, 352))
            for a, r in ((np.radians(q), h) for q, h in ((-50, 180), (-34, 200), (-12, 100), (12, 100), (34, 200), (50, 180), (90, 60), (-90, 60)))]
    car.add('Block | Chain case', join([case, *ribs]), 'Metal | Cast', 'Block')
    rim = [q for q in path(outline, n=30, closed=True, smooth=False)]
    inner = np.array(rim) * [.94, .97] + [0, 12]
    car.add('Block | Chain case bolts', studs([(x, FRONT + 4, z) for x, z in inner], (0, -1, 0), 4.6, 4), 'Metal | Steel', 'Block')

    back = Y1
    plate = extrude(rounded(np.array([(158, 292), (150, 420), (76, 528), (-76, 528), (-150, 420), (-158, 292)], float), 24), 12, 3, 2).turn(FORE).move((0, back + 12, 0))
    pump = lathe([(0, 62), (16, 62), (22, 54), (34, 50), (38, 44), (38, 0)], 48, 'y').move((-74, back + 12, 444))
    snail = tube(path([(-74 + 50 * np.cos(t), back + 28, 444 + 50 * np.sin(t)) for t in np.linspace(-2.4, 1.2, 12)] + [(-20, back + 28, 520), (6, back + 28, 562)], n=40),
                 np.linspace(9, 20, 40), 16)
    big = lathe([(0, 44), (9, 44), (12, 38), (12, 0)], 40, 'y').move((82, back + 12, 440))
    car.add('Block | Rear cover', join([plate, pump, snail, big]), 'Metal | Cast', 'Block')
    spots = [(-74 + x, back + 24, 444 + z) for x, z in ringed(7, 56, 12)] + [(82 + x, back + 20, 440 + z) for x, z in ringed(5, 38)]
    spots += [(x, back + 12, z) for x, z in ((-140, 310), (140, 310), (-134, 412), (134, 412), (-66, 514), (66, 514), (0, 516))]
    car.add('Block | Rear cover bolts', studs(spots, (0, 1, 0), 4.6, 4), 'Metal | Steel', 'Block')
    groove = []
    for k in range(7):
        groove += [(k * 4.4, 91), (k * 4.4 + 2.2, 88)]
    damper = lathe([(-6, 30), (-6, 84), (0, 91), *groove, (31, 91), (34, 84), (30, 78), (26, 76), (26, 40), (36, 34), (36, 0)], 64, 'y', sharp=24)
    face = damper.move((0, REAR - 36, CRANK[2]))
    marks = [lathe([(0, 8), (.6, 8), (.6, 0)], 16, 'y').move((x, REAR - 9.6, CRANK[2] + z)) for x, z in ringed(6, 58)]
    car.joint('Damper', parent='Engine', pivot=tuple(CRANK), axis=(0, -1, 0), kind='spin', travel=(0, 720), explode=(0, 170, -150))
    car.add('Damper', face, 'Metal | Steel', 'Damper')
    car.add('Damper | Holes', join(marks), 'Trim | Black', 'Damper')
    car.add('Damper | Bolt', place(bolt(17, 12, False, 6), (0, REAR, CRANK[2]), (0, 1, 0)), 'Metal | Polished', 'Damper')


def port(w, h):
    """Rounded square port, as cast into the heads."""
    return ellipse(w, h, 28, power=3.4)


def head(car, side, sx):
    name = 'Head.' + side
    ours = sorted((c for c in CYLINDERS if c.side == sx), key=lambda c: c.y)
    ys = [c.y for c in ours]
    put = lambda m: on_bank(m, sx)
    body = box((2 * HALF, LONG, HEAD - DECK - 14), 5, 2, (0, MID, (HEAD + DECK) / 2 + 7))
    foot_ = extrude(np.array([(-HALF, Y0), (HALF, Y0), (HALF, Y1), (-HALF, Y1)], float), 14, holes=[ellipse(BORE / 2 + 1, BORE / 2 + 1, 40, (c.on_deck(), c.y)) for c in ours]).move((0, 0, DECK + 2.5))
    # Underside: a gasket cut out round every bore, and a shallow chamber with its plug behind each hole.
    sheet = np.array([(-HALF - 1, Y0 - 1), (HALF + 1, Y0 - 1), (HALF + 1, Y1 + 1), (-HALF - 1, Y1 + 1)], float)
    bore = [ellipse(BORE / 2 + 1, BORE / 2 + 1, 40, (c.on_deck(), c.y)) for c in ours]
    gasket = extrude(sheet, 2.2, holes=bore).move((0, 0, DECK + .2))
    rooms, seats, sparks = [], [], []
    for c in ours:
        rooms.append(lathe([(DECK + 2.6, BORE / 2 + 1), (DECK + 2.7, 38), (DECK + 9, 30), (DECK + 12, 16), (DECK + 13, 0)], 40, 'z', (c.on_deck(), c.y, 0)).flip())
        sparks.append(lathe([(DECK + 5, 0), (DECK + 5, 6), (DECK + 13, 6)], 16, 'z', (c.on_deck(), c.y, 0)))
        seats += [lathe([(DECK + 3, 15.5), (DECK + 3, 18), (DECK + 9, 18)], 24, 'z', (c.on_deck() + s * 21, c.y + dy, 0)) for s in (-1, 1) for dy in (-17, 17)]
    under = [q.flip() if (q.n[:, 2]).mean() > 0 else q for q in rooms]
    # Inner face: a machined strip with eight inlet ports. Outer face: the exhaust side.
    turn_in = np.stack([(0, 1, 0), (0, 0, 1), (1, 0, 0)], 1).astype(float) @ np.diag([-1.0, 1, -1])
    turn_out = np.stack([(0, 1, 0), (0, 0, 1), (1, 0, 0)], 1).astype(float)
    faces, bores, nuts = [], [], []
    for turn, at, w, h in ((turn_in, (-HALF, 0, 296), 22, 17), (turn_out, (HALF, 0, 286), 18, 17)):
        across = [ellipse(37, 30, 28, (turn[1, 0] * y, 0), power=3) for y in ys]
        outline = hull(np.vstack(across))
        ring = [port(w, h) + [turn[1, 0] * y, 0] for y in ys]
        faces.append(extrude(outline, 6, 1, 1, holes=ring).turn(turn).move(at))
        bores += [cap(np.column_stack([q, np.full(len(q), .8)]), (0, 0, 1)).turn(turn).move(at) for q in ring]
        nuts += [bolt(4.6, 9, False, 6).turn(turn).move(np.array(at) + turn @ np.array([turn[1, 0] * (y + 36.5), s * 21, 6]))
                 for y in [ys[0] - PITCH, *ys] for s in (1, -1)]
    webs = [box((10, 9, 52), 3, 1, (s * (HALF + 3), y + 36.5, 336)) for y in ys[:-1] for s in (-1, 1)]
    back = [lathe([(0, 21), (4, 21), (6, 18), (3, 16), (3, 0)], 28, 'y').move((a, Y1 - .5, d)) for a, d in ((-62, 300), (0, 288), (62, 300))]
    lug = [box((54, 24, 40), 6, 2, (s * 70, Y1 + 6, 338)) for s in (-1, 1)]
    car.add('Head | Casting.' + side, put(join([body, foot_, *webs, *lug])), 'Metal | Cast', name)
    car.add('Head | Gasket.' + side, put(gasket), 'Metal | Steel', name)
    car.add('Head | Chambers.' + side, put(join(under)), 'Metal | Satin', name)
    car.add('Head | Seats.' + side, put(join([*seats, *sparks])), 'Metal | Polished', name)
    car.add('Head | Flange faces.' + side, put(join(faces)), 'Metal | Satin', name)
    car.add('Head | Ports.' + side, put(join(bores)), 'Trim | Black', name)
    car.add('Head | Studs.' + side, put(join([*nuts, *back])), 'Metal | Steel', name)


def cover(car, side, sx):
    """Flat cam cover with scalloped edges, eight coils in two rows and their harness."""
    name = 'Cam cover.' + side
    ours = sorted((c for c in CYLINDERS if c.side == sx), key=lambda c: c.y)
    put = lambda m: on_bank(m, sx)
    y0, y1 = FRONT + 2, Y1 + 4
    length, middle = y1 - y0, (y0 + y1) / 2
    # The front end is wider, over the phasers, and rounded.
    base = rounded(np.array([(-HALF - 4, y0 + 18), (HALF + 4, y0 + 18), (HALF + 4, y1), (-HALF - 4, y1)], float), [44, 44, 14, 14])
    rail = extrude(base, 12, 2, 2).move((0, 0, HEAD))
    dome = extrude(rounded(np.array([(-HALF + 9, y0 + 24), (HALF - 9, y0 + 24), (HALF - 9, y1 - 9), (-HALF + 9, y1 - 9)], float), [40, 40, 16, 16]),
                   COVER - HEAD, 13, 4).move((0, 0, HEAD))
    bosses, screws, fins = [], [], []
    for s in (-1, 1):
        for y in np.linspace(y0 + 66, y1 - 24, 7):
            at = (s * (HALF - 5), y)
            bosses.append(lathe([(HEAD - 2, 13), (HEAD + 21, 13), (HEAD + 23, 11), (HEAD + 23, 0)], 22, 'z', (*at, 0)))
            screws.append(bolt(6.2, 6, True, 16).move((*at, HEAD + 23)))
        for y in np.linspace(y0 + 100, y1 - 60, 6):
            wedge = np.array([(0, 0), (s * 13, 0), (0, 27)][::s], float)
            fins.append(extrude(wedge, 6, .8, 1).turn(FORE).move((s * (HALF - 11), y + 3, HEAD + 11)))
    for a, y in ((-58, y1 - 6), (0, y1 - 6), (58, y1 - 6)):
        screws.append(bolt(6.2, 6, True, 16).move((a, y, HEAD + 12)))
    car.add('Cam cover | Shell.' + side, put(join([rail, dome, *bosses, *fins])), 'Metal | Graphite', name)
    car.add('Cam cover | Screws.' + side, put(join(screws)), 'Metal | Steel', name)
    coils, clips, leads = [], [], []
    for k, c in enumerate(ours):
        a = c.row * 11
        spin = np.radians(24 * c.row)
        turn = np.array([[np.cos(spin), -np.sin(spin), 0], [np.sin(spin), np.cos(spin), 0], [0, 0, 1]])
        body = [extrude(rounded_rect(46, 36, 9), 20, 4, 2), extrude(rounded_rect(30, 24, 7), 27, 3, 2), box((15, 22, 12), 2, 1, (c.row * 27, 0, 10)),
                lathe([(0, 10), (9, 10), (9, 0)], 18, 'z', (-c.row * 24, 12, 0))]
        coils += [m.turn(turn).move((a, c.y, COVER)) for m in body]
        clips.append(bolt(4.6, 5, True, 14).move(turn @ np.array([-c.row * 24, 12, 9]) + [a, c.y, COVER]))
        end = turn @ np.array([c.row * 34, 0, 10]) + [a, c.y, COVER]
        leads.append(wire([end, end + [c.row * 12, 8, 5], (c.row * 78, c.y + 22, COVER + 5), (74, c.y + 34, COVER + 5)] if c.row > 0 else
                          [end, end + [-9, 10, 6], (-40, c.y + 36, COVER + 6), (30, c.y + 38, COVER + 6), (74, c.y + 48, COVER + 5)], 2.8, 26, 7))
    loom = ribbed([(74, y1 - 40, COVER + 5), (74, middle, COVER + 5), (74, y0 + 80, COVER + 5), (60, y0 + 40, COVER + 2), (20, y0 + 6, COVER - 14)], 7, 84)
    car.add('Coils | Bodies.' + side, put(join(coils)), 'Trim | Black', name)
    car.add('Coils | Screws.' + side, put(join(clips)), 'Metal | Steel', name)
    car.add('Coils | Leads.' + side, put(join([*leads, loom])), 'Rubber | Seal', name)
    # Cam position sensors and phaser valves on the rounded front end.
    nose = []
    for a in (-46, 46):
        nose += [lathe([(COVER - 4, 16), (COVER + 14, 16), (COVER + 17, 13), (COVER + 17, 0)], 24, 'z', (a, y0 + 58, 0)),
                 plug((a, y0 + 58, COVER + 15), (.5, -.3, 1), (17, 12, 18))]
    nose.append(plug((0, y0 + 50, COVER - 2), (0, -.4, 1), (18, 14, 20)))
    car.add('Cam cover | Sensors.' + side, put(join(nose)), 'Trim | Black', name)


def build(car):
    crankcase(car)
    ends(car)
    for side, sx in (('L', 1), ('R', -1)):
        head(car, side, sx)
        cover(car, side, sx)
