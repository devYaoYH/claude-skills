"""
Inspect a sprite sheet before slicing.

Run this first. Reports:
  - image dimensions + mode
  - background color (from corners)
  - detected row bands (y ranges)
  - per-band column-group detection at a few dilation levels

Use the output to fill in the BANDS list in extract.py.
"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage

SRC = sys.argv[1] if len(sys.argv) > 1 else 'full_sprite_sheet.png'

im = Image.open(SRC).convert('RGB')
arr = np.array(im)
H, W, _ = arr.shape
print(f'Sheet: {SRC}  size={W}x{H}  mode={im.mode}')

corners = np.stack([arr[0, 0], arr[0, -1], arr[-1, 0], arr[-1, -1]])
bg = np.median(corners, axis=0).astype(np.float32)
print(f'BG (median of corners): {bg.astype(int).tolist()}')

mask = np.all(np.abs(arr.astype(int) - bg.astype(int)) < 20, axis=2)
fg = ~mask

# Row bands
row_content = (~mask).sum(axis=1)
bands, in_band, start = [], False, 0
for y, v in enumerate(row_content):
    has = v >= 20
    if has and not in_band:
        start, in_band = y, True
    elif not has and in_band:
        bands.append((start, y - 1))
        in_band = False
if in_band:
    bands.append((start, H - 1))

print(f'\nDetected {len(bands)} row bands:')
for i, (s, e) in enumerate(bands, 1):
    print(f'  band {i}: y={s}-{e}  h={e - s + 1}')

# Per-band sprite counts at several dilation levels to help pick
print('\nSprite counts by dilation (dy=dx):')
print('  band   dil=2  dil=3  dil=4  dil=5  dil=6')
for i, (y0, y1) in enumerate(bands, 1):
    counts = []
    for d in (2, 3, 4, 5, 6):
        band = fg[y0:y1 + 1].copy()
        kernel = np.ones((d * 2 + 1, d * 2 + 1), dtype=bool)
        dilated = ndimage.binary_dilation(band, structure=kernel)
        labels, _ = ndimage.label(dilated)
        n = 0
        for obj in ndimage.find_objects(labels):
            if obj is None:
                continue
            ys, xs = obj
            if band[ys, xs].sum() >= 30:
                n += 1
        counts.append(n)
    print(f'  b{i:<3}   ' + '      '.join(f'{c:2d}' for c in counts))
