"""
Sprite-sheet extractor.
Copy into the user's project, edit the CONFIG block, and run.

Pipeline:
  1. Load sheet, infer background color from corners.
  2. Detect row bands (content vs background gaps along the y-axis).
  3. Per band, run connected-component detection on the bg-mask with tunable
     horizontal/vertical dilation — this is what lets us glue accessories like
     'Zzz' to their parent sprite while keeping close neighbors separate.
  4. Crop each bbox + pad, soft-alpha by distance from BG, de-halo partial
     edges, save as RGBA PNG into the category folder.
  5. (Optional) build contact sheets for review.
"""
from __future__ import annotations
import os
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

# ---------------------------------------------------------------------------
# CONFIG — edit this block per sprite sheet.
# ---------------------------------------------------------------------------

SRC = 'full_sprite_sheet.png'
OUT_DIR = Path('.')     # where category folders get written

# One entry per horizontal row band in the sheet.
#   (name, y_start, y_end, dilation_xy, output_rules)
# output_rules controls naming:
#   {'kind': 'numbered', 'folder': 'walk', 'prefix': 'walk'}
#   {'kind': 'named',    'folder': 'terrain/buildings', 'names': [...]}
# Use `analyze.py` first to find y-band ranges, then tune dilation.
BANDS = [
    # ('walk',  135, 196, (3, 3), {'kind': 'numbered', 'folder': 'walk', 'prefix': 'walk'}),
    # ('build1', 232, 300, (4, 4), {'kind': 'numbered', 'folder': 'building_sequence', 'prefix': 'build', 'start_idx': 1}),
    # ('terrain_build', 656, 789, (2, 2), {'kind': 'named', 'folder': 'terrain/buildings',
    #    'names': ['igloo_small','igloo_medium', ...]}),
]

PAD = 2          # pixels of transparent padding around each sprite
ALPHA_LOW = 10.0 # color-distance below which pixel is fully transparent
ALPHA_HIGH = 40.0 # color-distance above which pixel is fully opaque

# ---------------------------------------------------------------------------

def sample_bg(arr: np.ndarray) -> np.ndarray:
    """Median of the four corner pixels — more robust than any single corner."""
    corners = np.stack([arr[0, 0], arr[0, -1], arr[-1, 0], arr[-1, -1]])
    return np.median(corners, axis=0).astype(np.float32)


def bg_mask(arr: np.ndarray, bg: np.ndarray, tol: int = 20) -> np.ndarray:
    return np.all(np.abs(arr.astype(int) - bg.astype(int)) < tol, axis=2)


def detect_rows(mask: np.ndarray, min_content: int = 20) -> list[tuple[int, int]]:
    """Return (y_start, y_end) pairs for each content band."""
    row_content = (~mask).sum(axis=1)
    bands, in_band, start = [], False, 0
    for y, v in enumerate(row_content):
        has = v >= min_content
        if has and not in_band:
            start, in_band = y, True
        elif not has and in_band:
            bands.append((start, y - 1))
            in_band = False
    if in_band:
        bands.append((start, len(row_content) - 1))
    return bands


def detect_sprites_in_band(
    fg: np.ndarray, y0: int, y1: int, dilation_xy: tuple[int, int], min_pixels: int = 30
) -> list[tuple[int, int, int, int]]:
    """Connected-component detect sprites in a horizontal band.
    Returns sorted bboxes: (x0, x1, y0, y1) in full-image coordinates."""
    band = fg[y0:y1 + 1].copy()
    dx, dy = dilation_xy
    kernel = np.ones((dy * 2 + 1, dx * 2 + 1), dtype=bool)
    dilated = ndimage.binary_dilation(band, structure=kernel)
    labels, _ = ndimage.label(dilated)
    boxes = []
    for ys_xs in ndimage.find_objects(labels):
        if ys_xs is None:
            continue
        ys, xs = ys_xs
        if band[ys, xs].sum() < min_pixels:
            continue
        boxes.append((xs.start, xs.stop - 1, y0 + ys.start, y0 + ys.stop - 1))
    boxes.sort()  # left-to-right
    return boxes


def make_transparent(crop: np.ndarray, bg: np.ndarray) -> Image.Image:
    rgb = crop.astype(np.float32)
    diff = rgb - bg
    dist = np.sqrt((diff ** 2).sum(axis=2))
    alpha = np.clip((dist - ALPHA_LOW) / (ALPHA_HIGH - ALPHA_LOW), 0.0, 1.0)
    a = alpha[..., None]
    safe_a = np.where(a > 0.01, a, 1.0)
    unmixed = np.clip((rgb - (1.0 - a) * bg) / safe_a, 0, 255)
    final_rgb = np.where((a > 0.01) & (a < 0.99), unmixed, rgb)
    out = np.zeros((*rgb.shape[:2], 4), dtype=np.uint8)
    out[..., :3] = final_rgb.astype(np.uint8)
    out[..., 3] = (alpha * 255).astype(np.uint8)
    return Image.fromarray(out)


def save_sprite(arr: np.ndarray, bbox, path: Path, bg: np.ndarray) -> None:
    H, W = arr.shape[:2]
    x0, x1, y0, y1 = bbox
    x0, y0 = max(0, x0 - PAD), max(0, y0 - PAD)
    x1, y1 = min(W - 1, x1 + PAD), min(H - 1, y1 + PAD)
    img = make_transparent(arr[y0:y1 + 1, x0:x1 + 1], bg)
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)


def pad2(n: int) -> str:
    return f'{n:02d}'


def run():
    im = Image.open(SRC).convert('RGB')
    arr = np.array(im)
    bg = sample_bg(arr)
    print(f'BG sampled: {bg.astype(int).tolist()}')

    mask = bg_mask(arr, bg)
    fg = ~mask

    if not BANDS:
        print('\nNo BANDS configured. Auto-detected row bands:')
        for i, (s, e) in enumerate(detect_rows(mask), 1):
            print(f'  band {i}: y={s}-{e} (h={e - s + 1})')
        print('\nEdit BANDS in this script to proceed.')
        return

    total = 0
    for name, y0, y1, dil, rule in BANDS:
        boxes = detect_sprites_in_band(fg, y0, y1, dil)
        print(f'{name}: {len(boxes)} sprites detected (dilation={dil})')
        folder = OUT_DIR / rule['folder']
        for i, bb in enumerate(boxes):
            if rule['kind'] == 'numbered':
                start = rule.get('start_idx', 1)
                fname = f'{rule["prefix"]}_{pad2(start + i)}.png'
            elif rule['kind'] == 'named':
                names = rule['names']
                fname = (names[i] if i < len(names) else f'{name}_{pad2(i + 1)}') + '.png'
            else:
                raise ValueError(f'unknown rule kind: {rule["kind"]}')
            save_sprite(arr, bb, folder / fname, bg)
            total += 1
    print(f'\nSaved {total} sprites under {OUT_DIR.resolve()}')


if __name__ == '__main__':
    run()
