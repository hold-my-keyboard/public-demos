"""Layered ceramic shoulder insignia formed over the shoulder's double curve."""

from math import sin, sqrt

from mathutils import Vector

from .geometry import Piece, bell, ramp, steps


def _shell(x, y, h, side):
    run = x - 11
    depth = y - .56
    rise = (.043 + .00285 * run) * depth ** 2 + .00047 * depth ** 4
    z = -(7.94 + .324 * run + rise - .095 * depth)
    normal = Vector((side * (.324 + .00285 * depth ** 2),
                     2 * (.043 + .00285 * run) * depth + .00188 * depth ** 3 - .095, 1)).normalized()
    if side < 0:
        # The raised shoulder supports a flatter, shorter outside turn.
        edge = ramp(x, 12, 20)
        x -= 1.59*edge
        z += (.84 + .008*depth**2 + 1.33*bell(depth, 2.8))*edge + .21
        z += .69*bell(depth, 3.9)*(1-.72*edge)
    else:
        z += .42*bell(depth,3.65) - .06
    return Vector((side * (x - .02 * depth ** 2), y, z)) + normal * h


def _tile(piece, side, mat, x, y, width, length, bottom, top, bevel, corner,
          count=6, shear=0, sockets=(), tint=1):
    # Sweep a softly rounded rectangle through the bevel. Keep the same sampling
    # along each perimeter so the inset components share the shell's curvature.
    u = steps(-1, 1, count)
    v = steps(-1, 1, max(6, int(length * 2.55)))
    # Sample the substrate at the lips of each recess and across the
    # diagonal indicator. Keep the same perimeter for the wall bevels.
    for cx,cy,w,l,skew in sockets:
        for sign in (-1,1):
            for distance in (-.085,.026,.108):
                u.append((cx-x+sign*(w*.5+distance))/(width*.5-bevel))
                v.append((cy-y+sign*(l*.5+distance))/(length*.5-bevel))
        if skew:
            u += [(cx-x+s)/(width*.5-bevel) for s in steps(-.69,.69,14)]
            v += [(cy-y+s)/(length*.5-bevel) for s in steps(-.54,.54,10)]
    u = sorted(set(i for i in u if abs(i)<=1))
    v = sorted(set(i for i in v if abs(i)<=1))
    border = []
    for inset, h in (
        (bevel, top), (.29 * bevel, top - .29 * bevel), (0, top - bevel),
        (0, bottom + bevel), (.29 * bevel, bottom + .29 * bevel), (bevel, bottom),
    ):
        half_x, half_y = width / 2 - inset, length / 2 - inset
        r = max(.01, corner - inset)
        grid, shades = [], []
        for t in v:
            dy = t * half_y
            arc = max(0, abs(dy) - half_y + r)
            dx = half_x - r + sqrt(max(0, r * r - arc * arc))
            row, shade = [], []
            for s in u:
                px,py = x+s*dx+shear*dy,y+dy
                level = h
                ao = 1.
                if h == top:
                    for cx,cy,w,l,skew in sockets:
                        inner = min(.5*w-abs(px-cx-skew*(py-cy)),.5*l-abs(py-cy))
                        level -= .178*ramp(inner,-.082,.033)
                        ao *= 1-.46*ramp(inner,-.154,.01)
                    if not sockets:
                        ao *= 1-.27*ramp(max(abs(s),abs(t)),.82,1)
                    # Small pigment variations survive GLB export in Dye.
                    ao *= 1+.048*sin(31.73*px*py + 27.14*py)*sin(13.46*py-17.13*px)
                row.append(_shell(px,py,level,side))
                shade.append(ao*tint)
            grid.append(row)
            shades.append(shade)
        if inset == bevel:
            piece.panel(grid, mat, reverse=(h == top) == (side == 1), shade=shades)
        border.append(grid[0] + [row[-1] for row in grid[1:-1]] +
                      grid[-1][::-1] + [row[0] for row in grid[-2:0:-1]])
    shade = [[tint*value]*len(border[0])
             for value in (1,.97,.85,.68,.57,.41)]
    piece.panel(border, mat, wrap=True, reverse=side < 0, shade=shade)


def pauldrons(m):
    piece = Piece("Officer • ceramic epaulettes")
    for side in (-1, 1):
        def plate(material, *dimensions, **settings):
            _tile(piece, side, material, *dimensions, **settings)

        plate(m.graphite, 15.61, .32, 8.68, 10.21, -1.59, .23, .16, .65, 10)
        plate(m.gunmetal, 15.62, .32, 9.09, 10.8, .13, .46, .10, .62, 10)
        rank = (15.42, -.40, 5.44, 4.77)
        lamp = (19.42,-3.94,.47,.75,.82) if side>0 else (17.61,-4.73,1.44,.355,0)
        plate(m.ceramic, 15.62,.32,9.19,10.99,.43,1.11,.141,.365,16,
              sockets=((*rank,0),lamp),tint=.84)
        plate(m.rank,*rank,.91,1.075,.045,.126,19,tint=.76)
        x,y,w,l,skew = lamp
        plate(m.gunmetal,x,y,w,l,.909,1.018,.032,.116,shear=skew)
        plate(m.light,x,y,w-.088,l-.078,.991,1.083,.028,.122,shear=skew,tint=.69)
    return piece.finish()
