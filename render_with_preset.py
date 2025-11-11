#!/usr/bin/env python3
"""
render_with_preset.py

Generate a post image using a named preset from presets.json (the presets created by the Streamlit UI).

Usage:
    python render_with_preset.py --preset bidit --row 1

This script will look for presets.json in the workspace root, load the preset named `bidit`,
use the CSV path you provide (or the first .csv in the directory), render the requested row
(1-based index), and write the output PNG into `rendered_by_preset/`.
"""
import argparse
import sys
import json
from pathlib import Path
from PIL import ImageColor

try:
    from generate_posts import read_csv, compose_image
except Exception as e:
    print("Failed to import generate_posts.py. Make sure you're running in the project root.", e)
    sys.exit(1)


def _hex_to_rgb(s, default=(84,89,99)):
    try:
        return ImageColor.getrgb(s)
    except Exception:
        return default


def main():
    p = argparse.ArgumentParser(description="Render a post using a saved preset")
    p.add_argument('--preset', '-p', required=True, help='Name of preset in presets.json')
    p.add_argument('--csv', help='CSV file path (optional)')
    p.add_argument('--row', type=int, default=1, help='1-based CSV row index to render')
    p.add_argument('--outdir', default='rendered_by_preset', help='Output directory')
    p.add_argument('--no-bg', dest='no_bg', action='store_true', help='Do not draw option background boxes')
    p.add_argument('--template', help='Optional template override')
    p.add_argument('--font', help='Optional font override (.ttf)')
    p.add_argument('--font-size', type=int, help='Optional base font size override')
    args = p.parse_args()

    preset_file = Path('presets.json')
    if not preset_file.exists():
        print('presets.json not found in the current directory')
        sys.exit(1)

    presets = json.loads(preset_file.read_text(encoding='utf8'))
    if args.preset not in presets:
        print(f"Preset '{args.preset}' not found. Available: {', '.join(sorted(presets.keys()))}")
        sys.exit(1)

    preset = presets[args.preset]

    # Determine CSV
    csv_path = args.csv
    if not csv_path:
        # find first csv in cwd
        csvs = list(Path('.').glob('*.csv'))
        if not csvs:
            print('No CSV found in current directory. Provide --csv')
            sys.exit(1)
        csv_path = str(csvs[0])

    rows = read_csv(csv_path)
    if not rows:
        print('CSV has no rows')
        sys.exit(1)

    row_idx = max(1, args.row)
    if row_idx > len(rows):
        print(f'CSV only has {len(rows)} rows, requested {row_idx}')
        sys.exit(1)

    row = rows[row_idx - 1]

    # Build layout_overrides from preset. The preset keys are the same names used by the Streamlit app
    lo = {}
    # copy straightforward keys
    for k in ('header_text','header_font_size','header_bold','header_underline','padding_x','icon_size','option_gap','reserved_bottom','mcq_icon_h_pct','option_text_shift_pct','option_text_nudge','hide_meta','meta_font_size','meta_align','meta_bold','meta_underline','answer_offset'):
        if k in preset:
            lo[k] = preset[k]
    # colors
    if 'header_color_hex' in preset:
        lo['header_color'] = _hex_to_rgb(preset.get('header_color_hex'))
    if 'meta_color_hex' in preset:
        lo['meta_color'] = _hex_to_rgb(preset.get('meta_color_hex'))
    # meta lines
    if 'meta_lines' in preset:
        lo['meta_text'] = preset.get('meta_lines')
    # emojis
    if 'email_emoji' in preset:
        lo['email_emoji'] = preset.get('email_emoji')
    if 'phone_emoji' in preset:
        lo['phone_emoji'] = preset.get('phone_emoji')

    # allow CLI overrides
    if args.template:
        template = args.template
    else:
        template = preset.get('template') or None
    if args.font:
        font = args.font
    else:
        font = preset.get('font') or None
    if args.font_size:
        font_size = args.font_size
    else:
        font_size = preset.get('font_size') or 32

    # ensure outdir
    out_dir = Path(args.outdir)
    out_dir.mkdir(parents=True, exist_ok=True)

    safe = ''.join(c for c in str(row.get('id') or row.get('question') or '') if c.isalnum() or c in (' ', '_', '-')).rstrip()
    out_path = out_dir / f"preset_{args.preset}_row{row_idx}_{safe}.png"

    print('Rendering to', out_path)
    compose_image(template if template and Path(template).exists() else template, str(out_path), row, font_path=font, font_size=int(font_size), transparent=False, light_bg=False, no_bg=bool(args.no_bg), debug=False, layout_overrides=lo)
    print('Wrote', out_path)


if __name__ == '__main__':
    main()
