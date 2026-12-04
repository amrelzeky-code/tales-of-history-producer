"""Synthesized instruments + sound effects (numpy/scipy). Call init(total_seconds) first."""
import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 48000
END = 60.0
N = int(END * SR) + SR


def init(total):
    """Set the timeline length (seconds) before creating Buses."""
    global END, N
    END = float(total); N = int(END * SR) + SR
rng = np.random.default_rng(7)


def T(sec): return np.arange(int(sec * SR)) / SR


def noise(sec): return rng.standard_normal(int(sec * SR)).astype(np.float32)


def bp(x, lo, hi, order=2):
    sos = signal.butter(order, [lo, hi], btype="band", fs=SR, output="sos"); return signal.sosfilt(sos, x)


def lp(x, f, order=2):
    sos = signal.butter(order, f, btype="low", fs=SR, output="sos"); return signal.sosfilt(sos, x)


def hp(x, f, order=2):
    sos = signal.butter(order, f, btype="high", fs=SR, output="sos"); return signal.sosfilt(sos, x)


def adsr(n, a, d, s, r, sus=1.0):
    a, d, r = int(a * SR), int(d * SR), int(r * SR)
    hold = max(0, n - a - d - r)
    e = np.concatenate([np.linspace(0, 1, a, False), np.linspace(1, s, d, False), np.full(hold, s), np.linspace(s, 0, r)])
    return np.pad(e, (0, max(0, n - len(e))))[:n].astype(np.float32)


def expdec(sec, tau): return np.exp(-T(sec) / tau).astype(np.float32)


def saw(f, sec, det=0.0):
    t = T(sec); ph = (f * (1 + det)) * t
    return (2 * (ph - np.floor(ph + 0.5))).astype(np.float32)


def sweep(f0, f1, sec, kind="exp"):
    t = T(sec)
    if kind == "exp":
        k = np.log(f1 / f0) / sec; ph = 2 * np.pi * f0 * (np.exp(k * t) - 1) / k
    else:
        ph = 2 * np.pi * (f0 * t + (f1 - f0) * t * t / (2 * sec))
    return np.sin(ph).astype(np.float32)


class Bus:
    def __init__(self): self.x = np.zeros((N, 2), np.float32)

    def add(self, sig, at, gain=1.0, pan=0.0):
        if at < 0:
            sig = np.asarray(sig)[int(-at * SR):]; at = 0.0
            if len(sig) == 0: return
        i = int(at * SR)
        if i >= N: return
        sig = np.asarray(sig, np.float32)
        if sig.ndim == 1:
            l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
            sig = np.stack([sig * l * 1.414, sig * r * 1.414], 1)
        j = min(N, i + len(sig)); self.x[i:j] += sig[:j - i] * gain


def reverb(x, sec=2.8, mix=0.35, tone=5000):
    ir_n = int(sec * SR)
    irs = []
    for ch in range(2):
        ir = rng.standard_normal(ir_n).astype(np.float32) * np.exp(-np.arange(ir_n) / (SR * sec / 6.5))
        ir = lp(ir, tone); ir[: int(0.012 * SR)] = 0; irs.append(ir / np.sqrt((ir ** 2).sum()))
    wet = np.stack([signal.oaconvolve(x[:, c].astype(np.float32), irs[c].astype(np.float32))[:len(x)] for c in range(2)], 1).astype(np.float32)
    return x * (1 - mix) + wet * mix * 1.6


# ----------------------------------------------------------------- instruments
def cello(f, sec, a=1.2, r=1.5):
    t = T(sec); vib = 1 + 0.004 * np.sin(2 * np.pi * 5.2 * t) * np.clip(t - 0.6, 0, 1)
    ph = np.cumsum(f * vib) / SR
    x = sum((2 * (ph * (1 + d) - np.floor(ph * (1 + d) + 0.5))) for d in (0, 0.003, -0.0025)) / 3
    return (lp(x, 900) * adsr(len(t), a, 0.5, 0.85, r)).astype(np.float32)


def choir(freqs, sec, a=2.0, r=2.5):
    t = T(sec); out = np.zeros(len(t), np.float32)
    for f in freqs:
        for d in (-0.004, 0, 0.005):
            out += saw(f, sec, d)
    v = bp(out, 600, 800) * 1.0 + bp(out, 1100, 1300) * 0.6 + bp(out, 2400, 2800) * 0.25 + lp(out, 400) * 0.5
    return (v / len(freqs) * adsr(len(t), a, 1, 0.9, r)).astype(np.float32)


def drum_low(f0=95, f1=48, dec=0.45, click=0.3):
    s = sweep(f0, f1, dec * 3) * expdec(dec * 3, dec)
    c = hp(noise(0.03), 1500) * np.linspace(1, 0, int(0.03 * SR)) * click
    s[:len(c)] += c
    return s


def tek():
    return bp(noise(0.12), 2000, 5000) * expdec(0.12, 0.025) * 0.6


