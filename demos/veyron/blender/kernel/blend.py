"""Hand-off from numpy meshes in millimetres to Blender objects in metres."""
import bpy
import numpy as np

ORIGIN = np.array([0.0, 1355.0, 0.0])     # Halfway between the axles, on the road.


def world(p):
    return (np.asarray(p, float) - ORIGIN) / 1000


def mesh_data(name, m):
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(m.v))
    me.vertices.foreach_set('co', world(m.v).astype(np.float32).ravel())
    count = len(m.f)
    me.loops.add(count * 3)
    me.loops.foreach_set('vertex_index', m.f.astype(np.int32).ravel())
    me.polygons.add(count)
    me.polygons.foreach_set('loop_start', np.arange(0, count * 3, 3, dtype=np.int32))
    me.polygons.foreach_set('use_smooth', np.ones(count, bool))
    if np.any(m.uv):
        layer = me.uv_layers.new(name='UVMap')
        layer.data.foreach_set('uv', m.uv[m.f.ravel()].astype(np.float32).ravel())
    me.update(calc_edges=True)
    me.normals_split_custom_set_from_vertices(m.n.astype(np.float32))
    return me


def add_object(name, m, material=None, collection=None):
    me = mesh_data(name, m)
    if material is not None:
        me.materials.append(material)
    o = bpy.data.objects.new(name, me)
    (collection or bpy.context.scene.collection).objects.link(o)
    return o


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.length_unit = 'MILLIMETERS'


def use_gpu(scene):
    """Cycles on every OptiX or CUDA card present, otherwise on the processor."""
    scene.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.refresh_devices()
        cards = [d for d in prefs.devices if d.type == kind]
        if cards:
            for d in prefs.devices:
                d.use = d.type == kind
            scene.cycles.device = 'GPU'
            return kind
    scene.cycles.device = 'CPU'
    return 'CPU'
