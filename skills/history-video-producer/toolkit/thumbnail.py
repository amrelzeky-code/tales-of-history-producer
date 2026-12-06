"""thumbnail.py - make catchy YouTube thumbnails for a Tales of History episode.

    python3 thumbnail.py PROJ [--video FILE] [--words "THE FIRST|MOUNTAIN"] [--badge "2670 BC"]
                              [--side auto|left|right] [--times 120,305.5] [--image hero.png]
                              [--variants 3]
    python3 thumbnail.py PROJ --pick B [--copy-to packages/<slug>/thumbnail.jpg]
                              (after looking at preview_sheet.jpg: make variant B the default)

Writes into PROJ/thumbnail/ (the episode's own video folder):
    thumbnail.jpg          the A variant (1280x720, under 2 MB) - the default upload
    thumbnail_A/B/C.jpg    variants made from different frames / text sides
    preview_sheet.jpg      every variant at full size AND at phone-feed size, to judge readability
    thumbnail.json         what was used (frame times, words, side, scores)

Settings come from the command line, else PROJ/thumbnail.json written by Claude with the script:
    {"words": "NOT A|KING?", "badge": "2670 BC", "times": [312.0], "side": "auto",
     "image": "build/f_alone.png"}
Fallback words: the hook act title in script.json (that is the first chapter name, which already
differs from the episode title).

How a frame is chosen: about 60 frames are sampled from the rendered video (skipping the title card
and the end), each scored on sharpness, contrast, colour and how much "empty" area it has for text.
The best frames that are far apart in time become the variants. Pass --times to force frames.
"""
import argparse, json, os, subprocess, sys, tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

W, H = 1280, 720
CREAM, GOLD, INK = (255, 241, 214), (255, 200, 80), (28, 16, 8)
FONTS = ["C:/Windows/Fonts/impact.ttf", "C:/Windows/Fonts/ariblk.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]


def font(size):
    for f in FONTS:
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def ffprobe_duration(video):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", str(video)], capture_output=True, text=True)
    return float(out.stdout.strip())


def grab(video, t, tmp):
    p = Path(tmp) / f"f_{t:09.2f}.png"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", str(video),
                    "-frames:v", "1", "-vf", f"scale={W}:{H}:flags=lanczos", str(p)], check=True)
    return unbar(Image.open(p).convert("RGB"))


def unbar(img):
    """Remove letterbox / pillarbox bars, then fill 16:9 again by cropping (cover)."""
    a = np.asarray(img.convert("L"), dtype=np.float32)
    rows, cols = a.mean(axis=1), a.mean(axis=0)
    top = next((i for i, v in enumerate(rows) if v > 14), 0)
    bot = next((i for i, v in enumerate(rows[::-1]) if v > 14), 0)
    lef = next((i for i, v in enumerate(cols) if v > 14), 0)
    rig = next((i for i, v in enumerate(cols[::-1]) if v > 14), 0)
    if top + bot > H * 0.5 or lef + rig > W * 0.5:     # a dark frame, not bars
        return img
    img = img.crop((lef, top, img.width - rig, img.height - bot))
    s = max(W / img.width, H / img.height)
    img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    x0, y0 = (img.width - W) // 2, (img.height - H) // 2
    return img.crop((x0, y0, x0 + W, y0 + H))


def edge_map(img):
    g = np.asarray(img.convert("L").resize((320, 180)), dtype=np.float32)
    gx = np.abs(np.diff(g, axis=1))[:-1, :]
    gy = np.abs(np.diff(g, axis=0))[:, :-1]
    return gx + gy


def score(img):
    a = np.asarray(img.resize((320, 180)), dtype=np.float32)
    e = edge_map(img)
    sharp = float(np.percentile(e, 95))
    lum = a.mean(axis=2)
    contrast = float(lum.std())
    rg, yb = a[..., 0] - a[..., 1], 0.5 * (a[..., 0] + a[..., 1]) - a[..., 2]
    colour = float(np.hypot(rg.std(), yb.std()) + 0.3 * np.hypot(rg.mean(), yb.mean()))
    bright = float(lum.mean())
    h, w = e.shape
    # text box = upper 70% of the left or right 55%; it should be calm so the words read
    box = lambda side: e[: int(h * 0.7), : int(w * 0.55)] if side == "left" else e[: int(h * 0.7), int(w * 0.45):]
    bl, br = float(box("left").mean()), float(box("right").mean())
    side = "left" if bl < br else "right"
    calm = 1 - min(min(bl, br) / (e.mean() + 1e-6), 1.5) / 1.5
    # existing on-screen labels (small lettering in the top band) clash with thumbnail words
    band = e[int(h * 0.04): int(h * 0.2)]
    label = float((band > 40).mean()) - float((e[int(h * 0.3): int(h * 0.6)] > 40).mean())
    s = (0.25 * min(sharp / 60, 1) + 0.20 * min(contrast / 60, 1) + 0.25 * min(colour / 70, 1)
         + 0.30 * calm)
    if label > 0.03:
        s *= 0.6
    if bright < 35 or bright > 225:          # black fades, white flashes
        s *= 0.3
    if contrast < 12:                        # flat frames (title cards, transitions)
        s *= 0.4
    return s, side


