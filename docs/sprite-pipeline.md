# Sprite Pipeline

`frontend/scripts/process_sprites.py` converts the raw JPG assets in
`frontend/art-source/` into clean transparent WebP files in
`frontend/public/sprites/` and writes a manifest consumed by the React
animation components.

---

## First-time setup

Python 3.10–3.12 is required.  
Run every command from the **`frontend/`** directory.

```powershell
# 1. Create a virtual environment
python -m venv .venv

# 2. Activate it
# PowerShell:
.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

# 3. Install dependencies
pip install pillow numpy rembg onnxruntime

# 4. Run the pipeline
python scripts/process_sprites.py
```

> **Internet required on the first run.**  
> rembg will download the `isnet-general-use` model (~170 MB) automatically
> and cache it in `~/.u2net/`.  Subsequent runs are offline.

---

## Outputs

| Path | Description |
|---|---|
| `public/sprites/<name>.webp` | Processed sprite sheets and static assets |
| `public/sprites/preview.html` | Visual QA page — open in a browser |
| `src/animations/sprites.manifest.json` | Consumed by React animation helpers |

---

## Flags

| Flag | Effect |
|---|---|
| _(none)_ | Default: defringe enabled |
| `--no-defringe` | Skip the alpha-choke + halo-clamp post-process step |

---

## Inspecting results

Open `frontend/public/sprites/preview.html` directly in a browser
(no dev server needed — the WebP files sit next to it).

Each asset is shown on three backgrounds:

- **Cream** — the app's default page background.
- **Cerulean tint** — a card/surface colour.
- **Dark brown** — the darkest UI surface; exposes any remaining light halos.

Use the **Step** and **Play** buttons to step through animation frames
and check for jumping (which would indicate incorrect bounding-box alignment).

---

## Tuning crop boxes for `moduleIllustration`

The six icon crop boxes in the `ASSETS` config (near the top of the script)
are defined in the coordinate space of a **1408×768** reference image.
If your actual `moduleIllustration.jpg` is a different size, the script scales
the boxes automatically.

After the first run, open `preview.html` and check each `icon-*` asset.
If a label is still visible or the icon is clipped, edit the corresponding
tuple in `crop_boxes` and re-run. The coordinates are `(x0, y0, x1, y1)`
in source pixels.

---

## If rembg results are rough

The pipeline tries `isnet-general-use` first and falls back to `u2net`.
You can try other models by editing the `REMBG_MODELS` list at the top
of the script:

```python
REMBG_MODELS = ["isnet-general-use", "u2net"]
```

Available models (all downloadable automatically by rembg):

| Model | Best for |
|---|---|
| `isnet-general-use` | Illustrations and cartoons — **recommended** |
| `u2net` | General purpose |
| `u2net_human_seg` | Human figures |
| `silueta` | Faster, lower quality |
| `sam` | Needs an extra `pip install segment-anything` |

If no model gives a clean result, the most reliable fix is to **regenerate
the source art on a solid, flat, single-colour background** (e.g. pure green
`#00ff00` or bright magenta `#ff00ff`). rembg handles flat colours with near-
perfect accuracy, and you can optionally post-process with a simple
colour-distance threshold instead of a neural model.

---

## Re-running after art changes

Just re-run step 4:

```powershell
python scripts/process_sprites.py
```

The script overwrites all outputs. The rembg model is already cached, so
no internet is needed.

To regenerate a single asset without changing the script, temporarily
comment out all other entries in the `ASSETS` list and re-run.

---

## Adding a new asset

1. Drop the JPG into `frontend/art-source/`.
2. Add an entry to the `ASSETS` list in `process_sprites.py`
   (follow the existing `sheet` or `static_grid` pattern).
3. Re-run the pipeline.
4. The new entry appears in `sprites.manifest.json` automatically.
