"""Shared shop floor: part registry, joints, ray casting, mesh grilles and badges."""
from dataclasses import dataclass, field

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from kernel.curves import Outline, ellipse, unit
from kernel.mesh import Mesh, autosmooth, facing_out, join
from kernel.solids import cap, extrude, lathe, lift, place, rotation


@dataclass
class Joint:
    """A moving node. Its axis and travel are published to the web viewer."""
    name: str
    parent: str = 'Body'
    pivot: tuple = (0, 0, 0)
    axis: tuple = (0, 0, 1)
    kind: str = 'fixed'          # hinge, slide, spin, fixed, or aim for one end of a strut
    travel: tuple = (0.0, 0.0)   # degrees for hinges, millimetres for slides
    rest: float = 0.0            # turn about Z that stands the part in place
    stand: object = None         # or any rotation, as a matrix
    label: str = ''
    explode: tuple = (0, 0, 0)   # direction and distance in an exploded view
    target: str = ''             # the joint an aiming one keeps pointing at
    data: dict = field(default_factory=dict)    # further facts for the viewer; tuples are places on the car

    @property
    def turned(self):
        """Rotation of a mesh that is drawn around this joint."""
        return rotation((0, 0, 1), self.rest) if self.stand is None else np.asarray(self.stand, float)


@dataclass
class Part:
    name: str
    mesh: Mesh
    material: str
    joint: str
    local: bool = False          # mesh is drawn around its joint and may be shared


@dataclass
class Car:
    joints: dict = field(default_factory=dict)
    parts: list = field(default_factory=list)

    def joint(self, name, **options):
        self.joints[name] = Joint(name, **options)
        return name

    def pair(self, name, **options):
        """The same joint on both sides. Values describe the car's left."""
        self.joint(name + '.L', **options)
        flip = dict(options)
        flip['pivot'] = _mirror(options.get('pivot', (0, 0, 0)))
        axis = options.get('axis', (0, 0, 1))
        # Mirroring reverses rotation, so a hinge axis flips in Y and Z instead of X.
        flip['axis'] = (axis[0], -axis[1], -axis[2]) if options.get('kind') in ('hinge', 'spin') else _mirror(axis)
        flip['explode'] = _mirror(options.get('explode', (0, 0, 0)))
        for key, default in (('parent', 'Body'), ('target', '')):
            other = options.get(key, default)
            flip[key] = other[:-2] + '.R' if other.endswith('.L') else other
        self.joint(name + '.R', **flip)
        return name

    def add(self, name, mesh, material, joint='Body', both=False):
        if mesh is None or not len(mesh.f):
            return
        if not both:
            self.parts.append(Part(name, mesh, material, joint))
            return
        left = joint if joint in self.joints or joint == 'Body' else joint + '.L'
        right = left[:-2] + '.R' if left.endswith('.L') else left
        self.parts.append(Part(name + '.L', mesh, material, left))
        self.parts.append(Part(name + '.R', mesh.mirror(), material, right))

    def share(self, name, mesh, material, joints):
        """One mesh, drawn around the origin, standing at several joints."""
        for joint in joints:
            self.parts.append(Part(name + '.' + joint.split('.')[-1], mesh, material, joint, True))

    def settle(self, length, width, height):
        """Ease the outermost surfaces in until the finished car has its published size.

        Arch lips, the chromed grille ring and the snorkels stand proud of the measured skin.
        One smooth squeeze over everything in the outer zone keeps neighbours together.
        """
        body = [p for p in self.parts if not p.local]
        low = np.min([p.mesh.v.min(0) for p in body], axis=0)
        high = np.max([p.mesh.v.max(0) for p in body], axis=0)
        # Axis, side, where the squeeze begins, how far the car reaches, where it should end.
        zones = ((0, 1, 780, high[0], width / 2), (0, -1, 780, -low[0], width / 2),
                 (1, -1, 420, -low[1], length - high[1]), (2, 1, 1040, high[2], height))
        for part in body:
            v, n = part.mesh.v.copy(), part.mesh.n.copy()
            for axis, side, start, reach, goal in zones:
                t = np.clip((v[:, axis] * side - start) / (reach - start), 0, 1)
                v[:, axis] -= side * (reach - goal) * t * t * (3 - 2 * t)
                n[:, axis] /= 1 - (reach - goal) * 6 * t * (1 - t) / (reach - start)
            part.mesh = part.mesh.copy(v=v, n=unit(n))


