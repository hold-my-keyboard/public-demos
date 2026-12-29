"""A 1.30 m walking stride, sampled once per cycle from either heel strike.

Positions are world centimetres. Rotations map rest vectors directly into the
posed world, so the same solution can drive a Blender rig or a numeric preview.
"""

from math import atan2, cos, radians, sin, sqrt, tau

from mathutils import Quaternion, Vector

from attire.boots import contact_profile
from .kinematics import leg_ik, leg_segments


_FORWARD = Vector((-sin(.126), -cos(.126), 0))
_ACROSS = Vector((cos(.126), -sin(.126), 0))
_UP = Vector((0, 0, 1))
_STRIDE = 130.
_LIFT = .60


def _support_hull():
    """Contact points from the level heel through the tread to the rolled toe."""
    # Both boots have the same sagittal profile. The ankle in the pattern is
    # at Y=2, Z=-143. Keep the deepest vertex for each forward distance.
    profile = dict(sorted((2 - y, -143 - z) for y, z in contact_profile()))
    heel = max(profile, key=profile.get)
    hull = []
    for x, d in profile.items():
        if x < heel:
            continue
        while len(hull) > 1:
            a, h = hull[-2]
            b, k = hull[-1]
            if (d-k)*(b-a) < (k-h)*(x-b):
                break
            hull.pop()
        hull.append((x, d))
    return tuple(hull)


_SOLE = _support_hull()


def _spline(t, keys):
    """Each key stores time, value and velocity per complete stride."""
    for (a, p, u), (b, q, v) in zip(keys, keys[1:]):
        if t <= b:
            s = (t - a) / (b - a)
            return (p + (q - p) * s * s * (3 - 2 * s)
                    + (b - a) * s * (1 - s) * (u * (1 - s) - v * s))
    return keys[-1][1]


def _roll(sole, pitch):
    """Return ankle travel and lift for a sole rolling without sliding."""
    displacement = start = 0.
    x, depth = sole[0]
    for x2, depth2 in sole[1:]:
        # Handoff occurs when adjacent tread points share the support plane.
        turn = atan2(depth - depth2, x2 - x)
        if turn >= pitch:
            break
        displacement += x * (cos(start) - cos(turn)) + depth * (sin(turn) - sin(start))
        x, depth, start = x2, depth2, turn
    displacement += x * (cos(start) - cos(pitch)) + depth * (sin(pitch) - sin(start))
    return displacement, x * sin(pitch) + depth * cos(pitch) - 10.


def _stance(sole, phase, degrees, speed):
    pitch = radians(degrees)
    travel, lift = _roll(sole, pitch)
    x, depth = max(sole, key=lambda p: p[0] * sin(pitch) + p[1] * cos(pitch))
    stride = _STRIDE * (.25 - phase) + travel
    velocity = (lift + 10.) * radians(speed) - _STRIDE
    rise = (x * cos(pitch) - depth * sin(pitch)) * radians(speed)
    return (phase, stride, velocity), (phase, lift, rise)


def _foot(rest, suffix, side, phase):
    strike = (-15, 96)
    takeoff = (31, 223)
    angle = _spline(phase, ((0, *strike), (.106, 0, 0), (.41, 0, 0),
                            (.5, 10, 185), (_LIFT, *takeoff), (.69, 44, 0),
                            (.79, 18, -358), (.88, -6, -176), (.96, -17, 0),
                            (1, *strike)))
    pitch = radians(angle)
    if phase <= _LIFT:
        advance, lift = _roll(_SOLE, pitch)
        advance += _STRIDE * (.25 - phase)
        outward = 0
    else:
        # Match both position and velocity to the rolling contact at each end.
        rear, low = _stance(_SOLE, _LIFT, *takeoff)
        front, high = _stance(_SOLE, 0, *strike)
        advance = _spline(phase, (rear, (.688, -32, 164), (.808, -1.2, 350),
                                  (.923, 28.2, 132), (.966, 31.4, 0), (1, *front[1:])))
        lift = _spline(phase, (low, (.71, 15.5, 0), (.834, 4.1, -58),
                               (.934, 2.4, -16), (1, *high[1:])))
        swing = sin((phase - _LIFT) * tau / (2 * (1 - _LIFT))) ** 2
        outward = (.82 + .18 * side) * swing
        lift += .31 * side * swing
        advance += .85 * side * swing
    ankle = (rest['Pelvis'] + _FORWARD * advance + _ACROSS * side * (7.4 + outward))
    ankle.z = rest['Foot' + suffix].z + lift
    return ankle, Quaternion(_ACROSS, pitch)


