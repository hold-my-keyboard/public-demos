"""Door shells, trim cards and the body apertures they close against."""
import numpy as np

from kernel.curves import Outline, ellipse, path, smoothstep, soften, unit
from kernel.mesh import Mesh, autosmooth, boundary, grid, join, trim, vertex_normals
from kernel.solids import box, cap, extrude, lathe, place, rounded_rect, sweep, text, tube
from shape import blueprint as bp

from .kit import Caster, bolt, scatter

HINGE = (884, 528, 600)
SWITCH = 1012           # Window switches, beside the foot of the grip.


def inner_plane(y, z):
    """Inboard face of the door, leaning in towards the glass."""
    return 836 - .128 * (z - 320) - 9 * ((np.asarray(y) - 1080) / 560) ** 2


def _loop(points, inset_by):
    """Offset a closed (y, z) loop towards its inside."""
    p = np.asarray(points, float)
    t = unit(np.roll(p, -1, 0) - np.roll(p, 1, 0))
    n = np.stack([-t[:, 1], t[:, 0]], 1)
    area = np.sum(p[:, 0] * np.roll(p[:, 1], -1) - p[:, 1] * np.roll(p[:, 0], -1))
    return p + n * np.sign(area) * inset_by


def _smooth(p, rounds=6):
    for _ in range(rounds):
        p = (np.roll(p, 1, 0) + 2 * p + np.roll(p, -1, 0)) / 4
    return p


def _tucked(p, by=26.0):
    """Lower the front upper corner, where moving inboard would surface beside the pillar."""
    p = np.array(p)
    p[:, 2] -= by * smoothstep(p[:, 2], 800, 880) * (1 - smoothstep(p[:, 1], 520, 660))
    return p


def shell_and_card(car, shell):
    skin = shell.door()
    ring, _ = max(boundary(skin), key=lambda r: len(r[0]))
    outline = np.column_stack([skin.v[ring], skin.n[ring]])
    k = np.linspace(0, len(outline), 420, endpoint=False)
    outline = np.stack([np.interp(k, np.arange(len(outline) + 1), np.r_[c, c[:1]]) for c in outline.T], 1)
    p, n = outline[:, :3], unit(outline[:, 3:])
    yz = _smooth(p[:, 1:], 3)
    level = lambda inset_by, x: _tucked(np.column_stack([x, _loop(yz, inset_by)]))
    face = lambda inset_by: inner_plane(*_loop(yz, inset_by).T)
    # Steps of the rebate: behind the skin, across the seal land, then to the trim.
    rows = [p - n * 15, level(5, p[:, 0] - 33), level(17, p[:, 0] - 37), level(20, np.minimum(p[:, 0] - 52, face(20) + 30)),
            level(23, face(23) + 7), level(30, face(30))]
    frame_ = grid(np.array(rows), wrap_u=True)
    middle = np.array([880, 1080, 560])
    frame_ = frame_ if ((frame_.v - middle) * frame_.n).sum() > 0 else frame_.flip()
    frame_ = autosmooth(frame_.v, frame_.f, 40)
    car.add('Door | Frame', frame_, 'Paint | Secondary', 'Door', both=True)
    land = level(11, p[:, 0] - 38)
    car.add('Door | Seal', tube(land[::2], 6.5, 10, closed=True), 'Rubber | Seal', 'Door', both=True)
    trim_card(car, level(28, 0 * p[:, 0])[:, 1:])

    # Latch, striker plate and hinge arms on the shut faces.
    j = int(np.argmin(np.hypot(yz[:, 0] - float(bp.fit_y(1610)), yz[:, 1] - 590)))
    at = np.array([p[j, 0] - 46, *_loop(yz, 15)[j]])
    latch = extrude(rounded_rect(34, 86, 8), 3, .8)
    car.add('Door | Latch', join([place(latch, at, (0, .9, -.43)),
                                  place(scatter(bolt(5, 3), [(0, 30, 3), (0, -30, 3)], [(0, 0, 1)] * 2, (0, 1, 0)), at,
                                        (0, .9, -.43))]), 'Metal | Steel', 'Door', both=True)
    lamp = place(extrude(rounded_rect(52, 13, 4), 3, 1), np.array([p[j, 0] - 46, 1493.0, 394.0]),
                 (0, .9, -.43), (1, 0, 0))
    car.add('Door | Marker', lamp, 'Badge | Enamel', 'Door', both=True)
    arms = []
    for z in (430, 690):
        curve = path([(866, 505, z), (872, 470, z), (900, 440, z), (905, 400, z)], n=12)
        arms.append(sweep(curve, rounded_rect(12, 52, 4, 3), up=(0, 0, 1)))
        arms.append(lathe([(-34, 0), (-34, 11), (34, 11), (34, 0)], 20, 'z').move((HINGE[0], HINGE[1] - 20, z)))
    car.add('Door | Hinge arms', join(arms), 'Metal | Cast', 'Door', both=True)


