"""Radial iris fibres, tear-line shading and eyelash tapers following the lids."""
from math import cos, pi, sin, sqrt
from random import Random

import bpy
import numpy as np
from mathutils import Vector
from . import performance


def sculpt_lids(head):
    """Seat the soft lid rims over the globe and tuck the upper fold below the brow."""
    mesh = head.data
    xyz = np.array([v.co[:] for v in mesh.vertices])
    x, y, z = xyz.T
    u = abs(x)
    upper, lower = performance.socket_edges(x)
    high, low = performance.lid_edges(x)
    radial = ((u-3.22)/1.58)**2
    orbital = np.exp(-radial*radial) * performance.smooth(-6.84, -7.57, y)
    above = z - upper
    below = lower - z
    top = performance.smooth(-.42, -.035, above)
    bottom = performance.smooth(-.42, -.035, below)
    z += orbital * (top * (high-upper)*np.exp(-(above/.75)**2)
                    + bottom * (low-lower)*np.exp(-(below/.72)**2))
    hood = (.066*np.exp(-((above-.09)/.16)**2)
            - .096*np.exp(-((above-.29)/.095)**2)
            + .146*np.exp(-((above-.5)/.25)**2))
    roll = (.116*np.exp(-((below-.17)/.15)**2)
            - .062*np.exp(-((below-.38)/.10)**2)
            + .088*np.exp(-((below-.65)/.31)**2))
    y -= orbital * (top * hood + bottom * roll)
    mesh.vertices.foreach_set('co', xyz.astype('f').ravel())
    mesh.update()


def material(name, color, rough, painted=False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    shader = tree.nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value = rough
    shader.inputs['Base Color'].default_value = (*color, 1.)
    if painted:
        layer = tree.nodes.new('ShaderNodeVertexColor')
        layer.layer_name = 'Pigment'
        layer.location = -450, 220
        tree.links.new(layer.outputs['Color'], shader.inputs['Base Color'])
    return mat


def surface(name, vertices, faces, mat, pigment=None):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(mat)
    mesh.polygons.foreach_set('use_smooth', np.ones(len(faces), dtype=bool))
    if pigment is not None:
        c = mesh.color_attributes.new(name='Pigment', type='FLOAT_COLOR', domain='POINT')
        c.data.foreach_set('color', np.array(pigment, dtype='f').ravel())
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def globe(sign, mat, rng):
    vertices, faces, colors = [], [], []
    center = Vector((sign*3.14, -6.53, 11.124 + sign*.076))
    rings = [(0.003, 0), (.227, 0), (.248, .4), (.30, .96), (.35, .73),
             (.435, .66), (.49, .5), (.53, .28), (.563, .13), (.596, .08),
             (.621, -1), (.7, -1), (.8, -1), (.94, -1), (1.1, -1), (1.3, -1), (1.49, -1)]
    count = 128
    streak = [rng.uniform(.38, 1.35) for _ in range(count)]
    # Both eyes fix at the same distant point with slight convergence.
    gaze = Vector((.158-sign*.018, -1, -.011-sign*.015)).normalized()
    tangent = Vector((1, gaze.x/-gaze.y, 0)).normalized()
    up = gaze.cross(tangent)
    for k, (radius, iris) in enumerate(rings):
        for i in range(count):
            angle = 2*pi*i/count
            offset = radius * (cos(angle)*tangent + sin(angle)*up)
            cornea = .045 * max(0, 1 - (radius/.61)**2)
            p = center + offset + gaze * (sqrt(1.54**2-radius**2) + cornea)
            vertices.append(tuple(p))
            ao = .17 + .83 * max(0, 1 - ((p.z-center.z+.109)/.58)**2 - .55*(radius/1.3)**2)
            if iris >= 0:
                value = iris * streak[i] * rng.uniform(.7, 1.3)
                rgb = (.003 + .098*value, .0016 + .041*value, .0017 + .016*value)
            else:
                rgb = (.163, .147 - .033*radius, .13 - .036*radius)
            colors.append((*[c*ao for c in rgb], 1))
            j = k*count+i
            nxt = k*count+(i+1)%count
            if k:
                faces.append((j-count, j, nxt, nxt-count))
    faces.append(tuple(reversed(range(count))))
    obj = surface('Oculus • ' + ('L' if sign==1 else 'R'), vertices, faces, mat, colors)
    performance.gaze(obj, vertices, center)


def lashes(sign, mat, rng):
    vertices, faces = [], []
    for i in range(85):
        t = rng.uniform(.04, .98)
        x = 2.05 + t * 2.32
        z = performance.lid_edges(sign*x)[0] + .04
        y = np.interp(x, [2.05,2.5,3.14,3.8,4.1,4.38], [-7.99,-8.15,-8.26,-8.13,-8.01,-7.86])
        p = Vector((sign*x, y, z))
        length = (.19 + .39*t)*rng.uniform(.65, 1.16)
        for k in range(4):
            u = k/3
            point = p + length * Vector((sign*(.85*t-.1)*u, -.79*u, .72*u*u - .24*u))
            for side in (-1,1):
                vertices.append(tuple(point + Vector((sign * side * .013 * (1.01-u), 0, 0))))
            j = len(vertices)
            if k:
                faces.append((j-4, j-3, j-1, j-2))
    obj = surface('Lash fan', vertices, faces, mat)
    performance.eyelids(obj, np.array(vertices), lashes=True)


def build():
    rng = Random(173)
    mat = material('Eyes | burnt umber', (.2, .1, .08), .27, True)
    mat.node_tree.nodes.get('Principled BSDF').inputs['Specular IOR Level'].default_value = .14
    fibre = material('Lashes | espresso', (.009, .004, .003), .55)
    for sign in (-1, 1):
        globe(sign, mat, rng)
        lashes(sign, fibre, rng)
