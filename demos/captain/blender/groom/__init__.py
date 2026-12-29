"""Procedural swept bun. All visible fibres are meshes in Blender and glTF."""

import bpy
import numpy as np
from numpy import cos, pi, sin

from . import fibres, guides


def _unit(vector):
    return vector/np.maximum(np.linalg.norm(vector,axis=-1,keepdims=True),1e-7)


class Patches:
    """Column-first winding preserves outward normals for both patches and ribbons."""

    def __init__(self):
        self.vertices = []
        self.quads = []
        self.values = []
        self.size = 0

    def add(self, xyz, values):
        n,length,width = xyz.shape[:3]
        grid = np.arange(n*length*width).reshape(n,length,width)
        start = grid[:,:-1,:-1].reshape(-1,1)
        self.quads.append(start + self.size + [0,1,width+1,width])
        self.vertices.append(xyz.reshape(-1,3))
        self.values.append(values.reshape(-1,values.shape[-1]))
        self.size += grid.size

    def link(self, name, material):
        data = bpy.data.meshes.new(name)
        quads = np.concatenate(self.quads).astype(np.int32)
        data.from_pydata(np.concatenate(self.vertices).tolist(),[],quads.tolist())
        data.materials.append(material)
        data.polygons.foreach_set('use_smooth', np.ones(len(quads),dtype=bool))
        values = np.concatenate(self.values).astype(np.float32)
        if values.shape[-1] == 2:
            uv = data.uv_layers.new(name='Sweep')
            uv.data.foreach_set('uv',values[quads].ravel())
        else:
            colour = data.color_attributes.new(name='Tone', type='BYTE_COLOR', domain='POINT')
            colour.data.foreach_set('color_srgb',values.ravel())
        data.update()
        obj = bpy.data.objects.new(name,data)
        bpy.context.collection.objects.link(obj)
        return obj


def _ribbons(batch, path, normal, radius, tint):
    tangent = _unit(np.gradient(path,axis=1))
    across = _unit(np.cross(tangent,normal))*radius[...,None]
    xyz = np.stack((path-across,path+across),axis=2)
    paint = np.ones((*xyz.shape[:-1],4))
    paint[...,:3] = tint[...,None,None]*np.array([.149,.113,.097])
    batch.add(xyz,paint)


