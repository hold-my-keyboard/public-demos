"""Triangle meshes with explicit normals, exact clipping and rolled panel edges."""
import numpy as np

from .curves import unit


class Mesh:
    """Vertices, triangles, normals and UVs. A hard edge is a duplicated vertex."""

    def __init__(self, v, f, n=None, uv=None, **fields):
        self.v = np.asarray(v, float).reshape(-1, 3)
        self.f = np.asarray(f, int).reshape(-1, 3)
        self.n = vertex_normals(self.v, self.f) if n is None else np.asarray(n, float).reshape(-1, 3)
        self.uv = np.zeros((len(self.v), 2)) if uv is None else np.asarray(uv, float).reshape(-1, 2)
        self.fields = {k: np.asarray(a, float) for k, a in fields.items()}

    def copy(self, **changes):
        base = dict(v=self.v, f=self.f, n=self.n, uv=self.uv, **self.fields)
        base.update(changes)
        return Mesh(**base)

    def move(self, offset):
        return self.copy(v=self.v + np.asarray(offset, float))

    def turn(self, matrix, origin=(0, 0, 0)):
        """Rotate, scale or shear about a point."""
        m, o = np.asarray(matrix, float), np.asarray(origin, float)
        n = unit(self.n @ np.linalg.inv(m))
        f = self.f if np.linalg.det(m) > 0 else self.f[:, ::-1]
        return self.copy(v=(self.v - o) @ m.T + o, n=n, f=f)

    def mirror(self, axis=0):
        s = np.ones(3)
        s[axis] = -1
        return self.copy(v=self.v * s, n=self.n * s, f=self.f[:, ::-1])

    def flip(self):
        return self.copy(n=-self.n, f=self.f[:, ::-1])

    def two_sided(self, gap=0.0):
        return join([self, self.flip().copy(v=self.v - self.n * gap)])

    def compact(self):
        used, index = np.unique(self.f, return_inverse=True)
        return Mesh(self.v[used], index.reshape(-1, 3), self.n[used], self.uv[used],
                    **{k: a[used] for k, a in self.fields.items()})

    @property
    def bounds(self):
        return self.v.min(0), self.v.max(0)

    def __len__(self):
        return len(self.f)


def join(meshes):
    meshes = [m for m in meshes if m is not None and len(m.f)]
    if not meshes:
        return Mesh(np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros((0, 3)))
    start = np.cumsum([0] + [len(m.v) for m in meshes[:-1]])
    keep = set.intersection(*(set(m.fields) for m in meshes))
    return Mesh(np.vstack([m.v for m in meshes]), np.vstack([m.f + s for m, s in zip(meshes, start)]),
                np.vstack([m.n for m in meshes]), np.vstack([m.uv for m in meshes]),
                **{k: np.concatenate([m.fields[k] for m in meshes]) for k in keep})


def facing_out(m):
    """Turn each triangle to agree with its stored normals."""
    e = m.v[m.f]
    face = np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0])
    back = (face * m.n[m.f].sum(1)).sum(1) < 0
    f = m.f.copy()
    f[back] = f[back][:, ::-1]
    return Mesh(m.v, f, m.n, m.uv, **m.fields)


def vertex_normals(v, f):
    v, f = np.asarray(v, float), np.asarray(f, int)
    face = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    n = np.zeros_like(v)
    for k in range(3):
        np.add.at(n, f[:, k], face)
    return unit(n)


def blend_corners(corner, direction, weight, angle):
    """Average the directions that meet at each vertex, but only across soft edges.

    `corner` names the vertex of every triangle corner. Corners whose directions lie
    within `angle` of each other end up with one identical normal.
    """
    order = np.argsort(corner, kind='stable')
    _, start, count = np.unique(corner[order], return_index=True, return_counts=True)
    normal = np.zeros((len(corner), 3))
    limit = np.cos(np.radians(angle))
    for valence in np.unique(count):
        rows = order[start[count == valence][:, None] + np.arange(valence)]
        d = direction[rows]
        near = np.einsum('ijk,ilk->ijl', d, d) > limit
        normal[rows] = np.einsum('ijl,ilk->ijk', near, d * weight[rows][..., None])
    return unit(normal)


