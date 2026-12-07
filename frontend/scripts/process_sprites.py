"""
process_sprites.py
==================
Converts raw JPG assets from frontend/art-source/ into clean transparent
WebP sprite sheets and static images in frontend/public/sprites/.

Writes:
  - frontend/public/sprites/<name>.webp
  - frontend/public/sprites/preview.html
  - frontend/src/animations/sprites.manifest.json

Run from the frontend/ directory:
  python scripts/process_sprites.py [--no-defringe]

First run downloads the rembg model (~170 MB) and needs internet access.
See docs/sprite-pipeline.md for full instructions.
"""

from __future__ import annotations

import argparse
import json
import sys
import textwrap
import time
from pathlib import Path

# ---------------------------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------------------------

ART_SOURCE = Path(__file__).parent.parent / "art-source"
OUT_DIR    = Path(__file__).parent.parent / "public" / "sprites"
MANIFEST   = Path(__file__).parent.parent / "src" / "animations" / "sprites.manifest.json"

# rembg model preference: try isnet-general-use first, fall back to u2net
REMBG_MODELS = ["isnet-general-use", "u2net"]

CELL_INSET = 6          # px inset to strip sheet separator lines
FRAME_PAD  = 8          # px union-bbox padding for sheets
MAX_DIM    = 512        # max px for static grid cells / avatars / icons
MAP_MAX_W  = 1600       # max width for map assets
MAP_TRIM_PAD = 16       # px padding around trimmed map bounding box

WEBP_QUALITY       = 90
WEBP_ALPHA_QUALITY = 100

MODULE_REF_W = 1408
MODULE_REF_H = 768

# ---------------------------------------------------------------------------
# ASSET DEFINITIONS
# ---------------------------------------------------------------------------

ASSETS = [
    # ---- Animated sheets ---------------------------------------------------
    {
        "kind": "sheet", "file": "capitalUnlocked.jpg",
        "name": "capital-chest", "cols": 3, "rows": 3, "frames": 9,
    },
    {
        "kind": "sheet", "file": "lvlProgressionDebutant.jpg",
        "name": "badge-debutant", "cols": 3, "rows": 3, "frames": 9,
    },
    {
        "kind": "sheet", "file": "lvlProgressionIntermediaire.jpg",
        "name": "badge-intermediaire", "cols": 3, "rows": 3, "frames": 9,
    },
    {
        "kind": "sheet", "file": "lvlProgressionExpert.jpg",
        "name": "badge-expert", "cols": 3, "rows": 3, "frames": 9,
    },
    {
        "kind": "sheet", "file": "StreakAnimation.jpg",
        "name": "streak", "cols": 4, "rows": 2, "frames": 8,
    },
    {
        "kind": "sheet", "file": "AiPredictionAnimation.jpg",
        "name": "ai-brain", "cols": 4, "rows": 2, "frames": 8,
    },
    {
        "kind": "sheet", "file": "MarketPulse.jpg",
        "name": "chart-build", "cols": 4, "rows": 2, "frames": 8,
    },
    # ---- Static grids ------------------------------------------------------
    {
        "kind": "static_grid", "file": "profileAvatar.jpg",
        "cols": 2, "rows": 2,
        "cells": ["avatar-bull", "avatar-bear", "avatar-analyst", "avatar-ai"],
    },
    {
        "kind": "static_grid", "file": "moduleIllustration.jpg",
        "cols": 3, "rows": 2,
        "cells": [
            "icon-market", "icon-ai", "icon-risk",
            "icon-stress", "icon-insurance", "icon-portfolio",
        ],
        "crop_boxes": [
            ( 90,  40,  420, 340),
            (565,  55,  855, 335),
            (1050,  40, 1285, 340),
            ( 95, 420,  405, 705),
            (580, 405,  820, 690),
            (1000, 425, 1330, 705),
        ],
    },
    # ---- Maps (single-scene statics, no grid, no square padding) -----------
    {
        "kind": "map",
        "file": "mapQuestDebutantToIntermediaire.jpg",
        "name": "map-debutant",
    },
    {
        "kind": "map",
        "file": "mapQuestintermediaireToExpert.jpg",
        "name": "map-intermediaire",
    },
]


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _import_pil():
    try:
        from PIL import Image, ImageFilter
        return Image, ImageFilter
    except ImportError:
        sys.exit("Pillow not found. Run: pip install pillow numpy rembg onnxruntime")


