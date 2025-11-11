#!/usr/bin/env python3
"""
make_row_post.py

Render a single row (1-based index) from a CSV using the existing `generate_posts.py` functions.
"""
import os
import sys
from pathlib import Path

# adjust these if needed
CSV = "train.converted.csv"
TEMPLATE = "template.png"
OUTDIR = "posts_final5"
ROW_INDEX_1BASED = 2  # user requested row 2
FONT = None
FONT_SIZE = 32
TRANSPARENT = False
LIGHT_BG = False
NO_BG = True
DEBUG = True

# import functions from generate_posts
try:
    from generate_posts import read_csv, compose_image
except Exception as e:
    print("Failed to import generate_posts:", e)
    sys.exit(1)

os.makedirs(OUTDIR, exist_ok=True)
rows = read_csv(CSV)
if not rows or len(rows) < ROW_INDEX_1BASED:
    print(f"CSV has {len(rows)} rows, cannot render row {ROW_INDEX_1BASED}")
    sys.exit(1)

row = rows[ROW_INDEX_1BASED - 1]
qid = row.get("id") or (row.get("question") or "")[:20]
safe = ''.join(c for c in str(qid) if c.isalnum() or c in (' ', '_', '-')).rstrip()
# choose png when no_bg or transparent/light
ext = '.png' if (TRANSPARENT or LIGHT_BG or NO_BG) else '.jpg'
out_name = f"post_row{ROW_INDEX_1BASED}_{safe}{ext}"
out_path = os.path.join(OUTDIR, out_name)

compose_image(TEMPLATE, out_path, row, font_path=FONT, font_size=FONT_SIZE, transparent=TRANSPARENT, light_bg=LIGHT_BG, no_bg=NO_BG, debug=DEBUG)
print("Wrote", out_path)
