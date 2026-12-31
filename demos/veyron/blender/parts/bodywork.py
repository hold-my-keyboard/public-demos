"""Painted shell, scoops, intake snorkels, mirrors, handles and filler caps."""
import numpy as np

from kernel.curves import Cubic, chord, ellipse, path, polyline_distance, smoothstep, unit
from kernel.mesh import Mesh, boundary, grid, hem, join, offset, refine, trim, vertex_normals
from kernel.solids import cap, extrude, frame, lathe, place, rounded_rect, sweep, tube
from shape import blueprint as bp
from shape.fields import above, ahead, arch, behind, line, outboard, outside_rail, shape
from shape.panels import CUT, EDGE, finish

from .kit import Caster, bolt, emblem, expanded_metal, scatter

PRIMARY, SECONDARY = 'Paint | Primary', 'Paint | Secondary'
HANDLE = (1497, 695)
# Opens forward into the wheel housing, so its outline runs on past the arch.
VENT = [(280, 296), (400, 296), (520, 294), (640, 278), (730, 248), (790, 212), (806, 186), (780, 150), (400, 150), (280, 150)]


def slab(top, thickness, taper=45.0):
    """Close a trimmed sheet into a solid that thins towards its edge."""
    edges = [(ring, closed) for ring, closed in boundary(top)]
    d = np.min([polyline_distance(top.v, top.v[ring], closed) for ring, closed in edges], axis=0)
    under = offset(top, -(3.0 + (thickness - 3.0) * (1 - np.exp(-d / taper)))).flip()
    under = under.copy(n=vertex_normals(under.v, under.f))
    walls = [grid(np.array([top.v[ring], under.v[ring]]), wrap_u=closed, flip=True) for ring, closed in edges]
    return top, join([under, *walls])


def panels(car, shell):
    s = shell
    car.add('Bonnet | Skin', finish(s.bonnet()), PRIMARY, 'Bonnet')
    car.add('Fender', finish(s.fender(), True), SECONDARY, both=True)
    car.add('Bumper | Upper', finish(s.bumper_upper(), True), SECONDARY, both=True)
    car.add('Bumper | Lower', finish(s.bumper_lower(), True), PRIMARY)
    car.add('Splitter', finish(s.lip(), depth=26), 'Carbon')
    car.add('Sill blade', finish(s.sill_blade(), depth=34), 'Carbon', both=True)
    car.add('Rear corner', finish(s.corner(), True), PRIMARY, both=True)

    # Door skin, pressed into a shallow dish behind the pull handle.
    door, spot, _ = dished(s.door())
    car.add('Door | Skin', finish(door), SECONDARY, 'Door', both=True)
    handle(car, spot)

    # Outlet behind the front wheel, open to the wheel housing.
    rocker = trim(s.rocker(), -shape(VENT, 'side', smooth=False), EDGE, 2)
    car.add('Rocker', finish(rocker, True, 22), PRIMARY, both=True)
    vent = path(bp.side([(max(y, 392), z) for y, z in VENT[1:-1]]), n=90, closed=True, smooth=False)
    mouth, _ = Caster(s.sheet['flank']).from_left(vent)
    rows = [mouth - [14, 0, 0], mouth - [60, 0, 0], mouth - [150, 0, 0]]
    duct = join([grid(np.array(rows), wrap_u=True).two_sided(), cap(rows[-1], (1, 0, 0))])
    car.add('Rocker | Vent duct', duct, 'Trim | Black', both=True)
    quarter, spot = filler_hole(s.quarter())
    car.add('Quarter', finish(quarter, True), PRIMARY, both=True)
    filler(car, *spot)

    car.add('Roof', finish(channelled(s.roof())), PRIMARY)
    car.add('Engine cover | Skin', finish(s.deck(), depth=22), PRIMARY, 'Deck')
    scoop(car, s)


