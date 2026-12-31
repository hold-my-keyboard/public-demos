"""Cockpit: dashboard, engine-turned console, dials, wheel, bucket seats and trim."""
import numpy as np

from kernel.curves import Cubic, Outline, chord, ellipse, monotone, path, rounded, smoothstep, unit
from kernel.mesh import Mesh, autosmooth, facing_out, grid, hem, join, offset, trim, vertex_normals
from kernel.solids import box, cap, extrude, frame, lathe, place, rotation, rounded_rect, sweep, text, tube
from shape import blueprint as bp
from shape.fields import ahead, behind, line

from .kit import Caster, emblem

WHEEL = np.array([393.0, 806.0, 768.0])
WHEEL_AXIS = unit([0, .954, .30])
DIALS = np.array([393.0, 668.0, 819.0])
SEAT_X = 392.0


def box_uv(m, tile):
    """Planar texture coordinates from the dominant axis of every triangle."""
    face = np.abs(m.n[m.f].mean(1)).argmax(1)
    parts = []
    for axis in range(3):
        f = m.f[face == axis]
        if not len(f):
            continue
        q = Mesh(m.v, f, m.n).compact()
        u, w = [(1, 2), (0, 2), (0, 1)][axis]
        parts.append(q.copy(uv=q.v[:, [u, w]] / tile))
    return join(parts)


# Dashboard ------------------------------------------------------------------------------

def dash_profile(x, base):
    """Section through the dashboard at a distance from the centre line."""
    a = np.abs(x)
    y0 = np.interp(a, base[:, 0], base[:, 1]) + 26
    end = smoothstep(a, 560, 790)
    # Open a bay behind the centre console, so its panel rises clear of the brow.
    bay = 1 - smoothstep(a, 128, 205)
    # A second, deeper one for the dials in front of the driver.
    pod = 1 - smoothstep(np.abs(x - DIALS[0] + 6), 138, 176)
    z = lambda v, fall=0.0: v - fall * end
    y = lambda v, back, cut, dials=0: v - back * end - cut * bay - dials * pod
    return np.array([
        (y0, z(858, 0)), (y0 + 60, z(864, 2)), (np.maximum(y0 + 100, 440 - 20 * end), z(868, 8)),
        (y(560, 40, 30, 20), z(868, 16)), (y(640, 70, 84, 74), z(856, 24)), (y(694, 86, 122, 112), z(828, 30)),
        (y(717, 92, 138, 118), z(786, 32)), (y(716, 88, 128, 92), z(742, 30)), (y(700, 74, 100, 34), z(698, 24)),
        (y(676, 56, 60), z(652, 14)), (y(640, 36, 20), z(614, 4)), (580 - 16 * end, z(594, 0)), (500, 588)])


def dashboard(car, shell):
    e = shell.e
    base = e.x[:e.belt + 1, e.cowl][:, :2]
    xs = np.linspace(-784, 784, 113)
    rows = np.array([path(np.column_stack([np.full(13, x), dash_profile(x, base)]), n=54) for x in xs])
    skin = grid(rows)
    skin = skin if skin.n[:, 2].mean() > 0 else skin.flip()
    skin = skin.copy(uv=np.column_stack([skin.v[:, 0], np.tile(np.linspace(0, 620, 54), 113)]) / 180)

    # Glovebox lid cut from the passenger side, hinged along its lower edge.
    lid = Outline(rounded([(-196, 716), (-196, 634), (-600, 640), (-628, 712)], 16))
    zone = lambda grow: (lambda q: np.where(q.v[:, 1] > 600, lid(q.v[:, [0, 2]])[0] + grow, 400))
    rest = trim(skin, lambda q: -zone(0)(q), 1.2, 1, 10)
    door = trim(skin, zone(0), 1.6, 1, 10)
    car.joint('Glovebox', pivot=(-412, 662, 632), axis=(-1, 0, 0), kind='hinge', travel=(0, 52), label='Glovebox')
    car.add('Dashboard | Leather', join([rest, hem(rest, 1, 5, where=lambda p: (p[:, 2] < 730) & (p[:, 1] > 610)
                                                   & (p[:, 2] > 622) & (p[:, 0] < -190) & (p[:, 0] > -634))]), 'Leather | Dark')
    car.add('Glovebox | Lid', join([door, hem(door, 1.4, 9), offset(door, -10).flip()]), 'Leather | Dark', 'Glovebox')
    ring = np.column_stack([lid.p[:, 0], np.full(len(lid.p), 684.0), lid.p[:, 1]])
    c = ring.mean(0)
    walls = [ring + [0, -2, 0], c + (ring - c) * [.97, 1, .92] - [0, 60, 0], c + (ring - c) * [.94, 1, .85] - [0, 210, 0]]
    bin_ = grid(np.array(walls), wrap_u=True)
    bin_ = bin_ if ((bin_.v - c) * bin_.n)[:, [0, 2]].sum() < 0 else bin_.flip()
    car.add('Glovebox | Bin', join([bin_, cap(walls[-1], (0, 1, 0))]), 'Suede')
    cast = Caster(skin)
    on = lambda xz: cast.cast(np.column_stack([np.asarray(xz)[:, 0], np.full(len(xz), 1500.0), np.asarray(xz)[:, 1]]), (0, -1, 0))
    p, n = on(np.array([(-168, 742), (168, 742)]))
    knob = lathe([(-3, 17), (4, 17), (8, 14.5), (9.5, 9), (10, 0)], 40, 'z')
    car.add('Dashboard | Release knobs', join([place(knob, a, b) for a, b in zip(p, n)]), 'Metal | Polished')

    # Stitched seam along the brow, and the demister slot under the screen.
    x = np.concatenate([np.linspace(-745, -140, 100), np.linspace(140, 745, 100)])
    seam, m = cast.from_above(np.column_stack([x, np.full(200, 0.0) + np.array([dash_profile(v, base)[4, 0] for v in x])]))
    car.add('Dashboard | Stitching', join([box((4.6, 1.3, 1.2), .4, 1, q) for q in seam + m * .5]), 'Leather | Stitch')
    slot, m = cast.from_above(np.column_stack([np.linspace(-560, 560, 80), np.interp(np.abs(np.linspace(-560, 560, 80)),
                                                                                    base[:, 0], base[:, 1]) + 82]))
    car.add('Dashboard | Demister', sweep(slot + m * .5, rounded_rect(2.4, 17, 1), up=m), 'Trim | Black')
    end_vents(car, cast)
    return cast


