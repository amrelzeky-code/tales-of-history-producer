"""Scene 2: two lands split-screen -> crowns -> slam -> double crown."""
import math
import numpy as np, cv2
from lib import *

LW = 2200  # layer width for parallax


def _poly_mask(w, h, polys, ss=2):
    def fn(d, s):
        for p in polys:
            d.polygon([(x * s, y * s) for x, y in p], fill=255)
    return mask_draw(w, h, fn, ss)


def _ridge(x0, x1, ybase, amp, seed, step=40, top=None):
    r = np.random.default_rng(seed)
    pts = []
    y = ybase
    for x in range(x0, x1 + step, step):
        y = ybase + r.uniform(-amp, amp) if top is None else top(x) + r.uniform(-amp, amp)
        pts.append((x, y))
    return pts


def _layer(mask, rgb):
    return (rgb.astype(np.float32), mask.astype(np.float32))


def upper_egypt():
    Hh = H
    sky = vgrad(Hh, LW, [(0, col("#1c1c3e")), (0.35, col("#5b3a66")), (0.55, col("#c0607a")), (0.68, col("#f3a060")), (1, col("#f7c27a"))])
    sky = sky * 0.8 + radial(Hh, LW, LW / 2, 640, 520, 2.2)[..., None] * col("#ffc87a") * 0.55
    sun = radial(Hh, LW, LW / 2, 650, 70, 0.4)
    sky = sky * (1 - sun[..., None]) + col("#fff3d6") * sun[..., None]
    n = fbm(Hh, LW, 21, 6, 6)
    # cliffs (plateau edges) - strata
    top = lambda x: 520 + (0 if x < 760 else (x - 760) * 0.9) if x < 1100 else 520 + max(0, 1440 - x) * 0.9
    lc = _ridge(-100, 900, 500, 14, 1, top=lambda x: 500 + max(0, x - 700) * 1.1)
    rc = _ridge(1300, LW + 100, 500, 14, 2, top=lambda x: 500 + max(0, 1500 - x) * 1.1)
    cl = _poly_mask(LW, Hh, [lc + [(900, 1080), (-100, 1080)], rc + [(LW + 100, 1080), (1300, 1080)]])
    strata = (np.sin(np.arange(Hh)[:, None] * 0.11 + n * 6) * 0.5 + 0.5).astype(np.float32)
    cliff = col("#7a3e3a") * (0.55 + 0.35 * strata[..., None]) + col("#f0a060") * 0.25 * radial(Hh, LW, LW / 2, 650, 900, 1.5)[..., None]
    cliff = cliff * (0.8 + 0.4 * n[..., None])
    # valley floor + river
    floor = _poly_mask(LW, Hh, [[(0, 700), (LW, 700), (LW, Hh), (0, Hh)]])
    fl = vgrad(Hh, LW, [(0, col("#3a5a2a")), (0.65, col("#2f4a24")), (1, col("#1a2614"))]) * (0.8 + 0.4 * n[..., None])
    river = _poly_mask(LW, Hh, [[(LW / 2 - 18, 690), (LW / 2 + 18, 690), (LW / 2 + 160, 900), (LW / 2 + 60, 1080), (LW / 2 - 260, 1080), (LW / 2 - 120, 900)]])
    rv = vgrad(Hh, LW, [(0, col("#ffe0a8")), (0.35, col("#e8905e")), (1, col("#4a3050"))])
    rip = (np.sin(np.arange(Hh)[:, None] * 0.9 + fbm(Hh, LW, 25, 3, 30) * 9) > 0.86).astype(np.float32)
    rv = rv * (0.8 + 0.35 * rip[..., None])
    # palms
    def palms(d, s):
        r = np.random.default_rng(5)
        for bx in list(range(150, 900, 95)) + list(range(1350, 2150, 95)):
            x = bx + r.uniform(-30, 30); y = 705 + r.uniform(-4, 4); hgt = r.uniform(90, 170)
            d.line([(x * s, y * s), ((x + 8) * s, (y - hgt) * s)], fill=255, width=int(7 * s))
            for a in range(0, 360, 40):
                ex, ey = x + 8 + math.cos(math.radians(a)) * 55, y - hgt + math.sin(math.radians(a)) * 22 + 14
                d.line([((x + 8) * s, (y - hgt) * s), (ex * s, ey * s)], fill=255, width=int(9 * s))
    pm = mask_draw(LW, Hh, palms)
    mist = blur(_poly_mask(LW, Hh, [[(0, 660), (LW, 660), (LW, 740), (0, 740)]]), 30) * 0.6
    fg = _poly_mask(LW, Hh, [_ridge(-50, LW + 50, 1010, 30, 7) + [(LW + 50, 1080), (-50, 1080)]])
    return dict(sky=sky, layers=[
        (_layer(cl, cliff), 6), (_layer(floor, fl), 10), (_layer(river, rv), 10),
        (_layer(pm, np.broadcast_to(col("#1b130e"), (Hh, LW, 3)).copy()), 16),
        (_layer(mist, np.broadcast_to(col("#ffc890"), (Hh, LW, 3)).copy()), 22),
        (_layer(fg, np.broadcast_to(col("#140c08"), (Hh, LW, 3)).copy()), 34)])


