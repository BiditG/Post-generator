from generate_posts import read_csv, compose_image
from pathlib import Path
rows = read_csv('train.converted.csv')
row = rows[0]
Path('streamlit_out').mkdir(exist_ok=True)
layout_overrides = {
    'header_text': 'MCQ',
    'header_font_size': 64,
    'header_color': (84,89,99),
    'padding_x': 60,
    'icon_size': 96,
    'option_gap': 0,
    'reserved_bottom': 320,
    'mcq_icon_h_pct': 0.32,
    'option_text_shift_pct': 0.06,
    'option_text_nudge': 2,
    'hide_meta': False,
    'meta_text': f"Q: {row.get('id','')}",
    'meta_font_size': 18,
    'meta_color': (37,150,190),
    'meta_bottom_offset': 120,
    'answer_offset_from_bottom': 220,
}
compose_image(None, 'streamlit_out/preview_test.png', row, font_path=None, font_size=32, transparent=False, light_bg=False, no_bg=False, debug=True, layout_overrides=layout_overrides)
print('Wrote streamlit_out/preview_test.png')
