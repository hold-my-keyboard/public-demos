"""Bake the left board portrait onto the sculpt using its own UV islands."""
import bpy
import numpy as np

from . import complexion
from .performance import lid_edges
from .sculpt import smooth

SIZE = 2048
# Landmark fit in the board's native pixel coordinates. Camera observes from the right
# and below, with the eye line climbing towards the visible ear.
YAW, ELEVATION, ROLL = .425, .208, .047
SCALE, CX, CY = 10.3, 297., 405.


def portrait(x, y, z):
    u = x * np.cos(YAW) + y * np.sin(YAW)
    w = y * np.cos(YAW) - x * np.sin(YAW)
    v = z * np.cos(ELEVATION) - w * np.sin(ELEVATION)
    return (CX + SCALE * (u * np.cos(ROLL) - v * np.sin(ROLL)),
            CY - SCALE * (v * np.cos(ROLL) + u * np.sin(ROLL)))


def raster(mesh):
    # Batched barycentric sampling avoids a Cycles bake and its GPU dependency.
    mesh.calc_loop_triangles()
    positions = np.array([p.co[:] for p in mesh.vertices])
    vertices = np.array([loop.vertex_index for loop in mesh.loops])
    uv = np.array([loop.uv[:] for loop in mesh.uv_layers.active.data]) * SIZE - .5
    triangles = np.array([tri.loops[:] for tri in mesh.loop_triangles])
    # The body below the mandarin collar uses a different material.
    triangles = triangles[positions[vertices[triangles],2].max(axis=1) > -5.8]
    for offset in range(0, len(triangles), 1024):
        loops = triangles[offset:offset+1024]
        corners = uv[loops]
        low = np.ceil(corners.min(axis=1)).astype(int)
        extent = np.maximum(0, np.floor(corners.max(axis=1)).astype(int) + 1 - low)
        count = extent.prod(axis=1)
        t = np.repeat(np.arange(len(loops)), count)
        index = np.arange(len(t)) - (np.cumsum(count)-count)[t]
        col = low[t, 0] + index % extent[t, 0]
        row = low[t, 1] + index // extent[t, 0]
        a, b, c = corners.transpose(1, 0, 2)
        bx, by = (b-a).T
        cx, cy = (c-a).T
        dx, dy = col-a[t, 0], row-a[t, 1]
        det = (bx*cy - cx*by)[t]
        det[abs(det) < 1e-9] = np.nan
        s = (dx*cy[t] - dy*cx[t]) / det
        r = (dy*bx[t] - dx*by[t]) / det
        mask = (s >= 0) & (r >= 0) & (s+r <= 1)
        weights = np.column_stack([1-s-r, s, r])[mask]
        xyz = np.einsum('ni,nij->nj', weights, positions[vertices[loops[t[mask]]]])
        yield row[mask], col[mask], xyz.T


def sample(source, u, v):
    # Pixel centres on the board are half-integers.
    u, v = np.clip(u-.5, 44, 554), np.clip(v-.5, 143, 653)
    i, j = u.astype(int), v.astype(int)
    f, g = (u-i)[:, None], (v-j)[:, None]
    return ((1-f) * ((1-g) * source[j, i] + g * source[j+1, i])
            + f * ((1-g) * source[j, i+1] + g * source[j+1, i+1]))


def _diffuse(source):
    # Estimate the broad illumination from surrounding skin, skipping brows,
    # nostrils, rim light and background. A box integral keeps the bake cheap.
    red, green, blue = np.moveaxis(source, 2, 0)
    valid = (red > .066) & (red < .47) & (red > 1.42 * blue) & (green > .24 * red)
    def box(channel):
        integral = np.pad(channel.astype(float), 15).cumsum(0).cumsum(1)
        return integral[30:, 30:] - integral[:-30, 30:] - integral[30:, :-30] + integral[:-30, :-30]
    light = (box(red * valid) + 6) / (box(valid) + 30)
    gain = np.clip(.204 / light, .62, 2.15) ** .60
    # Keep pores and flecks through bilinear interpolation and mip filtering.
    # Drive the detail gain with luminance, limiting it at high-contrast edges.
    value = np.log(.006 + .32*red + .61*green + .07*blue)
    low = value
    for axis in (0, 1, 0, 1):
        low = (.5*low + .25*np.roll(low, 1, axis) + .25*np.roll(low, -1, axis))
    return source * (gain * np.exp(np.clip((value-low)*1.34, -.33, .26)))[:, :, None]


