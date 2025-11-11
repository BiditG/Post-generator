#!/usr/bin/env python3
"""
render_first_n_preset.py

Render the first N rows from a CSV using a named preset in presets.json.
Usage:
    python render_first_n_preset.py --preset Bidit --n 50 --outdir first50_Bidit --no-bg
"""
import argparse
import json
from pathlib import Path
from PIL import ImageColor

try:
    from generate_posts import read_csv, compose_image
except Exception as e:
    print('Failed to import generate_posts:', e)
    raise


def _hex_to_rgb(s, default=(84,89,99)):
    try:
        return ImageColor.getrgb(s)
    except Exception:
        return default


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--preset', '-p', required=True)
    p.add_argument('--csv', help='Optional CSV override')
    p.add_argument('--outdir', default=None)
    p.add_argument('--no-bg', dest='no_bg', action='store_true')
    p.add_argument('--n', type=int, default=50, help='Number of rows to render from the start')
    args = p.parse_args()

    preset_file = Path('presets.json')
    if not preset_file.exists():
        print('presets.json not found')
        return
    presets = json.loads(preset_file.read_text(encoding='utf8'))
    name = args.preset
    if name not in presets:
        print('Preset not found. Available:', ', '.join(sorted(presets.keys())))
        return
    preset = presets[name]

    # determine csv
    csv_path = args.csv
    if not csv_path:
        csvs = list(Path('.').glob('*.csv'))
        if not csvs:
            print('No CSV found; provide --csv')
            return
        csv_path = str(csvs[0])

    rows = read_csv(csv_path)
    if not rows:
        print('CSV empty')
        return

    n = max(0, min(len(rows), int(args.n)))
    print(f"Rendering first {n} rows from {csv_path}")

    outdir = Path(args.outdir) if args.outdir else Path(f'first{n}_{name}')
    outdir.mkdir(parents=True, exist_ok=True)

    # build layout_overrides from preset
    lo = {}
    for k in ('header_text','header_font_size','header_bold','header_underline','padding_x','icon_size','option_gap','reserved_bottom','mcq_icon_h_pct','option_text_shift_pct','option_text_nudge','hide_meta','meta_font_size','meta_align','meta_bold','meta_underline','answer_offset'):
        if k in preset:
            lo[k] = preset[k]
    if 'header_color_hex' in preset:
        lo['header_color'] = _hex_to_rgb(preset.get('header_color_hex'))
    if 'meta_color_hex' in preset:
        lo['meta_color'] = _hex_to_rgb(preset.get('meta_color_hex'))
    if 'meta_lines' in preset:
        lo['meta_text'] = preset.get('meta_lines')
    if 'email_emoji' in preset:
        lo['email_emoji'] = preset.get('email_emoji')
    if 'phone_emoji' in preset:
        lo['phone_emoji'] = preset.get('phone_emoji')

    template = preset.get('template') or None
    font = preset.get('font') or None
    font_size = preset.get('font_size') or 32

    for idx in range(1, n+1):
        row = rows[idx-1]
        safe = ''.join(c for c in str(row.get('id') or row.get('question') or '') if c.isalnum() or c in (' ', '_', '-')).rstrip()
        out_path = outdir / f"{name}_row{idx}_{safe}.png"
        print('Rendering', idx, '->', out_path)
        compose_image(template if template and Path(template).exists() else template, str(out_path), row, font_path=font, font_size=int(font_size), transparent=False, light_bg=False, no_bg=bool(args.no_bg), debug=False, layout_overrides=lo)
    print('Done. Wrote files to', outdir)

if __name__ == '__main__':
    main()
