"""One continuous outer surface for the whole car, from which every panel is cut.

Half the body is a structured grid. Its rows run nose to tail and its columns run
from the centre line down to the sill. The belt row divides an upper sheet (hood,
then roof, side glass and engine deck) from a lower sheet (fender, door, quarter).
The two are smooth across the belt at the hood and the haunch and creased along
the door, where the glass meets the shoulder.
"""
import numpy as np

from kernel.curves import Cubic, chord, monotone, smoothstep, unit
from kernel.mesh import Mesh, grid, join, slope

from . import blueprint as bp
from .fairing import fair as fair_surface

STEP = 12.0        # The spacing that the station counts below refer to.
GLASS_RADIUS = 800.0
LOWER = (*map(bp.tail_row, (bp.BELT, bp.CREST, bp.SHOULDER, bp.FLANK)), bp.WAIST, bp.DOOR_FOOT, bp.SILL)
HOOD_FRACTIONS = (.17, .34, .51, .68, .85)


class Row:
    """A long feature curve sampled by arc length between named stations."""

    def __init__(self, raw):
        p = bp.fit(raw)
        t = chord(p, .5)
        fine = np.linspace(0, t[-1], 4000)
        self.p = Cubic(t, p)(fine)
        self.s = chord(self.p)

    def at_y(self, y, after=None):
        """Arc length where the curve first passes a station along the car."""
        q = self.p[:, 1] - float(bp.fit_y(y))
        ok = np.flatnonzero((q[:-1] < 0) & (q[1:] >= 0))
        if not len(ok):
            return self.s[int(np.abs(q).argmin())]
        k = ok[0]
        return np.interp(0, q[k:k + 2], self.s[k:k + 2])

    def shoulder(self, y=2900):
        """Where the curve has turned 45 degrees down towards the tail."""
        t = np.gradient(self.p, axis=0)
        k = np.flatnonzero((self.p[:, 1] > y) & (-t[:, 2] >= np.hypot(t[:, 0], t[:, 1])))
        return self.s[k[0]] if len(k) else self.s[-1] * .8

    def __call__(self, s):
        return np.stack([np.interp(s, self.s, c) for c in self.p.T], axis=-1)


def _stations(row, marks, counts):
    """Even spacing between stations, eased so the rate never jumps."""
    index = np.r_[0, np.cumsum(counts)]
    return row(monotone(index, marks, np.arange(index[-1] + 1)))


def _column(points, n, split=None):
    """Evenly spaced samples of a chord-length spline through one cross-section."""
    p = np.asarray(points, float)
    t = chord(p, .75)
    curve = Cubic(t, p)
    spans = [(0, t[-1], n)] if split is None else [(0, t[split], n[0]), (t[split], t[-1], n[1])]
    parts = []
    for a, b, count in spans:
        fine = np.linspace(a, b, 260)
        s = chord(curve(fine))
        # Interpolate the parameter, not the points, so samples stay on the spline.
        parts.append(curve(monotone(s, fine, np.linspace(0, s[-1], count))))
    return parts[0] if split is None else parts


def _bulge(a, b, share, radius=GLASS_RADIUS):
    """Point on a circular arc between two feature points, bowed outwards and up."""
    c = b - a
    size = np.linalg.norm(c, axis=-1, keepdims=True)
    e = c / size
    n = np.array([.78, 0, .62]) - (e @ np.array([.78, 0, .62]))[..., None] * e
    rise = np.sqrt(radius ** 2 - (size * (share - .5)) ** 2) - np.sqrt(radius ** 2 - (size / 2) ** 2)
    return a + c * share + unit(n) * rise


