"""Windscreen, side glass that winds down on its own arc, seals and the wiper."""
import numpy as np

from kernel.curves import ellipse, path, polyline_distance, smoothstep, unit
from kernel.mesh import Mesh, boundary, grid, hem, join, offset, trim, vertex_normals
from kernel.solids import box, lathe, rotation, sweep
from shape import blueprint as bp
from shape.envelope import GLASS_RADIUS, Envelope
from shape.fields import behind, inboard, line

from .kit import Caster

# Leading edge of the glass that moves. The corner ahead of it is a fixed sail panel.
WINDOW_FRONT = [(650, 830), (674, 882), (712, 955), (742, 1012), (775, 1075)]


def screen_surface(e):
    """Skin between the cowl line and the roof edge, bowed like the real screen."""
    pick = np.unique(np.r_[np.arange(0, e.belt + 1, 2), e.belt])
    base, head = e.x[pick, e.cowl], e.x[pick, e.cowl + 1]
    n = len(base)
    t = np.linspace(0, 1, 36)[:, None, None]
    sheet = base * (1 - t) + head * t
    size = np.linalg.norm(head - base, axis=1)
    out = unit(np.cross(np.gradient(base, axis=0), head - base))
    out *= np.sign(out[:, 2:])
    bow = 21 * (size / size[0]) ** 2
    sheet = sheet + out * (bow * (4 * t[:, 0] * (1 - t[:, 0])))[..., None]
    # Round the header corner that the straight rulings would leave in the glass.
    for _ in range(10):
        inner = sheet[1:-1, 1:-1]
        mean = (sheet[2:, 1:-1] + sheet[:-2, 1:-1] + sheet[1:-1, 2:] + sheet[1:-1, :-2]) / 4
        keep = (smoothstep(t[1:-1, 0], 0, .2) * smoothstep(1 - t[1:-1, 0], 0, .25))[..., None]
        sheet[1:-1, 1:-1] = inner + (mean - inner) * .5 * keep
    sheet[:, 0, 0] = 0
    m = grid(sheet)
    m = m if m.n[:, 2].mean() > 0 else m.flip()
    m.n[::n] = unit(m.n[::n] * [0, 1, 1])
    rim = np.vstack([base, head[::-1]])
    return Envelope.whole(m), rim


def windscreen(car, shell):
    e = shell.e
    m, rim = screen_surface(e)
    whole = [rim, rim * [-1, 1, 1]]
    d = np.min([polyline_distance(m.v, r) for r in whole], axis=0)
    glass = trim(Mesh(m.v, m.f, m.n, m.uv, d=d), lambda q: 4.0 - q.fields['d'], 0, 1, 10)
    car.add('Windscreen | Glass', join([glass, hem(glass, 1.2, 4)]), 'Glass | Clear')
    # Printed border: narrow up the pillars, deeper at the foot and behind the mirror.
    y = glass.v[:, 1]
    x = np.abs(glass.v[:, 0])
    head = smoothstep(y, 640, 800) * (1 - smoothstep(x, 60, 210))
    foot = 1 - smoothstep(polyline_distance(glass.v, e.x[:e.belt - 6, e.cowl]), 10, 130)
    width = 27 + 34 * head + 18 * np.clip(foot, 0, 1)
    band = trim(glass.copy(w=width), lambda q: q.fields['d'] - q.fields['w'], 0, 1, 8)
    car.add('Windscreen | Border', offset(band, -2.2).two_sided(.2), 'Trim | Black')

    # Rubber around the screen, and the black cowl between hood and glass.
    top = e.x[:e.belt + 1, e.cowl + 1]
    seal = np.vstack([top[::-1], top[1:] * [-1, 1, 1]])
    seal = path(seal, step=14, smooth=False)
    q, n = Caster(m).nearest(seal)
    car.add('Windscreen | Seal', sweep(q - n * 1.4, [(-4.2, -5), (4.2, -5), (4.2, .8), (2.2, 1.8), (-2.2, 1.8), (-4.2, .8)], up=n),
            'Rubber | Seal')
    cowl = shell.cut('hood', (-line(bp.HOOD_REAR, 'plan'), -16), (inboard, 3), (behind(-240), 0))
    sink = 13 * smoothstep(-(-line(bp.HOOD_REAR, 'plan'))(cowl), -12, 34)
    cowl = cowl.copy(v=cowl.v - cowl.n * (sink + 5)[:, None])
    car.add('Cowl', Envelope.whole(cowl.copy(n=vertex_normals(cowl.v, cowl.f))).two_sided(.5), 'Trim | Black')
    wiper(car, m, e)


