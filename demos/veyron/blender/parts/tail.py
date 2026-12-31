"""Tail fascia, lamps, exhaust and diffuser, and the hydraulic wing with its well."""
import numpy as np

from kernel.curves import ellipse, path, rounded, unit
from kernel.mesh import Mesh, boundary, grid, hem, join, offset
from kernel.solids import box, cap, extrude, frame, lathe, place, rotation, rounded_rect, sweep, text, tube
from shape import blueprint as bp
from shape.envelope import Envelope
from shape.fields import above, line, shape, within_rail
from shape.panels import CUT, EDGE, finish

from .bodywork import slab
from .kit import Caster, emblem, expanded_metal, scatter

LAMPS = [(560, 762, 77, 80), (395, 762, 75, 76)]
SLOT = [(322, 660), (560, 661), (598, 654), (625, 632), (636, 596), (627, 559), (602, 535), (562, 525), (322, 525)]
PLATE = [(-268, 664), (268, 664), (268, 520), (-268, 520)]
SKIRT = [(900, 447), (640, 447), (420, 447), (215, 446), (180, 434), (160, 404), (146, 352), (131, 298), (106, 262),
         (66, 247), (0, 245)]
PORT = [(0, 470), (62, 468), (92, 452), (108, 418), (104, 372), (95, 318), (82, 286), (54, 273), (0, 272)]
EXHAUST_Z = 372
# Wing travel: extend along the struts, then tilt. Angles are the car's own settings.
STRUT = np.array([0, .34, .94])
WING_REST = (0, 3190, 905)


def _both(half):
    return [*half, *[(-x, z) for x, z in half[::-1] if x > 0]]


class Tail:
    """The bare rear surface, extended smoothly across its openings."""

    def __init__(self, shell):
        half = shell.sheet['rear']
        keep = (half.v[:, 1] > 2700)[half.f].all(1)
        half = Mesh(half.v, half.f[keep], half.n, half.uv).compact()
        self.cast = Caster(half, half.mirror())

    def __call__(self, xz, back=0.0):
        p, n = self.cast.from_rear(xz)
        p[:, 1] -= back
        return p, n


def fascia(car, shell, tail):
    lamp_holes = [(-shape(ellipse(rx, rz, 72, (x, z)), 'front'), CUT - .6) for x, z, rx, rz in LAMPS]
    half = shell.cut('rear', within_rail, -line(bp.WING_FRONT, 'plan'), -line(bp.WING_REAR, 'plan'),
                     (line(SKIRT[::-1], 'front'), CUT), *lamp_holes, (-shape(SLOT, 'front', smooth=False), EDGE + 1.2),
                     (-shape(_both(PORT), 'front', smooth=True), EDGE + 1),
                     (-shape([(x, z) for x, z in PLATE], 'front'), EDGE + 1))
    car.add('Tail | Fascia', finish(Envelope.whole(half), depth=20), 'Paint | Primary')

    # Cooling slots either side of the number plate.
    ring = path(bp.front(SLOT), n=110, closed=True, smooth=False)
    inner = ring.mean(0) + (ring - ring.mean(0)) * [.985, .95]
    rows = [tail(ring, 1)[0], tail(ring, 12)[0], tail(inner, 40)[0], tail(inner, 64)[0]]
    car.add('Tail | Slot', _rearward(grid(np.array(rows), wrap_u=True)), 'Trim | Black', both=True)
    car.add('Tail | Slot mesh', expanded_metal(inner, lambda q: tail(q, 30), 19, 8.8, 2.1, 1.9, slack=4), 'Metal | Mesh',
            both=True)
    floor = tail(inner, 62)[0]
    car.add('Tail | Slot back', cap(floor, (0, 1, 0)), 'Trim | Black', both=True)

    # Number plate in its recess.
    corners = path(bp.front(PLATE), n=120, closed=True, smooth=False)
    rows = [tail(corners, 1)[0], tail(corners, 15)[0], tail(corners.mean(0) + (corners - corners.mean(0)) * .02, 15)[0]]
    car.add('Plate | Recess', _rearward(grid(np.array(rows), wrap_u=True)), 'Paint | Primary')
    p, n = tail(bp.front([(0, 592)]), 13)
    tilt = unit(n[0] * [0, 1, 1])
    stand = lambda m: place(m, p[0], tilt)
    car.add('Plate | Board', stand(extrude(rounded_rect(508, 112, 9), 3.2, 1)), 'Trim | Gloss')
    word = text('VEYRON 16.4', 66, .9, .012, .1, 1.12, stretch=.92)
    car.add('Plate | Text', stand(word.move((0, 0, 3.1))), 'Metal | Satin')

    # Raised cipher and the high brake lamp.
    p, n = tail(bp.front([(0, 757)]), 0)
    car.add('Tail | Cipher', place(emblem(102, 7, 1.3), p[0] - n[0] * .6, unit(n[0] * [0, 1, 1])), 'Metal | Brushed')
    x = np.linspace(-212, 212, 60)
    y_edge = np.interp(np.abs(bp.fit_x(x)), *_sorted(bp.plan(bp.WING_REAR)[:, ::-1]))
    p, n = tail.cast.from_above(np.column_stack([x, y_edge + 17]))
    car.add('Tail | High brake lamp', sweep(p + n * .4, rounded_rect(3.6, 13, 1.6, 3), up=n), 'Light | Brake')
    car.add('Tail | High lamp seat', sweep(p - n * .6, rounded_rect(2.4, 17, 1, 2), up=n), 'Rubber | Seal')