def _comb(rng, locks, strands, *, bun):
    count = 28 if bun else 54
    comb = guides.knot if bun else guides.crown
    direction = -1 if bun else 1
    jitter = rng.uniform(-.245,.245,count)
    boundaries = np.arange(count+1)+np.append(jitter,jitter[:1])
    centres = .5*(boundaries[1:]+boundaries[:-1])/count
    breadth = np.diff(boundaries)/count
    phase = rng.uniform(0,2*pi,count)
    lift = rng.uniform(.28,.63,count) if bun else rng.uniform(.16,.36,count)

    def patch(index, t, f):
        # f runs across a lock. Let the edges dip into the undercoat,
        # and vary the volume along the flow as neighbouring locks cross.
        a = phase[index]
        u = centres[index] + breadth[index]*(.92*f + .34*sin(t*8+a) + .21*cos(t*14+a*.7))
        height = lift[index]*(.58 + .42*sin(t*12+a))
        height = height*(1-1.02*f*f) + .029*sin(7*f+a+6*t)
        height += .014*sin(13*f+2*a+12*t)
        if not bun:
            height *= 1-np.exp(-73*t*t)
        u = direction*u
        p = comb(u,t)
        du = comb(u+.001,t)-p
        dt = comb(u,t+.001)-p
        normal = direction*_unit(np.cross(du,dt))
        return p+normal*height[...,None],normal

    # Continuous dark layer to preserve coverage even below the parting.
    u,t = np.meshgrid(np.linspace(0,1,98),np.linspace(0,1,30))
    p = comb(direction*u,t)
    n = _unit(np.cross(np.gradient(p,axis=1),np.gradient(p,axis=0)))
    locks.add((p-.105*n)[None,...],np.stack((u*7,t),axis=-1)[None,...])

    # The transverse offsets vary between locks. Reserve V for shading the
    # roots where hair is packed tight, and the ends tucked below the bun.
    f,t = np.meshgrid(np.linspace(-1,1,10),np.linspace(0,1,44))
    index = np.arange(count)[:,None,None]
    p,n = patch(index,t,f)
    s = rng.random((count,1,1)) + .13*f*count*breadth[index]
    v = np.broadcast_to(t,s.shape)
    locks.add(p,np.stack((s,v),axis=-1))

    # A few fibres break further from the clump and carry the silhouette.
    density = 11 if bun else 14
    total = density*count
    index = np.repeat(np.arange(count),density)[:,None]
    def draw(a=0,b=1):
        return rng.uniform(a,b,(total,1))

    t = np.linspace(0,1,38)[None,:]
    loose = draw() < (.17 if bun else .14)
    phase1,phase2 = draw(0,2*pi),draw(0,2*pi)
    f = draw(-.77,.77) + (.085+.19*loose)*sin(t*draw(6,14)+phase1)
    f += (.031+.05*loose)*cos(t*draw(17,31)+phase2)
    p,n = patch(index,t,f)
    spread = draw(.016,.18) + loose*draw(.11,.55 if bun else .69)
    spread = spread + (.082+.09*loose)*sin(t*draw(8,16)+phase1)
    spread += (.024+.044*loose)*sin(t*draw(17,32)+phase2)
    spread *= np.clip(7*t,0,1)*np.clip((1-t)*6,0,1)
    if not bun:
        # Relax individual roots over the hairline, including short baby hairs.
        p += _unit(np.gradient(p,axis=1))*draw(-.83,.33)[...,None]*np.exp(-16*t)[...,None]
        # Tuck the loose ends behind the ear helix.
        ear = np.clip(2.9-np.abs(p[...,1]-.95),0,1)*np.clip(12.7-p[...,2],0,1)
        spread *= 1-.93*ear
        p[...,0] -= .36*ear*np.sign(p[...,0])*np.exp(-18*t)
    p += spread[...,None]*n
    width = draw(.009,.021)*np.maximum(.03,np.clip(12*(1-t),0,1))
    shade = np.clip(rng.lognormal(-.08,.25,(total,1)),.62,1.67)
    tint = shade*(.97+.11*sin(t*13+phase1))*(.59+.41*np.clip(t*5,0,1))
    _ribbons(strands,p,n,width,tint)


def _tucks(rng, locks, strands):
    """Loft each folded lock independently, with its own twist and flyaways."""
    t = np.linspace(0,1,33)[:,None]
    for width,depth,guide in guides.TUCKS:
        path = guides.spline(np.array(guide),t*(len(guide)-1))
        if guide[0][1] < 0:
            # Sink the bulk of each section into the cap. Only its changing
            # crest should clear adjacent locks where their paths cross.
            inset = .39+.16*sin(t*10+width*8)-.54*np.exp(-((t-.62)/.22)**2)
            path -= _unit(path-[0,0,14])*inset[...,None]
            depth *= .79
        else:
            path[...,0] -= .66
            path[...,2] += .23*np.clip(22-path[...,2],0,2)
        tangent = _unit(np.gradient(path,axis=0))
        across = _unit(np.cross(tangent,path-[0,0,14]))
        out = np.cross(across,tangent)
        seed = rng.uniform(0,2*pi)
        taper = .17+.83*sin(t*pi)**.45

        def loft(theta, extra):
            theta = theta + .56*sin(5*t+seed) + .35*t
            ripple = .048*sin(5*theta+8*t) + .031*sin(11*theta-4*t+seed)
            a = across*sin(theta)[...,None]
            b = out*cos(theta)[...,None]
            n = _unit(a*depth+b*width)
            p = path+(a*width+b*depth)*(taper*(1+ripple))[...,None]
            return p+n*extra[...,None],n

        f = np.linspace(-pi,pi,21)[None,:]
        p,_ = loft(f,np.zeros_like(t))
        s = rng.random() + .17*width*f + t*0
        locks.add(p[None],np.stack((s,t+f*0),axis=-1)[None])

        f = rng.uniform(-1.64,1.64,(1,29))
        drift = .18*sin(13*t+f*5)
        spread = rng.uniform(.02,.22,f.shape)+.16*sin(14*t+f*8)
        spread[:,::5] += .38*sin(pi*t)
        p,n = loft(f+drift,spread*taper)
        width = rng.uniform(.011,.021,f.shape)*taper
        shade = rng.uniform(.79,1.57,f.shape)*(.65+.35*taper)
        _ribbons(strands,p.swapaxes(0,1),n.swapaxes(0,1),width.T,shade.T)


