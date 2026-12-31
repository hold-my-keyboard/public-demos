"""Plumbing shared by the engine bay: clamps, couplings, flanges, connectors, chains and belts."""
import numpy as np

from kernel.curves import chord, ellipse, path, rounded, unit
from kernel.mesh import join
from kernel.solids import box, extrude, frame, lathe, place, rounded_rect, sweep, tube

from .kit import bolt


def along(p, share):
    """Point and direction at a share of a path's length."""
    p = np.asarray(p, float)
    s = chord(p)
    at = share * s[-1]
    here = np.array([np.interp(at, s, c) for c in p.T])
    ahead = np.array([np.interp(min(at + 1, s[-1]), s, c) for c in p.T])
    behind = np.array([np.interp(max(at - 1, 0), s, c) for c in p.T])
    return here, unit(ahead - behind)


def band(at, axis, r, w=9.0, up=(0, 0, 1)):
    """Worm-drive hose clip."""
    ring = lathe([(-w / 2, r - 1), (-w / 2, r + 1.6), (w / 2, r + 1.6), (w / 2, r - 1)], 32, 'z')
    screw = [box((16, 7, w + 2), 1.5, 1, (0, r + 4, 0)), lathe([(0, 3.6), (7, 3.6), (7, 0)], 10, 'x', (8, r + 4.5, 0))]
    return join([ring, *screw]).turn(frame(axis, up)).move(at)


def vband(at, axis, r, up=(0, 0, 1)):
    """Wedge clamp of a hot joint, with its T-bolt."""
    ring = lathe([(-9, r), (-9, r + 3), (-4, r + 10), (4, r + 10), (9, r + 3), (9, r)], 40, 'z')
    lugs = [box((7, 18, 14), 1.5, 1, (dx, r + 15, 0)) for dx in (-9, 9)]
    shank = tube([(-20, r + 17, 0), (24, r + 17, 0)], 3, 10)
    nut = lathe([(0, 6), (7, 6), (7, 0)], 6, 'x', (13, r + 17, 0))
    return join([ring, *lugs, shank, nut]).turn(frame(axis, up)).move(at)


def sleeve(points, r, n=24):
    """Rubber coupling that swells over the pipe ends."""
    p = path(points, n=n)
    t = np.linspace(0, 1, n)
    swell = 1 + .05 * np.exp(-((t - .5) / .16) ** 2) - .03 * (np.exp(-((t - .14) / .05) ** 2) + np.exp(-((t - .86) / .05) ** 2))
    return tube(p, r * swell, 24)


def clipped(points, r, n=24, up=(0, 0, 1)):
    """A sleeve and its two clips, as (rubber, metal)."""
    p = path(points, n=n)
    ends = [along(p, f) for f in (.14, .86)]
    return sleeve(points, r, n), join([band(a, d, r * .975, up=up) for a, d in ends])


def ringed(count, radius, start=0.0):
    a = np.radians(start) + np.linspace(0, 2 * np.pi, count, endpoint=False)
    return np.column_stack([radius * np.cos(a), radius * np.sin(a)])


def hull(points):
    """Counter-clockwise convex outline of planar points."""
    p = np.unique(np.round(np.asarray(points, float), 6), axis=0)
    turn = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    halves = []
    for q in (p, p[::-1]):
        chain = []
        for v in q:
            while len(chain) > 1 and turn(chain[-2], chain[-1], v) <= 1e-9:
                chain.pop()
            chain.append(v)
        halves += chain[:-1]
    return np.array(halves)


def plug(at, axis, size=(20, 13, 24), up=(0, 0, 1)):
    """Moulded electrical connector with a locking tab."""
    w, h, d = size
    parts = [box((w, h, d), 1.6, 1, (0, 0, d / 2)), box((w * .45, 3, d * .7), .8, 1, (0, h / 2 + 1.5, d * .45)),
             lathe([(d, h * .42), (d + 7, h * .36), (d + 7, 0)], 14, 'z')]
    return join(parts).turn(frame(axis, up)).move(at)


def wire(points, r=3.2, n=30, sides=8):
    return tube(path(points, n=n), r, sides)


def ribbed(points, r, ribs, n=None, sides=14):
    """Corrugated conduit."""
    n = n or ribs * 4
    p = path(points, n=n)
    return tube(p, r * (1 + .10 * np.cos(np.arange(n) * np.pi / 2)), sides)