def _import_numpy():
    try:
        import numpy as np
        return np
    except ImportError:
        sys.exit("numpy not found. Run: pip install pillow numpy rembg onnxruntime")


def _make_rembg_session():
    """Create a reused rembg session, trying preferred models in order."""
    try:
        from rembg import new_session
    except ImportError:
        sys.exit("rembg not found. Run: pip install rembg onnxruntime")

    for model in REMBG_MODELS:
        try:
            print(f"  Loading rembg model '{model}' …")
            session = new_session(model)
            print(f"  Model '{model}' ready.")
            return session
        except Exception as exc:  # noqa: BLE001
            print(f"  Warning: could not load '{model}': {exc}")

    sys.exit("No rembg model could be loaded. Check your onnxruntime installation.")


def remove_bg(img, session):
    from rembg import remove as rembg_remove
    return rembg_remove(img, session=session)


def defringe(img_rgba, np):
    """
    Reduce checkerboard halos:
      1. Erode alpha by 1 px.
      2. Zero semi-transparent near-white/near-grey pixels.
    Soft scene shadows are intentionally preserved: they are dark, not light/grey.
    """
    from PIL import Image, ImageFilter

    arr = np.array(img_rgba, dtype=np.uint8).copy()

    alpha_img = Image.fromarray(arr[:, :, 3], mode="L")
    eroded    = alpha_img.filter(ImageFilter.MinFilter(3))
    arr[:, :, 3] = np.clip(np.array(eroded, dtype=np.float32), 0, 255).astype(np.uint8)

    r, g, b, a = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2], arr[:, :, 3]
    semi  = (a > 0) & (a < 220)
    grey  = (np.abs(r.astype(int) - g.astype(int)) < 25) & \
            (np.abs(g.astype(int) - b.astype(int)) < 25)
    light = (r.astype(int) + g.astype(int) + b.astype(int)) > 420
    arr[semi & grey & light, 3] = 0

    return Image.fromarray(arr, mode="RGBA")


def union_bbox(frames_rgba, np):
    if not frames_rgba:
        raise ValueError("No frames provided to union_bbox")
    W, H = frames_rgba[0].size
    min_x, min_y = W, H
    max_x, max_y = 0, 0
    for img in frames_rgba:
        a = np.array(img)[:, :, 3]
        ys, xs = np.where(a > 10)
        if len(xs) == 0:
            continue
        min_x = min(min_x, int(xs.min()))
        min_y = min(min_y, int(ys.min()))
        max_x = max(max_x, int(xs.max()))
        max_y = max(max_y, int(ys.max()))
    if max_x <= min_x or max_y <= min_y:
        return (0, 0, W, H)
    x0 = max(0,     min_x - FRAME_PAD)
    y0 = max(0,     min_y - FRAME_PAD)
    x1 = min(W - 1, max_x + FRAME_PAD)
    y1 = min(H - 1, max_y + FRAME_PAD)
    return (x0, y0, x1 + 1, y1 + 1)


def downscale_to_max(img, max_px: int):
    w, h = img.size
    if max(w, h) <= max_px:
        return img
    scale = max_px / max(w, h)
    return img.resize((max(1, round(w * scale)), max(1, round(h * scale))), resample=1)


def downscale_to_max_width(img, max_w: int):
    """Downscale so width ≤ max_w; return unchanged if already smaller."""
    w, h = img.size
    if w <= max_w:
        return img
    scale = max_w / w
    return img.resize((max_w, max(1, round(h * scale))), resample=1)


