"""Twelve-spoke wheels, Pilot Sport PAX tyres, ceramic discs and calipers.

Everything is drawn around the hub with +X pointing outboard. The right-hand
wheels are the same meshes turned half a circle, so lettering still reads.
"""
import numpy as np

from kernel.curves import path, smoothstep
from kernel.mesh import Mesh, autosmooth, grid, hem, join, vertex_normals
from kernel.solids import box, cap, extrude, lathe, place, rounded_rect, text
from shape import blueprint as bp

from .kit import bolt, emblem, scatter

SPOKES = 12


class Size:
    """The few measurements that differ between the axles."""

    def __init__(self, radius, rim, width, face, dish, hole, disc, depth):
        self.radius, self.rim, self.width = radius, rim, width
        self.face, self.dish = face, dish            # Outboard plane of the rim, and how far the hub sits in.
        self.hole = hole                             # Inner and outer radius of the windows between spokes.
        self.disc, self.depth = disc, depth          # Brake disc radius and the plane of its outer face.
        self.half = width / 2


FRONT = Size(340, 250, 265, 107, 13, (93, 214), 200, 34)
REAR = Size(355, 270, 365, 152, 40, (93, 232), 190, 62)


def _dish(s, r):
    """Outboard position of the polished face by radius."""
    t = np.clip((s.hole[1] + 6 - r) / (s.hole[1] - 70), 0, 1)
    return s.face - s.dish * t ** 1.45


def rim(s):
    """Rim ring, spokes and hub flange as one polished sheet with rolled edges."""
    r1, r2 = s.hole
    low, high = 26.0, 12.0
    sector = np.pi / SPOKES
    t = np.linspace(0, np.pi / 2, 9)
    # Rows follow the window: a rounded root, straight flanks, two corner arcs, then
    # several rows at one radius that walk along the outer edge to its middle.
    radii = np.r_[70, 80, 88, r1 + low * (1 - np.cos(t)), np.linspace(r1 + low, r2 - high, 11)[1:-1],
                  r2 - high * (1 - np.sin(t))]
    half = lambda r: 19.5 + 1.8 * ((r - 150) / 60) ** 2
    window = np.maximum(radii * sector - half(radii), 0)
    root = np.clip((r1 + low - radii) / low, 0, 1)
    corner = np.clip((radii - r2 + high) / high, 0, 1)
    window *= np.sqrt(np.clip(1 - root ** 2, 0, 1))
    window -= high * (1 - np.sqrt(np.clip(1 - corner ** 2, 0, 1)))
    window[radii <= r1] = 0
    edge = window[-1]
    radii = np.r_[radii, np.full(5, r2) + np.linspace(.02, .1, 5), r2 + 6, r2 + 14, s.rim - 13]
    window = np.r_[np.maximum(window, 0), edge * np.linspace(.8, 0, 5), 0, 0, 0]
    phi = sector - window / radii
    # Each spoke is slightly crowned, and flat again well before it meets the hub or the ring.
    swell = smoothstep(radii, r1, r1 + 1.6 * low) * (1 - smoothstep(radii, r2 - 3 * high, r2 - .5))
    across = np.sin(np.linspace(-np.pi / 2, np.pi / 2, 13))
    faces = []
    for k in range(SPOKES):
        a = np.pi / 2 + 2 * sector * k + phi[:, None] * across
        r = np.repeat(radii[:, None], len(across), 1)
        crown = 1.6 * (1 - across ** 2) * swell[:, None]
        p = np.stack([_dish(s, r) + crown, r * np.cos(a), r * np.sin(a)], -1)
        faces.append(grid(p, flip=False))
    m = join(faces)
    m = m if m.n[:, 0].mean() > 0 else m.flip()
    m = weld(m)
    window_edge = lambda p: (np.hypot(p[:, 1], p[:, 2]) > r1 - 1) & (np.hypot(p[:, 1], p[:, 2]) < r2 + 1)
    edges = hem(m, 3.2, 27, 4, where=window_edge, lean=.05)
    return join([m, edges])


