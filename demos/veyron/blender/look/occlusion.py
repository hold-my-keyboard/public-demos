"""Ambient occlusion per vertex, traced with the car on the ground, shut and then open.

Each vertex keeps the brighter of the two. Outer skins are judged on the closed car, where no
raised door stands over them, and hidden rooms are judged with their lids out of the way.
"""
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from kernel.curves import unit
from pipeline.parallel import spread

REACH = 950.0      # Occluders fade out towards this distance in millimetres.
RAYS = 220


def _directions(count):
    """Even directions over the whole sphere, the same for every vertex.

    Sharing them keeps the result smooth from one vertex to the next instead of noisy.
    """
    k = np.arange(count) + .5
    z = 1 - 2 * k / count
    a = np.pi * (1 + 5 ** .5) * k
    r = np.sqrt(1 - z * z)
    return np.stack([r * np.cos(a), r * np.sin(a), z], 1)


def _trace(context, start, stop):
    tree, p, n, rays, vectors = context
    out = np.empty(stop - start)
    for i in range(start, stop):
        facing = rays @ n[i]
        on = np.flatnonzero(facing > .04)
        o = Vector(p[i] + n[i] * 1.2)
        light = 0.0
        for k in on:
            hit = tree.ray_cast(o, vectors[k], REACH)[3]
            light += facing[k] * (1.0 if hit is None else .75 * (hit / REACH) ** 1.6)
        out[i - start] = light / facing[on].sum()
    return out


def _light(pieces, place, wanted=None):
    """Open sky seen from every vertex with the parts placed by `place(joint, local)`.

    Everything casts shade. Only the `wanted` pieces are looked at, or all of them.
    """
    v, f, spans = [], [], []
    base = 0
    for piece in pieces:
        for joint in piece.joints:
            turn, shift = place(joint, piece.local)
            q = piece.mesh.v @ turn.T + shift
            if not piece.material.startswith('Glass'):
                v.append(q)
                f.append(piece.mesh.f + base)
                base += len(q)
        if wanted is None or piece in wanted:
            turn, shift = place(piece.joints[0], piece.local)
            spans.append((piece.mesh.v @ turn.T + shift, piece.mesh.n @ turn.T))
    ground = np.array([(-6000, -6000, 0), (6000, -6000, 0), (6000, 8000, 0), (-6000, 8000, 0)], float)
    v.append(ground)
    f.append(np.array([(0, 1, 2), (0, 2, 3)]) + base)
    tree = BVHTree.FromPolygons([Vector(p) for p in np.vstack(v)], np.vstack(f).tolist())
    rays = _directions(RAYS)
    p, n = np.vstack([a for a, _ in spans]), unit(np.vstack([b for _, b in spans]))
    return spread(_trace, len(p), (tree, p, n, rays, [Vector(r) for r in rays]))


def occlude(pieces, *places, apart=None, share=lambda joint: 0.0):
    """Fill in Piece.occlusion from one or more poses.

    `apart` is the pose with everything pulled to pieces. `share` says how much of its light a joint
    keeps, so that parts which only come to light then are not black.
    """
    # What is always shut in gets its shading from the exploded pose alone.
    seen = [piece for piece in pieces if share(piece.joints[0]) < .9]
    light = np.max([_light(pieces, place, seen) for place in places], axis=0)
    ends = np.cumsum([len(piece.mesh.v) for piece in seen])[:-1]
    for piece in pieces:
        piece.occlusion = np.zeros(len(piece.mesh.v))
    for piece, part in zip(seen, np.split(light, ends)):
        piece.occlusion = np.clip(part, 0, 1)
    loose = [piece for piece in pieces if share(piece.joints[0]) > 0]
    if apart and loose:
        ends = np.cumsum([len(piece.mesh.v) for piece in loose])[:-1]
        for piece, free in zip(loose, np.split(_light(pieces, apart, loose), ends)):
            piece.occlusion = np.clip(np.maximum(piece.occlusion, free * share(piece.joints[0])), 0, 1)
