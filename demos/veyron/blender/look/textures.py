"""Tileable surface textures drawn with numpy: no image files go into the car."""
import bpy
import numpy as np

# Size of one tile on the car in millimetres. Turned metal carries its own layout.
TILE = {'Carbon': 60, 'Leather | Main': 150, 'Leather | Dark': 150, 'Carpet': 66}


def _image(name, pixels, colour=False):
    h, w = pixels.shape[:2]
    rgba = np.ones((h, w, 4), np.float32)
    rgba[..., :pixels.shape[2]] = np.clip(pixels, 0, 1)
    im = bpy.data.images.new(name, w, h, alpha=False)
    im.colorspace_settings.name = 'sRGB' if colour else 'Non-Color'
    im.pixels.foreach_set(rgba[::-1].ravel())
    im.update()
    im.pack()
    return im


def _normals(height, scale):
    """Tangent-space normals of a periodic height field. X runs right, Y up."""
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * scale / 2
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * scale / 2
    n = np.stack([-dx, dy, np.ones_like(dx)], -1)
    return _pack(n)


def _pack(n):
    n = n / np.linalg.norm(n, axis=-1, keepdims=True)
    return n * .5 + .5


def _noise(size, low, high, seed):
    """Periodic noise limited to a band of wavelengths, in cycles per tile."""
    rng = np.random.default_rng(seed)
    f = np.fft.fftfreq(size, 1 / size)
    r = np.hypot(*np.meshgrid(f, f))
    band = np.exp(-((np.log(np.maximum(r, .5)) - np.log(np.sqrt(low * high))) / (np.log(high / low) / 2)) ** 2)
    g = np.fft.ifft2(np.fft.fft2(rng.normal(size=(size, size))) * band).real
    return g / g.std()


def _cells(size, count, seed):
    """Distance to the two nearest jittered points of a periodic lattice."""
    rng = np.random.default_rng(seed)
    p = rng.uniform(.12, .88, (count, count, 2))
    y, x = np.mgrid[0:size, 0:size] * count / size
    cx, cy = np.floor(x).astype(int), np.floor(y).astype(int)
    best = np.full((2, size, size), 9.0)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            q = p[(cy + j) % count, (cx + i) % count]
            d = np.hypot(cx + i + q[..., 0] - x, cy + j + q[..., 1] - y)
            best = np.sort(np.concatenate([best, d[None]]), 0)[:2]
    return best


def turned(size=768, spots=6):
    """Engine turning: overlapping spots, each a shallow cone of circular scratches."""
    y, x = np.mgrid[0:size, 0:size] * spots / size
    normal = np.zeros((size, size, 3))
    normal[..., 2] = 1
    shade = np.ones((size, size))
    rng = np.random.default_rng(4)
    ring_noise = rng.normal(size=400)
    for row in range(-2, spots * 2 + 3):
        cy = row * .5
        shift = .5 * (row % 2)
        k = np.round(x - shift)
        dx, dy = x - shift - k, y - cy
        r = np.hypot(dx, dy)
        on = (r < .56) & (np.abs(dy) < .56)
        # Rows lap over the ones before them, leaving the familiar fish scales.
        a = np.arctan2(dy, dx)
        scratch = np.interp(r * 700, np.arange(400), ring_noise) * .035
        tilt = .095 * np.minimum(r / .10, 1) + scratch
        n = np.stack([np.cos(a) * tilt, -np.sin(a) * tilt, np.ones_like(tilt)], -1)
        normal[on] = n[on]
        shade[on] = (.90 + .10 * np.clip(r / .5, 0, 1) - .15 * np.exp(-((r - .55) / .018) ** 2))[on]
    colour = shade[..., None] * [1.0, 1.0, 1.0]
    return colour * .92, _pack(normal)