def _sorted(p):
    k = np.argsort(p[:, 0])
    return p[k, 0], p[k, 1]


def _rearward(m):
    return m if m.n[:, 1].mean() > -.02 and (m.n[:, 1] >= -.3).mean() > .5 else m.flip()


def lamps(car, shell, tail):
    for k, (x, z, rx, rz) in enumerate(LAMPS):
        c = bp.front([(x, z)])[0]
        p, n = tail([c])
        p, n = p[0], n[0]
        t = np.linspace(0, 2 * np.pi, 72, endpoint=False)

        def disc(scale, sink, dome=0.0):
            xz = c + np.stack([rx * .985 * np.cos(t), rz * .985 * np.sin(t)], 1) * scale
            q, m = tail(xz)
            return q - m * sink + m * dome * (1 - scale ** 2)

        red = np.array([disc(1.0, 5), disc(1.0, 1), disc(.985, -.8, 6), disc(.86, -.8, 6), disc(.70, -.8, 6),
                        disc(.56, -.8, 6), disc(.53, .6, 6)])
        car.add(f'Tail lamp | Red lens {k + 1}', _towards(grid(red, wrap_u=True), n), 'Glass | Red', both=True)
        clear = np.array([disc(.47, -1.2, 6), disc(.30, -1.6, 7), disc(.12, -1.8, 7.4), disc(.01, -1.8, 7.5)])
        car.add(f'Tail lamp | Clear lens {k + 1}', _towards(grid(clear, wrap_u=True), n), 'Glass | Lens', both=True)
        ring = np.array([disc(.545, 9), disc(.54, -2.6, 6), disc(.51, -4, 6), disc(.475, -2.6, 6), disc(.46, 9)])
        car.add(f'Tail lamp | Ring {k + 1}', _towards(grid(ring, wrap_u=True), n), 'Metal | Polished', both=True)
        case = np.array([disc(1.03, .5), disc(1.0, 8), disc(.97, 26), disc(.54, 27)])
        car.add(f'Tail lamp | Case {k + 1}', _towards(grid(case, wrap_u=True), n), 'Metal | Satin', both=True)
        bowl = np.array([disc(s, d) for s, d in ((.46, 6), (.44, 16), (.36, 30), (.22, 39), (.10, 42), (.01, 42.5))])
        car.add(f'Tail lamp | Bowl {k + 1}', _towards(grid(bowl, wrap_u=True), n), 'Metal | Polished', both=True)

        # Diodes sit on staggered rings behind the red lens.
        spots, normals = [], []
        for row, scale in enumerate((.62, .72, .82, .92)):
            count = int(round(2 * np.pi * scale * rx / 9.5))
            a = np.linspace(0, 2 * np.pi, count, endpoint=False) + row * .11
            q, m = tail(c + np.stack([rx * np.cos(a), rz * np.sin(a)], 1) * scale)
            spots.append(q - m * 9)
            normals.append(m)
        diode = lathe([(-3, 2.7), (0, 2.7), (1.8, 1.9), (2.4, 0)], 8, 'z')
        car.add(f'Tail lamp | Diodes {k + 1}', scatter(diode, np.vstack(spots), np.vstack(normals)),
                'Light | Tail' if k == 0 else 'Light | Brake', both=True)
        core = place(lathe([(-2, 13), (3, 12), (6, 8), (7, 0)], 28, 'z'), p - n * 30, n)
        car.add(f'Tail lamp | Core {k + 1}', core, 'Light | Turn' if k == 0 else 'Light | Reverse', both=True)

    # Reflector let into the corner under the fender seam.
    corner = shell.cut('haunch', (shape([(792, 584), (1100, 584), (1100, 549), (792, 549)], 'front'), 1.4),
                       (above(545), 0), (lambda m: 3140 - m.v[:, 1], 0))
    if len(corner.f):
        raised = offset(corner, 1.2)
        car.add('Tail | Reflector', join([raised, hem(raised, .8, 3)]), 'Badge | Enamel', both=True)


