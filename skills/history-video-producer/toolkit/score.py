"""Score + sound design + narration mix for a project. Usage: python3 score.py PROJ  -> PROJ/build/mix.wav
Music beds come from spec.ACT_MOODS {act_id: mood}; moods: hook, wonder, mystery, war, build, legacy.
Hits/whooshes/ambiences are derived automatically from the storyboard (slams, flashes, transitions, maps...).
Optional: spec.extra_sound(A, sfx, music, amb) for scene-specific effects (A = audio_lib module)."""
import sys, os, importlib.util
TK = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, TK)
import numpy as np
from scipy import signal
from scipy.io import wavfile

PROJ = os.path.abspath(sys.argv[1])
spec_mod = importlib.util.spec_from_file_location("spec", os.path.join(PROJ, "spec.py"))
SP = importlib.util.module_from_spec(spec_mod); sys.modules["spec"] = SP; spec_mod.loader.exec_module(SP)
import audio_lib as A
A.init(SP.TOTAL)
from audio_lib import *  # noqa
TM = SP.TM
TOTAL = SP.TOTAL

D2, E2, F2, G2, A2, Bb2, C3, D3, E3, F3, G3, A3, Bb3, C4, D4, F4, A4 = 73.42, 82.41, 87.31, 98.0, 110.0, 116.54, 130.81, 146.83, 164.81, 174.61, 196.0, 220.0, 233.08, 261.63, 293.66, 349.23, 440.0
CHORDS = {"Dm": [D3, F3, A3], "Bb": [Bb2, D3, F3], "F": [F3, A3, C4], "C": [C3, E3, G3], "Gm": [G2, Bb2, D3], "A": [A2, C3 * 1.0595, E3]}
ROOT = {"Dm": D2, "Bb": Bb2, "F": F2, "C": C3 / 2, "Gm": G2, "A": A2}


def pluck(f, sec=1.6):
    t = A.T(sec)
    x = sum(np.sin(2 * np.pi * f * h * t) / h ** 1.2 * np.exp(-t * (2.5 + h * 1.4)) for h in range(1, 9))
    return (x * 0.5).astype(np.float32)


music, sfx, amb = A.Bus(), A.Bus(), A.Bus()


def bed(t0, t1, prog, beat_len, vol=0.22, choir_vol=0.12):
    t, i, bar = t0, 0, beat_len * 4
    while t < t1 - 0.5:
        ch = prog[i % len(prog)]; L = min(bar, t1 - t) + 1.2
        music.add(A.cello(ROOT[ch], L, a=0.8, r=1.2), t, vol); music.add(A.choir(CHORDS[ch], L, a=1.2, r=1.4), t, choir_vol)
        t += bar; i += 1


def drums(t0, t1, beat_len, style):
    t, k = t0, 0
    while t < t1:
        if style == "frame": music.add(A.drum_low(), t, 0.35); music.add(A.tek(), t + beat_len * 0.5, 0.25, 0.3)
        elif style == "war":
            music.add(A.taiko(), t, 0.45 if k % 2 == 0 else 0.3); music.add(A.tek(), t + beat_len * 0.5, 0.3)
            if k % 4 == 3: music.add(A.taiko(), t + beat_len * 0.75, 0.3)
        elif style == "pulse": music.add(A.drum_low(70, 40, 0.35, 0.1), t, 0.3)
        elif style == "tick": music.add(A.tick(), t, 0.25); music.add(pluck(D4 if k % 2 == 0 else A3, 0.5), t, 0.08)
        t += beat_len; k += 1


def harp(t0, t1, notes, step):
    t, i = t0, 0
    while t < t1:
        music.add(pluck(notes[i % len(notes)]), t, 0.14, (i % 3 - 1) * 0.4); t += step; i += 1


