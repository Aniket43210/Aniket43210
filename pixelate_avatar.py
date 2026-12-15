#!/usr/bin/env python3
"""One-time: turn assets/avatar.jpg into assets/avatar.json (a grid of hex colours, '' = background).
Needs Pillow (pip install pillow). Rerun only when the profile photo changes; generate.py reads the JSON."""
import json
from pathlib import Path
from PIL import Image, ImageEnhance

ROOT = Path(__file__).resolve().parent
SIZE = 28

img = Image.open(ROOT / 'assets/avatar.jpg').convert('RGB').resize((SIZE, SIZE), Image.Resampling.BOX)
img = ImageEnhance.Color(ImageEnhance.Brightness(img).enhance(1.7)).enhance(1.4)  # box-averaging dulls the art
img = img.quantize(colors=10, method=Image.Quantize.MEDIANCUT).convert('RGB')
grid = []
for y in range(SIZE):
    row = []
    for x in range(SIZE):
        r, g, b = img.getpixel((x, y))
        row.append('' if max(r, g, b) < 28 else f'#{r:02x}{g:02x}{b:02x}')  # near-black = background
    grid.append(row)
(ROOT / 'assets/avatar.json').write_text(json.dumps(grid))
print('wrote', sum(c != '' for row in grid for c in row), 'lit cells')