def dished(door):
    """Press a soft oval recess into the door around the handle."""
    centre = bp.side([HANDLE])[0]
    radius = lambda m: np.hypot((m.v[:, 1] - centre[0]) / 97, (m.v[:, 2] - centre[1]) / 46)
    for size in (1.25, 1.12):
        door = refine(door, (radius(door) < size)[door.f].any(1))
    r = radius(door)
    v = door.v - door.n * (20 * (1 - smoothstep(r, .22, 1.02)))[:, None]
    n = unit(door.n + vertex_normals(v, door.f) - vertex_normals(door.v, door.f))
    k = r.argmin()
    return door.copy(v=v, n=n), door.v[k], door.n[k]


def handle(car, centre):
    """Polished bar standing off the dish, anchored at its front end."""
    y0, z0 = bp.side([HANDLE])[0]
    x0 = centre[0]
    spine = Cubic([0, .25, .6, 1], [(x0 - 10, y0 - 78, z0 + 3), (x0 + 13, y0 - 44, z0 + 4),
                                    (x0 + 24, y0 + 40, z0 + 1), (x0 + 18, y0 + 132, z0 - 4)])(np.linspace(0, 1, 40))
    t = np.linspace(0, 1, 40)
    wide = np.interp(t, [0, .12, .35, .8, .96, 1], [25, 27, 20, 16, 13.5, 6])
    deep = np.interp(t, [0, .12, .4, .9, 1], [9, 11, 9.5, 8, 3])
    bar = sweep(spine, ellipse(1, 1, 24, power=2.5), up=(0, 0, 1), scale=np.stack([deep, wide], 1), sharp=80)
    car.add('Door | Handle', bar, 'Metal | Polished', 'Door', both=True)


# Filler caps ---------------------------------------------------------------------------

def filler_hole(quarter):
    c, n = Caster(quarter).from_left(bp.side([bp.FILLER_CAP]))
    c, n = c[0], n[0]

    def outside(m):
        d = m.v - c
        r = np.linalg.norm(d - (d @ n)[:, None] * n, axis=1)
        return np.where(np.linalg.norm(d, axis=1) < 260, 86 - r, -200)
    return trim(quarter, outside, 0, 2), (c, n)


def filler(car, c, n):
    stand = lambda m: m.turn(frame(n)).move(c - n * 3.2)
    car.pair('Cap', pivot=tuple(c + frame(n)[:, 0] * -56), axis=tuple(frame(n)[:, 1]), kind='hinge',
             travel=(0, 105), label='Filler cap')
    car.add('Filler | Gasket', stand(lathe([(-10, 74), (-10, 88), (2.4, 88), (4.4, 85.5), (3.2, 81)], 96, 'z')),
            'Rubber | Seal', both=True)
    bezel = lathe([(-4, 82), (3.2, 82), (6.2, 79.5), (7.2, 74), (6.6, 58), (4, 55), (-8, 54.5)], 96, 'z')
    car.add('Filler | Bezel', stand(bezel), 'Metal | Polished', both=True)
    angles = np.radians([22, 62, 118, 158, 202, 242, 298, 338])
    pts = np.stack([67 * np.cos(angles), 67 * np.sin(angles), np.full(8, 6.2)], 1)
    screws = scatter(bolt(5.6, 3.0), pts, np.tile([0, 0, 1.], (8, 1)), (0, 1, 0))
    car.add('Filler | Screws', stand(screws), 'Metal | Steel', both=True)
    dome = lathe([(-6, 53.5), (5, 53.5), (8.5, 50), (11, 40), (12.4, 24), (12.9, 0)], 80, 'z')
    lug = extrude(rounded_rect(31, 33, 5), 8.2, 2.4)
    lugs = [lug.move((s * 65, 0, 0)) for s in (-1, 1)]
    car.add('Filler | Cap', stand(join([dome, *lugs])), 'Metal | Polished', 'Cap', both=True)
    # The cipher must read the same way round on both sides, so it is never mirrored.
    for side, sign in (('L', 1), ('R', -1)):
        centre, normal = c * (sign, 1, 1), n * (sign, 1, 1)
        mark = place(emblem(46, 1.2), centre + normal * 9.2, normal)
        car.add('Filler | Cipher.' + side, mark, 'Metal | Satin', 'Cap.' + side)
    car.add('Filler | Neck', stand(lathe([(-70, 0), (-70, 40), (-8, 46), (-8, 53)], 48, 'z').flip()), 'Trim | Black',
            both=True)