MOODS = {
    "hook": lambda s, e: (bed(s, e, ["Dm", "Dm", "Bb", "A"], 60 / 60, 0.24, 0.08), [sfx.add(A.heartbeat(), t, 0.7) for t in np.arange(s + 0.3, min(e, s + 8), 1.2)]),
    "wonder": lambda s, e: (bed(s, e, ["Dm", "Bb", "F", "C"], 60 / 72, 0.2, 0.1), harp(s, e, [D4, F4, A4, F4, D4, A3], 0.42)),
    "mystery": lambda s, e: (bed(s, e, ["Dm", "Dm", "Gm", "A"], 1.0, 0.18, 0.12), drums(s, e, 1.0, "pulse"), [sfx.add(A.shimmer(3.0), t, 0.3) for t in np.arange(s + 2, e, 7)]),
    "war": lambda s, e: (bed(s, e, ["Dm", "Bb", "Gm", "A"], 60 / 88, 0.24, 0.14), drums(s, e - 1, 60 / 88, "war")),
    "build": lambda s, e: (bed(s, e, ["F", "C", "Dm", "Bb"], 60 / 76, 0.2, 0.1), drums(s, e, 60 / 96, "frame")),
    "legacy": lambda s, e: (bed(s, e, ["Dm", "Bb", "F", "A"], 60 / 64, 0.24, 0.16), drums(max(s, e - 25), e - 4, 60 / 76, "war")),
}
for act, (s, e) in TM.ACTS.items():
    MOODS.get(SP.ACT_MOODS.get(act, "wonder"), MOODS["wonder"])(s, e)

# ---------------- automatic hits from the storyboard
shots = sorted(SP.scenes(), key=lambda x: x[0])
for i, (t0, spec, tr) in enumerate(shots):
    if spec.get("card"): music.add(A.orch_hit(D2), t0 + 0.4, 0.45); sfx.add(A.boom(3.0), t0 + 0.4, 0.6); sfx.add(A.riser(1.2), t0 - 0.8, 0.35)
    elif tr == "whip": sfx.add(A.whoosh(0.6, 400, 4500), t0 - 0.25, 0.5)
    elif tr == "flash": sfx.add(A.boom(2.0), t0, 0.45); sfx.add(A.whoosh(0.5, 2000, 500), t0 - 0.3, 0.35)
    elif tr == "sand": sfx.add(A.hp(A.noise(1.0), 2500) * np.sin(np.pi * A.T(1.0)) ** 2 * 0.35, t0 - 0.2, 0.6)
    elif tr == "fade": sfx.add(A.whoosh(0.9, 300, 1500), t0 - 0.4, 0.18)
    for x in spec.get("txt", []):
        if x.get("anim") == "slam": sfx.add(A.taiko(), t0 + x["u0"], 0.6); sfx.add(A.boom(1.6), t0 + x["u0"], 0.3)
        if x.get("strike") is not None: sfx.add(A.bp(A.noise(0.25), 1500, 5000) * np.linspace(1, 0, int(0.25 * A.SR)) * 0.6, t0 + x["strike"], 0.5)
    for f in spec.get("flash", []): sfx.add(A.boom(2.5), t0 + f, 0.55)
    for f in spec.get("shake", []): sfx.add(A.taiko(), t0 + f, 0.6)
    for f in spec.get("lightning", []): sfx.add(A.boom(3.5) + A.lp(A.noise(3.5), 600) * A.expdec(3.5, 1.0) * 0.6, t0 + f, 0.6)
    if spec.get("storm") is not None: sfx.add(A.lp(A.noise(4.0), 500) * A.expdec(4.0, 1.4), t0 + spec["storm"] + 0.5, 0.8)
    for C in spec.get("cities", []):
        opt = C[3] if len(C) > 3 else {}
        sfx.add(A.tick(), t0 + C[2], 0.6); sfx.add(pluck(A4, 0.6), t0 + C[2], 0.2)
        if opt.get("kill") is not None: sfx.add(A.drum_low(60, 30, 0.5, 0.5), t0 + opt["kill"], 0.6)
        if opt.get("blaze") is not None: sfx.add(A.shimmer(2.0), t0 + opt["blaze"], 0.6)
    for P in spec.get("pins", []): sfx.add(A.drum_low(110, 50, 0.3, 0.6), t0 + P[1] + 0.35, 0.5)
    for R in spec.get("routes", []): sfx.add(A.whoosh(max(0.6, R[2]), 600, 2400) * 0.6, t0 + R[1], 0.3)
    for gl in spec.get("glow", []): sfx.add(A.shimmer(1.2), t0 + gl[1], 0.25)
    for gd in spec.get("gild", []): sfx.add(A.chisel() * 0.6, t0 + gd[1], 0.35); sfx.add(A.shimmer(1.6), t0 + gd[1], 0.3)
    if spec.get("k") == "relief":
        for L in spec.get("labels", []): sfx.add(A.tick(), t0 + L[2], 0.35)
    for o in spec.get("objs", []):
        if o.get("ignite") is not None: sfx.add(A.lp(A.noise(1.2), 1500) * A.adsr(int(1.2 * A.SR), 0.2, 0.4, 0.3, 0.5), t0 + o["ignite"], 0.5)
    for (_, _, _, a, b, _) in spec.get("counters", []):
        for tk in np.arange(a, b, 0.07): sfx.add(A.tick(), t0 + tk, 0.25)
    if spec.get("stone_at") is not None: sfx.add(A.chisel(), t0 + spec["stone_at"], 0.6); sfx.add(A.boom(2.0), t0 + spec["stone_at"], 0.5)
    dur = (shots[i + 1][0] if i + 1 < len(shots) else TOTAL) - t0
    k, bg, sky = spec.get("k"), spec.get("bg"), spec.get("sky")
    if k == "land" and bg in ("valley", "delta"): amb.add(A.river(dur), t0, 0.12)
    if k == "land" and spec.get("ground") == "water": amb.add(A.river(dur) * 0.8, t0, 0.14)
    if k == "land" and sky in ("sunset", "dusk", "day", "sepia", "dawn") and spec.get("ground") in ("desert", "sepia", "valley"): amb.add(A.wind(dur), t0, 0.12)
    if k == "land" and sky in ("night", "red", "storm"): amb.add(A.wind(dur), t0, 0.13)
    if "embers" in spec.get("fx", []): amb.add(A.crackle(dur, 20), t0, 0.08)
    if k == "map" and spec.get("flood"): sfx.add(A.river(3.0) * A.adsr(int(3 * A.SR), 1.0, 0.5, 0.6, 1.2), t0 + spec["flood"][0], 0.5)
    if k == "map" and spec.get("tide"): sfx.add(A.riser(max(1.0, min(6.0, spec["tide"][1] - spec["tide"][0]))) * 0.5, t0 + spec["tide"][0], 0.3)