def weld(m, digits=2):
    _, first, index = np.unique(np.round(m.v, digits), axis=0, return_index=True, return_inverse=True)
    f = index.ravel()[m.f]
    ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])
    v = m.v[first]
    return Mesh(v, f[ok], vertex_normals(v, f[ok]))


def barrel(s):
    """Outer flange, bead seats and the deep inner barrel."""
    f, r, w = s.face, s.rim, s.half
    outer = [(f, r - 13), (f - 2.4, r - 12), (f - 2.4, r - 10.5), (f + 1.2, r - 9.5), (f + 5.5, r - 5), (f + 8.5, r + 1),
             (f + 9, r + 4.5), (f + 7, r + 7), (f + 3, r + 7.5), (f - 1, r + 4)]
    lip = lathe(outer[::-1], 144, 'x', sharp=48)
    inner = [(f - 4, r - 16), (f - 26, r - 17), (f - 48, r - 26), (-w * .35, r - 28), (-w * .75, r - 16), (-w + 16, r - 14),
             (-w + 12, r - 4), (-w + 8, r + 5)]
    drum = lathe(inner, 96, 'x', sharp=60)
    drum = drum if (drum.v[:, 1:] * drum.n[:, 1:]).sum() < 0 else drum.flip()
    return lip if lip.n[:, 0].mean() > 0 else lip.flip(), drum


def hub(car, name, s, joints):
    a = _dish(s, np.array([80.0]))[0]
    cup = lathe([(a - 34, 92), (a - 6, 90), (a + 2, 84), (a + 6.5, 79), (a + 6.5, 76), (a + 1.5, 74.5), (a + 1.5, 55),
                 (a - 8, 53)], 96, 'x', sharp=40)
    cup = cup if cup.n[:, 0].mean() > 0 else cup.flip()
    car.share(name + ' | Hub', cup, 'Metal | Polished', joints)
    dome = lathe([(a - 6, 51.5), (a + 4, 51.5), (a + 7.5, 49), (a + 12, 40), (a + 15, 25), (a + 16, 0)], 72, 'x')
    dome = dome if dome.n[:, 0].mean() > 0 else dome.flip()
    lug = extrude(rounded_rect(30, 27, 4), 8, 2.2)
    turn = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0.]])
    lugs = [lug.turn(turn).move((a, y, 0)) for y in (-61, 61)]
    car.share(name + ' | Cap', join([dome, *lugs]), 'Metal | Polished', joints)
    mark = emblem(42, 1.6, .3).turn(turn)
    # Lay the cipher on the crown of the cap.
    crown = np.interp(np.hypot(mark.v[:, 1], mark.v[:, 2]), [0, 25, 40, 49], [16, 15, 12, 7.5])
    mark = mark.move((a - .5, 0, 0)).copy(v=mark.v + np.outer(crown + a - .5, [1, 0, 0]))
    car.share(name + ' | Cipher', mark, 'Metal | Satin', joints)
    t = np.radians([90, 35, -35, -90, -145, 145])
    pts = np.stack([np.full(6, a + 1.2), 66 * np.cos(t), 66 * np.sin(t)], 1)
    car.share(name + ' | Bolts', scatter(bolt(5.6, 4.4), pts, np.tile([1., 0, 0], (6, 1))), 'Metal | Steel', joints)


