"""Undertray, suspension, driveline and the dark panels that close off the wheel housings."""
import numpy as np

from kernel.curves import path, unit
from kernel.mesh import grid, join
from kernel.solids import box, extrude, frame, lathe, rounded_rect, sweep, tube
from shape import blueprint as bp


def undertray(car):
    """Flat carbon floor from the splitter to the diffuser, cut around the wheels."""
    outline = [(0, -905), (330, -878), (600, -770), (800, -640), (872, -520), (872, -440), (552, -404), (552, 404), (872, 440), (900, 700),
               (900, 2200), (872, 2262), (512, 2292), (512, 2860), (0, 2860)]
    ring = np.array([*outline, *[(-x, y) for x, y in outline[::-1] if x > 0]], float)
    floor = extrude(ring, 7).turn(np.diag([1.0, 1, -1])).move((0, 0, 133))
    car.add('Undertray', floor, 'Trim | Chassis')
    # Short walls from the floor up to the wheel housings. Without them the floor's edge shows as a loose line.
    for name, x, y0, y1, top in (('front', 554, -404, 404, 156), ('rear', 514, 2292, 2860, 184)):
        wall = grid(np.array([[(x, y, z) for y in (y0, y1)] for z in (126, top)], float))
        car.add('Undertray | Wall ' + name, wall.two_sided(1.5), 'Trim | Chassis', both=True)
    for side, sx in (('L', 1), ('R', -1)):
        strip = np.array([(sx * 925, y, z) for y, z in ((420, 128), (700, 128), (1500, 128), (2280, 128))], float)
        car.add('Undertray | Edge.' + side, sweep(path(strip, n=30), rounded_rect(34, 9, 3), up=(0, 0, 1)), 'Carbon')


def _coil(centre, axis, radius, pitch, turns, wire):
    t = np.linspace(0, turns * 2 * np.pi, int(turns * 26))
    p = np.column_stack([radius * np.cos(t), radius * np.sin(t), pitch * t / (2 * np.pi)])
    return tube(p @ frame(axis).T + centre, wire, 10)


def corner(car, name, spot, inner, sx, side, driven_from):
    """Double wishbones, upright, damper and drive shaft for one wheel."""
    y, z, x = spot['y'], spot['z'], spot['x']
    hub = x - 78
    arms = []
    for zo, zi, reach, r in ((z - 118, z - 104, 168, 13), (z + 122, z + 104, 128, 11)):
        ball = np.array([sx * hub, y, zo])
        for dy in (-reach, reach):
            root = np.array([sx * inner, y + dy, zi])
            arms.append(tube(path([ball, ball * .5 + root * .5 + [0, 0, 5], root], n=12), r, 14))
            arms.append(lathe([(-22, 0), (-22, 20), (22, 20), (22, 0)], 22, 'y').move(root))
        arms.append(lathe([(-17, 0), (-17, 21), (17, 21), (17, 0)], 22, 'z').move(ball))
    car.add(f'{name} | Wishbones.{side}', join(arms), 'Metal | Steel')
    knuckle = box((58, 104, 262), 18, 3, (sx * (hub + 6), y, z))
    bearing = lathe([(-48, 0), (-48, 62), (34, 62), (40, 54), (40, 0)], 40, 'x').turn(np.diag([sx, 1.0, 1])).move((sx * (hub + 18), y, z))
    car.add(f'{name} | Upright.{side}', join([knuckle, bearing]), 'Metal | Cast')
    a, b = np.array([sx * (hub - 96), y + 44, z - 70]), np.array([sx * (inner + 24), y + 44, z + 330])
    d = unit(b - a)
    size = np.linalg.norm(b - a)
    damper = join([tube([a, a + d * size * .58], 23, 24), tube([a + d * size * .5, b], 11, 16)])
    car.add(f'{name} | Damper.{side}', damper, 'Metal | Satin')
    car.add(f'{name} | Spring.{side}', _coil(a + d * size * .22, d, 36, 27, 8.5, 6.2), 'Metal | Titanium')
    shaft = tube([(sx * driven_from, y, z - 12), (sx * (hub - 40), y, z)], 17, 18)
    boots = []
    for at, way in ((driven_from + 20, 1), (hub - 66, -1)):
        profile = [(0, 26)] + [(k * 9 + 4, r) for k, r in enumerate((44, 34, 41, 31, 37, 27))] + [(62, 20)]
        m = lathe(profile, 28, 'x', sharp=70)
        m = m.turn(np.diag([sx * way, 1.0, 1.0])).move((sx * at, y, z - 6))
        boots.append(m)
    car.add(f'{name} | Drive shaft.{side}', shaft, 'Metal | Steel')
    car.add(f'{name} | Boots.{side}', join(boots), 'Rubber | Seal')


def suspension(car):
    for side, sx in (('L', 1), ('R', -1)):
        corner(car, 'Front suspension', bp.FRONT, 372, sx, side, 118)
        corner(car, 'Rear suspension', bp.REAR, 356, sx, side, 132)
        rod = tube([(sx * 366, -128, 322), (sx * 742, -132, 330)], 9, 14)
        car.add('Steering rack | Track rod.' + side, rod, 'Metal | Steel')
    car.add('Steering rack', tube([(-380, -128, 320), (380, -128, 320)], 27, 24), 'Metal | Cast')
    front = join([box((250, 230, 170), 40, 4, (0, 6, 322)), lathe([(-118, 0), (-118, 66), (118, 66), (118, 0)], 36, 'x').move((0, 0, 326))])
    car.add('Front differential', front, 'Metal | Cast')
    rear = join([box((270, 250, 190), 44, 4, (0, 2716, 340)), lathe([(-132, 0), (-132, 72), (132, 72), (132, 0)], 36, 'x').move((0, 2710, 343))])
    car.add('Rear differential', rear, 'Metal | Cast')
    car.add('Propeller shaft', tube([(0, 120, 300), (0, 1100, 262)], 30, 24), 'Metal | Steel')
    gearbox = [box((240, 330, 230), 40, 4, (0, 1960, 370)), box((210, 420, 170), 44, 4, (0, 1590, 326)), box((160, 330, 130), 36, 4, (0, 1240, 300))]
    car.add('Gearbox', join(gearbox), 'Metal | Cast')


def closings(car):
    """Fill the gap between wheel housing and bodywork behind each opening."""
    for name, spot, radius, rest in (('front', bp.FRONT, 402, 130), ('rear', bp.REAR, 428, 130)):
        z = float(bp.fit_z(spot['z'] + 7))
        for end, a in (('ahead', 212), ('behind', -32)):
            t = np.radians(a)
            y0, z0 = spot['y'] - radius * np.cos(t), z + radius * np.sin(t)
            rows = np.array([[(x, y0, z0), (x, y0, rest)] for x in np.linspace(560, 962, 6)])
            g = grid(rows)
            car.add(f'Closing panel | {name} {end}', g.two_sided(.5), 'Trim | Chassis', both=True)


def build(car, shell=None):
    undertray(car)
    suspension(car)
    closings(car)