def lower_egypt():
    Hh = H
    sky = vgrad(Hh, LW, [(0, col("#26404e")), (0.45, col("#6f8f90")), (0.6, col("#c8bc98")), (1, col("#b8b090"))])
    sky += radial(Hh, LW, LW * 0.62, 590, 520, 2.0)[..., None] * col("#ffd890") * 0.45
    n = fbm(Hh, LW, 31, 6, 6)
    flat = _poly_mask(LW, Hh, [[(0, 630), (LW, 630), (LW, Hh), (0, Hh)]])
    fl = vgrad(Hh, LW, [(0, col("#7f9a76")), (0.6, col("#4a6a40")), (1, col("#22361c"))]) * (0.8 + 0.35 * n[..., None])
    def chans(d, s):
        r = np.random.default_rng(8)
        for k in range(9):
            y = 645 + k * k * 6.5
            x0 = r.uniform(-200, 600); x1 = x0 + r.uniform(600, 1600)
            d.polygon([(x0 * s, y * s), (x1 * s, (y - 3) * s), ((x1 + 60) * s, (y + 4 + k * 2) * s), ((x0 - 40) * s, (y + 6 + k * 2.5) * s)], fill=255)
    ch = mask_draw(LW, Hh, chans)
    chc = vgrad(Hh, LW, [(0, col("#e8d6a8")), (0.7, col("#8fa8a8")), (1, col("#4a6470"))])
    def reeds(d, s):
        r = np.random.default_rng(9)
        for k in range(160):
            x = r.uniform(0, LW); y = r.uniform(700, 860); hgt = r.uniform(20, 70) * (y - 600) / 200
            d.line([(x * s, y * s), ((x + r.uniform(-6, 6)) * s, (y - hgt) * s)], fill=255, width=int(3 * s))
    rd = mask_draw(LW, Hh, reeds)
    def papyrus(d, s):
        r = np.random.default_rng(10)
        for clump in (40, 260, 520, 1500, 1760, 2000, 2180):
            for k in range(9):
                bx = clump + r.uniform(-60, 60); hgt = r.uniform(260, 470); lean = r.uniform(-70, 70)
                tx, ty = bx + lean, 1090 - hgt
                d.line([(bx * s, 1090 * s), (tx * s, ty * s)], fill=255, width=int(8 * s))
                d.pieslice([(tx - 52) * s, (ty - 50) * s, (tx + 52) * s, (ty + 40) * s], 205, 335, fill=255)
    pp = mask_draw(LW, Hh, papyrus)
    fog1 = blur(fbm(Hh, LW, 33, 4, 3), 12) * blur(_poly_mask(LW, Hh, [[(0, 560), (LW, 560), (LW, 820), (0, 820)]]), 40)
    def birds(d, s):
        r = np.random.default_rng(11)
        for k in range(14):
            x, y = 700 + r.uniform(0, 700), 260 + r.uniform(0, 220)
            d.line([((x - 14) * s, (y - 6) * s), (x * s, y * s), ((x + 14) * s, (y - 6) * s)], fill=255, width=int(3 * s))
    bd = mask_draw(LW, Hh, birds)
    return dict(sky=sky, layers=[
        (_layer(flat, fl), 6), (_layer(ch, chc), 8), (_layer(fog1 * 0.75, np.broadcast_to(col("#d8d4c4"), (Hh, LW, 3)).copy()), 12),
        (_layer(rd, np.broadcast_to(col("#203520"), (Hh, LW, 3)).copy()), 14),
        (_layer(bd, np.broadcast_to(col("#2a2a2a"), (Hh, LW, 3)).copy()), -40),
        (_layer(pp, np.broadcast_to(col("#0f1c0c"), (Hh, LW, 3)).copy()), 36)])