def pad_to_square(img):
    from PIL import Image
    w, h = img.size
    s = max(w, h)
    if w == h:
        return img
    out = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    out.paste(img, ((s - w) // 2, (s - h) // 2))
    return out


def scale_boxes(boxes, actual_w, actual_h):
    sx = actual_w / MODULE_REF_W
    sy = actual_h / MODULE_REF_H
    return [
        (round(x0 * sx), round(y0 * sy), round(x1 * sx), round(y1 * sy))
        for x0, y0, x1, y1 in boxes
    ]


def save_webp(img, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(str(path), format="WEBP",
             quality=WEBP_QUALITY, alpha_quality=WEBP_ALPHA_QUALITY,
             method=6)


# ---------------------------------------------------------------------------
# SHEET PROCESSING
# ---------------------------------------------------------------------------

def process_sheet(cfg, session, do_defringe, np, Image, ImageFilter):
    src    = ART_SOURCE / cfg["file"]
    name   = cfg["name"]
    cols   = cfg["cols"]
    rows   = cfg["rows"]
    frames = cfg.get("frames", cols * rows)

    print(f"\n[sheet] {cfg['file']} -> {name}  ({cols}x{rows}, {frames} frames)")

    img = Image.open(src).convert("RGB")
    W, H = img.size
    cw, ch = W // cols, H // rows
    print(f"  Source: {W}x{H}, raw cell: {cw}x{ch}")

    raw_cells = []
    for idx in range(frames):
        col, row = idx % cols, idx // cols
        x0 = col * cw + CELL_INSET
        y0 = row * ch + CELL_INSET
        raw_cells.append(img.crop((x0, y0, x0 + cw - 2*CELL_INSET, y0 + ch - 2*CELL_INSET)))

    print("  Removing backgrounds …")
    t0 = time.time()
    nobg_cells = []
    for i, cell in enumerate(raw_cells):
        nobg_cells.append(remove_bg(cell, session))
        print(f"    frame {i+1}/{frames}  ({time.time()-t0:.1f}s)", end="\r")
    print()

    if do_defringe:
        print("  Defringing …")
        nobg_cells = [defringe(c, np) for c in nobg_cells]

    bbox = union_bbox(nobg_cells, np)
    bw, bh = bbox[2] - bbox[0], bbox[3] - bbox[1]
    print(f"  Union bbox: {bbox}  ({bw}x{bh})")
    cropped = [c.crop(bbox) for c in nobg_cells]

    sample = downscale_to_max(cropped[0], MAX_DIM)
    out_cw, out_ch = sample.size
    if abs(out_cw / bw - 1.0) > 0.001:
        scaled = [c.resize((out_cw, out_ch), resample=1) for c in cropped]
    else:
        scaled = cropped

    sheet = Image.new("RGBA", (out_cw * cols, out_ch * rows), (0, 0, 0, 0))
    for idx, cell in enumerate(scaled):
        sheet.paste(cell, ((idx % cols) * out_cw, (idx // cols) * out_ch))

    out_path = OUT_DIR / f"{name}.webp"
    save_webp(sheet, out_path)
    print(f"  Saved {out_path.name}  ({out_cw*cols}x{out_ch*rows})")

    return {
        "type": "sheet", "src": f"/sprites/{name}.webp",
        "cols": cols, "rows": rows, "frames": frames,
        "cellW": out_cw, "cellH": out_ch,
    }


# ---------------------------------------------------------------------------
# STATIC GRID PROCESSING
# ---------------------------------------------------------------------------

def process_static_grid(cfg, session, do_defringe, np, Image, ImageFilter):
    src   = ART_SOURCE / cfg["file"]
    cols  = cfg["cols"]
    rows  = cfg["rows"]
    cells = cfg["cells"]
    boxes = cfg.get("crop_boxes")

    print(f"\n[static_grid] {cfg['file']}  ({cols}x{rows})")

    img = Image.open(src).convert("RGB")
    W, H = img.size
    print(f"  Source: {W}x{H}")

    if boxes:
        scaled_boxes = scale_boxes(boxes, W, H)
    else:
        cw, ch = W // cols, H // rows
        scaled_boxes = [
            (i % cols * cw, i // cols * ch,
             (i % cols + 1) * cw, (i // cols + 1) * ch)
            for i in range(len(cells))
        ]

    results = []
    for idx, (cell_name, box) in enumerate(zip(cells, scaled_boxes)):
        print(f"  [{idx+1}/{len(cells)}] {cell_name}  box={box}")
        nobg = remove_bg(img.crop(box), session)
        if do_defringe:
            nobg = defringe(nobg, np)

        alpha_arr = np.array(nobg)[:, :, 3]
        ys, xs = np.where(alpha_arr > 10)
        if len(xs):
            pad = 8
            tx0 = max(0, int(xs.min()) - pad)
            ty0 = max(0, int(ys.min()) - pad)
            tx1 = min(nobg.width,  int(xs.max()) + pad + 1)
            ty1 = min(nobg.height, int(ys.max()) + pad + 1)
            nobg = nobg.crop((tx0, ty0, tx1, ty1))

        nobg = pad_to_square(nobg)
        nobg = downscale_to_max(nobg, MAX_DIM)

        out_path = OUT_DIR / f"{cell_name}.webp"
        save_webp(nobg, out_path)
        w, h = nobg.size
        print(f"    Saved {out_path.name}  ({w}x{h})")
        results.append({"type": "static", "src": f"/sprites/{cell_name}.webp", "w": w, "h": h})

    return results


# ---------------------------------------------------------------------------
# MAP PROCESSING
# ---------------------------------------------------------------------------

def process_map(cfg, session, do_defringe, np, Image):
    """
    Process a single-scene map image:
      1. Remove background with the shared rembg session.
      2. Optional defringe (removes checkerboard halos; keeps soft dark shadows).
      3. Trim to the non-transparent bounding box + MAP_TRIM_PAD px.
      4. Downscale so width ≤ MAP_MAX_W (preserving aspect ratio).
      5. Save as WebP.

    Manifest entry includes:
      src, w, h          – output dimensions
      origW, origH       – original source image dimensions
      crop               – [left, top, right, bottom] trim box in ORIGINAL pixels
                           (before any downscale), so callers can express pad
                           coordinates in original-image space.
    """
    src  = ART_SOURCE / cfg["file"]
    name = cfg["name"]

    print(f"\n[map] {cfg['file']} -> {name}")

    img = Image.open(src).convert("RGB")
    origW, origH = img.size
    print(f"  Source: {origW}x{origH}")

    # --- Background removal -------------------------------------------------
    print("  Removing background …")
    t0 = time.time()
    nobg = remove_bg(img, session)
    print(f"  Background removed  ({time.time()-t0:.1f}s)")

    # --- Defringe -----------------------------------------------------------
    if do_defringe:
        print("  Defringing …")
        nobg = defringe(nobg, np)

    # --- Trim to bounding box + padding ------------------------------------
    alpha = np.array(nobg)[:, :, 3]
    ys, xs = np.where(alpha > 10)

    if len(xs) == 0:
        print("  WARNING: image is fully transparent after bg removal.")
        tx0, ty0, tx1, ty1 = 0, 0, origW, origH
    else:
        tx0 = max(0,       int(xs.min()) - MAP_TRIM_PAD)
        ty0 = max(0,       int(ys.min()) - MAP_TRIM_PAD)
        tx1 = min(origW,   int(xs.max()) + MAP_TRIM_PAD + 1)
        ty1 = min(origH,   int(ys.max()) + MAP_TRIM_PAD + 1)

    # crop[] is in ORIGINAL source pixels (before downscale)
    crop_box_orig = [tx0, ty0, tx1, ty1]
    print(f"  Trim box (orig px): {crop_box_orig}")

    trimmed = nobg.crop((tx0, ty0, tx1, ty1))

    # --- Downscale ----------------------------------------------------------
    result = downscale_to_max_width(trimmed, MAP_MAX_W)
    w, h   = result.size
    print(f"  Output size: {w}x{h}")

    out_path = OUT_DIR / f"{name}.webp"
    save_webp(result, out_path)
    print(f"  Saved {out_path.name}  ({w}x{h})")

    return {
        "type" : "map",
        "src"  : f"/sprites/{name}.webp",
        "w"    : w,
        "h"    : h,
        "origW": origW,
        "origH": origH,
        "crop" : crop_box_orig,   # [left, top, right, bottom] in original px
    }


# ---------------------------------------------------------------------------
# PREVIEW HTML
# ---------------------------------------------------------------------------

# Only light backgrounds for maps (scenes look wrong on very dark bg)
MAP_PREVIEW_BACKGROUNDS = [
    ("Cream",         "#F5EFC6"),
    ("Cerulean tint", "#dce9f4"),
]

PREVIEW_BACKGROUNDS = [
    ("Cream",         "#F5EFC6"),
    ("Cerulean tint", "#dce9f4"),
    ("Dark brown",    "#231815"),
]

PREVIEW_CSS = textwrap.dedent("""\
    body { font-family: system-ui, sans-serif; margin: 0; background: #111; color: #eee; }
    h1   { padding: 1rem 1.5rem; margin: 0; font-size: 1.1rem; letter-spacing: .05em; }
    h2   { font-size: .9rem; margin: .75rem 1.5rem .25rem; color: #aaa; }
    .stage-row  { display: flex; gap: 1rem; padding: .5rem 1.5rem 1.5rem; flex-wrap: wrap; }
    .stage      { border-radius: 6px; padding: 12px; display: inline-block; }
    .stage-label{ font-size: .7rem; opacity: .6; margin-bottom: 4px; }
    canvas      { display: block; image-rendering: auto; }
    .controls   { padding: .25rem 1.5rem; display: flex; align-items: center; gap: 1rem;
                  font-size: .8rem; }
    button      { padding: 2px 10px; cursor: pointer; }
    table       { border-collapse: collapse; margin: 1.5rem; font-size: .8rem; }
    th, td      { border: 1px solid #444; padding: 4px 10px; text-align: left; }
    th          { background: #222; }
""")


def _js_sheet_viewer(entry_json: str, name: str) -> str:
    return textwrap.dedent(f"""\
        (function() {{
          var e = {entry_json};
          var img = new Image();
          img.onload = function() {{
            var canvases = document.querySelectorAll('.sheet-{name}');
            var frame = 0, total = e.frames;
            document.getElementById('step-{name}').onclick = function() {{
              frame = (frame + 1) % total; draw();
            }};
            document.getElementById('play-{name}').onclick = function() {{
              clearInterval(window['iv_{name}']);
              window['iv_{name}'] = setInterval(function() {{
                frame = (frame + 1) % total; draw();
              }}, 100);
            }};
            document.getElementById('stop-{name}').onclick = function() {{
              clearInterval(window['iv_{name}']);
            }};
            draw();
            function draw() {{
              document.getElementById('fi-{name}').textContent = frame;
              canvases.forEach(function(cv) {{
                var ctx = cv.getContext('2d');
                ctx.clearRect(0, 0, cv.width, cv.height);
                var col = frame % e.cols, row = Math.floor(frame / e.cols);
                ctx.drawImage(img, col*e.cellW, row*e.cellH, e.cellW, e.cellH,
                              0, 0, e.cellW, e.cellH);
                ctx.strokeStyle = 'rgba(255,0,0,0.35)';
                ctx.strokeRect(0, 0, e.cellW, e.cellH);
              }});
            }}
          }};
          img.src = e.src;
        }})();
    """)


def _js_static_viewer(entry_json: str, name: str) -> str:
    return textwrap.dedent(f"""\
        (function() {{
          var e = {entry_json};
          var img = new Image();
          img.onload = function() {{
            document.querySelectorAll('.static-{name}').forEach(function(cv) {{
              var ctx = cv.getContext('2d');
              ctx.drawImage(img, 0, 0);
              ctx.strokeStyle = 'rgba(255,0,0,0.35)';
              ctx.strokeRect(0, 0, e.w, e.h);
            }});
          }};
          img.src = e.src;
        }})();
    """)


def _js_map_viewer(entry_json: str, name: str) -> str:
    """Draw a map image scaled to fit a 600 px wide canvas."""
    return textwrap.dedent(f"""\
        (function() {{
          var e = {entry_json};
          var DISPLAY_W = Math.min(600, e.w);
          var DISPLAY_H = Math.round(e.h * DISPLAY_W / e.w);
          var img = new Image();
          img.onload = function() {{
            document.querySelectorAll('.map-{name}').forEach(function(cv) {{
              cv.width  = DISPLAY_W;
              cv.height = DISPLAY_H;
              var ctx = cv.getContext('2d');
              ctx.drawImage(img, 0, 0, DISPLAY_W, DISPLAY_H);
              ctx.strokeStyle = 'rgba(255,0,0,0.25)';
              ctx.strokeRect(0, 0, DISPLAY_W, DISPLAY_H);
            }});
          }};
          img.src = e.src;
        }})();
    """)


def generate_preview(manifest: dict) -> str:
    rows_html = []
    scripts   = []
    table_rows = []

    for key, entry in manifest.items():
        kind       = entry.get("type", "static")
        entry_json = json.dumps(entry)

        if kind == "sheet":
            cw, ch = entry["cellW"], entry["cellH"]
            label  = (f"{key} &mdash; sheet {entry['cols']}×{entry['rows']} "
                      f"| {entry['frames']} frames | cell {cw}×{ch}px")
            stages = "".join(
                f'<div class="stage" style="background:{bg}">'
                f'<div class="stage-label">{bn}</div>'
                f'<canvas class="sheet-{key}" width="{cw}" height="{ch}"></canvas>'
                f'</div>'
                for bn, bg in PREVIEW_BACKGROUNDS
            )
            ctrl = (
                f'<div class="controls">'
                f'<button id="step-{key}">Step</button>'
                f'<button id="play-{key}">Play</button>'
                f'<button id="stop-{key}">Stop</button>'
                f'<span>Frame: <span id="fi-{key}">0</span>/{entry["frames"]-1}</span>'
                f'</div>'
            )
            rows_html.append(f'<h2>{label}</h2>{ctrl}<div class="stage-row">{stages}</div>')
            scripts.append(_js_sheet_viewer(entry_json, key))
            table_rows.append(
                f'<tr><td>{key}</td><td>sheet</td><td>{entry["cols"]}×{entry["rows"]}</td>'
                f'<td>{entry["frames"]}</td><td>{cw}×{ch}</td>'
                f'<td><a href="{entry["src"]}">{entry["src"]}</a></td></tr>'
            )

        elif kind == "map":
            w, h   = entry["w"], entry["h"]
            crop   = entry["crop"]
            label  = (f"{key} &mdash; map {w}×{h}px "
                      f"(orig {entry['origW']}×{entry['origH']}, "
                      f"crop {crop[0]},{crop[1]}&rarr;{crop[2]},{crop[3]})")
            # Maps shown on cream and cerulean only
            stages = "".join(
                f'<div class="stage" style="background:{bg}">'
                f'<div class="stage-label">{bn}</div>'
                f'<canvas class="map-{key}" width="600" height="400"></canvas>'
                f'</div>'
                for bn, bg in MAP_PREVIEW_BACKGROUNDS
            )
            rows_html.append(f'<h2>{label}</h2><div class="stage-row">{stages}</div>')
            scripts.append(_js_map_viewer(entry_json, key))
            table_rows.append(
                f'<tr><td>{key}</td><td>map</td><td>—</td><td>—</td>'
                f'<td>{w}×{h}</td>'
                f'<td><a href="{entry["src"]}">{entry["src"]}</a></td></tr>'
            )

        else:  # static
            w, h = entry["w"], entry["h"]
            label = f'{key} &mdash; static {w}×{h}px'
            stages = "".join(
                f'<div class="stage" style="background:{bg}">'
                f'<div class="stage-label">{bn}</div>'
                f'<canvas class="static-{key}" width="{w}" height="{h}"></canvas>'
                f'</div>'
                for bn, bg in PREVIEW_BACKGROUNDS
            )
            rows_html.append(f'<h2>{label}</h2><div class="stage-row">{stages}</div>')
            scripts.append(_js_static_viewer(entry_json, key))
            table_rows.append(
                f'<tr><td>{key}</td><td>static</td><td>—</td><td>—</td>'
                f'<td>{w}×{h}</td>'
                f'<td><a href="{entry["src"]}">{entry["src"]}</a></td></tr>'
            )

    table_html = (
        "<h2>Summary</h2>"
        "<table><tr><th>Name</th><th>Type</th><th>Grid</th>"
        "<th>Frames</th><th>Size</th><th>Path</th></tr>"
        + "\n".join(table_rows)
        + "</table>"
    )

    return (
        '<!doctype html>\n<html lang="fr">\n<head>\n'
        '  <meta charset="utf-8">\n'
        '  <title>Sprites preview — Kairo</title>\n'
        '  <style>\n' + PREVIEW_CSS + '  </style>\n'
        '</head>\n<body>\n'
        '<h1>Sprites preview — Kairo</h1>\n'
        + "\n".join(rows_html)
        + table_html
        + '<script>\n'
        + "\n".join(scripts)
        + '\n</script>\n</body>\n</html>\n'
    )


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Process Kairo sprite assets.")
    parser.add_argument(
        "--no-defringe", action="store_true",
        help="Disable the defringe (alpha-choke + halo-clamp) post-process step.",
    )
    args = parser.parse_args()
    do_defringe = not args.no_defringe

    Image, ImageFilter = _import_pil()
    np                 = _import_numpy()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("Kairo sprite pipeline")
    print(f"  Defringe : {'on' if do_defringe else 'off'}")
    print(f"  Output   : {OUT_DIR}")
    print("=" * 60)

    print("\nInitialising rembg …")
    session = _make_rembg_session()

    manifest: dict = {}
    summary_lines: list[str] = []

    for cfg in ASSETS:
        try:
            if cfg["kind"] == "sheet":
                entry = process_sheet(cfg, session, do_defringe, np, Image, ImageFilter)
                manifest[cfg["name"]] = entry
                summary_lines.append(
                    f"  OK  sheet   {cfg['name']:<24} "
                    f"{entry['cols']}x{entry['rows']} {entry['frames']}f "
                    f"{entry['cellW']}x{entry['cellH']}px"
                )

            elif cfg["kind"] == "static_grid":
                entries = process_static_grid(
                    cfg, session, do_defringe, np, Image, ImageFilter
                )
                for name, e in zip(cfg["cells"], entries):
                    manifest[name] = e
                    summary_lines.append(
                        f"  OK  static  {name:<24} {e['w']}x{e['h']}px"
                    )

            elif cfg["kind"] == "map":
                entry = process_map(cfg, session, do_defringe, np, Image)
                manifest[cfg["name"]] = entry
                summary_lines.append(
                    f"  OK  map     {cfg['name']:<24} "
                    f"{entry['w']}x{entry['h']}px  "
                    f"(orig {entry['origW']}x{entry['origH']})"
                )

        except Exception as exc:  # noqa: BLE001
            import traceback
            label = cfg.get("name", cfg.get("file", "?"))
            print(f"\n  ERROR processing {label}: {exc}")
            traceback.print_exc()
            summary_lines.append(f"  ERR {label}: {exc}")

    # Write manifest
    with MANIFEST.open("w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2, ensure_ascii=False)
    print(f"\nManifest written: {MANIFEST}")

    # Write preview
    preview_path = OUT_DIR / "preview.html"
    preview_path.write_text(generate_preview(manifest), encoding="utf-8")
    print(f"Preview written : {preview_path}")

    print("\n" + "=" * 60)
    print("Summary")
    print("=" * 60)
    for line in summary_lines:
        print(line)
    print("=" * 60)
    print("Done.")


if __name__ == "__main__":
    main()
