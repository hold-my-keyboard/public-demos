"""Everything that turns or slides inside the W16: crank, rods, pistons, cams, valves and chains."""
import numpy as np

from kernel.curves import ellipse, path, unit
from kernel.mesh import join
from kernel.solids import box, extrude, lathe, rotation, tube

from .fittings import around, chain, sprocket
from .kit import bolt
from .w16 import (CRANK, CROWN, CYLINDERS, DECK, EXHAUST_PEAK, FRONT, INTAKE_PEAK, LIFT, OFFSET, REAR, ROD, THROW, bank_point,
                  crankpins)

CAMS = {'Intake': (-54.0, 366.0), 'Exhaust': (54.0, 366.0)}     # Outwards and up the bank.
DUR = 240.0             # Crank degrees a valve stays open.
CHAIN_Y = FRONT + 18


def lift_at(angle):
    """Valve lift for a crank angle away from the peak."""
    a = np.abs((np.asarray(angle, float) + 360) % 720 - 360)
    return np.where(a < DUR / 2, LIFT * np.cos(np.pi * a / DUR) ** 2, 0.0)


def crankshaft(car):
    """Nine main bearings and eight throws, 45 degrees apart in firing order."""
    c = CRANK
    car.joint('Crank', parent='Internals', pivot=tuple(c), axis=(0, -1, 0), kind='spin', travel=(0, 720), label='Crankshaft',
              explode=(0, 0, -150), data={'throw': THROW / 1000, 'rod': ROD / 1000})
    pins = crankpins()
    steel, dark = [], []
    ends = [REAR - 64, *[y for _, y in pins], FRONT + 6]
    bearing = lambda y, w: lathe([(-w / 2, 0), (-w / 2, 31), (w / 2, 31), (w / 2, 0)], 36, 'y').move((0, y, c[2]))
    for k in range(9):
        lo, hi = ends[k + 1], ends[k]
        inside = 28 if 0 < k < 8 else 0
        w = hi - lo - (56 if 0 < k < 8 else 28)
        steel.append(bearing((hi + lo) / 2 + (0 if inside else (14 if k == 0 else -14)), w))
    # A web is a teardrop: a boss round the pin and a heavy disc opposite.
    t = np.radians(np.linspace(-82, 82, 22))
    boss = np.column_stack([33 * np.sin(t), THROW + 33 * np.cos(t)])
    w = np.radians(np.linspace(112, 248, 34))
    disc = np.column_stack([87 * np.sin(w), 87 * np.cos(w)])
    outline = np.vstack([boss, disc])[::-1]
    flat = np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]])
    for angle, y in pins:
        turn = rotation((0, 1, 0), np.degrees(angle))
        pin = lathe([(-18.5, 0), (-18.5, 28), (18.5, 28), (18.5, 0)], 32, 'y').move((0, 0, THROW))
        steel.append(pin.turn(turn).move((0, y, c[2])))
        for side in (-1, 1):
            web = extrude(outline, 9.5, 1.6, 1).turn(flat).move((0, side * 23.3 + 4.75, 0))
            dark.append(web.turn(turn).move((0, y, c[2])))
    snout = lathe([(0, 0), (0, 40), (9, 40), (9, 31), (30, 31), (30, 24), (74, 24), (74, 0)], 36, 'y').move((0, REAR - 74, c[2]))
    plate = lathe([(-20, 0), (-20, 52), (-8, 52), (-8, 34), (0, 34), (0, 0)], 48, 'y').move((0, FRONT + 6, c[2]))
    car.add('Crank | Journals', join([*steel, snout, plate]), 'Metal | Polished', 'Crank')
    car.add('Crank | Webs', join(dark), 'Metal | Steel', 'Crank')
    cog = sprocket(30, 21, 14).turn(flat).move((0, CHAIN_Y + 7, c[2]))
    car.add('Crank | Sprocket', cog, 'Metal | Steel', 'Crank')


