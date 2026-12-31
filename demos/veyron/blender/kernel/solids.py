"""Turned, swept, extruded and lettered solids built from planar profiles."""
import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

from .curves import Outline, unit
from .mesh import Mesh, autosmooth, edge_frame, facing_out, grid, join

AXES = {'x': np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0.]]),
        'y': np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0.]]),
        'z': np.eye(3)}


def frame(axis, up=(0, 0, 1)):
    """Rotation whose third column is `axis` and whose second leans towards `up`."""
    z = unit(axis)
    x = np.cross(up, z)
    if np.linalg.norm(x) < 1e-6:
        x = np.cross((0, 1, 0) if abs(z[1]) < .9 else (1, 0, 0), z)
    x = unit(x)
    return np.stack([x, np.cross(z, x), z], axis=1)


def rotation(axis, degrees):
    a = unit(axis)
    t = np.radians(degrees)
    k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(t) * k + (1 - np.cos(t)) * k @ k


def smoothing_runs(profile, sharp=32, closed=False):
    """Split a profile at corners so each run can carry its own smooth normals."""
    p = np.asarray(profile, float)
    if closed:
        p = np.vstack([p, p[:1]])
    d = unit(np.diff(p, axis=0))
    turn = np.degrees(np.arccos(np.clip((d[1:] * d[:-1]).sum(1), -1, 1)))
    cut = [0, *(np.flatnonzero(turn > sharp) + 1), len(p) - 1]
    if closed and len(cut) == 2:
        return [(p[:-1], True)]
    if closed and np.degrees(np.arccos(np.clip(d[0] @ d[-1], -1, 1))) <= sharp:
        # The seam itself is smooth, so join the first and last runs across it.
        body = [p[a:b + 1] for a, b in zip(cut[1:-1], cut[2:-1])]
        return [(q, False) for q in body] + [(np.vstack([p[cut[-2]:-1], p[:cut[1] + 1]]), False)]
    return [(p[a:b + 1], False) for a, b in zip(cut[:-1], cut[1:])]


def lathe(profile, n=64, axis='x', centre=(0, 0, 0), sharp=32, arc=360, start=0, closed=False):
    """Revolve (axial, radius) points. A profile drawn towards +axial faces outwards."""
    full = abs(arc) >= 360 - 1e-6
    a = np.radians(start) + np.linspace(0, np.radians(arc), n, endpoint=not full)
    c, s = np.cos(a), np.sin(a)
    parts = []
    for run, loop in smoothing_runs(profile, sharp, closed):
        z, r = run[:, :1], run[:, 1:2]
        if loop:
            t = np.roll(run, -1, 0) - np.roll(run, 1, 0)
        else:
            t = np.gradient(run, axis=0) if len(run) > 2 else np.repeat(np.diff(run, axis=0), 2, 0)
        t = unit(t)
        p = np.stack([r * c, r * s, np.broadcast_to(z, (len(run), n))], -1)
        m = np.stack([t[:, :1] * c, t[:, :1] * s, np.broadcast_to(-t[:, 1:2], (len(run), n))], -1)
        u = np.linspace(0, 1, n)[None].repeat(len(run), 0)
        w = np.linspace(0, 1, len(run))[:, None].repeat(n, 1)
        g = grid(p, m, np.stack([u, w], -1), wrap_u=full, wrap_v=loop)
        parts.append(g)
    m = join(parts)
    # Drop the triangles that collapse where the profile touches the axis.
    e = m.v[m.f]
    ok = np.linalg.norm(np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]), axis=1) > 1e-7
    return Mesh(m.v, m.f[ok], m.n, m.uv).turn(AXES[axis]).move(centre) if isinstance(axis, str) else \
        Mesh(m.v, m.f[ok], m.n, m.uv).turn(frame(axis)).move(centre)


