"""Anatomical skin weights in the centimetre-space of each sewing pattern."""

from wardrobe.geometry import ramp


def _head(x, y, z):
    # Keep the chin rigid, allowing a longer transition up into the nape.
    jaw = ramp(-y, 3.1, 6.3)
    head = ramp(z + 4.4 * jaw, -1, 4.35)
    chest = ramp(z, -2, -7.5)
    return {"Chest": chest, "Neck": 1 - head - chest, "Head": head}


def _upper(x, y, z, sleeve=False):
    side = ".R" if x < 0 else ".L"
    d = -z
    # The right shoulder was raised and drawn inward during tailoring.
    reach = abs(x) + (2.7 if x < 0 else .6)
    drop = d + (2.2 if x < 0 else .4)
    clavicle = ramp(abs(x), 6.6, 11.1 if x < 0 else 13.2) * ramp(drop, 26, 12)
    # The jacket and sleeve share the same tug at the bottom of the armhole.
    gather = .18 * ramp(reach, 12.4, 15.6) * ramp(drop, 14, 22) * ramp(drop, 28, 22)
    if sleeve:
        # Match the jacket along the sleeve head. Release the underarm
        # gradually below the armhole so it can unfold during a salute.
        cap = ramp(reach, 15.6, 23.2) * ramp(drop, 8, 15)
        upper = 1 - (1 - cap) * (1 - gather) * (1 - ramp(drop, 24.4, 32))
        if upper < 1:
            return {"Chest": (1 - upper) * (1 - clavicle),
                    "Clavicle" + side: (1 - upper) * clavicle,
                    "UpperArm" + side: upper}
        # The intermediate joint follows half of the relative rotation.
        # A pair of shorter blends preserves the elbow's outside radius.
        center = 20.8 if x < 0 else 22
        joint = d - 39 + .15 * (abs(x) - center)
        forearm = ramp(joint, -.4, 6.4)
        arm = ramp(joint, .4, -6.4)
        return {"UpperArm" + side: arm, "Elbow" + side: 1 - arm - forearm,
                "Forearm" + side: forearm}
    pelvis = ramp(d, 37, 47)
    chest = ramp(d, 38, 23)
    return {"Pelvis": pelvis, "Spine": 1 - pelvis - chest,
            "Chest": chest * (1 - gather) * (1 - clavicle),
            "Clavicle" + side: chest * (1 - gather) * clavicle,
            "UpperArm" + side: chest * gather}


def _glove(x, y, z):
    side = ".R" if x < 0 else ".L"
    # The rim is tucked under the sleeve. The thumb stays with the palm.
    wrist = ramp(-z, 70.9, 66.9)
    fingers = ramp(-z, 75.2, 79.4) * ramp(abs(x), 21, 23.3)
    return {"Forearm" + side: wrist, "Hand" + side: 1 - wrist - fingers,
            "Fingers" + side: fingers}


def _legs(x, y, z):
    d = -z
    side = ".R" if x < 0 else ".L"
    if d > 90:
        thigh = ramp(d, 107, 95)
        foot = ramp(d + 2 * ramp(-y, 1, 10), 140, 146)
        return {"Thigh" + side: thigh, "Shin" + side: 1 - thigh - foot,
                "Foot" + side: foot}
    # Pin the waistband and lumbar panel to the pelvis. Forward flexion
    # picks up the hip before the lower seat, leaving room for the fold.
    outer = ramp(abs(x), 1, 16.5)
    release = 7 * outer - 4.2 * ramp(y, 3, 12) + 1.8 * ramp(-y, 2, 8)
    thigh = ramp(d + release, 60, 81)
    # Both thighs share the fabric under the saddle, then hand over to
    # their own inseam as the two leg tubes clear one another.
    width = 5.6 - 4.7 * ramp(d, 69, 78)
    left = ramp(x, -width, width)
    return {"Pelvis": 1 - thigh, "Thigh.L": left * thigh, "Thigh.R": (1 - left) * thigh}


def _field(name):
    if name.startswith("Tendrils and flyaways"):
        def curls(x, y, z):
            root = ramp(-x, 3.8, 5.1) * ramp(-y, 5, 6.8) * ramp(z, 16.3, 12)
            tip = ramp(z, 10, 5)
            return {"Head": 1-root, "Curl": root*(1-tip), "CurlTip": root*tip}
        return curls
    if name.startswith("Officer • ceramic"):
        return lambda x, y, z: {"Clavicle.R" if x < 0 else "Clavicle.L": 1}
    if name.startswith("Officer • inset"):
        return lambda x, y, z: _upper(x, y, z, sleeve=True)
    if name.startswith("Officer • tailored"):
        return _upper
    if name.startswith("Officer • oxblood"):
        return "Chest"
    if name.startswith("Glove |"):
        return _glove
    if name.startswith("Belt |"):
        return "Pelvis"
    if name.startswith(("Trousers |", "Boot |")):
        return _legs
    # Eyeballs, lashes and every layer of the hair groom.
    return "Head"


def _anatomy(vertex, inverse, arm):
    if vertex.co.z > -7.5:
        return _head(*vertex.co)
    x, y, z = inverse @ vertex.co
    if arm:
        return _glove(x, y, z) if z < -66.5 else _upper(x, y, z, sleeve=True)
    return _legs(x, y, z) if z < -48 else _upper(x, y, z)


def bind(objects, armature, transform):
    """Bind generated mesh objects without changing their authored transforms."""
    for obj in objects:
        if obj.type != 'MESH':
            continue
        arms = obj.data.attributes.get("arm")
        inverse = transform.inverted()
        field = _anatomy if arms else _field(obj.name)
        vertices = obj.data.vertices
        if isinstance(field, str):
            obj.vertex_groups.new(name=field).add(range(len(vertices)), 1, 'REPLACE')
        else:
            groups = {}
            for vertex in vertices:
                weights = field(vertex, inverse, arms.data[vertex.index].value > .53) if arms else field(*vertex.co)
                for name, weight in weights.items():
                    if weight > 0:
                        if name not in groups:
                            groups[name] = obj.vertex_groups.new(name=name)
                        groups[name].add([vertex.index], weight, 'REPLACE')
        modifier = obj.modifiers.new("Captain • deformation", 'ARMATURE')
        modifier.object = armature