# Trim card -----------------------------------------------------------------------------

def relief(y, z):
    """How far the card stands proud of the door face, in millimetres."""
    roll = 27 * smoothstep(z, 742, 846) * (1 - .35 * smoothstep(z, 846, 880))
    waist = 9 * np.exp(-((z - 690) / 60) ** 2)
    arm = 64 * smoothstep(y, 856, 962) * (1 - smoothstep(y, 1372, 1486)) * smoothstep(z, 548, 572) \
        * (1 - smoothstep(z, 588, 640))
    pocket = -15 * smoothstep(y, 760, 800) * (1 - smoothstep(y, 1330, 1390)) * smoothstep(z, 398, 416) \
        * (1 - smoothstep(z, 532, 550))
    kick = 7 * (1 - smoothstep(z, 372, 402))
    return 6 + roll + waist + arm + pocket + kick


def card_surface(y, z):
    return inner_plane(y, z) - relief(y, z)


def trim_card(car, loop):
    ring = Outline(loop)
    lo, hi = loop.min(0) - 12, loop.max(0) + 12
    y, z = np.meshgrid(np.arange(lo[0], hi[0], 9.0), np.arange(lo[1], hi[1], 9.0))
    p = np.stack([card_surface(y, z), y, z], -1)
    # Settle the card back onto the frame along its outline.
    d = -ring(np.stack([y.ravel(), z.ravel()], 1))[0].reshape(y.shape)
    edge = 1 - smoothstep(d, 0, 26)
    p[..., 0] = p[..., 0] * (1 - edge) + (inner_plane(y, z) + 3) * edge
    m = grid(p)
    m = m if m.n[:, 0].mean() < 0 else m.flip()
    m = Mesh(m.v, m.f, m.n, m.v[:, 1:] / 180)
    m = trim(m, lambda q: ring(q.v[:, 1:])[0], 0, 1, 7)
    # The dark lower half runs forward past the speaker.
    dark = [(604, 548), (650, 572), (760, 566), (1405, 556), (1418, 500), (1392, 408), (1300, 392), (820, 388), (672, 398), (604, 452)]
    zone = Outline(soften(dark, 34, 260, 12))
    upper = trim(m, lambda q: -zone(q.v[:, 1:])[0], 0, 1, 7)
    lower = trim(m, lambda q: zone(q.v[:, 1:])[0], 0, 1, 7)
    car.add('Door card | Pocket', lower, 'Leather | Dark', 'Door', both=True)
    on = lambda yz, proud=0.0: np.column_stack([card_surface(*np.asarray(yz, float).T) - proud, yz])
    seam = zone.p
    car.add('Door card | Piping', tube(on(path(seam, n=150, closed=True, smooth=False), 1), 2.4, 8, closed=True),
            'Leather | Dark', 'Door', both=True)
    stitch = path([(620, 738), (800, 736), (1100, 734), (1400, 726), (1590, 712)], n=110)
    q = on(stitch, .8)
    car.add('Door card | Stitching', join([box((1.4, 5.4, 1.5), .4, 0, c) for c in q[::1]]), 'Leather | Stitch', 'Door',
            both=True)

    # Handle unit: a dark tapered head with the release in it, and a flat strap that runs down to the armrest.
    soft = lambda pts, radii, rounds: soften(np.array(pts, float), radii, 150, rounds)

    def raised(ring, levels):
        """Skin over scaled copies of an outline, each standing a little proud of the card."""
        base = on(ring)
        c = base.mean(0)
        m = grid(np.array([c + (base - c) * k - [up, 0, 0] for k, up in levels]), wrap_u=True)
        return m if m.n[:, 0].mean() < 0 else m.flip()

    head = soft([(784, 742), (801, 771), (898, 776), (1000, 752), (1086, 703), (1052, 689), (952, 688), (884, 690), (836, 700)], [14, 20, 80, 90, 7, 30, 70, 50, 30], 16)
    plate = soft([(834, 748), (850, 764), (908, 762), (980, 744), (1040, 711), (962, 698), (886, 702)], [12, 14, 60, 50, 8, 40, 16], 26)
    well = soft([(922, 751), (972, 737), (1020, 713), (962, 706), (930, 710)], [12, 40, 7, 30, 12], 26)
    hole = Outline(well)
    cut = lambda m: trim(m, lambda q: -hole(q.v[:, 1:])[0], 0, 1, 7)
    car.add('Door card | Island', cut(raised(head, [(1, 0), (.995, 6), (.975, 9), (.93, 9.8), (.02, 9.8)])), 'Leather | Dark', 'Door', both=True)
    car.add('Door card | Release', cut(raised(plate, [(1, 8), (.992, 11.4), (.965, 12.8), (.02, 13.4)])), 'Metal | Satin', 'Door', both=True)
    car.add('Door card | Release ring', raised(well, [(1.09, 11), (1.07, 15.5), (1.0, 16.4), (.93, 14.5), (.90, 9)]), 'Metal | Polished', 'Door', both=True)
    car.add('Door card | Release well', raised(well, [(.90, 9.2), (.87, 2.5), (.5, 1.5), (.02, 1.5)]), 'Trim | Black', 'Door', both=True)
    split = np.array([(911, z) for z in np.linspace(703, 760, 12)]) + np.column_stack([np.interp(np.linspace(0, 1, 12), [0, 1], [9, -5]), np.zeros(12)])
    car.add('Door card | Release split', tube(on(split, 13.2), .8, 6), 'Trim | Black', 'Door', both=True)
    strap = path([(819, 742), (842, 704), (886, 646), (926, 602)], n=44)
    lift = np.interp(np.linspace(0, 1, 44), [0, .14, .5, .85, 1], [-2, 9, 30, 17, 8])
    q = on(strap) - np.column_stack([lift, np.zeros((44, 2))])
    q[:, 0] = np.minimum(q[:, 0], np.linspace(q[0, 0], q[-1, 0], 44) - 5 * np.sin(np.linspace(0, np.pi, 44)))
    for _ in range(40):
        q[1:-1, 0] = (q[:-2, 0] + 2 * q[1:-1, 0] + q[2:, 0]) / 4
    size = np.interp(np.linspace(0, 1, 44), [0, .2, 1], [.86, 1, .90])
    car.add('Door card | Grip', sweep(q, ellipse(21, 8.5, 32, power=3.6), up=(-1, 0, 0), scale=size), 'Leather | Dark', 'Door', both=True)
    along_ = unit(np.gradient(q, axis=0))
    across = unit(np.cross(along_, (-1, 0, 0)))
    seams = [tube((q + across * (s * 15.5 * size)[:, None] - [8.2, 0, 0])[3:-2], .8, 6) for s in (-1, 1)]
    car.add('Door card | Grip seams', join(seams), 'Trim | Black', 'Door', both=True)
    foot = place(extrude(rounded_rect(50, 24, 8), 9, 2.6, 3), q[-1] + [9, 0, 0], (-1, 0, .15), -along_[-1])
    car.add('Door card | Grip foot', foot, 'Metal | Polished', 'Door', both=True)
    pull = path([(1108, 508), (1118, 492), (1150, 484), (1250, 484), (1282, 492), (1292, 508)], n=40)
    q = on(pull, 13)
    q[[0, -1], 0] += 14
    car.add('Door card | Pull', sweep(q, ellipse(5, 6.5, 14), up=(-1, 0, 0)), 'Metal | Polished', 'Door', both=True)
    switch = place(extrude(ellipse(34, 11, 40, power=2.4), 4, 1.5), (card_surface(SWITCH, 580) - 1, SWITCH, 582), (-.35, 0, 1), (1, 0, 0))
    car.add('Door card | Switch', switch, 'Metal | Satin', 'Door', both=True)
    seat = lambda m: place(m, (card_surface(SWITCH, 580) - 1, SWITCH, 582), (-.35, 0, 1), (1, 0, 0))
    toggles = []
    for x in (-13, 13):
        rocker = lathe([(-7, 0), (-7, 6.4), (-6, 7.4), (6, 7.4), (7, 6.4), (7, 0)], 28, 'x').turn(np.diag([1, 1.05, .8])).move((x, 0, 4.5))
        toggles += [rocker, box((9, 3, 4), 1, 1, (x, 4.6, 10))]
    car.add('Door card | Toggles', seat(join(toggles)), 'Metal | Polished', 'Door', both=True)
    wells = [cap(np.column_stack([ellipse(10.5, 9, 28, (x, 0)), np.full(28, 4.3)]), (0, 0, 1)) for x in (-13, 13)]
    car.add('Door card | Toggle wells', seat(join(wells)), 'Trim | Black', 'Door', both=True)
    arm = path([(1062, 603), (1200, 606), (1330, 604), (1398, 598)], n=60)
    car.add('Door card | Arm stitching', join([box((1.4, 4.2, 1.4), .4, 0, c) for c in on(arm, .7)]), 'Leather | Stitch', 'Door', both=True)
    # Demister outlet let into the ledge below the window, and a tweeter ahead of it.
    face = Caster(upper)
    top = loop[loop[:, 1] > 780]
    top = top[np.argsort(top[:, 0])]
    # It keeps a constant distance from the upper edge of the card, where the hide rolls over.
    below = lambda q: np.column_stack([q[:, 0], q[:, 1] + np.interp(q[:, 0], top[:, 0], top[:, 1]) - 13])
    ledge = below(path(rounded_rect(186, 8, 3.8, 8, (790, 0)), n=150, closed=True, smooth=False))
    mouth, way = face.cast(np.column_stack([np.full(len(ledge), 640.0), ledge]), (1, 0, 0))
    slot = Outline(ledge)
    upper = trim(upper, lambda q: -slot(q.v[:, 1:])[0], 0, 2, 8)
    middle = lambda k: mouth.mean(0) + (mouth - mouth.mean(0)) * [1, 1, k]
    trough = grid(np.array([mouth, mouth - way * 11, middle(.02) - way * 11]), wrap_u=True)
    car.add('Door card | Demister', trough if (trough.n * np.tile(way, (3, 1))).sum() > 0 else trough.flip(), 'Trim | Black', 'Door', both=True)
    car.add('Door card | Demister rim', tube(mouth + way * .3, 1.1, 8, closed=True), 'Trim | Gloss', 'Door', both=True)
    row = below(np.column_stack([np.linspace(706, 874, 26), np.zeros(26)]))
    hit, out = face.cast(np.column_stack([np.full(26, 640.0), row]), (1, 0, 0))
    car.add('Door card | Demister slats', scatter(box((1.8, 10.4, 7), .3, 1), hit - out * 4.6, out, (0, 0, 1)), 'Trim | Surround', 'Door', both=True)
    car.add('Door card | Leather', upper, 'Leather | Main', 'Door', both=True)
    c, n = face.cast([(640, 640, 806)], (1, 0, 0))
    horn = lathe([(-2, 25), (2.4, 25), (4, 23.4), (3, 21.6), (1, 21)], 48, 'z')
    car.add('Door card | Tweeter ring', place(horn, c[0], n[0]), 'Metal | Satin', 'Door', both=True)
    mesh_ = [cap(np.column_stack([ellipse(1.1, 1.1, 6, tuple(q)), np.full(6, 1.3)]), (0, 0, 1)) for r in (0, 4.5, 9, 13.5, 18) for q in
             (ellipse(r, r, max(int(r * 1.5), 1)) if r else [(0, 0)])]
    car.add('Door card | Tweeter', place(cap(np.column_stack([ellipse(21.4, 21.4, 40), np.full(40, .9)]), (0, 0, 1)), c[0], n[0]), 'Metal | Graphite', 'Door', both=True)
    car.add('Door card | Tweeter mesh', place(join(mesh_), c[0], n[0]), 'Trim | Black', 'Door', both=True)
    # Speaker behind punched metal, low and forward.
    c = np.array([688, 486.0])
    disc = on(ellipse(57, 57, 60, c), 2)
    car.add('Door card | Speaker', cap(disc, (-1, 0, 0)), 'Trim | Black', 'Door', both=True)
    car.add('Door card | Speaker ring', tube(on(ellipse(58, 58, 60, c), 2), 3, 8, closed=True), 'Metal | Satin', 'Door', both=True)
    i, j = np.meshgrid(np.arange(-9, 10), np.arange(-9, 10))
    dots = np.stack([(i + (j % 2) * .5).ravel() * 7.2, j.ravel() * 6.2], 1)
    dots = c + dots[np.hypot(*dots.T) < 52]
    car.add('Door card | Speaker mesh', join([cap(on(ellipse(2.3, 2.3, 7, d), 3), (-1, 0, 0)) for d in dots]), 'Metal | Mesh',
            'Door', both=True)


