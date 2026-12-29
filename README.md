# Second Pass

Hold My Keyboard takes a project someone shared online, rebuilds it independently, and puts both versions in the same viewer. Each study keeps the reference, the experiment, and the steps to reproduce it together.

## 001 · The Captain

The starting point is the left portrait on the [Nomos Asteron character board](web/static/studies/captain/board.png) from [the original r/aigamedev post](https://www.reddit.com/r/aigamedev/comments/1yw1yz4/astra_image_generation_to_blender_am_i_doing_this/). How much of that image survives a camera move?

[Open the Blender scene](studio/captain/scenes/captain.blend) · [Download the GLB](web/static/studies/captain/captain.glb) · [Read the build notes](studio/captain/README.md)

The website starts at the fitted portrait angle. Drag to orbit, scroll or pinch to zoom, and choose **Full body** to see the entire uniform. The picture icon toggles the source projection. **Before / After** locks the camera and splits the original portrait and the live mesh. Drag the handle, or focus the slider and use the arrow keys. Click **After · Projected** to compare against the independently lit model.

The projection carries visible source detail onto the mesh near one angle. The profile, back, gloves, belt, trousers, and boots are reconstructed. This is a static character study with no skeleton, animation, or game LODs.

## Run locally

Node.js 22.22 and npm 10 were used for the web build. The viewer requires WebGL 2 and includes a Blender render for browsers without it. Fonts, model, texture board and Draco decoder ship with the site.

```powershell
npm --prefix web ci
npm --prefix web run dev -- --host 127.0.0.1
```

Open [the local gallery](http://127.0.0.1:5173/). The static build and browser checks run from the repository root. The test uses Playwright Chromium. Set `CHROMIUM_PATH` to an installed Chromium executable or install the browser with `npm --prefix web exec -- playwright install chromium`.

```powershell
npm --prefix web run build
npm --prefix web test
```

## Serve on the home lab

```powershell
docker compose -f deploy/docker/compose.yaml up -d --build
```

The multi-stage image serves the prerendered site from unprivileged nginx. The default host binding is [127.0.0.1:8080](http://127.0.0.1:8080/). Override `SECOND_PASS_BIND` and `SECOND_PASS_PORT` when integrating with a different proxy network. A proxy on the same Docker network can reach `http://second-pass:8080` directly.

A dedicated hostname or a subpath behind a reverse proxy (such as `https://mannsion.me/public-demos/` with prefix stripping) both work out of the box. The UI automatically follows the viewer's OS light/dark theme with a header toggle to override. Blender and Python are only needed when authoring the character.

## Add a study

1. Keep the new pipeline under `studio/<slug>/`. Export the browser model in metres, the matching camera settings, a poster, and a reference board under `web/static/studies/<slug>/`.
2. Register the study in [the catalogue](web/src/lib/studies/catalogue.js), including its square source crop in board pixels. The first entry opens by default. Each entry has a shareable `/?demo=<slug>` link.
3. Check the camera fit, projection toggle, orbit, mobile layout and model statistics. The [viewer](web/src/lib/viewer/) shares these controls across studies.