def end_vents(car, cast):
    """Tall lens-shaped outlets at both ends of the dashboard."""
    t = np.linspace(0, 2 * np.pi, 56, endpoint=False)
    outline = np.stack([31 * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** 1.15, 78 * np.sin(t)], 1)
    p, n = cast.cast([(704, 1500, 744)], (0, -1, 0))
    axis = unit(n[0] * [1, 1, .4])
    put = lambda m: place(m, p[0] + axis * 2, axis)
    lens = lambda k, z: np.column_stack([outline * k, np.full(56, z)])
    bezel = grid(np.array([lens(1.34, -4), lens(1.30, 4), lens(1.16, 7), lens(1.02, 5), lens(.98, -12)]), wrap_u=True)
    car.add('Vent | Bezel', put(bezel if bezel.n[:, 2].mean() > 0 else bezel.flip()), 'Metal | Satin', both=True)
    car.add('Vent | Dark', put(cap(lens(.98, -11), (0, 0, 1))), 'Trim | Black', both=True)
    slats = []
    for x in (-13, 0, 13):
        h = 78 * np.sqrt(max(1 - (abs(x) / 31) ** 1.5, 0)) * .95
        slats.append(sweep([(x * .8, -h, -2), (x * 1.1, 0, 4), (x * .8, h, -2)], ellipse(1.6, 6, 12), up=(0, 0, 1)))
    car.add('Vent | Slats', put(join(slats)), 'Metal | Polished', both=True)


# Centre console -------------------------------------------------------------------------

SPINE = [(652, 872), (672, 838), (706, 776), (752, 700), (806, 628), (868, 566), (944, 520), (1030, 494), (1120, 484),
         (1204, 482)]


class Console:
    """Flat drawing (across, along) mapped onto the curved spine of the console."""

    def __init__(self):
        p = np.array(SPINE, float)
        t = chord(p, .5)
        fine = Cubic(t, p)(np.linspace(0, t[-1], 800))
        self.s = chord(fine)
        self.c = Cubic(self.s[::20], fine[::20])
        self.length = self.s[-1]

    def __call__(self, xs, proud=0.0):
        xs = np.asarray(xs, float)
        c, d = self.c(xs[:, 1]), unit(self.c(xs[:, 1], 1))
        n = np.column_stack([np.zeros(len(xs)), -d[:, 1], d[:, 0]])
        crown = 3.2 * (1 - (xs[:, 0] / 130) ** 2)
        return np.column_stack([xs[:, 0], c]) + n * (proud + crown)[:, None], n

    def bend(self, m, x, s, lift=0.0):
        """Stand an XY part on the console, its Y pointing up the panel."""
        p, n = self(np.array([[x, s]]), lift)
        return place(m, p[0], n[0], (0, -1, .001))

    def wrap(self, m, x, s, lift=0.0):
        """Lay a wide part over the curve, reading left to right from the seats."""
        p, n = self(np.column_stack([-m.v[:, 0] - x, s - m.v[:, 1]]), lift)
        v = p + n * m.v[:, 2:]
        return Mesh(v, m.f, vertex_normals(v, m.f), m.uv)


def _egg(half, length, top=8.0, foot=0.0, n=150):
    """Outline of the metal panel: round at both ends, gently waisted."""
    s = np.linspace(0, 1, n)
    w = np.where(s < .19, np.sqrt(np.clip(1 - (1 - s / .19) ** 2, 0, 1)), 1.0)
    w = np.where(s > .80, np.sqrt(np.clip(1 - ((s - .80) / .20) ** 2, 0, 1)), w) * (1 - .07 * np.sin(np.pi * np.clip((s - .15) / .7, 0, 1)))
    y = top + s * (length - top - foot)
    right = np.column_stack([half * w, y])
    left = np.column_stack([-half * w, y])[::-1]
    return path(np.vstack([right, left[1:-1]]), n=200, closed=True, smooth=False)


def console(car):
    c = Console()
    edge = _egg(112, c.length)
    ring = Outline(edge)
    x, s = np.meshgrid(np.linspace(-118, 118, 41), np.linspace(0, c.length, 110))
    flat = np.stack([x.ravel(), s.ravel()], 1)
    p, n = c(flat)
    plate = grid(p.reshape(110, 41, 3), n.reshape(110, 41, 3))
    plate = plate.copy(uv=flat / 40, x=flat[:, 0], s=flat[:, 1])
    plate = facing_out(plate)
    plate = trim(plate, lambda q: ring(np.stack([q.fields['x'], q.fields['s']], 1))[0], 0, 1, 7)
    car.add('Console | Panel', join([plate, hem(plate, 1.4, 5)]), 'Metal | Turned')
    ridge = lambda grow, lift: c(_grown(edge, grow), lift)[0]
    gap = np.array([ridge(0, -4), ridge(2, -9), ridge(13, -9), ridge(14, -2)])
    car.add('Console | Shadow gap', _up(grid(gap, wrap_u=True)), 'Trim | Black')
    ribs = []
    for k in range(6, 200, 13):
        a, b = c(_grown(edge, 1)[k:k + 1], -4)[0][0], c(_grown(edge, 13)[k:k + 1], -4)[0][0]
        ribs.append(tube([a, b], 1.5, 6))
    car.add('Console | Gap ribs', join(ribs), 'Trim | Black')
    frame_ = np.array([ridge(13.5, -10), ridge(14, 3), ridge(17, 6), ridge(36, 5), ridge(42, 0), ridge(46, -12),
                       ridge(52, -60)])
    car.add('Console | Surround', _up(grid(frame_, wrap_u=True)), 'Trim | Surround')

    dial = lambda m, x, s, lift=1.0: c.bend(m, x, s, lift)
    clock(car, dial)
    for x in (-60, 60):
        vent(car, dial, x, 128, 'L' if x > 0 else 'R')
    button = lathe([(-2, 19), (3, 19), (5, 17.6), (5, 16.6)], 48, 'z')
    car.add('Console | Hazard ring', dial(button, 0, 152), 'Metal | Polished')
    for name, at, label in (('Hazard', 152, 'Hazard lights'), ('Start', c.length - 36, 'Start button')):
        p, n = c(np.array([[0, at]]), 0)
        car.joint(name, pivot=tuple(p[0]), axis=tuple(-n[0]), kind='slide', travel=(0, 2.2), label=label)
    car.add('Console | Hazard', dial(lathe([(1, 16.5), (5.5, 15.4), (7, 10), (7.4, 0)], 40, 'z'), 0, 152), 'Badge | Enamel', 'Hazard')
    tri = extrude(rounded([(-6, -4.4), (6, -4.4), (0, 6)], .8), .5, holes=[rounded([(-3.6, -2.9), (3.6, -2.9), (0, 3.5)], .4)])
    car.add('Console | Hazard mark', dial(tri.move((0, 0, 7.1)), 0, 152), 'Badge | White', 'Hazard')
    rotary(car, c, 232, 'EB', '98.5')
    slot = c.wrap(extrude(_lens(98, 6.6), 3.4, 1.2, holes=[_lens(88, 2.6)]), 0, 300)
    car.add('Console | Disc slot', slot, 'Metal | Polished')
    car.add('Console | Disc slot dark', c.wrap(extrude(_lens(89, 3.0), .8), 0, 300, .2), 'Trim | Black')
    rotary(car, c, 366, 'CLIMATE', '21')
    shifter(car, c)
    start = lathe([(-1, 23), (4, 23), (6, 21.4), (6, 20), (3.4, 19.4)], 56, 'z')
    car.add('Console | Start ring', dial(start, 0, c.length - 36), 'Metal | Polished')
    car.add('Console | Start button', dial(lathe([(2, 19), (5.6, 18.4), (6.6, 14), (6.9, 0)], 48, 'z'), 0, c.length - 36), 'Metal | Satin', 'Start')
    car.add('Console | Start text', dial(text('START', 7.2, .3, .01, 0, 1.1).move((0, 0, 6.8)), 0, c.length - 36), 'Trim | Black', 'Start')
    return c