class Envelope:
    def __init__(self, step=STEP, fair=True):
        k = STEP / step
        self.counts = [int(round(c * k)) for c in (98, 54, 58, 58, 76, 58, 58)]
        self.upper, self.lower = int(round(88 * k)), int(round(66 * k))
        self.cowl = sum(self.counts[:2])
        x = self._rough()
        self.belt = self.upper - 1
        if fair:
            x = self._fair(x)
        self.x = self._spine(x)
        self._normals()

    # Construction ---------------------------------------------------------------

    def _rough(self):
        n = self.counts
        lower = []
        for raw in LOWER:
            r = Row(raw)
            marks = [0, r.at_y(-250), r.at_y(400), r.at_y(1100), r.at_y(1800), r.at_y(2710), r.shoulder(), r.s[-1]]
            lower.append(_stations(r, marks, n))
        lower = np.array(lower)
        belt = lower[0]

        # Hood: blend from the centre line to the shut line with a crowned section.
        c = Row(bp.NOSE_CENTRE)
        centre = _stations(c, [0, c.at_y(-250), c.s[-1]], n[:2])
        edge = belt[:self.cowl + 1]
        ease = smoothstep(np.arange(self.cowl + 1), n[0] * .5, self.cowl)[:, None]
        hood = [centre]
        for f in HOOD_FRACTIONS:
            power = np.concatenate([np.ones_like(ease), 2.6 + .3 * ease, 2.3 - .2 * ease], 1)
            hood.append(centre + (edge - centre) * f ** power)
        hood = np.array(hood)

        # Greenhouse, deck and tail. The side glass is an arc about one long axis.
        rear = []
        for raw in (bp.ROOF_CENTRE, bp.ROOF_INNER, bp.ROOF_OUTER, bp.CANT_RAIL):
            r = Row(raw)
            marks = [0, r.at_y(1100), r.at_y(1800), r.at_y(2710), r.shoulder(), r.s[-1]]
            rear.append(_stations(r, marks, [n[2] - 1, *n[3:]]))
        rail, foot = rear[3], belt[self.cowl + 1:]
        glass = n[2] + n[3]
        pillar = Row(bp.PILLAR)
        for share, raw, frac in ((1 / 3, bp.tail_row(bp.SAIL_UPPER), .345), (2 / 3, bp.tail_row(bp.SAIL_LOWER), .67)):
            arc = _bulge(rail, foot, share)
            r = Row(raw)
            marks = [0, r.at_y(2710), r.shoulder(), r.s[-1]]
            late = int(np.argmax(rail[:, 1] > float(bp.fit_y(2000))))
            tail = _stations(r, marks, [glass + n[4] - 1 - late, n[5], n[6]])
            row = arc.copy()
            row[late:] = tail
            # Ease from the glass arc into the measured quarter panel, and off the pillar.
            w = smoothstep(rail[:, 1], 1760, 2160)[:, None]
            row[late:] = arc[late:] * (1 - w[late:]) + tail * w[late:]
            gap = pillar(pillar.s[-1] * frac) - row[0]
            fade = np.exp(-np.arange(len(row)) / (14 * STEP / 12))[:, None]
            rear.append(row + gap * fade)
        rear = np.array(rear)

        columns = lower.shape[1]
        out = np.empty((self.upper + self.lower - 1, columns, 3))
        joined = self._joined(belt)
        self.join = joined
        for j in range(columns):
            top = hood[:, j] if j <= self.cowl else rear[:, j - self.cowl - 1]
            whole = np.vstack([top, lower[:, j]])
            a, b = _column(whole, (self.upper, self.lower), split=len(top))
            if j > self.cowl and joined[j] < 1:
                w = joined[j]
                a = a * w + _column(whole[:len(top) + 1], self.upper) * (1 - w)
            if joined[j] < 1:
                w = joined[j]
                b = b * w + _column(whole[len(top):], self.lower) * (1 - w)
            out[:self.upper, j], out[self.upper - 1:, j] = a, b
        return out

    @staticmethod
    def _joined(belt):
        """One where the sheets flow into each other, zero along the glass."""
        y = belt[:, 1]
        return np.where(y < 1000, 1 - smoothstep(y, 230, 520), smoothstep(y, 1700, 2080))

    def _fair(self, x):
        rows, cols = x.shape[:2]
        j = np.arange(cols)
        n = np.cumsum(self.counts)
        # Long wavelengths along the car, short ones over the nose and the tail edge.
        along = np.interp(j, [0, n[0] * .45, n[0], n[1], n[3], n[4] - 10, n[5] - 18, n[5] + 14, cols],
                          [330, 300, 520, 620, 820, 620, 230, 230, 420])
        front = np.interp(np.arange(rows), [0, self.belt - 12, self.belt, self.belt + 14, self.belt + 30, rows],
                          [420, 210, 110, 105, 170, 200])
        # Behind the door the belt is only a grid line, so let the haunch run long.
        haunch = np.interp(np.arange(rows), [0, self.belt - 50, self.belt + 24, rows], [420, 380, 330, 210])
        late = smoothstep(x[self.belt, :, 1], 1750, 2350)
        across = front[:, None] * (1 - late) + haunch[:, None] * late
        joint_v = np.ones((rows, cols))
        joint_v[self.belt] = self.join
        joint_u = np.ones((rows, cols))
        joint_u[:self.belt, [self.cowl, self.cowl + 1]] = 0
        hold = np.ones((rows, cols))
        hold[self.belt] = 6 - 5 * late
        hold[0] = 3
        x = fair_surface(x, along[None], across, hold, joint_u, joint_v)
        x[0, :, 0] = 0
        return x

    def _spine(self, x):
        """The folded centre line that runs over the hood, roof and tail."""
        y, across = x[..., 1], np.abs(x[..., 0])
        front = np.interp(y[0], [-790, -700, -400, -80, 60], [0, 3, 6.5, 11, 9])
        back = np.interp(y[0], [840, 1100, 1700, 2300, 2700, 3400, 3480], [.5, 1.6, 2.4, 4, 6, 4.5, 0])
        height = np.where(np.arange(x.shape[1]) <= self.cowl, front, back)
        width = np.where(np.arange(x.shape[1]) <= self.cowl, 58.0, 85.0)
        n = unit(np.cross(slope(x, 1), slope(x, 0)))
        n = np.where((n[..., 2:] < 0) & (across[..., None] < 400), -n, n)
        bump = height * np.exp(-across / width) * np.where(across < 420, 1, 0)
        bump[self.belt:] = 0
        out = x + n * bump[..., None]
        out[0, :, 0] = 0
        return out

    # Differential geometry ------------------------------------------------------

    def _normals(self):
        x, b, c = self.x, self.belt, self.cowl
        dv = slope(x, 0)
        upper, lower = dv[:b + 1].copy(), dv[b:].copy()
        w = self.join[:, None]
        ends = slope(x[:b + 1], 0)[-1], slope(x[b:], 0)[0]
        upper[-1] = unit(upper[-1]) * w + unit(ends[0]) * (1 - w)
        lower[0] = unit(lower[0]) * w + unit(ends[1]) * (1 - w)
        du = slope(x, 1)
        cut = np.concatenate([slope(x[:b, :c + 1], 1), slope(x[:b, c + 1:], 1)], 1)
        du_upper = np.concatenate([cut, du[b:b + 1]])
        self.n_upper = self._outward(np.cross(du_upper, upper), x[:b + 1])
        self.n_lower = self._outward(np.cross(du[b:], lower), x[b:])
        self.n_upper[0] = unit(self.n_upper[0] * [0, 1, 1])
        step = np.r_[0, np.cumsum(np.linalg.norm(np.diff(x[b], axis=0), axis=1))]
        self.along = step

    @staticmethod
    def _outward(n, x):
        n = unit(n)
        core = np.stack([x[..., 0] * .35, np.clip(x[..., 1], 0, 2700), np.full(x.shape[:2], 420.0)], -1)
        flip = ((x - core) * n).sum(-1).mean() < 0
        return -n if flip else n

    def _belt_distance(self, rows):
        """Arc length from the belt, negative towards the centre line."""
        x = self.x
        step = np.linalg.norm(np.diff(x, axis=0), axis=-1)
        s = np.concatenate([np.zeros((1, x.shape[1])), np.cumsum(step, 0)])
        return (s - s[self.belt])[rows]

    # Meshes ---------------------------------------------------------------------

    def _patch(self, x, n, rows, cols):
        s = self._belt_distance(rows)[:, cols]
        u = np.broadcast_to(self.along[cols], s.shape)
        g = grid(x, n, np.stack([u, s], -1) / 1000)
        m = Mesh(g.v, g.f, g.n, g.uv, belt=s.ravel(), along=u.ravel())
        e = m.v[m.f]
        face = np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0])
        back = (face * m.n[m.f].sum(1)).sum(1) < 0
        m.f[back] = m.f[back][:, ::-1]
        return m

    def hood(self):
        c = slice(0, self.cowl + 1)
        return self._patch(self.x[:self.belt + 1, c], self.n_upper[:, c], slice(0, self.belt + 1), c)

    def rear(self):
        c = slice(self.cowl + 1, None)
        return self._patch(self.x[:self.belt + 1, c], self.n_upper[:, c], slice(0, self.belt + 1), c)

    def flank(self):
        return self._patch(self.x[self.belt:], self.n_lower, slice(self.belt, None), slice(None))

    def nose(self, y=20):
        """Front end sheet over all rows, for panels that wrap around the bumper."""
        j = int(np.argmax(self.x[self.belt, :, 1] > y))
        c = slice(0, min(j, self.cowl))
        n = np.concatenate([self.n_upper[:, c], self.n_lower[1:, c]])
        return self._patch(self.x[:, c], n, slice(None), c)

    def haunch(self, y=1560):
        """Quarter panel sheet: both sides of the belt where they run together."""
        j = int(np.argmax(self.x[self.belt, :, 1] > y))
        c = slice(max(j, self.cowl + 1), None)
        n = np.concatenate([self.n_upper[:, c], self.n_lower[1:, c]])
        return self._patch(self.x[:, c], n, slice(None), c)

    @staticmethod
    def whole(m):
        """Both halves of a centre panel, welded along the spine."""
        return join([m, m.mirror()])


_cache = {}


def envelope(step=16.0):
    if step not in _cache:
        _cache[step] = Envelope(step)
    return _cache[step]
