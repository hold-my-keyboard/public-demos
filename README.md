# Second Pass

Hold My Keyboard takes a project someone shared online, rebuilds it independently, and puts both versions in the same viewer. Each study keeps the reference, the experiment, and the steps to reproduce it together.

## 001 · The Captain

The starting point is the left portrait on the [Nomos Asteron character board](demos/captain/assets/board.png) from [the original r/aigamedev post](https://www.reddit.com/r/aigamedev/comments/1yw1yz4/astra_image_generation_to_blender_am_i_doing_this/). How much of that image survives a camera move?

[Open the Blender scene](demos/captain/blender/scenes/captain.blend) · [Download the GLB](demos/captain/assets/captain.glb) · [Read the build notes](demos/captain/README.md)

Choose **The Captain** in the gallery to open the [detail page](http://127.0.0.1:5173/captain) at the fitted portrait angle. Drag to orbit, scroll or pinch to zoom, and choose **Full body** to see the entire uniform. The shirt icon reveals the fitted body underneath. Use the sun icon to rotate the studio lights or adjust brightness. **Before / After** aligns the live mesh with the supplied portrait. The source image appears on the left, and the right uses the same shaded model as the orbit view.

Choose a facial expression and adjust its strength while paused or during a movement. The face, hands and feet belong to one continuous skinned mesh. The fitted base layer stays on when the outer uniform is hidden.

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

The static build writes prerendered files to `web/build/`, ready for any static host or subpath reverse proxy (with automatic OS light/dark theme support and a header theme toggle). Blender and Python are only needed when authoring a study.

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