def taiko():
    s = sweep(70, 38, 2.2) * expdec(2.2, 0.55) + lp(noise(2.2), 300) * expdec(2.2, 0.12) * 0.5
    return s


def boom(sec=3.0):
    s = sweep(110, 28, sec) * expdec(sec, sec / 3.5)
    s = np.tanh(s * 2.2) * 0.8 + lp(noise(sec), 180) * expdec(sec, 0.25) * 0.6
    return s


def orch_hit(root=73.42):
    sec = 3.5
    chord = [root, root * 1.5, root * 2, root * 2.378, root * 3, root * 4]
    x = sum(saw(f, sec, d) for f in chord for d in (0, 0.006)) / 8
    x = lp(x, 2500) * adsr(int(sec * SR), 0.01, 0.4, 0.35, 2.5)
    x += taiko()[:int(sec * SR)] * 0.0 if False else 0
    cym = hp(noise(sec), 5000) * expdec(sec, 0.9) * 0.25
    return (x + cym).astype(np.float32)


def whoosh(sec=0.9, lo=300, hi=3000):
    t = T(sec); n = noise(sec)
    k = np.sin(np.pi * t / sec) ** 2
    out = np.zeros_like(n); step = int(0.02 * SR)
    for i in range(0, len(n), step):
        c = lo + (hi - lo) * (i / len(n))
        seg = n[max(0, i - 2000):i + step]
        out[i:i + step] = bp(seg, c * 0.7, c * 1.4)[-len(out[i:i + step]):]
    return out * k


def riser(sec=2.0):
    t = T(sec)
    x = sweep(180, 1400, sec, "exp") * 0.25 + hp(noise(sec), 2500) * 0.5
    return x * (t / sec) ** 2.2


def heartbeat():
    def thump(f=55): return lp(np.sin(2 * np.pi * f * T(0.25)) * expdec(0.25, 0.05), 200)
    out = np.zeros(int(0.8 * SR), np.float32)
    out[:len(thump())] += thump(); i = int(0.22 * SR); out[i:i + len(thump(48))] += thump(48) * 0.7
    return out


def wind(sec):
    n = noise(sec); t = T(sec)
    lfo = 0.6 + 0.4 * np.sin(2 * np.pi * 0.11 * t) * np.sin(2 * np.pi * 0.047 * t + 1)
    return (lp(n, 700) * 0.6 + bp(n, 500, 1400) * 0.25) * lfo


def river(sec):
    n = noise(sec); am = np.abs(lp(noise(sec), 8)) * 6
    return bp(n, 250, 1800) * (0.4 + am)


def chirp():
    t = T(0.09); f = 3200 + 900 * np.sin(2 * np.pi * 22 * t)
    return np.sin(np.cumsum(2 * np.pi * f / SR)) * np.sin(np.pi * t / 0.09) ** 2


def falcon():
    sec = 0.75; t = T(sec)
    f = 2900 - 900 * (t / sec) + 120 * np.sin(2 * np.pi * 34 * t)
    x = np.sin(np.cumsum(2 * np.pi * f / SR)) + 0.3 * np.sin(np.cumsum(2 * np.pi * 2 * f / SR))
    return x * adsr(len(t), 0.03, 0.2, 0.6, 0.35) * 0.5


def chisel():
    sec = 1.6; t = T(sec)
    scrape = bp(noise(0.35), 2500, 7000) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 38 * T(0.35)))) * np.linspace(1, 0.2, int(0.35 * SR))
    ring = sum(np.sin(2 * np.pi * f * t) * expdec(sec, d) for f, d in ((1873, 0.5), (2951, 0.35), (4410, 0.22), (6120, 0.15))) * 0.25
    out = ring.astype(np.float32); out[:len(scrape)] += scrape
    return out


def shimmer(sec=2.5):
    t = T(sec)
    x = sum(np.sin(2 * np.pi * f * t + i) for i, f in enumerate((2093, 2637, 3136, 4186, 5274)))
    return x * (0.5 + 0.5 * np.sin(2 * np.pi * 7 * t)) * adsr(len(t), 0.05, 0.3, 0.5, 1.6) * 0.12


def crackle(sec, density=40):
    out = np.zeros(int(sec * SR), np.float32)
    for _ in range(int(sec * density)):
        i = rng.integers(0, len(out) - 400)
        out[i:i + 400] += hp(rng.standard_normal(400), 2000) * np.exp(-np.arange(400) / 60) * rng.uniform(0.2, 1)
    return out + lp(noise(sec), 400) * 0.15


def ticks(t0, t1, start_rate=3, end_rate=14):
    times, t = [], t0
    while t < t1:
        times.append(t); k = (t - t0) / (t1 - t0); t += 1 / (start_rate + (end_rate - start_rate) * k ** 2)
    return times


def tick():
    return bp(noise(0.02), 3000, 8000) * np.linspace(1, 0, int(0.02 * SR)) * 0.8