def tyre(car, name, s, joints):
    """Grooved tread on a structured band whose columns follow the cross grooves."""
    w, big, r = s.half, s.radius, s.rim
    pitches = 66
    grooves = (-.60, -.21, .21, .60) if w < 150 else (-.70, -.42, -.14, .14, .42, .70)
    xs, sink = [], []
    edge = w - 21
    marks = np.r_[-edge, np.sort(np.concatenate([[g * edge - 5.5, g * edge - 4.3, g * edge + 4.3, g * edge + 5.5]
                                                 for g in grooves])), edge]
    for x0, x1 in zip(marks[:-1], marks[1:]):
        inside = any(abs((x0 + x1) / 2 - g * edge) < 5 for g in grooves)
        wall = any(abs((x0 + x1) / 2 - g * edge) < 5.4 and abs(x1 - x0) < 2 for g in grooves)
        if not xs:
            xs.append(x0), sink.append(0)
        steps = 1 if inside or wall else 3
        for k in range(1, steps + 1):
            xs.append(x0 + (x1 - x0) * k / steps)
            at = xs[-1]
            sink.append(6.5 if any(abs(at - g * edge) < 4.6 for g in grooves) else 0)
    xs, sink = np.array(xs), np.array(sink, float)
    shoulder = np.array([[edge + 8, 1.6], [edge + 14, 4.6], [edge + 18.5, 9.5], [edge + 21, 16]])
    xs = np.r_[-shoulder[::-1, 0], xs, shoulder[:, 0]]
    drop = np.r_[shoulder[::-1, 1], sink * 0, shoulder[:, 1]]
    sink = np.r_[np.zeros(4), sink, np.zeros(4)]
    crown = 2.4 * np.clip(np.abs(xs) / edge, 0, 1) ** 2
    # One pitch: tread block, then a cross groove slanted towards the shoulders.
    step = 2 * np.pi / pitches
    cell = np.array([0, .40, .795, .82, .955, .98]) * step
    cut = np.array([0, 0, 0, 1, 1, 0])
    a = (np.arange(pitches)[:, None] * step + cell).ravel()
    cut = np.tile(cut, pitches)
    lean = .55 * step * np.sign(xs) * np.clip((np.abs(xs) - .2 * edge) / edge, 0, 1.2) * 1.8
    across = np.clip((np.abs(xs) - .24 * edge) / (.05 * edge), 0, 1) * np.clip((edge + 17 - np.abs(xs)) / 6, 0, 1)
    depth = np.maximum(sink[:, None], cut[None] * 5.2 * across[:, None])
    rr = big - crown[:, None] - drop[:, None] - depth
    aa = a[None] + lean[:, None]
    p = np.stack([np.repeat(xs[:, None], len(a), 1), rr * np.cos(aa), rr * np.sin(aa)], -1)
    band = grid(p, wrap_u=True)
    band = _outward(band)
    # Facet the block edges but keep the running surface smooth.
    band = autosmooth(band.v, band.f, 38)
    side = [(edge + 21, big - 16 - 2.4), (w - .5, big - 30), (w + 2.2, big - 44), (w + 1.6, big - 60), (w - 2, big - 74),
            (w - 6, r + 12), (w - 10, r + 9.5), (w - 13, r + 9), (w - 15, r + 2)]
    walls = []
    curve = path(side, n=20)
    for sign in (1, -1):
        q = curve * [sign, 1]
        walls.append(_outward(lathe(q if sign < 0 else q[::-1], 132, 'x', sharp=80), side=sign))
    rings = [lathe([(w - 1.6, big - 26.5), (w + .4, big - 27.5), (w + .4, big - 29), (w - 1.2, big - 30)], 132, 'x')]
    car.share(name + ' | Rubber', join([band, *walls, *[_outward(m, side=1) for m in rings]]), 'Rubber | Tyre', joints)
    car.share(name + ' | Lettering', _lettering(s, curve), 'Rubber | Letter', joints)


def _outward(m, side=0):
    if side:
        keep = (m.n[:, 0] * side).mean() > 0
    else:
        keep = (m.v[:, 1:] * m.n[:, 1:]).sum() > 0
    return m if keep else m.flip()


