"""Painted map of Egypt and the Near East (north up). Canvas MW x MH; key places in canvas px."""
import math
import numpy as np, cv2
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *

MW, MH = 3200, 3000

# Nile centreline: from the First Cataract (south) to the Delta apex (north)
NILE = [(1500, 2820), (1520, 2600), (1470, 2420), (1560, 2250), (1700, 2080), (1640, 1950), (1500, 1880), (1430, 1720),
        (1390, 1560), (1360, 1400), (1330, 1240), (1310, 1080), (1290, 930), (1280, 800)]
APEX = (1280, 800)
DELTA_BRANCHES = [[(1280, 800), (1200, 640), (1100, 520), (1020, 420)], [(1280, 800), (1300, 640), (1340, 520), (1420, 430)],
                  [(1280, 800), (1250, 650), (1230, 520), (1220, 430)]]
def catmull(pts, n=12):
    out = []
    P = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n; t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
    out.append(pts[-1]); return out


NILE = catmull(NILE)
DELTA_BRANCHES = [catmull(b, 10) for b in DELTA_BRANCHES]
DELTA_FAN = [APEX] + [(1250 + math.cos(math.radians(a)) * 330, 800 + math.sin(math.radians(a)) * 420) for a in range(-150, -29, 6)]

PLACES = {
    "Elephantine": (1500, 2790), "Hierakonpolis": (1530, 2440), "Nekhen": (1530, 2440), "Naqada": (1650, 2130),
    "Thinis": (1450, 1850), "Abydos": (1430, 1880), "Memphis": (1285, 830), "Buto": (1110, 470), "Sais": (1060, 560),
    "Fayum": (1130, 1030), "Tarkhan": (1300, 900), "Tel Arad": (2440, 520), "Canaan": (2440, 420), "Sinai": (2120, 980),
    "Eastern Desert gold": (1900, 2250), "Mesopotamia": (3050, 300), "Kerma": (1450, 2950),
}


def _pts(pts, s): return [(x * s, y * s) for x, y in pts]


def egypt_map():
    s = 1
    base_n = fbm(MH, MW, 71, 7, 4)
    fine = fbm(MH, MW, 72, 4, 80)
    # land / sea
    def sea(d, s):
        d.polygon(_pts([(0, 0), (MW, 0), (MW, 160), (2600, 230), (2420, 330), (2250, 400), (1900, 430), (1600, 400), (1420, 420),
                        (1220, 410), (1020, 400), (850, 360), (600, 330), (0, 360)], s), fill=255)
        # Red Sea + gulfs
        d.polygon(_pts([(1980, 700), (2010, 700), (2060, 1120), (2300, 1300), (2600, 1700), (2850, 2200), (3050, 2700), (3200, 2900), (3200, 3000),
                        (2950, 3000), (2700, 2500), (2450, 2000), (2200, 1550), (2040, 1250), (1960, 1000)], s), fill=255)
        d.polygon(_pts([(2250, 1330), (2380, 1330), (2440, 960), (2490, 780), (2450, 780), (2350, 980)], s), fill=255)
    sm = mask_draw(MW, MH, sea, 1)
    land = vgrad(MH, MW, [(0, col("#c9a46a")), (0.5, col("#c79a5c")), (1, col("#b8844a"))])
    land = land * (0.82 + 0.3 * base_n[..., None]) + (fine[..., None] - 0.5) * 0.06
    # mountains / dunes texture
    dunes = (np.sin(np.arange(MW)[None, :] * 0.02 + base_n * 18) * 0.5 + 0.5) ** 6
    land = land * (1 - 0.06 * dunes[..., None])
    seac = vgrad(MH, MW, [(0, col("#16324a")), (0.3, col("#1e4a66")), (1, col("#245a72"))]) * (0.85 + 0.25 * base_n[..., None])
    img = land * (1 - sm[..., None]) + seac * sm[..., None]
    # coast highlight
    coast = np.clip(blur(sm, 3) - sm, 0, 1) * 4
    img += np.clip(coast, 0, 1)[..., None] * col("#e8d6a0") * 0.4
    # fertile valley + delta (Kemet)
    def green(d, s):
        d.line(_pts(NILE, s), fill=255, width=int(70 * s), joint="curve")
        d.polygon(_pts(DELTA_FAN, s), fill=255)
        d.ellipse([1080 * s, 980 * s, 1180 * s, 1080 * s], fill=255)
    gm = blur(mask_draw(MW, MH, green, 1), 6)
    img = over(img, col("#2e4a22") * (0.8 + 0.4 * fine[..., None]), gm * 0.92)
    # river
    def river(d, s):
        d.line(_pts(NILE, s), fill=255, width=int(14 * s), joint="curve")
        for br in DELTA_BRANCHES: d.line(_pts(br, s), fill=255, width=int(9 * s), joint="curve")
    rm = mask_draw(MW, MH, river, 1)
    img = over(img, col("#3f86a8"), rm)
    # mountains east
    def mts(d, s):
        r = np.random.default_rng(3)
        for _ in range(140):
            x, y = r.uniform(1750, 2250), r.uniform(1300, 2800)
            if abs(x - (1700 + (y - 1300) * 0.4)) < 60: continue
            d.polygon(_pts([(x - 34, y), (x, y - 40), (x + 34, y)], s), fill=255)
    mm = mask_draw(MW, MH, mts, 1)
    img = over(img, col("#8a6238"), mm * 0.7)
    # border/vignette
    img = img * (0.92 + 0.08 * fine[..., None])
    rgm = mask_draw(MW, MH, river, 1)
    return img.astype(np.float32), gm.astype(np.float32), rm.astype(np.float32), sm.astype(np.float32)


def along(pts, k):
    """Point at fraction k along a polyline + list of points up to it."""
    seg = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
    tot = sum(seg); lim = tot * min(1, max(0, k)); acc = 0; out = [pts[0]]
    for (a, b), L in zip(zip(pts, pts[1:]), seg):
        if acc + L >= lim:
            f = (lim - acc) / L if L else 0
            p = (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f); out.append(p); return p, out
        out.append(b); acc += L
    return pts[-1], out