# Side scoops ----------------------------------------------------------------------------

def scoop(car, shell):
    """Door-coloured strip that dives under the quarter panel, with mesh in its throat."""
    front, edge = line(bp.DOOR_REAR, 'side'), line(bp.DOOR_LOWER, 'side')
    top = [(1300, 850), (1600, 832), (1720, 822), (1850, 809), *bp.SCOOP_TOP[-5::-1], (2082, 664), (2050, 610),
           (2000, 558), (1950, 520), (1900, 485), (1850, 455), (1800, 431), (1700, 397), (1600, 372), (1500, 358),
           (1300, 343)]
    lip = -line(top, 'side')
    m = shell.sheet['flank']
    near = (m.v[:, 1] > 1420) & (m.v[:, 1] < 2180)
    m = Mesh(m.v, m.f[near[m.f].all(1)], m.n, m.uv, **m.fields).compact()
    m = trim(m, front, CUT, 2)
    m = refine(m, np.ones(len(m.f), bool))
    m = trim(m, lambda q: lip(q), -34, 1)
    m = trim(m, lambda q: -q.fields['belt'], 2, 1)
    # Dive with the distance behind the door, so the throat deepens to its apex.
    # Past the lip it sinks a little further, clear of the panels that cover it.
    depth = 104 * smoothstep(-front(m), 18, 430) ** 1.15 + 15 * smoothstep(lip(m), -8, 14)
    v = m.v - m.n * depth[:, None]
    v[:, 0] -= depth * .12
    skin = Mesh(v, m.f, vertex_normals(v, m.f), m.uv)
    if (skin.n * m.n).sum() < 0:
        skin = skin.flip()
    edge_only = hem(skin, EDGE, 15, where=lambda p: _near_front(p))
    car.add('Scoop | Strip', join([skin, edge_only]), SECONDARY, both=True)

    # Mesh spans from the lip of the quarter panel down to the strip.
    curve = path(bp.side(top)[1:-1], n=240, smooth=True)
    cast = Caster(shell.sheet['flank'])
    p, n = cast.from_left(curve)
    upper = p[:, 2] > float(bp.fit_z(690))
    ok = np.where(upper, p[:, 1] > 1860, p[:, 1] > 1610)
    p, n = p[ok], n[ok]
    inner = Caster(skin)
    t = unit(np.gradient(p, axis=0))
    toward = unit(np.cross(t, n))
    middle = np.array([p[:, 0].mean(), 1760, p[:, 2].mean()])
    toward *= np.sign(((middle - p) * toward).sum(1))[:, None]
    s = chord(p)
    # Stand the mesh just behind the lip: open to the front, hidden from the side.
    high = Cubic(s, p - n * 13 - toward * 20)
    foot, up = inner.nearest(p - n * 90 - toward * 10)
    # The foot of the mesh sits just under the strip, or its last strand would lie on the paint.
    low = Cubic(s[::6], (foot - up * 5)[::6])

    def surface(q):
        w = np.clip(q[:, 1:2] / 92, -.05, 1.12)
        a, b = high(np.clip(q[:, 0], 0, s[-1])), low(np.clip(q[:, 0], 0, s[-1]))
        return a * (1 - w) + b * w, unit(np.cross(high(np.clip(q[:, 0], 0, s[-1]), 1), b - a))
    region = [(4, -2), (s[-1] - 4, -2), (s[-1] - 4, 94), (4, 94)]
    net = expanded_metal(region, surface, 20, 9.5, 2.2, 2.0)
    car.add('Scoop | Mesh', net.two_sided(), 'Metal | Mesh', both=True)
    # Dark duct behind the mesh so nothing shows through the body.
    back = np.array([high(s) - n * 4, high(s) - n * 40 - toward * 90, high(s) - n * 150 - toward * 90,
                     low(s) - n * 60])
    car.add('Scoop | Duct', grid(back).two_sided(), 'Trim | Black', both=True)