def chain(points, axis, pitch=9.5, height=9.0, width=11.0):
    """Closed roller chain: two staggered rows of link plates."""
    loop = path(points, step=1.0, closed=True, smooth=False)
    count = int(round(chord(np.vstack([loop, loop[:1]]))[-1] / pitch / 2)) * 2
    p = path(points, n=count + 1, closed=True, smooth=False)
    mid, d = (p + np.roll(p, -1, 0)) / 2, unit(np.roll(p, -1, 0) - p)
    link = rounded_rect(pitch * 1.5, height, height * .45, 2)
    axis = unit(axis)
    parts = []
    for k, (c, t) in enumerate(zip(mid, d)):
        shift = width / 2 - 1.8 if k % 2 else width / 2 - 4.2
        turn = np.stack([t, np.cross(axis, t), axis], 1)
        parts += [extrude(link, 1.8).turn(turn).move(c + axis * (s - .9)) for s in (-shift, shift)]
    return join(parts)


def around(circles, n=40):
    """Taut loop round a set of (x, z, r) pulleys."""
    return hull(np.vstack([ellipse(r, r, n, (x, z)) for x, z, r in circles]))


def belt(loop, y, width, thick=4.5):
    """Flat belt in a plane across the car."""
    p = path(np.column_stack([loop[:, 0], np.full(len(loop), y), loop[:, 1]]), n=160, closed=True, smooth=False)
    out = p - p.mean(0)
    return sweep(p, [(-width / 2, 0), (width / 2, 0), (width / 2, thick), (-width / 2, thick)], closed=True, up=unit(out - [0, 0, 0]))


def sprocket(r, teeth, thick):
    a = np.linspace(0, 2 * np.pi, teeth * 4, endpoint=False)
    k = np.tile([1.0, 1.0, .88, .88], teeth)
    return extrude(np.column_stack([np.cos(a) * r * k, np.sin(a) * r * k]), thick, .6, 1)


def grooved(r, width, ribs, hub=.36, spokes=0):
    """Ribbed belt pulley around +Z, dished towards its hub."""
    z = np.linspace(-width / 2, width / 2, ribs * 2 + 1)
    rim = [(a, r - (2.2 if k % 2 else 0)) for k, a in enumerate(z)]
    face = [(width / 2, r - 7), (width / 2 - 8, r - 10), (width / 2 - 8, r * hub + 3), (width / 2, r * hub), (width / 2, 0)]
    back = [(-width / 2, 0), (-width / 2, r - 4)]
    parts = [lathe([*back, *rim, *face], 48, 'z', sharp=24)]
    if spokes:
        parts += [lathe([(width / 2 - 8.2, r * .10), (width / 2 - 7.6, r * .10), (width / 2 - 7.6, 0)], 12, 'z').move((x, y, 0))
                  for x, y in ringed(spokes, r * .66)]
    return join(parts)


def canister(r, length, ends=6.0, n=40):
    return lathe([(0, 0), (0, r - ends), (ends, r), (length - ends, r), (length, r - ends), (length, 0)], n, 'z')


def core(size, tubes=14, frame_=14.0):
    """Radiator in the XY plane facing +Z, as (fins, frame): slats inside a tray with two end tanks."""
    w, h, d = size
    fins = [box((w - 2 * frame_, 3.0, d * .8), .4, 1, (0, y, 0)) for y in np.linspace(-h / 2 + frame_, h / 2 - frame_, tubes)]
    backing = box((w - 2 * frame_, h - 2 * frame_, 3), .4, 1)
    rails = [box((w, frame_, d), 3, 1, (0, s * (h - frame_) / 2, 0)) for s in (-1, 1)]
    tanks = [box((frame_ * 1.5, h, d * 1.12), 5, 2, (s * (w / 2 - frame_ * .6), 0, 0)) for s in (-1, 1)]
    return join([*fins, backing]), join([*rails, *tanks])


def fan(r, blades=9):
    """Shrouded fan facing +Z."""
    ring = lathe([(-14, r), (-14, r + 5), (14, r + 5), (14, r)], 48, 'z')
    hub = canister(r * .30, 20, 4, 24).move((0, 0, -8))
    outline = rounded([(r * .26, -9), (r * .96, -20), (r * .98, 4), (r * .28, 9)], 3, 2)
    vane = extrude(outline, 2.4, .5, 1)
    tilt = np.array([[1, 0, 0], [0, .86, -.5], [0, .5, .86]])
    vanes = []
    for a in np.linspace(0, 2 * np.pi, blades, endpoint=False):
        c, s = np.cos(a), np.sin(a)
        vanes.append(vane.turn(tilt).turn(np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])))
    legs = [box((r * 2, 7, 5), 1, 1, (0, 0, -13)).turn(np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]))
            for a in np.radians((20, 80, 140))]
    return join([ring, hub, *vanes, *legs])


def studs(points, normal, r=5.0, h=4.5, n=12, up=(0, 0, 1)):
    return join([place(bolt(r, h, True, n), p, normal, up) for p in points])
