#!/usr/bin/env python3
"""
generate_posts.py

Fill an image template (JPG/PNG) with MCQ questions from a CSV and output ready-to-post images.

CSV format (header): id,question,option_a,option_b,option_c,option_d,answer(optional),caption(optional)

Options added: --transparent (preserve transparency, save PNG) and --light-bg (apply very light semi-transparent white overlay and save PNG)
"""
import argparse
import csv
import os
import re
from PIL import Image, ImageDraw, ImageFont


def load_font(font_path, size):
    try:
        if font_path and os.path.isfile(font_path):
            return ImageFont.truetype(font_path, size)
        try:
            return ImageFont.truetype("arial.ttf", size)
        except Exception:
            return ImageFont.load_default()
    except Exception:
        return ImageFont.load_default()


def load_nice_font(font_path, size):
    """Try to load a nicer-looking UI font; fall back to load_font behavior."""
    # If user provided a font, prefer that
    if font_path and os.path.isfile(font_path):
        try:
            return ImageFont.truetype(font_path, size)
        except Exception:
            pass
    candidates = [
        "segoeui.ttf",
        "Segoe UI.ttf",
        "Inter-Regular.ttf",
        "Calibri.ttf",
        "DejaVuSans.ttf",
        "arial.ttf",
    ]
    for fam in candidates:
        try:
            return ImageFont.truetype(fam, size)
        except Exception:
            continue
    return ImageFont.load_default()


def create_default_template(path, size=(1080, 1080), bg_color=(30, 40, 60), transparent=False):
    mode = "RGBA" if transparent else "RGB"
    bg = (0, 0, 0, 0) if transparent else bg_color
    img = Image.new(mode, size, color=bg)
    draw = ImageDraw.Draw(img)
    band_h = int(size[1] * 0.18)
    band_fill = (255, 204, 0, 220) if transparent else (255, 204, 0)
    draw.rectangle([0, 0, size[0], band_h], fill=band_fill)
    footer_fill = (20, 25, 35, 200) if transparent else (20, 25, 35)
    draw.rectangle([0, size[1] - 80, size[0], size[1]], fill=footer_fill)
    f = load_font(None, 36)
    text_fill = (0, 0, 0, 255) if transparent else (10, 10, 10)
    draw.text((20, 20), "Quiz Time", font=f, fill=text_fill)
    if transparent:
        img.save(path, format='PNG')
    else:
        img.save(path, quality=95)
    return path


def wrap_text(text, font, draw, max_width):
    words = text.split()
    lines = []
    cur = ""
    for w in words:
        test = cur + (" " if cur else "") + w
        bbox = draw.textbbox((0, 0), test, font=font)
        w_px = bbox[2] - bbox[0]
        if w_px <= max_width:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def read_csv(path):
    def normalize_key(k: str) -> str:
        if k is None:
            return k
        nk = ''.join(c if c.isalnum() else '_' for c in k).lower()
        nk = nk.replace('optiona', 'option_a').replace('optionb', 'option_b').replace('optionc', 'option_c').replace('optiond', 'option_d')
        return nk

    out_rows = []
    with open(path, newline='', encoding='utf-8') as fh:
        reader = csv.DictReader(fh)
        for r in reader:
            nr = {}
            for k, v in r.items():
                nk = normalize_key(k)
                nr[nk] = v
            out_rows.append(nr)
    return out_rows