def _near_front(p):
    f = line(bp.DOOR_REAR, 'side')
    d = f.curve(p[:, 1:3])[0]
    return np.abs(d) < CUT + 3


# Intake snorkels -----------------------------------------------------------------------

CREST = [(1890, 1232), (2000, 1226), (2100, 1212), (2200, 1196), (2300, 1177), (2400, 1154), (2500, 1126),
         (2600, 1091), (2700, 1044), (2760, 1008), (2806, 972)]
INNER_EDGE = [(1890, 297), (2100, 299), (2300, 304), (2450, 311), (2600, 321), (2700, 334), (2760, 354), (2806, 388)]
OUTER_EDGE = [(1890, 566), (2050, 564), (2250, 557), (2420, 541), (2600, 511), (2700, 480), (2760, 448), (2806, 396)]


def snorkels(car, shell):
    deck = Caster(shell.sheet['rear'])
    c = lambda pts, view: getattr(bp, view)(pts)
    y = np.r_[np.linspace(1890, 2700, 34), np.linspace(2715, 2805.5, 14)]
    yy = bp.fit_y(y)
    crest = Cubic(*_split(c(CREST, 'side')))(yy)
    xi = Cubic(*_split(c(INNER_EDGE, 'plan')))(yy)
    xo = Cubic(*_split(c(OUTER_EDGE, 'plan')))(yy)
    foot = deck.from_above(np.column_stack([xo, yy]))[0][:, 2] - 16
    sections, walls = [], []
    for k in range(len(yy)):
        w = xo[k] - xi[k]
        top = max(crest[k] - foot[k], 4)
        a = np.linspace(0, 1, 30)
        # Quarter-round shoulder over the flat inner wall, then a long outer fall.
        rise = min(26.0, w * .3, top * .4)
        x0 = xi[k] + w * .24
        inner = [(xi[k] + (x0 - xi[k]) * (1 - np.cos(u * np.pi / 2)), crest[k] - rise * (1 - np.sin(u * np.pi / 2)))
                 for u in a[::4]]
        u = a * np.pi / 2
        outer = np.column_stack([x0 + (xo[k] - x0) * np.sin(u) ** 1.0,
                                 foot[k] + top * np.cos(u) ** .86])
        ring = np.vstack([inner, outer[1:]])
        sections.append(np.column_stack([ring[:, 0], np.full(len(ring), yy[k]), ring[:, 1]]))
        walls.append([(xi[k], yy[k], z) for z in np.linspace(crest[k] - rise, max(foot[k] - 150, 835), 6)])
    skin = grid(np.array(sections))
    if skin.n[:, 2].mean() < 0:
        skin = skin.flip()
    car.add('Snorkel | Shell', skin, 'Metal | Brushed', 'Deck', both=True)
    wall = grid(np.array(walls))
    if wall.n[:, 0].mean() > 0:
        wall = wall.flip()
    car.add('Snorkel | Wall', wall, 'Metal | Graphite', 'Deck', both=True)

    # Polished mouth, a dark throat and its stone guard.
    mouth = sections[0]
    base = float(bp.fit_z(1146))
    low = np.column_stack([np.linspace(mouth[-1, 0], mouth[0, 0], 14)[1:-1], np.full(12, yy[0]), np.full(12, base)])
    left = np.column_stack([np.full(4, mouth[0, 0]), np.full(4, yy[0]), np.linspace(base, mouth[0, 2], 6)[1:-1]])
    right = np.column_stack([np.full(3, mouth[-1, 0]), np.full(3, yy[0]), np.linspace(mouth[-1, 2], base, 5)[1:-1]])
    ring = path(np.vstack([mouth, right, low, left]), n=120, closed=True, smooth=False)
    centre = ring.mean(0)
    shrink = lambda s, dy: centre + (ring - centre) * [s, 1, s] + [0, dy, 0]
    lip = [ring, shrink(.995, -5), shrink(.965, -7.5), shrink(.93, -5), shrink(.915, 4), shrink(.90, 70)]
    car.add('Snorkel | Lip', _facing_away(grid(np.array(lip), wrap_u=True), centre + [0, 30, 0], False),
            'Metal | Polished', 'Deck', both=True)
    flat = shrink(.89, 0)[:, [0, 2]]
    net = expanded_metal(flat, lambda q: (np.column_stack([q[:, 0], np.full(len(q), yy[0] + 16), q[:, 1]]),
                                          np.tile([0, -1., 0], (len(q), 1))), 17, 8, 1.8, 1.6, slack=-1)
    car.add('Snorkel | Guard', net, 'Metal | Mesh', 'Deck', both=True)
    back = shrink(.90, 72)
    car.add('Snorkel | Throat', cap(back, (0, -1, 0)), 'Trim | Black', 'Deck', both=True)
    # Seal where the shell meets the painted deck.
    seam = np.array([s[-1] for s in sections]) + [1.5, 0, 10]
    car.add('Snorkel | Seal', tube(seam, 5.5, 10), 'Rubber | Seal', 'Deck', both=True)


