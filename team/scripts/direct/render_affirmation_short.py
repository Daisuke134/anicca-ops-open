#!/usr/bin/env python3
"""Render a two-slide EN affirmation YouTube Short (1080x1920, 30fps, 15s).

Format copied from the Copia growth playbook (superwall.com/blog/copy-this-strategy):
a time-sensitive hook frame, then the affirmations frame with a casual app mention.
"Two frames. Text overlay. No fancy production." Matches the existing
assets/youtube/EN-WIDGET-*.mp4 spec (1080x1920 / 30fps / h264+aac / ~15s).

  python3 render_affirmation_short.py --out assets/youtube/YT-DEC01-AM.mp4 \
      --label "BEFORE DEC 1 ENDS" --hook "If you see this before December..." \
      --line "I am allowed to start again." --line "Today, I choose calm." --line "The day is not against me."

  # or pass a spec JSON: --spec spec.json  (dict with label/hook/lines/footer)
"""
import argparse, json, os, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
FPS = 30
DUR = 15.0
FADE = 0.8
SPLIT = 5.0  # slide1 visible for SPLIT seconds, then crossfade

BG_TOP = (14, 14, 26)
BG_BOT = (30, 19, 48)
ACCENT = (232, 195, 122)
WHITE = (245, 243, 238)
MUTED = (150, 146, 160)


def _find_font(candidates):
    for p in candidates:
        if os.path.exists(p):
            return p
    raise SystemExit("no usable font found")


BOLD = _find_font([
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
])
REG = _find_font([
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
])


def font(path, size):
    return ImageFont.truetype(path, size)


def gradient_bg():
    img = Image.new("RGB", (W, H), BG_TOP)
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / (H - 1)
        c = tuple(int(BG_TOP[i] + (BG_BOT[i] - BG_TOP[i]) * t) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)
    # soft radial glow behind the centre text
    glow = Image.new("L", (W, H), 0)
    gd = ImageDraw.Draw(glow)
    cx, cy, r = W // 2, int(H * 0.42), 620
    for i in range(r, 0, -8):
        a = int(26 * (1 - i / r))
        gd.ellipse([cx - i, cy - i, cx + i, cy + i], fill=a)
    accent_layer = Image.new("RGB", (W, H), ACCENT)
    img = Image.composite(accent_layer, img, glow.point(lambda v: min(v, 26)))
    return img


def wrap(draw, text, fnt, max_w):
    """Wrap text on words within max_w, honouring explicit newlines."""
    out = []
    for para in text.split("\n"):
        words = para.split()
        if not words:
            out.append("")
            continue
        line = words[0]
        for w in words[1:]:
            if draw.textlength(line + " " + w, font=fnt) <= max_w:
                line += " " + w
            else:
                out.append(line)
                line = w
        out.append(line)
    return out


def tracked(draw, xy, text, fnt, fill, spacing=6, anchor_center_x=None):
    """Draw letter-spaced text. If anchor_center_x given, centre around it."""
    widths = [draw.textlength(ch, font=fnt) for ch in text]
    total = sum(widths) + spacing * (len(text) - 1)
    x, y = xy
    if anchor_center_x is not None:
        x = anchor_center_x - total / 2
    for ch, w in zip(text, widths):
        draw.text((x, y), ch, font=fnt, fill=fill)
        x += w + spacing


def draw_centered_block(draw, lines, fnt, fill, top, line_gap, max_w):
    y = top
    for ln in lines:
        w = draw.textlength(ln, font=fnt)
        draw.text(((W - w) / 2, y), ln, font=fnt, fill=fill)
        y += fnt.size + line_gap
    return y