def _lettering(s, curve):
    """Raised sidewall text, bent around the axle and laid on the bulge."""
    k = np.argsort(curve[:, 1])
    height = lambda r: np.interp(r, curve[k, 1], curve[k, 0])
    mid = (s.radius + s.rim) / 2 + 2
    size = (s.radius - s.rim) * .30

    def bend(m, at, radius):
        r = radius + m.v[:, 1]
        a = at - m.v[:, 0] / radius
        v = np.stack([height(r) + m.v[:, 2] - .35, r * np.cos(a), r * np.sin(a)], 1)
        return Mesh(v, m.f, vertex_normals(v, m.f))

    parts = []
    code = '265-680 R 500 A' if s.radius < 350 else '365-710 R 540 A'
    small = size * .52
    for base in (0, np.pi):
        name = text('MICHELIN', size * 1.32, 1.5, .012, 0, 1.0, resolution=2)
        parts.append(bend(name, base + np.radians(158), mid))
        parts.append(bend(text('PILOT SPORT PAX', size * .86, 1.3, .004, 0, 1.0, resolution=2), base + np.radians(84), mid))
        parts.append(bend(text(code, small, 1.0, 0, 0, 1.06, resolution=1), base + np.radians(118), mid - size * .75))
        # Chequered flag that trails off beside the maker's name.
        squares = []
        for i in range(9):
            for j in range(4):
                if (i + j) % 2 == 0 and (i < 6 or j % 3 == 0 or i < 8 and j in (1, 2)):
                    squares.append(box((5.2, size * .24, 1.3), .3, 1, (i * 5.4, (j - 1.5) * size * .25, .65)))
        flag = join(squares)
        parts.append(bend(flag.move((size * 3.05, 0, 0)), base + np.radians(158), mid))
        parts.append(bend(flag.mirror().move((-size * 3.05, 0, 0)), base + np.radians(158), mid))
    return join(parts)


