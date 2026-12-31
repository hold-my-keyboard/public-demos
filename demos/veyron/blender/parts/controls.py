"""What the driver touches: wheel, paddles, stalks, gear lever, switches, keys and pedals."""
import numpy as np

from kernel.curves import ellipse, path, rounded, soften, unit
from kernel.mesh import grid, join
from kernel.solids import box, cap, extrude, frame, lathe, place, rotation, rounded_rect, sweep, text, tube

from .fittings import ringed
from .kit import emblem
from .surfaces import box_uv

WHEEL = np.array([393.0, 806.0, 768.0])
WHEEL_AXIS = unit([0, .954, .30])


def steering(car):
    """Three turned spokes like telescopes, a dished hub in leather and paddles behind the upper two."""
    turn = frame(WHEEL_AXIS, (0, 0, 1))
    put = lambda m: m.turn(turn).move(WHEEL)
    car.joint('Steering', pivot=tuple(WHEEL), axis=tuple(WHEEL_AXIS), kind='hinge', travel=(-220, 220), label='Steering wheel')
    t = np.linspace(0, 2 * np.pi, 180, endpoint=False)
    near = lambda at, wide: np.exp(-(np.degrees(np.arccos(np.clip(np.cos(t - np.radians(at)), -1, 1))) / wide) ** 2)
    # Fuller where the thumbs rest above the spokes, slimmer at the foot.
    grip = 1 + .15 * near(24, 13) + .15 * near(156, 13) + .06 * near(0, 9) + .06 * near(180, 9) - .05 * near(270, 26)
    ring = np.column_stack([171 * np.cos(t), 171 * np.sin(t), np.zeros(180)])
    rim = sweep(ring, ellipse(16, 17.5, 28, power=2.2), closed=True, up=(0, 0, 1), scale=grip, sharp=80)
    car.add('Steering | Rim', put(rim.copy(uv=rim.uv * [1.1, 1.1])), 'Leather | Dark', 'Steering')
    # Baseball stitch along the inner edge, and four joins across the leather.
    stitches = []
    for k, a in enumerate(np.linspace(0, 2 * np.pi, 190, endpoint=False)):
        fat = np.interp(a, t, grip)
        q = np.array([(171 - 16.2 * fat) * np.cos(a), (171 - 16.2 * fat) * np.sin(a), 0])
        lean = rotation((np.cos(a), np.sin(a), 0), 24 if k % 2 else -24)
        stitches.append(box((1.3, 1.3, 7.5), .3, 0).turn(lean).move(q))
    car.add('Steering | Stitching', put(join(stitches)), 'Leather | Stitch', 'Steering')
    joins = []
    for at in (38, 142, 218, 322):
        a, fat = np.radians(at), np.interp(np.radians(at), t, grip)
        loop = ellipse(16.1 * fat, 17.6 * fat, 40, power=2.2)
        out, up = np.array([np.cos(a), np.sin(a), 0]), np.array([0, 0, 1.0])
        joins.append(tube(np.array([out * (171 + p[0]) + up * p[1] for p in loop]), .8, 6, closed=True))
    car.add('Steering | Joins', put(join(joins)), 'Trim | Black', 'Steering')

    # Hub: a polished cone in three steps around a leather disc.
    hub = lathe([(-58, 50), (-50, 64), (-34, 66), (-30, 72), (-12, 75), (-8, 78), (4, 78), (10, 74), (12.5, 68), (12.5, 61), (9, 58), (5, 57)], 96, 'z')
    car.add('Steering | Hub', put(hub), 'Metal | Polished', 'Steering')
    car.add('Steering | Groove', put(lathe([(-9.5, 76.4), (-9.5, 78.3), (-7.2, 78.3), (-7.2, 76.4)], 96, 'z')), 'Trim | Black', 'Steering')
    pad = lathe([(3, 57), (8, 56), (12, 50), (14.4, 36), (15.4, 18), (15.6, 0)], 72, 'z')
    car.add('Steering | Pad', put(pad), 'Leather | Dark', 'Steering')
    car.add('Steering | Pad seam', put(lathe([(9.8, 53.4), (10.8, 54.4), (11.4, 53)], 90, 'z')), 'Leather | Stitch', 'Steering')
    car.add('Steering | Cipher', put(emblem(48, 2.6, .5).move((0, 0, 14.6))), 'Metal | Polished', 'Steering')

    spokes, grooves, tabs = [], [], []
    # Radius along each spoke: a cup on the hub, a slim barrel, a collar and a sleeve under the leather.
    barrel = [(58, 24), (74, 24), (78, 21), (86, 17), (112, 15.5), (114, 18.5), (118, 20), (138, 20), (142, 18), (156, 17), (160, 14)]
    for at in (0, 180, 270):
        spin = rotation((0, 0, 1), at)
        flat = np.diag([1, 1, .82]) if at != 270 else np.diag([1, 1.12, .80])
        spokes.append(lathe(barrel, 40, 'x', sharp=20).turn(flat).turn(spin).move((0, 0, -9)))
        grooves += [lathe([(r - .9, q), (r - .9, q + .5), (r + .9, q + .5), (r + .9, q)], 40, 'x').turn(flat).turn(spin).move((0, 0, -9)) for r, q in ((116.4, 19.3), (140, 19.0))]
        side = {0: 1, 180: -1, 270: 1}[at]
        lug = extrude(rounded(np.array([(-12, -7), (12, -7), (9, 9), (-9, 9)], float), 4), 9, 2.4, 2)
        place_ = np.array([97.0, side * 17 if at != 270 else 19, -4])
        tabs.append(lug.turn(rotation((0, 0, 1), 0 if side > 0 else 180)).move(place_).turn(spin))
    car.add('Steering | Spokes', put(join(spokes)), 'Metal | Polished', 'Steering')
    car.add('Steering | Spoke grooves', put(join(grooves)), 'Trim | Black', 'Steering')
    car.add('Steering | Thumb switches', put(join(tabs)), 'Metal | Satin', 'Steering')
    paddles, signs = [], []
    for sx in (1, -1):
        blade = rounded(np.array([(80, -12), (84, 13), (108, 29), (133, 32), (145, 25), (138, 6), (128, -14)], float) * [sx, 1], 8)
        paddles.append(extrude(blade[::sx], 6, 1.8, 2).move((0, 0, -46)))
        paddles.append(box((34, 14, 14), 4, 2, (sx * 76, 0, -44)))
        signs.append(box((7.5, 1.7, .8), .3, 1, (sx * 125, 25.4, -39.8)))
        if sx < 0:      # The driver's right hand shifts up.
            signs.append(box((1.7, 7.5, .8), .3, 1, (sx * 125, 25.4, -39.8)))
    car.add('Steering | Paddles', put(join(paddles)), 'Metal | Polished', 'Steering')
    car.add('Steering | Paddle signs', put(join(signs)), 'Trim | Black', 'Steering')
    column(car, put)


