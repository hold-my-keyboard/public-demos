import * as THREE from 'three';

// Panels: position, size, brightness and tint. They face the car and exist only
// inside the reflection probe, so no light source is ever visible in the shot.
const MOODS = {
  Studio: {
    sky: ['#020304', '#10151d', '#050608'], floor: '#16191d', far: '#1d2127', top: '#07090b',
    mirror: .42, shade: .9, key: .9, glow: 1.5,
    panels: [
      [[1.15, 4.2, .2], [.62, 9.5], 12], [[-1.25, 4.1, .2], [.46, 9.5], 10], [[0, 5.2, -4.6], [5.5, .8], 5],
      [[7.4, 1.75, .4], [11, .42], 9, '#e9f1ff'], [[-7.4, 1.6, .2], [11, .36], 8.5, '#fff1e2'],
      [[7.8, .5, -1], [9, .7], .9], [[-7.8, .5, -1], [9, .7], .9],
      [[0, 2.5, 9], [7.5, .9], 3.6], [[0, 2.7, -9], [8, 1.0], 4.2], [[4.6, 2.4, 7], [2.2, 2.4], 1.5], [[-5, 2.4, -7], [2.4, 2.4], 1.5, '#d9e6ff'],
      // Low cards at the corners put light into the wheels from every three-quarter view.
      [[6.2, .8, 6.8], [4.6, 1.7], 2.4], [[-6.2, .8, 6.8], [4.6, 1.7], 2.4], [[6.2, .8, -6.8], [4.6, 1.7], 2], [[-6.2, .8, -6.8], [4.6, 1.7], 2]
    ]
  },
  Gallery: {
    sky: ['#e9ecef', '#c9ced4', '#8f959c'], floor: '#b9bdc2', far: '#d4d8dc', top: '#f0f2f4',
    mirror: .26, shade: .74, key: 1.9, glow: .55,
    panels: [
      [[0, 5, 0], [4.6, 9], 4.6], [[8, 2.6, 0], [12, 3.4], 1.9], [[-8, 2.6, 0], [12, 3.4], 1.7],
      // Black flags draw the dark lines that give white surroundings some shape.
      [[6.5, .95, 0], [13, .32], .015], [[-6.5, .95, 0], [13, .32], .015], [[2.9, 4.6, 0], [.34, 11], .02], [[-2.9, 4.6, 0], [.34, 11], .02],
      [[0, 1.0, 8], [8, .3], .02], [[0, 1.0, -8], [8, .3], .02]
    ]
  },
  Dusk: {
    sky: ['#142347', '#f08a4c', '#171214'], floor: '#16141a', far: '#5b4048', top: '#141d38',
    mirror: .55, shade: .80, key: 1.3, glow: .9,
    panels: [
      [[-8, .95, 5.2], [9, .8], 21, '#ffb066'], [[-8.4, 1.8, 4.6], [11, 1.2], 4.6, '#ff8a6a'], [[0, 5.4, 0], [5, 10], 1.15, '#7f9cff'],
      [[1.0, 4.4, 0], [.36, 9], 5.5, '#bcd0ff'], [[8, 1.6, -2], [10, .5], 3.6, '#8fb0ff'], [[1, 1.5, -9], [8, .9], 3.4, '#c9a0ff']
    ]
  }
};

