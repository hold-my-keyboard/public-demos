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
    paint[...,:3] = tint[...,None,None]*np.array([.15,.113,.094])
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
    lift = rng.uniform(.37,.85,count) if bun else rng.uniform(.22,.56,count)

    def patch(index, t, f):
        # f runs across a lock. Let the edges dip into the undercoat,
        # and vary the volume along the flow as neighbouring locks cross.
        a = phase[index]
        u = centres[index] + breadth[index]*(.85*f + .23*sin(t*8+a) + .12*cos(t*14+a*.7))
        height = lift[index]*(.62 + .38*sin(t*12+a))
        height = height*(1-1.22*f*f) + .056*sin(7*f+a+6*t)
        height += .036*sin(13*f+2*a+12*t)
        if not bun:
            height *= np.clip(t*7,0,1)
        u = direction*u
        p = comb(u,t)
        du = comb(u+.001,t)-p
        dt = comb(u,t+.001)-p
        normal = direction*_unit(np.cross(du,dt))
        return p+normal*height[...,None],normal

    # Continuous dark layer to preserve coverage even below the parting.
    u,t = np.meshgrid(np.linspace(0,1,137),np.linspace(0,1,38))
    p = comb(direction*u,t)
    n = _unit(np.cross(np.gradient(p,axis=1),np.gradient(p,axis=0)))
    locks.add((p-.105*n)[None,...],np.stack((u*7,t),axis=-1)[None,...])

    # Wide lobes give volume to the outer wave. Independent UV offsets
    # prevent the underlying finer striations repeating between neighbours.
    f,t = np.meshgrid(np.linspace(-1,1,12),np.linspace(0,1,52))
    index = np.arange(count)[:,None,None]
    p,n = patch(index,t,f)
    s = rng.random((count,1,1)) + .13*f*count*breadth[index]
    v = rng.random((count,1,1)) + t
    locks.add(p,np.stack((s,v),axis=-1))

    # A few fibres break further from the clump and carry the silhouette.
    density = 36 if bun else 39
    total = density*count
    index = np.repeat(np.arange(count),density)[:,None]
    def draw(a=0,b=1):
        return rng.uniform(a,b,(total,1))

    t = np.linspace(0,1,46)[None,:]
    loose = draw() < (.23 if bun else .145)
    phase1,phase2 = draw(0,2*pi),draw(0,2*pi)
    f = draw(-.77,.77) + (.085+.19*loose)*sin(t*draw(6,14)+phase1)
    f += (.031+.05*loose)*cos(t*draw(17,31)+phase2)
    p,n = patch(index,t,f)
    spread = draw(-.04,.22) + loose*draw(.08,.58 if bun else .82)
    spread = spread + (.11+.14*loose)*sin(t*draw(8,22)+phase1)
    spread += (.039+.062*loose)*sin(t*draw(26,44)+phase2)
    spread *= np.clip(7*t,0,1)*np.clip((1-t)*6,0,1)
    if not bun:
        # Relax individual roots over the hairline, including short baby hairs.
        p += _unit(np.gradient(p,axis=1))*draw(-.83,.33)[...,None]*np.exp(-16*t)[...,None]
        # Tuck the loose ends behind the ear helix.
        ear = np.clip(2.9-np.abs(p[...,1]-.95),0,1)*np.clip(12.7-p[...,2],0,1)
        spread *= 1-.93*ear
        p[...,0] -= .36*ear*np.sign(p[...,0])*np.exp(-18*t)
    p += spread[...,None]*n
    width = draw(.006,.018)*np.maximum(.03,np.clip(12*(1-t),0,1))
    shade = np.clip(rng.lognormal(-.06,.37,(total,1)),.5,2.4)
    tint = shade*(.93+.18*sin(t*13+phase1))
    _ribbons(strands,p,n,width,tint)


def _hairline(rng,strands):
    total = 1250
    def draw(a=0,b=1):
        return rng.uniform(a,b,(total,1))

    t = np.linspace(0,1,17)[None,:]
    u = draw(-.257,.257)
    root = guides.crown(u,t*0)
    normal = _unit(root - np.array([0,0,14]))
    sweep = _unit(np.gradient(guides.crown(u,.16*t),axis=1))
    tangent = _unit(sweep - np.sum(normal*sweep,axis=-1,keepdims=True)*normal)
    sideways = _unit(np.cross(tangent,normal))
    path = guides.crown(u,t*draw(.145,.37))
    path -= tangent*((1-t)*draw(-.1,1.19))[...,None]
    path += normal*(sin(t*pi)*draw(.02,.67)-.22*np.exp(-8*t))[...,None]
    path += sideways*(sin(t*draw(2,8)+draw(0,2*pi))*draw(.01,.31))[...,None]
    _ribbons(strands,path,normal,draw(.005,.013)*(.29+.71*sin(t*pi)),draw(.86,1.75))


def _loose(rng, strands):
    for count,spread,controls in guides.TENDRILS:
        t = np.linspace(0,1,len(controls)*5)[None,:]
        def draw(a=0,b=1):
            return rng.uniform(a,b,(count,1))

        p = guides.spline(np.array(controls),t*(len(controls)-1))
        if controls[0][0] < 0:
            p += np.clip(4*t,0,1)[...,None]*np.array([.83,.72,0])
        body = .25+.75*(1-t)
        separation = (1+2*(draw()<.19))*spread
        noise = sin(t[...,None]*rng.uniform(6,22,(count,1,3)) + rng.uniform(0,2*pi,(count,1,3)))
        p = p+separation[...,None]*(rng.normal(size=(count,1,3))+.68*noise)
        spin = draw(0,2*pi)+t*draw(1,5)
        normal = np.stack((sin(spin),cos(spin),.15*cos(spin*2)),axis=-1)
        width = draw(.009,.022)*body*np.clip((draw(.79,1.12)-t)*8,.01,1)
        _ribbons(strands,p,normal,width,draw(.55,1.8)*(1-.23*t))

    for side in (-1,1):
        # Wispy nape hairs. Each is rooted below the outer locks.
        count = 155
        t = np.linspace(0,1,29)[None,:]
        a = rng.uniform(.36,.5,(count,1))*side
        p = guides.crown(a,.36*(1-t))
        spin = rng.uniform(0,2*pi,(count,1))+t*15
        offsets = np.stack((sin(spin),cos(spin),sin(.4*spin)),axis=-1)*.58
        offsets += np.array([1.04*side,.82,-1.36])*rng.uniform(.3,1.79,(count,1,1))
        p += offsets*t[...,None]
        _ribbons(strands,p,np.array([side,.5,0]),.013*(1-.92*t),.83+.31*sin(spin))


def build():
    rng = np.random.default_rng(711)
    locks,strands = Patches(),Patches()
    _comb(rng,locks,strands,bun=False)
    _comb(rng,locks,strands,bun=True)
    _loose(rng,strands)
    _hairline(rng,strands)
    return (locks.link('Crown and twisted knot',fibres.material('Espresso')),
            strands.link('Tendrils and flyaways',fibres.material('Loose fibres',detail=True)))
