"""
streamlit_app.py

Simple Streamlit UI to preview and generate MCQ post images.

Features:
- Upload or select an existing CSV from the workspace
- Pick a row to preview
- Adjust font size, template, and background flags
- Generate & download the rendered image

Run with:
    streamlit run streamlit_app.py

"""
import os
import json
import tempfile
import streamlit as st
from pathlib import Path

st.set_page_config(page_title="MCQ Poster Generator", layout="centered")

st.title("MCQ Poster Generator")

from generate_posts import read_csv, compose_image
from PIL import ImageColor
from pathlib import Path as _Path
import json as _json

# Temporary preset-apply file (used to safely set session_state before widgets are created)
_PRESET_APPLY_FILE = _Path('.preset_apply.json')
if _PRESET_APPLY_FILE.exists():
    try:
        with open(_PRESET_APPLY_FILE, 'r', encoding='utf8') as _pf:
            _payload = _json.load(_pf)
        for _k, _v in (_payload.items() if isinstance(_payload, dict) else []):
            # set into session_state before widgets are instantiated
            try:
                st.session_state[_k] = _v
            except Exception:
                # ignore any keys that can't be set
                pass
    except Exception:
        pass
    try:
        _PRESET_APPLY_FILE.unlink()
    except Exception:
        pass


@st.cache_data
def list_csvs():
    return [str(p.name) for p in Path('.').glob('*.csv')]


csvs = list_csvs()

uploaded = st.file_uploader("Upload CSV (optional)", type=['csv'])
selected_csv = st.selectbox("Or choose CSV in workspace", options=["--upload--"] + csvs)

if uploaded is not None:
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix='.csv')
    tmp.write(uploaded.read())
    tmp.flush()
    csv_path = tmp.name
else:
    csv_path = selected_csv if selected_csv != "--upload--" else None

if not csv_path:
    st.info("Please upload a CSV or choose one from the workspace.")
    st.stop()

rows = read_csv(csv_path)
if not rows:
    st.error("CSV contains no rows")
    st.stop()

row_index = st.number_input("Row (1-based)", min_value=1, max_value=len(rows), value=1)
row = rows[int(row_index) - 1]

st.subheader("Preview row data")
st.json(row)

st.sidebar.header("Render options")
template = st.sidebar.text_input("Template path", value="template.png", key='template')
font = st.sidebar.text_input("Font path (.ttf)", value="", key='font')
font_size = st.sidebar.slider("Base font size", min_value=12, max_value=72, value=32, key='font_size')
no_bg = st.sidebar.checkbox("No background boxes", value=False, key='no_bg')
light_bg = st.sidebar.checkbox("Light overlay", value=False, key='light_bg')
transparent = st.sidebar.checkbox("Transparent PNG (when possible)", value=False, key='transparent')

st.sidebar.markdown("---")
st.sidebar.header("Layout overrides")
header_text = st.sidebar.text_input("Header text", value="MCQ", key='header_text')
header_font_size = st.sidebar.slider("Header font size", min_value=12, max_value=200, value=64, key='header_font_size')
header_color_hex = st.sidebar.text_input("Header color (hex)", value="#545963", key='header_color_hex')
padding_x = st.sidebar.slider("Padding X", min_value=0, max_value=300, value=60, key='padding_x')
icon_size = st.sidebar.slider("Icon size", min_value=16, max_value=400, value=96, key='icon_size')
option_gap = st.sidebar.slider("Option gap (px)", min_value=0, max_value=60, value=0, key='option_gap')
reserved_bottom = st.sidebar.slider("Reserved bottom space", min_value=80, max_value=600, value=320, key='reserved_bottom')
mcq_icon_h_pct = st.sidebar.slider("MCQ icon height pct of box", min_value=0.05, max_value=1.0, value=0.32, key='mcq_icon_h_pct')
option_text_shift_pct = st.sidebar.slider("Option text shift pct", min_value=0.0, max_value=0.5, value=0.06, key='option_text_shift_pct')
option_text_nudge = st.sidebar.slider("Option text nudge (px)", min_value=-10, max_value=40, value=2, key='option_text_nudge')
hide_meta = st.sidebar.checkbox("Hide meta text", value=False, key='hide_meta')
# allow multiple meta lines
meta_lines = st.sidebar.text_area("Meta lines (one per line). Use {id} or {caption} in templates.", value="Q: {id}", key='meta_lines')
meta_font_size = st.sidebar.slider("Meta font size", min_value=8, max_value=96, value=28, key='meta_font_size')
meta_color_hex = st.sidebar.text_input("Meta color (hex)", value="#2596be", key='meta_color_hex')
answer_offset = st.sidebar.slider("Answer offset from bottom", min_value=0, max_value=600, value=220, key='answer_offset')
meta_align = st.sidebar.selectbox("Meta align", options=["left", "center", "right"], index=0, key='meta_align')
meta_bold = st.sidebar.checkbox("Meta bold", value=False, key='meta_bold')
meta_underline = st.sidebar.checkbox("Meta underline", value=False, key='meta_underline')

