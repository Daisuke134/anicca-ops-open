#!/usr/bin/env python3
"""Render a 2-slide Copia-format TikTok slideshow (1080x1920 true JPEG).

Format copied from GAP-TO-WINNERS TikTok row (Copia one-hook two-slide slideshow,
https://superwall.com/blog/copy-this-strategy-itll-blow-up-your-app):
  - 01.jpg: One-sentence relatable hard-day hook + subtle swipe cue
  - 02.jpg: Real Anicca app / Lock Screen screenshot fitted cleanly to 1080x1920 JPEG

Usage:
  python3 team/scripts/tiktok_copia_slides.py \
      --hook "朝起きた瞬間から、\nもう疲れている日。" \
      --sub "スマホを開く前に、\nこれだけ目に留まればいい。" \
      --demo marketing/anicca/aso/lockscreen-first3-2026-12-02/ja/01-lock-screen-ja.png \
      --out-dir assets/tiktok/copia-2026-12-02/anicca_buddha
"""
from __future__ import annotations

import argparse
import json
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
FONT_BOLD = "/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc"
FONT_REG = "/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc"
if not os.path.exists(FONT_BOLD):
    FONT_BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
    FONT_REG = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"


def load_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size, index=0)


NO_LINE_START = set("、。！？）」』・,.")


def wrap(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, maxw: int) -> list[str]:
    out: list[str] = []
    for para in text.replace("\\n", "\n").split("\n"):
        cur = ""
        for ch in para:
            if draw.textlength(cur + ch, font=font) <= maxw or (cur and ch in NO_LINE_START):
                cur += ch
            else:
                if cur:
                    out.append(cur)
                cur = ch
        if cur:
            out.append(cur)
    return out


def render_hook_slide(hook: str, sub: str, swipe_cue: str, theme: str = "dawn") -> Image.Image:
    if theme == "dusk":
        top, bot, glow, ink, sub_ink, cue_ink = (
            (32, 40, 56),
            (18, 22, 34),
            (78, 96, 132),
            (244, 246, 250),
            (188, 198, 214),
            (152, 168, 194),
        )
    else:
        top, bot, glow, ink, sub_ink, cue_ink = (
            (238, 233, 224),
            (214, 222, 226),
            (255, 252, 246),
            (38, 44, 48),
            (92, 102, 108),
            (108, 120, 126),
        )

    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / max(H - 1, 1)
        color = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        d.line([(0, y), (W, y)], fill=color)

    blob = Image.new("L", (W, H), 0)
    ImageDraw.Draw(blob).ellipse([W * 0.12, H * 0.12, W * 0.92, H * 0.56], fill=95)
    blob = blob.filter(ImageFilter.GaussianBlur(170))
    img = Image.composite(Image.new("RGB", (W, H), glow), img, blob)
    d = ImageDraw.Draw(img)

    f_hook = load_font(FONT_BOLD, 78)
    f_sub = load_font(FONT_REG, 46)
    f_cue = load_font(FONT_BOLD, 40)

    hook_rows = wrap(d, hook, f_hook, 880)
    sub_rows = wrap(d, sub, f_sub, 840) if sub else []

    hook_lh = 118
    sub_lh = 72
    gap = 64 if sub_rows else 0
    total_h = len(hook_rows) * hook_lh + gap + len(sub_rows) * sub_lh
    y = (H - total_h) // 2 - 40

    for row in hook_rows:
        tw = d.textlength(row, font=f_hook)
        d.text(((W - tw) / 2, y), row, font=f_hook, fill=ink)
        y += hook_lh

    if sub_rows:
        y += gap
        for row in sub_rows:
            tw = d.textlength(row, font=f_sub)
            d.text(((W - tw) / 2, y), row, font=f_sub, fill=sub_ink)
            y += sub_lh

    if swipe_cue:
        tw = d.textlength(swipe_cue, font=f_cue)
        d.text(((W - tw) / 2, H - 240), swipe_cue, font=f_cue, fill=cue_ink)

    return img


def render_demo_slide(demo_path: str) -> Image.Image:
    src = Image.open(demo_path).convert("RGB")
    sw, sh = src.size
    # Scale to fit height=1920 cleanly so headline + Lock Screen widget stay uncropped
    scale = min(W / sw, H / sh)
    nw = max(1, int(round(sw * scale)))
    nh = max(1, int(round(sh * scale)))
    resized = src.resize((nw, nh), Image.Resampling.LANCZOS)

    # Seamless edge-matched canvas so horizontal padding matches the vertical gradient
    canvas = Image.new("RGB", (W, H))
    cd = ImageDraw.Draw(canvas)
    for y in range(H):
        sy = min(nh - 1, max(0, int(round((y - (H - nh) / 2)))))
        left_rgb = resized.getpixel((0, sy))
        right_rgb = resized.getpixel((nw - 1, sy))
        avg = tuple((left_rgb[c] + right_rgb[c]) // 2 for c in range(3))
        cd.line([(0, y), (W, y)], fill=avg)

    ox = (W - nw) // 2
    oy = (H - nh) // 2
    canvas.paste(resized, (ox, oy))
    return canvas


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--hook", required=True)
    p.add_argument("--sub", default="")
    p.add_argument("--swipe-cue", default="スワイプ →")
    p.add_argument("--theme", choices=["dawn", "dusk"], default="dawn")
    p.add_argument("--demo", required=True, help="path to real Anicca app screenshot")
    p.add_argument("--out-dir", required=True)
    args = p.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    p1 = os.path.join(args.out_dir, "01.jpg")
    p2 = os.path.join(args.out_dir, "02.jpg")

    s1 = render_hook_slide(args.hook, args.sub, args.swipe_cue, theme=args.theme)
    s2 = render_demo_slide(args.demo)
    s1.save(p1, format="JPEG", quality=92, optimize=True)
    s2.save(p2, format="JPEG", quality=92, optimize=True)

    meta = []
    for path in (p1, p2):
        im = Image.open(path)
        meta.append({
            "path": path,
            "format": im.format,
            "size": list(im.size),
            "bytes": os.path.getsize(path),
        })
    print(json.dumps({"slides": meta}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