def column(car, put):
    """Fixed shroud with its two stalks and the reach adjuster."""
    shroud = lathe([(-230, 58), (-120, 66), (-62, 68), (-56, 62), (-56, 0)], 48, 'z').turn(np.diag([1, .82, 1]))
    car.add('Column | Shroud', put(shroud), 'Leather | Dark')
    car.add('Column | Shroud seam', put(tube([(66.5, -8, -224), (68, -8, -120), (69, -8, -66)], 1.1, 6)), 'Trim | Black')
    stalks, tips, marks = [], [], []
    for sx, dy in ((1, 14), (-1, 14)):
        stalks.append(tube(path([(sx * 58, dy, -76), (sx * 112, dy + 10, -72), (sx * 146, dy + 14, -66)], n=14), 6, 16))
        stand = frame((sx, .1, .16), (0, 0, 1))
        tips.append(lathe([(0, 9), (2, 12), (9, 12), (10, 10.6), (12, 10.6), (13, 12), (36, 12), (39, 10), (40, 6), (40, 0)], 32, 'z', sharp=24).turn(stand).move((sx * 142, dy + 14, -67)))
        marks.append(lathe([(40.2, 4), (40.6, 4), (40.6, 0)], 16, 'z').turn(stand).move((sx * 142, dy + 14, -67)))
    car.add('Column | Stalks', put(join(stalks)), 'Trim | Black')
    car.add('Column | Stalk tips', put(join(tips)), 'Metal | Polished')
    car.add('Column | Stalk marks', put(join(marks)), 'Trim | Black')
    lever = [tube(path([(-20, -54, -96), (-20, -78, -84), (-20, -96, -58)], n=12), [6, 5.4, 5, 5, 5, 5, 5, 5.4, 6, 7, 7.4, 6], 14)]
    car.add('Column | Adjuster', put(join(lever)), 'Metal | Satin')


