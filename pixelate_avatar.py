#!/usr/bin/env python3
"""One-time: turn assets/avatar.jpg into assets/avatar.json for the ASCII portrait.
Each cell is [brightness 0-100, is_red] (brightness 0 = background). Needs Pillow (pip install pillow).
Rerun only when the profile photo changes; generate.py reads the JSON."""
import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent
COLS, ROWS = 58, 40

img = Image.open(ROOT / 'assets/avatar.jpg').convert('RGB')
w, h = img.size
img = img.crop((0, int(h * 0.16), w, h)).resize((COLS, ROWS), Image.Resampling.BOX)  # top of the art is empty
cells = []
for y in range(ROWS):
    row = []
    for x in range(COLS):
        r, g, b = img.getpixel((x, y))
        v = max(r, g, b)
        row.append([0, 0] if v < 22 else [v, int(r > 170 and r > 2 * b)])  # only the hottest reds stay red
    cells.append(row)
top = max(c[0] for row in cells for c in row)
cells = [[[max(1, round(100 * (c[0] - 22) / (top - 22))) if c[0] else 0, c[1]] for c in row] for row in cells]  # stretch contrast
(ROOT / 'assets/avatar.json').write_text(json.dumps(cells, separators=(',', ':')))
print('wrote', sum(c[0] > 0 for row in cells for c in row), 'glyphs,', sum(c[1] for row in cells for c in row), 'red')
