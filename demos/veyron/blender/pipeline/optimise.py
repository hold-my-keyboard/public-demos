"""Merge parts by joint and finish, thin the triangles, keep the original shading."""
from dataclasses import dataclass, field

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from kernel.curves import unit
from kernel.mesh import Mesh, blend_corners, join, pieces
from look.textures import TILE
from parts.surfaces import box_uv

from .parallel import spread

# Share of triangles kept. Flat painted sheets give up the most, lettering nothing.
KEEP = {'Paint': .34, 'Glass': .34, 'Trim | Chassis': .34, 'Trim | Black': .46, 'Trim': .55, 'Carbon': .36, 'Leather | Stitch': .5,
        'Leather': .46, 'Carpet': .4, 'Suede': .4, 'Rubber | Tyre': .60, 'Rubber | Letter': 1, 'Rubber': .42, 'Metal | Mesh': 1,
        'Metal | Polished': .8, 'Metal': .54, 'Dial | Mark': 1, 'Dial': .8, 'Badge | White': 1, 'Mirror': .5, 'Light': .6,
        'Brake': .5, 'Badge': .6}

SMALL = 400            # Connected bodies with fewer triangles than this are left alone,
WHOLE = 3000           # and so is everything of one finish on one joint when it adds up to less than this.


@dataclass(eq=False)
class Piece:
    material: str
    mesh: Mesh
    joints: list = field(default_factory=list)
    local: bool = False
    occlusion: np.ndarray = None

    def name(self, joint):
        return f'{joint} | {self.material}'


def keep_share(material):
    names = [material, material.split(' | ')[0]]
    return next((KEEP[n] for n in names if n in KEEP), .55)


def gather(car):
    """One mesh per joint and finish. Wheels that share their drawing share it here too."""
    groups = {}
    for p in car.parts:
        groups.setdefault((p.joint, p.material, p.local), []).append(p.mesh)
    pieces, shared = [], {}
    for (joint, material, local), meshes in groups.items():
        key = (material, tuple(id(m) for m in meshes))
        if local and key in shared:
            shared[key].joints.append(joint)
            continue
        piece = Piece(material, join(meshes), [joint], local)
        pieces.append(piece)
        if local:
            shared[key] = piece
    return pieces


def _weld(m, digits=3):
    _, first, index = np.unique(np.round(m.v, digits), axis=0, return_index=True, return_inverse=True)
    f = index.ravel()[m.f]
    ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])
    return m.v[first], f[ok]


def _used(v, f):
    keep, index = np.unique(f, return_inverse=True)
    return v[keep], index.reshape(-1, 3)


def _decimate(v, f, share):
    me = bpy.data.meshes.new('thin')
    # Work in metres around the centroid so the quadrics stay well conditioned.
    centre = v.mean(0)
    me.from_pydata(((v - centre) / 1000).tolist(), [], f.tolist())
    o = bpy.data.objects.new('thin', me)
    bpy.context.scene.collection.objects.link(o)
    d = o.modifiers.new('thin', 'DECIMATE')
    d.ratio, d.use_collapse_triangulate = share, True
    out = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    q = np.empty(len(out.vertices) * 3)
    out.vertices.foreach_get('co', q)
    out.calc_loop_triangles()
    t = np.empty(len(out.loop_triangles) * 3, int)
    out.loop_triangles.foreach_get('vertices', t)
    bpy.data.objects.remove(o)
    bpy.data.meshes.remove(me)
    return q.reshape(-1, 3) * 1000 + centre, t.reshape(-1, 3)


def _shade(context, start, stop):
    """Normal of the original surface beside each new triangle corner."""
    tree, source, v, f, face = context
    out = np.empty((stop - start, 3, 3))
    for i in range(start, stop):
        tri = v[f[i]]
        middle = tri.mean(0)
        for k in range(3):
            q = tri[k] + (middle - tri[k]) * .06
            hit, _, j, _ = tree.find_nearest(Vector(q))
            a, b, c = source.v[source.f[j]]
            e0, e1, e2 = b - a, c - a, np.array(hit) - a
            d00, d01, d11, d20, d21 = e0 @ e0, e0 @ e1, e1 @ e1, e2 @ e0, e2 @ e1
            den = d00 * d11 - d01 * d01
            if den < 1e-12:
                n = face[i]
            else:
                s, t = (d11 * d20 - d01 * d21) / den, (d00 * d21 - d01 * d20) / den
                n = np.array([1 - s - t, s, t]) @ source.n[source.f[j]]
                size = np.sqrt(n @ n)
                n = n / size if size > 1e-9 else face[i]
            facing = n @ face[i]
            # The far side of a thin double sheet carries the opposite normal.
            out[i - start, k] = face[i] if abs(facing) < .25 else n * np.sign(facing)
    return out


def thin(m, share):
    v, f = _weld(m)
    if share < 1 and len(f) > WHOLE:
        # Screws, caps and letters are already as plain as they can be. Only larger bodies give something up.
        label = pieces(Mesh(v, f))
        _, index, count = np.unique(label, return_inverse=True, return_counts=True)
        small = count[index] <= SMALL
        if not small.all():
            a, b = _decimate(*_used(v, f[~small]), share)
            c, d = _used(v, f[small])
            v, f = np.vstack([a, c]), np.vstack([b, d + len(a)])
    # Slivers without an area have no direction to be lit from.
    cross = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    solid = np.linalg.norm(cross, axis=1) > 1e-6
    f, face = f[solid], unit(cross[solid])
    tree = BVHTree.FromPolygons([Vector(p) for p in m.v], m.f.tolist())
    corner = spread(_shade, len(f), (tree, m, v, f, face)).reshape(-1, 3)
    source = f.ravel()
    area = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1)
    corner = blend_corners(source, corner, np.repeat(area, 3) + 1e-9, 24)
    key = np.column_stack([source, np.round(corner, 2)])
    _, pick, index = np.unique(key, axis=0, return_index=True, return_inverse=True)
    return Mesh(v[source[pick]], index.reshape(-1, 3), corner[pick])


def optimise(car):
    merged = gather(car)
    before = sum(len(p.mesh.f) * len(p.joints) for p in merged)
    for p in merged:
        source = p.mesh
        if p.material == 'Metal | Turned':
            continue              # Its layout follows the console, so leave it whole.
        # Wheels are seen up close and shared four ways, so their metal stays dense.
        p.mesh = thin(source, 1 if p.local and p.material == 'Metal | Polished' else keep_share(p.material))
        if p.material in TILE:
            p.mesh = box_uv(p.mesh, TILE[p.material])
    after = sum(len(p.mesh.f) * len(p.joints) for p in merged)
    return merged, before, after
