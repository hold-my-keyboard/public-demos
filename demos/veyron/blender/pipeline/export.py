"""Writes the car as a compressed GLB."""
import bpy


def write(path, objects):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects:
        o.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=str(path), export_format='GLB', use_selection=True, export_yup=True, export_extras=True, export_apply=False,
        export_cameras=False, export_lights=False, export_normals=True, export_tangents=False,
        export_vertex_color='NAME', export_vertex_color_name='Shade', export_all_vertex_colors=False,
        export_image_format='WEBP', export_image_quality=90,
        export_animations=True, export_animation_mode='SCENE', export_anim_scene_split_object=False,
        export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=7,
        export_draco_position_quantization=15, export_draco_normal_quantization=12,
        export_draco_texcoord_quantization=13, export_draco_color_quantization=8)
