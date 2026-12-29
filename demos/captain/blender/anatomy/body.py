"""Fit the continuous HM08 topology into the officer's stance, in centimetres."""
import numpy as np
import bmesh

from .sculpt import smooth


def limbs(points):
    """Rotate the two segments of the outstretched arm into the sleeve."""
    from attire.gloves import at_wrist, curl, wrist_coordinates

    x,y,z = points.T
    side = np.sign(x)
    u = np.abs(x)
    p = np.column_stack([u,y,z])
    a, b, c = np.array([(18,4.9,-10), (33,2.25,-27.9), (43.12,-11.62,-37.38)])

    def segment(origin, end, start, finish, rx, ry):
        along = (end-origin) / np.linalg.norm(end-origin)
        across = np.cross(along,[0,1,0])
        across /= np.linalg.norm(across)
        depth = np.cross(across,along)
        local = p-origin
        t = local @ along / np.linalg.norm(end-origin)
        width = local @ across
        center = start + (finish-start) * t[:,None]
        center[:,0] += width*rx
        center[:,1] += (local @ depth)*ry
        return center, t

    elbow = np.column_stack([22.52+.27*side, 1.45+0*side, -39+0*side])
    upper, t = segment(a, b, np.array([17.38, .56, -12.7]), elbow, .82, .88)
    lower, w = segment(b, c, elbow, np.array([26.,-2.,-67.]), .74, .83)
    ratio = smooth(.81, 1.16, t*.5 + (w+1)*.5)
    arm = upper + ratio[:,None]*(lower-upper)
    arm[:,1] -= .62 * np.exp(-((arm[:,2]+27)/10)**2)
    arm[:,0] *= side
    hand = wrist_coordinates(p)
    for i in np.where((hand[:,2] > -6)&(u>34)&(z>-56))[0]:
        v = curl(*hand[i],side[i])
        dest = np.array(at_wrist(v,side[i]))
        arm[i] += smooth(-5.,-.4,hand[i,2])*(dest-arm[i])
    edge = np.interp(-z,[2,10,16,19,23,29,41,50],[11,13,13.8,14.8,16,17,20,21])
    arm_mask = smooth(edge, edge+4.4, u)*smooth(56,51,-z)
    return arm, arm_mask


