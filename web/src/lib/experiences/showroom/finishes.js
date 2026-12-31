import * as THREE from 'three';

const PAINT_VERTEX = `
  varying vec3 vSpot;
  varying vec3 vFacing;
`;
const PAINT_FRAGMENT = `
  varying vec3 vSpot;
  varying vec3 vFacing;
  uniform float uFlake;
  uniform float uCarbon;
  uniform sampler2D uWeave;
  uniform sampler2D uWeaveNormal;
  vec3 scatter(vec3 p) {
    p = fract(p * vec3(.1031, .1030, .0973));
    p += dot(p, p.yxz + 33.33);
    return fract((p.xxy + p.yxx) * p.zyx) * 2. - 1.;
  }
`;

// Cavities are baked into vertex colours. Diffuse light and metals take them from
// the base colour, but reflections on lacquer and leather need them applied here.
const CAVITY = `
  #include <aomap_fragment>
  #ifdef USE_COLOR
    float cavity = vColor.r;
    reflectedLight.indirectSpecular *= mix(cavity, 1., metalnessFactor * .7);
    #ifdef USE_CLEARCOAT
      clearcoatSpecularIndirect *= smoothstep(.02, .72, cavity);
      clearcoatSpecularDirect *= cavity;
    #endif
  #endif
`;

function shadeCavities(program) {
  program.fragmentShader = program.fragmentShader.replace('#include <aomap_fragment>', CAVITY);
}

function paint(material, weave) {
  const uniforms = {
    uFlake: { value: .1 }, uCarbon: { value: 0 },
    uWeave: { value: weave.map }, uWeaveNormal: { value: weave.normal }
  };
  material.clearcoat = 1;
  material.clearcoatRoughness = .025;
  material.customProgramCacheKey = () => 'showroom-paint';
  material.onBeforeCompile = program => {
    Object.assign(program.uniforms, uniforms);
    program.vertexShader = PAINT_VERTEX + program.vertexShader.replace('#include <begin_vertex>',
      '#include <begin_vertex>\n vSpot = position; vFacing = normal;');
    program.fragmentShader = PAINT_FRAGMENT + program.fragmentShader
      // Lacquer bounces light into its own hollows, so it darkens more gently than cloth.
      .replace('#include <color_fragment>', 'diffuseColor.rgb *= pow(vColor.rgb, vec3(.6));')
      .replace('#include <metalnessmap_fragment>', `
        #include <metalnessmap_fragment>
        vec3 side = abs(normalize(vFacing));
        // Drape the weave from whichever axis the panel faces.
        vec3 across = dFdx(vSpot), along = dFdy(vSpot);
        vec2 cloth = vSpot.xz, clothX = across.xz, clothY = along.xz;
        if (side.x > side.y && side.x > side.z) { cloth = vSpot.zy; clothX = across.zy; clothY = along.zy; }
        else if (side.z > side.y) { cloth = vSpot.xy; clothX = across.xy; clothY = along.xy; }
        const float tile = 1. / .064;
        if (uCarbon > .5) {
          vec3 tow = textureGrad(uWeave, cloth * tile, clothX * tile, clothY * tile).rgb;
          diffuseColor.rgb = tow * .55 * vColor.rgb;
          roughnessFactor = .40;
          metalnessFactor = .3;
        }`)
      .replace('#include <clearcoat_normal_fragment_begin>', `
        #include <clearcoat_normal_fragment_begin>
        if (uCarbon > .5) {
          vec3 lean = textureGrad(uWeaveNormal, cloth * tile, clothX * tile, clothY * tile).xyz * 2. - 1.;
          normal = normalize(normal + (viewMatrix * vec4(lean.x, 0., lean.y, 0.)).xyz * .55);
        } else {
          // Aluminium flakes in the base coat. They melt into sheen with distance.
          float grain = 1150.;
          float blur = smoothstep(.35, 1.9, length(fwidth(vSpot)) * grain);
          vec3 flake = scatter(floor(vSpot * grain));
          normal = normalize(normal + flake * uFlake * (1. - blur));
          roughnessFactor = mix(roughnessFactor * .82, roughnessFactor, blur);
        }`);
    shadeCavities(program);
  };
  return uniforms;
}

// Glass keeps full-strength reflections while the pane itself stays see-through.
function glaze(material, { tint, opacity, glow }) {
  material.transmission = 0;
  material.thickness = 0;
  material.transparent = true;
  material.depthWrite = false;
  material.side = THREE.DoubleSide;
  material.metalness = 0;
  material.roughness = .015;
  material.ior = 1.52;
  material.color.set(tint);
  material.opacity = opacity;
  material.vertexColors = false;
  if (glow) material.emissive.set(glow);
  material.emissiveIntensity = 0;
  material.customProgramCacheKey = () => 'showroom-glass';
  material.onBeforeCompile = program => {
    program.fragmentShader = program.fragmentShader.replace('#include <opaque_fragment>', `
      vec3 mirrored = totalSpecular;
      float solid = clamp(diffuseColor.a + max(mirrored.r, max(mirrored.g, mirrored.b)), 0., 1.);
      vec3 body = totalDiffuse * diffuseColor.a + totalEmissiveRadiance + mirrored;
      gl_FragColor = vec4(body / max(solid, .001), solid);
    `);
  };
  material.needsUpdate = true;
}

// Lamps announce themselves to the bloom pass through alpha values above one, so
// polished metal under a bright softbox never glows by accident.
function signal(material) {
  const glow = { value: 0 };
  material.customProgramCacheKey = () => 'showroom-lamp';
  material.onBeforeCompile = program => {
    program.uniforms.uGlow = glow;
    program.fragmentShader = 'uniform float uGlow;\n' + program.fragmentShader
      .replace('#include <opaque_fragment>', '#include <opaque_fragment>\n gl_FragColor.a = 1. + uGlow;');
    shadeCavities(program);
  };
  return glow;
}

