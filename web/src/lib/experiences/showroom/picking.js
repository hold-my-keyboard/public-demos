import { MeshBasicMaterial, NearestFilter, WebGLRenderTarget } from 'three';

// Finds the part under the pointer by drawing one pixel with a flat colour per
// joint. That stays exact and cheap where ray casting a million triangles is not.
export function createPicker(renderer, root, actions) {
  const target = new WebGLRenderTarget(1, 1, { minFilter: NearestFilter, magFilter: NearestFilter });
  const pixel = new Uint8Array(4);
  const names = [''];
  const flats = new Map();
  const parts = [];

  function flat(index) {
    if (!flats.has(index)) {
      const material = new MeshBasicMaterial({ toneMapped: false });
      material.color.r = (index & 15) / 15;
      material.color.g = (index >> 4) / 15;
      material.color.b = 0;
      flats.set(index, material);
    }
    return flats.get(index);
  }

  root.traverse(mesh => {
    if (!mesh.isMesh || mesh.isInstancedMesh) return;
    let owner = mesh.parent;
    while (owner && !actions[owner.userData.id]) owner = owner.parent;
    const action = owner ? actions[owner.userData.id] : '';
    // The fixed panes are looked through, so whatever lies behind them can be reached.
    if (!action && mesh.material.name.startsWith('Glass')) return;
    if (!names.includes(action)) names.push(action);
    parts.push({ mesh, material: flat(names.indexOf(action)) });
  });

  let busy = false;
  return {
    async at(camera, x, y, width, height) {
      if (busy) return undefined;
      busy = true;
      const shown = parts.map(({ mesh }) => mesh.material);
      const panes = [];
      root.traverse(mesh => {
        if (mesh.isMesh && mesh.visible && !parts.some(part => part.mesh === mesh)) panes.push(mesh);
      });
      for (const part of parts) part.mesh.material = part.material;
      for (const mesh of panes) mesh.visible = false;
      const automatic = renderer.shadowMap.autoUpdate;
      renderer.shadowMap.autoUpdate = false;
      camera.setViewOffset(width, height, Math.floor(x), Math.floor(y), 1, 1);
      renderer.setRenderTarget(target);
      renderer.setClearColor(0x000000, 0);
      renderer.clear();
      renderer.render(root, camera);
      renderer.setRenderTarget(null);
      camera.clearViewOffset();
      renderer.shadowMap.autoUpdate = automatic;
      parts.forEach((part, i) => { part.mesh.material = shown[i]; });
      for (const mesh of panes) mesh.visible = true;
      try {
        await renderer.readRenderTargetPixelsAsync(target, 0, 0, 1, 1, pixel);
      } finally {
        busy = false;
      }
      const index = Math.round(pixel[0] / 17) + (Math.round(pixel[1] / 17) << 4);
      return names[index] ?? '';
    },
    dispose() {
      target.dispose();
      for (const material of flats.values()) material.dispose();
    }
  };
}
