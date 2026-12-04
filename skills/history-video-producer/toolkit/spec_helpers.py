"""Helpers for writing a project's spec.py (the storyboard)."""
import os, sys
TK = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, TK)
import figs as F
from glyphs import draw_glyph, GLYPHS

W, H = 1920, 1080


def T(s, x=960, y=540, u0=0.3, u1=None, st="metal", size=90, anim="fade", strike=None):
    """On-screen text. st: metal|stamp|caps|label|serif|red|dark. anim: fade|slam|rise|grow.
    Keep y between 170 and 900 (letterbox bars cover the rest)."""
    d = dict(s=s, x=x, y=y, u0=u0, st=st, size=size, anim=anim)
    if u1 is not None: d["u1"] = u1
    if strike is not None: d["strike"] = strike
    return d


def chapter_cards(TM):
    """One title card per act that has card=true in script.json."""
    return [(t0, dict(k="type", bg="stone", fx=["dust"], card=True,
                      txt=[T(f"ACT {act}", y=400, st="caps", size=40, u0=0.3), T(title.upper(), y=500, size=92, u0=0.6, anim="grow")]), "dip")
            for (t0, act, title) in TM.CARDS]


def title_card(t0, title, sub="", bg="black"):
    return (t0, dict(k="type", bg=bg, fx=["embers"], card=True,
                     txt=[T(title.upper(), y=480, size=110, u0=0.3, anim="grow")] + ([T(sub.upper(), y=620, st="caps", size=36, u0=1.0)] if sub else [])), "dip")


def frame_rect(x0, y0, x1, y1, w=10):
    return lambda p: (p.rect(x0, y0, x1, y0 + w), p.rect(x0, y1 - w, x1, y1), p.rect(x0, y0, x0 + w, y1), p.rect(x1 - w, y0, x1, y1))


def g_inc(gname, k=1.0):
    return lambda p: draw_glyph(p.d, p.s, gname, p.ox, p.oy, k * p.k)


def cowhead(p):
    p.ell(0, -60, 55, 64); p.line(F.curve((-40, -100), (-90, -150), (-50, -190)), 14); p.line(F.curve((40, -100), (90, -150), (50, -190)), 14)


def fallen(p):
    p.poly([(-170, -40), (60, -48), (90, -20), (80, 0), (-180, 0), (-190, -20)]); p.ell(110, -30, 30, 30); p.limb((-150, -30), (-260, -60), 28, 22)


def water(p, w=1400):
    for k in range(3):
        y = -k * 26
        p.line([(x, y + (10 if (x // 40) % 2 else -10)) for x in range(-w // 2, w // 2 + 1, 40)], 6)


def slab(x0, y0, x1, y1):
    """Rounded stone-slab outline (use as ReliefShot slab=(x0,y0,x1,y1))."""
    return (x0, y0, x1, y1)
