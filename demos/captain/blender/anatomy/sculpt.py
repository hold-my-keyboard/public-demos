"""Fit HM08 control loops to the captain in centimetres, preserving the scalp for the groom."""
from pathlib import Path

import bpy
import numpy as np
from .registration import lid_shift, register
from .ears import sculpt_ears


def smooth(a, b, x):
    s = np.clip((x - a) / (b - a), 0., 1.)
    return s * s * (3. - 2. * s)


def load_body():
    positions, texture, faces = [], [], []
    with Path(__file__).with_name('base.obj').open() as source:
        for line in source:
            if line.startswith('v '):
                x, up, front = map(float, line.split()[1:])
                positions.append([x * 10, 5.95 - front * 10, up * 10 - 61.9])
            elif line.startswith('vt '):
                texture.append([float(n) for n in line.split()[1:]])
            elif line.startswith('g ') and line.strip() != 'g body':
                break
            elif line.startswith('f '):
                faces.append([[int(n) - 1 for n in pair.split('/')] for pair in line.split()[1:]])
    return np.array(positions), np.array(faces), np.array(texture)


def load_cage(full):
    points, corners, texture = load_body()
    if not full:
        corners = corners[(points[corners[:, :, 0], 2] > -4.35).all(axis=1)]
    indices, loops = np.unique(corners[:, :, 0].ravel(), return_inverse=True)
    return points[indices], loops.reshape(-1, 4), texture[corners[:, :, 1]]


def fit(points):
    x, y, z = points.T
    u = abs(x)
    front = smooth(-3, -7, y)

    def bell(cx, cz, wx, wz):
        return np.exp(-((u-cx)/wx)**2 - ((z-cz)/wz)**2) * front

    # Planar jaw, pronounced chin and high zygomatic arches.
    jaw = smooth(8.2, 3.8, z) * smooth(-1, 1.2, z) * smooth(2, -1, y)
    width = 1 + .065 * jaw + .025 * bell(2, 1.4, 3, 2)
    cheek = bell(4.6, 8.9, 2.35, 1.6)
    nx = x * width + np.sign(x) * (.16 * cheek + .18 * bell(1.4, 7, .8, .8))
    nx += .39 * bell(4.2, 3.7, 2.2, 2.85) * smooth(-1, -3, x)
    ny = y - .57 * bell(0, 1.6, 3, 2.1) - .38 * cheek + .18 * bell(4.3, 5.9, 1.6, 1.5)
    ny -= .42 * bell(.15, 8.1, .87, 1.5) + .23 * bell(1.62, 12.6, 2.7, .95)
    ny += .25 * bell(0, 4.6, 2.15, 1.4)
    # Draw the inner brow down, lift the outer canthus and set a firm closed mouth.
    nz = z + .35 * bell(0, 7.4, 1.25, 1.4) + .16 * bell(1, 4.2, 2, 1.3)
    nz += (.11 + .14*(u-3) + .05*x) * bell(3, 10.96, 2.4, 1.1)
    nz += lid_shift(x) * bell(3.1, 11, 2.3, 1.24)
    nz += .086*bell(1.5,.57,1.65,.77)
    nz -= .21 * bell(1.25, 12.5, 1.8, .85) + .12 * bell(2.35, 4.2, .6, .5)
    # Compress the trapezius into a cut neck inside the high collar.
    neck = smooth(3.4, -2.65, z) * smooth(-5.4, -2.2, y)
    depth = y - 3.1
    length = np.maximum(np.hypot(x, depth), .001)
    radius = np.minimum(length, 5.0) + .25 * smooth(-1, -4, z)
    nx += (x * radius / length - nx) * neck
    ny += (1 + depth * radius / length - ny) * neck
    nz -= smooth(-.9, -4.4, z) * 8.
    # Keep a layer of clearance inside the turned collar. The back rim
    # passes high under the occiput while the front sits below the chin.
    fit_ring = smooth(5., 1.9, nz) * smooth(-5.7, -2.7, ny)
    distance = np.hypot(nx - 1.16, ny - .99)
    fraction = fit_ring * np.maximum(0., 1 - 5.12 / np.maximum(distance, .001))
    nx += (1.16 - nx) * fraction
    ny += (.99 - ny) * fraction
    return register(np.column_stack([nx, ny, nz]))


def refine(head):
    bpy.context.view_layer.objects.active = head
    modifier = head.modifiers.new('Catmull-Clark • facial loops', 'SUBSURF')
    modifier.levels = modifier.render_levels = 1
    bpy.ops.object.modifier_apply(modifier=modifier.name)


def build(transform=None):
    from . import body
    points, faces, coords = load_cage(transform is not None)
    mesh = bpy.data.meshes.new('Captain • continuous HM08 topology')
    positions = fit(points)
    if transform is not None:
        positions, arms = body.fit(points, positions, transform)
    mesh.from_pydata(positions, [], faces.tolist())
    if transform is not None:
        mask = mesh.attributes.new('arm', 'FLOAT', 'POINT')
        mask.data.foreach_set('value', arms.astype('f'))
    mesh.uv_layers.new(name='Scan').data.foreach_set('uv', coords.astype('f').ravel())
    mesh.polygons.foreach_set('use_smooth', np.ones(len(mesh.polygons), dtype=bool))
    head = bpy.data.objects.new('Captain • continuous anatomy', mesh)
    bpy.context.collection.objects.link(head)
    refine(head)
    sculpt_ears(head.data)
    return head