def _split(p):
    return p[:, 0], p[:, 1]


def _facing_away(m, centre, outwards=True):
    d = ((m.v - centre) * m.n).sum()
    return m if (d > 0) == outwards else m.flip()


def channelled(roof):
    """Sink the two ramps that lead air along the roof into the snorkel mouths."""
    ramp = [(1572, 430), (1584, 480), (1622, 522), (1690, 548), (1780, 560), (1900, 565), (2000, 565), (2000, 296),
            (1900, 296), (1780, 303), (1690, 318), (1622, 344), (1584, 382)]
    f = shape(ramp, 'plan', smooth=False)
    ring = f.curve
    ring.p = path(ring.p, step=4, closed=True, smooth=True)
    ring.a, ring.b = ring.p, np.roll(ring.p, -1, 0)
    for k in range(2):
        d = f(roof)
        roof = refine(roof, ((d < 14) & (d > -34))[roof.f].any(1))
    d = -f(roof)
    y = roof.v[:, 1]
    sink = 31 * smoothstep(y, float(bp.fit_y(1572)), float(bp.fit_y(1850))) * smoothstep(d, 0, 26)
    v = roof.v - [0, 0, 1] * sink[:, None]
    n = unit(roof.n + (vertex_normals(v, roof.f) - vertex_normals(roof.v, roof.f)))
    return roof.copy(v=v, n=n)


# Door mirrors ---------------------------------------------------------------------------

