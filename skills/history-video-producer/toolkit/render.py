"""Render frames of a project's storyboard. Usage: python3 render.py PROJ f0 f1 > raw_rgb24 (1920x1080 @24fps)
PROJ/spec.py must define: scenes() -> [(abs_start, shot_spec_dict, transition), ...] and TOTAL (seconds)."""
import sys, os, math, gc, importlib.util
TK = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, TK)
import numpy as np, cv2
from lib import post, ease, ramp, fbm, col, W, H
import shots as SH

PROJ = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.getcwd()
spec_mod = importlib.util.spec_from_file_location("spec", os.path.join(PROJ, "spec.py"))
SP = importlib.util.module_from_spec(spec_mod); sys.modules["spec"] = SP; spec_mod.loader.exec_module(SP)

FPS = 24
SHOTS = sorted(SP.scenes(), key=lambda s: s[0])
STARTS = [s[0] for s in SHOTS]
TOTAL = SP.TOTAL
NOISE = fbm(H, W, 199, 5, 5)
TD = {"fade": 0.5, "dip": 0.9, "flash": 0.45, "whip": 0.3, "sand": 0.7, "cut": 0.0}
_built = {}


def get(i):
    if i not in _built:
        for k in list(_built):
            if k < i - 1: del _built[k]
        gc.collect()
        _built[i] = SH.build(SHOTS[i][1])
    return _built[i]


def span(i):
    a = SHOTS[i][0]; b = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else TOTAL
    return a, b


def raw(i, T):
    a, b = span(i)
    return get(i).frame(max(0.0, T - a), b - a)


def frame(T):
    i = max([j for j in range(len(SHOTS)) if STARTS[j] <= T + 1e-9] or [0])
    a, b = span(i)
    img = raw(i, T)
    tr = SHOTS[i][2]; td = TD.get(tr, 0.5)
    if i > 0 and tr != "cut" and T - a < td:
        k = ease((T - a) / td); prev = raw(i - 1, T)
        if tr == "fade": img = prev * (1 - k) + img * k
        elif tr == "dip": img = prev * max(0, 1 - 2 * k) ** 1.4 if k < 0.5 else img * (2 * k - 1) ** 1.4
        elif tr == "flash": img = (prev if k < 0.5 else img) + math.sin(k * math.pi) * col("#fff0d8") * 0.6
        elif tr == "whip":
            base = prev if k < 0.5 else img; q = math.sin(k * math.pi)
            img = np.roll(cv2.blur(base, (int(3 + q * 160) | 1, 1)), int((k - 0.5) * -300), axis=1) * (1 + 0.3 * q)
        elif tr == "sand":
            m = np.clip((k * 1.3 - NOISE) / 0.06 + 0.5, 0, 1)[..., None]
            edge = np.clip(1 - np.abs(k * 1.3 - NOISE) / 0.04, 0, 1)[..., None]
            img = prev * (1 - m) + img * m + edge * col("#ffc060") * 2.0
    if T < 0.8: img = img * ease(T / 0.8)
    img = img * (1 - ease(ramp(T, TOTAL - 1.5, TOTAL - 0.05)))
    return post(img, T, bloom=0.3)


if __name__ == "__main__":
    f0, f1 = int(sys.argv[2]), int(sys.argv[3])
    out = sys.stdout.buffer
    for n in range(f0, f1):
        out.write((frame(n / FPS) * 255 + 0.5).astype(np.uint8).tobytes())
