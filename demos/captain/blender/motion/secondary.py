"""Inertial follow-through on the curl falling over the right temple."""
from math import tanh
from mathutils import Vector, Quaternion


def _temple(rest, offset, rotations):
    chain = ('Pelvis', 'Spine', 'Chest', 'Neck', 'Head', 'Curl')
    pivot = rest['Pelvis'] + offset
    orientation = Quaternion()
    for parent, child in zip(chain, chain[1:]):
        orientation = rotations.get(parent, orientation)
        pivot += orientation @ (rest[child] - rest[parent])
    return pivot, orientation


def follow(samples, rest, fps):
    # Run through several cycles so the periodic solution includes the
    # deceleration leading into frame one. The last frame duplicates the first.
    anchors = [_temple(rest, *pose) for pose in samples[:-1]]
    count = len(anchors)
    dt = 1 / (4 * fps)
    bend, tilt, velocity, rate = [Vector() for _ in range(4)]
    for i in range(count * 4):
        j = i % count
        point, head = anchors[j]
        accel = (anchors[(j+1) % count][0] - 2 * point + anchors[j-1][0]) * fps**2
        force = head.inverted() @ (Vector((0, 0, -981)) - accel)
        target = Vector((force.y, -force.x, 0)) / 981
        # Keep the guide close to the face. The second link responds later.
        target = Vector((.067*tanh(2*target.x), .083*tanh(2*target.y), 0))
        for _ in range(4):
            velocity += ((target - bend)*255 - velocity*19)*dt
            bend += velocity*dt
            rate += ((bend*1.45 - tilt)*175 - rate*14)*dt
            tilt += rate*dt
        if i >= count * 3:
            q = samples[j][1]
            q['Curl'] = head @ Quaternion(bend)
            q['CurlTip'] = head @ Quaternion(tilt)
    for name in ('Curl', 'CurlTip'):
        samples[-1][1][name] = samples[0][1][name].copy()
