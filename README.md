# Second Pass

Hold My Keyboard takes a project someone shared online, rebuilds it independently, and puts both versions in the same viewer. Each study keeps the reference, the experiment, and the steps to reproduce it together.

## 001 · The Captain

The starting point is the left portrait on the [Nomos Asteron character board](demos/captain/assets/board.png) from [the original r/aigamedev post](https://www.reddit.com/r/aigamedev/comments/1yw1yz4/astra_image_generation_to_blender_am_i_doing_this/). How much of that image survives a camera move?

[Open the Blender scene](demos/captain/blender/scenes/captain.blend) · [Download the GLB](demos/captain/assets/captain.glb) · [Read the build notes](demos/captain/README.md)

Choose **The Captain** in the gallery to open the [detail page](http://127.0.0.1:5173/captain) at the fitted portrait angle. Drag to orbit, scroll or pinch to zoom, and choose **Full body** to see the entire uniform. The picture icon toggles the source projection. **Before / After** locks the camera and splits the original portrait and the live mesh. Drag the handle, or focus the slider and use the arrow keys. Click **After · Projected** to compare against the independently lit model.

The projection carries visible source detail onto the mesh near one angle. The profile, back, gloves, belt, trousers, and boots are reconstructed. 

Select **Walk**, **Salute**, **Attention**, **Idle**, or **Look around** to animate the 25-bone skeleton. The clip panel includes pause, scrubbing, speed and a joint overlay. **Rest** returns to the matched camera. **All demos** returns to the gallery.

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

## Add a demo

Create a folder under `demos/` with a unique lowercase slug. The [catalogue](web/src/lib/studies/catalogue.js) discovers `demos/*/content/study.json`, sorts by descending demo number, and generates a gallery card and a detail route at `/<slug>`. The older `/?demo=<slug>` links still open the same page.

- Keep the title, summary, category, stable number, tool names, cover filename and optional reference and workflow in `content/study.json`. See [the Captain entry](demos/captain/content/study.json).
- Put public files directly in the demo’s `assets/` directory. The build publishes them to `studies/<slug>/`. Only filenames made of letters, numbers, underscores, periods and hyphens are supported. Store source files and editable project files outside that directory.
- Organize implementation by its actual tools and responsibilities inside the demo. The Captain uses [blender/](demos/captain/blender/). Other demos can use their own structure.
- The shared gallery and navigation live in `web/src/lib/gallery` and `web/src/routes`. Reusable interactive viewers belong in `web/src/lib/experiences/<type>/Viewer.svelte`. An optional sibling `Details.svelte` displays viewer-specific data. The gallery page loads cover images only.

Here is a minimal standalone HTML demo entry for a future study. It uses the same card, opens a sandboxed inline page with script execution, and needs no model or Blender tooling.

```json
{
  "number": 2,
  "title": "Colour mixing",
  "category": "Graphics",
  "summary": "Mix two pigments and inspect the resulting gradient.",
  "cover": "cover.webp",
  "tools": ["Canvas"],
  "experience": { "type": "embed", "file": "index.html" }
}
```

For an image study, omit `experience` and the detail page displays the cover. For a character comparison, use `type: "model"`, include a reference board and square crop, and provide a GLB in metres and the matching camera JSON. Rebuild the site after adding or changing an entry.