def compose_image(template_path, out_path, qrow, font_path=None, font_size=36, transparent=False, light_bg=False, no_bg=False, debug=False, layout_overrides=None):
    # Load template
    if template_path and os.path.isfile(template_path):
        base = Image.open(template_path)
        has_alpha = base.mode in ("RGBA", "LA") or (base.info.get("transparency") is not None)
        img = base.convert("RGBA") if (transparent or light_bg or has_alpha or no_bg) else base.convert("RGB")
    else:
        template_path = out_path + ("_default_template.png" if (transparent or light_bg) else "_default_template.jpg")
        create_default_template(template_path, transparent=(transparent or light_bg))
        img = Image.open(template_path).convert("RGBA") if (transparent or light_bg) else Image.open(template_path).convert("RGB")

    w, h = img.size

    # overlay
    if light_bg and not no_bg:
        overlay_alpha = 20
        overlay = Image.new("RGBA", (w, h), (255, 255, 255, overlay_alpha))
        img = Image.alpha_composite(img.convert("RGBA"), overlay)

    draw = ImageDraw.Draw(img)

    # question uses a nicer UI font when available
    qfont = load_nice_font(font_path, int(font_size * 1.3))
    # make options slightly larger per user request and use the nicer font
    ofont = load_nice_font(font_path, max(12, int(font_size * 1.1)))
    # slightly larger default meta font for better readability
    meta_font = load_font(font_path, 28)
    # increase answer key font size (based on base font) and use nice font
    meta_font_small = load_nice_font(font_path, max(14, int(font_size * 0.6 * 1.2)))

    # layout overrides (optional dict) — allow callers (e.g., streamlit) to tweak sizes/positions
    def _lo(key, default):
        return (layout_overrides.get(key) if (layout_overrides and key in layout_overrides) else default)

    padding_x = _lo('padding_x', 60)
    # move content slightly upward by default; can be overridden
    shift_up = _lo('shift_up', int(h * 0.03))  # ~3% of image height
    # content_push_down: allow pushing question/options block down slightly when desired
    content_push_down = _lo('content_push_down', int(h * 0.04))  # push content down by ~4% of height
    y = max(12, int(h * 0.12) - shift_up + content_push_down)
    content_w = w - padding_x * 2

    # contrast (decide default text color for options/metadata)
    try:
        lum_img = img.convert("RGB").convert("L")
        small = lum_img.resize((16, 16))
        pixels = list(small.getdata())
        avg_lum = sum(pixels) / len(pixels)
    except Exception:
        avg_lum = 255
    text_rgb = (255, 255, 255) if avg_lum < 130 else (0, 0, 0)
    text_fill = (*text_rgb, 255) if img.mode == "RGBA" else text_rgb
    opt_text_fill = text_fill
    # accent color used elsewhere (contact/footer) remains as before
    accent_rgb = (37, 150, 190)
    # question color: use plain black for the question text per user request
    question_rgb = (84, 89, 99)  # keep as the option color
    q_fill = (0, 0, 0, 255) if img.mode == "RGBA" else (0, 0, 0)
    opt_text_fill = (*question_rgb, 255) if img.mode == "RGBA" else question_rgb
    stroke_rgb = (255, 255, 255) if text_rgb == (0, 0, 0) else (0, 0, 0)
    stroke_fill = (*stroke_rgb, 255) if img.mode == "RGBA" else stroke_rgb
    stroke_w = max(1, int(font_size / 12))

    # Top header: draw 'MCQ' centered at very top (size/color customizable)
    try:
        header_font_size = _lo('header_font_size', max(48, int(font_size * 2)))
        header_font = load_nice_font(font_path, int(header_font_size))
        header_txt = _lo('header_text', "MCQ")
        header_color = _lo('header_color', (83, 176, 243))
        header_bold = bool(_lo('header_bold', False))
        header_underline = bool(_lo('header_underline', False))
        hb = draw.textbbox((0, 0), header_txt, font=header_font)
        hw = hb[2] - hb[0]
        hx = (w - hw) / 2
        hy = 12
        # emulate bold by overdrawing with small offsets
        if header_bold:
            offsets = [(-1, 0), (0, 0), (1, 0)]
        else:
            offsets = [(0, 0)]
        for ox, oy in offsets:
            try:
                draw.text((hx + ox, hy + oy), header_txt, font=header_font, fill=header_color)
            except Exception:
                draw.text((hx, hy), header_txt, font=header_font, fill=header_color)
        # underline if requested
        if header_underline:
            try:
                tb = draw.textbbox((hx, hy), header_txt, font=header_font)
                underline_y = tb[3] + 6
                draw.line((hx, underline_y, hx + hw, underline_y), fill=header_color, width=max(1, int(header_font_size / 18)))
            except Exception:
                pass
    except Exception:
        pass

    # draw icon before the question: prefer custom image 'image.png' if present
    # make the question icon larger per user request (overridable)
    icon_size = _lo('icon_size', max(64, int(font_size * 2.4)))
    icon_x = padding_x
    icon_y = y
    custom_icon_path = os.path.join(os.getcwd(), "image.png")
    if os.path.isfile(custom_icon_path):
        try:
            icon_img = Image.open(custom_icon_path).convert("RGBA")
            # resize preserving aspect ratio
            icon_img.thumbnail((icon_size, icon_size), Image.LANCZOS)
            # compute paste coordinates (center within slot)
            iw, ih = icon_img.size
            paste_x = icon_x + (icon_size - iw) // 2
            paste_y = icon_y + (icon_size - ih) // 2
            img.paste(icon_img, (paste_x, paste_y), icon_img)
        except Exception:
            # fallback to drawn circle if image fails
            accent = (24, 24, 24, 255) if img.mode == "RGBA" else (24, 24, 24)
            draw.ellipse([icon_x, icon_y, icon_x + icon_size, icon_y + icon_size], fill=accent)
            qmark_font = load_nice_font(font_path, max(14, int(icon_size * 0.6)))
            qm = "Q"
            try:
                qb = draw.textbbox((0, 0), qm, font=qmark_font)
                qw = qb[2] - qb[0]
                qh = qb[3] - qb[1]
                qmx = icon_x + (icon_size - qw) / 2
                qmy = icon_y + (icon_size - qh) / 2 - 2
                draw.text((qmx, qmy), qm, font=qmark_font, fill=(255, 255, 255))
            except Exception:
                pass
    else:
        # drawn fallback icon (slightly less-black)
        accent = (24, 24, 24, 255) if img.mode == "RGBA" else (24, 24, 24)
        draw.ellipse([icon_x, icon_y, icon_x + icon_size, icon_y + icon_size], fill=accent)
        qmark_font = load_nice_font(font_path, max(14, int(icon_size * 0.6)))
        qm = "Q"
        try:
            qb = draw.textbbox((0, 0), qm, font=qmark_font)
            qw = qb[2] - qb[0]
            qh = qb[3] - qb[1]
            qmx = icon_x + (icon_size - qw) / 2
            qmy = icon_y + (icon_size - qh) / 2 - 2
            draw.text((qmx, qmy), qm, font=qmark_font, fill=(255, 255, 255))
        except Exception:
            pass

    # start question text to the right of the icon
    qx = padding_x + icon_size + 14
    content_w = w - qx - padding_x
    q_lines = wrap_text(qrow.get("question", ""), qfont, draw, content_w)
    qy = y
    for line in q_lines:
        # draw question text without any stroke/outline so the fill is pure black
        draw.text((qx, qy), line, font=qfont, fill=q_fill)
        lb = draw.textbbox((qx, qy), line, font=qfont)
        qy += (lb[3] - lb[1]) + 6

    # bump y down after the question block (smaller gap to push content up)
    y = qy + 8

    opts = [qrow.get("option_a", ""), qrow.get("option_b", ""), qrow.get("option_c", ""), qrow.get("option_d", "")]
    # reserve extra bottom space for an answer key
    # reduce vertical gap between option boxes by using a small option_gap
    option_gap = _lo('option_gap', 0)
    # Increase reserved bottom space to reduce each option box height (so stacked boxes are closer)
    reserved_bottom = _lo('reserved_bottom', 320)
    box_h = int((h - y - reserved_bottom - (option_gap * 3)) / 4)

    for i, opt in enumerate(opts):
        box_y = y + i * (box_h + option_gap)
        if not no_bg:
            opt_bg = (255, 255, 255, 30) if img.mode == "RGBA" else (255, 255, 255)
            draw.rectangle([padding_x, box_y, w - padding_x, box_y + box_h], fill=opt_bg)

        # place option icon (mcqoption.png) at left of the option box; remove ABCD markers per user request
        tx_x = padding_x + 8
        tx_w = w - padding_x - tx_x
        # render option text in ALL CAPS per user request
        opt_text = (opt or "").upper()
        opt_lines = wrap_text(opt_text, ofont, draw, tx_w)
        # Option icon support: if user provided 'mcqoption.png' paste it before the option text
        mcq_icon_path = os.path.join(os.getcwd(), "mcqoption.png")
        option_icon_used = False
        option_icon_w = 0
        if os.path.isfile(mcq_icon_path):
            try:
                opt_icon = Image.open(mcq_icon_path).convert("RGBA")
                # size to fit option box height (make smaller for a tighter look)
                target_h = max(12, int(box_h * _lo('mcq_icon_h_pct', 0.32)))
                opt_icon.thumbnail((target_h, target_h), Image.LANCZOS)
                iw, ih = opt_icon.size
                paste_x = tx_x
                paste_y = box_y + (box_h - ih) // 2
                img.paste(opt_icon, (paste_x, paste_y), opt_icon)
                option_icon_used = True
                option_icon_w = iw + 8
                # move text start after the pasted icon
                tx_text_x = tx_x + option_icon_w
            except Exception:
                option_icon_used = False
                tx_text_x = tx_x
        else:
            tx_text_x = tx_x
        # vertically center the option text block inside the option box
        total_text_h = 0
        for line in opt_lines:
            bb = draw.textbbox((0, 0), line, font=ofont)
            total_text_h += (bb[3] - bb[1])
        total_text_h += max(0, (len(opt_lines) - 1) * 1)
        # shift option text slightly inside the option box for tighter look (pct of box_h)
        option_text_shift = max(0, int(box_h * _lo('option_text_shift_pct', 0.06)))
        # tiny downward nudge to move text a bit lower for visual balance
        option_text_nudge = _lo('option_text_nudge', 2)
        ty = max(box_y + 4, box_y + (box_h - total_text_h) // 2 - option_text_shift) + option_text_nudge
        # tx_text_x is already computed above
        if debug:
            print(f"DEBUG option {i}: raw='{opt}' tx_x={tx_x} tx_w={tx_w} box_y={box_y} box_h={box_h} opt_lines={opt_lines}")
        for line in opt_lines:
            try:
                draw.text((tx_text_x, ty), line, font=ofont, fill=opt_text_fill, stroke_width=stroke_w, stroke_fill=stroke_fill)
            except TypeError:
                draw.text((tx_text_x, ty), line, font=ofont, fill=opt_text_fill)
            lb = draw.textbbox((tx_x, ty), line, font=ofont)
            ty += (lb[3] - lb[1]) + 1

    # metadata at bottom — rich rendering: allow multiple lines, alignment, bold, underline
    if not _lo('hide_meta', False):
        meta_text = _lo('meta_text', f"Q: {qrow.get('id', '')}")
        meta_fill = _lo('meta_color', ((*accent_rgb, 255) if img.mode == "RGBA" else accent_rgb))
        meta_font_size = _lo('meta_font_size', None)
        if meta_font_size:
            meta_font = load_font(font_path, int(meta_font_size))
        meta_lines = meta_text.splitlines()
        meta_align = _lo('meta_align', 'left')  # 'left' | 'center' | 'right'
        meta_bold = bool(_lo('meta_bold', False))
        meta_underline = bool(_lo('meta_underline', False))
        # start y from bottom offset and draw upwards
        line_spacing = int((meta_font.size if hasattr(meta_font, 'size') else meta_font_size or 18) * 1.1)
        meta_bottom_offset = int(_lo('meta_bottom_offset', 120))
        # draw each line from top to bottom of the meta block
        meta_y_base = h - meta_bottom_offset - shift_up

        # helper to safely format meta lines with available row keys
        class _MissingDefault(dict):
            def __missing__(self, key):
                return ""

        # prepare contact replacements from common field names
        email_val = (qrow.get('email') or qrow.get('e_mail') or qrow.get('mail') or qrow.get('contact') or "")
        phone_val = (qrow.get('phone') or qrow.get('mobile') or qrow.get('phone_no') or qrow.get('contact_phone') or "")

        def _looks_like_email(s: str) -> bool:
            return bool(re.search(r"\S+@\S+\.\S+", s))

        def _looks_like_phone(s: str) -> bool:
            # simple heuristic: contains digits and length >=7
            digits = re.sub(r"[^0-9]", "", s)
            return len(digits) >= 7

        try:
            for idx, mline in enumerate(meta_lines):
                # allow placeholders in meta like {id}, {caption}, {email}, {phone}
                formatted = ""
                try:
                    fm = _MissingDefault({**{k: (v or '') for k, v in qrow.items()}, 'id': qrow.get('id',''), 'caption': qrow.get('caption',''), 'email': email_val or '', 'phone': phone_val or ''})
                    formatted = str(mline).format_map(fm)
                except Exception:
                    formatted = str(mline)

                # Instead of prefixing emojis, try to place small icons before email/phone lines.
                trimmed = formatted.strip()
                email_icon_path = _lo('email_icon_path', os.path.join(os.getcwd(), 'mailicon.png'))
                phone_icon_path = _lo('phone_icon_path', os.path.join(os.getcwd(), 'phoneicon.png'))
                used_icon = None
                icon_w = 0
                icon_gap = 6
                # detect email/phone and prefer an icon if available
                if trimmed:
                    if _looks_like_email(trimmed):
                        if email_icon_path and os.path.isfile(email_icon_path):
                            try:
                                icon_img = Image.open(email_icon_path).convert('RGBA')
                                # size the icon to meta font height
                                target_h = max(12, int((meta_font.size if hasattr(meta_font, 'size') else 18)))
                                icon_img.thumbnail((target_h, target_h), Image.LANCZOS)
                                used_icon = icon_img
                            except Exception:
                                used_icon = None
                    elif _looks_like_phone(trimmed):
                        if phone_icon_path and os.path.isfile(phone_icon_path):
                            try:
                                icon_img = Image.open(phone_icon_path).convert('RGBA')
                                target_h = max(12, int((meta_font.size if hasattr(meta_font, 'size') else 18)))
                                icon_img.thumbnail((target_h, target_h), Image.LANCZOS)
                                used_icon = icon_img
                            except Exception:
                                used_icon = None

                ly = meta_y_base + idx * line_spacing
                # compute text width and optionally include icon width
                text_bbox = draw.textbbox((0, 0), formatted, font=meta_font)
                text_w = text_bbox[2] - text_bbox[0]
                icon_w = 0
                if used_icon is not None:
                    iw, ih = used_icon.size
                    icon_w = iw + icon_gap

                total_w = icon_w + text_w
                if meta_align == 'center':
                    mx = (w - total_w) / 2
                elif meta_align == 'right':
                    mx = w - padding_x - total_w
                else:
                    mx = padding_x

                # draw icon if available (paste into the image)
                if used_icon is not None:
                    try:
                        # vertically center icon with text baseline
                        icon_x = int(mx)
                        icon_y = int(ly + max(0, (line_spacing - used_icon.size[1]) // 2))
                        img.paste(used_icon, (icon_x, icon_y), used_icon)
                    except Exception:
                        pass

                # text start after icon (if any)
                text_x = mx + icon_w

                # emulate bold
                if meta_bold:
                    offsets = [(-1, 0), (0, 0), (1, 0)]
                else:
                    offsets = [(0, 0)]
                for ox, oy in offsets:
                    try:
                        draw.text((text_x + ox, ly + oy), formatted, font=meta_font, fill=meta_fill)
                    except Exception:
                        draw.text((text_x, ly), formatted, font=meta_font, fill=meta_fill)

                if meta_underline:
                    try:
                        tb = draw.textbbox((text_x, ly), formatted, font=meta_font)
                        underline_y = tb[3] + 4
                        draw.line((text_x, underline_y, text_x + (tb[2] - tb[0]), underline_y), fill=meta_fill, width=max(1, int((meta_font.size if hasattr(meta_font, 'size') else meta_font_size or 18) / 18)))
                    except Exception:
                        pass
        except Exception:
            # fallback to a single-line draw
            try:
                draw.text((padding_x, meta_y_base), meta_text, font=meta_font, fill=meta_fill)
            except Exception:
                draw.text((padding_x, meta_y_base), meta_text, font=meta_font, fill=accent_rgb)

    # draw a very simple plain text 'Answer: ...' instead of badge/boxes
    answer_val = (qrow.get('answer') or qrow.get('ans') or qrow.get('Answer') or "").strip()
    if answer_val:
        answer_value = str(answer_val).upper()
        label_text = f"Answer: {answer_value}"

        ans_font = load_nice_font(font_path, max(14, int(font_size * 0.9)))
        tb = draw.textbbox((0, 0), label_text, font=ans_font)
        tw = tb[2] - tb[0]
        th = tb[3] - tb[1]

        # place at bottom-right where the badge used to be, but keep above contact block
        an_x = w - padding_x - tw
        an_y = max(8, h - _lo('answer_offset_from_bottom', 220) - shift_up)

        # neutral text color (black or white) chosen earlier
        simple_fill = (*text_rgb, 255) if img.mode == 'RGBA' else text_rgb
        draw.text((an_x, an_y), label_text, font=ans_font, fill=simple_fill)

    # save composed image to out_path (caller expects compose_image to write the file)
    try:
        out_dir = os.path.dirname(out_path)
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
        # choose PNG when the image has alpha or caller requested PNG-like modes
        if (img.mode == 'RGBA') or str(out_path).lower().endswith('.png'):
            img.save(out_path, format='PNG')
        else:
            # JPEG path
            img = img.convert('RGB')
            img.save(out_path, quality=95)
    except Exception as e:
        # Avoid crashing the caller; print error for debugging
        print("Failed to save image:", e)


def main():
    parser = argparse.ArgumentParser(description="Generate Instagram MCQ posts from CSV + template")
    parser.add_argument("--csv", required=True, help="CSV file with questions")
    parser.add_argument("--template", help="Path to image template (JPG/PNG). Optional.")
    parser.add_argument("--outdir", default="output", help="Output directory")
    parser.add_argument("--font", help="Path to a .ttf font to use (optional)")
    parser.add_argument("--font-size", type=int, default=32, help="Base font size")
    parser.add_argument("--transparent", action="store_true", help="Produce PNG output with transparent background when possible")
    parser.add_argument("--light-bg", dest="light_bg", action="store_true", help="Apply an extremely light semi-transparent white background and save PNG")
    parser.add_argument("--no-bg", dest="no_bg", action="store_true", help="Do not draw background boxes or overlays; draw only text over the template")
    parser.add_argument("--debug", action="store_true", help="Print debug info about parsed options and positions")
    args = parser.parse_args()

    os.makedirs(args.outdir, exist_ok=True)
    rows = read_csv(args.csv)
    if not rows:
        print("No rows found in csv")
        return

    for r in rows:
        qid = r.get("id") or (r.get("question") or "")[:20]
        safe = ''.join(c for c in str(qid) if c.isalnum() or c in (' ', '_', '-')).rstrip()
        out_name = f"post_{safe}"
        out_path = os.path.join(args.outdir, out_name + ('.png' if (args.transparent or args.light_bg or args.no_bg) else '.jpg'))
        compose_image(args.template, out_path, r, font_path=args.font, font_size=args.font_size, transparent=args.transparent, light_bg=args.light_bg, no_bg=args.no_bg, debug=args.debug)
        print("Wrote", out_path)


if __name__ == "__main__":
    main()

