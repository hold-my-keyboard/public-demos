"""Bake world-space motion into portable, local quaternion actions."""
import bpy
from mathutils import Quaternion, Matrix

from . import drill, gait, secondary


CLIPS = [('Idle', 120, drill.idle), ('Walk', 34, gait.walk), ('Salute', 90, drill.salute),
         ('Attention', 108, drill.attention), ('Look around', 156, drill.look)]


def activate(rig, name, *, loop=False):
    """Preview a baked action from its first frame without truncating the keys."""
    scene = bpy.context.scene
    action = bpy.data.actions[name]
    rig.animation_data.action = action
    start, end = action.frame_range
    scene.frame_start = int(start)
    # The closing pose repeats the first. Skip it only for continuous playback.
    scene.frame_end = int(end) - int(loop)
    scene.frame_set(scene.frame_start)


def bake(rig, rest):
    scene = bpy.context.scene
    scene.render.fps = 30
    anim = rig.animation_data_create()
    bones = list(rig.pose.bones)
    basis = {b.name: b.bone.matrix_local.to_quaternion() for b in bones}
    for name, frames, sample in CLIPS:
        action = bpy.data.actions.new(name)
        action.use_fake_user = True
        anim.action = action
        previous = {}
        samples = [sample(frame/frames, rest) for frame in range(frames+1)]
        secondary.follow(samples, rest, scene.render.fps)
        for frame, (offset, rotations) in enumerate(samples):
            for suffix in ('.R', '.L'):
                upper = rotations.get('UpperArm'+suffix, Quaternion())
                lower = rotations.get('Forearm'+suffix, upper)
                rotations['Elbow'+suffix] = upper.slerp(lower, .5)
            for b in bones:
                parent = rotations[b.parent.name] if b.parent else Quaternion()
                target = rotations.setdefault(b.name, parent)
                axes = basis[b.name]
                local = axes.inverted() @ parent.inverted() @ target @ axes
                local.normalize()
                if b.name in previous and local.dot(previous[b.name]) < 0:
                    local.negate()
                previous[b.name] = local
                b.rotation_quaternion = local
                b.keyframe_insert('rotation_quaternion', frame=frame+1, group=b.name)
                if b.name == 'Pelvis':
                    b.location = axes.inverted() @ offset
                    b.keyframe_insert('location', frame=frame+1, group=b.name)
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for point in curve.keyframe_points:
                            point.interpolation = 'LINEAR'
    for b in bones:
        b.matrix_basis = Matrix.Identity(4)
    activate(rig, 'Idle')
