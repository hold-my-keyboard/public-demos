"""Anisotropic thin-plate fairing for a structured surface with cuts and creases."""
import numpy as np


def _bands(x, axis, k):
    """Diagonals of the bending energy along one axis, for the actual spacing.

    The second difference l*a - (l + r)*b + r*c of three neighbours is weighted by
    `k`. Squaring it couples each node with the next two along the axis.
    """
    x = np.moveaxis(x, axis, 0)
    h = np.maximum(np.linalg.norm(np.diff(x, axis=0), axis=-1), 1e-3)
    a, b = h[:-1], h[1:]
    l, r = 2 / (a * (a + b)), 2 / (b * (a + b))
    c = -(l + r)
    k = np.moveaxis(k, axis, 0)[1:-1]
    d0, d1, d2 = (np.zeros(x.shape[:2]) for _ in range(3))
    d0[:-2] += k * l * l
    d0[1:-1] += k * c * c
    d0[2:] += k * r * r
    d1[:-2] += k * l * c
    d1[1:-1] += k * c * r
    d2[:-2] += k * l * r
    return tuple(np.moveaxis(d, 0, axis) for d in (d0, d1, d2))


def fair(x, along, across, hold=None, joint_u=None, joint_v=None):
    """Surface that minimises weighted bending plus the distance to `x`.

    `along` and `across` are per-node smoothing wavelengths in millimetres: shapes
    shorter than that are ironed out. `joint_u` and `joint_v` scale the bending at
    each node, so zero makes a hinge. Two columns form one block of a tridiagonal
    system, which is eliminated exactly.
    """
    rows, cols = x.shape[:2]
    hold = np.ones((rows, cols)) if hold is None else hold
    ku = (np.broadcast_to(along, (rows, cols)) / (2 * np.pi)) ** 4 * (1 if joint_u is None else joint_u)
    kv = (np.broadcast_to(across, (rows, cols)) / (2 * np.pi)) ** 4 * (1 if joint_v is None else joint_v)
    u0, u1, u2 = _bands(x, 1, ku)
    v0, v1, v2 = _bands(x, 0, kv)
    i = np.arange(rows)

    def column(j):
        a = np.zeros((rows, rows))
        a[i, i] = hold[:, j] + u0[:, j] + v0[:, j]
        a[i[:-1], i[1:]] = a[i[1:], i[:-1]] = v1[:-1, j]
        a[i[:-2], i[2:]] = a[i[2:], i[:-2]] = v2[:-2, j]
        return a

    blocks = [range(j, min(j + 2, cols)) for j in range(0, cols, 2)]
    gains, partials = [], []
    link = None
    for k, span in enumerate(blocks):
        n = len(span) * rows
        a, b = np.zeros((n, n)), np.concatenate([x[:, j] * hold[:, j:j + 1] for j in span])
        for m, j in enumerate(span):
            a[m * rows:(m + 1) * rows, m * rows:(m + 1) * rows] = column(j)
        if len(span) == 2:
            a[i, i + rows] = a[i + rows, i] = u1[:, span[0]]
        if k:
            a -= link.T @ gains[-1]
            b -= link.T @ partials[-1]
        if k + 1 < len(blocks):
            j, wide = span[0], len(blocks[k + 1])
            link = np.zeros((n, wide * rows))
            link[i, i] = u2[:, j]
            link[i + rows, i] = u1[:, j + 1]
            if wide == 2:
                link[i + rows, i + rows] = u2[:, j + 1]
        else:
            link = np.zeros((n, 0))
        both = np.linalg.solve(a, np.hstack([link, b]))
        gains.append(both[:, :-3])
        partials.append(both[:, -3:])

    out = np.empty_like(x)
    later = np.zeros((0, 3))
    for span, gain, own in zip(reversed(blocks), reversed(gains), reversed(partials)):
        later = own - gain @ later
        for m, j in enumerate(span):
            out[:, j] = later[m * rows:(m + 1) * rows]
    return out