def _towards(m, n):
    return m if (m.n @ n).sum() > 0 else m.flip()


def diffuser(car, shell, tail):
    """Black undertray that sweeps up behind the axle, with strakes and a square tailpipe."""
    x = np.linspace(-662, 662, 121)
    top = np.interp(np.abs(x), *_sorted(np.array(SKIRT[1:][::-1])))
    top = np.minimum(top, 446) - 2
    face, _ = tail(bp.front(np.column_stack([x, top])), 10)
    rows = [face]
    for drop, dive in ((3, 26), (30, 46), (80, 62), (130, 98), (172, 170), (205, 275), (238, 420)):
        q = face.copy()
        q[:, 2] = np.maximum(face[:, 2] - drop, 132 + 26 * (1 - drop / 238))
        base, _ = tail(np.column_stack([bp.fit_x(x), np.maximum(q[:, 2], 170)]))
        q[:, 1] = base[:, 1] - dive
        rows.append(q)
    sheet = grid(np.array(rows))
    if sheet.n[:, 1].mean() < 0:
        sheet = sheet.flip()
    car.add('Diffuser | Tray', sheet, 'Trim | Black')
    line_at = np.array(rows)
    # Cheeks that join the ends of the tray to the inner edges of the rear corners.
    edge = shell.corner()
    ring, _ = max(boundary(edge), key=lambda r: len(r[0]))
    seam = edge.v[ring]
    seam = seam[(seam[:, 0] < 680) & (seam[:, 2] < 440)]
    seam = seam[np.argsort(seam[:, 2])]
    side = line_at[:, -1]
    flat = np.vstack([seam[::3, 1:], side[:, 1:], [[side[-1, 1], 168]]])
    x_at = float(side[:, 0].mean())
    cheek = cap(np.column_stack([np.full(len(flat), x_at), flat]), (1, 0, 0))
    car.add('Diffuser | Cheek', cheek.two_sided(1.5), 'Trim | Black', both=True)
    for k, at in enumerate((196, 318, 505)):
        j = int(np.abs(x - at).argmin())
        spine = path(line_at[1:, j], n=30)
        drop = 52 * np.sin(np.pi * np.linspace(0, 1, 30)) ** .7
        lower = spine - np.stack([drop * 0, -drop * .25, drop], 1)
        plate = np.array([spine + [-2.5, 0, 6], lower + [-2.5, 0, 0], lower + [2.5, 0, 0], spine + [2.5, 0, 6]])
        car.add(f'Diffuser | Strake {k + 1}', grid(plate).two_sided(), 'Carbon', both=True)

    # Tailpipe: a rounded square of titanium inside a perforated surround.
    c = np.array([0, float(bp.fit_z(EXHAUST_Z))])
    y0 = tail([c])[0][0, 1]
    ring = lambda w, h, r, y: np.column_stack([rounded_rect(w, h, r, 7), np.zeros(32)])[:, [0, 2, 1]] \
        + [0, y, c[1]]
    pipe = np.array([ring(150, 136, 30, y0 - 90), ring(150, 136, 30, y0 - 6), ring(146, 132, 29, y0 + 1),
                     ring(138, 124, 26, y0 + 3), ring(128, 114, 22, y0 + 1), ring(124, 110, 20, y0 - 8),
                     ring(120, 106, 18, y0 - 160)])
    car.add('Exhaust | Tip', _outwards(grid(pipe[:5], wrap_u=True), (0, y0 - 40, c[1])), 'Metal | Titanium')
    car.add('Exhaust | Bore', _outwards(grid(pipe[4:], wrap_u=True), (0, y0 - 40, c[1])).flip(), 'Metal | Graphite')
    car.add('Exhaust | Dark', cap(pipe[-1], (0, 1, 0)), 'Trim | Black')
    port = path(bp.front(_both(PORT)), n=90, closed=True)
    throat = [tail(port, 2)[0], tail(port, 30)[0], tail(port, 95)[0]]
    car.add('Exhaust | Throat', _outwards(grid(np.array(throat), wrap_u=True), (0, y0 - 40, c[1])).flip(), 'Trim | Black')
    net = expanded_metal(port, lambda q: (np.column_stack([q[:, 0], np.full(len(q), y0 - 34), q[:, 1]]),
                                          np.tile([0, 1., 0], (len(q), 1))), 9, 5.5, 1.3, 1.1, slack=3)
    car.add('Exhaust | Surround mesh', net, 'Metal | Mesh')
    side = lathe([(-80, 30), (0, 30), (3, 28.5), (2, 26), (-70, 25)], 40, 'y')
    stubs = [side.turn(np.diag([1.35, 1, .92])).move((s * 255, float(bp.fit_y(3425)), float(bp.fit_z(306)))) for s in (1, -1)]
    car.add('Exhaust | Hidden outlets', join(stubs), 'Metal | Titanium')