# ending sting on the final shot
music.add(A.orch_hit(D2), shots[-1][0] + 0.3, 0.55); sfx.add(A.taiko(), shots[-1][0] + 0.3, 0.8)
music.add(A.choir([D3, A3, D4], 6.0, a=0.4, r=4.0), shots[-1][0] + 0.4, 0.3)
if hasattr(SP, "extra_sound"): SP.extra_sound(A, sfx, music, amb)

# ---------------- narration + mix
N_ = len(music.x)
vo = np.zeros((N_, 2), np.float32)
for sc in range(1, TM.N + 1):
    sr, x = wavfile.read(os.path.join(PROJ, "audio", f"scene{sc:02d}.wav"))
    x = x.astype(np.float32) / (32768.0 if x.dtype == np.int16 else 1.0)
    if x.ndim > 1: x = x.mean(1)
    x = A.hp(signal.resample_poly(x, A.SR, sr).astype(np.float32), 70)
    i = int(TM.VO_START[sc] * A.SR); j = min(N_, i + len(x)); vo[i:j, 0] += x[:j - i]; vo[i:j, 1] += x[:j - i]
vo *= 0.5 / max(np.abs(vo).max(), 1e-6)
vo_wet = A.reverb(vo, 1.4, 0.12, 6000)
env = A.lp(np.abs(vo[:, 0]), 6, 1); env = (env / max(env.max(), 1e-6)).astype(np.float32)
duck = 1 - 0.55 * np.clip(env * 3, 0, 1)
mix = vo_wet + A.reverb(music.x, 3.2, 0.4, 4500) * duck[:, None] * 0.55
del music.x
mix += A.reverb(sfx.x, 2.4, 0.25, 7000) * (1 - 0.3 * np.clip(env * 3, 0, 1))[:, None] * 0.55
mix += amb.x * (1 - 0.3 * np.clip(env * 3, 0, 1))[:, None] * 0.8
mix = mix[:int(TOTAL * A.SR)]
fi = int(0.8 * A.SR); mix[:fi] *= np.linspace(0, 1, fi)[:, None]
fo = int(2.0 * A.SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
mix = np.tanh(mix * 1.1) / np.tanh(1.1)
os.makedirs(os.path.join(PROJ, "build"), exist_ok=True)
wavfile.write(os.path.join(PROJ, "build", "mix_raw.wav"), A.SR, mix.astype(np.float32))
print("mix ok", round(len(mix) / A.SR, 2), "s")
