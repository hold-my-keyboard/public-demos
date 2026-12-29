"""Create the rest skeleton using the uniform's cutting measurements."""
import bpy
from mathutils import Vector


def create(transform):
    data = bpy.data.armatures.new('Captain · deformation')
    rig = bpy.data.objects.new('Officer', data)
    collection = bpy.data.collections.new('05 • Motion')
    bpy.context.scene.collection.children.link(collection)
    collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    pivots = {}

    def bone(name, pivot, tip, parent=None):
        link = data.edit_bones.new(name)
        link.head, link.tail = pivot, tip
        if parent:
            link.parent = data.edit_bones[parent]
        pivots[name] = pivot.copy()

    def at(x, y, z):
        return transform @ Vector((x, y, z))

    try:
        hip = at(0, 1, -62)
        waist = at(0, 0, -48)
        chest = at(0, 0, -30)
        neck = at(0, 1, -5)
        base = Vector((0, 1, 4))
        bone('Pelvis', hip, waist)
        bone('Spine', waist, chest, 'Pelvis')
        bone('Chest', chest, neck, 'Spine')
        bone('Neck', neck, base, 'Chest')
        bone('Head', base, Vector((0, 1, 23)), 'Neck')
        curl = Vector((-6., -7.4, 14))
        mid = Vector((-6.25, -7.7, 7.5))
        bone('Curl', curl, mid, 'Head')
        bone('CurlTip', mid, Vector((-5.5, -8.4, .3)), 'Curl')
        for s, suffix in [(-1, '.R'), (1, '.L')]:
            clavicle = at(s*3, 0, -9)
            shoulder = at(-15.7, .5, -11) if s < 0 else at(17.25, .5, -12)
            elbow = at(-20.8, 1.45, -39) if s < 0 else at(22, 1.5, -39)
            wrist = at(s*26, -2, -67)
            knuckles = at(s*26, -3, -77)
            bone('Clavicle'+suffix, clavicle, shoulder, 'Chest')
            bone('UpperArm'+suffix, shoulder, elbow, 'Clavicle'+suffix)
            bone('Forearm'+suffix, elbow, wrist, 'UpperArm'+suffix)
            bone('Elbow'+suffix, elbow, elbow.lerp(wrist, .12), 'UpperArm'+suffix)
            bone('Hand'+suffix, wrist, knuckles, 'Forearm'+suffix)
            bone('Fingers'+suffix, knuckles, at(s*26, -4, -84), 'Hand'+suffix)
            thigh = at(s*9, 1, -62)
            knee = at(s*10.5, -.42*s, -102)
            ankle = at(s*12.5, 2-.42*s, -143)
            bone('Thigh'+suffix, thigh, knee, 'Pelvis')
            bone('Shin'+suffix, knee, ankle, 'Thigh'+suffix)
            bone('Foot'+suffix, ankle, at(s*12.5, -15-.42*s, -149), 'Shin'+suffix)
    finally:
        bpy.ops.object.mode_set(mode='OBJECT')
    data.display_type = 'STICK'
    rig.show_in_front = True
    # glTF nodes carry joint origins only. Keep the actual tail for the
    # overlay, including terminal bones and disconnected control chains.
    for joint in rig.pose.bones:
        p = joint.bone.tail_local
        joint['tailCm'] = [p.x, p.z, -p.y]
        joint['role'] = ('curl' if joint.name.startswith('Curl') else
                         'corrective' if joint.name.startswith('Elbow') else 'body')
    return rig, pivots
