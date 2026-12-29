"""Pigment and surface relief extending from the face to both sides and the nape."""
import numpy as np

from .ears import axes
from .sculpt import smooth


def _bell(v, r):
    return np.exp(-(v/r)**2)


def _noise(u, v, spacing, seed):
    # Smooth value noise in physical centimetres, continuous across UV cuts.
    u,v = u/spacing, v/spacing
    i,j = np.floor(u), np.floor(v)
    a,b = smooth(0,1,u-i), smooth(0,1,v-j)
    def field(x,y):
        return np.mod(np.sin(x*171.47+y*68.19+seed)*92843.31,1)-.5
    return ((field(i,j)*(1-a)+field(i+1,j)*a)*(1-b)
            +(field(i,j+1)*(1-a)+field(i+1,j+1)*a)*b)


def _pinna(x, y, z):
    u,w = axes(x,y)
    active = (smooth(5.98,6.54,z)*smooth(11.85,11.28,z)
              *smooth(-1.5,-.82,u)*smooth(2.27,1.67,u)
              *smooth(6.35,7.05,abs(x))*smooth(-1.12,-.48,w))
    return u,w,active


def _ear_color(source, x, y, z, base):
    from .projection import sample
    u,w,mask = _pinna(x,y,z)
    if not np.any(mask):
        return base
    # Unfold the pinna in its own inclined plane. Correspondences follow the
    # visible antitragus, lobe, canal, upper crus and helix on the board.
    levels = [6.36, 6.96, 7.9, 8.62, 9.4, 10.15, 10.76, 11.32]
    column = np.interp(z, levels, [357,357,361,363,365,368,369,370])
    offset = np.interp(z, levels, [-.5,-.43,-.2,-.42,.12,.35,.22,.28])
    px = column + 9.1*(u-offset)
    py = np.interp(z, levels, [332,326,315,307,301,294,287,280]) - 1.02*u
    # Mask hair crossing the lobe and shadows outside the ear outline.
    left = np.interp(py,[279,285,293,308,324,333],[368,363,359,360,351,355])
    right = np.interp(py,[279,285,294,303,314,325,333],[372,378,381,380,375,367,360])
    alpha = smooth(left-.15,left+2,px)*smooth(right+.15,right-2,px)
    alpha *= smooth(-.35,.28,w) * smooth(278,281,py)*smooth(334,331,py)
    sample_rgb = sample(source,px,py)
    # Pigment follows the intrinsic folds. Shading still comes from the
    # deforming surface, including on the back of the ear.
    value = np.clip((sample_rgb[:,0]-.18)*1.65, -.32,.29)
    variation = .39 + .61*smooth(-.5,.26,w)
    canal = _bell(u+.42,.30)*_bell(z-8.63,.32)
    concha = _bell(u-.06,.53)*_bell(z-8.95,.67)
    upper = _bell(u-.07,.56)*_bell(z-10.46,.228)
    lobe = _bell(u+.4,.46)*_bell(z-7.11,.58)
    arch = np.hypot((u-.38)/1.15, (z-9.64)/1.52)
    rim = _bell(arch-1.06,.12)
    trough = _bell(arch-.84,.105)*smooth(8.15,9.5,z)
    tone = (1+alpha*value+variation*(.24*rim-.28*trough-.18*upper
            -.31*concha-.54*canal+.15*lobe))
    ear = np.array([.185,.076,.047])*tone[:,None]
    ear += (rim + .5*lobe)[:,None] * np.array([.015, .004, .002])
    return base + (ear-base)*mask[:,None]


def lateral(source, xyz, albedo):
    """Transport the source's small-scale cheek variation around the jaw."""
    x,y,z = xyz
    radius = abs(x)
    reach = smooth(-8,-3.5,y)*smooth(2.25,5.35,radius)
    reach = np.maximum(reach,smooth(4.,.65,z)*smooth(-6.0,-2.,y))
    region = (reach>.0001) & (z>-5.8) & (z<18.5)
    if not np.any(region):
        return albedo
    from .projection import sample
    a,b,h = x[region], y[region], z[region]
    side = np.sign(a)
    around = np.arctan2(a,-b)*7.5
    # Break up tiling with irregular, overlapping patches of clear skin.
    wide = _noise(around,h,.87,4.5)
    mid = _noise(around+.33*h,h,.32,17)
    fine = _noise(around-.11*h,h,.099,38)
    u = 308 + 10.4*np.sin(.87*around-.46*h+.24*wide+side)
    v = 312 + 12.5*np.sin(.82*h+.38*around-.44*mid)
    cheek = sample(source,u,v)
    # The portrait's cheek patch carries local tint, pores and mottling.
    # Remove its broad lighting gradient and avoid any captured silhouette.
    near = .25*(sample(source,u+2.3,v)+sample(source,u-2.3,v)
                +sample(source,u,v+2.3)+sample(source,u,v-2.3))
    detail = np.clip((cheek-near)/(near+.02),-.33,.27)
    diffuse = _ear_color(source,a,b,h,albedo[region])
    side_tone = .13*wide+.17*mid+.135*fine
    flush = _bell(h-8.4,2.63)*_bell(b+3.5,2.8)
    planes = (.065*flush-.075*_bell(h-6.2,1.2)*_bell(b+3.07,1.5)
              -.17*_bell(h-5.5,1.34)*_bell(b-.23,1.59))
    diffuse *= 1 + .40*detail + (side_tone+planes)[:,None]
    diffuse += (mid+.22*flush)[:,None]*np.array([.009,-.004,-.004])
    albedo[region] += (diffuse-albedo[region])*reach[region,None]
    return albedo


def relief(xyz):
    """Use the same pinna basis as the cartilage, with softer creases on the neck."""
    x,y,z = xyz
    dst = np.zeros_like(x)
    region = (y>-7.2) & (abs(x)>2.5) & (z>-5.6) & (z<15)
    if not np.any(region):
        return dst
    a,b,h = x[region],y[region],z[region]
    u,w,ear = _pinna(a,b,h)
    angle = np.arctan2(a,-b)*7.5
    fine = _noise(angle,h,.108,17)
    pore = _noise(angle,h,.064,28)
    temple = _bell(b+4.1,1.89) * _bell(h-10.2,1.8)
    grooves = .0
    for tilt,offset in [(.05,.26),(-.12,-.12),(-.26,-.36)]:
        grooves += _bell(h-10.67-offset-tilt*(b+5.8)-.03*np.sin(5*b),.058)
    tension = _bell(b+.79-.38*h,.22)*_bell(h-2.2,4.2)
    ridge = _bell(np.hypot((u-.38)/1.15,(h-9.63)/1.55)-.98,.064)
    bowl = _bell(u+.42,.245)*_bell(h-8.63,.29)
    ear_fold = .024*ridge-.031*bowl-.024*_bell(h-7.86-.27*u,.098)*_bell(u,.75)
    under = .016*tension - .011*grooves*temple
    dst[region] = smooth(-7.2,-4.7,b)*(under+ear*ear_fold+.0034*fine+.0022*pore)
    return dst