def _outwards(m, centre):
    return m if ((m.v - centre) * m.n).sum() > 0 else m.flip()


# Wing -----------------------------------------------------------------------------------

def wing(car, shell, tail):
    car.joint('WingLift', pivot=tuple(bp.fit([(WING_REST[1], 0, WING_REST[2])])[0]), axis=tuple(unit(STRUT)),
              kind='slide', travel=(0, 262), label='Rear wing')
    # The wing tilts about the pins at the head of its struts.
    pin = strut_head(tail) + [0, 0, -62]
    car.joint('WingTilt', parent='WingLift', pivot=(0, pin[1], pin[2]), axis=(-1, 0, 0), kind='hinge', travel=(0, 55),
              label='Wing angle')
    # Hinged along its front edge, so the trailing lip stands up behind the wing.
    car.joint('Spoiler', pivot=tuple(bp.fit([(3246, 0, 872)])[0]), axis=(1, 0, 0), kind='hinge', travel=(0, 58),
              label='Rear spoiler')
    skin = shell.wing()
    top, under = slab(skin, 25, 60)
    car.add('Wing | Top', join([top, hem(top, .9, 0)]), 'Paint | Primary', 'WingTilt')
    car.add('Wing | Underside', under, 'Carbon', 'WingTilt')

    # The spoiler lies under the wing's trailing edge when stowed.
    curve = path(bp.plan([*[(y, x) for y, x in bp.WING_REAR[:7]]]), n=70)
    full = np.vstack([curve[::-1] * [1, -1], curve[1:]])
    rear = np.column_stack([full[:, 1], full[:, 0] - 5])
    t = unit(np.gradient(rear, axis=0))
    inward = np.stack([t[:, 1], -t[:, 0]], 1)
    inward *= np.sign((inward @ [0, -1]))[:, None]
    span = np.interp(np.abs(rear[:, 0]), [0, 300, 480, 560], [138, 128, 92, 22])
    rows = []
    for w, sink in ((0, 27), (.25, 28), (.5, 30), (.75, 33), (1, 38)):
        xy = rear + inward * (span * w)[:, None]
        p, n = tail.cast.from_above(xy)
        rows.append(p - n * sink)
    sheet = grid(np.array(rows))
    sheet = sheet if sheet.n[:, 2].mean() > 0 else sheet.flip()
    a, b = slab(sheet, 7, 20)
    car.add('Spoiler | Blade', join([a, b]), 'Trim | Gloss', 'Spoiler')

    well(car, shell, tail)
    struts(car, tail)


