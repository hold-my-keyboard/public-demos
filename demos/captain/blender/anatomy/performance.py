"""Expressions in sculpt space. A single set of lid arcs drives skin and lashes."""
import numpy as np

from .sculpt import smooth
from .registration import lid_shift


def shape(obj, name, xyz):
    if not obj.data.shape_keys:
        obj.shape_key_add(name='Basis')
    block = obj.shape_key_add(name=name, from_mix=False)
    block.value = 0.
    block.data.foreach_set('co', np.asarray(xyz, dtype=np.float32).ravel())


def socket_edges(x):
    # Paired lid margins sampled from the fitted HM08 socket. The negative
    # side sits lower, including a slight asymmetric tilt in the lower lid.
    u = abs(x)
    span = [1.96, 2.14, 2.36, 2.7, 3.04, 3.38, 3.72, 4.06, 4.23, 4.39]
    upper = np.interp(u, span, [10.87,11.08,11.25,11.47,11.61,11.67,11.68,11.61,11.54,11.4])
    lower = np.interp(u, span, [10.87,10.74,10.72,10.72,10.75,10.80,10.89,11.04,11.14,11.4])
    height = np.where(x > 0, 0., np.interp(u, span, [.16,.18,.20,.23,.26,.28,.29,.30,.31,.31]))
    delta = lid_shift(x)*np.exp(-((u-3.1)/2.3)**2)
    return upper-height+delta, lower-height+delta


def lid_edges(x):
    upper, lower = socket_edges(x)
    gap = upper - lower
    weight = .094 + .104 * smooth(3.15, 4.22, abs(x))
    return upper - weight*gap, lower + .019*gap


def eyelids(obj, xyz, lashes=False):
    x, y, z = xyz.T
    upper, lower = lid_edges(x)
    opening = upper-lower
    gap = np.maximum(.005, opening)
    if lashes:
        top, bottom = np.ones_like(x), np.zeros_like(x)
    else:
        visible = smooth(-6.86, -7.66, y)
        top = smooth(.16, .75, (z-lower)/gap) * visible * smooth(1.35, .04, z-upper)
        bottom = smooth(.34, .87, (upper-z)/gap) * visible * smooth(1.1, .03, lower-z)
    # Compress the aperture monotonically, preserving the order of the
    # two rims even at the inner and outer corners of a fully closed eye.
    blink = xyz.copy()
    if lashes:
        blink[:,2] -= .81*opening + np.tile(np.repeat([0,.045,.14,.31], 2), len(x)//8)
        blink[:,1] -= .08*opening
    else:
        margin = visible*smooth(1.35,.04,z-upper)*smooth(1.1,.03,lower-z)
        blink[:,2] += .988*(.18*opening-np.clip(z-lower,0,opening))*margin
        blink[:,1] -= .08*opening*margin
    shape(obj, 'Blink', blink)
    for name, up, down in [('Squint', -.15, .27), ('Wide', .27, -.11)]:
        key = xyz.copy()
        key[:,2] += opening * (up*top + down*bottom)
        key[:,1] -= opening * (top + .48*bottom) * (-.15*up)
        shape(obj, name, key)


def expressions(head, lids=True):
    xyz = np.array([v.co[:] for v in head.data.vertices])
    if lids:
        eyelids(head, xyz)
    x, y, z = xyz.T
    u = abs(x)
    front = smooth(-4.6, -7.45, y)

    def field(cx, cz, wx, wz):
        return front * np.exp(-((u-cx)/wx)**2-((z-cz)/wz)**2)

    corner = field(2.44, 4.28, 1.53, 1.46)
    cheek = field(3.98, 8.23, 2.42, 2.0)
    muzzle = field(0, 4.35, 2.95, 1.18)
    upper_lip = smooth(4.49, 4.56, z + .025*u*u)
    aperture = smooth(2.32, .82, u)
    jaw = smooth(5.16, 3.87, z) * smooth(-1.5, -7, y) * smooth(-1.01, .6, z)
    inner = field(1.44, 12.67, 1.52, 1.18)
    outer = field(3.84, 13.15, 1.73, 1.12)
    bridge = field(.68, 12.91, .92, 1.96)
    wing = field(1.45, 7.47, .91, 1.05)
    fold = field(2.38 + .32*(6-z), 5.95, .39, 1.44)
    upper, lower = lid_edges(x)
    # Keep brow and cheek motion away from the lash roots. Dedicated lid
    # shapes can then be layered over every expression without crossing.
    edge = smooth(.05,.76,np.maximum(z-upper,lower-z))
    influence = np.maximum(edge,smooth(1.33,1.98,abs(u-3.16)))
    # Lift, stretch, cheek raise, inner/outer brow lift, brow pinch, nose
    # wrinkle, upper lip raise, mandible drop, and lateral asymmetry in cm.
    presets = {
        'Smile':    (1.07, .53, .51, .23, .12, -.04, .06, .50, .07, .038),
        'Frown':    (-.67, -.08, -.10, .57, -.28, .23, .03, .00, .05, -.07),
        'Angry':    (-.29, .14, .15, -.44, .12, .32, .20, .04, .02, .04),
        'Surprise': (-.16, -.37, -.13, .94, .76, -.09, .06, .23, 1.02, .02),
        'Smirk':    (.88, .38, .51, .18, .65, .02, .14, .025, .0, .84),
        'Concern':  (-.28, -.08, .06, .75, -.19, .32, .0, .09, .21, -.31),
        'Focus':    (-.07, .06, .15, -.23, -.22, .20, .12, .0, .01, .19),
    }
    for name, (lift, widen, raise_cheek, center, arch, pinch, flare, show, drop, skew) in presets.items():
        side = 1 + skew*np.tanh(x*1.15)
        if name == 'Smirk':
            side *= .56
        key = xyz.copy()
        dx, dy, dz = key.T
        dx += np.tanh(x) * (side*widen*corner + flare*.41*wing - pinch*inner*.66)
        dz += side*(lift*corner + raise_cheek*cheek + arch*outer)
        dz += center*inner + flare*wing - pinch*.36*bridge
        dz += show*upper_lip*muzzle*aperture
        dz -= drop * (jaw + (1-upper_lip)*muzzle*aperture*(1-jaw))
        dy += .48*abs(widen)*corner + .18*jaw*drop
        dy -= side*raise_cheek*(.44*cheek - .21*fold) + .18*pinch*bridge
        dy -= .14*flare*wing + .16*abs(min(lift,0))*muzzle
        if name == 'Smile':
            # Avoid a sharp central crease as the corners pull outward.
            dz += .19 * field(0, 4.48, .92, 1.22)
            dz += .07 * field(0, 3.84, 1.27, .46)
        if name == 'Angry':
            dz += .105*field(0, 3.6, 2.0, .65)
            dy += .07*field(.44, 13.18, .12, .92)
        key = xyz + (key-xyz)*influence[:,None]
        # Eliminate infinitesimal displacements so sparse glTF accessors can
        # leave the ears, scalp and posterior skull out of the expression.
        key[np.abs(key-xyz) < .00065] = xyz[np.abs(key-xyz) < .00065]
        shape(head, name, key)


def gaze(eye, vertices, center):
    """Small independent rotations around the centre of each eye socket."""
    from mathutils import Matrix
    xyz = np.array(vertices) - np.array(center)
    for name, axis, angle in [('GlanceL','Z',.23), ('GlanceR','Z',-.23),
                              ('GlanceUp','X',-.145), ('GlanceDown','X',.145)]:
        rotation = np.array(Matrix.Rotation(angle, 3, axis))
        shape(eye, name, xyz @ rotation.T + np.array(center))
