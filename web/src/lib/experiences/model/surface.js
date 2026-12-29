import * as THREE from 'three';

// A single depth pass from the fitted Blender camera prevents details from
// passing through the face onto the opposite cheek or the back of the tunic.
export function makeProjector(renderer, scene, lens, board, crop) {
  const resolution = 1536;
  const depth = new THREE.WebGLRenderTarget(resolution, resolution, {
    depthTexture: new THREE.DepthTexture(resolution, resolution)
  });
  const flat = new THREE.MeshBasicMaterial({ side: THREE.DoubleSide });
  scene.overrideMaterial = flat;
  renderer.setRenderTarget(depth);
  renderer.render(scene, lens);
  renderer.setRenderTarget(null);
  scene.overrideMaterial = null;
  flat.dispose();

  const uniforms = {
    portrait: { value: board },
    occlusion: { value: depth.depthTexture },
    intensity: { value: 1 },
    region: { value: new THREE.Vector4(crop.x / crop.width,
      1 - (crop.y + crop.size) / crop.height, crop.size / crop.width, crop.size / crop.height) },
    projector: { value: new THREE.Matrix4().multiplyMatrices(lens.projectionMatrix, lens.matrixWorldInverse) }
  };

  function apply(mat) {
    const cloth = mat.name.startsWith('Cloth');
    const skin = mat.name.startsWith('Skin');
    const fibres = mat.name.startsWith('Hair');
    const eyes = mat.name.startsWith('Eyes');
    if (fibres) {
      mat.roughness = .68;
      mat.side = THREE.DoubleSide;
    }
    mat.customProgramCacheKey = () => [cloth, skin, fibres, eyes].join('-');
    mat.onBeforeCompile = (program) => {
      Object.assign(program.uniforms, uniforms);
      program.vertexShader = `
        uniform mat4 projector;
        varying vec3 projected;
        varying vec3 surfacePoint;
      ` + program.vertexShader.replace('#include <project_vertex>', `
        #include <project_vertex>
        surfacePoint = (modelMatrix * vec4(transformed, 1.)).xyz;
        projected = (projector * vec4(surfacePoint, 1.)).xyz * .5 + .5;
      `);
      program.fragmentShader = `
        varying vec3 projected;
        varying vec3 surfacePoint;
        uniform sampler2D portrait;
        uniform sampler2D occlusion;
        uniform vec4 region;
        uniform float intensity;
        float grain(vec3 p) {
          vec3 s = fract(p * vec3(.1031, .11369, .13787));
          s += dot(s, s.yzx + 19.19);
          return fract((s.x+s.y)*s.z);
        }
      ` + program.fragmentShader.replace('#include <opaque_fragment>', `
        vec2 p = projected.xy;
        vec3 sampleRGB = texture2D(portrait, region.xy + p * region.zw).rgb;
        float surfaceDepth = texture2D(occlusion, p).x;
        float angleMask = 1. - smoothstep(.00065, .0026, projected.z - surfaceDepth);
        float margin = min(min(p.x, 1.-p.x), 1.-p.y);
        float coverage = smoothstep(0., .006, margin) * smoothstep(0., .043, p.y);
        // The board background is neutral mid-grey. Let the silhouette,
        // stray fibres and reflective trim keep their own physical shading.
        float neutral = length(sampleRGB - vec3(.31, .294, .307));
        float interior = smoothstep(.28, .365, p.x) * (1. - smoothstep(.585, .65, p.x))
          * (1. - smoothstep(.35, .4, p.y));
        coverage *= max(interior, smoothstep(.036, .092, neutral));
        float amount = coverage * angleMask * intensity * ${skin ? '.985' : eyes ? '.998' : fibres ? '.87' : '.997'};
        vec3 matched = sampleRGB + .045 * clamp(outgoingLight-sampleRGB, -.6*sampleRGB, sampleRGB);
        outgoingLight = mix(outgoingLight, matched, amount);
        ${skin || cloth ? `
          float fleck = grain(floor(surfacePoint * 21.));
          outgoingLight *= 1. + (fleck-.5) * ${skin ? '.082' : '.17'};
        ` : ''}
        ${cloth ? `
          float phase = (surfacePoint.x + surfacePoint.y*.84 + surfacePoint.z*.44)*49.;
          float weft = cos(phase) * (1. - smoothstep(1.4, 3., fwidth(phase)));
          outgoingLight *= 1. + .083*weft;
        ` : ''}
        #include <opaque_fragment>
      `);
    };
    mat.needsUpdate = true;
  }
  return { apply, amount: uniforms.intensity, dispose: () => depth.dispose() };
}
