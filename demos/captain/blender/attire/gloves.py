"""Pose the HM08 hand in a relaxed curl and fit a reinforced kid-leather glove."""

from math import cos, sin, tau
from bisect import bisect

import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from anatomy import sculpt
from wardrobe.geometry import Piece, bell, ramp, steps


def wrist_coordinates(points):
    # Basis from the wrist, middle knuckle, and index-to-little knuckle span.
    wrist = (43.12, -11.62, -37.38)
    return (points - wrist) @ np.array([
        [.81949, .48365, .30744],
        [-.10488, .65397, -.74922],
        [.56342, -.58173, -.58664],
    ])


def pattern():
    points, corners, _ = sculpt.load_body()
    x, y, d = wrist_coordinates(points).T
    keep = (d > -2.8) & (x * x + y * y < 9 ** 2)
    quads = corners[:, :, 0]
    quads = quads[keep[quads].all(axis=1)]
    indices, faces = np.unique(quads.ravel(), return_inverse=True)
    return np.column_stack((x, y, d))[indices], faces.reshape(-1, 4)


def curl(x, y, d, side):
    a = (max(0., d - 9) / 8.8)
    # The two hands close by different amounts. Tuck the pinkie and thumb in.
    # Beyond the webbing, translate entire finger cross sections together.
    k = d - 10.5
    finger = bisect((-1.25, 1.23 + .17 * k, 3.39 + .33 * k), y)
    thumb = ramp(-x, 1.45, 2.48) * ramp(-y, 2.1, 3.85) * ramp(d, 3, 8.5)
    fold = (.85, 1., 1.23, 1.45)[finger] * ramp(d, 10.5, 13)
    x = 1.07 * x + .48 - (.2 + .86 * a) * a * (1.9 + side * .42) * fold
    gather = (1.55, 0, -1.14, -.98)[finger]
    y -= .24 + .54 * a
    y += .93 * ramp(-y, 4.1, 6.9)
    y += gather * ramp(d, 10.5, (16.8, 17, 16.5, 13.65)[finger])
    if side < 0:
        # Close the saluting hand at each web without thinning the leather.
        y += (.32, 0, -.13, -.59)[finger] * ramp(d, 8.4, 10.95)
        y += (.29, 0, -.30, -.48)[finger] * ramp(d, 10.63, 12.5)
        if finger == 3:
            x += .68 * ramp(d, 9.3, 12.5)
            d += .81 * ramp(d, 8.6, 13)
        x += (.86 + .8 * ramp(d, 8.5, 10.23)) * thumb
        y += 2.24 * thumb
        d += 1.36 * thumb
    return Vector((x, y, -d + 1.49 * a * a * fold))


def at_wrist(coords, side):
    x, y, z = coords
    angle = (.105 if side < 0 else .175) * ramp(-z, -1, 5)
    return (side * (26 + x * cos(angle) + y * sin(angle) + .018 * z),
            -2 + y * cos(angle) - x * sin(angle) + .11 * z, -67 + z)


def make(side, m, glove):
    vertices, faces = glove
    p = Piece("Glove | " + ("right" if side < 0 else "left"))
    p.points = [curl(*v, side) for v in vertices]
    p.faces = [tuple(face) for face in faces]
    p.slots = [m.black]
    p.index = [0] * len(faces)
    p.smooth = [True] * len(faces)
    for x, y, z in p.points:
        v = .78 + .22 * ramp(x, -2, 1)
        v -= .22 * bell(z + 10, 1.65) * ramp(-x, -.75, .5)
        p.colors.append(tuple(c * v for c in m.black.diffuse_color[:3]) + (1,))
    hand = p.finish()
    mesh = hand.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.normal_update()
    for vert in bm.verts:
        vert.co += vert.normal * .092
    bmesh.ops.smooth_vert(bm, verts=list(bm.verts), factor=.44,
                          use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.to_mesh(mesh)
    bm.free()
    sculpt.refine(hand)
    mesh.update()
    tree = BVHTree.FromPolygons([v.co for v in mesh.vertices], [f.vertices for f in mesh.polygons])

    trim = Piece("Glove | bound panels")
    def pad(z, u, loft=.15):
        y = (.21 + .049 * z) + u * (1.55 + .155 * z)
        depth = z + .36 * u - .65 * u ** 4
        origin = Vector((6, y, -depth))
        p, norm, _, _ = tree.ray_cast(origin, (-1, 0, 0), 12)
        return (p + norm * loft) if p else Vector((.1, y, -depth))

    grid = steps(1.25, 8.09, 21)
    span = steps(-1, 1, 16)
    trim.panel([[pad(z, u, (.195 - .26 * u ** 14) * (1 - .94 * ramp(z, 7.62, 8.09)))
                 for u in span] for z in grid], m.polish)
    trim.cord([pad(z, -.957) for z in grid] + [pad(7.83, u) for u in span] +
              [pad(z, .957) for z in reversed(grid)], m.black, .067)
    for s in (-1, 1):
        trim.stitches([pad(z, s * .86, .2) for z in grid], m.thread, .32, .017)
    for u in (-.52, 0, .52):
        trim.cord([pad(z, u * (.68 + .043 * z), .22) for z in steps(2.88, 6.83, 12)],
                  m.black, .091, 6)

    edge = steps(0, tau, 32)[:-1]
    def cuff(a, d, rx, ry):
        return Vector((rx * cos(a), ry * sin(a), -d + .19 * cos(a)))
    trim.panel([[cuff(a, d, x, y) for a in edge] for d, x, y in
                ((-2, 2.57, 3.48), (-.4, 2.75, 3.5), (.6, 2.6, 3.46),
                 (1.71, 2.36, 3.44), (2.08, 2.25, 3.51), (2.38, 1.08, 2.01))],
               m.black, wrap=True)
    trim.cord([cuff(a, 1.65, 2.37, 3.47) for a in edge], m.polish, .136, 6, True)
    trim.stitches([cuff(a, 1.28, 2.53, 3.51) for a in edge + [tau]], m.thread, .39, .02)

    for obj in (hand, trim.finish()):
        # Keep baked world coordinates, so the export needs no mirrored scales.
        for vert in obj.data.vertices:
            vert.co = at_wrist(vert.co, side)
        if side < 0:
            obj.data.flip_normals()
        obj.data.update()