def brake(car, name, s, wheels, hubs):
    """Drilled ceramic disc on a gold hat, gripped by a lettered caliper."""
    r, d = s.disc, s.depth
    thick = 38 if r == 200 else 36
    face = [(d - thick, 98), (d - thick, r - 1.5), (d - thick + 1.5, r), (d - thick * .68, r), (d - thick * .66, r - 9),
            (d - thick * .34, r - 9), (d - thick * .32, r), (d - 1.5, r), (d, r - 1.5), (d, 104)]
    car.share(name + ' | Disc', lathe(face, 120, 'x', sharp=30), 'Brake | Ceramic', wheels)
    rows = 40
    holes, normals = [], []
    for k in range(rows):
        for j, at in enumerate((.16, .38, .60, .82)):
            a = 2 * np.pi * (k + j * .27) / rows
            q = 108 + (r - 114) * at
            holes.append((d + .15, q * np.cos(a), q * np.sin(a)))
            normals.append((1, 0, 0))
    dot = lathe([(0, 3.6), (.05, 3.2), (.05, 0)], 10, 'z')
    car.share(name + ' | Drillings', scatter(dot, holes, normals), 'Trim | Black', wheels)
    hat = lathe([(d - 6, 106), (d + 3, 104), (d + 5, 98), (d + 15, 90), (d + 24, 84), (d + 25, 40)], 80, 'x')
    car.share(name + ' | Hat', hat if hat.n[:, 0].mean() > 0 else hat.flip(), 'Metal | Gold', wheels)
    t = np.linspace(0, 2 * np.pi, 12, endpoint=False)
    pts = np.stack([np.full(12, d + 9), 95 * np.cos(t), 95 * np.sin(t)], 1)
    car.share(name + ' | Hat bolts', scatter(bolt(4.6, 5, False, 10), pts, np.tile([1., 0, 0], (12, 1))), 'Metal | Steel',
              wheels)

    # Caliper: a rounded monobloc swept along the disc edge, thicker over its pistons.
    span = np.radians(np.linspace(-39, 39, 41))
    u = np.linspace(-1, 1, 41)
    taper = np.sqrt(np.clip(1 - np.abs(u) ** 7, 0.02, 1))
    lobes = 1 + .035 * np.cos(u * 4 * np.pi) * (np.abs(u) < .86)
    outer = rounded_rect(48, 92, 15, 6)
    rings = []
    for k in range(41):
        # Radial by axial section, leaning in towards the hub at both ends.
        q = outer * [taper[k] * lobes[k], (.80 + .20 * taper[k])]
        rr = r - 30 + q[:, 1] - 6 * u[k] ** 2
        rings.append(np.stack([d + 8 + 24 + q[:, 0], rr * np.cos(span[k]), rr * np.sin(span[k])], 1))
    body = grid(np.array(rings), wrap_u=True)
    c = np.array([d + 32, (r - 30) * .9, 0])
    body = body if ((body.v - c) * body.n).sum() > 0 else body.flip()
    ends = [cap(rings[0], (0, -np.sin(span[0]) * -1, -1)), cap(rings[-1], (0, 0, 1))]
    bridge = []
    for k in range(41):
        q = rounded_rect(118, 22, 7, 4)
        rr = r + 9 + q[:, 1]
        bridge.append(np.stack([d - thick / 2 + 2 + q[:, 0], rr * np.cos(span[k] * .93), rr * np.sin(span[k] * .93)], 1))
    top = grid(np.array(bridge), wrap_u=True)
    top = top if ((top.v - c) * top.n).sum() > 0 else top.flip()
    back = body.turn(np.diag([-1., 1, 1])).move((2 * d - thick, 0, 0))
    car.share(name + ' | Caliper', join([body, *ends, top, back]), 'Brake | Caliper', hubs)
    word = text('BUGATTI', 27, 1.3, .016, .15, 1.04, stretch=.95)
    rr = r - 32 + word.v[:, 1]
    a = -word.v[:, 0] / (r - 32)
    v = np.stack([d + 56.0 + word.v[:, 2], rr * np.cos(a), rr * np.sin(a)], 1)
    car.share(name + ' | Caliper name', Mesh(v, word.f, vertex_normals(v, word.f)), 'Metal | Satin', hubs)
    pins = []
    for a in (-.50, -.17, .17, .50):
        at = np.array([d + 55, (r - 66) * np.cos(a), (r - 66) * np.sin(a)])
        pins.append(place(bolt(5, 3, False, 12), at, (1, 0, 0)))
    car.share(name + ' | Caliper pins', join(pins), 'Metal | Titanium', hubs)


def build(car, shell=None):
    for axle, s, spot, turn in (('F', FRONT, bp.FRONT, 24), ('R', REAR, bp.REAR, 0)):
        z = float(spot['z'])
        wheels, hubs = [], []
        for side, sign in (('L', 1), ('R', -1)):
            tag = axle + side
            at = (sign * spot['x'], spot['y'], z)
            car.joint('Hub.' + tag, parent='Car', pivot=at, axis=(0, 0, 1), kind='hinge' if turn else 'fixed',
                      travel=(-turn, turn), rest=0 if side == 'L' else 180,
                      label='Steering' if turn else '', explode=(sign * 620, 0, 0))
            car.joint('Wheel.' + tag, parent='Hub.' + tag, pivot=at, axis=(1, 0, 0), kind='spin', travel=(0, 360),
                      rest=0 if side == 'L' else 180)
            wheels.append('Wheel.' + tag)
            hubs.append('Hub.' + tag)
        name = {'F': 'Front wheel', 'R': 'Rear wheel'}[axle]
        car.share(name + ' | Face', rim(s), 'Metal | Polished', wheels)
        lip, drum = barrel(s)
        car.share(name + ' | Lip', lip, 'Metal | Polished', wheels)
        car.share(name + ' | Barrel', drum, 'Metal | Satin', wheels)
        hub(car, name, s, wheels)
        tyre(car, name, s, wheels)
        # Front calipers trail the axle, rear ones lead it.
        brake(car, name, s, wheels, hubs)