def _grown(ring, amount):
    t = unit(np.roll(ring, -1, 0) - np.roll(ring, 1, 0))
    n = np.stack([t[:, 1], -t[:, 0]], 1)
    area = np.sum(ring[:, 0] * np.roll(ring[:, 1], -1) - ring[:, 1] * np.roll(ring[:, 0], -1))
    return ring + n * np.sign(area) * amount


def _up(m):
    return m if (m.n[:, 1] + m.n[:, 2]).mean() > 0 else m.flip()


def _lens(half, high, n=30):
    x = np.linspace(-1, 1, n)
    y = (1 - np.abs(x) ** 2.2) * high
    return np.vstack([np.column_stack([x * half, -y]), np.column_stack([x[::-1] * half, y])[1:-1]])


def clock(car, dial):
    at = (0, 66)
    bezel = lathe([(-4, 34), (5, 34), (8.5, 32), (9, 29.5), (6, 27.5), (2, 27)], 72, 'z')
    car.add('Clock | Bezel', dial(bezel, *at), 'Metal | Polished')
    car.add('Clock | Face', dial(cap_disc(28, 2), *at), 'Dial | Face')
    marks = [box((1.1 if k % 3 else 1.8, 4 if k % 3 else 6, .5), .1, 1, (0, 23, 2.4)).turn(rotation((0, 0, 1), -30 * k)) for k in range(12)]
    numbers = [text(str(h), 6.4, .25, .01).move((16.4 * np.sin(np.radians(30 * h)), 16.4 * np.cos(np.radians(30 * h)), 2.2)) for h in (12, 3, 9)]
    car.add('Clock | Marks', dial(join(marks + numbers), *at), 'Dial | Mark')
    hands = [box((1.6, 13, .6), .2, 1, (0, 5, 3.4)).turn(rotation((0, 0, 1), -304)), box((1.2, 20, .6), .2, 1, (0, 8.5, 4.2)).turn(rotation((0, 0, 1), -54)),
             lathe([(2, 2.4), (5, 2.2), (5.4, 0)], 20, 'z')]
    car.add('Clock | Hands', dial(join(hands), *at), 'Metal | Polished')
    car.add('Clock | Badge', dial(extrude(ellipse(4.6, 2.4, 24), .4).move((0, -10, 2.1)), *at), 'Badge | Enamel')


def cap_disc(radius, z=0.0, n=48):
    return cap(np.column_stack([ellipse(radius, radius, n), np.full(n, z)]), (0, 0, 1))


def vent(car, dial, x, s, side):
    ring = lathe([(-3, 37), (6, 37), (9.5, 35), (10, 32), (4, 30.5), (-14, 30)], 64, 'z')
    car.add('Console vent | Ring.' + side, dial(ring, x, s), 'Metal | Polished')
    car.add('Console vent | Dark.' + side, dial(cap_disc(30.4, -13), x, s), 'Trim | Black')
    bars = [box((60, 1.6, 7), .5, 1, (0, 0, -1)).turn(rotation((0, 0, 1), a)) for a in (0, 90)]
    hoop = lathe([(-4, 19), (3, 19), (3, 17.4), (-4, 17.4)], 48, 'z', closed=True)
    car.add('Console vent | Vanes.' + side, dial(join([*bars, hoop]), x, s), 'Trim | Gloss')
    a = np.linspace(np.pi / 2, -.4, 12)
    ball = lathe([(4 + 9 * np.cos(t + np.pi / 2) * -1, 9 * np.cos(t)) for t in a[::-1]], 32, 'z', sharp=80)
    car.add('Console vent | Ball.' + side, dial(ball if (ball.v * ball.n).sum() > 0 else ball.flip(), x, s), 'Metal | Polished')


