"""Officer drill gestures. Timings are fractions of a loop, distances centimetres."""
from math import atan2, cos, pi, radians, sin, tau
from mathutils import Vector, Quaternion
from .kinematics import leg_ik, two_bone_ik


def turn(axis, degrees):
    return Quaternion({'X': (1,0,0), 'Y': (0,1,0), 'Z': (0,0,1)}[axis], radians(degrees))


def ease(t, start, end):
    u = min(1., max(0., (t-start)/(end-start)))
    return u*u*u*(10 + u*(6*u-15))


def hold(t, a, b, c, d):
    return ease(t, a, b) - ease(t, c, d)


def idle(t, rest):
    # Stagger the inhalation and shoulder response, letting the hands hang free.
    phase = tau*t
    breath = sin(phase) - .18*sin(phase*2)
    sway = (1-cos(phase))*.5
    spine = turn('X', .58*breath) @ turn('Y', -.54*sway)
    chest = turn('X', 1.15*breath) @ turn('Y', -.42*sway)
    q = {'Spine': spine, 'Chest': chest, 'Neck': turn('X', -.3*breath),
         'Head': turn('Z', 1.8*sway) @ turn('X', -.42*sin(phase*2))}
    for s, suffix in ((1, '.L'), (-1, '.R')):
        q['Clavicle'+suffix] = chest @ turn('Y', -s*.9*breath)
        q['UpperArm'+suffix] = turn('X', -.49*breath) @ turn('Y', .34*sway)
        q['Forearm'+suffix] = turn('X', -.63*sin(phase))
        q['Fingers'+suffix] = turn('Y', s*3*sway)
    return Vector(), q


def look(t, rest):
    offset, q = idle(t, rest)
    def scan(u):
        return 39*hold(u, .065, .242, .383, .617) - 34*hold(u, .415, .614, .79, .956)
    q['Spine'] = turn('Z', scan(t-.04)*.095) @ q['Spine']
    q['Chest'] = turn('Z', scan(t-.03)*.22) @ q['Chest']
    q['Neck'] = turn('Z', scan(t-.013)*.54)
    q['Head'] = turn('Z', scan(t)) @ turn('X', 5*hold(t,.38,.495,.53,.66)) @ q['Head']
    return offset, q


def attention(t, rest):
    # Close one boot at a time. Keep the opposite heel planted under the weight
    # transfer, then reverse the step on the way back to the portrait stance.
    phase = min(t, 1-t)
    brace = ease(phase, .035, .36)
    transfer = 3.6*hold(phase, .01,.09,.15,.24) - 3.4*hold(phase, .18,.24,.32,.39)
    offset = Vector((transfer, -.32*brace, -.5*brace - .22*abs(transfer)))
    q = {'Spine': turn('Y', -.72*transfer), 'Chest': turn('X', 1.85*brace),
         'Neck': turn('Z', -4*brace), 'Head': turn('Z', -7*brace) @ turn('X', -3*brace)}
    for s, suffix in [(-1, '.R'), (1, '.L')]:
        closing = ease(phase, .055 if s < 0 else .213, .193 if s < 0 else .351)
        ankle = rest['Foot'+suffix] + Vector((-s*7.4*closing, s*.93*closing, 3.4*sin(pi*closing)))
        q['Thigh'+suffix], q['Shin'+suffix] = leg_ik(
            rest, suffix, rest['Thigh'+suffix] + offset, ankle, Vector((s*.12, -1, 0)))
        q['Foot'+suffix] = turn('Z', s*4*closing)
        q['Clavicle'+suffix] = q['Chest'] @ turn('Z', s*3.3*brace)
        q['UpperArm'+suffix] = turn('X', .8*brace) @ turn('Y', -s*1.2*brace)
        q['Forearm'+suffix] = turn('X', 2.2*brace) @ turn('Y', -s*3.5*brace)
        q['Hand'+suffix] = turn('X', 3.5*brace)
        q['Fingers'+suffix] = q['Hand'+suffix] @ turn('Y', -s*13*brace)
    return offset, q