def _spots(u, v, size, radius):
    # One irregular pigment cluster per region of the surface, independent
    # of UV island borders or the original portrait's sampling resolution.
    u, v = u / size, v / size
    i, j = np.floor(u), np.floor(v)
    def jitter(seed):
        return np.mod(np.sin(i * 127.1 + j * 311.7 + seed) * 43758.5453, 1.)
    dx = u - i - .17 - .66 * jitter(8)
    dy = v - j - .17 - .66 * jitter(25)
    scale = (radius[0] + (radius[1]-radius[0]) * jitter(59) ** 2) / size
    return np.exp(-((dx*dx + 1.3*dy*dy) / scale**2)**1.28) * jitter(93)


def skin(source, xyz):
    x, y, z = xyz
    ax = abs(x)
    def bell(a, width):
        return np.exp(-(a / width)**2)

    # Reconstruct the occluded side from the near cheek. Projecting the far
    # silhouette directly would paint the rim light and hair onto the jaw.
    eye_z = z - .04*x
    u, v = portrait(ax, y, z + .08 * np.maximum(-x, 0) * bell(z-11.1, 2))
    # Retain the asymmetry in the forehead folds and the philtrum.
    fu, fv = portrait(x, y, z)
    centre = smooth(2, .75, ax) * (smooth(11.1, 12.33, z) + .38*bell(z-5, 1.6))
    color = sample(source, u, v)
    color += (sample(source, fu, fv)-color)*centre[:,None]
    # Register the vermilion edge to the curved, open mouth seam. It moves
    # with the lip vertices rather than the position of the camera.
    lip = smooth(1.48, .47, abs(z-4.38)) * smooth(3.21, 2.28, ax)
    span = [-2.56, -1.82, -1.0, 0, 1, 2, 2.58]
    line = np.interp(x, span, [4.31, 4.44, 4.55, 4.54, 4.55, 4.44, 4.31])
    lip_u = np.interp(x, span, [235, 239.6, 244.9, 253.5, 264.4, 275.9, 282.4])
    lip_v = np.interp(x, span, [349.6, 347, 343.8, 342.3, 341.7, 343.3, 344.4])
    edge = sample(source, lip_u, lip_v-10.45*(z-line))
    # Replace the reflected grey at the far corner with the near lip tone.
    # Keep the registered outline and original width of the parted mouth.
    far = smooth(-.4, -2.22, x) * smooth(.13, .74, abs(z-line))
    edge += (color-edge)*far[:,None]
    color += (edge-color)*(lip*.85)[:,None]
    # Suppress captured specular highlights, particularly at the nose tip.
    shine = smooth(.30, .52, color[:,0]) * smooth(.11, .23, color[:,1])
    color += (np.array([.244, .117, .074])-color) * shine[:,None] * .91
    # Interpolate over the brow scar on the mirrored side only.
    scar = 288.5 - .19 * (v-254)
    erase = smooth(4.8, 1.4, abs(u-scar)) * smooth(272, 260, v) * (x < 0)
    fill = .5 * (sample(source, scar-4, v) + sample(source, scar+4, v))
    color += (fill-color) * erase[:,None]
    # Remove the single photographed nostril shadow where it crosses the
    # columella. Darken the two recessed nostril entrances independently.
    ala = smooth(2.07,1.62,ax)*smooth(.71,.27,abs(z-6.9))*smooth(-8.4,-9.32,y)
    recess = bell(ax-.97,.53)*bell(z-6.97,.24)*smooth(-10.63,-9.99,y)
    septum = bell(ax,.40)*bell(z-6.85,.54)
    pigment = np.array([.172,.069,.043])*(1-.92*recess[:,None])
    color += (pigment-color) * (.27*ala + .49*septum)[:,None]
    color *= 1 - .56*recess[:,None]

    hairline = np.interp(v, [208, 218, 234, 260, 280, 302, 333],
                         [255, 290, 310, 320, 325, 330, 332])
    weight = smooth(hairline, hairline-12, u) * smooth(209, 221, v)
    weight *= smooth(-.4, -4.6, y) * smooth(.1, 1.8, z) * smooth(391, 374, v)
    # Preserve the original brow and furrows without baking the eye whites.
    nose = bell(z-7, .83) * smooth(2.3, 1.6, ax)
    brow = bell(eye_z-12.8, 1.08) * smooth(.39, 1.28, ax) * smooth(5.86, 4.82, ax)
    weight *= np.minimum(1, .92 + .35*(lip+nose+brow))

    # Rebuild lids independently of the eyeball so blinks reveal skin.
    lid = eye_z - 10.99 - .21*(ax-3.13)
    eye = smooth(2.19, 1.46, abs(ax-3.13)) * smooth(1.08, .65, abs(lid))
    weight *= 1-eye
    socket = bell(lid, 1.1) * bell(ax-3.12, 1.86) * smooth(-5.5, -7, y)
    upper_edge, lower_edge = lid_edges(x)
    upper, lower = z-upper_edge, z-lower_edge
    ends = smooth(1.62, 1.96, ax) * smooth(4.86, 4.32, ax)
    crease = .57 * bell(upper-.31, .104) + .41 * bell(lower+.16, .11)
    rim = .78 * bell(upper-.035, .095) + .35 * bell(lower, .073)
    neutral = np.array([.198, .089, .054]) * (1-socket*(.34+crease))[:,None]
    neutral *= (1-rim*ends*smooth(-5.5, -7, y))[:,None]
    neutral += (socket*.014)[:,None] * np.array([.2, -.6, -.42])

    neck = smooth(3.9, -.85, z) * smooth(-6.2, -2.3, y)
    tendon = bell(ax-3.27-.25*z, .75) * smooth(1, -2, y)
    neutral *= (1 - (.26-.12*tendon)*neck - .18*smooth(-4, 1, y))[:,None]

    albedo = color * weight[:,None] + neutral * (1-weight[:,None])
    # Soft occlusion under the temples and at the jaw's turn into the ear.
    temple = bell(ax-5.86,1.13)*bell(z-12.37,2.85)*smooth(-2.7,-5.6,y)
    albedo *= (1-.20*temple + .105*neck)[:,None]
    cheek = bell(z-8.27, 2.1) * bell(ax-3.95, 2.9) * smooth(-2.8, -6, y)
    albedo += cheek[:,None] * np.array([.011, -.003, -.002])
    albedo = complexion.lateral(source, xyz, albedo)
    # Coordinate the broad clusters around the malar ridges and across
    # the nose, leaving the covered scalp and lips clear.
    sun = np.maximum(cheek, .82 * bell(z-8.89, 1.04) * bell(ax, 2.8) * smooth(-6, -9, y))
    # Let the upper cheek field continue over the zygomatic arch to the
    # preauricular region, then taper to sparse, smaller marks on the neck.
    lateral = smooth(3.8,6.4,ax)*smooth(1.1,-2.2,y)
    sun = np.maximum(sun, .64*lateral*bell(z-8.51,3.27))
    sun += .16*lateral*bell(z-4.72,2.6)
    across = np.arctan2(x, -y)*8.8
    broad = _spots(across, z-.15*y, .502, (.025, .108))
    fine = _spots(across+.13*z, z+.13*y, .275, (.025, .059))
    cluster = .81 + .18*np.sin(2.3*x+3.1*z) + .13*np.sin(5.1*x-.8*z)
    pigment = np.clip((.101+sun*cluster) * (1.04*broad + .91*fine), 0, .73)
    albedo *= 1-pigment[:,None]*np.array([.89, 1.03, 1.07])
    # Distinct marks on the visible cheek and near the lower jaw.
    for a, b, h, r in [(4.96,-6.23,3.99,.094),(5.39,-6.89,6.54,.058),
                       (6.24,-4.72,7.32,.071),(-5.76,-4.47,5.24,.077)]:
        mole = np.exp(-((x-a)**2+(z-h)**2)/r**2)*bell(y-b,1.6)
        albedo *= (1-.57*mole[:,None])
    pores = _spots(across-.31*y, z+.22*y, .088, (.008, .021))
    grain = np.mod(np.sin(x*472.28+y*385.71+z*919.61)*352.2, 1) - .5
    albedo *= (1 - .36*pores + .154*grain)[:,None]
    return albedo


