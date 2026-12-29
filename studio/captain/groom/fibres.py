"""Striated pigment and tangent normals for the hair below the visible fibres."""

import bpy
import numpy as np


def _strand_maps():
    rng = np.random.default_rng(72)
    width, height = 1024, 512
    u = np.arange(width)[None,:]/width
    t = 2*np.pi*np.arange(height)[:,None]/height
    # Periodic displacement in both axes lets independent lock UVs tile.
    x = u + .0035*np.sin(t + 14*np.pi*u) + .0021*np.sin(2*t-36*np.pi*u)
    x += .0011*np.sin(3*t+46*np.pi*u) + .00042*np.cos(5*t+200*np.pi*u)
    pigment = np.zeros_like(x)
    for n,amplitude in ((27,.18),(100,.18),(236,.22),(550,.33),(932,.15)):
        lane = rng.normal(size=n)
        pigment += amplitude*np.interp(x, np.arange(n)/n, lane, period=1)
    streak = np.clip(1+pigment, .25, 2.7)
    colour = np.clip(streak[...,None]*np.array([.096,.076,.068]), 0, 1)
    slope = np.gradient(pigment, axis=1)*1.37
    normal = np.stack((-slope, -.05*np.gradient(pigment,axis=0), np.ones_like(x)), axis=-1)
    normal = .5 + .5*normal/np.linalg.norm(normal, axis=-1, keepdims=True)
    return colour,normal


def _map(nodes, data, label, space):
    height,width = data.shape[:2]
    image = bpy.data.images.new(label, width, height, alpha=False)
    image.colorspace_settings.name = space
    pixels = np.ones((height,width,4),dtype=np.float32)
    pixels[:,:,:3] = data
    image.pixels.foreach_set(pixels.ravel())
    image.update()
    image.pack()
    texture = nodes.new('ShaderNodeTexImage')
    texture.image = image
    return texture


def material(label, detail=False):
    mat = bpy.data.materials.new(f'Hair | {label}')
    mat.use_nodes = True
    tree = mat.node_tree
    nodes = tree.nodes
    bsdf = nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value = .55 if detail else .66
    bsdf.inputs['Specular IOR Level'].default_value = .12 if detail else .075
    if detail:
        paint = nodes.new('ShaderNodeVertexColor')
        paint.layer_name = 'Tone'
        paint.location = (-455,350)
        tree.links.new(paint.outputs['Color'],bsdf.inputs['Base Color'])
    else:
        tint,relief = _strand_maps()
        paint = _map(nodes,tint,'Espresso melanin','sRGB')
        paint.location = (-580,350)
        bump = _map(nodes,relief,'Fibre relief','Non-Color')
        bump.location = (-800,0)
        tangent = nodes.new('ShaderNodeNormalMap')
        tangent.location = (-440,0)
        tree.links.new(paint.outputs['Color'],bsdf.inputs['Base Color'])
        tree.links.new(bump.outputs['Color'],tangent.inputs['Color'])
        tree.links.new(tangent.outputs['Normal'],bsdf.inputs['Normal'])
    return mat
