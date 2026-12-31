"""Texture layout shared by everything that is wrapped in leather, cloth or carbon."""
import numpy as np

from kernel.mesh import Mesh, join


def box_uv(m, tile):
    """Planar texture coordinates from the dominant axis of every triangle."""
    face = np.abs(m.n[m.f].mean(1)).argmax(1)
    parts = []
    for axis in range(3):
        f = m.f[face == axis]
        if not len(f):
            continue
        q = Mesh(m.v, f, m.n).compact()
        u, w = [(1, 2), (0, 2), (0, 1)][axis]
        parts.append(q.copy(uv=q.v[:, [u, w]] / tile))
    return join(parts)