def rotary(car, c, s, word, reading):
    """Knurled knob with a small display, between two lens-shaped keypads."""
    tag = 'Radio' if word == 'EB' else 'Climate'
    pods = extrude(_lens(108, 23), 5, 1.8, holes=[_half(-1), _half(1)])
    car.add(tag + ' | Frame', c.wrap(pods, 0, s), 'Metal | Polished')
    car.add(tag + ' | Keys', join([c.wrap(extrude(_half(k), 3.4, .5), 0, s) for k in (-1, 1)]), 'Trim | Black')
    bar = join([c.wrap(box((46, 2.2, 1.2), .5, 1, (k * 66, 0, 4)), 0, s) for k in (-1, 1)])
    car.add(tag + ' | Key bar', bar, 'Metal | Polished')
    labels = [('\u2212', -84, 6), ('+', -84, -6), ('SRC', -62, -8), ('SEEK', 62, 8), ('AM', 62, -8), ('FM', 82, -5)] if tag == 'Radio' \
        else [('FAN', -78, 5), ('AC', -62, -8), ('AUTO', 62, 8), ('ECON', 62, -8), ('\u2212', 86, -4), ('+', 86, 4)]
    car.add(tag + ' | Key labels', join([c.wrap(text(t, 4.2, .15, 0, 0, 1.05, resolution=1), x, s - y, 3.6) for t, x, y in labels]), 'Dial | Mark')
    a = np.linspace(0, 2 * np.pi, 120, endpoint=False)
    knurl = 37 - .9 * (np.sin(a * 30) > .55)
    rings = [np.column_stack([np.cos(a) * knurl * k, np.sin(a) * knurl * k, np.full(120, z)]) for k, z in
             ((1, -2), (1, 14), (.965, 17), (.93, 18.4), (.86, 18.4), (.84, 16.6))]
    ring = grid(np.array(rings), wrap_u=True)
    ring = ring if (ring.v[:, :2] * ring.n[:, :2]).sum() > 0 else ring.flip()
    car.add(tag + ' | Knob', c.bend(autosmooth(ring.v, ring.f, 34), 0, s, 1), 'Metal | Satin')
    car.add(tag + ' | Glass', c.bend(cap_disc(31.6, 16.8), 0, s, 1), 'Dial | Screen')
    car.add(tag + ' | Rules', c.bend(join([box((48, .5, .3), .1, 1, (0, y, 17)) for y in (10, -10)]), 0, s, 1), 'Dial | Mark')
    car.add(tag + ' | Reading', c.bend(text(reading, 13, .2, 0, 0, 1.06).move((0, 0, 17)), 0, s, 1), 'Dial | Mark')
    top = emblem(8.6, .3, .05).move((0, 18.4, 17)) if tag == 'Radio' else text('AIR', 5, .2).move((0, 18, 17))
    car.add(tag + ' | Maker', c.bend(top, 0, s, 1), 'Dial | Mark')


def _half(side):
    x = np.linspace(41, 98, 22)
    y = (1 - (x / 108) ** 2.2) * 23 - 3.4
    q = np.vstack([np.column_stack([x, -y]), np.column_stack([x[::-1], y[::-1]])])
    return q if side > 0 else (q * [-1, 1])[::-1]


def shifter(car, c):
    s = 508
    plate = extrude(ellipse(80, 60, 80, power=2.5), 4, 1.6)
    car.add('Shifter | Plate', c.wrap(plate, 0, s), 'Metal | Polished')
    slots = join([c.wrap(box((26, 2.4, .8), .3, 1, (-36, y, 4.2)), 0, s) for y in (40, 34, 28)])
    keys = join([c.wrap(extrude(rounded_rect(19, 12, 2.4), 1.4, .5), x, s + 41, 3.6) for x in (-34, -11, 12, 35)])
    car.add('Shifter | Slots', slots, 'Trim | Black')
    car.add('Shifter | Keys', keys, 'Metal | Satin')
    car.add('Shifter | Collar', c.bend(lathe([(0, 44), (6, 44), (10, 40), (12, 33), (8, 28), (4, 26)], 72, 'z'), 0, s, 3), 'Metal | Polished')
    p, n = c(np.array([[0, s]]), 8)
    car.joint('Shifter', pivot=tuple(p[0]), axis=(1, 0, 0), kind='hinge', travel=(-9, 9), label='Gear lever')
    lean = unit([0, .05, 1])
    stalk = p[0] + lean * np.array([[0], [26], [44]])
    car.add('Shifter | Stem', tube(stalk, [15, 12, 13], 28), 'Metal | Polished', 'Shifter')
    t = np.linspace(0, 1, 26)
    spine = p[0] + lean * (40 + 104 * t)[:, None] + np.column_stack([np.zeros(26), -13 * np.sin(np.pi * t * .9), np.zeros(26)])
    wide = np.interp(t, [0, .1, .45, .8, .95, 1], [14, 17.5, 16.5, 21, 21.5, 20])
    deep = np.interp(t, [0, .1, .45, .8, .95, 1], [15, 21, 18.5, 24, 25, 23.5])
    car.add('Shifter | Grip', box_uv(sweep(spine, ellipse(1, 1, 36, power=2.3), up=(0, 1, 0), scale=np.stack([wide, deep], 1)), 90),
            'Leather | Dark', 'Shifter')
    top = lathe([(-2, 1), (3, .99), (7, .86), (9, .5), (9.6, 0)], 48, 'z').turn(np.diag([20.4, 24, 1])).turn(frame(lean, (0, 1, 0))).move(spine[-1])
    car.add('Shifter | Crown', top, 'Metal | Polished', 'Shifter')


# Instruments ----------------------------------------------------------------------------