def _hairline(rng,strands):
    total = 990
    def draw(a=0,b=1):
        return rng.uniform(a,b,(total,1))

    t = np.linspace(0,1,14)[None,:]
    # Retain more soft short fibres over the brow and taper them over the
    # temples. Short smooth curves avoid sharp kinks as the head turns.
    u = draw(-.257,.257)
    u *= .74+.26*(u/.257)**2
    root = guides.crown(u,u*0)
    normal = _unit(root - np.array([0,0,14]))
    sweep = _unit(guides.crown(u,u*0+.154)-root)
    tangent = _unit(sweep - np.sum(normal*sweep,axis=-1,keepdims=True)*normal)
    sideways = _unit(np.cross(tangent,normal))
    path = guides.crown(u,t*draw(.145,.37))
    length = draw(.18,1.46)*np.clip(1.48-3.4*np.abs(u),.72,1)
    path -= tangent*((1-t)*length)[...,None]
    path += normal*(sin(t*pi)*draw(.18,.61)-.13*np.exp(-8*t))[...,None]
    path += sideways*(sin(t*draw(2,7)+draw(0,2*pi))*draw(.05,.34))[...,None]
    tone = draw(.83,1.41)*(1+2.05*np.exp(-3.75*t))
    _ribbons(strands,path,normal,draw(.007,.015)*(.12+.88*sin(t*pi)),tone)


def _loose(rng, strands):
    for count,spread,controls in guides.TENDRILS:
        t = np.linspace(0,1,len(controls)*4)[None,:]
        def draw(a=0,b=1):
            return rng.uniform(a,b,(count,1))

        p = guides.spline(np.array(controls),t*(len(controls)-1))
        if controls[0][1] > 0:
            p += np.clip(2.4*t,0,1)[...,None]*np.array([-1.1,-.63,.36])
        if controls[0][0] < 0:
            p += np.clip(4*t,0,1)[...,None]*np.array([.65,.64,0])
            p[...,2] -= .72*t*t
        body = .25+.75*(1-t)
        separation = (.88+1.58*(draw()<.21))*spread
        noise = sin(t[...,None]*rng.uniform(6,22,(count,1,3)) + rng.uniform(0,2*pi,(count,1,3)))
        p = p+separation[...,None]*(rng.normal(size=(count,1,3))+.68*noise)
        spin = draw(0,2*pi)+t*draw(1,5)
        normal = np.stack((sin(spin),cos(spin),.15*cos(spin*2)),axis=-1)
        width = draw(.009,.022)*body*np.clip((draw(.79,1.12)-t)*8,.01,1)
        _ribbons(strands,p,normal,width,draw(.68,1.42)*(1-.23*t))

    for side in (-1,1):
        # Wispy nape hairs. Each is rooted below the outer locks.
        count = 66
        t = np.linspace(0,1,22)[None,:]
        a = rng.uniform(.36,.5,(count,1))*side
        p = guides.crown(a,.36*(1-t))
        spin = rng.uniform(0,2*pi,(count,1))+t*15
        offsets = np.stack((sin(spin),cos(spin),sin(.4*spin)),axis=-1)*.63
        offsets += np.array([1.39*side,1.25,-1.79])*rng.uniform(.29,1.68,(count,1,1))
        p += offsets*t[...,None]
        _ribbons(strands,p,np.array([side,.5,0]),.013*(1-.92*t),.83+.31*sin(spin))


def build():
    rng = np.random.default_rng(711)
    locks,strands = Patches(),Patches()
    _comb(rng,locks,strands,bun=False)
    _comb(rng,locks,strands,bun=True)
    _loose(rng,strands)
    _hairline(rng,strands)
    _tucks(rng,locks,strands)
    return (locks.link('Crown and twisted knot',fibres.material('Espresso')),
            strands.link('Tendrils and flyaways',fibres.material('Loose fibres',detail=True)))