def frames_along(p, closed=False, up=None):
    """Tangents plus a rotation-minimising normal and binormal for a sweep."""
    t = unit(np.roll(p, -1, 0) - np.roll(p, 1, 0)) if closed else unit(np.gradient(p, axis=0))
    if up is not None:
        up = np.broadcast_to(np.asarray(up, float), p.shape)
        s = unit(np.cross(up, t))
        return t, s, np.cross(t, s)
    s = np.empty_like(p)
    s[0] = frame(t[0])[:, 0]
    for i in range(1, len(p)):
        # Double reflection keeps twist to a minimum along the path.
        v = p[i] - p[i - 1]
        c = max(v @ v, 1e-12)
        r, q = s[i - 1] - 2 / c * (v @ s[i - 1]) * v, t[i - 1] - 2 / c * (v @ t[i - 1]) * v
        w = t[i] - q
        c = w @ w
        s[i] = unit(r - (2 / c * (w @ r) * w if c > 1e-12 else 0))
    if closed:
        end = s[-1] - (s[-1] @ t[0]) * t[0]
        gap = np.arctan2(np.cross(end, s[0]) @ t[0], end @ s[0])
        a = np.linspace(0, gap, len(p), endpoint=False)[:, None]
        s = s * np.cos(a) + np.cross(t, s) * np.sin(a)
    return t, s, np.cross(t, s)


def sweep(points, section, closed=False, up=None, scale=None, caps=True, sharp=32, twist=None):
    """Carry a closed (side, up) section along a path."""
    p = np.asarray(points, float)
    t, s, b = frames_along(p, closed, up)
    k = np.ones((len(p), 1)) if scale is None else np.asarray(scale, float).reshape(len(p), -1)
    if twist is not None:
        a = np.radians(np.asarray(twist, float))[:, None]
        s, b = s * np.cos(a) + b * np.sin(a), b * np.cos(a) - s * np.sin(a)
    sec = np.asarray(section, float)
    area = np.sum(sec[:, 0] * np.roll(sec[:, 1], -1) - sec[:, 1] * np.roll(sec[:, 0], -1))
    if area < 0:
        sec = sec[::-1]
    parts = []
    length = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    for run, loop in smoothing_runs(sec, sharp, True):
        x = run[None, :, 0] * k[:, :1]
        y = run[None, :, 1] * k[:, -1:]
        q = p[:, None] + s[:, None] * x[..., None] + b[:, None] * y[..., None]
        u = np.broadcast_to(np.linspace(0, 1, len(run)), q.shape[:2])
        w = np.broadcast_to(length[:, None], q.shape[:2])
        parts.append(grid(q, uv=np.stack([w / 100, u], -1), wrap_u=loop, wrap_v=closed, flip=False))
    if caps and not closed:
        for i, sign in ((0, -1), (-1, 1)):
            x, y = sec[:, 0] * k[i, 0], sec[:, 1] * k[i, -1]
            ring = p[i] + s[i] * x[:, None] + b[i] * y[:, None]
            parts.append(cap(ring, t[i] * sign))
    return join(parts)


def tube(points, radius, n=16, closed=False, caps=True):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    r = np.broadcast_to(np.asarray(radius, float), len(points))
    return sweep(points, np.stack([np.cos(a), np.sin(a)], 1), closed, scale=r, caps=caps, sharp=80)


def cap(ring, normal, holes=()):
    """Flat fill of a planar loop, with optional holes."""
    rings = [np.asarray(ring, float), *[np.asarray(h, float) for h in holes]]
    normal = unit(normal)
    v = np.vstack(rings)
    basis = frame(normal)
    flat = v @ basis[:, :2]
    ends = np.cumsum([len(r) for r in rings])
    edges = [(a + k, a + (k + 1) % (b - a)) for a, b in zip(np.r_[0, ends[:-1]], ends) for k in range(b - a)]
    points, _, tris, source, _, _ = delaunay_2d_cdt([Vector(p) for p in flat], edges, [], 0, 1e-6)
    if not tris:
        return None
    f = np.array(tris)
    q = np.array([tuple(p) for p in points])
    middle = q[f].mean(1)
    # The triangulation covers the convex hull. Keep what is inside the outline.
    keep = Outline(flat[:ends[0]])(middle)[0] < 0
    for a, b in zip(ends[:-1], ends[1:]):
        keep &= Outline(flat[a:b])(middle)[0] > 0
    f = f[keep]
    lifted = q @ basis[:, :2].T + normal * (v @ normal).mean()
    # Reuse the original corners so the fill meets its neighbours exactly.
    for k, origin in enumerate(source):
        if origin:
            lifted[k] = v[origin[0]]
    face = np.cross(lifted[f[:, 1]] - lifted[f[:, 0]], lifted[f[:, 2]] - lifted[f[:, 0]])
    f[face @ normal < 0] = f[face @ normal < 0][:, ::-1]
    return Mesh(lifted, f, np.broadcast_to(normal, lifted.shape)) if len(f) else None