def instruments(car):
    face = unit([0, .93, .30])
    up = unit(np.cross(face, [-1, 0, 0]))
    up = up if up[2] > 0 else -up
    right = np.cross(up, face)      # The driver's right-hand side.
    at = lambda x, y, z=0.0: DIALS + right * x + up * y + face * z
    put = lambda m, x, y, z=0.0: m.turn(np.stack([right, up, face], 1)).move(at(x, y, z))
    gauges = [('Tach', -8, 8, 57, [str(i) for i in range(9)], '\u00d71000 rpm', 0, 8),
              ('Power', -92, -26, 41, ['0', '200', '400', '600', '800', '1001'], 'PS', 0, 1001),
              ('Speed', 80, -18, 41, ['0', '100', '200', '300', '420'], 'km/h', 0, 420),
              ('Fuel', 62, 44, 24, ['0', '\u00bd', '1'], '', 0, 1)]
    for name, x, y, r, marks, unit_, _, _ in gauges:
        tube_ = lathe([(-46, r + 1), (6, r + 3), (9, r + 1.5), (9.4, r - 1), (5, r - 3), (-26, r - 4.5)], 80, 'z')
        car.add(f'Dial {name} | Bezel', put(tube_, x, y), 'Metal | Polished')
        car.add(f'Dial {name} | Face', put(cap_disc(r - 4, -25), x, y), 'Dial | Face')
        a0, a1 = np.radians(225), np.radians(-45)
        ticks = []
        steps = (len(marks) - 1) * (10 if r > 50 else 5)
        for k in range(steps + 1):
            a = a0 + (a1 - a0) * k / steps
            major = k % (steps // (len(marks) - 1)) == 0
            size = (r * .13 if major else r * .07)
            bar = box((size, r * .026 if major else r * .014, .4), .05, 1, (r - 7.5 - size / 2, 0, -24.4))
            ticks.append(bar.turn(rotation((0, 0, 1), np.degrees(a))))
        for k, word in enumerate(marks):
            a = a0 + (a1 - a0) * k / (len(marks) - 1)
            size = r * (.21 if len(word) < 3 else .16)
            ticks.append(text(word, size, .2, .008, resolution=2).move((np.cos(a) * r * .60, np.sin(a) * r * .60, -24.6)))
        if unit_:
            ticks.append(text(unit_, r * .12, .2, resolution=2).move((0, -r * .50, -24.6)))
        car.add(f'Dial {name} | Marks', put(join(ticks), x, y), 'Dial | Mark')
        pivot = at(x, y, -22)
        car.joint('Needle.' + name, pivot=tuple(pivot), axis=tuple(-face), kind='hinge', travel=(0, 270), label=name)
        needle = join([box((r * .80, r * .032, 1.2), .3, 1, (r * .30, 0, -21.4))]).turn(rotation((0, 0, 1), 225))
        car.add(f'Dial {name} | Needle', put(needle, x, y), 'Dial | Needle', 'Needle.' + name)
        car.add(f'Dial {name} | Boss', put(lathe([(-24, r * .13), (-20, r * .12), (-19, 0)], 28, 'z'), x, y), 'Trim | Gloss', 'Needle.' + name)
        car.add(f'Dial {name} | Glass', put(cap_disc(r - 2.6, 3), x, y), 'Glass | Lens')
    car.add('Dial Tach | Cipher', put(emblem(8, .3, .05).move((0, 16, -24.6)), -8, 8), 'Dial | Mark')

    # Black pod behind the dials and the leather brow over them.
    t = np.linspace(0, 2 * np.pi, 90, endpoint=False)
    rim = np.stack([148 * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .86, 92 * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** .9], 1)
    lay = lambda k, z, dy=0.0: np.array([at(a * k, b * k + dy, z) for a, b in rim])
    cup = grid(np.array([lay(1.0, 14, 2), lay(.985, -8, 2), lay(.93, -34, 0), lay(.02, -34, 0)]), wrap_u=True)
    car.add('Binnacle | Pod', cup if (cup.n @ face).mean() > 0 else cup.flip(), 'Trim | Black')
    arch = np.linspace(-.16, np.pi + .16, 60)
    ring = np.stack([np.cos(arch), np.sin(arch)], 1)
    rows = []
    for w, h, z in ((150, 95, 12), (153, 99, 26), (160, 106, 38), (166, 111, 34), (170, 112, 8), (176, 104, -40), (186, 82, -110), (196, 54, -190)):
        rows.append([at(a * w, b * h + 2, z) for a, b in ring])
    brow = grid(np.array(rows))
    out = brow.v - at(0, 0)
    brow = brow if (out * brow.n).sum() > 0 else brow.flip()
    car.add('Binnacle | Brow', box_uv(brow, 180), 'Leather | Dark')


# Steering wheel -------------------------------------------------------------------------

def steering(car):
    turn = frame(WHEEL_AXIS, (0, 0, 1))
    put = lambda m: m.turn(turn).move(WHEEL)
    car.joint('Steering', pivot=tuple(WHEEL), axis=tuple(WHEEL_AXIS), kind='hinge', travel=(-220, 220), label='Steering wheel')
    t = np.linspace(0, 2 * np.pi, 160, endpoint=False)
    # Thicker where the hands rest at ten and two, slimmer at the foot.
    grip = 1 + .13 * np.exp(-((np.degrees(np.arccos(np.clip(np.cos(t - np.radians(28)), -1, 1)))) / 13) ** 2) \
        + .13 * np.exp(-((np.degrees(np.arccos(np.clip(np.cos(t - np.radians(152)), -1, 1)))) / 13) ** 2)
    rim = sweep(np.column_stack([171 * np.cos(t), 171 * np.sin(t), np.zeros(160)]), ellipse(15.5, 17.5, 28, power=2.2), closed=True,
                up=(0, 0, 1), scale=grip, sharp=80)
    car.add('Steering | Rim', put(rim.copy(uv=rim.uv * [1.1, 1.1])), 'Leather | Dark', 'Steering')
    seam = [np.array([(171 - 15.8) * np.cos(a), (171 - 15.8) * np.sin(a), 0]) for a in np.linspace(0, 2 * np.pi, 200, endpoint=False)]
    car.add('Steering | Stitching', put(join([box((1.3, 1.3, 7), .3, 1, q) for q in seam])), 'Leather | Stitch', 'Steering')
    hub = lathe([(-46, 60), (-30, 70), (-8, 74), (6, 73), (11, 69), (12, 62), (10, 57), (7, 55)], 96, 'z')
    car.add('Steering | Hub', put(hub), 'Metal | Polished', 'Steering')
    car.add('Steering | Pad', put(lathe([(4, 55.5), (9, 54), (12.5, 44), (14, 24), (14.4, 0)], 72, 'z')), 'Leather | Dark', 'Steering')
    car.add('Steering | Cipher', put(emblem(44, 2.2, .5).move((0, 0, 13.4))), 'Metal | Polished', 'Steering')
    spokes, clamps = [], []
    for a in (0, 180, 270):
        r = rotation((0, 0, 1), a)
        s = np.linspace(0, 1, 22)
        spine = np.column_stack([62 + 96 * s, np.zeros(22), -10 + 12 * s])
        wide = np.interp(s, [0, .25, .7, .86, 1], [27, 20, 18, 21, 24])
        spokes.append(sweep(spine, ellipse(1, 1, 28, power=3.2), up=(0, 0, 1), scale=np.stack([wide, np.interp(s, [0, .4, 1], [11, 9, 10])], 1)).turn(r))
        clamps.append(sweep(np.column_stack([169 * np.cos(np.linspace(-.11, .11, 9)), 169 * np.sin(np.linspace(-.11, .11, 9)), np.zeros(9)]),
                            ellipse(17.4, 19.4, 28, power=2.2), up=(0, 0, 1)).turn(r))
    car.add('Steering | Spokes', put(join(spokes)), 'Metal | Polished', 'Steering')
    car.add('Steering | Clamps', put(join(clamps)), 'Metal | Satin', 'Steering')
    paddles = []
    for sx in (1, -1):
        blade = rounded([(sx * 78, -20), (sx * 78, 22), (sx * 138, 62), (sx * 150, 40), (sx * 128, -14)], 8)
        blade = blade if np.sum(blade[:, 0] * np.roll(blade[:, 1], -1) - blade[:, 1] * np.roll(blade[:, 0], -1)) > 0 else blade[::-1]
        paddles.append(extrude(blade, 5, 1.4).move((0, 0, -44)))
    car.add('Steering | Paddles', put(join(paddles)), 'Metal | Satin', 'Steering')
    # Fixed column with its stalks.
    car.add('Column | Shroud', put(lathe([(-230, 58), (-120, 66), (-52, 68), (-46, 62), (-46, 0)], 48, 'z').turn(np.diag([1, .82, 1]))), 'Leather | Dark')
    stalks, tips = [], []
    for sx, dy in ((1, 14), (-1, 14)):
        stalks.append(tube(path([(sx * 58, dy, -66), (sx * 110, dy + 10, -62), (sx * 142, dy + 14, -56)], n=14), 5.5, 16))
        tips.append(lathe([(0, 9), (2, 11.5), (30, 11.5), (34, 9.5), (35, 0)], 28, 'z').turn(frame((sx, .1, .16), (0, 0, 1))).move((sx * 138, dy + 14, -57)))
    car.add('Column | Stalks', put(join(stalks)), 'Trim | Black')
    car.add('Column | Stalk tips', put(join(tips)), 'Metal | Polished')


# Seats ----------------------------------------------------------------------------------

SEAT_SPINE = [(772, 366), (762, 398), (784, 436), (850, 452), (960, 444), (1100, 416), (1220, 394), (1296, 396), (1344, 436),
              (1376, 530), (1408, 670), (1444, 810), (1476, 920), (1503, 1010), (1522, 1062), (1540, 1080)]


def seats(car):
    p = np.array(SEAT_SPINE, float)
    t = chord(p, .5)
    fine = Cubic(t, p)(np.linspace(0, t[-1], 900))
    s = chord(fine)
    total = s[-1]
    n_s, n_v = 116, 65
    at = np.linspace(0, total, n_s)
    centre = np.stack([np.interp(at, s, c) for c in fine.T], 1)
    d = unit(np.gradient(centre, axis=0))
    normal = np.column_stack([-d[:, 1], d[:, 0]])
    f = at / total
    bite = np.interp(1296, fine[:560, 0], s[:560]) / total
    half = monotone([0, .06, .25, bite - .04, bite + .06, .62, .73, .82, .88, .95, 1], [204, 226, 238, 227, 226, 236, 224, 162, 134, 120, 96], f)
    bolster = monotone([0, .05, .2, bite - .05, bite + .05, .60, .74, .85, 1], [10, 30, 52, 60, 84, 98, 72, 18, 4], f)
    insert = monotone([0, .1, .4, .7, .8, .9, 1], [150, 156, 150, 158, 132, 100, 72], f)
    v = np.linspace(-1, 1, n_v)
    across = np.sign(v) * np.abs(v) ** .92
    surface = np.empty((n_s, n_v, 3))
    pad = np.empty((n_s, n_v))
    for k in range(n_s):
        x = half[k] * across
        rise = bolster[k] * smoothstep(np.abs(x), insert[k] * .82, half[k] * .97) ** 1.1
        roll = -30 * smoothstep(np.abs(across), .93, 1.0) ** 2
        # Lengthwise pleats in the centre panel, fading out at its ends.
        fade = smoothstep(f[k], .06, .12) * (1 - smoothstep(f[k], .70, .77)) * (1 - np.exp(-((f[k] - bite) / .035) ** 2))
        pleat = 6.5 * np.abs(np.cos(np.pi * x / 46)) ** .55 * (np.abs(x) < insert[k] * .80) * fade
        lift = rise + roll + pleat
        surface[k] = np.column_stack([x, centre[k, 0] + normal[k, 0] * lift, centre[k, 1] + normal[k, 1] * lift])
        pad[k] = np.abs(x) / insert[k]
    m = grid(surface)
    up = (m.n[:, 1:] * np.repeat(normal, n_v, 0)).sum()
    m = m if up > 0 else m.flip()
    m = m.copy(uv=np.column_stack([np.tile(across, n_s) * 235, np.repeat(at, n_v)]) / 180, w=pad.ravel())
    centre_panel = trim(m, lambda q: (q.fields['w'] - .84) * 150, 0, 1, 8)
    wings = trim(m, lambda q: (.84 - q.fields['w']) * 150, 0, 1, 8)

    # Shell: the same outline pushed back, with a rolled edge joining the two.
    back = np.empty_like(surface)
    depth = np.interp(f, [0, .1, .4, bite, .6, .8, 1], [26, 58, 70, 78, 74, 56, 30])
    for k in range(n_s):
        x = half[k] * across
        hug = bolster[k] * .74 * smoothstep(np.abs(x), insert[k] * .9, half[k])
        back[k] = np.column_stack([x * .985, centre[k, 0] + normal[k, 0] * (hug - depth[k]), centre[k, 1] + normal[k, 1] * (hug - depth[k])])
    b = grid(back)
    b = b if (b.n[:, 1:] * np.repeat(normal, n_v, 0)).sum() < 0 else b.flip()
    b = b.copy(uv=np.column_stack([np.tile(across, n_s) * 235, np.repeat(at, n_v)]) / 60)
    rim = lambda q: np.vstack([q[:, 0], q[-1, 1:], q[::-1, -1][1:], q[0, ::-1][1:-1]])
    a_, b_ = rim(surface), rim(back)
    mid = (a_ + b_) / 2
    out = unit(mid - np.array([0, *centre.mean(0)]))
    strip = grid(np.array([a_, a_ * .55 + b_ * .45 + out * 7, b_]), wrap_u=True)
    strip = strip if (strip.n * np.tile(out, (3, 1))).sum() > 0 else strip.flip()
    strip = strip.copy(uv=np.column_stack([np.tile(chord(np.vstack([a_, a_[:1]]))[:-1], 3), np.repeat([0, 40, 80], len(a_))]) / 180)
    piping = a_ + out * 2

    base = join([box((36, 480, 26), 5, 2, (sx * 168, 1050, 262)) for sx in (-1, 1)]
                + [box((400, 60, 30), 5, 2, (0, y, 282)) for y in (900, 1210)])
    for side, sx in (('L', 1), ('R', -1)):
        put = lambda q: q.move((sx * SEAT_X, 0, 0))
        car.add('Seat | Insert.' + side, put(centre_panel), 'Leather | Main')
        car.add('Seat | Bolsters.' + side, put(join([wings, strip])), 'Leather | Dark')
        car.add('Seat | Piping.' + side, tube(piping[::2] + [sx * SEAT_X, 0, 0], 3, 8, closed=True), 'Leather | Main')
        car.add('Seat | Shell.' + side, put(b), 'Carbon')
        car.add('Seat | Rails.' + side, put(base), 'Trim | Chassis')
        k = int(.925 * n_s)
        o = np.array([0, *(centre[k] + normal[k] * 3)])
        facing = np.array([0, *normal[k]])
        car.add('Seat | Embossing.' + side, put(place(emblem(34, .9, .2), o, facing)), 'Leather | Stitch')
        belt(car, side, sx)


def belt(car, side, sx):
    strap = path([(sx * 640, 1560, 1052), (sx * 622, 1546, 960), (sx * 652, 1500, 700), (sx * 700, 1440, 420), (sx * 712, 1420, 300)], n=40)
    car.add('Belt | Strap.' + side, sweep(strap, [(-.9, -23), (.9, -23), (.9, 23), (-.9, 23)], up=(sx, -.3, 0)), 'Trim | Black')
    car.add('Belt | Guide.' + side, place(extrude(rounded_rect(74, 26, 8), 9, 3, holes=[rounded_rect(52, 6, 2)]), (sx * 634, 1566, 1056), (-sx * .5, -.8, .1)), 'Trim | Black')
    buckle = place(extrude(rounded_rect(30, 62, 6), 17, 4), (sx * 158, 1296, 470), (-sx * .2, -.35, .9), (0, -.9, -.3))
    car.add('Belt | Buckle.' + side, buckle, 'Trim | Black')
    car.add('Belt | Release.' + side, place(extrude(rounded_rect(24, 14, 3), 3.4, 1), (sx * 158, 1282, 486), (-sx * .2, -.35, .9), (0, -.9, -.3)), 'Badge | Enamel')


# Tub, tunnel and trim ------------------------------------------------------------------

def tub(car, shell):
    ys = np.unique(np.r_[np.linspace(204, 640, 45), np.linspace(640, 1790, 24)])
    wide = 552 + 244 * smoothstep(ys, 360, 600)
    # The toe board runs into the floor in one soft bend.
    floor = 202 + 268 * (1 - np.clip((ys - 204) / 250, 0, 1)) ** 2.4
    rows = []
    for y, w, z in zip(ys, wide, floor):
        side = 560 - 210 * smoothstep(y, 300, 600)
        half = [(96, z + 6), (150, z), (w - 40, z), (w - 12, z + 12), (w, z + 46), (w + 4, side)]
        rows.append(path([(x, y, q) for x, q in half], n=26, smooth=False))
    pan = grid(np.array(rows))
    pan = pan if pan.n[:, 2].mean() > 0 else pan.flip()
    car.add('Tub | Carpet', box_uv(autosmooth(pan.v, pan.f, 50), 70), 'Carpet', both=True)
    wall = np.array([(-552, 204, 460), (552, 204, 460), (552, 204, 850), (-552, 204, 850)], float)
    car.add('Tub | Firewall', cap(wall, (0, 1, 0)), 'Carpet')
    # Closing walls between the footwell and the sill, clear of the wheel housings.
    pillar = np.array([[(818, 474, z), (790, 482, z), (640, 436, z), (552, 400, z)] for z in (300, 520, 760, 872)], float)
    g = grid(pillar)
    car.add('Tub | Kick panel', box_uv(g if g.n[:, 1].mean() > 0 else g.flip(), 180), 'Leather | Dark', both=True)
    mat = extrude(rounded([(170, 480), (560, 480), (730, 640), (730, 960), (170, 960)], 40), 9, 3)
    car.add('Tub | Mat', box_uv(mat.move((0, 0, 206)), 60), 'Carpet', both=True)
    car.add('Tub | Mat badge', emblem(26, 1.6, .3).move((450, 900, 214)), 'Metal | Satin')

    # Tunnel: leather sides that swell out of the console, with a lined tray.
    y = np.linspace(700, 1796, 62)
    top = np.interp(y, [700, 830, 940, 1060, 1200, 1500, 1796], [560, 560, 500, 478, 470, 474, 486])
    half = np.interp(y, [700, 900, 1100, 1300, 1500, 1796], [150, 156, 152, 140, 134, 132])
    rows = []
    for a, b, w in zip(y, top, half):
        rows.append(path([(-w - 34, a, 204), (-w - 22, a, 330), (-w - 6, a, b - 54), (-w + 10, a, b - 14), (-w + 42, a, b), (0, a, b + 3),
                          (w - 42, a, b), (w - 10, a, b - 14), (w + 6, a, b - 54), (w + 22, a, 330), (w + 34, a, 204)], n=60))
    body = grid(np.array(rows))
    body = body if body.n[:, 2].mean() > 0 else body.flip()
    tray = Outline(ellipse(48, 104, 60, (0, 1322), power=2.6))
    body = trim(body, lambda q: np.where(q.v[:, 2] > 440, -tray(q.v[:, :2])[0], -200), 0, 2, 12)
    car.add('Tunnel | Leather', box_uv(body, 180), 'Leather | Main')
    ring = np.column_stack([tray.p, np.interp(tray.p[:, 1], y, top) + 2.4])
    c = ring.mean(0)
    cup = grid(np.array([ring, c + (ring - c) * [.97, .985, 1] - [0, 0, 8], c + (ring - c) * [.92, .95, 1] - [0, 0, 44], c + (ring - c) * [.02, .02, 1] - [0, 0, 46]]), wrap_u=True)
    car.add('Tunnel | Tray', cup if cup.n[:, 2].mean() > 0 else cup.flip(), 'Suede')
    car.add('Tunnel | Tray ring', tube(ring, 2.6, 10, closed=True), 'Metal | Satin')
    for sx in (1, -1):
        q = np.array([(sx * (np.interp(a, y, half) - 26), a, np.interp(a, y, top) + 1.6) for a in np.linspace(1215, 1780, 90)])
        car.add('Tunnel | Stitching.' + ('L' if sx > 0 else 'R'), join([box((1.3, 4.4, 1.2), .4, 1, a) for a in q]), 'Leather | Stitch')

    rear_trim(car)
    bulkhead(car, shell)
    headliner(car, shell)
    pedals(car)


def rear_trim(car):
    """Side trim from the back edge of the door opening to the bulkhead."""
    z = np.linspace(212, 1106, 40)
    y_door = np.interp(z, [212, 340, 456, 575, 757, 822, 838, 985, 1104], [1488, 1500, 1568, 1628, 1716, 1744, 1664, 1716, 1772])
    x_door = np.interp(z, [212, 340, 850, 980, 1104], [798, 800, 792, 688, 574])
    x_wall = np.interp(z, [212, 420, 700, 860, 1030, 1106], [690, 770, 772, 742, 640, 566])
    t = np.linspace(0, 1, 7)[None, :, None]
    a, b = np.column_stack([x_door, y_door, z])[:, None], np.column_stack([x_wall, np.full(40, 1804.0), z])[:, None]
    g = grid(a * (1 - t) + b * t)
    car.add('Rear trim', box_uv(g if g.n[:, 0].mean() < 0 else g.flip(), 180), 'Leather | Dark', both=True)


def bulkhead(car, shell):
    """Leather wall behind the seats with the engine window above it."""
    outline = [(-690, 215), (690, 215), (770, 420), (772, 700), (742, 860), (640, 1030), (560, 1112), (-560, 1112), (-640, 1030), (-742, 860),
               (-772, 700), (-770, 420)]
    window = rounded([(-268, 992), (268, 992), (286, 1116), (-286, 1116)], 22)
    wall = extrude(rounded(outline, 40), 14, 0, holes=[window]).turn(np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.]])).move((0, 1806, 0))
    car.add('Bulkhead | Leather', box_uv(wall, 180), 'Leather | Dark')
    glass = extrude(rounded([(-272, 988), (272, 988), (290, 1120), (-290, 1120)], 22), 4).turn(np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.]])).move((0, 1812, 0))
    car.add('Bulkhead | Window', glass, 'Glass | Clear')
    seal = np.array([(x, 1791, z) for x, z in path(window, n=120, closed=True, smooth=False)])
    car.add('Bulkhead | Window seal', tube(seal, 5, 10, closed=True), 'Rubber | Seal')
    disc = lathe([(-3, 64), (4, 64), (9, 60), (10, 54), (8, 50), (8, 0)], 80, 'z').turn(frame((0, -1, 0))).move((0, 1790, 800))
    car.add('Bulkhead | Speaker', disc, 'Metal | Satin')
    car.add('Bulkhead | Speaker cloth', cap(np.array([(49 * np.cos(t), 1781.4, 800 + 49 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 48, endpoint=False)]), (0, -1, 0)), 'Suede')
    car.add('Bulkhead | Cipher', place(emblem(46, 2, .4), (0, 1781, 800), (0, -1, 0)), 'Metal | Polished')