def _mirror(v):
    return (-v[0], v[1], v[2])


class Caster:
    """Finds where lines meet a surface, with its normal there."""

    def __init__(self, *meshes):
        m = join(meshes)
        self.m = m
        self.tree = BVHTree.FromPolygons([Vector(p) for p in m.v], m.f.tolist())

    def cast(self, origins, direction):
        o = np.atleast_2d(np.asarray(origins, float))
        d = np.broadcast_to(np.asarray(direction, float), o.shape)
        p, n = np.full(o.shape, np.nan), np.full(o.shape, np.nan)
        for i, (a, b) in enumerate(zip(o, d)):
            hit, _, k, _ = self.tree.ray_cast(Vector(a), Vector(b))
            if hit is None:
                hit, _, k, _ = self.tree.find_nearest(Vector(a))
            hit = np.array(hit)
            tri = self.m.f[k]
            w = _barycentric(hit, self.m.v[tri])
            p[i], n[i] = hit, unit(w @ self.m.n[tri])
        return p, n

    def from_front(self, xz):
        xz = np.asarray(xz, float)
        return self.cast(np.column_stack([xz[:, 0], np.full(len(xz), -2500.0), xz[:, 1]]), (0, 1, 0))

    def from_rear(self, xz):
        xz = np.asarray(xz, float)
        return self.cast(np.column_stack([xz[:, 0], np.full(len(xz), 5000.0), xz[:, 1]]), (0, -1, 0))

    def from_left(self, yz):
        yz = np.asarray(yz, float)
        return self.cast(np.column_stack([np.full(len(yz), 2500.0), yz]), (-1, 0, 0))

    def from_above(self, xy):
        xy = np.asarray(xy, float)
        return self.cast(np.column_stack([xy, np.full(len(xy), 2500.0)]), (0, 0, -1))

    def nearest(self, points):
        p = np.asarray(points, float)
        out, n = np.empty_like(p), np.empty_like(p)
        for i, q in enumerate(p):
            hit, _, k, _ = self.tree.find_nearest(Vector(q))
            tri = self.m.f[k]
            out[i], n[i] = hit, unit(_barycentric(np.array(hit), self.m.v[tri]) @ self.m.n[tri])
        return out, n


def _barycentric(p, tri):
    a, b, c = tri
    v0, v1, v2 = b - a, c - a, p - a
    d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1
    den = max(d00 * d11 - d01 * d01, 1e-12)
    v, w = (d11 * d20 - d01 * d21) / den, (d00 * d21 - d01 * d20) / den
    return np.array([1 - v - w, v, w])


