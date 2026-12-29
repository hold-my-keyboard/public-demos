"""Estimate the cloth spectrum in the supplied photograph and resynthesize yarn dye."""
import bpy
import numpy as np


def spectrum(board):
    # Small squares of untrimmed twill, excluding seams, lettering and edges.
    locations = ((311,519), (323,535), (450,542), (478,548), (486,605))
    image = bpy.data.images.load(str(board))
    width,height = image.size
    rgba = np.empty(width*height*4, dtype='f')
    image.pixels.foreach_get(rgba)
    source = rgba.reshape(height,width,4)[::-1,:,:3]
    bpy.data.images.remove(image)
    length = 24
    half = length//2
    patches = np.array([source[v-half:v+half,u-half:u+half] for u,v in locations])
    # Remove the best fitting quadratic illumination field in log luminance.
    # Only spectral energy is retained. No photograph or camera is used at runtime.
    values = np.log(np.maximum(patches @ [.26,.64,.10], .02))
    y,x = np.mgrid[-1:1:length*1j,-1:1:length*1j]
    design = np.stack((x*0+1,x,y,x*x,y*y,x*y),axis=2).reshape(-1,6)
    column = values.reshape(len(patches),-1).T
    fit = np.linalg.lstsq(design, column, rcond=None)[0]
    residual = (column - design @ fit).T.reshape(values.shape)
    window = np.outer(np.hanning(length),np.hanning(length))
    fft = np.fft.fft2(residual*window)
    power = np.mean(abs(fft)**2, axis=0)
    return power, float(np.median(np.std(residual,axis=(1,2))))


def dye_map(board, weave, centimetres):
    from anatomy.projection import SCALE
    power, deviation = spectrum(board)
    size = len(weave)
    n = len(power)
    # Interpolate the measured 2D power spectrum onto a periodic grid at
    # the garment's physical scale, retaining directional correlations.
    rng = np.random.default_rng(941)
    f = np.fft.fftfreq(size) * size / (centimetres*SCALE)
    u,v = np.meshgrid(f,-f)
    x,y = (u*n)%n,(v*n)%n
    i,j = np.floor(x).astype(int),np.floor(y).astype(int)
    dx,dy = x-i, y-j
    spectrum2 = ((1-dy)*((1-dx)*power[j,i]+dx*power[j,(i+1)%n]) +
                 dy*((1-dx)*power[(j+1)%n,i]+dx*power[(j+1)%n,(i+1)%n]))
    spectrum2 *= np.exp(-(np.hypot(u,v)/.52)**6)
    spectrum2[0,0] = 0
    phases = np.fft.fft2(rng.normal(size=(size,size)))
    yarn = np.fft.ifft2(phases * np.sqrt(spectrum2)).real
    # The board is gamma encoded. Derive a linear reflectance modulation,
    # allowing for mip filtering and the soft highlight of the fabric.
    yarn *= 5.75*deviation / max(yarn.std(),1.e-8)
    flick = .064*rng.standard_normal(yarn.shape)
    fibers = np.exp(yarn + .093*weave + flick)
    reflectance = np.clip(fibers / fibers.mean()*.69,.29,1.)
    mean = reflectance.mean()
    def layer(name, contrast):
        # Light woven tape has much less relative variation than the navy
        # wool. Keep the reflectance mean constant across both finishes.
        rgb = 1.055 * (mean + contrast*(reflectance-mean))**(1/2.4) - .055
        pixels = np.ones((size,size,4),dtype='f')
        pixels[:,:,:3] = rgb[:,:,None]
        image = bpy.data.images.new(name,size,size,alpha=False)
        image.pixels.foreach_set(pixels.ravel())
        image.pack()
        return image
    return layer('Measured twill • dye and nap',1.), layer('Linen • compact weave',.19), mean


def apply(mat, image):
    tree = mat.node_tree
    tint = next(n for n in tree.nodes if n.type == 'VERTEX_COLOR')
    tint.location = (-850,560)
    woven = tree.nodes.new('ShaderNodeTexImage')
    woven.image = image
    woven.location = (-850,335)
    blend = tree.nodes.new('ShaderNodeMix')
    blend.location = (-425,340)
    blend.data_type = 'RGBA'
    blend.blend_type = 'MULTIPLY'
    blend.inputs[0].default_value = 1
    tree.links.new(tint.outputs['Color'],blend.inputs[6])
    tree.links.new(woven.outputs['Color'],blend.inputs[7])
    tree.links.new(blend.outputs[2],tree.nodes.get('Principled BSDF').inputs['Base Color'])
