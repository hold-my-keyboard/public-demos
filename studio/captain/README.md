# The Captain · Build notes

u/not_so_french shared the [Nomos Asteron · Capitaine humaine · H1 board](../../web/static/studies/captain/board.png) in [Astra image generation to blender. Am I doing this right?](https://www.reddit.com/r/aigamedev/comments/1yw1yz4/astra_image_generation_to_blender_am_i_doing_this/) on r/aigamedev. The 512 × 512 portrait begins at (44, 143) in the 1664 × 832 image. The two Unity variants remain visible for context. Only the left portrait supplies pixels for the model.

## Rebuild from source

Blender 5.3.1 with the glTF exporter and its Draco library was used. Blender supplies Python and NumPy. Run this PowerShell command at the repository root to regenerate the checked-in scene, GLB, camera file and preview. Save separate copies of any manual edits first.

```powershell
blender --background --factory-startup --python-exit-code 1 --python studio/captain/pipeline/build.py -- --blend studio/captain/scenes/captain.blend --render web/static/studies/captain/portrait.webp
```

The [entry point](pipeline/build.py) resets the scene, collects each part in its own Blender collection and sets the portrait camera. Run it with `--face-only` or `--portrait` after the argument separator for a partial study. Partial builds write a model only when `--glb` is explicit. The full build defaults to the gallery GLB. A JSON file beside the model records the camera basis, target, frame size and scene-unit conversion.

## Reconstructing one view

- **Silhouette and expression.** [Sculpt](anatomy/sculpt.py) reads the HM08 control loops and edits them with smooth spatial falloffs in centimetres. The chin is near the origin, forward is negative Y and Z is up. The eye line, mouth corners, chin and visible ear constrain the camera. The shoulders turn farther than the face.
- **Skin.** [Projection](anatomy/projection.py) rasterizes the subdivided UV triangles with barycentric coordinates. Each covered texel samples the left portrait through the fitted camera. The hidden cheek borrows pigmentation from the near cheek. The bake suppresses background contamination and extends colour into UV gutters. [Eyes](anatomy/eyes.py) constructs separate domed irises, sclera and tapered lashes.
- **Hair.** [Guides](groom/guides.py) interpolate swept curves around the skull. A second family twists around the bun. [The groom](groom/__init__.py) adds 54 crown locks, 28 coiled locks, loose curls, baby hairs and flyaways. The 4,791 tapered mesh ribbons travel with the model. [The fibre maps](groom/fibres.py) add pigment variation and tangent-space relief. A fixed seed stabilizes the arrangement across builds.
- **Uniform.** [Tailoring](wardrobe/tailoring.py) lofts measured sections through the collar and coat. Rank stripes follow the placket. Epaulettes, sleeve cuffs, seams and stitching use separate surfaces. [Field kit](attire/) extends the design past the original crop to the belt, gloves, trousers, and boots.
- **Delivery.** The scene contains 20 meshes, three packed texture maps and a Cycles light rig. A temporary parent scales the glTF export from centimetres to metres. The viewer loads 845,428 triangles, with a total height of about 1.79 m including boots and bun. The GLB uses Draco compression and can be viewed without the reference board.

## What the comparison measures

The [Three.js material pass](../../web/src/lib/viewer/surface.js) transforms surface positions into the calibrated source camera. A depth texture rejects hidden surfaces. The original pixels supply most of the visible detail at the matched pose, including lighting cues. As the camera turns away, the projection fades out over roughly 16 degrees. Select **After · Relit** to see the same geometry using its baked materials and the viewer lights. The reference remains on the left.

Differences remain at the outer hair, jaw and shoulder contours. Fine strands can alias at low resolution. A single portrait cannot establish the back of the head or recover true skin reflectance, and the baked skin retains some of the original shading.

## Sources

The [MakeHuman HM08 base topology](https://github.com/makehumancommunity/makehuman/blob/master/makehuman/data/3dobjs/base.obj) is included [with its CC0 notice](anatomy/base.obj) and supplies the head and gloved hand templates. The original character board is a separate supplied reference. Its artwork and the source project are credited separately from the procedural rebuild.