function skyMaterial([zenith, horizon, ground], power = 1) {
  return new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, toneMapped: false,
    uniforms: {
      zenith: { value: new THREE.Color(zenith) }, horizon: { value: new THREE.Color(horizon) },
      ground: { value: new THREE.Color(ground) }, power: { value: power }
    },
    vertexShader: 'varying vec3 ray; void main() { ray = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: `
      uniform vec3 zenith, horizon, ground; uniform float power; varying vec3 ray;
      void main() {
        float h = normalize(ray).y;
        vec3 sky = mix(horizon, zenith, pow(clamp(h, 0., 1.), .42));
        gl_FragColor = vec4(mix(sky, ground, smoothstep(.0, -.10, h)) * power, 1.);
      }`
  });
}

function softbox(size, power, tint = '#ffffff') {
  return new THREE.ShaderMaterial({
    side: THREE.DoubleSide, transparent: true, depthWrite: false, toneMapped: false,
    uniforms: { size: { value: new THREE.Vector2(...size) }, tint: { value: new THREE.Color(tint).multiplyScalar(power) } },
    vertexShader: 'varying vec2 at; uniform vec2 size; void main() { at = (uv - .5) * size; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: `
      uniform vec2 size; uniform vec3 tint; varying vec2 at;
      void main() {
        vec2 edge = size / 2. - abs(at);
        float soft = min(size.x, size.y) * .14;
        float cover = smoothstep(0., soft, edge.x) * smoothstep(0., soft, edge.y);
        gl_FragColor = vec4(tint, cover);
      }`
  });
}

function reflections(renderer, mood, size) {
  const scene = new THREE.Scene();
  scene.add(new THREE.Mesh(new THREE.SphereGeometry(30, 32, 24), skyMaterial(mood.sky)));
  for (const [at, area, power, tint] of mood.panels) {
    const panel = new THREE.Mesh(new THREE.PlaneGeometry(...area), softbox(area, power, tint));
    panel.position.set(...at);
    // Long overhead strips run along the car, everything else faces it upright.
    if (Math.abs(at[1]) > 3 && Math.abs(at[2]) < 3) panel.rotation.x = Math.PI / 2;
    else panel.lookAt(0, .55, at[2] * .1);
    scene.add(panel);
  }
  const generator = new THREE.PMREMGenerator(renderer);
  const target = generator.fromScene(scene, 0, .1, 60, { size, position: new THREE.Vector3(0, .72, 0) });
  generator.dispose();
  scene.traverse(mesh => { mesh.geometry?.dispose(); mesh.material?.dispose(); });
  return target;
}

export function createStudio(renderer, scene, shadowMap, quality) {
  const probes = new Map();
  let current = 'Studio';
  const colours = { floor: new THREE.Color(), far: new THREE.Color(), top: new THREE.Color() };
  const backdrop = new THREE.Mesh(new THREE.SphereGeometry(40, 32, 20), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false,
    uniforms: { far: { value: colours.far }, top: { value: colours.top } },
    vertexShader: 'varying vec3 ray; void main() { ray = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: `
      uniform vec3 far, top; varying vec3 ray;
      float grain(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453) - .5; }
      void main() {
        float h = max(normalize(ray).y, 0.);
        // A trace of noise keeps the dark gradient from banding.
        gl_FragColor = vec4(mix(far, top, smoothstep(0., .55, h)) + grain(gl_FragCoord.xy) * .0016, 1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`
  }));
  backdrop.renderOrder = -2;
  scene.add(backdrop);

  const mirror = new THREE.WebGLRenderTarget(8, 8, {
    type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter
  });
  const uniforms = {
    floor: { value: colours.floor }, far: { value: colours.far }, mirror: { value: mirror.texture }, screen: { value: new THREE.Matrix4() },
    baked: { value: shadowMap }, strength: { value: 0 }, shade: { value: 0 }, glow: { value: 1 }, lift: { value: 0 },
    rush: { value: 0 }, time: { value: 0 }, beams: { value: 0 }
  };
  const floor = new THREE.Mesh(new THREE.CircleGeometry(26, 72).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({
    uniforms,
    vertexShader: `
      uniform mat4 screen; varying vec4 seen; varying vec3 spot;
      void main() {
        spot = position;
        seen = screen * vec4(position, 1.);
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.);
      }`,
    fragmentShader: `
      uniform vec3 floor, far; uniform sampler2D mirror, baked; uniform float strength, shade, glow, lift, rush, time, beams;
      varying vec4 seen; varying vec3 spot;
      float grain(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
      void main() {
        float r = length(spot.xz * vec2(1.25, .8));
        vec3 colour = floor * (1. + glow * 2.6 * exp(-r * r * .075));
        // The map covers 3.2 by 6.4 metres around the car.
        vec2 at = vec2(spot.x / 3.2 + .5, spot.z / 6.4 + .5);
        vec2 rim = smoothstep(vec2(0.), vec2(.10), at) * smoothstep(vec2(0.), vec2(.10), 1. - at);
        float under = 1. - texture2D(baked, at).r;
        colour *= 1. - clamp(under * 1.12, 0., 1.) * shade * rim.x * rim.y * (1. - lift);
        // Road markings of light streak past when the car is at speed.
        if (rush > .001) {
          float lane = smoothstep(.035, .0, abs(abs(spot.x) - 1.72)) + .55 * smoothstep(.022, .0, abs(abs(spot.x) - 2.9));
          float dash = smoothstep(.35, .5, abs(fract(spot.z * .22 + time * 5.2) - .5) * 1.6);
          colour += far * 5. * lane * dash * rush * exp(-spot.z * spot.z * .012);
        }
        if (beams > .001) {
          for (int k = 0; k < 2; k++) {
            vec2 d = spot.xz - vec2(k == 0 ? .66 : -.66, 2.0);
            float ahead = max(d.y, 0.);
            colour += vec3(.80, .88, 1.) * beams * .85 * exp(-pow(d.x / (.34 + ahead * .17), 2.)) * smoothstep(.15, 1.5, ahead) / (1. + ahead * ahead * .13);
          }
        }
        if (strength > 0.) {
          vec2 uv = seen.xy / seen.w;
          float spin = grain(gl_FragCoord.xy) * 6.2832;
          vec3 seenCar = vec3(0.);
          for (int k = 0; k < 6; k++) {
            float a = spin + float(k) * 2.39996, d = sqrt((float(k) + .5) / 6.) * .0062;
            seenCar += textureLod(mirror, uv + vec2(cos(a), sin(a) * 1.7) * d, 1.7).rgb;
          }
          vec3 eye = normalize(cameraPosition - spot);
          float glance = .34 + .66 * pow(1. - eye.y, 2.2);
          colour += min(seenCar / 6., vec3(6.)) * strength * glance * smoothstep(9., 3., r) * (1. - .55 * rush);
        }
        gl_FragColor = vec4(mix(colour, far, smoothstep(3.4, 15., length(spot.xz))) + (grain(gl_FragCoord.yx) - .5) * .0016, 1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`
  }));
  floor.renderOrder = -1;
  scene.add(floor);

  // Shadows of whatever is standing open, on top of the baked ones.
  const veil = new THREE.Mesh(new THREE.PlaneGeometry(14, 14).rotateX(-Math.PI / 2), new THREE.ShadowMaterial({ opacity: .3 }));
  veil.position.y = .002;
  veil.receiveShadow = true;
  scene.add(veil);

  const key = new THREE.DirectionalLight('#fff6ea', 1);
  key.position.set(-2.6, 7.5, 2.4);
  key.castShadow = quality.shadows;
  key.shadow.mapSize.setScalar(quality.shadows ? 2048 : 512);
  Object.assign(key.shadow.camera, { left: -3.6, right: 3.6, top: 3.8, bottom: -3.8, near: 1, far: 14 });
  key.shadow.radius = 5;
  key.shadow.bias = -.0004;
  key.shadow.normalBias = .012;
  scene.add(key);

  const eye = new THREE.PerspectiveCamera();
  eye.layers.set(1);
  const position = new THREE.Vector3(), aim = new THREE.Vector3(), up = new THREE.Vector3();
  const bias = new THREE.Matrix4().set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1);

  return {
    floor, key, uniforms,
    get mood() { return current; },
    set(name) {
      current = MOODS[name] ? name : 'Studio';
      const mood = MOODS[current];
      if (!probes.has(current)) probes.set(current, reflections(renderer, mood, quality.probe));
      scene.environment = probes.get(current).texture;
      for (const part of ['floor', 'far', 'top']) colours[part].set(mood[part]);
      uniforms.shade.value = mood.shade;
      uniforms.glow.value = mood.glow;
      veil.material.opacity = current === 'Gallery' ? .26 : .42;
      key.intensity = mood.key;
    },
    // How strongly the floor reflects, or not at all when nothing has been drawn for it.
    polish(on) { uniforms.strength.value = on ? MOODS[current].mirror : 0; },
    resize(width, height) {
      const share = quality.mirror ? .5 : 0;
      mirror.setSize(Math.max(8, Math.round(width * share)), Math.max(8, Math.round(height * share)));
    },
    // Draw the car from below the floor, where the eye would be behind a mirror.
    reflect(camera) {
      if (!uniforms.strength.value || !floor.visible) return;
      position.setFromMatrixPosition(camera.matrixWorld);
      camera.getWorldDirection(aim).add(position);
      up.set(0, 1, 0).applyQuaternion(camera.quaternion);
      eye.position.set(position.x, -position.y, position.z);
      eye.up.set(up.x, -up.y, up.z);
      eye.lookAt(aim.x, -aim.y, aim.z);
      eye.updateMatrixWorld();
      eye.projectionMatrix.copy(camera.projectionMatrix);
      eye.projectionMatrixInverse.copy(camera.projectionMatrixInverse);
      uniforms.screen.value.copy(bias).multiply(eye.projectionMatrix).multiply(eye.matrixWorldInverse);
      const automatic = renderer.shadowMap.autoUpdate;
      renderer.shadowMap.autoUpdate = false;
      renderer.setRenderTarget(mirror);
      renderer.clear();
      renderer.render(scene, eye);
      renderer.setRenderTarget(null);
      renderer.shadowMap.autoUpdate = automatic;
    },
    dispose() {
      for (const probe of probes.values()) probe.dispose();
      mirror.dispose();
      key.shadow.dispose();
      shadowMap.dispose();
      for (const mesh of [floor, veil, backdrop]) { mesh.geometry.dispose(); mesh.material.dispose(); }
    }
  };
}