def candidates(video, tmp, n=60):
    dur = ffprobe_duration(video)
    t0, t1 = dur * 0.04, dur * 0.90           # skip opening title card and end screen
    out = []
    for t in np.linspace(t0, t1, n):
        img = grab(video, float(t), tmp)
        s, side = score(img)
        out.append((s, float(t), side, img))
    out.sort(key=lambda x: -x[0])
    return out, dur


def pick_distinct(cands, k, min_gap):
    chosen = []
    for c in cands:
        if all(abs(c[1] - x[1]) >= min_gap for x in chosen):
            chosen.append(c)
        if len(chosen) == k:
            break
    return chosen


def grade(img, text_side):
    # punch-in 8% toward the subject side so the subject reads bigger
    z = 1.08
    cw, ch = int(W / z), int(H / z)
    x0 = W - cw if text_side == "left" else 0
    img = img.crop((x0, (H - ch) // 2, x0 + cw, (H - ch) // 2 + ch)).resize((W, H), Image.LANCZOS)
    img = ImageEnhance.Contrast(img).enhance(1.18)
    img = ImageEnhance.Color(img).enhance(1.30)
    img = ImageEnhance.Sharpness(img).enhance(1.4)
    a = np.asarray(img, dtype=np.float32)
    a[..., 0] *= 1.04; a[..., 2] *= 0.94                         # warm
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2))
    a *= (1 - 0.35 * np.clip(r - 0.55, 0, 1))[..., None]          # vignette
    # darken the text side so the words always read, fading toward the subject
    ramp = np.clip((xx / W) if text_side == "right" else (1 - xx / W), 0, 1)
    a *= (1 - 0.45 * np.clip((ramp - 0.35) / 0.4, 0, 1) ** 1.5)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def fit_size(draw, lines, max_w, max_h):
    for size in range(190, 40, -4):
        f = font(size)
        ws = [draw.textlength(l, font=f) for l in lines]
        h = size * 1.02 * len(lines)
        if max(ws) <= max_w and h <= max_h:
            return f, size
    return font(44), 44


def draw_text(img, words, side, badge):
    lines = [l.strip().upper() for l in words.split("|") if l.strip()]
    d = ImageDraw.Draw(img)
    box_w, box_h = int(W * 0.53), int(H * 0.62)
    f, size = fit_size(d, lines, box_w, box_h)
    stroke = max(6, size // 13)
    x_pad, y = 44, 58
    if badge:
        bf = font(46)
        bw = d.textlength(badge.upper(), font=bf) + 36
        bx = x_pad if side == "left" else W - x_pad - bw
        d.rounded_rectangle((bx, y, bx + bw, y + 64), radius=10, fill=(170, 28, 22),
                            outline=INK, width=4)
        d.text((bx + 18, y + 6), badge.upper(), font=bf, fill=CREAM)
        y += 84
    for i, line in enumerate(lines):
        col = GOLD if i == len(lines) - 1 else CREAM               # last line = hook word in gold
        lw = d.textlength(line, font=f)
        x = x_pad if side == "left" else W - x_pad - lw
        # soft drop shadow, then thick ink outline
        sh = Image.new("L", (W, H), 0)
        ImageDraw.Draw(sh).text((x + 8, y + 10), line, font=f, fill=200,
                                stroke_width=stroke, stroke_fill=200)
        img.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(8)))
        d = ImageDraw.Draw(img)
        d.text((x, y), line, font=f, fill=col, stroke_width=stroke, stroke_fill=INK)
        y += int(size * 1.02)
    return img


def save_jpg(img, path):
    for q in (92, 88, 82, 75):
        img.save(path, "JPEG", quality=q, optimize=True, progressive=True)
        if path.stat().st_size < 1_900_000:
            return