def piston():
    """Forged piston around its pin, crown up."""
    r = 42.8
    lands = [(-8, 40.6), (-8, r), (8, r)]
    for z in (10, 16.4, 23):
        lands += [(z, r), (z, r - 2.2), (z + 1.9, r - 2.2), (z + 1.9, r)]
    crown = lathe([*lands, (CROWN - 1.2, r), (CROWN, r - 1.2), (CROWN, 30), (CROWN - 4.5, 24), (CROWN - 5.5, 0)], 56, 'z', sharp=24)
    under = lathe([(-8, 40.6), (14, 37), (17, 0)], 40, 'z').flip()
    # Slipper skirts on the thrust faces, cut away over the pin.
    a = np.radians(np.linspace(-38, 38, 14))
    skirts = []
    for s in (1, -1):
        out = np.column_stack([s * np.cos(a) * r, np.sin(a) * r])
        ins = np.column_stack([s * np.cos(a[::-1]) * (r - 3), np.sin(a[::-1]) * (r - 3)])
        skirts.append(extrude(np.vstack([out, ins]), 22, 0).move((0, 0, -26)))
    bosses = [lathe([(12.5, 11), (12.5, 16.5), (30, 16.5), (30, 11)], 24, 'y').turn(np.diag([1.0, s, 1])) for s in (1, -1)]
    walls = [box((44, 3.4, 26), 1, 1, (0, s * 28, 4)) for s in (1, -1)]
    return join([crown, under, *skirts, *bosses, *walls])


def rod():
    """I-section rod hanging from the piston pin, with a bolted cap on the big end."""
    turn = np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]])
    lay = lambda m, thick: m.turn(turn).move((0, thick / 2, 0))
    eye = lambda r, hole, z, thick: lay(extrude(ellipse(r, r, 40, (0, z)), thick, 1, 1, holes=[ellipse(hole, hole, 32, (0, z))]), thick)
    beam = [(-11, -12), (-15, -ROD + 36), (-24, -ROD + 22), (24, -ROD + 22), (15, -ROD + 36), (11, -12)]
    web = lay(extrude(np.array(beam, float), 7, .8, 1), 7)
    ribs = [lay(extrude(np.array([(s * 7, -13), (s * 10.6, -ROD + 34), (s * 17, -ROD + 23), (s * 24, -ROD + 23), (s * 15, -ROD + 37),
                                  (s * 11.4, -13)][::s], float), 16, 1, 1), 16) for s in (1, -1)]
    shoulders = [box((13, 16.4, 30), 2, 1, (s * 32, 0, -ROD)) for s in (1, -1)]
    screws = [bolt(5.6, 9, False, 6).turn(rotation((1, 0, 0), 180)).move((s * 32, 0, -ROD - 15)) for s in (1, -1)]
    pin = lathe([(-30, 0), (-30, 11), (30, 11), (30, 0)], 24, 'y')
    return join([eye(17, 11, 0, 20), eye(39, 28.4, -ROD, 17), web, *ribs, *shoulders, *screws]), pin


def pistons(car):
    names, rods = [], []
    for c in CYLINDERS:
        height, lean = c.slider()
        name = f'Piston.{c.number}'
        car.joint(name, parent='Internals', pivot=tuple(c.at(height)), axis=tuple(c.axis), kind='slide', travel=(-THROW * 2, 0),
                  stand=c.frame(), explode=tuple(c.axis * 215),
                  data={'cylinder': c.number, 'phase': c.phase, 'offset': c.turn * OFFSET / 1000, 'turn': c.turn,
                        'pin': float(np.degrees(c.pin_angle - c.lean)), 'top': tuple(c.at(DECK - 8))})
        names.append(name)
        # Lean is measured at the big end, so the rod itself turns the other way.
        car.joint(f'Rod.{c.number}', parent=name, pivot=tuple(c.at(height)), axis=(0, 1, 0), kind='hinge', travel=(-25, 25),
                  stand=c.frame(-lean))
        rods.append(f'Rod.{c.number}')
    car.share('Piston', piston(), 'Metal | Satin', names)
    beam, pin = rod()
    car.share('Piston pin', pin, 'Metal | Polished', names)
    car.share('Rod', beam, 'Metal | Steel', rods)


