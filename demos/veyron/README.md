# Bugatti Veyron 16.4

A 2005 Veyron built entirely by Python running in headless Blender. No scan, no downloaded model and no hand sculpting. The script draws the body, cabin, engine and running gear, rigs every moving part, bakes the shading and writes the file the website loads.

It took 2 hours 19 minutes from first request to finished demo, in one continuous run on 31 December 2026. That covers the research, the model, this website demo, the image reviews and the tests. Regenerating the car from the finished scripts takes about two minutes.

[Python source](blender/) · [Blender scene](blender/scenes/veyron.blend) · [GLB](assets/veyron.glb)

This is an independent study. It is not affiliated with or endorsed by Bugatti, and the names and badges belong to their owners.

## Rebuild it

Blender 5.3 with its bundled Python and NumPy is all it needs. From the repository root:

```bash
blender --background --factory-startup --python-exit-code 1 --python demos/veyron/blender/pipeline/build.py -- --all
```

A full run writes everything below. It took about two minutes on a 32-thread workstation with an RTX 4090 and a 3090 Ti. Without a supported graphics card the render falls back to the processor.

| Output | What it is |
|---|---|
| `assets/veyron.glb` | The rigged car, Draco compressed |
| `assets/cover.webp` | Cycles render for the gallery card |
| `assets/poster.webp` | Cycles render shown while the model loads |
| `assets/shadow.png` | Baked contact shadow under the car |
| `assets/airflow.json` | Flow lines draped over the finished body |
| `blender/scenes/veyron.blend` | The same car with lights and cameras, for opening in Blender |

Ask for one file with `--glb`, `--poster`, `--cover`, `--shadow`, `--airflow` or `--blend` and a path. `--views <folder>` renders the review cameras, and `--only "front left" cockpit` limits them.

## How the source is organised

| Folder | Responsibility |
|---|---|
| [kernel/](blender/kernel/) | Curves, meshes, trimming, rolled edges, lathes, sweeps and the bridge to Blender |
| [shape/](blender/shape/) | Measured feature curves, the surface solver and the cuts that divide the skin into panels |
| [parts/](blender/parts/) | One module per area: bodywork, nose, tail, glass, doors, cabin, engine, luggage bay, wheels, chassis |
| [look/](blender/look/) | Paint, metal, leather and carbon, their procedural textures, occlusion and studio lighting |
| [rig/](blender/rig/) | Joints, assemblies for the exploded view and the showreel clip |
| [pipeline/](blender/pipeline/) | Command line, triangle reduction, GLB export, airflow |

## Decisions worth knowing

**One skin, then cuts.** Modelling panels separately makes reflections jump at every seam. Here the whole half body is a single surface, solved so that it passes through the measured curves with as little bending as possible. Bonnet, doors, roof and lamps are then trimmed out of it along their shut lines, 3.6 mm apart, with a rolled edge on each side.

**Measured first.** A public four-view drawing gives the proportions at 4.7 mm per pixel. Thin lines still have thickness and the drawing has its own errors, so readings are settled at the published 4462 × 1998 × 1204 mm before anything is built from them. Arch lips, the grille ring and the intakes stand proud of that skin, so a last smooth squeeze over the outermost surfaces brings the finished car to exactly that size.

**Windows that really wind down.** Curved glass can only drop into a door if it slides along its own curvature. Each side window is a slice of a cylinder and turns about that cylinder’s axis, 27 degrees from shut to open.

**Two shading passes.** Rays from every vertex measure how much of its surroundings it can see, once with the car shut and once with everything open. The brighter result is kept. Judging the open car alone put a dark band down each door, where it swings in beside the front wing.

**Details kept, triangles dropped.** Flat and hidden areas are thinned hardest. Normals come from the full-density model, so reflections stay smooth on the lighter mesh.

## What moves

| Joint | Motion |
|---|---|
| Doors | 58° on a slightly leaning hinge |
| Side windows | 27° around the glass cylinder |
| Bonnet, engine cover | 47° and 46°. The cover’s gas struts telescope as it lifts |
| Rear wing | Rises 262 mm, tilts to 55° |
| Rear spoiler flap | 58° |
| Filler caps, glovebox | 105° and 52° |
| Steering wheel, front hubs, wheels | Linked, with the front wheels turning up to 24° |
| Gear lever, start and hazard buttons, four needles | Follow the engine and driving mode |

Each joint is a node in the GLB with its `kind`, `axis` and `travel` in `extras`, so any engine can drive it. Strut ends have the kind `aim` and name the node they keep pointing at. The included `Showreel` clip opens everything in turn for viewers without code.

## Where the numbers come from

- Dimensions: [Wikipedia](https://en.wikipedia.org/wiki/Bugatti_Veyron)
- Power, torque, top speed, brakes and the air brake: [Bugatti Newsroom](https://newsroom.bugatti.com/press-releases/the-engineering-genius-behind-the-bugatti-veyron) and [Bugatti’s technology page](https://www.bugatti.com/en/classic-icons/bugatti-veyron-technology)
- Wing angles: [Jalopnik](https://www.jalopnik.com/2080146/bugatti-veyron-goofy-wings/)
- Ride heights at rest and at top speed: [WhichCar](https://www.whichcar.com.au/features/bugatti-veyron-secrets-revealed)
- Proportions: a [four-view drawing](https://getoutlines.com/blueprints/543) and photographs on [Wikimedia Commons](https://commons.wikimedia.org/wiki/Category:Bugatti_Veyron)

The 90 mm ride height in Handling is an estimate between the two sourced settings. Interior and engine bay parts are placed by eye from photographs, not from drawings. The airflow lines follow the shape of the body for illustration. They are not a fluid simulation.