def mirrors(car, shell):
    """Teardrop housing: blunt at the root, pointed at the tip, flat at the glass."""
    t = np.linspace(0, 1, 34)
    x = np.interp(t, [0, 1], [798, 999])
    s = np.clip((x - 798) / 201, 0, 1)
    high = np.interp(s, [0, .04, .14, .35, .6, .8, .93, 1], [964, 994, 1010, 1015, 1006, 988, 968, 951])
    low = np.interp(s, [0, .04, .14, .4, .7, .9, 1], [934, 912, 902, 901, 907, 924, 947])
    nose = np.interp(s, [0, .06, .2, .45, .7, .9, 1], [648, 612, 594, 603, 634, 676, 712])
    tail = np.interp(s, [0, .06, .2, .5, .8, .95, 1], [690, 716, 736, 750, 752, 742, 720])
    smooth = lambda a: np.convolve(np.pad(a, 3, mode='edge'), np.ones(7) / 7, 'valid')
    high, low, nose, tail = map(smooth, (high, low, nose, tail))
    a = np.linspace(0, 2 * np.pi, 56, endpoint=False)
    rings = []
    for k in range(len(x)):
        zc, rz = (high[k] + low[k]) / 2, (high[k] - low[k]) / 2
        front = np.cos(a) < 0
        back = tail[k] - 14
        mid = nose[k] + (back - nose[k]) * .62
        # Round and streamlined ahead, squarer behind where the glass sits.
        cy = np.where(front, mid + (mid - nose[k]) * np.cos(a), mid + (back - mid) * np.abs(np.cos(a)) ** .55)
        cz = zc + rz * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** np.where(front, .92, .74)
        rings.append(np.column_stack([np.full(len(a), x[k]), cy, cz]))
    rings = np.array(rings)
    raw = np.stack([bp.fit(np.column_stack([r[:, 1], r[:, 0], r[:, 2]])) for r in rings])
    # The back is recessed behind the glass, which is fitted to the outline below.
    recess = 11 * (np.cos(a) > 0) * smoothstep(.97 - np.abs(np.sin(a)), 0, .12)
    hollow = raw - np.stack([0 * recess, recess, 0 * recess], 1)
    shell_ = _facing_away(grid(hollow, wrap_u=True), raw.mean((0, 1)))
    tip = cap(raw[-1], (1, 0, 0))
    root = cap(raw[0], (-1, 0, 0))
    car.add('Mirror | Housing', join([shell_, tip, root]), SECONDARY, 'Door', both=True)

    # Glass set into the rear face, inside a thin black bezel.
    inner = raw[2:-2]
    rear = inner[..., 1].max(1)
    centre = np.array([inner[..., 0].mean(), rear.mean(), inner[..., 2].mean()])
    outline = np.vstack([[(r[0, 0], (r[:, 2].max() - 9)) for r in inner],
                         [(r[0, 0], (r[:, 2].min() + 9)) for r in inner[::-1]]])
    outline = path(outline, n=90, closed=True, smooth=True)
    y_of = np.interp(outline[:, 0], inner[:, 0, 0], rear)
    ring = np.column_stack([outline[:, 0], y_of, outline[:, 1]])
    out = lambda k, dy: centre + (ring - centre) * [k, 1, k] + [0, dy, 0]
    bezel = grid(np.array([out(1.04, -7), out(1.02, 1.5), out(.97, 2.2), out(.945, -1.5)]), wrap_u=True)
    car.add('Mirror | Bezel', bezel if bezel.n[:, 1].mean() > 0 else bezel.flip(), 'Trim | Gloss', 'Door', both=True)
    car.add('Mirror | Glass', cap(out(.955, -.5), (0, 1, 0)), 'Mirror', 'Door', both=True)
    # Turn repeater let into the leading lower edge.
    a0 = np.radians(np.linspace(196, 236, 9))
    lamp = []
    for k in range(14, 30):
        zc, rz = (high[k] + low[k]) / 2, (high[k] - low[k]) / 2
        mid = nose[k] + (tail[k] - 14 - nose[k]) * .62
        cy = mid + (mid - nose[k]) * np.cos(a0) * 1.012
        cz = zc + rz * np.sign(np.sin(a0)) * np.abs(np.sin(a0)) ** .92 * 1.012
        lamp.append(bp.fit(np.column_stack([cy, np.full(9, x[k]), cz])))
    g = grid(np.array(lamp))
    car.add('Mirror | Repeater', _facing_away(g, raw.mean((0, 1))), 'Light | Turn', 'Door', both=True)
    # Foot that carries the housing on the door shoulder.
    door = Caster(shell.sheet['flank'])
    base = np.column_stack([838 + 27 * np.cos(a), 652 + 47 * np.sin(a)])
    foot, _ = door.from_above(np.column_stack([bp.fit_x(base[:, 0]), bp.fit_y(base[:, 1])]))
    levels = [foot - [0, 0, 6]]
    for k in np.linspace(0, 1, 9)[1:]:
        # Flares out of the shoulder, then runs straight up into the housing.
        scale = .70 + .30 * (1 - k) ** 2.6
        ring = foot.mean(0) + (foot - foot.mean(0)) * [scale, scale, 0]
        ring[:, 2] = foot[:, 2] * (1 - k) + float(bp.fit_z(918)) * k
        ring[:, 0] += 7 * k
        levels.append(ring)
    stem = grid(np.array(levels), wrap_u=True)
    car.add('Mirror | Foot', _facing_away(stem, foot.mean(0) + [0, 0, 20]), SECONDARY, 'Door', both=True)


