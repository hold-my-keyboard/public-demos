"""One Principled material per finish. The web viewer restyles them by name."""
import bpy

# name: base colour, metallic, roughness, then optional extras
FINISHES = {
    'Paint | Primary': ((.0075, .010, .019), .55, .34, dict(coat=1)),
    'Paint | Secondary': ((.36, .008, .010), .55, .34, dict(coat=1)),
    'Metal | Polished': ((.86, .87, .88), 1, .10, {}),
    'Metal | Brushed': ((.88, .89, .90), 1, .20, {}),
    'Metal | Satin': ((.62, .63, .65), 1, .32, {}),
    'Metal | Cast': ((.52, .53, .55), 1, .46, {}),
    'Metal | Graphite': ((.060, .062, .068), .85, .42, {}),
    'Metal | Turned': ((.74, .75, .77), 1, .24, dict(texture='turned')),
    'Metal | Titanium': ((.50, .475, .445), 1, .28, {}),
    'Metal | Steel': ((.45, .45, .46), 1, .28, {}),
    'Metal | Mesh': ((.30, .31, .33), 1, .34, {}),
    'Metal | Gold': ((.62, .42, .16), 1, .30, {}),
    'Metal | Heat': ((.50, .41, .30), 1, .34, {}),
    'Filter': ((.34, .030, .026), 0, .85, {}),
    'Plastic | Natural': ((.72, .69, .58), 0, .42, dict(coat=.3)),
    'Plastic | Blue': ((.012, .075, .42), 0, .36, {}),
    'Mirror': ((.93, .94, .95), 1, .02, {}),
    'Glass | Clear': ((.90, .95, .95), 0, .0, dict(glass=.10)),
    'Glass | Lens': ((.96, .98, 1.0), 0, .0, dict(glass=.06)),
    'Glass | Red': ((.40, .003, .005), 0, .05, dict(glass=.70)),
    'Glass | Amber': ((.85, .24, .01), 0, .05, dict(glass=.6)),
    'Rubber | Tyre': ((.0135, .0135, .0145), 0, .62, {}),
    'Rubber | Letter': ((.045, .045, .048), 0, .50, {}),
    'Rubber | Seal': ((.010, .010, .011), 0, .55, {}),
    'Trim | Black': ((.012, .012, .013), 0, .42, {}),
    'Trim | Gloss': ((.006, .006, .007), 0, .06, dict(coat=.6)),
    'Trim | Surround': ((.115, .118, .125), .2, .46, {}),
    'Trim | Chassis': ((.016, .016, .018), .2, .60, {}),
    'Carbon': ((.020, .021, .023), .35, .36, dict(coat=1, texture='carbon')),
    'Leather | Main': ((.30, .115, .042), 0, .50, dict(texture='leather')),
    'Leather | Dark': ((.017, .015, .015), 0, .48, dict(texture='leather')),
    'Leather | Stitch': ((.42, .30, .19), 0, .70, {}),
    'Suede': ((.052, .043, .038), 0, .95, dict(sheen=.5)),
    'Carpet': ((.050, .033, .024), 0, .98, dict(texture='carpet')),
    'Brake | Ceramic': ((.070, .070, .074), .35, .42, {}),
    'Brake | Caliper': ((.032, .034, .042), .5, .34, dict(coat=.7)),
    'Badge | Enamel': ((.62, .018, .014), 0, .18, dict(coat=1)),
    'Badge | White': ((.86, .86, .84), 0, .30, {}),
    'Dial | Face': ((.008, .008, .010), 0, .40, {}),
    'Dial | Mark': ((.80, .82, .86), 0, .45, dict(glow=((.80, .88, 1.0), .35))),
    'Dial | Needle': ((.80, .05, .02), 0, .40, dict(glow=((1.0, .10, .03), .5))),
    'Dial | Screen': ((.006, .006, .014), 0, .12, dict(glow=((.10, .14, .55), .035))),
    'Light | Head': ((.95, .97, 1.0), 0, .20, dict(glow=((.92, .96, 1.0), .15))),
    'Light | Day': ((.95, .97, 1.0), 0, .20, dict(glow=((.90, .95, 1.0), .15))),
    'Light | Tail': ((.60, .008, .010), 0, .24, dict(glow=((1.0, .02, .015), .12))),
    'Light | Brake': ((.60, .008, .010), 0, .24, dict(glow=((1.0, .02, .015), .06))),
    'Light | Turn': ((.78, .74, .66), 0, .24, dict(glow=((1.0, .36, .03), .05))),
    'Light | Reverse': ((.88, .90, .92), 0, .24, dict(glow=((1.0, 1.0, 1.0), .05))),
}

_made = {}


def reset():
    _made.clear()


def material(name, textures=None):
    if name in _made:
        return _made[name]
    colour, metal, rough, extra = FINISHES[name]
    m = bpy.data.materials.new(name)
    tree = m.node_tree
    b = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*colour, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    m.diffuse_color = (*colour, 1)
    m.metallic, m.roughness = metal, rough
    m.use_backface_culling = False
    if 'coat' in extra:
        b.inputs['Coat Weight'].default_value = extra['coat']
        b.inputs['Coat Roughness'].default_value = .02
    if 'sheen' in extra:
        b.inputs['Sheen Weight'].default_value = extra['sheen']
    if 'glow' in extra:
        tint, power = extra['glow']
        b.inputs['Emission Color'].default_value = (*tint, 1)
        b.inputs['Emission Strength'].default_value = power
    if 'glass' in extra:
        # A thin pane: transmission without refraction, tinted by its base colour.
        b.inputs['Transmission Weight'].default_value = 1
        b.inputs['Thin Wall'].default_value = True
        b.inputs['IOR'].default_value = 1.5
        m.surface_render_method = 'BLENDED'
        m['glass'] = extra['glass']
    if textures and extra.get('texture') in textures:
        textures[extra['texture']](m, b)
    _made[name] = m
    return m
