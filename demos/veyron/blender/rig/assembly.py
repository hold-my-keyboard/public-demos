"""Turns joints and pieces into a Blender hierarchy that the web viewer can drive."""
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

from kernel import blend
from kernel.curves import unit
from kernel.solids import rotation
from look.materials import material

ROOT, BODY = 'Car', 'Body'
# Joints inside the engine. They follow the crank, not a switch.
RUNNING = ('Crank', 'Damper', 'Piston', 'Rod', 'Cam intake', 'Cam exhaust', 'Intake valve', 'Exhaust valve')


def chain(car, name):
    """Joints from the outermost parent down to `name`."""
    out = []
    while name in car.joints:
        out.append(car.joints[name])
        name = car.joints[name].parent
    return out[::-1]


def aim(car, j, turn, shift, amounts, apart=0):
    """Turn that keeps one end of a strut pointing at the other, inside its moved parent."""
    other = car.joints[j.target]
    far_turn, far_shift = pose(car, other.parent, amounts, apart=apart)
    here, there = np.asarray(j.pivot, float), np.asarray(other.pivot, float)
    rest = unit(there - here)
    now = unit(turn.T @ (far_turn @ there + far_shift - (turn @ here + shift)))
    axis, along = np.cross(rest, now), rest @ now
    size = np.linalg.norm(axis)
    return rotation(axis, np.degrees(np.arctan2(size, along))) if size > 1e-9 else np.eye(3)


def pose(car, name, amounts, local=False, apart=0):
    """Rotation and offset, in millimetres, of a joint with its parents moved.

    `apart` is the share by which the car is pulled to pieces.
    """
    turn, shift = np.eye(3), np.zeros(3)
    for j in chain(car, name):
        value = amounts(j)
        if apart:
            shift = turn @ np.asarray(j.explode, float) * apart + shift
        if j.kind == 'aim':
            r = aim(car, j, turn, shift, amounts, apart)
            step = np.asarray(j.pivot) - r @ np.asarray(j.pivot)
        elif j.kind in ('hinge', 'spin') and value:
            r = rotation(j.axis, value)
            step = np.asarray(j.pivot) - r @ np.asarray(j.pivot)
        elif j.kind == 'slide' and value:
            r, step = np.eye(3), np.asarray(j.axis, float) / np.linalg.norm(j.axis) * value
        else:
            continue
        shift = turn @ step + shift
        turn = turn @ r
    if local:
        j = car.joints[name]
        shift = turn @ np.asarray(j.pivot, float) + shift
        turn = turn @ j.turned
    return turn, shift


def opened(j):
    """Everything that hides an interior surface stands open. The wheels stay straight."""
    if j.kind == 'spin' or j.name.startswith(('Hub', 'Steering', 'Needle', 'Shifter', *RUNNING)):
        return 0
    if j.name == 'WingTilt':
        return 15
    return j.travel[1]


def to_gltf(v):
    """Blender's Z-up axes to glTF's Y-up axes."""
    return [round(float(c), 5) for c in (v[0], v[2], -v[1])]


def assemble(car, pieces, textures):
    scene = bpy.context.scene
    nodes = {}

    def node(name, parent, where, joint=None):
        o = bpy.data.objects.new(name, None)
        o.empty_display_size = .06
        o.empty_display_type = 'SPHERE' if joint else 'PLAIN_AXES'
        scene.collection.objects.link(o)
        if parent:
            o.parent = parent
            o.location = Vector(blend.world(where)) - _origin(parent)
        else:
            o.location = Vector(blend.world(where))
        o['drawn_at'] = [float(c) for c in blend.world(where)]
        nodes[name] = o
        return o

    def _origin(o):
        return Vector(o['drawn_at'])

    root = node(ROOT, None, blend.ORIGIN)
    body = node(BODY, root, blend.ORIGIN)
    body['id'] = BODY
    waiting = dict(car.joints)
    while waiting:
        ready = [n for n, j in waiting.items() if j.parent in nodes]
        assert ready, f'joints without a parent: {sorted(waiting)}'
        for name in ready:
            j = waiting.pop(name)
            o = node(name, nodes[j.parent], j.pivot, j)
            o['id'] = name
            o['kind'] = j.kind if j.kind != 'fixed' or any(j.explode) else 'mount'
            o['axis'] = to_gltf(np.asarray(j.axis, float) / np.linalg.norm(j.axis))
            if j.target:
                o['target'] = j.target
                o['axis'] = to_gltf(unit(np.asarray(car.joints[j.target].pivot, float) - j.pivot))
            scale = 1 if j.kind in ('hinge', 'spin') else .001
            o['travel'] = [float(t) * scale for t in j.travel]
            if j.label:
                o['label'] = j.label
            if any(j.explode):
                o['explode'] = to_gltf(np.asarray(j.explode, float) / 1000)
            for key, value in j.data.items():
                o[key] = to_gltf(blend.world(value)) if isinstance(value, tuple) else value
    for piece in pieces:
        me = None
        for joint in piece.joints:
            name = piece.name(joint)
            pivot = np.zeros(3) if joint == BODY else np.asarray(car.joints[joint].pivot, float)
            if me is None or not piece.local:
                m = piece.mesh
                local = m.v if piece.local else m.v - (blend.ORIGIN if joint == BODY else pivot)
                me = blend.mesh_data(piece.name(joint), m.copy(v=local + blend.ORIGIN))
                me.materials.append(material(piece.material, textures))
                shade = np.ones((len(m.v), 4), np.float32)
                shade[:, :3] = (.06 + .94 * piece.occlusion ** 1.05)[:, None]
                layer = me.color_attributes.new('Shade', 'FLOAT_COLOR', 'POINT')
                layer.data.foreach_set('color', shade.ravel())
                me.color_attributes.active_color = layer
            o = bpy.data.objects.new(name, me)
            scene.collection.objects.link(o)
            o.parent = nodes[joint]
            if piece.local:
                o.rotation_mode = 'QUATERNION'
                o.rotation_quaternion = Matrix(car.joints[joint].turned.tolist()).to_quaternion()
    for o in nodes.values():
        del o['drawn_at']
    return nodes


def follow(car, nodes, amounts):
    """Point every strut at its other end after something has moved."""
    for name, j in car.joints.items():
        if j.kind != 'aim':
            continue
        turn, shift = pose(car, j.parent, amounts)
        nodes[name].rotation_mode = 'QUATERNION'
        nodes[name].rotation_quaternion = Matrix(aim(car, j, turn, shift, amounts).tolist()).to_quaternion()


def set_joint(o, j, value):
    """Move one joint node away from rest, in the joint's own units."""
    axis = Vector(j.axis).normalized()
    if j.kind in ('hinge', 'spin'):
        o.rotation_mode = 'QUATERNION'
        o.rotation_quaternion = Quaternion(axis, np.radians(value))
    elif j.kind == 'slide':
        if 'rest' not in o:
            o['rest'] = list(o.location)
        o.location = Vector(o['rest']) + axis * value / 1000