def arm_arc(rest, shoulder, reach, bend):
    # Intersect upper/lower arm spheres and choose the elbow on the outward side.
    start, joint, end = (rest[name+'.R'] for name in ('UpperArm', 'Forearm', 'Hand'))
    return two_bone_ik(joint-start, end-joint, reach-shoulder, bend, .12)


def salute(t, rest):
    # The eyes lead, shoulder follows. The wrist travels forward of the chest
    # before the fingers settle at the temple. Return on a slightly wider arc.
    amount = hold(t, .08, .36, .65, .93)
    ready = hold(t, .02, .22, .83, .99)
    open_hand = hold(t, .115, .30, .707, .905)
    lift = hold(t, .09, .318, .683, .91)
    look_at = hold(t, .02, .161, .82, .99)
    spine = turn('X', .62*ready)
    chest = turn('X', 1.25*ready) @ turn('Z', -1.35*ready)
    neck = turn('Z', -2.4*look_at)
    head = turn('Z', -5.4*look_at) @ turn('X', -.8*ready + 2.4*hold(t,.51,.58,.59,.668))
    clavicle = chest @ turn('Y', 9*lift) @ turn('Z', 4.3*lift)
    q = {'Spine': spine, 'Chest': chest, 'Neck': neck, 'Head': head,
         'Clavicle.R': clavicle, 'UpperArm.L': turn('X', .5*ready),
         'Forearm.L': turn('X', 2.8*ready) @ turn('Y', -2.7*ready)}
    def pivot(*chain):
        p = rest[chain[0]].copy()
        for a, b in zip(chain, chain[1:]):
            p += q[a] @ (rest[b]-rest[a])
        return p

    shoulder = pivot('Spine', 'Chest', 'Clavicle.R', 'UpperArm.R')
    skull = pivot('Spine', 'Chest', 'Neck', 'Head')
    target = skull + head @ Vector((-5.65, -9.55, 8.65))
    direction = (head @ Vector((.835,.107,.54))).normalized()
    wrist = target - direction*17.9
    path = rest['Hand.R'].lerp(wrist, amount)
    path += Vector((-2.6 if t < .5 else -4.2, -24, 1.8)) * sin(pi*amount)
    pole = Vector((-.6, .36, -.96)).lerp(Vector((-1., -.62, .155)), amount)
    pole.z -= .55 * sin(pi*amount)**2 * amount
    upper, lower = arm_arc(rest, shoulder, path, pole)
    # Progressively pronate the forearm so the flat of the hand faces down.
    original = (rest['Fingers.R']-rest['Hand.R']).normalized()
    tip = original.rotation_difference(direction)
    palm = tip @ Vector((1, 0, 0))
    down = Vector((0, .14, -1))
    desired = (down - direction*direction.dot(down)).normalized()
    roll = palm.angle(desired) * (1 if direction.dot(palm.cross(desired)) > 0 else -1)
    hand = Quaternion(direction, roll) @ tip
    mix = ease(amount, .0, .1)
    upper = Quaternion().slerp(upper, mix)
    lower = Quaternion().slerp(lower, mix)
    q['UpperArm.R'] = upper
    # Transfer hand pronation to the forearm axis. This keeps the wrist
    # cross section intact without changing the IK solution at either end.
    axis = (rest['Hand.R'] - rest['Forearm.R']).normalized()
    relative = lower.rotation_difference(hand)
    twist = 2 * atan2(Vector((relative.x, relative.y, relative.z)).dot(axis), relative.w)
    twist = (twist + pi) % tau - pi
    q['Forearm.R'] = lower @ Quaternion(axis, twist * ease(amount, .08, .95))
    q['Hand.R'] = q['Forearm.R'].slerp(hand, ease(amount, .63, 1))
    q['Fingers.R'] = q['Hand.R'] @ turn('Y', 14*open_hand)
    return Vector(), q
