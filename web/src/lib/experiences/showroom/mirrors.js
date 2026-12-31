import * as THREE from 'three';

const SIZE = [640, 320];

// Working mirrors for the driver's seat. Behind each glass stands a camera at the
// mirror image of the driver's eye, looking out through the glass as if it were a window.
export function createMirrors(renderer, scene, root) {
  const bias = new THREE.Matrix4().set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1);
  const eye = new THREE.Vector3(), toEye = new THREE.Vector3(), corner = new THREE.Vector4(), cut = new THREE.Vector4();
  const plane = new THREE.Plane(), frustum = new THREE.Frustum(), sphere = new THREE.Sphere(), seen = new THREE.Matrix4();
  const glasses = [];

  root.traverse(mesh => {
    if (!mesh.isMesh || mesh.material.name !== 'Mirror') return;
    mesh.geometry.computeBoundingSphere();
    const { normal } = mesh.geometry.attributes;
    const facing = new THREE.Vector3(), one = new THREE.Vector3();
    for (let k = 0; k < normal.count; k++) facing.add(one.fromBufferAttribute(normal, k));
    const target = new THREE.WebGLRenderTarget(...SIZE, { type: THREE.HalfFloatType, samples: 4 });
    const live = new THREE.ShaderMaterial({
      name: 'Mirror | Live',
      uniforms: { view: { value: target.texture }, project: { value: new THREE.Matrix4() } },
      vertexShader: `
        uniform mat4 project; varying vec4 seen;
        void main() {
          seen = project * modelMatrix * vec4(position, 1.);
          gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.);
        }`,
      fragmentShader: `
        uniform sampler2D view; varying vec4 seen;
        void main() {
          gl_FragColor = vec4(texture2DProj(view, seen).rgb * vec3(.88, .91, .93), 1.);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`
    });
    glasses.push({
      mesh, live, target, plain: mesh.material, facing: facing.normalize(), camera: new THREE.PerspectiveCamera(20, SIZE[0] / SIZE[1], .02, 60),
      middle: new THREE.Vector3(), out: new THREE.Vector3()
    });
  });

  // Start the view at the glass, so nothing standing behind it gets in the way.
  function clipAtGlass(camera, out, middle) {
    plane.setFromNormalAndCoplanarPoint(out, middle).applyMatrix4(camera.matrixWorldInverse);
    cut.set(...plane.normal, plane.constant);
    const p = camera.projectionMatrix.elements;
    corner.set((Math.sign(cut.x) + p[8]) / p[0], (Math.sign(cut.y) + p[9]) / p[5], -1, (1 + p[10]) / p[14]);
    cut.multiplyScalar(2 / cut.dot(corner));
    [p[2], p[6], p[10], p[14]] = [cut.x, cut.y, cut.z + 1, cut.w];
    camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
  }

  return {
    update(viewer) {
      viewer.updateMatrixWorld();
      eye.setFromMatrixPosition(viewer.matrixWorld);
      frustum.setFromProjectionMatrix(seen.multiplyMatrices(viewer.projectionMatrix, viewer.matrixWorldInverse));
      const showing = glasses.filter(({ mesh, facing, middle, out, plain, live }) => {
        mesh.updateWorldMatrix(true, false);
        sphere.copy(mesh.geometry.boundingSphere).applyMatrix4(mesh.matrixWorld);
        middle.copy(sphere.center);
        out.copy(facing).transformDirection(mesh.matrixWorld);
        const free = mesh.material === plain || mesh.material === live;
        return free && toEye.copy(eye).sub(middle).dot(out) > 0 && frustum.intersectsSphere(sphere);
      });
      if (!showing.length) return;
      for (const { mesh } of showing) mesh.visible = false;
      const automatic = renderer.shadowMap.autoUpdate;
      renderer.shadowMap.autoUpdate = false;
      for (const { mesh, live, target, camera, middle, out } of showing) {
        const depth = toEye.copy(eye).sub(middle).dot(out);
        camera.position.copy(eye).addScaledVector(out, -2 * depth);
        camera.lookAt(middle);
        const radius = mesh.geometry.boundingSphere.radius;
        camera.fov = 2 * THREE.MathUtils.radToDeg(Math.atan(.62 * radius / camera.position.distanceTo(middle)));
        camera.updateProjectionMatrix();
        camera.updateMatrixWorld();
        live.uniforms.project.value.copy(bias).multiply(camera.projectionMatrix).multiply(camera.matrixWorldInverse);
        clipAtGlass(camera, out, middle);
        renderer.setRenderTarget(target);
        renderer.clear();
        renderer.render(scene, camera);
      }
      renderer.setRenderTarget(null);
      renderer.shadowMap.autoUpdate = automatic;
      for (const { mesh, live } of showing) Object.assign(mesh, { visible: true, material: live });
    },
    rest() {
      for (const { mesh, plain, live } of glasses) if (mesh.material === live) mesh.material = plain;
    },
    dispose() {
      this.rest();
      for (const { live, target } of glasses) { live.dispose(); target.dispose(); }
    }
  };
}