def expanded_metal(outline, surface, wide=22.0, high=10.0, strand=2.4, depth=2.2, slack=6.0, origin=(0, 0)):
    """Diamond mesh over a planar region, lifted into space by `surface(uv)`.

    `surface` returns points and normals. Each strand is a small ridge, so it
    catches light on one flank and falls dark on the other, like the real thing.
    """
    ring = Outline(outline)
    lo, hi = ring.p.min(0) - (wide, high), ring.p.max(0) + (wide, high)
    a0, a1 = int(np.floor((lo[0] - origin[0]) / wide * 2)), int(np.ceil((hi[0] - origin[0]) / wide * 2))
    b0, b1 = int(np.floor((lo[1] - origin[1]) / high * 2)), int(np.ceil((hi[1] - origin[1]) / high * 2))
    i, j = np.meshgrid(np.arange(a0, a1 + 1), np.arange(b0, b1 + 1), indexing='ij')
    on = (i + j) % 2 == 0
    i, j = i[on], j[on]
    start, end = [], []
    for s in (1, -1):
        start.append(np.stack([i, j], 1))
        end.append(np.stack([i + 1, j + s], 1))
    start, end = np.vstack(start), np.vstack(end)
    scale = np.array([wide / 2, high / 2])
    a, b = start * scale + origin, end * scale + origin
    keep = ring((a + b) / 2)[0] < slack
    a, b = a[keep], b[keep]
    pa, na = surface(a)
    pb, nb = surface(b)
    along = unit(pb - pa)
    n = unit(na + nb)
    side = np.cross(along, n) * strand / 2
    lift = n * depth
    # The two diagonals weave: one end of each strand sits proud of its neighbour.
    v = np.stack([pa - side, pa + lift * .9, pa + side, pb - side, pb + lift * .9, pb + side], 1)
    left, right = unit(n * strand / 2 - side * depth / (strand / 2)), unit(n * strand / 2 + side * depth / (strand / 2))
    # Two flat flanks per strand, each with its own normals.
    q = np.concatenate([v[:, [0, 1, 3, 4]], v[:, [1, 2, 4, 5]]], 0).reshape(-1, 3)
    m = np.concatenate([np.repeat(left[:, None], 4, 1), np.repeat(right[:, None], 4, 1)], 0).reshape(-1, 3)
    c = np.arange(len(q) // 4)[:, None] * 4
    f = (c[:, None] + np.array([[0, 1, 3], [0, 3, 2]])[None]).reshape(-1, 3)
    return facing_out(Mesh(q, f, m))


def monogram():
    """The EB cipher as an outline with two counters, one unit tall."""
    s = lambda pts: np.array([((x - 85) / 583 * 1.5, (418 - y) / 348) for x, y in pts])
    bowl = lambda cx, cy, rx, ry, a, b, n=9: [(cx + rx * np.sin(t), cy - ry * np.cos(t))
                                              for t in np.radians(np.linspace(a, b, n))]
    outer = [(93, 70), *bowl(552, 148, 97, 78, 0, 128), *bowl(560, 322, 109, 96, 32, 180), (85, 418), (85, 326),
             (143, 326), (143, 365), (322, 365), (322, 253), (248, 253), (248, 287), (192, 287), (192, 173), (248, 173),
             (248, 200), (322, 200), (322, 115), (145, 115), (145, 152), (93, 152)]
    upper = [(390, 115), *bowl(535, 157.5, 43, 42.5, 0, 180), (390, 200)]
    lower = [(390, 253), *bowl(540, 309, 52, 56, 0, 180), (390, 365)]
    return s(outer) - (.75, .5), [s(upper) - (.75, .5), s(lower) - (.75, .5)]


def emblem(height, depth=1.2, bevel=.25):
    """Raised EB badge in the XY plane, facing +Z."""
    outer, holes = monogram()
    return extrude(outer * height, depth, min(bevel, height * .02), 1, [h * height for h in holes])


def bolt(radius=5.0, height=4.0, socket=True, n=20):
    """Cap screw standing on z = 0, with a hexagon socket."""
    r, h = radius, height
    mouth = r * .56
    parts = [lathe([(0, r), (h - .18 * r, r), (h, r * .82), (h, mouth if socket else 0)], n, 'z')]
    if socket:
        a = np.linspace(0, 2 * np.pi, 6, endpoint=False)
        hexagon = np.stack([np.cos(a), np.sin(a)], 1) * mouth
        top, floor = lift(hexagon, h), lift(hexagon, h * .35)
        k = np.arange(6)
        walls = np.vstack([np.stack([k, (k + 1) % 6 + 6, k + 6], 1), np.stack([k, (k + 1) % 6, (k + 1) % 6 + 6], 1)])
        parts += [autosmooth(np.vstack([top, floor]), walls, 20), cap(floor, (0, 0, 1)),
                  cap(lift(ellipse(mouth * 1.02, mouth * 1.02, 24), h), (0, 0, 1), [top[::-1]])]
    return join(parts)


def scatter(mesh, points, normals, up=(0, 0, 1)):
    """Copies of a +Z part standing on a list of surface points."""
    return join([place(mesh, p, n, up) for p, n in zip(points, normals)])
