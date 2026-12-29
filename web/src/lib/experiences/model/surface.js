import { DoubleSide } from 'three';

// Detail is sampled from rest-space coordinates, before morphs or skinning.
// A smooth band limit keeps the weave and pores stable in wider shots.
export function finishMaterial(mat, unitsPerMeter) {
  const [kind] = mat.name.split(' | ');
  if (kind === 'Hair') {
    mat.side = DoubleSide;
    mat.color.setRGB(.64,.71,.79);
    mat.roughness = Math.max(.51, mat.roughness);
    if (mat.anisotropy) mat.anisotropyRotation = Math.PI/2;
  }
  if (kind === 'Armor' && mat.name.endsWith('Porcelain')) mat.color.setRGB(.635,.67,.72);
  if (!['Cloth','Skin','Leather','Eyes'].includes(kind)) return;
  const skin = kind === 'Skin';
  const eye = kind === 'Eyes';
  if (skin) {
    mat.roughness = .52;
    mat.color.setRGB(1.30,1.43,1.49);
    mat.map.anisotropy = 4;
  }
  if (kind === 'Cloth') {
    if (mat.map) mat.map.anisotropy = 4;
    if (mat.normalMap) mat.normalMap.anisotropy = 4;
    if (mat.name.endsWith('Oxblood')) mat.color.setRGB(.43,.37,.35);
    if (mat.name.endsWith('Vermilion')) mat.color.setRGB(.77,.72,.69);
    if (mat.name.endsWith('Linen')) mat.color.setRGB(.76,.82,.91);
    if (mat.name.endsWith('Midnight twill')) mat.color.setRGB(.95,.88,.77);
  }
  if (eye) {
    mat.roughness = .24;
    mat.color.setRGB(.69,.68,.65);
  }
  mat.customProgramCacheKey = () => 'studio-' + kind;
  mat.onBeforeCompile = program => {
    program.vertexShader = 'varying vec3 localPoint;\n' + program.vertexShader.replace(
      '#include <begin_vertex>', '#include <begin_vertex>\n localPoint = position * ' + unitsPerMeter.toFixed(1) + ';'
    );
    program.fragmentShader = `
      varying vec3 localPoint;
      float speckle(vec3 p) {
        vec3 q = fract(p*vec3(.1031,.11369,.13787));
        q += dot(q,q.yzx+19.19);
        return fract((q.x+q.y)*q.z);
      }
      float cells(vec3 p) {
        vec3 c = floor(p), f = fract(p);
        f = f*f*(3.-2.*f);
        vec2 b = vec2(1.,0.);
        return mix(
          mix(mix(speckle(c),speckle(c+b.xyy),f.x),mix(speckle(c+b.yxy),speckle(c+b.xxy),f.x),f.y),
          mix(mix(speckle(c+b.yyx),speckle(c+b.xyx),f.x),mix(speckle(c+b.yxx),speckle(c+b.xxx),f.x),f.y),
          f.z)-.5;
      }
    ` + program.fragmentShader;
    if (eye) {
      program.fragmentShader = program.fragmentShader.replace('#include <opaque_fragment>', `
        // Specular reflection of the studio softbox on the curved cornea.
        vec3 ray = inverseTransformDirection(reflect(-geometryViewDir, normal), viewMatrix);
        float light = max(0., dot(ray, normalize(vec3(.38,.52,.92))));
        outgoingLight += vec3(.62,.61,.56)*pow(light,122.);
        #include <opaque_fragment>
      `);
      return;
    }
    program.fragmentShader = program.fragmentShader.replace('#include <normal_fragment_maps>', `
      #include <normal_fragment_maps>
      float footprint = length(fwidth(localPoint));
      float grain = cells(localPoint * ${skin ? '19.' : '12.'}) * (1. - smoothstep(.045,.19,footprint));
      float relief = grain;
      ${kind === 'Cloth' ? `
        vec2 weave = vec2(localPoint.x+localPoint.z*.4, localPoint.z-localPoint.x*.4+localPoint.y*.65)*43.;
        float thread = sin(weave.x)*sin(weave.y) * (1.-smoothstep(.03,.078,footprint));
        relief += thread*.54;
        float nap = cells(localPoint*3.5) + .44*cells(localPoint*1.2);
        diffuseColor.rgb *=  .82 + .20*grain + thread*.09 + .10*nap;
      ` : `
        diffuseColor.rgb *= 1.+grain*.16;
      `}
      normal = normalize(normal + vec3(-dFdx(relief),-dFdy(relief),0.)*.125);
      roughnessFactor = clamp(roughnessFactor + grain*.15, .18, 1.);
    `);
    if (skin) {
      program.fragmentShader = program.fragmentShader.replace('#include <opaque_fragment>', `
        // Warm diffuse bounce along shallow surface angles.
        float edge = pow(1.-clamp(dot(normal,geometryViewDir),0.,1.), 3.);
        outgoingLight += diffuseColor.rgb * vec3(.12,.043,.026) * (.4+edge);
        #include <opaque_fragment>
      `);
    }
  };
}