def lobe(peak):
    """Cam lobe in the XZ plane. `peak` is the crank angle at which it stands on its valve."""
    a = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    r = 17 + lift_at(np.degrees(a) * 2)
    turn = np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]])
    face = extrude(np.column_stack([r * np.sin(a), r * np.cos(a)])[::-1], 11, .7, 1).turn(turn).move((0, 5.5, 0))
    return face.turn(rotation((0, 1, 0), peak))


def camshafts(car):
    """One shaft works all the inlet valves of a bank and one all its exhaust valves."""
    for side, sx in (('L', 1), ('R', -1)):
        ours = [c for c in CYLINDERS if c.side == sx]
        for kind, (a, d) in CAMS.items():
            at = bank_point(a, CRANK[1], d, sx)
            name = f'Cam {kind.lower()}.{side}'
            # Chains turn the shafts the same way as the crank at half its speed.
            car.joint(name, parent='Head.' + side, pivot=tuple(at), axis=(0, -1, 0), kind='spin', travel=(0, 360),
                      explode=tuple(sx * np.array([.7, 0, 0]) * 95 + [0, 0, 67]))
            peak = INTAKE_PEAK if kind == 'Intake' else EXHAUST_PEAK
            down = np.degrees(np.arctan2(-sx, -1))      # From the shaft towards its followers, down the bank.
            shaft = lathe([(FRONT + 4, 0), (FRONT + 4, 13), (REAR - 82, 13), (REAR - 82, 0)], 28, 'y').move((at[0], 0, at[2]))
            lobes, journals = [], []
            for c in ours:
                # Turning clockwise as seen from behind takes an angle down, so a later peak starts further on.
                rest = down + (c.phase + peak) / 2
                lobes += [lobe(rest).move((at[0], c.y + dy, at[2])) for dy in (-17, 17)]
                journals.append(lathe([(-6, 13), (-6, 16.4), (6, 16.4), (6, 13)], 28, 'y').move((at[0], c.y, at[2])))
            car.add(f'Cam {kind} | Lobes.{side}', join(lobes), 'Metal | Polished', name)
            car.add(f'Cam {kind} | Shaft.{side}', join([shaft, *journals]), 'Metal | Steel', name)
            flat = np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]])
            wheel = [sprocket(37, 26, 11).turn(flat).move((at[0], CHAIN_Y + 5.5, at[2])),
                     lathe([(-9, 0), (-9, 27), (9, 27), (9, 0)], 32, 'y').move((at[0], CHAIN_Y + 10, at[2]))]
            car.add(f'Cam {kind} | Phaser.{side}', join(wheel), 'Metal | Steel', name)


def valve_line(c, kind):
    """Head and tip of a valve pair. The two rows need different angles to reach the same shaft."""
    s = -1 if kind == 'Intake' else 1
    a0 = c.on_deck(DECK + 6) + s * 21
    a1 = s * (42 if c.row * s < 0 else 60)
    return bank_point(a0, c.y, DECK + 6, c.side), bank_point(a1, c.y, 340, c.side)