# Apertures ------------------------------------------------------------------------------

def aperture(shell):
    """Closed line around the door and its glass, on the outer surface."""
    lower, upper = Caster(shell.sheet['flank']), Caster(shell.sheet['rear'])
    seg = lambda pts, cast: cast.from_left(path(bp.side(pts), step=14))
    front = [(462, 318), *bp.DOOR_FRONT[9:0:-1]]
    parts = [seg(front, lower), seg(bp.SIDE_GLASS_TOP[:-2], upper), seg([(1757, 1112), (1700, 990), (1636, 851)], upper),
             seg([(1640, 829), (1718, 824)], lower), seg(bp.DOOR_REAR[1:6], lower), seg(bp.DOOR_LOWER[8:1:-1], lower)]
    return [np.vstack([a for a, _ in parts]), np.vstack([b for _, b in parts])], [len(a) for a, _ in parts]


def jambs(car, shell):
    (p, n), counts = aperture(shell)
    yz = _smooth(p[:, 1:], 2)
    sill = np.concatenate([np.full(c, w) for c, w in zip(counts, (1, .42, .42, .8, 1, 1))])
    sill = _smooth(sill[:, None], 14)[:, 0]
    x = _smooth(p[:, :1], 2)[:, 0]
    level = lambda inset_by, depth: _tucked(np.column_stack([x - depth * sill - 4, _loop(yz, inset_by)]), 34)
    rows = [p - n * 13, level(-3, 52), level(15, 56), level(19, 74), level(24, 150)]
    m = grid(np.array(rows), wrap_u=True)
    middle = np.array([880, 1080, 700])
    inward = m if ((m.v - middle) * m.n).sum() < 0 else m.flip()
    inward = autosmooth(inward.v, inward.f, 42)
    car.add('Door jamb', inward, 'Paint | Primary', both=True)
    car.add('Door jamb | Seal', tube(level(17, 64)[::2], 8.5, 10, closed=True), 'Rubber | Seal', both=True)

    # Lettered aluminium tread plate on the sill.
    y = np.linspace(700, 1330, 60)
    z = np.interp(y, bp.side(bp.DOOR_LOWER)[:12, 0], bp.side(bp.DOOR_LOWER)[:12, 1]) + 27
    plate = np.array([np.column_stack([np.full(60, a), y, z + b]) for a, b in ((906, -2), (904, 1.6), (836, 1.6), (834, -2))])
    g = grid(plate)
    g = g if g.n[:, 2].mean() > 0 else g.flip()
    car.add('Sill plate', autosmooth(g.v, g.f, 40), 'Metal | Satin', both=True)
    word = text('BUGATTI', 34, .8, .012, 0, 1.5, resolution=2)
    turn = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.]])
    for side, sign in (('L', 1), ('R', -1)):
        w = word.turn(turn if sign > 0 else np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1.]]))
        v = w.v + [sign * 870, 1015, 0]
        v[:, 2] += np.interp(v[:, 1], y, z) + 1.4
        car.add('Sill plate | Name.' + side, Mesh(v, w.f, vertex_normals(v, w.f)), 'Trim | Black')


def build(car, shell):
    car.pair('Door', pivot=HINGE, axis=(.035, .02, -1), kind='hinge', travel=(0, 58), label='Door', explode=(560, 0, 40))
    shell_and_card(car, shell)
    jambs(car, shell)