def headliner(car, shell):
    m = shell.cut('rear', (ahead(1838), 0), (line(bp.SIDE_GLASS_TOP, 'side'), 9), (behind(560), 0))
    m = offset(m, -26)
    roof = Caster(m, m.mirror())
    m = m.flip()
    car.add('Headliner', join([m, m.mirror()]), 'Suede')
    # Oval mirror on a stem from the screen, and two padded visors.
    c = np.array([0, 700, 1034.0])
    n = unit([.12, .98, -.10])
    body = lathe([(-22, 0), (-20, .55), (-12, .86), (0, 1), (4, .985)], 64, 'z', sharp=70).turn(np.diag([118, 37, 1.0]))
    car.add('Interior mirror | Back', place(body if (body.v * body.n).sum() > 0 else body.flip(), c, n), 'Trim | Black')
    car.add('Interior mirror | Glass', place(cap(np.column_stack([ellipse(115, 34.5, 64), np.full(64, 3.6)]), (0, 0, 1)), c, n), 'Mirror')
    lip = np.column_stack([ellipse(116.5, 36, 96), np.full(96, 2.0)])
    car.add('Interior mirror | Bezel', place(tube(lip, 5.5, 14, closed=True), c, n), 'Trim | Gloss')
    car.add('Interior mirror | Stem', tube(path([c + [0, -16, 4], c + [0, -30, 26], c + [0, -32, 48]], n=10), 7, 14), 'Trim | Black')
    for sx in (1, -1):
        p, n = roof.nearest([(sx * 300, 935, 1200)])
        side = np.stack([unit(np.cross((0, 1, 0), -n[0])), unit(np.cross(-n[0], np.cross((0, 1, 0), -n[0]))), -n[0]], 1)
        pad = extrude(rounded_rect(300, 96, 24), 11, 4.5).turn(side).move(p[0] - n[0] * 2)
        car.add('Visor.' + ('L' if sx > 0 else 'R'), pad, 'Suede')


