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


def planted(rest, offset, q, steps=None):
    """Pin each ankle to its authored contact while the pelvis shifts."""
    center = rest['Pelvis']
    for suffix in ('.L', '.R'):
        start, knee, ankle = (rest[b + suffix] for b in ('Thigh', 'Shin', 'Foot'))
        hip = center + offset + q['Pelvis'] @ (start - center)
        # The original anatomical bend points slightly outwards on each side.
        axis = (ankle - start).normalized()
        pole = knee - start - axis * axis.dot(knee - start)
        if steps:
            ankle = ankle + steps[suffix]
        q['Thigh'+suffix], q['Shin'+suffix] = leg_ik(rest, suffix, hip, ankle, pole)
        q.setdefault('Foot'+suffix, Quaternion())
    return offset, q


def idle(t, rest):
    # A short inhalation, then an unhurried exhale and a transfer of weight.
    phase = tau*t
    breath = sin(phase) + .22*sin(phase*2)
    sway = (1-cos(phase))*.5
    shift = 1.78*hold(t, .115, .464, .622, .946) - .36*hold(t,.01,.11,.18,.39)
    offset = Vector((shift, -.26*breath, -.115*sway - .045*shift**2))
    spine = turn('X', .65*breath) @ turn('Y', -.99*shift)
    chest = turn('X', 1.32*breath) @ turn('Y', -.39*shift) @ turn('Z', -.83*shift)
    q = {'Pelvis': turn('Y', -.74*shift) @ turn('Z', .9*shift),
         'Spine': spine, 'Chest': chest, 'Neck': turn('X', -.38*breath),
         'Head': turn('Z', 2.1*sway) @ turn('Y', .53*shift) @ turn('X', -.53*sin(phase*2))}
    for s, suffix in ((1, '.L'), (-1, '.R')):
        lag = sin(phase) - (.6 + .15*s)*sway
        flex = hold(t, .31, .42, .46, .58) if s < 0 else hold(t, .62, .74, .78, .91)
        q['Clavicle'+suffix] = chest @ turn('Y', -s*1.42*lag)
        q['UpperArm'+suffix] = turn('X', -.69*lag) @ turn('Y', -.77*shift)
        q['Forearm'+suffix] = turn('X', -1.1*lag - 1.46*flex) @ turn('Y', -.82*shift)
        hand = q['Forearm'+suffix] @ turn('Z', s*(1.62*sway + 1.6*flex))
        q['Hand'+suffix] = hand
        q['Fingers'+suffix] = hand @ turn('Y', s*(3*sway + 6*flex))
    return planted(rest, offset, q)


def look(t, rest):
    offset, q = idle(t, rest)
    def scan(u):
        return 39*hold(u, .065, .242, .383, .617) - 34*hold(u, .415, .614, .79, .956)
    q['Spine'] = turn('Z', scan(t-.04)*.095) @ q['Spine']
    twist = turn('Z', scan(t-.03)*.22)
    q['Chest'] = twist @ q['Chest']
    for suffix in ('.L', '.R'):
        q['Clavicle'+suffix] = twist @ q['Clavicle'+suffix]
    q['Neck'] = turn('Z', scan(t-.013)*.54)
    q['Head'] = turn('Z', scan(t)) @ turn('X', 5*hold(t,.38,.495,.53,.66)) @ q['Head']
    return offset, q


def attention(t, rest):
    # Close one boot at a time, then take a little longer returning to ease.
    brace = hold(t, .027,.327,.574,.96)
    transfer = (3.6*hold(t,.01,.09,.15,.24) - 3.4*hold(t,.17,.24,.31,.39)
                - 3.2*hold(t,.557,.638,.709,.815) + 3.5*hold(t,.716,.804,.892,.996))
    settle = hold(t,.33,.366,.374,.433) + hold(t,.887,.929,.937,.99)
    offset = Vector((transfer, -.32*brace, -.02*brace - .044*transfer**2 - .22*settle))
    q = {'Pelvis': turn('Y', -.23*transfer), 'Spine': turn('Y', -.72*transfer),
         'Chest': turn('X', 1.85*brace + .36*settle) @ turn('Y', -.34*transfer),
         'Neck': turn('Z', -4*brace), 'Head': turn('Z', -7*brace) @ turn('X', -3*brace+.64*settle)}
    steps = {}
    lateral = (rest['Thigh.L'] - rest['Thigh.R']).normalized()
    back = Vector((-lateral.y, lateral.x, 0))
    center = (rest['Foot.L'] + rest['Foot.R']) * .5
    for s, suffix in [(-1, '.R'), (1, '.L')]:
        closing = hold(t,.055,.193,.777,.934) if s < 0 else hold(t,.213,.351,.595,.753)
        lift = sin(pi*closing)
        target = center + lateral * (7.5*s)
        steps[suffix] = (target - rest['Foot'+suffix]) * closing - back * (1.24*lift)
        steps[suffix].z += (3.2+s*.24)*lift
        q['Foot'+suffix] = Quaternion(lateral, radians(4.3*lift**2))
        q['Clavicle'+suffix] = q['Chest'] @ turn('Z', s*3.3*brace)
        q['UpperArm'+suffix] = turn('X', .8*brace) @ turn('Y', -s*1.2*brace)
        q['Forearm'+suffix] = turn('X', 2.2*brace) @ turn('Y', -s*3.5*brace)
        q['Hand'+suffix] = turn('X', 3.5*brace)
        q['Fingers'+suffix] = q['Hand'+suffix] @ turn('Y', -s*13*hold(t,.08,.323,.61,.902))
    return planted(rest, offset, q, steps)