def slide_hook(label, hook):
    img = gradient_bg()
    d = ImageDraw.Draw(img)
    tracked(d, (0, 230), "ANICCA · DAILY AFFIRMATION", font(REG, 30), MUTED,
            spacing=5, anchor_center_x=W // 2)

    f = font(BOLD, 86)
    lines = wrap(d, hook, f, max_w=W - 180)
    block_h = len(lines) * (f.size + 26)
    top = int(H * 0.40 - block_h / 2)
    draw_centered_block(d, lines, f, WHITE, top, 26, W - 180)

    # pill badge
    bf = font(BOLD, 40)
    tw = d.textlength(label, font=bf)
    pad_x, pad_y = 44, 26
    bw, bh = tw + pad_x * 2, bf.size + pad_y * 2
    bx, by = (W - bw) / 2, H - 430
    d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=bh // 2, fill=ACCENT)
    d.text((bx + pad_x, by + pad_y - 4), label, font=bf, fill=(20, 14, 30))

    # small down chevron hint
    d.text((W / 2 - 10, H - 300), "▾", font=font(BOLD, 64), fill=MUTED)
    return img


def slide_affirm(label, lines, footer):
    img = gradient_bg()
    d = ImageDraw.Draw(img)
    tracked(d, (0, 230), label.upper(), font(REG, 30), ACCENT,
            spacing=5, anchor_center_x=W // 2)
    d.text((0, 300), "", font=font(REG, 10), fill=WHITE)

    head = font(BOLD, 54)
    hw = d.textlength("SAY THESE · SLOWLY", font=head)
    d.text(((W - hw) / 2, 380), "SAY THESE · SLOWLY", font=head, fill=MUTED)

    lf = font(BOLD, 72)
    max_w = W - 300
    gap_between = 56
    line_gap = 14

    # pre-wrap every affirmation and measure the whole block for vertical centering
    blocks = [wrap(d, ln, lf, max_w) for ln in lines]
    block_h = sum(len(b) * (lf.size + line_gap) for b in blocks) + gap_between * (len(blocks) - 1)
    y = int(H * 0.50 - block_h / 2)

    for b in blocks:
        bh = len(b) * (lf.size + line_gap) - line_gap
        # accent quote bar spanning this affirmation
        d.rounded_rectangle([W / 2 - max_w / 2 - 46, y + 4, W / 2 - max_w / 2 - 34, y + bh],
                            radius=6, fill=ACCENT)
        for wl in b:
            w = d.textlength(wl, font=lf)
            d.text(((W - w) / 2, y), wl, font=lf, fill=WHITE)
            y += lf.size + line_gap
        y += gap_between - line_gap

    ff = font(REG, 40)
    fw = d.textlength(footer, font=ff)
    d.text(((W - fw) / 2, H - 300), footer, font=ff, fill=MUTED)
    return img


def compose(s1, s2, out):
    with tempfile.TemporaryDirectory() as td:
        p1, p2 = os.path.join(td, "s1.png"), os.path.join(td, "s2.png")
        s1.save(p1); s2.save(p2)
        filt = (
            f"[0:v]scale={W}:{H},setsar=1,fps={FPS},format=yuv420p[a];"
            f"[1:v]scale={W}:{H},setsar=1,fps={FPS},format=yuv420p[b];"
            f"[a][b]xfade=transition=fade:duration={FADE}:offset={SPLIT}[v]"
        )
        cmd = [
            "ffmpeg", "-y", "-loop", "1", "-t", str(DUR), "-i", p1,
            "-loop", "1", "-t", str(DUR), "-i", p2,
            "-f", "lavfi", "-t", str(DUR), "-i", "anullsrc=r=48000:cl=stereo",
            "-filter_complex", filt, "-map", "[v]", "-map", "2:a",
            "-t", str(DUR), "-r", str(FPS),
            "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
            out,
        ]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            print(r.stderr[-2000:], file=sys.stderr)
            raise SystemExit("ffmpeg failed")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", help="JSON {label,hook,lines[],footer,label2}")
    ap.add_argument("--out", required=True)
    ap.add_argument("--label", default="BEFORE TOMORROW ENDS")
    ap.add_argument("--label2", default="ANICCA AFFIRMATIONS")
    ap.add_argument("--hook", default="Repeat these 3 lines before the day ends.")
    ap.add_argument("--line", action="append", default=[])
    ap.add_argument("--footer", default="from the Anicca app")
    a = ap.parse_args()
    if a.spec:
        s = json.load(open(a.spec))
        a.label = s.get("label", a.label)
        a.label2 = s.get("label2", a.label2)
        a.hook = s.get("hook", a.hook)
        a.line = s.get("lines", a.line)
        a.footer = s.get("footer", a.footer)
    if not a.line:
        raise SystemExit("need at least one --line")
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    s1 = slide_hook(a.label, a.hook)
    s2 = slide_affirm(a.label2, a.line, a.footer)
    compose(s1, s2, a.out)
    print("WROTE", a.out)


if __name__ == "__main__":
    main()