# Hidden structure -----------------------------------------------------------------------

def liners(car, shell):
    """Dark inner skins that stop light passing through the shut gaps."""
    s = shell.sheet
    front = shell.cut('nose', outboard, (above(180), 0), (behind(-860), 0), (ahead(0), 0),
                      (-shape(bp.INTAKE, 'front', smooth=True), 9), (_lamp_clear(), 8), (arch('front'), 9))
    fender = shell.cut('flank', outboard, (above(bp.FENDER_SEAM), 0), (behind(-420), 0), (ahead(470), 0),
                       (_lamp_clear(), 8), (arch('front'), 9))
    side = shell.cut('flank', -line([(200, 314), *bp.DOOR_LOWER[1:16], (2010, 565), (2400, 565)], 'side'),
                     (above(140), 0), (behind(0), 0), (ahead(2710), 0), (-shape(VENT, 'side'), 8),
                     (arch('front'), 9), (arch('rear'), 9))
    for name, m in (('Liner | Nose', front), ('Liner | Fender', fender), ('Liner | Rocker', side)):
        car.add(name, offset(m, -17), 'Trim | Chassis', both=True)
    quarter = shell.cut('haunch', outside_rail, line(bp.SIDE_GLASS_REAR, 'side'), (behind(2130), 0),
                        (above(170), 0), (arch('rear'), 9))
    car.add('Liner | Quarter', offset(quarter, -17), 'Trim | Chassis', both=True)


def _lamp_clear():
    return -shape([(x - 60, z) if x < 480 else (x, z) for x, z in bp.LAMP], 'front', smooth=True)


def housings(car, shell):
    """Wheel housings: a barrel over each tyre, closed on the inboard side."""
    skin = Caster(shell.sheet['flank'], shell.sheet['haunch'], shell.sheet['nose'])
    for name, spot, radius, inner, reach, turn in (('front', bp.FRONT, 402, 560, 965, (-28, 208)),
                                                   ('rear', bp.REAR, 428, 520, 968, (-25, 201))):
        z = float(bp.fit_z(spot['z'] + 7))
        a = np.radians(np.linspace(*turn, 60))
        rim = np.column_stack([spot['y'] - radius * np.cos(a), z + radius * np.sin(a)])
        # The body tucks in towards the ground, so the barrel stops short of it all the way round.
        hit = skin.from_left(rim)[0]
        # Below the hem of the body there is nothing to measure, so the last width is carried on.
        there = np.flatnonzero(np.linalg.norm(hit[:, 1:] - rim, axis=1) < 2)
        outer = np.minimum(reach, np.interp(np.arange(len(rim)), there, hit[there, 0]) - 24)
        hoops = np.array([np.column_stack([outer + (inner - outer) * t, rim]) for t in np.linspace(0, 1, 8)])
        barrel = grid(hoops)
        if ((barrel.v - [0, spot['y'], z]) * barrel.n)[:, 1:].sum() > 0:
            barrel = barrel.flip()
        wall = cap(hoops[-1], (1, 0, 0))
        car.add('Wheel housing | ' + name, join([barrel, wall]), 'Trim | Chassis', both=True)


def build(car, shell):
    panels(car, shell)
    snorkels(car, shell)
    mirrors(car, shell)
    liners(car, shell)
    housings(car, shell)
