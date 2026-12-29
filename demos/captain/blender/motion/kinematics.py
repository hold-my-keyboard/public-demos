"""Two-segment world-space IK shared by arm and leg actions."""

from math import sqrt


def two_bone_ik(upper, lower, goal, pole, margin=0.):
    """Rest segment vectors, target relative to chain origin, bend direction.

    Keep both segment lengths constant. Optional margin keeps a joint slightly
    bent even at full extension, avoiding a snap through a straight limb.
    """
    axis = (goal if goal.length > .0001 else upper).normalized()
    bend = pole - axis * axis.dot(pole)
    bend = (bend if bend.length > .0001 else axis.orthogonal()).normalized()
    a, b = upper.length, lower.length
    distance = max(abs(a - b) + .0001, min(goal.length, a + b - margin))
    along = (a * a - b * b + distance * distance) / (2 * distance)
    joint = axis * along + bend * sqrt(max(0., a * a - along * along))
    return (upper.rotation_difference(joint),
            lower.rotation_difference(axis * distance - joint))


def leg_segments(rest, suffix):
    return (rest['Shin' + suffix] - rest['Thigh' + suffix],
            rest['Foot' + suffix] - rest['Shin' + suffix])


def leg_ik(rest, suffix, hip, ankle, pole):
    return two_bone_ik(*leg_segments(rest, suffix), ankle - hip, pole)