def compose_land(L, t, sway=False):
    c0 = (LW - W) // 2
    img = L["sky"][:, c0:c0 + W].copy()
    for (rgb, a), sp in L["layers"]:
        off = (LW - W) / 2 + sp * t * 0.6
        x0 = int(off) % (LW - W) if sp else int((LW - W) / 2)
        r, al = rgb[:, x0:x0 + W], a[:, x0:x0 + W]
        if sway and sp > 30:
            M = np.float32([[1, 0, math.sin(t * 1.3) * 6], [0, 1, 0]])
            r = cv2.warpAffine(r, M, (W, H), borderMode=cv2.BORDER_REFLECT); al = cv2.warpAffine(al, M, (W, H))
        img = over(img, r, al)
    return img


def crown_masks():
    cw, chh = 360, 620
    # white crown: bowling-pin profile
    ys = np.linspace(560, 110, 60)
    def hw(y):
        u = (560 - y) / 450
        return 120 * (1 - u) ** 0.8 + 34 * u
    left = [(cw / 2 - hw(y), y) for y in ys]; right = [(cw / 2 + hw(y), y) for y in ys[::-1]]
    def fw(d, s):
        d.polygon([(x * s, y * s) for x, y in left + right], fill=255)
        d.ellipse([(cw / 2 - 44) * s, 50 * s, (cw / 2 + 44) * s, 140 * s], fill=255)
        d.rectangle([(cw / 2 - 128) * s, 540 * s, (cw / 2 + 128) * s, 590 * s], fill=255)
    white = mask_draw(cw, chh, fw)
    def fr(d, s):
        P = lambda pts: [(x * s, y * s) for x, y in pts]
        d.polygon(P([(70, 600), (270, 600), (276, 250), (236, 236), (232, 452), (150, 470), (78, 488)]), fill=255)
        d.ellipse([60 * s, 570 * s, 290 * s, 625 * s], fill=255)
        pts = []
        for i in range(90):
            a = i / 89
            ang = -0.25 * math.pi - a * math.pi * 2.1
            rr = 22 + 105 * (1 - a) ** 0.9
            cx, cy = 150 - a * 40, 330 - a * 60
            pts.append((cx + math.cos(ang) * rr * 0.8, cy + math.sin(ang) * rr))
        pts = [(232, 470)] + pts
        d.line(P(pts), fill=255, width=int(13 * s), joint="curve")
    red = mask_draw(cw, chh, fr)
    return white, red


def shade_obj(mask, dark, mid, light, R=70, spec=0.9, rim="#ffd9a0"):
    """Volumetric shading: distance-transform dome -> normals -> key + rim + spec."""
    m8 = (mask > 0.5).astype(np.uint8)
    dt = cv2.distanceTransform(m8, cv2.DIST_L2, 5)
    u = np.clip(dt / R, 0, 1)
    h = np.sqrt(np.clip(u * (2 - u), 0, 1)) * R
    h = blur(h, 2.0)
    gx = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) / 8; gy = cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) / 8
    n = np.dstack([-gx, -gy, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    key = np.array([-0.55, -0.6, 0.58], np.float32); key /= np.linalg.norm(key)
    ndl = np.clip(n @ key, 0, 1)
    hv = key + np.array([0, 0, 1], np.float32); hv /= np.linalg.norm(hv)
    sp = np.clip(n @ hv, 0, 1) ** 40 * spec
    rimv = np.clip(1 - n[..., 2], 0, 1) ** 2 * np.clip(n[..., 0], 0, 1)
    base = lerp(col(dark), col(mid), ndl[..., None] ** 0.8)
    base = lerp(base, col(light), np.clip(ndl - 0.75, 0, 1)[..., None] * 3)
    rgb = base + sp[..., None] + rimv[..., None] * col(rim) * 0.9
    return rgb.astype(np.float32), mask




def double_crown():
    """White crown seated inside the red crown (pschent)."""
    wm, rm = crown_masks()
    dw = np.zeros((760, 420), np.float32); dr = dw.copy()
    wsc = cv2.resize(wm, (int(360 * 0.78), int(620 * 0.78)))
    dw[40:40 + wsc.shape[0], 25:25 + wsc.shape[1]] = wsc
    dr[140:760, 30:390] = np.maximum(dr[140:760, 30:390], rm)
    wrgb, _ = shade_obj(dw, "#6f685e", "#ece4d4", "#fffdf6", R=80)
    rrgb, _ = shade_obj(dr, "#3a0605", "#b0261c", "#ff7a58", R=60, rim="#ffb080")
    return over(wrgb * dw[..., None], rrgb, dr).astype(np.float32), np.maximum(dw, dr)
