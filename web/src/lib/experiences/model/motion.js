import * as THREE from 'three';

function boneGuide(model) {
  const skeleton = new THREE.SkeletonHelper(model);
  skeleton.material.depthTest = false;
  skeleton.material.transparent = true;
  skeleton.material.depthWrite = false;
  skeleton.material.allowOverride = false;
  skeleton.renderOrder = 10;
  skeleton.setColors(new THREE.Color(0xff7c43), new THREE.Color(0xffe2ac));
  const joints = new THREE.BufferGeometry();
  const points = new THREE.BufferAttribute(new Float32Array(skeleton.bones.length * 3), 3);
  joints.setAttribute('position', points);
  const markers = new THREE.Points(joints, new THREE.PointsMaterial({
    color: 0xffdda2, size: 7, sizeAttenuation: false, transparent: true,
    depthTest: false, depthWrite: false, allowOverride: false
  }));
  markers.frustumCulled = false;
  markers.renderOrder = 11;
  const overlay = new THREE.Group();
  overlay.add(skeleton, markers);
  overlay.visible = false;
  function update() {
    if (!overlay.visible) return;
    skeleton.bones.forEach((bone, i) => {
      const m = bone.matrixWorld.elements;
      points.setXYZ(i, m[12], m[13], m[14]);
    });
    points.needsUpdate = true;
  }
  return {
    overlay, update,
    dispose() {
      skeleton.dispose();
      joints.dispose();
      markers.material.dispose();
    }
  };
}

function floorShadows(model, floor) {
  const feet = [];
  model.traverse(node => {
    if (node.isBone && node.name.startsWith('Foot')) feet.push(node);
  });
  const group = new THREE.Group();
  const geometry = new THREE.PlaneGeometry(25, 45);
  const material = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false,
    vertexShader: `
      varying vec2 coord;
      void main() {
        coord = uv - .5;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.);
      }`,
    fragmentShader: `
      varying vec2 coord;
      void main() {
        gl_FragColor = vec4(.022, .018, .015, .44 * exp(-dot(coord,coord)*17.));
        #include <colorspace_fragment>
      }`
  });
  const patches = feet.map(foot => {
    const mesh = new THREE.Mesh(geometry, material);
    mesh.rotation.x = -Math.PI/2;
    group.add(mesh);
    return { foot, mesh };
  });
  return {
    group,
    update() {
      if (!group.visible) return;
      for (const {foot, mesh} of patches) {
        const [x, y, z] = foot.matrixWorld.elements.slice(12,15);
        mesh.position.set(x, floor-.18, z+6);
        mesh.scale.setScalar(1 - THREE.MathUtils.clamp((y-floor-10)/28, 0, .6));
      }
    },
    dispose() { geometry.dispose(); material.dispose(); }
  };
}

export function createMotion(scene, model, animations, floor, onTime) {
  const mixer = new THREE.AnimationMixer(model);
  const rig = boneGuide(model);
  const shadows = floorShadows(model, floor);
  scene.add(rig.overlay, shadows.group);
  const priority = ['Walk', 'Salute', 'Attention', 'Idle', 'Look around'];
  const clips = animations.map(({ name, duration }) => ({ name, duration }))
    .sort((a, b) => priority.indexOf(a.name) - priority.indexOf(b.name));
  let action, previous, until, rate = 1;

  function endBlend() {
    if (!previous) return;
    previous.stop();
    previous = null;
    action.stopFading().setEffectiveWeight(1);
  }
  function select(name) {
    endBlend();
    const clip = animations.find(item => item.name === name);
    if (!clip) {
      mixer.stopAllAction();
      action = null;
    } else {
      const next = mixer.clipAction(clip);
      if (action && action !== next && !action.paused) {
        previous = action;
        until = mixer.time + .19;
      } else {
        action?.stop();
      }
      action = next.reset().setEffectiveWeight(1).play();
      if (previous) action.crossFadeFrom(previous, .19, false);
    }
    mixer.update(0);
    onTime(0);
  }
  return {
    clips, select,
    get active() { return Boolean(action); },
    get playing() { return Boolean(action && !action.paused); },
    pause(value) {
      if (!action) return;
      endBlend();
      action.paused = value;
      mixer.update(0);
    },
    rate(value) { rate = value; },
    seek(value) {
      if (!action) return;
      endBlend();
      action.paused = true;
      action.time = THREE.MathUtils.clamp(value, 0, action.getClip().duration);
      mixer.update(0);
      onTime(action.time);
    },
    advance(dt) {
      mixer.update(dt * rate);
      if (previous && mixer.time >= until) endBlend();
      onTime(action.time);
    },
    showRig(value) { rig.overlay.visible = value; },
    prepare(body, wireframe) {
      model.updateMatrixWorld(true);
      rig.update();
      shadows.group.visible = body && !wireframe;
      shadows.update();
    },
    dispose() {
      mixer.stopAllAction();
      mixer.uncacheRoot(model);
      rig.dispose();
      shadows.dispose();
    }
  };
}
