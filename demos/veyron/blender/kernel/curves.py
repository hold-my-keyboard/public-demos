"""C2 splines, arc-length resampling and planar distance fields.

Every length in this package is a millimetre. Car axes follow Blender: X to the
car's left, Y towards the tail with the front axle at zero, Z up from the road.
"""
import numpy as np


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def smoothstep(x, a=0.0, b=1.0):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def chord(points, power=1.0):
    """Cumulative chord length. A power of one half gives centripetal knots."""
    step = np.linalg.norm(np.diff(np.asarray(points, float), axis=0), axis=1)
    return np.r_[0, np.cumsum(np.maximum(step, 1e-9) ** power)]


class Cubic:
    """Interpolating C2 cubic through vector values at increasing knots."""

    def __init__(self, knots, values, closed=False):
        x = np.asarray(knots, float)
        y = np.asarray(values, float)
        self.flat = y.ndim == 1
        if self.flat:
            y = y[:, None]
        n = len(x)
        h = np.diff(x)
        slope = np.diff(y, axis=0) / h[:, None]
        a = np.zeros((n, n))
        b = np.zeros_like(y)
        i = np.arange(1, n - 1)
        a[i, i - 1], a[i, i], a[i, i + 1] = h[:-1], 2 * (h[:-1] + h[1:]), h[1:]
        b[1:-1] = 6 * (slope[1:] - slope[:-1])
        if closed:
            a[0, 0], a[0, 1] = 2 * (h[-1] + h[0]), h[0]
            a[0, -2] += h[-1]
            b[0] = 6 * (slope[0] - slope[-1])
            a[-1, 0], a[-1, -1] = 1, -1
        elif n > 2:
            # Parabolic run-out keeps end curvature instead of flattening it.
            a[0, 0], a[0, 1] = 1, -1
            a[-1, -1], a[-1, -2] = 1, -1
        else:
            a[:] = np.eye(n)
        self.x, self.y, self.h = x, y, h
        self.m = np.linalg.solve(a, b)
        self.closed = closed

    def __call__(self, at, order=0):
        q = np.asarray(at, float)
        shape = q.shape
        q = q.ravel()
        if self.closed:
            q = self.x[0] + np.mod(q - self.x[0], self.x[-1] - self.x[0])
        k = np.clip(np.searchsorted(self.x, q, side='right') - 1, 0, len(self.h) - 1)
        h = self.h[k][:, None]
        t = (q - self.x[k])[:, None]
        s = h - t
        y0, y1, m0, m1 = self.y[k], self.y[k + 1], self.m[k], self.m[k + 1]
        if order == 0:
            r = (m0 * s * s * s + m1 * t * t * t) / (6 * h) + (y0 / h - m0 * h / 6) * s + (y1 / h - m1 * h / 6) * t
        elif order == 1:
            r = (-m0 * s ** 2 + m1 * t ** 2) / (2 * h) + (y1 - y0) / h - (m1 - m0) * h / 6
        else:
            r = (m0 * s + m1 * t) / h
        return r[:, 0].reshape(shape) if self.flat else r.reshape(shape + (self.y.shape[1],))


def monotone(x, y, at):
    """Shape-preserving cubic: never overshoots the samples it passes through."""
    x, y, at = (np.asarray(a, float) for a in (x, y, at))
    h, d = np.diff(x), np.diff(y) / np.diff(x)
    m = np.zeros_like(y)
    if len(x) > 2:
        w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]
        same = d[:-1] * d[1:] > 0
        with np.errstate(divide='ignore', invalid='ignore'):
            m[1:-1] = np.where(same, (w1 + w2) / (w1 / d[:-1] + w2 / d[1:]), 0)
    m[0], m[-1] = d[0], d[-1]
    k = np.clip(np.searchsorted(x, at, side='right') - 1, 0, len(h) - 1)
    t = np.clip((at - x[k]) / h[k], 0, 1)
    a, b = t * t * (3 - 2 * t), t * (1 - t)
    return y[k] * (1 - a) + y[k + 1] * a + h[k] * b * ((1 - t) * m[k] - t * m[k + 1])


def path(points, n=None, step=None, closed=False, smooth=True, power=.5):
    """Uniform arc-length samples along a smooth curve (or a plain polyline)."""
    p = np.asarray(points, float)
    if closed and not np.allclose(p[0], p[-1]):
        p = np.vstack([p, p[:1]])
    if smooth and len(p) > 2:
        t = chord(p, power)
        fine = np.unique(np.concatenate([np.linspace(a, b, 33) for a, b in zip(t[:-1], t[1:])]))
        p = Cubic(t, p, closed)(fine)
    s = chord(p)
    if n is None:
        n = max(2, int(round(s[-1] / step)) + 1)
    at = np.linspace(0, s[-1], n)
    out = np.stack([np.interp(at, s, c) for c in p.T], axis=1)
    return out[:-1] if closed else out