def shifter(car, c):
    """Winged plate with a strip of keys down each side, a wide collar and a slim lever with a sloping top."""
    s = 552
    wings = np.array([(68, 45), (91, 24), (82, -8), (56, -38), (28, -48), (-28, -48), (-56, -38), (-82, -8), (-91, 24), (-68, 45)], float)[::-1]
    shield = soften(wings, [15, 24, 34, 26, 30, 30, 26, 34, 24, 15], 160, 26)
    car.add('Shifter | Plate', c.wrap(extrude(shield, 4.4, 2.2, 3), 0, s), 'Metal | Brushed')
    keys, gaps, marks = [], [], []
    for sx in (1, -1):
        # The strip follows the edge of the wing and splits into two keys.
        upper = np.array([(59, 40), (67, 40), (85.5, 22), (82, 6), (66, 6), (68, 21)], float)
        lower = np.array([(65.5, 3), (81, 3), (77, -9), (56, -33), (46, -26), (61, -8)], float)
        strip = np.array([(57.5, 41.5), (68, 41.5), (87, 23), (78.5, -10), (56, -35), (44, -26), (59.5, -7), (66.5, 21)], float)
        side = lambda ring: (ring * [sx, 1])[::sx]
        gaps.append(c.wrap(extrude(soften(side(strip)[::-1], 5, 110, 8), .5), 0, s, 4.1))
        keys += [c.wrap(extrude(soften(side(k)[::-1], 4, 90, 8), 1.6, .7, 2), 0, s, 4.4) for k in (upper, lower)]
        # Two small rockers in the upper key, each in a dark well.
        marks += [c.wrap(extrude(rounded_rect(5, 12, 1.6, 3, (sx * x, 20)), .5), 0, s, 6.0) for x in (71.6, 78.4)]
        keys += [c.wrap(box((3.2, 5.2, 2.4), .7, 2, (sx * x, 22.6, 0)), 0, s, 6.9) for x in (71.6, 78.4)]
        marks.append(c.wrap(text('ESP' if sx > 0 else 'P', 4.4, .2, .01, 0, 1.05, resolution=1), sx * 68, s + 9, 6.0))
    slots = [c.wrap(box((25, 2.6, .5), .2, 1, (-28, y, 0)), 0, s, 4.4) for y in (37, 31.5, 26)]
    car.add('Shifter | Pockets', join(gaps), 'Trim | Black')
    car.add('Shifter | Keys', join(keys), 'Metal | Satin')
    car.add('Shifter | Key marks', join([*marks, *slots]), 'Trim | Black')
    low = s + 12
    car.add('Shifter | Collar', c.bend(lathe([(-2, 48), (5, 48), (9, 46), (11, 41), (10, 37), (6, 35)], 80, 'z'), 0, low, 3), 'Metal | Polished')
    car.add('Shifter | Collar gap', c.bend(lathe([(6, 35.4), (3, 34.6), (3, 30)], 64, 'z'), 0, low, 3), 'Trim | Black')
    car.add('Shifter | Bell', c.bend(lathe([(3, 31), (8, 30), (13, 25), (18, 18), (21, 14)], 64, 'z', sharp=60), 0, low, 3), 'Metal | Polished')
    p, _ = c(np.array([[0, low]]), 8)
    car.joint('Shifter', pivot=tuple(p[0]), axis=(1, 0, 0), kind='hinge', travel=(-9, 9), label='Gear lever')
    lean = unit([0, .05, 1])
    stem = lathe([(0, 12), (16, 12), (18, 14), (24, 14), (26, 12), (40, 11.6)], 32, lean, p[0])
    car.add('Shifter | Stem', stem, 'Metal | Polished', 'Shifter')
    t = np.linspace(0, 1, 34)
    spine = p[0] + lean * (36 + 88 * t)[:, None] + np.column_stack([np.zeros(34), -9 * np.sin(np.pi * t * .9), np.zeros(34)])
    wide = np.interp(t, [0, .08, .4, .8, 1], [12, 14.6, 14.2, 15.4, 14.8])
    deep = np.interp(t, [0, .08, .4, .8, 1], [13, 18.4, 17.4, 20, 20.4])
    grip = sweep(spine, ellipse(1, 1, 40, power=2.3), up=(0, 1, 0), scale=np.stack([wide, deep], 1))
    # The top is cut at a slope that faces the driver, and closed with a long metal oval.
    a = np.linspace(0, 2 * np.pi, 64, endpoint=False)
    oval = np.stack([np.sign(np.cos(a)) * np.abs(np.cos(a)) ** (2 / 2.3), np.sign(np.sin(a)) * np.abs(np.sin(a)) ** (2 / 2.3)], 1)
    face, down = unit([0, .62, .785]), unit([0, .785, -.62])
    foot = spine[-1] + np.column_stack([oval[:, 0] * wide[-1], oval[:, 1] * deep[-1], np.zeros(64)])
    level = lambda k, up: spine[-1] + lean * 17.5 + oval[:, :1] * [14.8 * k, 0, 0] + oval[:, 1:] * down * (26 * k) + face * up
    neck = grid(np.array([foot, foot * .5 + level(1, 0) * .5, level(1, 0)]), wrap_u=True)
    outwards = lambda m, middle: m if ((m.v - middle) * m.n).sum() > 0 else m.flip()
    car.add('Shifter | Grip', box_uv(join([grip, outwards(neck, spine[-1] + lean * 9)]), 90), 'Leather | Dark', 'Shifter')
    rim = grid(np.array([level(1.0, -1.5), level(1.03, 1.2), level(.99, 3.4), level(.90, 3.8), level(.83, 2.0)]), wrap_u=True)
    rim = rim if (rim.n @ face).sum() > 0 else rim.flip()
    car.add('Shifter | Crown', rim, 'Metal | Polished', 'Shifter')
    pad = grid(np.array([level(.84, 1.9), level(.6, 2.8), level(.3, 3.2), level(.01, 3.3)]), wrap_u=True)
    car.add('Shifter | Crown pad', pad if (pad.n @ face).sum() > 0 else pad.flip(), 'Metal | Satin', 'Shifter')
    # A sliver of polished metal runs down the driver's side, a seam down the other.
    k = slice(3, 29)
    inlay = spine[k] + np.column_stack([np.zeros(26), deep[k] - .5, np.zeros(26)])
    thin = np.interp(np.linspace(0, 1, 26), [0, .15, .6, 1], [.6, 4.2, 5.2, .8])
    car.add('Shifter | Inlay', sweep(inlay, ellipse(1, 1, 14), up=(0, 1, 0), scale=np.stack([thin, np.full(26, 1.2)], 1)), 'Metal | Polished', 'Shifter')
    car.add('Shifter | Seam', tube(spine[1:-1] - np.column_stack([np.zeros(32), deep[1:-1] + .2, np.zeros(32)]), .8, 6), 'Leather | Stitch', 'Shifter')


