# The Captain · Build notes

u/not_so_french shared the [Nomos Asteron · Capitaine humaine · H1 board](assets/board.png) in [Astra image generation to blender. Am I doing this right?](https://www.reddit.com/r/aigamedev/comments/1yw1yz4/astra_image_generation_to_blender_am_i_doing_this/) on r/aigamedev. The 512 × 512 portrait begins at (44, 143) in the 1664 × 832 image. The two Unity variants remain visible for context. Only the left portrait supplies pixels for the model.

## Rebuild from source

This is a repeatable build for this character. The landmark positions, garment measurements and fabric sample locations were chosen for this board. A different portrait needs its own measurements.

Blender 5.3.1 with the glTF exporter and its Draco library was used. Blender supplies Python and NumPy. Run this PowerShell command at the repository root to regenerate the checked-in scene, GLB, camera file and preview. Save separate copies of any manual edits first.

```powershell
blender --background --factory-startup --python-exit-code 1 --python demos/captain/blender/pipeline/build.py -- --blend demos/captain/blender/scenes/captain.blend --render demos/captain/assets/portrait.webp
```

The [entry point](blender/pipeline/build.py) resets the scene, collects each part in its own Blender collection and sets the portrait camera. Run it with `--face-only` or `--portrait` after the argument separator for a partial study. Partial builds write a model only when `--glb` is explicit. The full build defaults to the gallery GLB. A JSON file beside the model records the camera basis, target, frame size and scene-unit conversion.

| Output | What to inspect |
| --- | --- |
| [Blender scene](blender/scenes/captain.blend) | Editable geometry, packed textures, shape keys and five actions. The scene opens on the full-body walk. |
| [GLB](assets/captain.glb) | Skinned geometry, materials, facial morph targets and skeletal clips for a Draco-capable viewer. |
| [Camera settings](assets/captain.json) | The orthographic portrait framing and conversion from centimetres to metres. |
| [Preview](assets/portrait.webp) | The Cycles still used on the gallery card and during loading. |

Run `npm --prefix web run build` followed by `npm --prefix web test` from the repository root. The [test instructions](../../README.md#run-locally) cover browser setup. The tests check the exported textures, facial targets, joint tracks and loop endpoints, then exercise the viewer. To judge likeness, drag the comparison slider, orbit to both profiles and play **Look around** under different light directions.

## Reconstructing one view

- **Silhouette and expression.** [Sculpt](blender/anatomy/sculpt.py) reads the HM08 control loops and edits them with smooth spatial falloffs in centimetres. [Registration](blender/anatomy/registration.py) measures the projected residuals of nose, lip, jaw and cheek landmarks, solves for minimum-length corrections with the camera basis, and distributes those corrections through the mesh with regularized radial basis functions. The chin is near the origin, forward is negative Y and Z is up. The eye line, mouth corners, chin and visible ear constrain the camera. The shoulders turn farther than the face.
- **Skin.** [Projection](blender/anatomy/projection.py) rasterizes the subdivided UV triangles with barycentric coordinates. Each covered texel samples the left portrait through the fitted camera. [Profile shading](blender/anatomy/complexion.py) continues the reference cheek’s pigmentation, pores and freckles across the temples, around both jawlines and onto the nape. The visible ear supplies the pigment landmarks for both [ear sculpts](blender/anatomy/ears.py). The hidden side is reconstructed from the anatomy and the visible side. [Fine relief](blender/anatomy/relief.py) supplies the tangent normal map for the scar, brow, lids, lips and ear contours. The bake suppresses background contamination and extends colour into UV gutters. [Eyes](blender/anatomy/eyes.py) constructs separate domed irises, sclera and tapered lashes.
- **Hair.** [Guides](blender/groom/guides.py) interpolate swept curves around the skull. A second family twists around the bun. [The groom](blender/groom/__init__.py) adds 54 crown locks, 28 coiled locks, eight separate sweeps and bun rolls, loose curls, baby hairs and flyaways. The 2,587 tapered mesh ribbons travel with the model. [The fibre maps](blender/groom/fibres.py) add pigment variation and tangent-space relief. A fixed seed stabilizes the arrangement across builds.
- **Uniform.** [Tailoring](blender/wardrobe/tailoring.py) lofts measured sections through the collar and coat. Rank stripes follow the placket. [Twill](blender/wardrobe/textile.py) supplies diagonal yarn normals aligned with each fabric panel, and a folded facing joins the inner collar to the neckline. Epaulettes, sleeve cuffs, seams and stitching use separate surfaces. [Field kit](blender/attire/) extends the design past the original crop to the belt, gloves, trousers, and boots.
- **Delivery.** The scene contains 23 meshes, seven packed texture maps and a Cycles light rig. A temporary parent scales the glTF export from centimetres to metres. The viewer loads 717,300 triangles, with a total height of about 1.79 m including boots and bun. The GLB uses Draco compression and can be viewed without the reference board.

## Measuring fabric

[Fabric analysis](blender/wardrobe/fabric.py) samples five 24 × 24 pixel squares from the coat and sleeves. A quadratic least-squares fit removes slow changes in illumination. A windowed Fourier transform measures the remaining texture power by direction and frequency. The generator interpolates this spectrum at the physical scale of an 8.4 cm tile and synthesizes fresh phase information with a fixed seed. That gives the navy and linen their own repeatable dye variation, independently of the directional weave normals. Yarn below the resolution of the supplied image is procedural.

[Contact shading](blender/wardrobe/occlusion.py) traces twenty short rays per sampled vertex, limiting their reach to 2.15 cm. This darkens recesses at seams and around the rank insignia. Larger shadows are recalculated under the studio lights when the model moves.

## Rig and motion

Open [the Blender scene](blender/scenes/captain.blend) and press Space to preview the walk. The active camera is **Walk**. The **Portrait** camera retains the reference framing. Select **Officer** and switch actions in the Dope Sheet’s Action Editor. Blender keeps the walk’s timeline range when switching actions. Set the timeline end to the final frame listed below for the selected action. Each clip has one extra endpoint matching its first frame for glTF interpolation.

| Action | Frames at 30 fps | Movement |
| --- | --- | --- |
| Walk | 1–34 | 1.30 m stride in place, alternating foot contact and arm swing |
| Salute | 1–90 | Lift, right hand to temple, hold, nod and return |
| Attention | 1–108 | Weight transfer, step in with each boot and release |
| Idle | 1–120 | Breathing, shoulder movement and head adjustment |
| Look around | 1–156 | Scan to either side with delayed torso rotation |

The [skeleton](blender/rigging/skeleton.py) binds the meshes to 25 bones. [Anatomical weight fields](blender/rigging/weights.py) distribute each vertex over at most four bones. The viewer transforms each bone’s saved tail through its pose, including disconnected chains. Orange shows skeletal joints, teal follows the temple curl and lavender identifies elbow guides. The rigid shoulder plates follow the clavicles. Intermediate elbow joints preserve the bend of the sleeves.

The [walk](blender/motion/gait.py) computes support from the boot sole and uses the same [two-segment solver](blender/motion/kinematics.py) as the [salute](blender/motion/drill.py). Edit stride length in `gait.py` and gesture timing in `drill.py`. The [boot generator](blender/attire/boots.py) derives the contact profile from its heel and sole with `contact_profile()`. [Secondary motion](blender/motion/secondary.py) samples acceleration at the temple and drives two spring-damped curl joints. [Action baking](blender/motion/actions.py) converts the results to local quaternion keys. The downloadable [GLB](assets/captain.glb) includes all five clips.

The walk stays centered for viewing. For forward travel in another scene, move the character 1.30 m per cycle along its heading. The hands use grouped finger joints. Cloth follows the bones and has tailored folds. The physics simulation is limited to the two guides driving the loose curl.

## Body and expressions

[Body fitting](blender/anatomy/body.py) uses the complete HM08 surface. The arms are lowered from the source stance, the legs aligned with the knees and boot lasts, and the torso fitted under the jacket. A material boundary follows the base-layer neckline without disconnecting the mesh. The shirt button hides the separate outer garments. The GLB splits the surface into primitives for skin and fabric with matching positions and joint weights at the neckline.

[Expression shapes](blender/anatomy/performance.py) control mouth corners, cheeks, chin, brows, eyelids and gaze. Choose Smile, Frown, Angry, Surprise, Smirk, Concern or Focus in the viewer. Each is independent of the active skeletal clip. [The face controller](../../web/src/lib/experiences/model/face.js) eases between shapes and times blinks and glances. In Blender select the anatomy mesh and adjust Shape Keys in Object Data Properties. Blink, Squint and Wide are shared with the lashes. Brows and eyes carry corresponding shape keys on separate meshes.

## What the comparison measures

The comparison locks the camera and draws the supplied image on the left of the slider. The live half renders the actual GLB under the same studio lights used in motion. [Surface shading](../../web/src/lib/experiences/model/surface.js) uses rest coordinates for fine detail so the weave follows deformation. The reference board is never sampled by a WebGL shader.

Differences remain at the outer hair, jaw and shoulder contours. Fine strands can alias at low resolution. A single portrait cannot establish the back of the head or recover true skin reflectance, and the baked skin retains some of the original shading.

## Sources

The [MakeHuman HM08 base topology](https://github.com/makehumancommunity/makehuman/blob/master/makehuman/data/3dobjs/base.obj) is included [with its CC0 notice](blender/anatomy/base.obj) and supplies the connected body and gloved hand templates. The original character board is a separate supplied reference. Its artwork and the source project are credited separately from the procedural rebuild.