def autosmooth(v, f, angle=35, uv=None):
    """Weld coincident vertices, then split them again wherever faces meet sharply."""
    v, f = np.asarray(v, float), np.asarray(f, int)
    _, first, weld = np.unique(np.round(v, 4), axis=0, return_index=True, return_inverse=True)
    weld = weld.ravel()
    corner = weld[f].ravel()
    face = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    normal = blend_corners(corner, np.repeat(unit(face), 3, 0), np.repeat(np.linalg.norm(face, axis=1), 3), angle)
    source = f.ravel()
    key = np.column_stack([corner, np.round(normal, 3)])
    if uv is not None:
        key = np.column_stack([key, np.round(np.asarray(uv)[source], 5)])
    _, pick, index = np.unique(key, axis=0, return_index=True, return_inverse=True)
    return Mesh(v[source[pick]], index.reshape(-1, 3), normal[pick],
                None if uv is None else np.asarray(uv)[source[pick]])


def grid(p, n=None, uv=None, wrap_u=False, wrap_v=False, flip=False):
    """Mesh over an array of points shaped (rows, columns, 3)."""
    p = np.asarray(p, float)
    rows, cols = p.shape[:2]
    if n is None:
        n = grid_normals(p, wrap_u, wrap_v)
    if uv is None:
        a, b = np.meshgrid(np.linspace(0, 1, cols), np.linspace(0, 1, rows))
        uv = np.stack([a, b], -1)
    i = np.arange(rows * cols).reshape(rows, cols)
    if wrap_v:
        i = np.vstack([i, i[:1]])
    if wrap_u:
        i = np.hstack([i, i[:, :1]])
    a, b, c, d = i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]
    # Split each quad along its shorter diagonal to keep curved strips smooth.
    q = p.reshape(-1, 3)
    short = np.linalg.norm(q[a] - q[c], axis=-1) <= np.linalg.norm(q[b] - q[d], axis=-1)
    one = np.where(short[..., None], np.stack([a, b, c], -1), np.stack([a, b, d], -1))
    two = np.where(short[..., None], np.stack([a, c, d], -1), np.stack([b, c, d], -1))
    f = np.stack([one, two], 2).reshape(-1, 3)
    m = Mesh(q, f, n.reshape(-1, 3), np.asarray(uv, float).reshape(-1, 2))
    return m.flip() if flip else m


def slope(p, axis, wrap=False):
    """Central differences that stay second order where the spacing changes."""
    p = np.moveaxis(p, axis, 0)
    if wrap:
        q = np.concatenate([p[-1:], p, p[:1]])
        out = q[2:] - q[:-2]
    else:
        out = np.empty_like(p)
        a, b = p[1:-1] - p[:-2], p[2:] - p[1:-1]
        ha = np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)
        hb = np.maximum(np.linalg.norm(b, axis=-1, keepdims=True), 1e-9)
        out[1:-1] = (a / ha * hb + b / hb * ha) / (ha + hb)
        if len(p) > 2:
            out[0] = 2 * (p[1] - p[0]) / ha[0] - out[1]
            out[-1] = 2 * (p[-1] - p[-2]) / hb[-1] - out[-2]
        else:
            out[0] = out[1] = p[1] - p[0]
    return np.moveaxis(out, 0, axis)


def grid_normals(p, wrap_u=False, wrap_v=False):
    n = np.cross(slope(p, 1, wrap_u), slope(p, 0, wrap_v))
    size = np.linalg.norm(n, axis=-1)
    bad = size < 1e-9 * max(size.max(), 1e-12)
    n = unit(n)
    if bad.any():
        # A pole collapses one direction. Borrow the average of its neighbours.
        ring = np.zeros_like(n)
        for a in (0, 1):
            for s in (-1, 1):
                ring += np.where(np.roll(bad, s, a)[..., None], 0, np.roll(n, s, a))
        n = np.where(bad[..., None], unit(ring), n)
    return n