def _arms(rotations, suffix, side, phase):
    phase += side * .043
    swing = cos(phase - .15)
    # The forearm and wrist arrive after the shoulder. The elbow stays softer
    # on the forward swing, where the glove also travels towards the midline.
    chest = rotations['Chest']
    rotations['Clavicle' + suffix] = (Quaternion(_UP, .014 * side * swing)
                                      @ Quaternion(_FORWARD, side * .021 * sin(phase - .32))
                                      @ chest)
    amplitude = 1 - side * .045
    rotation = Quaternion(_UP, -side * (.11 * (1 - swing) + .021 * sin(phase)))
    swing_out = .025 + .016 * cos(phase * 2 - .47)
    for bone, angle in (
            ('UpperArm', .278 * swing - .008 + .012 * sin(phase * 2)),
            ('Forearm', .354 * cos(phase - .31) - .083 - .026 * cos(phase * 2 - .47)),
            ('Hand', .323 * cos(phase - .49) - .041 - .032 * cos(phase * 2 - .81))):
        rotations[bone + suffix] = (rotation @ Quaternion(_FORWARD, side * swing_out)
                                    @ Quaternion(_ACROSS, angle * amplitude))
    # The gloved fingers close loosely on the forward swing, trailing the wrist.
    flex = .061 - .085 * cos(phase - .78) + .017 * sin(phase * 2)
    rotations['Fingers' + suffix] = (rotations['Hand' + suffix]
                                     @ Quaternion(_FORWARD, -side * flex)
                                     @ Quaternion(_ACROSS, .034 * sin(phase - .4)))


def _torso(yaw, lean, bank):
    return Quaternion(_UP, yaw) @ Quaternion(_ACROSS, lean) @ Quaternion(_FORWARD, bank)


def walk(t, rest):
    t %= 1.
    clock = tau * t
    sway = sin(clock - .31) + .064 * cos(clock * 2 - .84)
    bounce = cos(2 * clock - .67)
    offset = _ACROSS * (-2.65 * sway) + _FORWARD * (.56 * sin(2 * clock - .2))
    offset.z = _spline(t % .5, ((0, -4.36, 4),
                                (.112, -3, 19), (.24, -.95, 7),
                                (.29, -.77, -4), (.39, -2.43, -28),
                                (.48, -4.42, 0), (.5, -4.36, 4)))
    rotations = {
        'Pelvis': _torso(.092 * cos(clock + .08), .016 + .011 * bounce, -.034 * sway),
        'Spine': _torso(.008 * cos(clock), .043 + .013 * bounce, .024 * sway),
        'Chest': _torso(-.091 * cos(clock - .17), .032 + .014 * bounce, .037 * sway),
        'Neck': _torso(-.07 - .035 * cos(clock - .28), -.013 + .011 * bounce, .015 * sway),
        'Head': _torso(-.126 - .017 * cos(clock - .4), .014 * cos(2 * clock - 1.2), .011 * sway),
    }
    legs = []
    for suffix, side, phase in (('.R', -1, t), ('.L', 1, (t + .5) % 1)):
        ankle, rotations['Foot' + suffix] = _foot(rest, suffix, side, phase)
        hip = rest['Pelvis'] + rotations['Pelvis'] @ (rest['Thigh' + suffix] - rest['Pelvis'])
        # Both legs share the same pelvis. Limit its height before solving
        # either leg to preserve ground contact without stretching a bone.
        reach = sum(seg.length for seg in leg_segments(rest, suffix)) - .17
        horizontal = (hip + offset - ankle).xy.length
        limit = ankle.z - hip.z + sqrt(max(0., reach * reach - horizontal * horizontal))
        offset.z = min(offset.z, limit) - max(0., .55 - abs(offset.z - limit)) ** 2 / 2.2
        legs.append((suffix, hip, ankle, _FORWARD + _ACROSS * side * .032))
        _arms(rotations, suffix, side, tau * phase)

    for suffix, hip, ankle, pole in legs:
        thigh, shin = leg_ik(rest, suffix, hip + offset, ankle, pole)
        rotations['Thigh' + suffix] = thigh
        rotations['Shin' + suffix] = shin
    return offset, rotations
