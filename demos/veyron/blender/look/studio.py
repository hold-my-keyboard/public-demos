"""Lighting tent and cameras for the still renders, and the shadow under the car."""
import bpy
from mathutils import Vector

from kernel import blend

# name: camera position, target, focal length. Metres, origin on the road between the axles.
VIEWS = {
    'poster': ((-3.75, -5.35, 1.12), (.06, -.22, .52), 58),
    'cover': ((-4.06, -5.78, 1.22), (.05, -.20, .46), 58),
    'front left': ((3.3, -5.0, 1.5), (0, -.35, .5), 50),
    'front right': ((-3.3, -5.0, 1.5), (0, -.35, .5), 50),
    'rear left': ((3.6, 5.2, 1.7), (0, .45, .55), 50),
    'rear right': ((-3.6, 5.2, 1.7), (0, .45, .55), 50),
    'side': ((-8.6, 0, .95), (0, 0, .56), 58),
    'front': ((0, -7.2, 1.0), (0, 0, .56), 60),
    'rear': ((0, 7.4, 1.1), (0, 0, .56), 60),
    'above': ((-2.6, .6, 6.4), (0, .05, .4), 50),
    'headlamp': ((-1.35, -3.6, .85), (-.52, -2.0, .55), 62),
    'grille': ((-.45, -3.75, .62), (-.02, -2.2, .42), 62),
    'front wheel': ((-2.7, -1.75, .52), (-.95, -1.355, .36), 66),
    'tail': ((-1.2, 4.4, 1.0), (-.1, 2.1, .62), 55),
    'engine': ((-.5, 2.75, 2.15), (0, .92, .95), 45),
    'cockpit': ((.05, .33, 1.0), (0, -.75, .69), 24),
    'driver': ((.392, .05, 1.0), (.33, -.75, .74), 23),
    'console': ((-.10, .02, .98), (.0, -.62, .64), 30),
    'door': ((-3.7, 1.1, 1.35), (-.55, -.30, .62), 45),
    'luggage': ((-.9, -3.7, 1.95), (0, -1.55, .62), 48),
    'engine open': ((1.9, 3.0, 2.0), (0, .95, .82), 45),
    'engine bay': ((.35, 2.55, 1.95), (0, .98, .86), 40),
    'bay left': ((1.05, 1.9, 1.55), (.12, .95, .78), 34),
    'wheel': ((.30, -.10, .92), (.38, -.62, .76), 35),
    'lever': ((.02, .06, .94), (0, -.30, .52), 38),
    'door card': ((0, -.35, .95), (-.80, -.30, .66), 30),
}


def _area(name, place, aim, size, power, tint=(1, 1, 1)):
    light = bpy.data.lights.new(name, 'AREA')
    light.shape, light.size, light.size_y = 'RECTANGLE', *size
    light.energy, light.color = power, tint
    o = bpy.data.objects.new(name, light)
    o.location = place
    o.rotation_euler = (Vector(aim) - Vector(place)).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera = False
    return o


