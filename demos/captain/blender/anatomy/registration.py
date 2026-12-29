"""Regularized landmark fit, in centimetres, for the supplied 512 px portrait."""
import numpy as np


def register(xyz):
    from .projection import portrait

    # Measured rest coordinates and corresponding board pixels. Use static
    # anchors around the mouth, nose bridge and ear to limit propagation.
    points = np.array([
        (0,-11.10,7.55, 245,307),
        (1.38,-10.06,7.15, 264,313),
        (-1.38,-10.06,7.15, 236,317),
        (0,-9.48,4.35, 253.5,342.4),
        (2.48,-8.11,4.16, 282,344.5),
        (-2.48,-8.22,4.16, 233,350.8),
        (0,-9.72,3.75, 253.6,349),
        (0,-8.76,.2, 256,388),
        (5.2,-4.8,3.5, 325,352),
        (-6,-6.3,8.6, 212,315),
        (6.35,-5.3,8.5, 329,302),
    ])
    fixed = np.array([(0,-9.2,10),(0,-9.3,13),(3,-8.1,11),(-3,-8.1,11),
                      (7,0,9),(-7,0,9),(0,-3,-1),(0,-7,0)])
    pivots = np.vstack((points[:,:3], fixed))
    residual = points[:,3:] - np.array(portrait(*points[:,:3].T)).T
    # Minimum-norm 3D correction. Leave the measured camera-depth component
    # untouched since it cannot be inferred from a single observation.
    basis = np.array(portrait(*np.eye(3))).T - np.array(portrait(0,0,0))
    movement = np.zeros_like(pivots)
    movement[:len(points)] = residual @ np.linalg.pinv(basis)

    def kernels(samples):
        delta = samples[:,None,:] - pivots
        return np.exp(-np.sum(delta*delta,axis=2)/6.8)

    factors = np.linalg.solve(kernels(pivots) + .065*np.eye(len(pivots)), movement)
    fitted = xyz + kernels(xyz) @ factors
    _facial_planes(fitted)
    return fitted


def _facial_planes(xyz):
    """Shape the profile independently of the frontal landmark residuals."""
    x,y,z = xyz.copy().T
    span = np.abs(x)
    front = np.clip((-y-4.5)/3.,0,1)
    def area(axis, level, width, height):
        return np.exp(-((span-axis)/width)**2 - ((z-level)/height)**2)

    # Carry a straighter dorsum down from the glabella. Round the wings
    # into the cheeks and lower the tip relative to the bridge.
    bridge = area(.06,10.04,.87,1.53)
    tip = area(0,7.77,1.17,.69)
    wing = area(1.36,7.32,.53,.54)
    xyz[:,1] += front*(-.28*bridge + .15*tip - .14*wing)
    xyz[:,2] -= front*(.205*tip + .035*wing)
    xyz[:,0] += np.sign(x)*front*(.075*wing+.039*tip)

    # Broader upper cheek shelf, a plane change under the malar arch
    # and a firmer mandibular angle in three-quarter and profile views.
    hollow = area(5.02,6.21,1.46,1.77)
    masseter = area(5.12,3.19,1.19,1.54)*np.exp(-((y+2.6)/3.06)**2)
    xyz[:,0] += np.sign(x)*(.42*masseter-.17*front*hollow)
    xyz[:,1] += front*(.21*hollow-.10*area(4.68,8.95,1.72,1.14))
    xyz[:,2] -= .16*masseter
    xyz[:,1] -= front*(.126*area(.7,4.03,1.22,.36) + .089*area(.86,5.19,1.08,.35))
    xyz[:,2] += front*(.056*area(.46,4.07,1.7,.34) - .054*area(.6,4.94,1.4,.34))


def lid_shift(x):
    """Reduce canthal tilt while retaining the slight natural asymmetry."""
    return .065 - .17*(np.abs(x)-3.15) - .027*x - .115*np.exp(-((np.abs(x)-4.33)/.54)**2)
