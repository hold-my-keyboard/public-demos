"""Fan pure-geometry work out over forked processes. Blender itself is never called there."""
import multiprocessing as mp
import os

import numpy as np

_shared = {}


def _run(job):
    work, start, stop = job
    return work(_shared['context'], start, stop)


def spread(work, count, context, least=400):
    """Concatenate work(context, start, stop) over slices of range(count)."""
    cores = min(os.cpu_count() or 1, 28)
    if count < least * 2 or cores < 2 or not hasattr(os, 'fork'):
        return work(context, 0, count)
    edges = np.linspace(0, count, cores * 4 + 1).astype(int)
    _shared['context'] = context
    try:
        with mp.get_context('fork').Pool(cores) as pool:
            parts = pool.map(_run, [(work, a, b) for a, b in zip(edges[:-1], edges[1:]) if b > a], 1)
    finally:
        _shared.clear()
    return np.concatenate(parts)
