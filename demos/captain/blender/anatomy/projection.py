"""Bake the left board portrait onto the sculpt using its own UV islands."""
import bpy
import numpy as np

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
    for offset in range(0, len(triangles), 4096):
        loops = triangles[offset:offset+4096]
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


def skin(source, xyz):
    x, y, z = xyz
    ax = abs(x)
    u, v = portrait(x, y, z)
    # Sub-pixel registration at pupil corners, philtrum and nose.
    eye = np.exp(-((ax-3)/2.2)**2 - ((z-11)/1.6)**2)
    u += eye * 2.4
    v -= eye * 1.1
    # Reuse the visible cheek beyond the far silhouette. Keep the brow scar unilateral.
    mu, mv = portrait(ax, y, z)
    edge = np.interp(v, [200, 222, 252, 288, 312, 336, 365, 381, 393],
                        [250, 223, 217, 215, 212, 221, 228, 234, 253])
    blend = np.maximum(smooth(9, 1, u-edge), smooth(-3.7, -5.2, x))
    blend *= smooth(-.5, -2.1, x)
    # The bridge hides the inner canthus and the far nostril. Recover the
    # pigmentation from their counterparts, stopping below the eyebrow scar.
    hidden = smooth(.05, -1.4, x) * smooth(12.7, 11.45, z) * smooth(4.8, 6.6, z)
    blend = np.maximum(blend, hidden)
    mu += eye * 2.4
    mv -= eye * 1.1 + .10*x*eye*SCALE
    color = (sample(source, u, v) * (1-blend[:,None]) +
             sample(source, mu, mv) * blend[:,None] * .83)
    # Reduce incident light on the bright cheek before relighting in the viewer.
    color *= (1.22 + .32 * smooth(1, -3, x) - .19 * smooth(1, 4, x))[:,None]
    # Reject source hair, collar, background and regions occluded by the jaw.
    edge_z = np.interp(ax, [0, 2, 3.8, 5.3, 6.4, 7.4], [18.2, 18.4, 17.45, 15.8, 12, 9.3])
    weight = smooth(edge_z + .15, edge_z - 1.0, z) * smooth(.25, -2.6, y)
    weight *= smooth(-.15, .86, z) * smooth(394, 387, v)
    hairline = np.interp(mv, [204, 216, 235, 257, 275, 303, 330],
                         [269, 298, 318, 326, 334, 351, 352])
    weight *= smooth(hairline+2, hairline-7, mu)
    # Suppress neutral background contamination near the extreme cheek edge.
    saturation = color.max(axis=1) - color.min(axis=1)
    weight *= 1 - smooth(3, 6, -x)*smooth(.054, .012, saturation)
    # Neutral skin synthesized from a clear, freckled patch on the near cheek.
    pu = 306 + 10*np.sin(x*1.7 + y*.7)
    pv = 310 + 12*np.sin(z*1.3 + x*.3)
    neutral = sample(source, pu, pv) * .29 + np.array([.175, .077, .046]) * .71
    neck = smooth(3.5, -.9, z) * smooth(-6, -2, y)
    neutral *= (1 - .43*neck - .17*smooth(-4, 1, y) + .16*smooth(2, 5, ax))[:,None]
    # Sculpted helix and concha need colour on the reverse too.
    ear = smooth(6.9, 7.7, ax) * smooth(5, 6.7, z) * smooth(13, 11.5, z)
    neutral += ear[:,None]*np.array([.04, .005, .002])
    neutral *= (1 - .36*np.exp(-((ax-7.65)/.5)**2 - ((z-9.2)/1.1)**2))[:,None]
    return color * weight[:,None] + neutral * (1-weight[:,None])


def bake(head, path):
    board = bpy.data.images.load(str(path))
    w, h = board.size
    data = np.empty(w*h*4, dtype='f')
    board.pixels.foreach_get(data)
    source = data.reshape(h, w, 4)[::-1, :, :3]
    # Blender exposes byte-image pixels in their encoded space.
    if board.colorspace_settings.name == 'sRGB':
        source = ((source+.055)/1.055)**2.4
    atlas = np.zeros((SIZE, SIZE, 4), dtype='f')
    for row, col, xyz in raster(head.data):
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
    texture = bpy.data.images.new('Captain • skin projection', SIZE, SIZE, alpha=False)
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
    head.data.materials.append(mat)
    bpy.data.images.remove(board)
