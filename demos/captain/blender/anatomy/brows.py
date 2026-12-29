"""Short tapered brow fibres following the captain's brow ridge and scar."""
from math import pi, sin
from random import Random

from mathutils.bvhtree import BVHTree
import numpy as np

from . import eyes, performance


def build(head):
    rng = Random(751)
    data = head.data
    tree = BVHTree.FromPolygons([p.co for p in data.vertices], [f.vertices[:] for f in data.polygons])
    hairs, quads = [], []
    for side in (-1, 1):
        for _ in range(305):
            u = rng.uniform(.96,4.85)
            if side == 1 and 3.28 < u < 3.84:
                continue
            k = (u-.96)/3.89
            root = rng.gauss(0,.108)*(1-.53*k)
            rise = rng.uniform(.14,.39)*(1-k)**2
            span = rng.uniform(.23,.53)*(.55+.73*k)
            width = rng.uniform(.005,.014)
            for j in range(5):
                f = j*.25
                a = u + span*f
                ridge = np.interp(a,[.9,1.5,2.54,3.34,3.81,4.62,5.42],
                                  [12.34,12.44,12.82,13.05,13.06,12.92,12.46])
                z = ridge + root + rise*(f-.41) + .043*sin(f*pi) + .031*a*side
                point = tree.ray_cast((side*a,-15,z),(0,1,0))[0]
                if point is None:
                    break
                y = point.y - .023 - .036*sin(f*pi)
                i = len(hairs)
                for edge in (-1,1):
                    hairs.append((side*a,y,z + edge*width*(1.05-f)))
                if j:
                    quads.append((i-2,i-1,i+1,i))
    mat = eyes.material('Brows | dark umber', (.021,.011,.008), .79)
    obj = eyes.surface('Brow arcs', hairs, quads, mat)
    performance.expressions(obj, lids=False)
