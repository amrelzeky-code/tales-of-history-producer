"""Closed captions (SRT) for the whole film. Usage: python3 captions.py PROJ OUT.srt"""
import sys, os, re
TK = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, TK)
from timing import Timing


def chunks(text, maxlen=80):
    words = [(m.start(), m.end(), m.group()) for m in re.finditer(r"\S+", text)]
    sents, cur = [], []
    for w in words:
        cur.append(w)
        if re.search(r"[.?!]['’\"]?$", w[2]): sents.append(cur); cur = []
    if cur: sents.append(cur)
    ln = lambda ws: len(" ".join(x[2] for x in ws))
    def split(ws):
        if ln(ws) <= maxlen: return [ws]
        c = [i for i in range(1, len(ws)) if re.search(r"[,:;]$", ws[i - 1][2])] or list(range(1, len(ws)))
        b = min(c, key=lambda i: abs(ln(ws[:i]) - ln(ws[i:])))
        return split(ws[:b]) + split(ws[b:])
    out = []
    for s in sents: out += split(s)
    merged = []
    for c in out:
        if merged and ln(c) < 16 and ln(merged[-1] + c) <= maxlen: merged[-1] = merged[-1] + c
        else: merged.append(c)
    return merged


def wrap2(s, width=42):
    if len(s) <= width: return s
    w = s.split(); best = None
    for i in range(1, len(w)):
        a, b = " ".join(w[:i]), " ".join(w[i:]); sc = max(len(a), len(b))
        if best is None or sc < best[0]: best = (sc, a + "\n" + b)
    return best[1]


def fmt(t):
    t = max(0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h:02d}:{m:02d}:{int(s):02d},{int(round((s - int(s)) * 1000)) % 1000:03d}"


def build(proj, out):
    TM = Timing(proj); cues = []
    for sc in range(1, TM.N + 1):
        text = TM.TEXT[sc - 1]; L = len(text)
        for ch in chunks(text):
            a = TM.VO_START[sc] + TM.frac_time(sc, ch[0][0] / L)
            b = TM.VO_START[sc] + TM.frac_time(sc, ch[-1][1] / L) + 0.25
            cues.append([a, b, wrap2(" ".join(x[2] for x in ch))])
    for i in range(len(cues)):
        nxt = cues[i + 1][0] - 0.04 if i + 1 < len(cues) else 1e9
        cues[i][1] = min(max(min(cues[i][1], nxt), cues[i][0] + 0.9), nxt)
    with open(out, "w", encoding="utf-8") as f:
        for i, (a, b, s) in enumerate(cues, 1): f.write(f"{i}\n{fmt(a)} --> {fmt(b)}\n{s}\n\n")
    print(len(cues), "cues ->", out)


if __name__ == "__main__":
    build(os.path.abspath(sys.argv[1]), sys.argv[2])