def rounded(corners, radii, steps=6, closed=True):
    """Polygon whose corners are replaced with tangent arcs."""
    c = np.asarray(corners, float)
    radii = np.broadcast_to(np.asarray(radii, float), len(c))
    out = []
    for i, p in enumerate(c):
        if not closed and i in (0, len(c) - 1):
            out.append(p[None])
            continue
        a, b = unit(c[i - 1] - p), unit(c[(i + 1) % len(c)] - p)
        half = np.arccos(np.clip(a @ b, -1, 1)) / 2
        r = radii[i]
        if r <= 0 or half > np.pi / 2 - 1e-3:
            out.append(p[None])
            continue
        reach = r / np.tan(half)
        room = .499 * min(np.linalg.norm(c[i - 1] - p), np.linalg.norm(c[(i + 1) % len(c)] - p))
        if reach > room:
            reach, r = room, room * np.tan(half)
        centre = p + unit(a + b) * r / np.sin(half)
        u, w = unit(p + a * reach - centre), unit(p + b * reach - centre)
        sweep = np.arccos(np.clip(u @ w, -1, 1))
        t = np.linspace(0, 1, steps + 1)[:, None]
        out.append(centre + r * (np.sin((1 - t) * sweep) * u + np.sin(t * sweep) * w) / np.sin(sweep))
    return np.vstack(out)


def soften(corners, radii, n=160, rounds=24):
    """Rounded polygon whose arcs also flow into its sides, like an outline drawn by hand."""
    p = path(rounded(corners, radii), n=n, closed=True, smooth=False)
    for _ in range(rounds):
        p = (np.roll(p, 1, 0) + 2 * p + np.roll(p, -1, 0)) / 4
    return p


def ellipse(rx, ry, n=48, centre=(0, 0), start=0, arc=2 * np.pi, power=2):
    """Ellipse, or a superellipse when power is above two."""
    closed = abs(arc) > 2 * np.pi - 1e-6
    a = start + np.linspace(0, arc, n, endpoint=not closed)
    c, s = np.cos(a), np.sin(a)
    k = 2 / power
    return np.stack([centre[0] + rx * np.sign(c) * np.abs(c) ** k,
                     centre[1] + ry * np.sign(s) * np.abs(s) ** k], axis=1)


def _segments(p, a, b, chunk=40000):
    """Nearest point on a polyline for many query points at once."""
    e = b - a
    ee = np.maximum((e * e).sum(1), 1e-12)
    d2, near, seg = np.empty(len(p)), np.empty_like(p), np.empty(len(p), int)
    for i in range(0, len(p), chunk):
        q = p[i:i + chunk, None]
        t = np.clip(((q - a) * e).sum(2) / ee, 0, 1)
        c = a + t[..., None] * e
        dd = ((q - c) ** 2).sum(2)
        k = dd.argmin(1)
        r = np.arange(len(k))
        d2[i:i + chunk], near[i:i + chunk], seg[i:i + chunk] = dd[r, k], c[r, k], k
    return np.sqrt(d2), near, seg


def polyline_distance(points, line, closed=False):
    """Distance from many points to one polyline, in two or three dimensions."""
    a = np.asarray(line, float)
    b = np.roll(a, -1, 0) if closed else a[1:]
    return _segments(np.asarray(points, float), a if closed else a[:-1], b)[0]


class Outline:
    """Closed planar curve with a signed distance, negative inside."""

    def __init__(self, points, smooth=False, step=4):
        p = np.asarray(points, float)
        self.p = path(p, step=step, closed=True, smooth=smooth) if smooth else p
        self.a, self.b = self.p, np.roll(self.p, -1, axis=0)

    def __call__(self, q):
        q = np.asarray(q, float)
        d, near, _ = _segments(q, self.a, self.b)
        inside = np.zeros(len(q), bool)
        for (ax, ay), (bx, by) in zip(self.a, self.b):
            if ay == by:
                continue
            hit = (ay > q[:, 1]) != (by > q[:, 1])
            inside ^= hit & (q[:, 0] < (bx - ax) * (q[:, 1] - ay) / (by - ay) + ax)
        sign = np.where(inside, -1.0, 1.0)
        return sign * d, unit(q - near) * sign[:, None]


class Divider:
    """Open planar curve splitting the plane, negative on its left-hand side."""

    def __init__(self, points, smooth=True, step=4, reach=4000):
        p = path(points, step=step) if smooth else np.asarray(points, float)
        # Carry both ends far out so queries beyond them still have a side.
        head = p[0] + unit(p[0] - p[1]) * reach
        tail = p[-1] + unit(p[-1] - p[-2]) * reach
        self.p = np.vstack([head, p, tail])

    def __call__(self, q):
        q = np.asarray(q, float)
        a, b = self.p[:-1], self.p[1:]
        d, near, k = _segments(q, a, b)
        e = unit(b - a)
        # Average the two directions at a shared vertex, where either side is ambiguous.
        at_end = np.linalg.norm(near - b[k], axis=1) < 1e-9
        at_start = np.linalg.norm(near - a[k], axis=1) < 1e-9
        t = e[k] + np.where(at_end[:, None], e[np.minimum(k + 1, len(e) - 1)], 0) \
            + np.where(at_start[:, None], e[np.maximum(k - 1, 0)], 0)
        r = q - near
        sign = np.where(t[:, 0] * r[:, 1] - t[:, 1] * r[:, 0] > 0, -1.0, 1.0)
        return sign * d, unit(r) * sign[:, None]
