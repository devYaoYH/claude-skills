"""
Build contact sheets for a sliced sprite folder tree.

Walks each subfolder under ROOT, grids the PNGs with filename labels on a dark
background, and saves _preview_<folder>.png next to ROOT.

Use after extract.py to visually QA alpha edges, bbox cuts, and naming.
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else '.')

CELL_W, CELL_H, LABEL_H, PAD = 160, 160, 18, 6
BG = (40, 40, 48, 255)
TEXT = (230, 230, 230, 255)

try:
    font = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf', 11)
except Exception:
    font = ImageFont.load_default()


def contact_sheet(folder: Path, cols: int = 10) -> None:
    files = sorted(folder.glob('*.png'))
    if not files:
        return
    rows = (len(files) + cols - 1) // cols
    sheet = Image.new(
        'RGBA',
        (cols * (CELL_W + PAD) + PAD, rows * (CELL_H + LABEL_H + PAD) + PAD),
        BG,
    )
    draw = ImageDraw.Draw(sheet)
    for i, f in enumerate(files):
        r, c = divmod(i, cols)
        x = PAD + c * (CELL_W + PAD)
        y = PAD + r * (CELL_H + LABEL_H + PAD)
        img = Image.open(f).convert('RGBA')
        scale = min(CELL_W / img.width, CELL_H / img.height, 1.0)
        nw, nh = max(1, int(img.width * scale)), max(1, int(img.height * scale))
        img = img.resize((nw, nh), Image.LANCZOS)
        sheet.paste(img, (x + (CELL_W - nw) // 2, y + (CELL_H - nh) // 2), img)
        draw.text((x + 4, y + CELL_H + 2), f.name, fill=TEXT, font=font)
    rel = folder.relative_to(ROOT).as_posix().replace('/', '_') or folder.name
    out = ROOT / f'_preview_{rel}.png'
    sheet.convert('RGB').save(out, quality=90)
    print(f'Wrote {out} ({sheet.size})')


def walk_and_sheet(root: Path) -> None:
    for folder in sorted(p for p in root.rglob('*') if p.is_dir()):
        contact_sheet(folder)


if __name__ == '__main__':
    walk_and_sheet(ROOT)
