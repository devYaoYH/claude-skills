---
name: sprite-sheet-extract
description: Slice a sprite sheet PNG into individual sprites with transparent backgrounds, organized into subdirectories. Use when the user asks to extract, slice, prepare, split, or cut up a sprite sheet for game engine use (e.g. "slice this sheet", "extract the sprites from img.png", "turn this sheet into transparent PNGs").
---

# Sprite-sheet extraction

Turn a single sprite-sheet PNG (grid of sprites on a solid background) into per-sprite transparent PNGs organized by category.

## When to use

- User provides a sprite sheet and wants individual sprites cut out.
- User wants transparent-background versions for a canvas/WebGL/Pixi game engine.
- User wants sprites organized into subdirectories by animation/category.

## Workflow

Walk the user through these steps — don't skip analysis, because grid assumptions often fail on real sheets (variable sprites per row, accessories like "Zzz" that shouldn't be split off, neighboring sprites with tiny gaps).

### Step 1 — Ask what the user knows about the sheet

Before running anything, ask for:
1. **Row layout**: what each horizontal band contains (e.g. "row 1 is walk animation, rows 2-3 are building sequence, ..."). This determines category folders.
2. **Which rows are animation frames vs distinct objects** (numbering vs descriptive names).
3. **Preferred folder layout** (flat or nested under `terrain/`, etc.).

Don't assume a uniform grid. Real sheets vary.

### Step 2 — Analyze the sheet

Use `scripts/analyze.py` (see below) or inline Python to:
- Report image dimensions + mode.
- Sample corner pixels to find the background color (call it `BG`).
- Build a background mask: `bg_mask = pixel close to BG within ~20 RGB units`.
- For each row (compute row-content profile: `(~bg_mask).sum(axis=1)`), find gap regions where content is near zero. Groups of high-content rows are your row bands.

Present row band boundaries to the user as `(y_start, y_end)` so they can confirm the layout before slicing.

### Step 3 — Per-band sprite detection with connected components + dilation

This is the key insight. **Do not** just split at column gaps — that fails when:
- Sprites have internal gaps (sleeping bear + "Zzz" with whitespace between them) → grid split would separate them incorrectly.
- Neighboring sprites have tiny gaps → grid split merges them incorrectly.

Instead, for each row band, use `scipy.ndimage.binary_dilation` + `label` to find connected components. **Dilation amount is per-row**:

| Row type | Dilation (dy, dx) | Reason |
|---|---|---|
| Dense animation frames | 3–4 | Merge small gaps within a frame |
| Frames with detached accessories (Zzz, particles) | 5–6 | Pull accessories into same component |
| Terrain with close neighbors (buildings) | 2 | Avoid merging adjacent sprites |
| Standalone large objects | 3 | Default |

Report sprite counts per row to the user. If a row has fewer sprites than expected, two merged; if more, one split. Tune dilation per-row until counts match.

### Step 4 — Transparent background with edge de-haloing

Simple chroma-key (pixel == BG → alpha 0) leaves blue halos on sprite edges because of anti-aliasing. Use a distance-based soft alpha **plus** RGB demixing:

```python
def make_transparent(crop_arr, BG=np.array([112.0, 185.0, 253.0])):
    rgb = crop_arr.astype(np.float32)
    diff = rgb - BG
    dist = np.sqrt((diff ** 2).sum(axis=2))
    LOW, HIGH = 10.0, 40.0  # tolerance window; tune if bg varies more
    alpha = np.clip((dist - LOW) / (HIGH - LOW), 0.0, 1.0)
    # De-halo: unmix the background from partial-alpha edge pixels
    a = alpha[..., None]
    safe_a = np.where(a > 0.01, a, 1.0)
    unmixed = np.clip((rgb - (1.0 - a) * BG) / safe_a, 0, 255)
    final_rgb = np.where((a > 0.01) & (a < 0.99), unmixed, rgb)
    out = np.zeros((*rgb.shape[:2], 4), dtype=np.uint8)
    out[..., :3] = final_rgb.astype(np.uint8)
    out[..., 3]  = (alpha * 255).astype(np.uint8)
    return Image.fromarray(out)
```

**Pitfalls to know**:
- Sample BG from actual corner pixels, not assumed values. Corners often differ by a few units from the "ideal" color.
- Artistic shadows under sprites are often a *darker* version of the background (e.g. `(80, 153, 225)` vs bg `(112, 185, 253)`). Distance from BG is large, so they stay opaque — which is usually what you want for isometric game engines. Tell the user this is the default behavior and ask if they want shadows stripped.

### Step 5 — Save with 2px padding per sprite

Crop the bounding box with 2 pixels of padding so antialiased edges fully clear the crop boundary. Save to the category folders the user specified.

### Step 6 — Build contact sheets for review

For each output subdirectory, generate a preview PNG that grids all sprites with filename labels on a dark background. This lets the user eyeball:
- Did any sprite get chopped off? (too-small bbox)
- Are neighbors merged? (too much dilation)
- Are accessories detached? (too little dilation)
- Are edges clean or do they show blue halos? (adjust LOW/HIGH)

See `scripts/contact_sheet.py` for the template.

### Step 7 — Summarize folder layout

Report final count per folder and show the contact sheets for each category. Keep user in control of final naming (use descriptive names for terrain/objects, sequential numbers for animation frames).

## Full reference script

`scripts/extract.py` in this skill directory has the complete pipeline end-to-end. Copy it into the user's project as a starting point, then tune the per-row dilation params dict after Step 3 analysis.

## Output conventions

- PNG only (transparency required).
- Naming: animation frames `walk_01.png` through `walk_12.png` (zero-padded to 2 digits); distinct objects use descriptive `snake_case.png`.
- Subdirectories under a parent folder the user chooses (often the sheet's base name).
- Keep the original sheet in the parent folder for reference.
- Generate `_preview_<category>.png` contact sheets alongside the folders.

## What NOT to do

- Don't assume a uniform grid (`cell_w = W / cols`). Real sheets break this.
- Don't use hard chroma-key (`rgb == BG`). Halos will show up in-game.
- Don't strip shadows by default — they're a visual feature in isometric sheets.
- Don't re-read every file just to verify; trust the save + one contact-sheet review.
- Don't write documentation or README files in the output folder unless asked.