header_bold = st.sidebar.checkbox("Header bold", value=False, key='header_bold')
header_underline = st.sidebar.checkbox("Header underline", value=False, key='header_underline')

# emoji config for contact lines
email_emoji = st.sidebar.text_input("Email emoji (prefix)", value="📧", key='email_emoji')
phone_emoji = st.sidebar.text_input("Phone emoji (prefix)", value="📞", key='phone_emoji')

# --- Presets (save/load sidebar settings) ---
PRESET_FILE = Path('presets.json')

def _load_presets():
    if PRESET_FILE.exists():
        try:
            with open(PRESET_FILE, 'r', encoding='utf8') as fh:
                return json.load(fh)
        except Exception:
            return {}
    return {}

def _save_presets(d):
    try:
        with open(PRESET_FILE, 'w', encoding='utf8') as fh:
            json.dump(d, fh, indent=2)
        return True
    except Exception as e:
        st.sidebar.error(f"Failed saving presets: {e}")
        return False

_all_presets = _load_presets()

st.sidebar.markdown("---")
st.sidebar.header("Presets")
preset_names = sorted(list(_all_presets.keys()))
preset_select = st.sidebar.selectbox("Load preset", options=["(none)"] + preset_names, key='preset_select')
preset_name = st.sidebar.text_input("Preset name to save as", value="", key='preset_name')

col1, col2, col3 = st.sidebar.columns([1,1,1])
if col1.button("Save preset"):
    name = (st.session_state.get('preset_name') or '').strip()
    if not name:
        st.sidebar.error("Enter a name to save the preset")
    else:
        # keys we persist (session_state keys defined above)
        keys = [
            'template','font','font_size','no_bg','light_bg','transparent',
            'header_text','header_font_size','header_color_hex','header_bold','header_underline',
            'padding_x','icon_size','option_gap','reserved_bottom','mcq_icon_h_pct','option_text_shift_pct','option_text_nudge',
                'hide_meta','meta_lines','meta_font_size','meta_color_hex','answer_offset','meta_align','meta_bold','meta_underline',
                'email_emoji','phone_emoji',
            'auto_preview'
        ]
        payload = {k: st.session_state.get(k) for k in keys}
        _all_presets[name] = payload
        if _save_presets(_all_presets):
            st.sidebar.success(f"Saved preset '{name}'")

if col2.button("Apply preset"):
    sel = st.session_state.get('preset_select')
    if sel and sel != '(none)' and sel in _all_presets:
        p = _all_presets[sel]
        # write preset to a temp file which will be loaded at the top of the app
        try:
            with open(_PRESET_APPLY_FILE, 'w', encoding='utf8') as _pf:
                _json.dump(p, _pf)
            # trigger a rerun so the app will pick up the temp file and set session_state before widgets
            st.experimental_rerun()
        except Exception as e:
            st.sidebar.error(f"Failed to apply preset: {e}")
    else:
        st.sidebar.info("Choose a preset to apply")

if col3.button("Delete preset"):
    sel = st.session_state.get('preset_select')
    if sel and sel != '(none)' and sel in _all_presets:
        del _all_presets[sel]
        _save_presets(_all_presets)
        st.sidebar.success(f"Deleted preset '{sel}'")
        st.experimental_rerun()

def _hex_to_rgb_tuple(s):
    try:
        rgb = ImageColor.getrgb(s)
        return rgb
    except Exception:
        return (84, 89, 99)