def wiper(car, screen, e):
    """One long arm, parked along the foot of the screen."""
    cast = Caster(screen)
    base = e.x[:e.belt + 1, e.cowl]
    foot_line = lambda x: np.interp(x, base[:, 0], base[:, 1])
    x = np.linspace(95, 640, 60)
    y = foot_line(x) + np.interp(x, [95, 300, 640], [64, 56, 74])
    p, n = cast.from_above(np.column_stack([-x, y]))
    blade = join([sweep(p + n * 9, rounded_bar(4, 9), up=n), sweep(p + n * 3.4, [(-1, -4), (1, -4), (2.4, 4), (-2.4, 4)], up=n)])
    foot = cast.from_above([(70, foot_line(70) + 12)])[0][0] + [0, -30, -4]
    middle = p[27] + n[27] * 17
    arm = path([foot + [0, 0, 18], foot + [-60, 14, 26], (foot + middle) / 2 + [0, 6, 20], middle], n=30)
    wide = np.interp(np.linspace(0, 1, 30), [0, .2, .8, 1], [11, 9.5, 6.5, 6])
    stem = sweep(arm, ellipse(1, .5, 14), up=(0, 0, 1), scale=wide)
    knob = lathe([(-14, 14), (12, 14), (17, 11), (19, 0)], 28, 'z').move(foot + [0, 0, 6])
    yoke = box((34, 9, 12), 2.5, 2, middle - n[27] * 5)
    car.add('Wiper', join([blade, stem, knob, yoke]), 'Trim | Black')


def rounded_bar(w, h):
    return ellipse(w, h / 2, 12, power=3)


# Side glass -----------------------------------------------------------------------------

def glass_axis(e):
    """Long axis that the cylinder of the side glass turns about."""
    centres = []
    for y in (900.0, 1560.0):
        rail = e.x[:e.belt + 1, e.cowl + 1:]
        j = int(np.argmin(np.abs(rail[-1, :, 1] - y)))
        column = rail[:, j]
        belt = column[-1]
        top = column[int(np.argmin(np.abs(column[:, 0] - np.interp(y, [900, 1560], [655, 625]))))]
        c = belt - top
        size = np.linalg.norm(c)
        n = np.array([.78, 0, .62])
        n = unit(n - (n @ c) / size ** 2 * c)
        centres.append((top + belt) / 2 - n * np.sqrt(GLASS_RADIUS ** 2 - size ** 2 / 4))
    a, b = centres
    return a, unit(b - a)


def side_windows(car, shell):
    e = shell.e
    origin, axis = glass_axis(e)
    car.pair('Window', parent='Door.L', pivot=tuple(origin), axis=tuple(axis), kind='hinge', travel=(0, 27.2),
             label='Window')
    sheet = shell.sheet['rear']
    keep = (sheet.fields['belt'] > -520) & (sheet.v[:, 1] < 1950)
    m = Mesh(sheet.v, sheet.f[keep[sheet.f].all(1)], sheet.n, sheet.uv, **sheet.fields).compact()
    m = offset(m, -4.5)
    top, rear = -line(bp.SIDE_GLASS_TOP, 'side'), -line(bp.SIDE_GLASS_REAR, 'side')
    front = line(WINDOW_FRONT, 'side')
    glass = trim(trim(m, top, 3.4), rear, 5.5)
    pane = trim(trim(glass, lambda q: -front(q), 2.5), inboard, 1.0)
    # Carry the pane below the belt so its foot stays hidden in the door.
    skirt = _extend(pane, origin, axis, 3.0)
    car.add('Window | Glass', join([pane, hem(pane, 1, 2.6), skirt]), 'Glass | Clear', 'Window', both=True)

    sail = trim(trim(offset(m, -1.5), top, 1.0), front, 1.0)
    sail = trim(sail, inboard, -4)
    car.add('Window | Sail', join([sail, hem(sail, 1, 5)]).two_sided(.4), 'Trim | Gloss', 'Door', both=True)
    seals(car, shell)


def _extend(pane, origin, axis, degrees):
    out = []
    for ring, closed in boundary(pane):
        low = np.abs(pane.fields['belt'][ring] + 1.0) < .8
        if not low.any():
            continue
        k = int(np.argmin(low))
        ring, low = np.roll(ring, -k), np.roll(low, -k)
        edges = np.flatnonzero(np.diff(np.r_[0, low.astype(int), 0]))
        for a, b in zip(edges[::2], edges[1::2]):
            if b - a < 6:
                continue
            p = pane.v[ring[a:b]]
            rows = [(p - origin) @ rotation(axis, t).T + origin for t in np.linspace(0, degrees, 4)]
            g = grid(np.array(rows))
            out.append(g if g.n[:, 0].mean() > 0 else g.flip())
    return join(out)


def seals(car, shell):
    """Belt weatherstrips on the door and the gutter seal over the window."""
    e = shell.e
    belt = e.x[e.belt]
    keep = (belt[:, 1] > 545) & (belt[:, 1] < 1700)
    p = belt[keep]
    lift = np.tile([.35, 0, 1.0], (len(p), 1))
    car.add('Window | Belt strip', sweep(p + [-6, 0, 1.5], ellipse(7.5, 4.6, 14, power=2.6), up=lift), 'Rubber | Seal',
            'Door', both=True)
    cast = Caster(shell.sheet['rear'])
    curve = path(bp.side(bp.SIDE_GLASS_TOP[:-1]), step=16)
    q, m = cast.from_left(curve)
    down = path(bp.side(bp.SIDE_GLASS_REAR[1:4]), step=16)
    r, k = cast.from_left(down)
    line_, normal = np.vstack([q, r]), np.vstack([m, k])
    car.add('Window | Gutter', sweep(line_ - normal * 7, ellipse(6.5, 5.5, 12), up=normal), 'Rubber | Seal', both=True)


def build(car, shell):
    windscreen(car, shell)
    side_windows(car, shell)
