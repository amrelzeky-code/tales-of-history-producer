"""Cut vertical Shorts (1080x1920, <60s) with title + burned captions.
Usage: python3 reels.py PROJ MASTER.mp4 CAPTIONS.srt OUTDIR
Uses spec.REELS = [("01_slug", first_scene, last_scene, "Title line 1\\NTitle line 2", "BRAND"), ...]"""
import sys, os, re, subprocess, importlib.util
TK = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, TK)
PROJ, SRC, SRT, OUT = [os.path.abspath(x) for x in sys.argv[1:5]]
spec_mod = importlib.util.spec_from_file_location("spec", os.path.join(PROJ, "spec.py"))
SP = importlib.util.module_from_spec(spec_mod); sys.modules["spec"] = SP; spec_mod.loader.exec_module(SP)
os.makedirs(OUT, exist_ok=True)
OFF = getattr(SP, "FILM_OFFSET", 0.0)


def parse_srt(p):
    cues = []
    for b in open(p, encoding="utf-8").read().strip().split("\n\n"):
        L = b.split("\n"); g = [int(x) for x in re.match(r"(\d+):(\d+):(\d+),(\d+) --> (\d+):(\d+):(\d+),(\d+)", L[1]).groups()]
        cues.append((g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000, g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000, " ".join(L[2:])))
    return cues


ts = lambda t: f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"
HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Title,Cardo,82,&H008AD5F3,&H00FFFFFF,&H00101010,&H80000000,1,0,0,0,100,100,1,0,1,5,3,8,60,60,250,1
Style: Brand,Montserrat,34,&H00C8E6F4,&H00FFFFFF,&H00101010,&H80000000,1,0,0,0,100,100,8,0,1,2,1,2,60,60,150,1
Style: Cap,Montserrat,58,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,1,0,0,0,100,100,0,0,1,5,2,2,80,80,430,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
cues = parse_srt(SRT)
lines = []
for R in SP.REELS:
    name, s0, s1, title = R[:4]; brand = R[4] if len(R) > 4 else getattr(SP, "BRAND", "TALES OF HISTORY")
    a = OFF + SP.TM.SCENE_SPAN[s0][0] + 0.45; b = OFF + SP.TM.SCENE_SPAN[s1][1] - 0.1
    b = min(b, a + 59.0); dur = b - a
    ev = [f"Dialogue: 1,{ts(0)},{ts(dur)},Title,,0,0,0,,{{\\fad(400,0)}}{title}", f"Dialogue: 1,{ts(0)},{ts(dur)},Brand,,0,0,0,,{brand}"]
    ev += [f"Dialogue: 0,{ts(max(0, ca - a))},{ts(min(ce, b) - a)},Cap,,0,0,0,,{s}" for ca, ce, s in cues if ce > a and ca < b]
    assp = os.path.join(OUT, name + ".ass"); open(assp, "w", encoding="utf-8").write(HEADER + "\n".join(ev) + "\n")
    assp_f = os.path.abspath(assp).replace(chr(92), "/").replace(":", chr(92) + ":")
    fo = max(0, dur - 0.6)
    vf = ("[0:v]split=2[bgi][fgi];[bgi]crop=1920:816:0:132,scale=-2:480,crop=270:480,gblur=sigma=12,scale=1080:1920,eq=brightness=-0.18:saturation=0.8[bg];"
          "[fgi]crop=1600:816:160:132,scale=1080:-2[fg];"
          f"[bg][fg]overlay=0:(H-h)/2-40,ass='{assp_f}',fade=t=in:st=0:d=0.4,fade=t=out:st={fo:.2f}:d=0.6[v]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{a:.3f}", "-t", f"{dur:.3f}", "-i", SRC, "-filter_complex", vf, "-map", "[v]", "-map", "0:a",
                    "-af", f"afade=t=in:st=0:d=0.3,afade=t=out:st={fo:.2f}:d=0.6", "-c:v", "libx264", "-preset", "faster", "-crf", "21",
                    "-pix_fmt", "yuv420p", "-r", "24", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", os.path.join(OUT, name + ".mp4")], check=True)
    os.remove(assp)
    lines.append(f"| {name}.mp4 | {title.replace(chr(92) + 'N', ' ')} #Shorts | {dur:.0f} s |")
    print(name, round(dur, 1), "s")
open(os.path.join(OUT, "reels.md"), "w").write("| File | YouTube title | Length |\n|---|---|---|\n" + "\n".join(lines) + "\n")