def fit(points, cranial, transform):
    x,y,z = points.T
    s = np.sign(x)
    d = -z
    width = abs(x)
    arm, arm_mask = limbs(points)
    # The axial stations locate the clavicles, waist, trochanters, knees
    # and ankles. Interpolate whole sections to keep their original loops.
    depth = np.interp(d, [0,2,4,7,13,21,25,32,40,53,60,68,78,95,109,127,134,143.6],
                         [2.2,5.5,8.8,12.0,17,23.8,28,34.4,44,57,64,72.5,82,102,116,133,140.6,150])
    ax = width*np.interp(d,[0,4,8,18,26,39,49,57,64,69],[1,1,.96,.96,1.08,.96,.827,.88,.89,.875])
    center = np.interp(d,[0,5,9,18,27,39,48,57,67],[3.2,3.86,3.57,1.28,-.32,-.35,1.83,3.51,3.4])
    ay = (y-center)*np.interp(d,[0,5,10,16,23,27,34,42,51,58,67],[1.,.94,.82,.88,1.,1.03,.9,.85,.79,.87,.83])
    ay += np.interp(d,[0,5,10,19,41,55,63,68],[.98,1.12,1.2,.06,.1,1.1,1.8,.85])
    # A single chest surface under a fitted base layer.
    bust = np.exp(-((d-24.1)/6.4)**2-((width-7.33)/5.25)**2)
    ay -= 1.49*bust*smooth(1,-6,y)
    # Smooth the transition from the central bridge to the sides beneath
    # the compression fabric, retaining the rib cage below the waist darts.
    ay -= 1.06*np.exp(-((d-24)/6)**2-(x/4.4)**2)*smooth(-1,-6,y)
    # Compress the foot inside the dress last without losing toes or ankle.
    leg = smooth(63.5, 74, d)
    rest_axis = np.interp(d,[63,68,76,85,95,103,115,128,135,144],[9,10,12,13.7,15,16.7,19.66,21.7,22.4,22.4])
    target = np.interp(depth,[63,78,102,114,140,153],[9,9.7,10.5,10.8,12.5,12.5])
    leg_x = target + (width-rest_axis)*np.interp(d,[65,77,95,108,120,129,143],[.82,.84,.87,.88,.88,.77,.74])
    leg_y = (y-np.interp(d,[67,77,95,107,117,129,136],[3.5,3,3,5.75,6.62,5.7,5.2]))*.83
    leg_y += np.interp(depth,[70,85,102,116,133,144],[.96,0,-.2,2.18,1.72,1.98]) - .42*s
    ax += leg*(leg_x-ax)
    ay += leg*(leg_y-ay)
    depth += smooth(134,144,d) * (smooth(2,-10,y)*1.75 - 1.01*smooth(-1,4,y))
    # Let the toes extend into the almond-shaped box. Lift the plantar
    # surface into the raised heel seat and keep the ankle pivot fixed.
    forward = -ay-.42*s
    ay -= 2.94*smooth(142,149,depth)*smooth(.6,13,forward)
    lift = np.interp(forward, [-4,0,4,8,10,13], [.39,.62,1.01,1.42,1.47,1.06])
    depth -= lift*smooth(146.0,151.1,depth)
    local = np.column_stack([s*ax, ay, -depth])
    local += arm_mask[:,None]*(arm-local)
    # Follow the trapezius down to the deltoid, avoiding an upward kink
    # where the source's raised arm rolls down into the jacket.
    sx, sy, sz = local.T
    shoulder = smooth(7.6, 17.0, abs(sx))*smooth(-24,-10,sz)
    sz -= (5.25+.21*s)*shoulder
    sy -= .53*shoulder
    cap = smooth(8,14,abs(sx))*smooth(-26,-15,sz)
    sy += (.63-sy)*.24*cap
    sx += .78 * smooth(10, 16, abs(sx)) * smooth(-31,-15,sz) * (s < 0)
    belt = np.exp(-((sz+49)/5.0)**2) * (1-arm_mask)
    sx *= 1-.064*belt
    sy *= 1-.115*belt
    matrix = np.array(transform)
    body = local @ matrix[:3,:3].T + matrix[:3,3]
    # Blend through the existing neck instead of cutting its bottom open.
    join = np.maximum(smooth(-.15, 3.75, d), smooth(5,10,width)*smooth(-2,4,d))
    join *= smooth(-.2,1.75,d)
    return cranial+(body-cranial)*join[:,None], arm_mask


def finish(obj, transform):
    """A dark compression layer follows the connected torso, fingers and feet."""
    from wardrobe.geometry import swatch
    mesh = obj.data
    # Split polygons along the base-layer neckline. Both materials continue
    # to share their original vertices, UVs and interpolated skin weights.
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.bisect_plane(bm, geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
                           dist=1e-5, plane_co=(0,0,-4.85), plane_no=(0,0,1))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    suit = swatch('Base layer | slate', '263446', .78)
    mesh.materials.append(suit)
    mesh.polygons.foreach_set('material_index', np.array([
        int(f.center.z < -4.85) for f in mesh.polygons], dtype=np.int32))
    inverse = transform.inverted()
    xyz = np.array([inverse @ v.co for v in mesh.vertices])
    x,y,z = xyz.T
    d = -z
    arms = np.array([v.value for v in mesh.attributes['arm'].data])
    side = smooth(7, 13, abs(x)) * smooth(67,55,d) * (1-arms)
    yoke = smooth(15,13,d-.26*abs(x))
    cuffs = smooth(61,65,d)*arms + smooth(117,119,d)
    shade = .96 - .39*side + .47*yoke - .43*cuffs
    tint = np.array([.031,.051,.074])*shade[:,None]
    band = smooth(1.32,.52,abs(d-14.5-.26*abs(x))) * smooth(1,.35,arms)
    tint += band[:,None]*np.array([.17,.007,.002])
    dye = mesh.color_attributes.new('Dye','FLOAT_COLOR','POINT')
    dye.data.foreach_set('color',np.column_stack([tint,np.ones(len(x))]).astype('f').ravel())