def bake(head, path):
    from . import relief
    # Allocate most texels to the original head island. A monotone remap
    # preserves the neighbouring islands and keeps the eyelid seams intact.
    loops = head.data.uv_layers.active.data
    uv = np.array([loop.uv[:] for loop in loops])
    uv[:,0] = np.interp(uv[:,0], [0, .738, .971, 1], [.006, .181, .96, .995])
    uv[:,1] = np.interp(uv[:,1], [0, .32, .387, .578, .646, 1], [.005, .036, .197, .803, .964, .995])
    loops.foreach_set('uv', uv.astype('f').ravel())
    board = bpy.data.images.load(str(path))
    w, h = board.size
    data = np.empty(w*h*4, dtype='f')
    board.pixels.foreach_get(data)
    source = data.reshape(h, w, 4)[::-1, :, :3]
    # Blender exposes byte-image pixels in their encoded space.
    if board.colorspace_settings.name == 'sRGB':
        source = ((source+.055)/1.055)**2.4
    source = _diffuse(source)
    atlas = np.zeros((SIZE, SIZE, 4), dtype='f')
    height = np.zeros((SIZE, SIZE), dtype='f')
    positions = np.zeros((SIZE, SIZE, 3), dtype='f')
    for row, col, xyz in raster(head.data):
        height[row,col] = relief.dents(xyz)
        positions[row,col] = xyz.T
        atlas[row, col, :3] = skin(source, xyz)
        atlas[row, col, 3] = 1
    # Bleed islands into the gutter for mip filtering.
    for _ in range(6):
        for axis, n in [(0, 1), (1, -1), (0, -1), (1, 1)]:
            edge = np.roll(atlas[:,:,3], n, axis=axis) > atlas[:,:,3]
            i, j = np.nonzero(edge)
            atlas[i, j] = atlas[(i-n*(axis==0)) % SIZE, (j-n*(axis==1)) % SIZE]
    atlas[:,:,3] = 1
    atlas[:,:,:3] = 1.055 * np.power(np.clip(atlas[:,:,:3], .002, 1), 1/2.4) - .055
    texture = bpy.data.images.new('Captain • freckled skin albedo', SIZE, SIZE, alpha=False)
    texture.pixels.foreach_set(atlas.ravel())
    texture.pack()
    mat = bpy.data.materials.new('Skin | Captain')
    mat.use_nodes = True
    tree = mat.node_tree
    photo = tree.nodes.new('ShaderNodeTexImage')
    photo.image = texture
    photo.location = -460, 260
    shader = tree.nodes.get('Principled BSDF')
    tree.links.new(photo.outputs['Color'], shader.inputs['Base Color'])
    shader.inputs['Roughness'].default_value = .57
    shader.inputs['Specular IOR Level'].default_value = .2
    relief.attach(tree, shader, height, positions)
    head.data.materials.append(mat)
    bpy.data.images.remove(board)
