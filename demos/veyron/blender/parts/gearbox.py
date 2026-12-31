"""Seven-speed twin-clutch gearbox ahead of the engine, the drive to both axles and the rear final drive."""
import numpy as np

from kernel.curves import ellipse
from kernel.mesh import grid, join
from kernel.solids import box, cap, extrude, lathe, tube

from .fittings import plug, ringed, studs
from .kit import bolt, emblem


# Distance along the car, half width, half height, centre height and squareness of each section.
STATIONS = [(1898, 158, 158, 350, 2.1), (1884, 160, 160, 350, 2.1), (1866, 160, 160, 350, 2.1), (1852, 148, 150, 348, 2.2), (1800, 140, 140, 344, 2.3), (1752, 132, 134, 338, 2.6),
            (1722, 122, 124, 332, 3.0), (1600, 113, 115, 327, 3.4), (1420, 100, 104, 320, 3.4), (1310, 90, 94, 315, 3.2), (1236, 76, 80, 310, 2.8), (1196, 58, 60, 306, 2.4), (1184, 54, 54, 306, 2.2)]


def section(y):
    """The case at one or more distances along the car."""
    at = [s[0] for s in STATIONS[::-1]]
    return [np.interp(y, at, [s[k] for s in STATIONS[::-1]]) for k in (1, 2, 3, 4)]


def casing(car):
    """Ribbed magnesium case that tapers from the clutch bell to the front output."""
    stations = STATIONS
    rows = np.array([np.column_stack([ellipse(w, h, 72, (0, z), power=p)[:, 0], np.full(72, y), ellipse(w, h, 72, (0, z), power=p)[:, 1]]) for y, w, h, z, p in stations])
    body = grid(rows, wrap_u=True)
    body = body if ((body.v - [0, 1500, 330]) * body.n)[:, [0, 2]].sum() > 0 else body.flip()
    ends = [cap(rows[0], (0, 1, 0)), cap(rows[-1], (0, -1, 0))]
    hoops = []
    for y, k in ((1846, 1.05), (1724, 1.05), (1560, 1.05), (1416, 1.05), (1300, 1.05)):
        w, h, z, p = section(y)
        a = ellipse(w * k, h * k, 64, power=p)
        hoops.append(extrude(a, 15, 3, 1).turn(np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]])).move((0, y + 7, z)))
        spots = ellipse(w * k + 3, h * k + 3, 14, start=.2, power=p)
        hoops += [lathe([(-14, 0), (-14, 9), (16, 9), (16, 0)], 14, 'y').move((x, y, z + q)) for x, q in spots]
    # Casting ribs along the case between its flanges, then diagonal ones over both flanks.
    ribs = []
    for y0, y1 in ((1732, 1838), (1568, 1716), (1424, 1552), (1242, 1408)):
        y = np.linspace(y0, y1, 8)
        w, h, z, p = [section(y)[k][:, None] for k in range(4)]
        for a in np.radians((22, 45, 68, 90, 112, 135, 158, 202, 225, 250, 290, 315, 338)):
            c, s = np.cos(a), np.sin(a)
            k = 2 / p
            spine = np.hstack([w * np.sign(c) * np.abs(c) ** k, y[:, None], z + h * np.sign(s) * np.abs(s) ** k])
            ribs.append(tube(spine, 3.8, 8))
    for y0, y1 in ((1590, 1708), (1444, 1546), (1322, 1402)):
        for sx in (1, -1):
            for za, zb in ((-70, 70), (70, -70)):
                w0, w1 = section(np.array([y0, y1]))[0]
                ribs.append(tube([(sx * (w0 - 1), y0, 326 + za), (sx * (w1 + w0) / 2, (y0 + y1) / 2, 326 + (za + zb) / 2), (sx * (w1 - 1), y1, 326 + zb)], 5, 8))
    car.add('Gearbox | Case', join([body, *ends, *hoops, *ribs]), 'Metal | Cast', 'Gearbox')
    bell = [(x, 1899, 350 + z) for x, z in ringed(14, 150, 8)]
    car.add('Gearbox | Bell bolts', studs(bell, (0, 1, 0), 6, 6), 'Metal | Steel', 'Gearbox')
    mark = emblem(44, 5, .8).turn(np.array([[0, 1.0, 0], [-1, 0, 0], [0, 0, 1]])).move((0, 1778, 474))
    car.add('Gearbox | Cipher', mark, 'Metal | Satin', 'Gearbox')