def light(scene, dark=True):
    """Two long strips overhead, a low glow each side and a floor that fades to black."""
    group = bpy.data.collections.new('Studio')
    scene.collection.children.link(group)
    rigs = [
        _area('Strip left', (1.25, -.1, 3.5), (.55, 0, .4), (.75, 6.4), 270),
        _area('Strip right', (-1.35, -.1, 3.4), (-.55, 0, .4), (.55, 6.4), 210),
        _area('Side left', (5.6, -1.2, 1.35), (0, -.2, .5), (6.2, .55), 210, (.92, .96, 1)),
        _area('Side right', (-5.6, -.6, 1.2), (0, -.1, .5), (6.6, .42), 190, (1, .97, .93)),
        _area('Nose', (-1.6, -6.4, 1.9), (0, -1.9, .5), (3.4, .7), 130),
        _area('Tail', (1.4, 6.6, 2.0), (0, 2.0, .6), (3.4, .7), 150),
        _area('Backdrop', (0, 9.0, 2.3), (0, 0, 1.2), (9, 2.2), 90, (.75, .84, 1)),
    ]
    for o in rigs:
        group.objects.link(o)
    world = bpy.data.worlds.new('Studio')
    scene.world = world
    back = next(n for n in world.node_tree.nodes if n.type == 'BACKGROUND')
    back.inputs[0].default_value = (.020, .024, .032, 1) if dark else (.80, .82, .85, 1)
    back.inputs[1].default_value = 1
    floor = bpy.data.meshes.new('Floor')
    floor.from_pydata([(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [], [(0, 1, 2, 3)])
    m = bpy.data.materials.new('Studio floor')
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (.022, .024, .028, 1) if dark else (.55, .56, .58, 1)
    b.inputs['Roughness'].default_value = .24 if dark else .55
    floor.materials.append(m)
    o = bpy.data.objects.new('Studio floor', floor)
    group.objects.link(o)
    return group


def camera(scene, name):
    place, aim, lens = VIEWS[name]
    data = bpy.data.cameras.get('View') or bpy.data.cameras.new('View')
    o = bpy.data.objects.get('View') or bpy.data.objects.new('View', data)
    if o.name not in scene.collection.objects:
        scene.collection.objects.link(o)
    data.lens, data.clip_start = lens, .02
    o.location = place
    o.rotation_euler = (Vector(aim) - Vector(place)).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = o
    return o


def settings(scene, width, height, samples):
    blend.use_gpu(scene)
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 10
    scene.cycles.transparent_max_bounces = 24
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'


def still(scene, name, path, width=1600, height=1000, samples=96):
    camera(scene, name)
    settings(scene, width, height, samples)
    scene.render.image_settings.file_format = 'WEBP' if path.endswith('.webp') else 'PNG'
    scene.render.image_settings.quality = 90
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def ground_shadow(scene, path, size=(3.2, 6.4), pixels=512):
    """Occlusion the car casts on the road, as a texture for the web viewer."""
    keep = scene.world, scene.camera
    hidden = [o for o in scene.objects if o.type == 'LIGHT' or o.name == 'Studio floor']
    for o in hidden:
        o.hide_render = True
    cars = [o for o in scene.objects if o.type == 'MESH' and o not in hidden]
    for o in cars:
        o.visible_camera = o.visible_glossy = False
    sheet = bpy.data.meshes.new('Shadow')
    w, h = size[0] / 2, size[1] / 2
    sheet.from_pydata([(-w, -h, 0), (w, -h, 0), (w, h, 0), (-w, h, 0)], [], [(0, 1, 2, 3)])
    m = bpy.data.materials.new('Shadow')
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (.8, .8, .8, 1)
    b.inputs['Roughness'].default_value = 1
    b.inputs['Specular IOR Level'].default_value = 0
    sheet.materials.append(m)
    plane = bpy.data.objects.new('Shadow', sheet)
    scene.collection.objects.link(plane)
    world = bpy.data.worlds.new('White')
    back = next(n for n in world.node_tree.nodes if n.type == 'BACKGROUND')
    back.inputs[0].default_value = (1, 1, 1, 1)
    scene.world = world
    data = bpy.data.cameras.new('Shadow')
    data.type, data.ortho_scale = 'ORTHO', size[1]
    eye = bpy.data.objects.new('Shadow eye', data)
    eye.location = (0, 0, 5)
    scene.collection.objects.link(eye)
    scene.camera = eye
    settings(scene, pixels, pixels * 2, 256)
    scene.cycles.max_bounces = 0
    scene.view_settings.view_transform, scene.view_settings.look = 'Raw', 'None'
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'BW'
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    scene.render.image_settings.color_mode = 'RGB'
    for o in cars:
        o.visible_camera = o.visible_glossy = True
    for o in hidden:
        o.hide_render = False
    for o in (plane, eye):
        bpy.data.objects.remove(o)
    scene.world, scene.camera = keep
