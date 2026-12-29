"""Shape both pinnae directly on the connected cranial surface."""

import bmesh
import numpy as np


def axes(x, y):
    """Posterior and outward coordinates in each ear's inclined plane."""
    lateral = abs(x)-7.55
    depth = y-.85
    return .486*lateral + .874*depth, .874*lateral - .486*depth


def _ridge(u, z, path, radius):
    """Soft relief along a cartilage fold in the pinna's inclined plane."""
    distance = np.full_like(u, np.inf)
    for (x0, z0), (x1, z1) in zip(path, path[1:]):
        dx, dz = x1-x0, z1-z0
        s = np.clip(((u-x0)*dx + (z-z0)*dz) / (dx*dx + dz*dz), 0., 1.)
        distance = np.minimum(distance, (u-x0-s*dx)**2 + (z-z0-s*dz)**2)
    return np.exp(-distance / radius**2)


def sculpt_ears(mesh):
    # Add local loops for the fine folds. The existing UV seams and the
    # attachment at the temporal bone remain part of the same skin mesh.
    bm = bmesh.new()
    bm.from_mesh(mesh)
    for v in bm.verts:
        x, y, z = v.co
        v.tag = 6.38 < abs(x) < 9 and -1.21 < y < 3.19 and 6.15 < z < 11.84
    edges = [e for e in bm.edges if e.verts[0].tag and e.verts[1].tag]
    bmesh.ops.subdivide_edges(bm, edges=edges, cuts=1, use_grid_fill=True)
    region = [v for v in bm.verts if 6.53 < abs(v.co.x) < 9 and
              -1.06 < v.co.y < 3 and 6.24 < v.co.z < 11.7]
    for _ in range(2):
        bmesh.ops.smooth_vert(bm, verts=region, factor=.26, use_axis_x=True,
                              use_axis_y=True, use_axis_z=True)

    x, y, z = np.array([v.co[:] for v in region]).T
    s = np.sign(x)
    u, w = axes(x, y)

    def bell(a, b, width, height):
        return np.exp(-((u-a)/width)**2 - ((z-b)/height)**2)

    # Outer roll and the long scapha separating it from the antihelix.
    rim = [(-.68, 9.64), (-.70, 10.29), (-.54, 10.78), (-.21, 11.09),
           (.21, 11.24), (.81, 11.19), (1.23, 10.98), (1.50, 10.69),
           (1.63, 10.28), (1.65, 9.85), (1.51, 9.29), (1.25, 8.68),
           (.91, 8.11), (.48, 7.57)]
    scapha = [(-.32, 10.48), (.02, 10.87), (.52, 10.97), (.96, 10.84),
              (1.23, 10.55), (1.35, 10.09), (1.27, 9.5), (1.02, 8.87),
              (.63, 8.17), (.23, 7.78)]
    relief = .109*_ridge(u, z, rim, .18) - .106*_ridge(u, z, scapha, .155)

    # The two crura diverge above the concha, framing the triangular fossa.
    fold = [(-.03, 7.87), (.32, 8.11), (.62, 8.45), (.83, 8.9), (.92, 9.36),
            (.88, 9.75), (.71, 10.05), (.49, 10.39), (.27, 10.75)]
    branch = [(.62, 10.09), (.31, 10.13), (.05, 10.11), (-.25, 10.04)]
    relief += .166*_ridge(u, z, fold, .23) + .134*_ridge(u, z, branch, .156)
    relief -= .112*bell(-.01, 10.49, .39, .221)
    relief -= .074*bell(.13, 9.55, .412, .214)

    # Crus of the helix, bowl, canal, tragus and intertragic notch.
    relief += .082*_ridge(u, z, [(-.64, 9.39), (-.26, 9.26), (.08, 9.11)], .119)
    relief -= .19*bell(-.44, 8.63, .26, .29) + .084*bell(.14, 8.56, .41, .33)
    tragus = bell(-.91, 8.51, .242, .334)
    relief += .176*tragus + .105*bell(-.13, 7.85, .298, .209)
    relief -= .091*bell(-.48, 7.99, .217, .207)
    lobe = bell(-.44, 7.05, .526, .474)
    relief += .126*lobe

    # Limit the displacement and fade it into the back of the ear.
    blend = np.clip((w+1.03)/.66, 0, 1) * np.clip((abs(x)-6.55)/.48, 0, 1)
    relief = np.clip(relief, -.221, .244) * blend
    sweep = .128*tragus*blend
    drift = (.11+.021*s) * bell(-.53, 6.58, .412, .384) * blend
    for v, dx, dy, dz in zip(region, s*(.874*relief + .486*sweep), -.486*relief + .874*sweep, drift):
        v.co.x += dx
        v.co.y += dy
        v.co.z -= dz
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