def valves(car):
    for kind, r in (('Intake', 17.0), ('Exhaust', 15.0)):
        peak = INTAKE_PEAK if kind == 'Intake' else EXHAUST_PEAK
        head = lathe([(-3, 0), (-3, r - 1.5), (-1, r), (1, r), (5, r * .55), (11, 4.2), (20, 3), (112, 3), (112, 0)], 28, 'z', sharp=40)
        keeper = lathe([(98, 0), (98, 12), (101.5, 12), (104, 6), (104, 0)], 24, 'z')
        pair = join([m.move((0, dy, 0)) for m in (head, keeper) for dy in (-17, 17)])
        names, springs = [], {1: [], -1: []}
        t = np.linspace(0, 5.5, 66)
        coil = np.column_stack([10 * np.cos(2 * np.pi * t), 10 * np.sin(2 * np.pi * t), 52 + 45 * t / 5.5])
        spring = tube(coil, 1.9, 7)
        rockers = {1: [], -1: []}
        for c in CYLINDERS:
            foot, tip = valve_line(c, kind)
            up = unit(tip - foot)
            across = unit(np.cross((0, 1, 0), up))
            stand = np.stack([across, np.cross(up, across), up], 1)
            name = f'{kind} valve.{c.number}'
            side = 'L' if c.side > 0 else 'R'
            car.joint(name, parent='Head.' + side, pivot=tuple(foot), axis=tuple(up), kind='slide', travel=(-LIFT, 0), stand=stand,
                      explode=tuple(np.array([c.side * .7, 0, .7]) * -120), data={'peak': (c.phase + peak) % 720, 'duration': DUR})
            names.append(name)
            springs[c.side] += [spring.move((0, dy, 0)).turn(stand).move(foot) for dy in (-17, 17)]
            a, d = CAMS[kind]
            hinge = bank_point(a + (24 if a < 0 else -24), c.y, d - 34, c.side)
            top = foot + up * 113
            for dy in (-17, 17):
                arm = path([hinge + [0, dy, 0], (hinge + top) / 2 + [0, dy, 3], top + [0, dy, 0]], n=6)
                rockers[c.side].append(tube(arm, 4.4, 8))
                rockers[c.side].append(lathe([(-5, 0), (-5, 6.5), (5, 6.5), (5, 0)], 14, 'y').move((hinge + top) / 2 + [0, dy, 5]))
        car.share(f'{kind} valves', pair, 'Metal | Polished' if kind == 'Intake' else 'Metal | Titanium', names)
        for sx, side in ((1, 'L'), (-1, 'R')):
            car.add(f'{kind} springs.{side}', join(springs[sx]), 'Metal | Graphite', 'Valve gear.' + side)
            car.add(f'{kind} rockers.{side}', join(rockers[sx]), 'Metal | Steel', 'Valve gear.' + side)


def timing(car):
    """Chains at the gearbox end: crank to a shaft in the vee, then out to each head."""
    x0, z0 = CRANK[0], CRANK[2]
    vee = np.array([0.0, 508.0])
    loops = [(np.array(around([(x0, z0, 28), (*vee, 44)])), 0)]
    for sx in (1, -1):
        a, d = CAMS['Intake']
        inner, outer = bank_point(a, 0, d, sx), bank_point(-a, 0, d, sx)
        loops.append((np.array(around([(*vee, 30), (inner[0], inner[2], 34)])), 13 if sx > 0 else -13))
        loops.append((np.array(around([(inner[0], inner[2], 35), (outer[0], outer[2], 35)])), 0))
    links = [chain(np.column_stack([p[:, 0], np.full(len(p), CHAIN_Y + dy), p[:, 1]]), (0, 1, 0)) for p, dy in loops]
    car.add('Timing | Chains', join(links), 'Metal | Graphite', 'Internals')
    flat = np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]])
    middle = [sprocket(r, t, 11).turn(flat).move((vee[0], CHAIN_Y + dy + 5.5, vee[1])) for r, t, dy in ((46, 32, 0), (32, 22, 13), (32, 22, -13))]
    hub = lathe([(-24, 0), (-24, 14), (40, 14), (40, 0)], 24, 'y').move((vee[0], CHAIN_Y, vee[1]))
    car.add('Timing | Idler', join([*middle, hub]), 'Metal | Steel', 'Internals')
    rails = []
    for sx in (1, -1):
        inner = bank_point(CAMS['Intake'][0], 0, CAMS['Intake'][1], sx)
        end = np.array([inner[0], inner[2]])
        d = unit(end - vee)
        n = np.array([-d[1], d[0]])
        for s in (1, -1):
            run = [vee + d * f * np.linalg.norm(end - vee) + n * s * (38 + 5 * np.sin(np.pi * f)) for f in np.linspace(.2, .8, 9)]
            rails.append(tube([(p[0], CHAIN_Y + (13 if sx > 0 else -13), p[1]) for p in run], 5, 8))
    car.add('Timing | Rails', join(rails), 'Trim | Black', 'Internals')


def build(car):
    crankshaft(car)
    pistons(car)
    camshafts(car)
    valves(car)
    timing(car)