# --- Assets upload and template selection ---
st.sidebar.markdown("---")
st.sidebar.header("Assets")
uploaded_template = st.sidebar.file_uploader("Upload template (PNG/JPG)", type=['png', 'jpg', 'jpeg'])
if uploaded_template is not None:
    tpath = Path(uploaded_template.name)
    save_path = Path.cwd() / tpath.name
    with open(save_path, 'wb') as fh:
        fh.write(uploaded_template.getbuffer())
    st.sidebar.success(f"Saved template as {tpath.name}")

template_files = [str(p.name) for p in Path('.').glob('*.png')] + [str(p.name) for p in Path('.').glob('*.jpg')]
template_files = sorted(set(template_files))
template_select = st.sidebar.selectbox("Choose template from workspace", options=["(none)"] + template_files, index=(template_files.index(template) + 1) if template in template_files else 0)
if template_select and template_select != "(none)":
    template = template_select
    try:
        st.sidebar.image(str(Path(template)), caption="Selected template", use_column_width=True)
    except Exception:
        st.sidebar.write(f"Template {template} found but could not preview")

st.sidebar.markdown("Upload icons (optional)")
u_mcq = st.sidebar.file_uploader("mcq option icon (mcqoption.png)", type=['png'], key='mcq')
u_image = st.sidebar.file_uploader("question icon (image.png)", type=['png'], key='image')
u_mail = st.sidebar.file_uploader("mail icon (mailicon.png)", type=['png'], key='mail')
u_web = st.sidebar.file_uploader("website icon (websiteicon.png)", type=['png'], key='web')

def _save_uploaded_icon(uploaded, target_name):
    if uploaded is not None:
        path = Path.cwd() / target_name
        with open(path, 'wb') as fh:
            fh.write(uploaded.getbuffer())
        return str(path)
    return None

_save_uploaded_icon(u_mcq, 'mcqoption.png')
_save_uploaded_icon(u_image, 'image.png')
_save_uploaded_icon(u_mail, 'mailicon.png')
_save_uploaded_icon(u_web, 'websiteicon.png')

# Auto-preview toggle
auto_preview = st.sidebar.checkbox("Auto preview (regenerate on change)", value=True)


def _generate_and_show():
    out_dir = Path('streamlit_out')
    out_dir.mkdir(exist_ok=True)
    safe = ''.join(c for c in str(row.get('id') or row.get('question') or '') if c.isalnum() or c in (' ', '_', '-')).rstrip()
    out_path = out_dir / f"preview_row{int(row_index)}_{safe}.png"

    # Build layout overrides dict
    layout_overrides = {
        'header_text': header_text,
        'header_font_size': int(header_font_size),
        'header_color': _hex_to_rgb_tuple(header_color_hex),
        'header_bold': bool(header_bold),
        'header_underline': bool(header_underline),
        'padding_x': int(padding_x),
        'icon_size': int(icon_size),
        'option_gap': int(option_gap),
        'reserved_bottom': int(reserved_bottom),
        'mcq_icon_h_pct': float(mcq_icon_h_pct),
        'option_text_shift_pct': float(option_text_shift_pct),
        'option_text_nudge': int(option_text_nudge),
    'hide_meta': bool(hide_meta),
    'email_emoji': email_emoji,
    'phone_emoji': phone_emoji,
    # pass raw meta_lines (may contain placeholders like {id}, {caption}, {email}, {phone})
    'meta_text': meta_lines,
        'meta_font_size': int(meta_font_size),
        'meta_color': _hex_to_rgb_tuple(meta_color_hex),
        'meta_align': meta_align,
        'meta_bold': meta_bold,
        'meta_underline': meta_underline,
        'meta_bottom_offset': 120,
        'answer_offset_from_bottom': int(answer_offset),
    }

    # include emoji settings in presets when saving; ensure they are present in session_state
    # (they will be persisted since we included keys list earlier)

    compose_image(template if Path(template).exists() else None, str(out_path), row, font_path=(font or None), font_size=font_size, transparent=transparent, light_bg=light_bg, no_bg=no_bg, debug=False, layout_overrides=layout_overrides)
    st.image(str(out_path), caption="Generated preview")
    with open(out_path, 'rb') as fh:
        st.download_button(label="Download image", data=fh, file_name=out_path.name, mime="image/png")


if auto_preview:
    # regenerate on every change
    _generate_and_show()
else:
    if st.button("Generate preview"):
        _generate_and_show()
