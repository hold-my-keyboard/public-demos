"""Blender background entry point. Standard units here are centimetres."""
import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY))
from anatomy import build as face
from anatomy.projection import YAW, ELEVATION, ROLL, SCALE, CX, CY


def stage():
    from math import cos, sin
    from mathutils import Matrix

    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = .01
    scene.unit_settings.length_unit = 'CENTIMETERS'
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 5
    scene.cycles.use_denoising = True
    scene.render.resolution_x = scene.render.resolution_y = 800
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.world = bpy.data.worlds.new('Portrait • bounce')
    scene.world.color = (.33, .32, .35)
    scene.view_settings.view_transform = 'Standard'
    right = Vector((cos(YAW), sin(YAW), 0))
    back = Vector((-sin(YAW), cos(YAW), 0))
    up = cos(ELEVATION)*Vector((0, 0, 1)) - sin(ELEVATION)*back
    direction = right.cross(up)
    u = right*cos(ROLL)-up*sin(ROLL)
    v = right*sin(ROLL)+up*cos(ROLL)
    target = u*((300-CX)/SCALE) + v*((CY-399)/SCALE)
    camera = bpy.data.cameras.new('Source • orthographic')
    camera.type = 'ORTHO'
    camera.ortho_scale = 512 / SCALE
    scene.camera = bpy.data.objects.new('Portrait', camera)
    scene.collection.objects.link(scene.camera)
    scene.camera.matrix_world = Matrix([u, v, direction]).transposed().to_4x4()
    scene.camera.location = target + direction*140
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                space = area.spaces.active
                space.region_3d.view_perspective = 'CAMERA'
                space.region_3d.view_camera_zoom = 8
                space.region_3d.view_distance = 65
                space.overlay.show_overlays = False
                space.shading.color_type = 'TEXTURE'
    for name, pos, energy, size, tint in [
            ('Key', (65, -63, 65), 215000, 75, (1, .91, .84)),
            ('Fill', (-50, -68, 28), 88000, 55, (.80, .88, 1)),
            ('Edge', (-55, 38, 41), 300000, 45, (.75, .85, 1)),
            ('Rim', (30, 51, 60), 210000, 38, (1, .86, .75))]:
        lamp = bpy.data.lights.new(name, 'AREA')
        lamp.energy, lamp.size, lamp.color = energy*.54, size, tint
        obj = bpy.data.objects.new(name, lamp)
        scene.collection.objects.link(obj)
        obj.location = pos
        obj.rotation_euler = (Vector((0,0,7)) - obj.location).to_track_quat('-Z', 'Y').to_euler()


def section(name, builder, *args):
    existing = set(bpy.data.objects)
    builder(*args)
    collection = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(collection)
    for obj in set(bpy.data.objects) - existing:
        for old in list(obj.users_collection):
            old.objects.unlink(obj)
        collection.objects.link(obj)
    return collection


def pose(collection):
    # She turns her shoulders past the lens and looks back toward it.
    from mathutils import Matrix
    transform = (Matrix.Translation((1.05, .1, 1.18)) @ Matrix.Rotation(-.126, 4, 'Z')
                 @ Matrix.Diagonal((.943, 1., 1., 1.)))
    for obj in collection.objects:
        if not obj.parent:
            obj.matrix_world = transform @ obj.matrix_world


def camera_data(path):
    camera = bpy.context.scene.camera
    bpy.context.view_layer.update()
    def web(v):
        return [v.x, v.z, -v.y]
    direction = camera.matrix_world.col[2].xyz
    shot = dict(target=web(camera.location - direction * 140),
                eye=web(direction), up=web(camera.matrix_world.col[1].xyz),
                size=camera.data.ortho_scale,
                unitsPerMeter=1 / bpy.context.scene.unit_settings.scale_length)
    path.write_text(json.dumps(shot, indent=2) + '\n', encoding='utf-8')


def export_glb(output):
    # Blender's exporter writes raw scene coordinates. glTF uses metres.
    # Use a temporary parent to preserve the editable centimetre-space mesh.
    scene = bpy.context.scene
    root = bpy.data.objects.new('Captain', None)
    scene.collection.objects.link(root)
    objects = [o for o in scene.objects if o.type == 'MESH' and not o.parent]
    try:
        for obj in objects:
            obj.parent = root
        root.scale = (scene.unit_settings.scale_length,) * 3
        bpy.context.view_layer.update()
        bpy.ops.export_scene.gltf(filepath=str(output.absolute()), export_format='GLB',
                                  export_draco_mesh_compression_enable=True,
                                  export_draco_position_quantization=16,
                                  export_draco_normal_quantization=12,
                                  export_draco_texcoord_quantization=14,
                                  export_apply=True, export_vertex_color='MATERIAL',
                                  export_cameras=False, export_lights=False, export_yup=True)
    finally:
        for obj in objects:
            obj.parent = None
        bpy.data.objects.remove(root, do_unlink=True)
        bpy.context.view_layer.update()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--study', default=STUDY.parents[1] / 'web/static/studies/captain', type=Path)
    parser.add_argument('--render', type=Path)
    parser.add_argument('--face-only', action='store_true')
    parser.add_argument('--portrait', action='store_true')
    parser.add_argument('--blend', type=Path)
    parser.add_argument('--glb', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    section('01 • Portrait', face, args.study / 'board.png')
    if not args.face_only:
        import groom, wardrobe
        section('02 • Groom', groom.build)
        pose(section('03 • Tunic', wardrobe.build))
        if not args.portrait:
            import attire
            pose(section('04 • Field kit', attire.build))
    stage()
    if args.blend:
        bpy.ops.file.pack_all()
        args.blend.parent.mkdir(exist_ok=True, parents=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(args.blend.absolute()), compress=True)
    if args.glb or not (args.face_only or args.portrait):
        output = args.glb or args.study / 'captain.glb'
        camera_data(output.with_suffix('.json'))
        export_glb(output)
    if args.render:
        scene = bpy.context.scene
        if args.render.suffix.lower() == '.webp':
            scene.render.image_settings.file_format = 'WEBP'
            scene.render.image_settings.color_mode = 'RGBA'
            scene.render.image_settings.quality = 96
            scene.cycles.samples = 24
            scene.render.resolution_x = scene.render.resolution_y = 1100
        scene.render.filepath = str(args.render.absolute())
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
