import * as THREE from 'three';

function boneGuide(model) {
  // Bone ends are stored in Blender rest coordinates. Transform both ends
  // from each bone's own local frame, independent of its parent links.
  const links = [];
  model.updateMatrixWorld(true);
  model.traverse(bone => {
    if (!bone.isBone) return;
    const { tailCm, role } = bone.userData;
    if (tailCm) {
      links.push({ bone, tail: bone.worldToLocal(new THREE.Vector3(...tailCm)), role });
    } else {
      for (const child of bone.children) {
        if (child.isBone) links.push({ bone, tail: child.position.clone(), role: 'body' });
      }
    }
  });
  const overlay = new THREE.Group();
  const geometry = new THREE.BufferGeometry();
  const coords = new THREE.BufferAttribute(new Float32Array(links.length*6), 3);
  const colors = [];
  for (const {role} of links) {
    const tint = new THREE.Color(role === 'curl' ? 0x68e3da : role === 'corrective' ? 0xe0aaff : 0xffc07e);
    colors.push(...tint.toArray(), ...tint.toArray());
  }
  geometry.setAttribute('position', coords);
  geometry.setAttribute('color', new THREE.Float32BufferAttribute(colors,3));
  const style = { depthTest:false, depthWrite:false, transparent:true, allowOverride:false, vertexColors:true };
  const lines = new THREE.LineSegments(geometry, new THREE.LineBasicMaterial(style));
  const dots = new THREE.Points(geometry, new THREE.PointsMaterial({ ...style, size:7, sizeAttenuation:false }));
  lines.frustumCulled = dots.frustumCulled = false;
  lines.renderOrder = 10;
  dots.renderOrder = 11;
  overlay.add(lines, dots);
  overlay.visible = false;
  const p = new THREE.Vector3();
  return {
    overlay,
    update() {
      if (!overlay.visible) return;
      links.forEach(({bone, tail}, i) => {
        p.setFromMatrixPosition(bone.matrixWorld);
        coords.setXYZ(i*2, p.x,p.y,p.z);
        p.copy(tail).applyMatrix4(bone.matrixWorld);
        coords.setXYZ(i*2+1, p.x,p.y,p.z);
      });
      coords.needsUpdate = true;
    },
    dispose() {
      geometry.dispose();
      lines.material.dispose();
      dots.material.dispose();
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
    get name() { return action?.getClip().name; },
    get time() { return action?.time ?? 0; },
    get speed() { return rate; },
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
