"""A short clip that works every moving part, for viewers without their own controls."""
import bpy
import numpy as np

from .assembly import follow, set_joint

FPS = 30
# joint: (start, end) in seconds, share of travel, seconds held before it closes again
CUES = [
    ('Door', 1.0, 2.4, 1, 5.4), ('Window', 1.6, 3.2, 1, 3.6), ('Bonnet', 2.2, 3.6, 1, 4.4), ('Deck', 3.0, 4.6, 1, 3.6),
    ('Glovebox', 3.6, 4.4, 1, 2.6), ('Cap', 3.8, 4.6, 1, 2.2), ('WingLift', 8.6, 9.6, 1, 3.2), ('WingTilt', 9.4, 9.9, .27, 1.0),
    ('Spoiler', 8.8, 9.6, .88, 3.0),
]
LENGTH = 14.0


def _ease(t):
    t = np.clip(t, 0, 1)
    return t ** 3 * (t * (6 * t - 15) + 10)


def _amount(j, t):
    """How far a joint has moved `t` seconds into the clip, in its own units."""
    for name, a, b, share, held in CUES:
        if j.name.split('.')[0] == name:
            return j.travel[1] * share * _ease((t - a) / (b - a)) * (1 - _ease((t - b - held) / (b - a)))
    return 0


def animate(car, nodes):
    scene = bpy.context.scene
    scene.name = 'Showreel'          # The exporter names the clip after the scene.
    scene.render.fps = FPS
    scene.frame_start, scene.frame_end = 1, int(LENGTH * FPS) + 1
    frames = np.arange(0, int(LENGTH * FPS) + 1, 3)
    for name, a, b, _, held in CUES:
        for full, j in car.joints.items():
            if full.split('.')[0] != name:
                continue
            o = nodes[full]
            end = b + held
            for f in frames:
                t = f / FPS
                if t < a - .15 and f or t > end + (b - a) + .15 and f != frames[-1]:
                    continue
                set_joint(o, j, _amount(j, t))
                path = 'rotation_quaternion' if j.kind == 'hinge' else 'location'
                o.keyframe_insert(path, frame=int(f) + 1)
            o.animation_data.action.name = 'Showreel ' + full
            if 'rest' in o:
                del o['rest']
    struts = [nodes[name] for name, j in car.joints.items() if j.kind == 'aim']
    for f in frames:
        follow(car, nodes, lambda j: _amount(j, f / FPS))
        for o in struts:
            o.keyframe_insert('rotation_quaternion', frame=int(f) + 1)
    for o in struts:
        o.animation_data.action.name = 'Showreel ' + o.name
    scene.frame_set(1)