def inset(ring, amount):
    """Offset a closed counter-clockwise planar ring towards its inside, mitred."""
    p = np.asarray(ring, float)
    a, b = unit(p - np.roll(p, 1, 0)), unit(np.roll(p, -1, 0) - p)
    na, nb = np.stack([-a[:, 1], a[:, 0]], 1), np.stack([-b[:, 1], b[:, 0]], 1)
    m = unit(na + nb)
    return p + m * (amount / np.maximum((m * na).sum(1), .35))[:, None]


def signed_area(ring):
    x, y = np.asarray(ring, float).T
    return .5 * np.sum(x * np.roll(y, -1) - y * np.roll(x, -1))


def extrude(ring, depth, bevel=0.0, steps=2, holes=(), back=True, sharp=32):
    """Solid between z = 0 and z = depth with its top edge rounded over."""
    outer = np.asarray(ring, float)
    outer = outer if signed_area(outer) > 0 else outer[::-1]
    holes = [np.asarray(h, float) if signed_area(h) < 0 else np.asarray(h, float)[::-1] for h in holes]
    parts, tops, bottoms = [], [], []
    for r in [outer, *holes]:
        levels = [(r, 0.0)]
        if bevel > 0:
            for a in np.linspace(0, np.pi / 2, steps + 1):
                levels.append((inset(r, bevel * (1 - np.cos(a))), depth - bevel + bevel * np.sin(a)))
        else:
            levels.append((r, depth))
        q = np.array([np.column_stack([c, np.full(len(c), z)]) for c, z in levels])
        rows, n = q.shape[:2]
        i = np.arange(rows * n).reshape(rows, n)
        j = np.roll(i, -1, 1)
        f = np.concatenate([np.stack([i[:-1], j[:-1], j[1:]], -1).reshape(-1, 3),
                            np.stack([i[:-1], j[1:], i[1:]], -1).reshape(-1, 3)])
        parts.append((q.reshape(-1, 3), f))
        tops.append(q[-1])
        bottoms.append(q[0])
    out = [cap(tops[0], (0, 0, 1), tops[1:])]
    if back:
        out.append(cap(bottoms[0], (0, 0, -1), bottoms[1:]))
    v, f, base = [], [], 0
    for a, b in parts:
        v.append(a)
        f.append(b + base)
        base += len(a)
    for c in out:
        if c is not None:
            v.append(c.v)
            f.append(c.f + base)
            base += len(c.v)
    return autosmooth(np.vstack(v), np.vstack(f), sharp)


def box(size, bevel=1.0, steps=2, centre=(0, 0, 0)):
    """Rounded cuboid with smooth edges and flat faces."""
    h = np.asarray(size, float) / 2
    r = min(bevel, h.min() * .999)
    a = np.linspace(0, np.pi / 2, steps + 1)
    core = h - r
    # Each face carries a lattice that is dense in the corners. Points beyond the
    # core box project onto its rounded edges, so neighbouring faces meet exactly.
    lattice = [np.concatenate([-c - r * np.cos(a), c + r * np.sin(a)]) for c in core]
    parts = []
    for axis in range(3):
        u, w = (axis + 1) % 3, (axis + 2) % 3
        gu, gw = np.meshgrid(lattice[u], lattice[w])
        for sign in (-1, 1):
            q = np.empty(gu.shape + (3,))
            q[..., axis], q[..., u], q[..., w] = sign * h[axis], gu, gw
            inner = np.clip(q, -core, core)
            n = unit(q - inner)
            parts.append(facing_out(grid(inner + n * r, n)))
    return join(parts).move(centre)