def switches(car, dash):
    """Light switch on the dashboard, and the lock for the second key that frees 407 km/h."""
    p, n = dash.cast([(618, 1500, 706)], (0, -1, 0))
    put = lambda m: place(m, p[0], n[0])
    car.add('Light switch | Bezel', put(lathe([(-6, 34), (4, 34), (7.5, 32), (8, 28), (4, 26), (2, 25)], 64, 'z')), 'Metal | Polished')
    car.add('Light switch | Face', put(cap(np.column_stack([ellipse(26, 26, 48), np.full(48, 2.4)]), (0, 0, 1))), 'Trim | Black')
    a = np.linspace(0, 2 * np.pi, 90, endpoint=False)
    flute = (16 - .9 * (np.sin(a * 15) > .3))[:, None] * np.column_stack([np.cos(a), np.sin(a)])
    car.add('Light switch | Knob', put(join([extrude(flute, 15, 1.6, 2).move((0, 0, 2)), box((3.2, 25, 8), 1.4, 2, (0, 0, 18))])), 'Metal | Satin')
    signs = [text('0', 5, .2).move((-13.5, 17, 2.5)), text('A', 5, .2).move((0, 21, 2.5)),
             join([lathe([(0, 1.6), (.4, 1.6), (.4, 0)], 14, 'z').move((14, 16.5, 2.5)),
                   *[box((1.8, .5, .4), .1, 1).turn(rotation((0, 0, 1), q)).move((14 + 3.1 * np.cos(np.radians(q)), 16.5 + 3.1 * np.sin(np.radians(q)), 2.7)) for q in range(0, 360, 60)]]),
             join([box((4.2, .6, .4), .1, 1, (20.6, y, 2.7)) for y in (-3, -.8, 1.4)])]
    car.add('Light switch | Signs', put(join(signs)), 'Dial | Mark')
    # Lock on the inner face of the sill, left of the driver's seat, with its key in place.
    at, face = np.array([748.0, 1012, 262]), np.array([-1.0, 0, .35])
    lock = [lathe([(-4, 26), (3, 26), (5, 24), (5, 14), (3, 12), (3, 0)], 48, 'z')]
    car.add('Speed key | Lock', place(join(lock), at, face), 'Metal | Polished')
    key = [box((3, 11, 22), .8, 1, (0, 0, 14)), extrude(rounded(np.array([(-13, -8), (13, -8), (15, 10), (0, 18), (-15, 10)], float), 6), 5, 1.4, 2, holes=[ellipse(3.4, 3.4, 16, (0, 10))])
           .turn(np.array([[0, 0, 1.0], [1, 0, 0], [0, 1, 0]])).move((-2.5, 0, 30))]
    car.add('Speed key | Key', place(join(key), at, face), 'Metal | Satin')
    car.add('Speed key | Cipher', place(emblem(9, .6, .1).turn(np.array([[0, 0, 1.0], [1, 0, 0], [0, 1, 0]])).move((2.6, 0, 35)), at, face), 'Badge | Enamel')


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
    # Drainage holes through the aluminium.
    holes = [lay(lathe([(0, 3.4), (.5, 3.4), (.5, 0)], 14, 'z').move((x, y, 9.0)), (306, 330, 372), -56) for x in (-8, 6) for y in (-46, -22, 2, 26, 50)]
    holes += [lay(lathe([(0, 3.4), (.5, 3.4), (.5, 0)], 14, 'z').move((x, y, 9.0)), (412, 338, 398), -58) for x, y in ringed(6, 11)]
    car.add('Pedals | Holes', join(holes), 'Trim | Black')
    car.add('Pedals | Pads', join(pads), 'Metal | Satin')
    car.add('Pedals | Rubber', join(rubber), 'Rubber | Seal')
    car.add('Pedals | Arms', join(arms), 'Metal | Cast')
