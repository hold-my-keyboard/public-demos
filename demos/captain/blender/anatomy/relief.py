"""Centimetre heights for localized skin folds on the fitted, neutral head."""

import numpy as np

from .performance import lid_edges
from .sculpt import smooth


def _bell(distance, width):
    return np.exp(-np.square(distance / width))


def _furrow(distance, width):
    # A shallow compression ridge on either side of a narrow valley.
    return .28*_bell(distance, 2.35*width) - 1.28*_bell(distance, width)


def dents(xyz):
    """Return signed height along the outward normal, one float per UV sample."""
    from .projection import portrait

    x,y,z = xyz
    result = np.zeros_like(x, dtype=float)
    face = (z>2.6) & (z<18.2) & (y<-3.7)
    if face.any():
        a,b,h = xyz[:,face]
        r = abs(a)
        # Frown creases diverge at the corrugator, then fade into the forehead.
        glabella = r-.31-.115*(h-12.52)-.045*np.sin(3*h+.55*a)
        relief = .031*_furrow(glabella, .098)*_bell(h-12.98-.11*a, .88)
        relief += .015*_furrow(r-.97-.29*(h-13.23),.084)*_bell(h-13.58,.62)
        for level, width, depth in ((14.23,2.2,.013),(14.92,3.21,.011),(15.54,2.78,.007)):
            bend = .038*a*a + .063*np.sin(a*2.13+level)+.019*np.sin(6.2*a)
            relief += depth*_furrow(h-level+bend,.066)*_bell(a-.24,width)

        # Match the oblique split in the reference brow. The healed edge
        # catches light alongside the depression on the character's left.
        u,v = portrait(a,b,h)
        split = (u-288.5+.19*(v-254))*.097 + .014*np.sin(9*h)
        ridge = .017*_bell(split-.091,.064)-.037*_bell(split,.062)
        relief += ridge*_bell(v-254,7.25)*smooth(1.3,2.4,a)

        upper,lower = lid_edges(a)
        lids = smooth(1.83,2.44,r)*smooth(4.57,3.92,r)
        relief += lids*(.022*_furrow(h-upper-.31,.079)+.013*_furrow(h-lower+.16,.067))
        eye_h = h-np.where(a>0,11.4,11.09)
        lateral = r-4.37
        for offset, slope in ((.07,.23),(-.06,-.08),(-.21,-.43)):
            fold = eye_h-offset-slope*lateral+.075*lateral**2+.021*np.sin(8*a)
            relief += .011*_furrow(fold,.057)*_bell(lateral-.64,.52)

        # Vertical lip striae fan toward the corners. Phase distortion and
        # interrupted peaks keep individual folds from forming a regular comb.
        mouth = h-4.37+.026*a*a
        phase = 26*a/(1+.073*mouth) + 1.26*np.sin(6.67*a+.75*mouth)
        phase += .46*np.sin(12*a-5*mouth)
        striae = (.5+.5*np.cos(phase))**3 * (.78+.22*np.sin(11*a+mouth*8))
        vermilion = _bell(mouth-.31,.21)+_bell(mouth+.28,.245)
        relief -= .011*striae*vermilion*smooth(2.26,1.48,r)
        relief += .013*_furrow(r-2.29+.42*mouth,.076)*_bell(mouth+.08,.31)
        result[face] = relief*smooth(-3.7,-6.8,b)

    from .complexion import relief as profile_relief
    return result + profile_relief(xyz)


def attach(tree, shader, height, positions):
    """Convert the local height field into tangent normals in UV texel units."""
    import bpy
    size = len(height)
    normal = np.zeros((size, size, 4), dtype='f')
    for axis in (0, 1):
        slope = np.gradient(height, axis=axis)
        scale = np.linalg.norm(np.gradient(positions, axis=axis), axis=2)
        normal[:,:,1-axis] = np.where((scale>.004)&(scale<.09),
                                       np.clip(-slope / np.maximum(.005,scale),-.48,.48),0.)
    normal[:,:,2] = 1.
    normal[:,:,:3] /= np.linalg.norm(normal[:,:,:3],axis=2,keepdims=True)
    normal[:,:,:3] = normal[:,:,:3]*.5 + .5
    normal[:,:,3] = 1.
    # Quantize sub-visible changes to keep flat regions compressible.
    normal[np.abs(normal-.5) < .006] = .5
    image = bpy.data.images.new('Face • fine creases and healed scar', size, size, alpha=False)
    image.colorspace_settings.name = 'Non-Color'
    image.pixels.foreach_set(normal.ravel())
    image.pack()
    tex = tree.nodes.new('ShaderNodeTexImage')
    tex.image = image
    tex.location = -770, -170
    bump = tree.nodes.new('ShaderNodeNormalMap')
    bump.inputs['Strength'].default_value = .73
    bump.location = -430, -180
    tree.links.new(tex.outputs['Color'], bump.inputs['Color'])
    tree.links.new(bump.outputs['Normal'], shader.inputs['Normal'])