def loft(sections, closed=True, caps=False, sharp=None):
    """Skin over matching rings shaped (count, points, 3)."""
    q = np.asarray(sections, float)
    g = grid(q, wrap_u=closed)
    parts = [g]
    if caps:
        for ring, other in ((q[0], q[1]), (q[-1], q[-2])):
            parts.append(cap(ring, ring.mean(0) - other.mean(0)))
    m = join(parts)
    return autosmooth(m.v, m.f, sharp) if sharp else m


def ribbon(points, normals, width, lift=0.0, closed=False, thickness=0.0):
    """Strip lying on a surface: seams, trim lines and stitching channels."""
    p, n = np.asarray(points, float), unit(normals)
    _, out = edge_frame(p, n, closed)
    w = np.broadcast_to(np.asarray(width, float), len(p))[:, None] / 2
    top = [p - out * w + n * lift, p + out * w + n * lift]
    if thickness:
        rows = np.array([top[0] - n * thickness, *top, top[1] - n * thickness])
        sides = np.array([-out, n, n, out])
        m = facing_out(grid(rows, sides, wrap_u=closed))
        return autosmooth(m.v, m.f, 40)
    return facing_out(grid(np.array(top), np.array([n, n]), wrap_u=closed))


FONTS = {}


def font(name='Inter'):
    if name not in FONTS:
        folder = bpy.utils.system_resource('DATAFILES', path='fonts')
        FONTS[name] = bpy.data.fonts.load(folder + '/' + name + '.woff2', check_existing=True)
    return FONTS[name]


def text(string, size=10, depth=0.0, weight=0.0, bevel=0.0, spacing=1.0, align='CENTER', face='Inter',
         resolution=3, stretch=1.0):
    """Lettering in the XY plane facing +Z, centred on the cap height."""
    c = bpy.data.curves.new('lettering', 'FONT')
    c.body, c.font, c.size = string, font(face), size
    c.align_x, c.align_y = align, 'CENTER'
    c.space_character = spacing
    c.resolution_u = resolution
    c.offset = weight * size
    c.extrude, c.bevel_depth, c.bevel_resolution = depth / 2, bevel, 1 if bevel else 0
    if not depth:
        c.fill_mode = 'FRONT' if c.dimensions == '2D' else c.fill_mode
    o = bpy.data.objects.new('lettering', c)
    me = o.to_mesh()
    v = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get('co', v)
    me.calc_loop_triangles()
    f = np.empty(len(me.loop_triangles) * 3, int)
    me.loop_triangles.foreach_get('vertices', f)
    v, f = v.reshape(-1, 3), f.reshape(-1, 3)
    o.to_mesh_clear()
    bpy.data.objects.remove(o)
    bpy.data.curves.remove(c)
    if not len(f):
        return None
    v[:, 0] *= stretch
    v[:, 2] += depth / 2
    if not depth:
        # Flat glyphs come back double sided. Keep only the readable front.
        e = v[f]
        f = f[np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0])[:, 2] > 0]
        return Mesh(v, f, np.broadcast_to([0, 0, 1.], v.shape)).compact()
    return autosmooth(v, f, 30)


def place(mesh, origin, normal, up=(0, 0, 1)):
    """Stand an XY-plane part on a surface, reading along `up`."""
    return mesh.turn(frame(normal, up)).move(origin)


def rounded_rect(w, h, r, steps=6, centre=(0, 0)):
    a = np.linspace(0, np.pi / 2, steps + 1)
    r = min(r, w / 2 - 1e-6, h / 2 - 1e-6)
    out = []
    for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        t = a + k * np.pi / 2
        out.append(np.stack([sx * (w / 2 - r) + r * np.cos(t), sy * (h / 2 - r) + r * np.sin(t)], 1))
    return np.vstack(out) + centre


def lift(ring, z=0.0):
    ring = np.asarray(ring, float)
    return np.column_stack([ring, np.broadcast_to(z, len(ring))])