def well(car, shell, tail):
    """Painted-black recess under the wing, open below to the titanium silencer."""
    ring = np.vstack([bp.plan(bp.WING_FRONT[:5]), bp.plan(bp.WING_REAR[::-1])])
    half = path(ring, n=140, closed=False, smooth=False)
    loop = np.vstack([half[:, ::-1], (half[::-1] * [1, -1])[:, ::-1]])
    loop = path(loop, n=220, closed=True, smooth=False)
    p, n = shell_top(shell, loop)
    centre = np.array([0, float(bp.fit_y(3190)), 0])
    rows = [p - n * 3, p - n * 14]
    for scale, z in ((.985, 780), (.97, 640), (.95, 560)):
        q = centre + (p - centre) * [scale, scale, 0]
        q[:, 2] = np.minimum(z, p[:, 2] - 40)
        rows.append(q)
    car.add('Wing well | Walls', _outwards(grid(np.array(rows), wrap_u=True), (0, centre[1], 750)).flip(), 'Trim | Black')
    # The floor is open over the silencer, which rises through it.
    gap = np.column_stack([rounded_rect(836, 172, 30, centre=(0, 3190)), np.full(28, 560.0)])
    car.add('Wing well | Floor', cap(np.column_stack([rows[-1][:, :2], np.full(len(p), 560.0)]), (0, 0, 1), [gap[::-1]]),
            'Trim | Black')
    silencer(car, tail)
    # Radiator mesh across the front of the well.
    face = bp.front([(-430, 905), (430, 905), (430, 742), (-430, 742)])
    y = float(bp.fit_y(3052))
    net = expanded_metal(face, lambda q: (np.column_stack([q[:, 0], y - 30 + 26 * (np.abs(q[:, 0]) / 430) ** 2 * -1,
                                                           q[:, 1]]), np.tile([0, 1., 0], (len(q), 1))),
                         21, 9.5, 2.3, 2.1, slack=1)
    car.add('Wing well | Mesh', net, 'Metal | Mesh')


# Bodies of the silencer: half length, centre along the car, centre height, half depth, half height, squareness.
CHAMBERS = {'Box': (326, 3036, 446, 92, 80, 3.6), 'Drum': (396, 3190, 520, 76, 90, 2.0)}


