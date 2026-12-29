"""Short-range ambient accessibility of the tailored uniform in bind pose."""
from math import cos, sin, sqrt
from mathutils.bvhtree import BVHTree


def uniform_tree(objects):
    points, faces = [], []
    for obj in objects:
        if not obj.name.startswith('Officer •'):
            continue
        first = len(points)
        points.extend(v.co[:] for v in obj.data.vertices)
        faces.extend([first+i for i in p.vertices] for p in obj.data.polygons)
    return BVHTree.FromPolygons(points, faces)


def accessibility(tree, vertex):
    # Cosine-weighted Fibonacci samples in the tangent frame. Limit the
    # horizon to nearby fabric and trim so larger shadows can move freely.
    n = vertex.normal
    t = n.orthogonal().normalized()
    b = n.cross(t)
    origin = vertex.co+n*.023
    occlusion = 0.
    for u,v,w in _DIRECTIONS:
        hit = tree.ray_cast(origin, t*u+b*v+n*w, 2.15)
        if hit[0] is not None:
            occlusion += (1.-hit[3]/2.15)**2
    return 1.-.74 * occlusion/len(_DIRECTIONS)


def _hemisphere(count):
    for i in range(count):
        phase = i * 2.399963229728653
        radius = sqrt((i+.5)/count)
        yield radius*cos(phase), radius*sin(phase), sqrt(1-radius*radius)


_DIRECTIONS = tuple(_hemisphere(20))