const GLASS = {
  'Glass | Clear': { tint: '#0c1412', opacity: .30 },
  'Glass | Lens': { tint: '#dfe8ee', opacity: .05 },
  'Glass | Red': { tint: '#7c0307', opacity: .66, glow: '#ff1408' },
  'Glass | Amber': { tint: '#c65a06', opacity: .6, glow: '#ff7a10' }
};

// Lamp name: colour, brightness when lit, faint level when the car sleeps, bloom.
const LAMPS = {
  'Light | Head': ['#f3f7ff', 9, .06, 1], 'Light | Day': ['#eaf2ff', 6, .06, .8], 'Light | Tail': ['#ff1206', 3.4, .05, .9],
  'Light | Brake': ['#ff1408', 5.2, .04, 1], 'Light | Turn': ['#ff7a12', 6, 0, .9], 'Light | Reverse': ['#f6f8ff', 4, .02, .5],
  'Dial | Mark': ['#dfe9ff', 1.15, .10, .05], 'Dial | Needle': ['#ff3312', 2.2, .08, .16], 'Dial | Screen': ['#1c33c8', .5, .02, 0]
};

export function createFinishes(root, renderer) {
  const materials = new Map();
  root.traverse(mesh => {
    if (mesh.isMesh) materials.set(mesh.material.name, mesh.material);
  });
  const sharpest = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  const carbon = materials.get('Carbon');
  const weave = { map: carbon?.map ?? null, normal: carbon?.normalMap ?? null };
  const coats = {};
  const lamps = new Map();
  for (const [name, material] of materials) {
    for (const map of [material.map, material.normalMap]) if (map) map.anisotropy = sharpest;
    if (name.startsWith('Paint')) {
      coats[name.endsWith('Primary') ? 'primary' : 'secondary'] = { material, uniforms: paint(material, weave) };
    } else if (GLASS[name]) {
      glaze(material, GLASS[name]);
    } else {
      material.customProgramCacheKey = () => 'showroom-cavity';
      material.onBeforeCompile = shadeCavities;
    }
    if (LAMPS[name]) {
      const [colour, bright, dim, bloom] = LAMPS[name];
      material.emissive.set(colour);
      material.emissiveIntensity = dim;
      lamps.set(name, { material, bright, dim, bloom, glow: signal(material), level: 0, goal: 0 });
    }
  }
  const redLens = materials.get('Glass | Red');
  const turned = materials.get('Metal | Turned');
  if (turned) turned.normalScale.setScalar(1.15);
  // Mirrors show the room, not the shade of their own frame.
  const mirror = materials.get('Mirror');
  if (mirror) Object.assign(mirror, { vertexColors: false }).color.set('#e6ebee');
  const gloss = materials.get('Trim | Gloss');
  if (gloss) Object.assign(gloss, { specularIntensity: .5, clearcoat: .3 });
  // Fine strands sparkle far more in real time than in a path tracer.
  const strands = materials.get('Metal | Mesh');
  if (strands) Object.assign(strands, { roughness: .5 }).color.set('#3b3e43');

  function coat(part, look) {
    const { material, uniforms } = coats[part];
    uniforms.uCarbon.value = look === 'carbon' ? 1 : 0;
    if (look === 'carbon') {
      material.color.set('#ffffff');
      material.clearcoat = 1;
    } else if (look === 'aluminium') {
      material.color.set('#d6d9dc');
      Object.assign(material, { metalness: 1, roughness: .15, clearcoat: .35 });
      uniforms.uFlake.value = 0;
    } else {
      material.color.set(look);
      const { l, s } = material.color.getHSL({}, THREE.SRGBColorSpace);
      // Pale colours are pearl over a white base, dark and vivid ones carry more metal.
      const pearl = l > .72;
      Object.assign(material, { metalness: pearl ? .08 : .42 + .18 * s, roughness: pearl ? .46 : .36, clearcoat: 1 });
      uniforms.uFlake.value = pearl ? .06 : .15;
    }
  }

  return {
    materials,
    livery({ primary, secondary, main, dark }) {
      coat('primary', primary);
      coat('secondary', secondary);
      materials.get('Leather | Main')?.color.set(main);
      materials.get('Leather | Dark')?.color.set(dark);
    },
    // Fade a lamp towards a share of its full brightness.
    lamp(name, goal) {
      const lamp = lamps.get(name);
      if (lamp) lamp.goal = goal;
    },
    advance(dt) {
      let changing = false;
      for (const lamp of lamps.values()) {
        const gap = lamp.goal - lamp.level;
        if (!gap) continue;
        // Filaments cool more slowly than they heat.
        const step = dt * (gap > 0 ? 9 : 5.5);
        lamp.level = Math.abs(gap) <= step ? lamp.goal : lamp.level + Math.sign(gap) * step;
        lamp.material.emissiveIntensity = lamp.dim + (lamp.bright - lamp.dim) * lamp.level;
        lamp.glow.value = lamp.bloom * lamp.level;
        changing = true;
      }
      if (redLens) redLens.emissiveIntensity = .5 * lamps.get('Light | Tail').level + .8 * lamps.get('Light | Brake').level;
      return changing;
    },
    dispose() {
      for (const material of materials.values()) {
        for (const value of Object.values(material)) if (value?.isTexture) value.dispose();
        material.dispose();
      }
    }
  };
}