def controls(car):
    """Two banks of black pressure valves on the actuator block between the gear sets."""
    dark, light = [], []
    _, h, z, _ = section(1600)
    up, side = float(z + h) + 10, float(section(1390)[0]) + 13
    for k in range(5):
        x = -58 + k * 29
        dark.append(lathe([(0, 0), (0, 11), (4, 13), (56, 13), (60, 11), (60, 0)], 24, 'y').move((x, 1600, up)))
        dark.append(box((18, 24, 16), 3, 1, (x, 1672, up)))
        light.append(box((28, 52, 30), 5, 2, (x, 1574, up - 4)))
        light.append(bolt(4.6, 5, True, 12).move((x, 1562, up + 11)))
    for k in range(3):
        z = 276 + k * 42
        dark.append(lathe([(0, 0), (0, 11), (4, 13), (56, 13), (60, 11), (60, 0)], 24, 'y').move((side, 1380, z)))
        dark.append(box((16, 24, 18), 3, 1, (side, 1452, z)))
        light.append(box((30, 54, 32), 5, 2, (side - 6, 1352, z)))
        dark.append(lathe([(0, 0), (0, 11), (4, 13), (56, 13), (60, 11), (60, 0)], 24, 'y').move((-side, 1380, z)))
        light.append(box((30, 54, 32), 5, 2, (6 - side, 1352, z)))
    dark += [plug((116, 1700, 392), (1, 0, .5), (34, 18, 26)), plug((0, 1690, 462), (0, .3, 1), (26, 16, 22))]
    car.add('Gearbox | Valves', join(dark), 'Trim | Black', 'Gearbox')
    car.add('Gearbox | Valve blocks', join(light), 'Metal | Satin', 'Gearbox')


def drive(car):
    """Shaft to the front axle, and the one that runs back past the right side of the engine."""
    front = [tube([(0, 118, 300), (0, 1186, 306)], 28, 26)]
    front += [lathe([(-14, 0), (-14, 46), (-6, 50), (6, 50), (14, 46), (14, 0)], 32, 'y').move((0, y, z)) for y, z in ((150, 300), (1164, 306))]
    car.add('Propeller shaft', join(front), 'Metal | Steel', 'Gearbox')
    side = np.array([-208.0, 0, 246])
    rear = [tube([side + [0, 1846, 0], side + [0, 2572, 0]], 19, 22)]
    rear += [lathe([(-12, 0), (-12, 32), (12, 32), (12, 0)], 28, 'y').move(side + [0, y, 0]) for y in (1862, 2214, 2556)]
    car.add('Rear drive shaft', join(rear), 'Metal | Steel', 'Gearbox')
    boxes = [box((104, 74, 118), 20, 3, (-186, 1826, 268)), box((120, 84, 128), 22, 3, (-172, 2598, 278))]
    car.add('Transfer cases', join(boxes), 'Metal | Cast', 'Gearbox')


def differential(car):
    c = np.array([0, 2716.0, 343])
    shell = [box((236, 214, 176), 46, 5, c), lathe([(-140, 0), (-140, 70), (-128, 76), (128, 76), (140, 70), (140, 0)], 44, 'x').move(c)]
    shell += [box((7, 226, 186), 2, 1, c + [x, 0, 0]) for x in np.linspace(-84, 84, 7)]
    shell += [box((250, 7, 160), 2, 1, c + [0, y, 0]) for y in (-60, 60)]
    car.add('Rear differential | Case', join(shell), 'Metal | Cast', 'Gearbox')
    spots = [c + [s * 141, y, z] for s in (1, -1) for y, z in ringed(8, 58)]
    bolts = join([studs([p for p in spots if p[0] * s > 0], (s, 0, 0), 5, 5) for s in (1, -1)])
    car.add('Rear differential | Bolts', bolts, 'Metal | Steel', 'Gearbox')
    lock = [lathe([(-24, 0), (-24, 34), (18, 34), (24, 28), (24, 0)], 32, 'y').move((0, 2838, 380)), plug((0, 2866, 380), (0, 1, .2))]
    car.add('Rear differential | Actuator', join(lock), 'Trim | Black', 'Gearbox')


def build(car):
    casing(car)
    controls(car)
    drive(car)
    differential(car)