def clip(mesh, value, snap=.05):
    """Keep the side of a mesh where a per-vertex field is negative, cutting exactly."""
    s = np.array(value, float)
    s[np.abs(s) < snap] = 0
    keep = s <= 0
    f = mesh.f
    count = keep[f].sum(1)
    whole = f[count == 3]
    arrays = {'v': mesh.v, 'n': mesh.n, 'uv': mesh.uv, **mesh.fields}

    split = f[(count == 1) | (count == 2)]
    if len(split):
        k = keep[split]
        lone = np.where(k.sum(1) == 1, k.argmax(1), (~k).argmax(1))
        r = np.arange(len(split))
        a, b, c = split[r, lone], split[r, (lone + 1) % 3], split[r, (lone + 2) % 3]
        pairs = np.sort(np.concatenate([np.stack([a, b], 1), np.stack([a, c], 1)]), axis=1)
        edges, index = np.unique(pairs, axis=0, return_inverse=True)
        index = index.ravel()
        i, j = edges.T
        t = s[i] / (s[i] - s[j])
        t = np.where(np.isfinite(t), np.clip(t, 0, 1), 0)
        base = len(mesh.v)
        for name, x in arrays.items():
            w = t if x.ndim == 1 else t[:, None]
            arrays[name] = np.concatenate([x, x[i] * (1 - w) + x[j] * w])
        ab, ac = base + index[:len(split)], base + index[len(split):]
        one = keep[a]
        f1 = np.stack([a, ab, ac], 1)[one]
        f2 = np.stack([ab, b, c], 1)[~one]
        f3 = np.stack([ab, c, ac], 1)[~one]
        whole = np.vstack([whole, f1, f2, f3])
    arrays['n'] = unit(arrays['n'])
    v = arrays['v']
    area = np.linalg.norm(np.cross(v[whole[:, 1]] - v[whole[:, 0]], v[whole[:, 2]] - v[whole[:, 0]]), axis=1)
    return Mesh(arrays.pop('v'), whole[area > 1e-7], arrays.pop('n'), arrays.pop('uv'), **arrays).compact()


def boundary(mesh):
    """Ordered open edges as (vertex indices, closed) with the surface on their left."""
    _, weld = np.unique(np.round(mesh.v, 3), axis=0, return_inverse=True)
    weld = weld.ravel()
    e = np.concatenate([mesh.f[:, [0, 1]], mesh.f[:, [1, 2]], mesh.f[:, [2, 0]]])
    w = weld[e]
    e, w = e[w[:, 0] != w[:, 1]], w[w[:, 0] != w[:, 1]]
    size = weld.max() + 1
    key, back = w[:, 0] * size + w[:, 1], w[:, 1] * size + w[:, 0]
    free = ~np.isin(key, back)
    e, w = e[free], w[free]
    follow = {}
    for k, a in enumerate(w[:, 0]):
        follow.setdefault(int(a), []).append(k)
    incoming = set(w[:, 1].tolist())
    starts = [k for k, a in enumerate(w[:, 0]) if int(a) not in incoming]
    used = np.zeros(len(e), bool)
    out = []
    for k in starts + list(range(len(e))):
        if used[k]:
            continue
        chain = [k]
        used[k] = True
        while True:
            options = [j for j in follow.get(int(w[chain[-1], 1]), []) if not used[j]]
            if not options:
                break
            used[options[0]] = True
            chain.append(options[0])
        ring = [int(e[j, 0]) for j in chain]
        closed = w[chain[-1], 1] == w[chain[0], 0]
        if not closed:
            ring.append(int(e[chain[-1], 1]))
        out.append((np.array(ring), closed))
    return out


def edge_frame(p, n, closed):
    """Tangent and outward direction along a boundary whose surface lies to the left."""
    if closed:
        t = unit(np.roll(p, -1, 0) - p) + unit(p - np.roll(p, 1, 0))
    else:
        t = np.empty_like(p)
        t[1:-1] = unit(p[2:] - p[1:-1]) + unit(p[1:-1] - p[:-2])
        t[0], t[-1] = p[1] - p[0], p[-1] - p[-2]
    t = unit(t)
    return t, unit(np.cross(t, n))


def hem(mesh, radius=2.5, depth=16, steps=3, where=None, lean=0.0, towards=None):
    """Roll every open edge over and return it into the body, like a pressed panel.

    `where` selects boundary vertices, `lean` splays the flange outwards, and
    `towards` maps positions to return directions in place of the inward normal.
    """
    parts = []
    for ring, closed in boundary(mesh):
        runs = [(ring, closed)]
        if where is not None:
            on = np.asarray(where(mesh.v[ring]), bool)
            if not on.any():
                continue
            if not on.all():
                if closed:
                    shift = int(np.argmin(on))
                    ring, on = np.roll(ring, -shift), np.roll(on, -shift)
                edges = np.flatnonzero(np.diff(np.r_[0, on.astype(int), 0]))
                runs = [(ring[a:b], False) for a, b in zip(edges[::2], edges[1::2]) if b - a > 1]
        for index, loop in runs:
            p, n = mesh.v[index], mesh.n[index]
            _, out = edge_frame(p, n, loop)
            down = -n if towards is None else unit(towards(p))
            rows, normals = [], []
            for a in np.linspace(0, np.pi / 2, steps + 1):
                rows.append(p + out * radius * np.sin(a) + down * radius * (1 - np.cos(a)))
                normals.append(unit(n * np.cos(a) + out * np.sin(a)))
            if depth > 0:
                rows.append(p + out * (radius + lean * depth) + down * (radius + depth))
                normals.append(normals[-1])
            g = grid(np.array(rows), np.array(normals), wrap_u=loop, flip=True)
            g.n = np.array(normals).reshape(-1, 3)
            parts.append(g)
    return join(parts)