def silencer(car, tail):
    """Titanium silencer: a flat box in front, and behind and above it the drum that both pipes feed."""
    foil, dashes, bands, ribs = [], [], [], []
    for name, (half, y, z, deep, high, power) in CHAMBERS.items():
        section = ellipse(1, 1, 96, power=power)
        stations = [(-half, .80), (-half + 3, .90), (-half + 9, .965), (-half + 20, 1), (-7, 1), (-5, .972), (5, .972), (7, 1),
                    (half - 20, 1), (half - 9, .965), (half - 3, .90), (half, .80)]
        ring = lambda x, k: np.column_stack([np.full(96, x), y + section[:, 0] * deep * k, z + section[:, 1] * high * k])
        rings = np.array([ring(x, k) for x, k in stations])
        foil += [_outwards(grid(rings, wrap_u=True), (0, y, z)), cap(rings[0], (-1, 0, 0)), cap(rings[-1], (1, 0, 0))]
        # Short dashes stamped across the foil in staggered rows.
        line_ = path(ring(0, 1)[:, 1:], step=1.0, closed=True, smooth=False)
        around_ = len(line_)
        rows = max(int(around_ / 66), 8)
        pill = extrude(rounded_rect(36, 8.4, 4, 2), 2.4, 1.6, 1)
        for c, x in enumerate(np.arange(-half + 36, half - 30, 29.0)):
            if min(abs(x), abs(abs(x) - half * .5)) < 21:
                continue
            for r in range(rows):
                k = int((r + .5 * (c % 2)) / rows * around_) % around_
                # Nothing is stamped where the two bodies touch.
                if (name == 'Box' and line_[k, 0] > 3100) or (name == 'Drum' and line_[k, 0] < 3136 and line_[k, 1] < 536):
                    continue
                along_ = unit(line_[(k + 3) % around_] - line_[k - 3])
                out = np.array([0, along_[1], -along_[0]])
                out = out * np.sign(out[1:] @ (line_[k] - (y, z)))
                dashes.append(place(pill, np.array([x, *line_[k]]) - out * .5, out, (1, 0, 0)))
        for x in (-half * .5, half * .5):
            hoop = np.column_stack([np.full(96, x), ring(x, 1)[:, 1:]])
            up = np.column_stack([np.zeros(96), section * (deep, high)])
            bands.append(sweep(hoop, [(-12, 0), (12, 0), (12, 2.6), (-12, 2.6)], closed=True, up=unit(up)))
    half, y, z, deep, high, _ = CHAMBERS['Box']
    for sx in (1, -1):
        ribs += [box((5, 9, 58), 2, 1).turn(rotation((1, 0, 0), a)).move((sx * (half + 1), y + dy, z + dz)) for a, dy, dz in ((-58, 14, 20), (-34, 2, -2), (-12, -14, -20))]
    car.add('Silencer | Body', join([*foil, *ribs]), 'Metal | Titanium')
    car.add('Silencer | Stamping', join(dashes), 'Metal | Titanium')
    car.add('Silencer | Straps', join(bands), 'Metal | Steel')
    half, y, z, *_ = CHAMBERS['Drum']
    sockets = [lathe([(-4, 58), (3, 63), (10, 63), (14, 57), (26, 55)], 44, 'x').turn(np.diag([sx, 1.0, 1])).move((sx * half, y + 4, z)) for sx in (1, -1)]
    tails = [tube(path([(sx * 210, 3080, 384), (sx * 230, 3170, 338), (sx * 252, 3270, 302), (sx * 255, 3350, 299)], n=26), 29, 22) for sx in (1, -1)]
    # Square duct from the box to the tailpipe in the diffuser.
    height = float(bp.fit_z(EXHAUST_Z))
    lip = tail([(0, height)])[0][0, 1]
    spout = sweep(np.array([(0, 3090, height), (0, lip - 118, height)]), rounded_rect(142, 128, 26, 4), up=(0, 0, 1), caps=False)
    car.add('Silencer | Pipes', join([*sockets, *tails, spout]), 'Metal | Titanium')


def shell_top(shell, xy):
    half = shell.sheet['rear']
    return Caster(half, half.mirror()).from_above(xy)


