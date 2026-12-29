"""Tileable twill normal texture and panel-oriented grain coordinates."""
import bpy
import numpy as np

from . import fabric, occlusion

REPEAT_CM = 8.4


def twill():
    size = 512
    rng = np.random.default_rng(105)
    v,u = np.mgrid[0:size,0:size] / size
    # Two-over-one twill. Small changes in the thread width and twist
    # keep each run of yarn slightly different along the diagonal.
    a = 2*np.pi*(63*u + .059*np.sin(v*8*np.pi) + .007*np.sin(v*40*np.pi))
    b = 2*np.pi*(63*v + .037*np.cos(u*16*np.pi) + .013*np.sin(u*86*np.pi))
    over = np.tanh(3.1*(np.sin((a-b)/3.)+.34))
    height = (.53+.34*over)*np.cos(a)+(.53-.34*over)*np.cos(b)
    height += .48*np.sin((a-b)/3.)+.13*rng.normal(size=u.shape)
    dx, dy = [np.roll(height,-1,axis=i)-np.roll(height,1,axis=i) for i in (1,0)]
    pixels = np.ones((size,size,4),dtype='f')
    normals = np.stack([-.34*dx,-.34*dy,np.ones_like(dx)],axis=-1)
    pixels[:,:,:3] = .5+.5*normals/np.linalg.norm(normals,axis=2,keepdims=True)
    image = bpy.data.images.new('Service twill • diagonal weave',size,size,alpha=False)
    image.colorspace_settings.name = 'Non-Color'
    image.pixels.foreach_set(pixels.ravel())
    image.pack()
    return image, height


def dress(objects, board):
    cloth = set()
    woven = []
    for obj in objects:
        if obj.type != 'MESH' or obj.data.uv_layers:
            continue
        slots = [m for m in obj.data.materials if m.name.startswith('Cloth |')]
        if not slots:
            continue
        cloth.update(slots)
        woven.append(obj)
        mesh = obj.data
        mesh.update()
        points = np.array([p.co[:] for p in mesh.vertices])
        # Keep the weft level on vertical panels, switching to a shoulder
        # cut on horizontal faces. Coordinates stay fixed to the worn mesh.
        corners = np.array([loop.vertex_index for loop in mesh.loops])
        primary = np.array([np.argmax(np.abs(p.normal[:])) for p in mesh.polygons])
        axes = np.repeat(primary, [p.loop_total for p in mesh.polygons])
        x,y,z = points[corners].T
        u = np.where(axes==0,y,x)
        v = np.where(axes==2,y,z)
        coords = np.column_stack([u,v]) / REPEAT_CM
        mesh.uv_layers.new(name='Grain').data.foreach_set('uv',coords.astype('f').ravel())
    if not cloth:
        return
    image, height = twill()
    dye, tape, mean = fabric.dye_map(board, height, REPEAT_CM)
    tree = occlusion.uniform_tree(woven)
    for obj in woven:
        # Retain the hand-painted panel colours and occlusion through the
        # multiply operation. Trim and metal share the mesh but not the dye.
        mesh = obj.data
        colors = mesh.color_attributes['Dye'].data
        values = np.empty((len(colors),4),dtype='f')
        colors.foreach_get('color',values.ravel())
        indices = np.zeros(len(colors),dtype=bool)
        for poly in mesh.polygons:
            if mesh.materials[poly.material_index] in cloth:
                indices[list(poly.vertices)] = True
        if obj.name.startswith('Officer •'):
            for i in np.flatnonzero(indices):
                vertex = mesh.vertices[int(i)]
                if vertex.co.z > -51:
                    values[i,:3] *= occlusion.accessibility(tree, vertex)
        values[indices,:3] /= mean
        colors.foreach_set('color', values.ravel())
    for mat in cloth:
        pale = mat.name.endswith(('Linen','Silk thread','Vermilion'))
        fabric.apply(mat, tape if pale else dye)
        tree = mat.node_tree
        texture = tree.nodes.new('ShaderNodeTexImage')
        texture.image = image
        texture.location = -775,-185
        normals = tree.nodes.new('ShaderNodeNormalMap')
        normals.location = -440,-205
        normals.inputs['Strength'].default_value = .29 if pale else .58
        tree.links.new(texture.outputs['Color'], normals.inputs['Color'])
        tree.links.new(normals.outputs['Normal'], tree.nodes.get('Principled BSDF').inputs['Normal'])