def refine(mesh, pick):
    """Split the picked triangles in four, bulging new points along the normals."""
    f = mesh.f[pick]
    rest = mesh.f[~pick]
    if not len(f):
        return mesh
    size = len(mesh.v)
    code = lambda e: np.minimum(e[..., 0], e[..., 1]) * size + np.maximum(e[..., 0], e[..., 1])
    sides = lambda t: np.stack([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]], 1)
    split = np.unique(code(sides(f)))
    i, j = split // size, split % size
    v, n = mesh.v, mesh.n
    d = v[j] - v[i]
    # Midpoint of the cubic edge that is tangent to both vertex normals.
    lift = ((d * n[i]).sum(1)[:, None] * n[i] - (d * n[j]).sum(1)[:, None] * n[j]) / 8
    arrays = {'v': np.vstack([v, (v[i] + v[j]) / 2 - lift]),
              'n': np.vstack([n, unit(n[i] + n[j])]),
              'uv': np.vstack([mesh.uv, (mesh.uv[i] + mesh.uv[j]) / 2])}
    for name, a in mesh.fields.items():
        arrays[name] = np.concatenate([a, (a[i] + a[j]) / 2])

    def middle(t):
        c = code(sides(t))
        k = np.searchsorted(split, c)
        k = np.minimum(k, len(split) - 1)
        return np.where(split[k] == c, size + k, -1)

    m = middle(f)
    out = [np.stack([f[:, 0], m[:, 0], m[:, 2]], 1), np.stack([m[:, 0], f[:, 1], m[:, 1]], 1),
           np.stack([m[:, 2], m[:, 1], f[:, 2]], 1), m]
    if len(rest):
        m = middle(rest)
        count = (m >= 0).sum(1)
        out.append(rest[count == 0])
        for k in range(3):
            a, b, c = rest[:, k], rest[:, (k + 1) % 3], rest[:, (k + 2) % 3]
            ab, bc, ca = m[:, k], m[:, (k + 1) % 3], m[:, (k + 2) % 3]
            one = (count == 1) & (ab >= 0)
            out += [np.stack([a, ab, c], 1)[one], np.stack([ab, b, c], 1)[one]]
            two = (count == 2) & (ab >= 0) & (bc >= 0)
            out += [np.stack([ab, b, bc], 1)[two], np.stack([a, ab, bc], 1)[two], np.stack([a, bc, c], 1)[two]]
        three = count == 3
        t, q = rest[three], m[three]
        out += [np.stack([t[:, 0], q[:, 0], q[:, 2]], 1), np.stack([q[:, 0], t[:, 1], q[:, 1]], 1),
                np.stack([q[:, 2], q[:, 1], t[:, 2]], 1), q]
    return Mesh(arrays.pop('v'), np.vstack(out), arrays.pop('n'), arrays.pop('uv'), **arrays)


def trim(mesh, field, offset=0.0, detail=1, reach=16.0):
    """Clip to field(mesh) <= -offset after refining the triangles along the cut."""
    for k in range(detail):
        d = field(mesh) + offset
        close = np.abs(d) < reach / 2 ** k
        mesh = refine(mesh, close[mesh.f].any(1))
    return clip(mesh, field(mesh) + offset)


def offset(mesh, amount):
    """Parallel surface. A positive amount moves along the normals."""
    a = np.asarray(amount, float)
    return mesh.copy(v=mesh.v + mesh.n * (a[:, None] if a.ndim else a))


def pieces(mesh):
    """Connected component number of every triangle."""
    _, weld = np.unique(np.round(mesh.v, 3), axis=0, return_inverse=True)
    f = weld.ravel()[mesh.f]
    label = np.arange(f.max() + 1)
    while True:
        low = label[f].min(1)
        new = label.copy()
        for k in range(3):
            np.minimum.at(new, f[:, k], low)
        new = new[new]
        if (new == label).all():
            return label[f[:, 0]]
        label = new


def main_body(mesh, share=.02):
    """Drop slivers left behind by trimming."""
    label = pieces(mesh)
    ids, count = np.unique(label, return_counts=True)
    return mesh.copy(f=mesh.f[np.isin(label, ids[count > share * len(mesh.f)])]).compact()