def arm_arc(rest, shoulder, reach, bend):
    # Intersect upper/lower arm spheres and choose the elbow on the outward side.
    start, joint, end = (rest[name+'.R'] for name in ('UpperArm', 'Forearm', 'Hand'))
    return two_bone_ik(joint-start, end-joint, reach-shoulder, bend, .12)


def salute(t, rest):
    # The eyes lead, shoulder follows. The wrist travels forward of the chest
    # before the fingers settle at the temple. Return on a slightly wider arc.
    amount = hold(t, .063, .365, .628, .945)
    ready = hold(t, .02, .22, .83, .99)
    open_hand = hold(t, .112, .323, .664, .9)
    lift = hold(t, .09, .318, .683, .91)
    look_at = hold(t, .02, .161, .82, .99)
    brace = hold(t, .019,.173,.802,.99)
    shift = .98*brace + .43*sin(pi*amount)
    offset = Vector((shift, -.4*ready, -.115*brace-.093*sin(pi*amount)))
    spine = turn('X', .62*ready) @ turn('Y', -.67*shift)
    chest = turn('X', 1.25*ready+.23*sin(t*tau)) @ turn('Z', -1.35*ready)
    neck = turn('Z', -2.4*look_at)
    head = turn('Z', -5.4*look_at) @ turn('X', -.8*ready + 2.4*hold(t,.51,.58,.59,.668))
    clavicle = chest @ turn('Y', 9*lift) @ turn('Z', 4.3*lift)
    q = {'Pelvis': turn('Y', -.65*shift), 'Spine': spine, 'Chest': chest, 'Neck': neck, 'Head': head,
         'Clavicle.R': clavicle, 'UpperArm.L': turn('X', .5*ready),
         'Forearm.L': turn('X', 2.8*ready) @ turn('Y', -2.7*ready),
         'Hand.L': turn('X', 1.7*ready) @ turn('Y', -1.4*ready)}
    q['Fingers.L'] = q['Hand.L'] @ turn('Y', -7.2*brace + 1.8*sin(t*tau))
    def pivot(*chain):
        p = rest[chain[0]] + offset
        for a, b in zip(chain, chain[1:]):
            p += q[a] @ (rest[b]-rest[a])
        return p

    shoulder = pivot('Pelvis', 'Spine', 'Chest', 'Clavicle.R', 'UpperArm.R')
    skull = pivot('Pelvis', 'Spine', 'Chest', 'Neck', 'Head')
    target = skull + head @ Vector((-5.65, -9.55, 8.65))
    direction = (head @ Vector((.835,.107,.54))).normalized()
    wrist = target - direction*17.9
    path = (rest['Hand.R'] + offset).lerp(wrist, amount)
    path += Vector((-2.6 if t < .5 else -4.2, -24, 1.8)) * sin(pi*amount)
    pole = Vector((-.6, .36, -.96)).lerp(Vector((-1., -.62, .155)), amount)
    # Keep the elbow below its final height while the forearm crosses the chest.
    # This also keeps the bend direction away from the shoulder-to-wrist axis.
    pole += Vector((0, -.25, -1.16)) * (sin(pi*amount) * amount**2)
    upper, lower = arm_arc(rest, shoulder, path, pole)
    # Progressively pronate the forearm so the flat of the hand faces down.
    original = (rest['Fingers.R']-rest['Hand.R']).normalized()
    tip = original.rotation_difference(direction)
    palm = tip @ Vector((1, 0, 0))
    down = Vector((0, .14, -1))
    desired = (down - direction*direction.dot(down)).normalized()
    roll = palm.angle(desired) * (1 if direction.dot(palm.cross(desired)) > 0 else -1)
    hand = Quaternion(direction, roll) @ tip
    mix = hold(t, .05, .19, .805, .956)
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
    q['Hand.R'] = q['Forearm.R'].slerp(hand, hold(t, .195, .36, .64, .81))
    q['Fingers.R'] = q['Hand.R'] @ turn('Y', 14*open_hand)
    return planted(rest, offset, q)