def pedals(car):
    """Drilled-look aluminium pads with rubber inlays, as in the car."""
    lay = lambda m, at, tilt: m.turn(rotation((1, 0, 0), tilt)).move(at)
    brake = extrude(ellipse(37, 32, 48, power=2.6), 9, 2.5)
    throttle = extrude(rounded([(-23, -88), (23, -88), (26, 84), (-20, 84)], 18), 9, 2.5)
    rest = extrude(rounded([(-30, -110), (30, -110), (34, 110), (-26, 110)], 16), 7, 2)
    pads, rubber = [], []
    # Each pad faces up and back towards the driver.
    for m, at, tilt in ((brake, (412, 338, 398), -58), (throttle, (306, 330, 372), -56), (rest, (548, 330, 330), -46)):
        pads.append(lay(m, at, tilt))
    ring = lambda a, b, p: extrude(ellipse(a, b, 40, power=p), 2.4, .8, holes=[ellipse(a - 7, b - 7, 40, power=p)])
    rubber += [lay(ring(27, 23, 2.6).move((0, 0, 8.4)), (412, 338, 398), -58), lay(ring(15, 70, 3.2).move((3, -2, 8.4)), (306, 330, 372), -56)]
    rubber += [lay(box((44, 5, 2.4), 1, 1, (3, y, 7.6)), (548, 330, 330), -46) for y in np.linspace(-84, 84, 9)]
    # Arms run up behind the pads, out of sight until they clear the top edge.
    arms = [tube(path([(412, 334, 396), (412, 284, 466), (412, 244, 560), (412, 228, 640)], n=18), 9, 14),
            tube(path([(306, 326, 370), (306, 268, 452), (306, 240, 540), (306, 226, 610)], n=18), 7, 12)]
    car.add('Pedals | Pads', join(pads), 'Metal | Satin')
    car.add('Pedals | Rubber', join(rubber), 'Rubber | Seal')
    car.add('Pedals | Arms', join(arms), 'Metal | Cast')


def build(car, shell):
    dashboard(car, shell)
    console(car)
    instruments(car)
    steering(car)
    seats(car)
    tub(car, shell)
