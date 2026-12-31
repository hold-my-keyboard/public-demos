import { CatmullRomCurve3, Color, CustomBlending, Float32BufferAttribute, Mesh, OneFactor, ShaderMaterial, TubeGeometry, Vector3, ZeroFactor } from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

// Streamlines traced over the real surface at build time. Pulses run along them.
export function createAirflow({ lines }) {
  const tubes = lines.map((line, i) => {
    const curve = new CatmullRomCurve3(line.map(p => new Vector3(...p)), false, 'centripetal');
    const tube = new TubeGeometry(curve, line.length * 2, .0042, 5);
    const seed = Math.abs(Math.sin(i * 12.9898) * 43758.5453) % 1;
    tube.setAttribute('seed', new Float32BufferAttribute(new Float32Array(tube.attributes.position.count).fill(seed), 1));
    return tube;
  });
  const geometry = mergeGeometries(tubes);
  tubes.forEach(tube => tube.dispose());
  const uniforms = { time: { value: 0 }, level: { value: 0 }, brake: { value: 0 }, tint: { value: new Color('#8fc4ff') } };
  const mesh = new Mesh(geometry, new ShaderMaterial({
    uniforms, transparent: true, depthWrite: false, toneMapped: false,
    // Light is added to the picture, but the alpha channel belongs to the lamps.
    blending: CustomBlending, blendSrc: OneFactor, blendDst: OneFactor, blendSrcAlpha: ZeroFactor, blendDstAlpha: OneFactor,
    vertexShader: `
      attribute float seed; varying float reach, id;
      uniform float brake, time;
      void main() {
        reach = uv.x; id = seed;
        vec3 p = position;
        // The raised wing throws the wake upwards and stirs it.
        float wake = smoothstep(-1.55, -2.6, p.z) * step(.55, p.y) * step(abs(p.x), .62);
        p.y += wake * brake * (.32 + .10 * sin(p.z * 5. + time * 9. + seed * 6.28));
        p.x += wake * brake * .07 * sin(p.z * 7. + time * 11. + seed * 20.);
        gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.);
      }`,
    fragmentShader: `
      uniform float time, level; uniform vec3 tint; varying float reach, id;
      void main() {
        float run = fract(reach * 1.6 - time * (.62 + .2 * id) + id);
        float pulse = smoothstep(0., .55, run) * smoothstep(1., .93, run);
        float ends = smoothstep(0., .12, reach) * smoothstep(1., .72, reach);
        gl_FragColor = vec4(tint * (.10 + 1.3 * pulse * pulse) * ends * level * (.18 + .82 * pulse), 1.);
      }`
  }));
  mesh.frustumCulled = false;
  mesh.visible = false;
  return {
    mesh, uniforms,
    dispose() { geometry.dispose(); mesh.material.dispose(); }
  };
}