def carbon(size=512, tows=24):
    """Two-by-two twill. Warp and weft catch the light at right angles."""
    y, x = np.mgrid[0:size, 0:size] * tows / size
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    u, v = x - i - .5, y - j - .5
    warp = (i + j) % 4 < 2
    across = np.where(warp, u, v)
    fibre = _noise(size, 90, 240, 2) * .03
    lean = np.sin(across * np.pi) * .30
    n = np.stack([np.where(warp, lean + fibre, 0), np.where(warp, 0, -lean + fibre), np.ones((size, size))], -1)
    edge = 1 - .55 * np.clip(np.abs(across) * 2, 0, 1) ** 6
    tone = np.where(warp, .066, .026) * edge * (1 + fibre * 2.5)
    return (tone[..., None] * [1, 1.02, 1.06]) ** (1 / 2.2), _pack(n)


def leather(size=1024, seed=7):
    near, far = _cells(size, 92, seed)
    fine, wide = _cells(size, 170, seed + 1)
    grain = np.clip((far - near) * 2.2, 0, 1) ** .6 + .28 * np.clip((wide - fine) * 2, 0, 1) ** .6
    creases = _noise(size, 4, 18, seed + 2)
    return _normals(grain + .10 * creases, 1.55)


def carpet(size=512):
    tuft = _noise(size, 60, 150, 11)
    soft = _noise(size, 3, 10, 12)
    return np.clip(.78 + .13 * tuft + .05 * soft, .3, 1.2), _normals(tuft, .85)


def _bump(m, bsdf, image, strength):
    tree = m.node_tree
    node = tree.nodes.new('ShaderNodeTexImage')
    node.image = image
    bump = tree.nodes.new('ShaderNodeNormalMap')
    bump.inputs['Strength'].default_value = strength
    tree.links.new(node.outputs['Color'], bump.inputs['Color'])
    tree.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])


def library():
    """Setter for each texture, keyed by the name a finish refers to."""
    made = {}

    def once(name, build):
        if name not in made:
            made[name] = build()
        return made[name]

    def tint(m, bsdf, image):
        """Multiply a greyscale pattern by the finish colour, as glTF does."""
        tree = m.node_tree
        node = tree.nodes.new('ShaderNodeTexImage')
        node.image = image
        mix = tree.nodes.new('ShaderNodeMix')
        mix.data_type, mix.blend_type = 'RGBA', 'MULTIPLY'
        mix.inputs['Factor'].default_value = 1
        ports = [s for s in mix.inputs if s.type == 'RGBA']
        ports[1].default_value = bsdf.inputs['Base Color'].default_value[:]
        tree.links.new(node.outputs['Color'], ports[0])
        out = next(s for s in mix.outputs if s.type == 'RGBA')
        tree.links.new(out, bsdf.inputs['Base Color'])

    def set_turned(m, bsdf):
        c, n = turned()
        tint(m, bsdf, once('Turned colour', lambda: _image('Turned colour', c, True)))
        _bump(m, bsdf, once('Turned normal', lambda: _image('Turned normal', n)), 1.0)

    def set_carbon(m, bsdf):
        c, n = carbon()
        bsdf.inputs['Base Color'].default_value = (1, 1, 1, 1)
        tint(m, bsdf, once('Carbon colour', lambda: _image('Carbon colour', c, True)))
        _bump(m, bsdf, once('Carbon normal', lambda: _image('Carbon normal', n)), .8)

    def set_leather(m, bsdf):
        _bump(m, bsdf, once('Leather normal', lambda: _image('Leather normal', leather())), .55)

    def set_carpet(m, bsdf):
        c, n = carpet()
        tint(m, bsdf, once('Carpet colour', lambda: _image('Carpet colour', np.repeat(c[..., None], 3, 2) ** (1 / 2.2), True)))
        _bump(m, bsdf, once('Carpet normal', lambda: _image('Carpet normal', n)), .9)

    return {'turned': set_turned, 'carbon': set_carbon, 'leather': set_leather, 'carpet': set_carpet}