def strut_head(tail):
    """Seat of the left bracket under the wing skin."""
    foot, head = bp.fit([(3096, 355, 640)])[0], bp.fit([(3172, 355, 862)])[0]
    y = (foot + unit(STRUT) * ((head - foot) @ unit(STRUT)))[1] + 10
    return np.array([355, y, tail.cast.from_above([(355, y)])[0][0, 2] - 31])


def struts(car, tail):
    """Twin rams a side: a fat guide tube with a slim hydraulic cylinder behind it."""
    d = unit(STRUT)
    foot, head = bp.fit([(3096, 355, 640)])[0], bp.fit([(3172, 355, 862)])[0]
    head = foot + d * ((head - foot) @ d)
    back = np.array([0, 62, -18.0])
    n = d
    put = lambda m, at: m.turn(frame(n, (0, 1, 0))).move(at)
    length = np.linalg.norm(head - foot)
    guide = lathe([(0, 0), (0, 27), (length - 6, 27), (length, 24), (length, 17)], 40, 'z')
    ram = lathe([(0, 0), (0, 19), (length - 46, 19), (length - 44, 21), (length - 30, 21), (length - 28, 17),
                 (length - 26, 9)], 32, 'z')
    web = box((14, 60, length - 60), 3, 2, (0, -34, length / 2 - 20))
    fixed = join([put(guide, foot), put(ram, foot + back), put(web.turn(rotation((0, 0, 1), 180)), foot)])
    car.add('Wing strut | Cylinder', fixed, 'Metal | Satin', both=True)
    reach = 330
    rod = lathe([(-reach, 0), (-reach, 16), (0, 16)], 32, 'z')
    slim = lathe([(-reach, 0), (-reach, 7.5), (-6, 7.5)], 24, 'z')
    car.add('Wing strut | Rod', join([put(rod, head), put(slim, head + back)]), 'Metal | Polished', 'WingLift', both=True)
    # Perforated screen between the rams. It slides up out of the well with the wing.
    side = np.array([0, d[2], -d[1]])
    screen = [(-312, -262), (312, -262), (312, -14), (-312, -14)]
    middle = (foot + d * ((head - foot) @ d)) * [0, 1, 1] - side * 6
    lay = lambda q: (middle + q[:, :1] * [1, 0, 0] + q[:, 1:] * d, np.tile(side, (len(q), 1)))
    car.add('Wing strut | Screen', expanded_metal(screen, lay, 18, 8.5, 2.2, 2.0, slack=1), 'Metal | Satin', 'WingLift')
    rim = [lay(np.array([q], float))[0][0] for q in screen]
    car.add('Wing strut | Screen frame', tube(np.array(rim), 4.5, 10, closed=True), 'Metal | Satin', 'WingLift')
    # Triangular bracket, cut out in the middle, bolted under the wing.
    plate = [(-58, 0), (70, 6), (80, -4), (12, -74), (-10, -74), (-26, -56), (-62, -14)]
    hole = [(-30, -14), (36, -12), (4, -50), (-10, -48)]
    arm = extrude(rounded(plate, 7), 9, 1.4, holes=[rounded(hole, 6)])
    turn = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0.]])
    at = strut_head(tail)
    arms = [arm.turn(turn).move(at + [dx, 0, 0]) for dx in (-22, 13)]
    pins = [lathe([(-26, 0), (-26, 8), (26, 8), (26, 0)], 20, 'x').move(at + [0, y, z]) for y, z in ((0, -62), (62, -8))]
    car.add('Wing strut | Bracket', join([*arms, *pins, box((56, 134, 9), 2, 1, at + [0, 6, 3])]), 'Metal | Satin',
            'WingTilt', both=True)


def build(car, shell):
    tail = Tail(shell)
    fascia(car, shell, tail)
    lamps(car, shell, tail)
    diffuser(car, shell, tail)
    wing(car, shell, tail)
