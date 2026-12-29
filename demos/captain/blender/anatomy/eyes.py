"""Radial iris fibres, tear-line shading and eyelash tapers following the lids."""
from math import cos, pi, sin, sqrt
from random import Random

import bpy
import numpy as np
from mathutils import Vector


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


def globe(sign, mat, rng):
    vertices, faces, colors = [], [], []
    center = Vector((sign*3.14, -6.53, 11.045 + sign*.157))
    rings = [(0.003, 0), (.227, 0), (.248, .4), (.30, .96), (.35, .73),
             (.435, .66), (.49, .5), (.53, .28), (.563, .13), (.596, .08),
             (.621, -1), (.7, -1), (.8, -1), (.94, -1), (1.1, -1), (1.3, -1), (1.49, -1)]
    count = 128
    streak = [rng.uniform(.38, 1.35) for _ in range(count)]
    gaze = Vector((.18, -1, -.01)).normalized()
    tangent = Vector((1, .18, 0)).normalized()
    up = gaze.cross(tangent)
    for k, (radius, iris) in enumerate(rings):
        for i in range(count):
            angle = 2*pi*i/count
            offset = radius * (cos(angle)*tangent + sin(angle)*up)
            cornea = .045 * max(0, 1 - (radius/.61)**2)
            p = center + offset + gaze * (sqrt(1.54**2-radius**2) + cornea)
            vertices.append(tuple(p))
            ao = .27 + .73 * max(0, 1 - ((p.z-center.z+.07)/.59)**2 - .54*(radius/1.3)**2)
            if iris >= 0:
                value = iris * streak[i] * rng.uniform(.7, 1.3)
                rgb = (.005 + .165*value, .002 + .064*value, .002 + .023*value)
            else:
                rgb = (.24, .21 - .044*radius, .19 - .047*radius)
            colors.append((*[c*ao for c in rgb], 1))
            j = k*count+i
            nxt = k*count+(i+1)%count
            if k:
                faces.append((j-count, j, nxt, nxt-count))
    faces.append(tuple(reversed(range(count))))
    surface('Oculus • ' + ('L' if sign==1 else 'R'), vertices, faces, mat, colors)


def lashes(sign, mat, rng):
    vertices, faces = [], []
    for i in range(85):
        t = rng.uniform(.04, .98)
        x = 1.86 + t * 2.56
        arch = sin(t*pi)**.78
        z = 10.82 + .23*t + .51*arch + (.11+.14*(x-3)+sign*.05*x)*.96
        y = -7.99 - .163*arch + .42*t**3
        p = Vector((sign*x, y, z))
        length = (.13 + .33*t)*rng.uniform(.6, 1.1)
        for k in range(4):
            u = k/3
            point = p + length * Vector((sign*(.85*t-.1)*u, -.79*u, .72*u*u - .24*u))
            for side in (-1,1):
                vertices.append(tuple(point + Vector((sign * side * .013 * (1.01-u), 0, 0))))
            j = len(vertices)
            if k:
                faces.append((j-4, j-3, j-1, j-2))
    surface('Lash fan', vertices, faces, mat)


def build():
    rng = Random(173)
    mat = material('Eyes | burnt umber', (.2, .1, .08), .27, True)
    mat.node_tree.nodes.get('Principled BSDF').inputs['Specular IOR Level'].default_value = .14
    fibre = material('Lashes | espresso', (.009, .004, .003), .55)
    for sign in (-1, 1):
        globe(sign, mat, rng)
        lashes(sign, fibre, rng)