def feed_check(img):
    """Mean luminance contrast of the text block at phone-feed size; low = hard to read."""
    small = np.asarray(img.convert("L").resize((168, 94)), dtype=np.float32)
    return float(small.std())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("proj")
    ap.add_argument("--video"); ap.add_argument("--words"); ap.add_argument("--badge")
    ap.add_argument("--side", default=None); ap.add_argument("--times"); ap.add_argument("--image")
    ap.add_argument("--variants", type=int, default=3)
    ap.add_argument("--pick", help="A/B/C: make that variant thumbnail.jpg (no re-render)")
    ap.add_argument("--copy-to", help="also copy the final thumbnail.jpg here (e.g. the package)")
    a = ap.parse_args()
    proj = Path(a.proj).resolve()
    out = proj / "thumbnail"
    if a.pick:
        import shutil
        src = out / f"thumbnail_{a.pick.upper()}.jpg"
        if not src.exists():
            sys.exit(f"{src} not found - generate the variants first")
        shutil.copyfile(src, out / "thumbnail.jpg")
        mp = out / "thumbnail.json"
        if mp.exists():
            meta = json.loads(mp.read_text(encoding="utf-8")); meta["default"] = f"thumbnail.jpg = {src.name}"
            mp.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        if a.copy_to:
            Path(a.copy_to).parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(src, a.copy_to)
        print(f"thumbnail.jpg = {src.name}" + (f"; copied to {a.copy_to}" if a.copy_to else ""))
        return
    cfg = {}
    if (proj / "thumbnail.json").exists():
        cfg = json.loads((proj / "thumbnail.json").read_text(encoding="utf-8"))
    script = json.loads((proj / "script.json").read_text(encoding="utf-8"))
    words = a.words or cfg.get("words")
    if not words:
        hook = next((x["title"] for x in script.get("acts", []) if x.get("id") == "hook"), None)
        w = (hook or script["title"].split(":")[0]).upper().split()
        words = " ".join(w[:-1]) + "|" + w[-1] if len(w) > 1 else w[0]   # last word alone, in gold
    badge = a.badge if a.badge is not None else cfg.get("badge")
    side_req = a.side or cfg.get("side", "auto")
    times = [float(t) for t in a.times.split(",")] if a.times else cfg.get("times")
    image = a.image or cfg.get("image")
    video = Path(a.video) if a.video else None
    if not video:
        vids = sorted((proj / "video").glob("*_1080p.mp4")) or sorted((proj / "video").glob("*.mp4"))
        video = vids[0] if vids else None

    out.mkdir(exist_ok=True)
    for old in out.glob("thumbnail_*.jpg"):
        old.unlink()
    picks = []
    with tempfile.TemporaryDirectory() as tmp:
        if image:
            img = unbar(Image.open(proj / image if not os.path.isabs(image) else image).convert("RGB").resize((W, H)))
            s, side = score(img); picks.append((s, None, side, img))
        if times and video:
            for t in times:
                img = grab(video, t, tmp); s, side = score(img); picks.append((s, t, side, img))
        if len(picks) < a.variants and video:
            cands, dur = candidates(video, tmp)
            picks += pick_distinct([c for c in cands if all(c[1] != p[1] for p in picks)],
                                   a.variants - len(picks), min_gap=dur / 8)
        if not picks:
            sys.exit("no video and no --image: render the video first")
        made = []
        for i, (s, t, side, img) in enumerate(picks[:a.variants]):
            side = side if side_req == "auto" else side_req
            th = draw_text(grade(img, side), words, side, badge)
            p = out / f"thumbnail_{'ABCDE'[i]}.jpg"; save_jpg(th, p)
            made.append(dict(file=p.name, frame_time=None if t is None else round(t, 2), side=side, frame_score=round(float(s), 3),
                             feed_contrast=round(feed_check(th), 1), image=img if t is None else None, th=th))
    save_jpg(made[0]["th"], out / "thumbnail.jpg")
    if a.copy_to:
        Path(a.copy_to).parent.mkdir(parents=True, exist_ok=True); save_jpg(made[0]["th"], Path(a.copy_to))

    # preview sheet: each variant big + at phone feed size (168x94) and desktop search size (360x202)
    rows = len(made)
    sheet = Image.new("RGB", (640 + 380 + 190, rows * 380 + 20), (24, 24, 24))
    d = ImageDraw.Draw(sheet); lf = font(28)
    for r, m in enumerate(made):
        y = 10 + r * 380
        sheet.paste(m["th"].resize((640, 360)), (10, y))
        sheet.paste(m["th"].resize((360, 202)), (660, y))
        sheet.paste(m["th"].resize((168, 94)), (1030, y))
        d.text((660, y + 215), m["file"][-5], font=lf, fill=(255, 255, 255))
        d.text((660, y + 255), f"t={m['frame_time'] if m['frame_time'] is None else round(m['frame_time'], 1)}s", font=font(22), fill=(200, 200, 200))
    save_jpg(sheet, out / "preview_sheet.jpg")
    meta = dict(words=words, badge=badge, source_video=str(video) if video else None,
                variants=[{k: v for k, v in m.items() if k not in ("th", "image")} for m in made],
                default="thumbnail.jpg = thumbnail_A.jpg")
    (out / "thumbnail.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"thumbnails -> {out}")
    for m in made:
        print(f"  {m['file']}  frame {m['frame_time']}  side {m['side']}  score {m['frame_score']}")


if __name__ == "__main__":
    main()
