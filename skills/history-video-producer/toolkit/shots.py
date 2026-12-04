"""Reusable animated shot types. Every shot: Shot(**spec).frame(u, dur) -> float RGB (H,W,3)."""
import math, sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from lib import *
import figs as F
from mapart import egypt_map, MW, MH, NILE, PLACES, along, DELTA_BRANCHES, APEX

_cache = {}


def cached(key, fn):
    if key not in _cache: _cache[key] = fn()
    return _cache[key]


def keyed(keys, u):
    """keys: [(u, v...)] -> eased interpolation of tuple values."""
    if u <= keys[0][0]: return keys[0][1:]
    for a, b in zip(keys, keys[1:]):
        if u <= b[0]:
            k = ease((u - a[0]) / max(1e-6, b[0] - a[0]))
            return tuple(lerp(x, y, k) for x, y in zip(a[1:], b[1:]))
    return keys[-1][1:]


def affine(cx, cy, zoom, angle=0.0):
    M = cv2.getRotationMatrix2D((cx, cy), angle, zoom)
    M[0, 2] += W / 2 - cx; M[1, 2] += H / 2 - cy
    return M


def tx(M, p):
    return (M[0, 0] * p[0] + M[0, 1] * p[1] + M[0, 2], M[1, 0] * p[0] + M[1, 1] * p[1] + M[1, 2])


def warp(img, M, border=cv2.BORDER_REFLECT):
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=border)


def solid(m, c): return np.broadcast_to(col(c) if isinstance(c, str) else np.array(c, np.float32), m.shape + (3,))


# ------------------------------------------------------------------ text overlays (screen space)
_tcache = {}


def text_layer(s, style, size):
    key = (s, style, size)
    if key not in _tcache:
        if style == "metal":
            _tcache[key] = metallic(pad(text_mask(s, CARDO_B, size, 0.08), int(size * 0.3)), glow=0.45)
        elif style == "stamp":
            _tcache[key] = metallic(pad(text_mask(s, CARDO_B, size, 0.04), int(size * 0.3)), glow=0.7)
        elif style == "caps":
            m = text_mask(s, MONT, size, 0.45, 450); _tcache[key] = (solid(m, "#f6e6c4").copy(), m)
        elif style == "label":
            m = text_mask(s, MONT, size, 0.25, 600); _tcache[key] = (solid(m, "#fff2d8").copy(), m)
        elif style == "serif":
            m = text_mask(s, CARDO_B, size, 0.06); _tcache[key] = (solid(m, "#f8ecd2").copy(), m)
        elif style == "red":
            m = text_mask(s, CARDO_B, size, 0.06); _tcache[key] = (solid(m, "#ff5a3a").copy(), m)
        elif style == "dark":
            m = text_mask(s, MONT, size, 0.35, 600); _tcache[key] = (solid(m, "#2a1a0c").copy(), m)
    return _tcache[key]


def draw_texts(img, texts, u, dur):
    for T in texts:
        s, x, y = T["s"], T.get("x", W / 2), T.get("y", 540)
        u0, u1 = T.get("u0", 0.3), T.get("u1", dur - 0.3)
        if u < u0 - 0.01 or u > u1 + 0.5: continue
        style, size = T.get("st", "metal"), T.get("size", 90)
        a = ease(ramp(u, u0, u0 + 0.45)) * (1 - ease(ramp(u, u1, u1 + 0.45)))
        rgb, m = text_layer(s, style, size)
        sc = 1.0
        anim = T.get("anim", "fade")
        if anim == "slam":
            k = ease_out(ramp(u, u0, u0 + 0.22)); sc = lerp(1.8, 1.0, k); a = min(1, k * 1.5) * (1 - ease(ramp(u, u1, u1 + 0.45)))
        elif anim == "rise":
            y += (1 - ease_out(ramp(u, u0, u0 + 0.6))) * 40
        elif anim == "grow":
            sc = 1 + 0.06 * ease(ramp(u, u0, u1))
        if style in ("caps", "label", "serif", "red"):
            sh = np.clip(blur(m, 5) * 1.6, 0, 1)
            place_c(img, np.zeros(m.shape + (3,), np.float32), sh, x + 3, y + 4, sc, a * 0.75)
        place_c(img, rgb, m, x, y, sc, a)
        if T.get("strike") is not None and u > T["strike"]:
            k = ease(ramp(u, T["strike"], T["strike"] + 0.3))
            w = int(m.shape[1] * sc * k); x0 = int(x - m.shape[1] * sc / 2)
            img[int(y) - 3:int(y) + 3, max(0, x0):max(0, x0 + w)] = col("#ff4a2a") * 1.2
        if anim == "slam" and u0 <= u < u0 + 0.6:
            q = u - u0; img += math.exp(-q * 10) * 0.25


def common_fx(img, S, u, dur, parts):
    for name, p in parts.items():
        if name == "dust": p.draw(img, u, col("#ffdcaa") * 0.7)
        elif name == "embers": p.draw(img, u, col("#ff9a40") * 1.5)
        elif name == "sand": p.draw(img, u, col("#e8c48a") * 0.9)
        elif name == "stars": p.draw(img, u, col("#dfe6ff") * 0.6)
        elif name == "snow": p.draw(img, u, col("#ffffff") * 0.7)
    for f in S.get("flash", []):
        if f <= u < f + 0.5: img += math.exp(-(u - f) * 9) * col("#fff0d8") * 0.9
    for (f, cx, cy) in S.get("shock", []):
        if f <= u < f + 1.1:
            q = u - f; img[:] = shockwave(img, cx, cy, 60 + q * 1500, 60, 26 * math.exp(-q * 2.5))
    for b in parts.get("_bursts", []): b.draw(img, u, col("#ffc060") * 1.8)
    return img


def make_parts(S):
    parts = {}
    for name in S.get("fx", []):
        if name == "dust": parts[name] = Motes(110, 5, speed=(6, 22), size=(1, 2.4))
        elif name == "embers": parts[name] = Motes(120, 6, speed=(30, 90), size=(1, 2.6), drift=(0.15, -1))
        elif name == "sand": parts[name] = Motes(200, 7, speed=(80, 220), size=(1, 2.2), drift=(1, 0.1))
        elif name == "stars": parts[name] = Motes(180, 8, speed=(1, 3), size=(0.8, 1.8))
        elif name == "snow": parts[name] = Motes(160, 9, speed=(30, 70), size=(1.5, 3), drift=(0.1, 1))
    parts["_bursts"] = [Burst(180, 11 + i, b[1], b[2], b[0], speed=(300, 1500), life=(0.5, 1.4), grav=300) for i, b in enumerate(S.get("burst", []))]
    return parts


def shake(img, S, u):
    for f in S.get("shake", []):
        if f <= u < f + 0.5:
            q = 1 - (u - f) / 0.5
            M = np.float32([[1, 0, math.sin(u * 93) * 16 * q], [0, 1, math.cos(u * 79) * 12 * q]])
            return cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT)
    return img


# ================================================================== MAP
class MapShot:
    def __init__(self, **S):
        self.S = S
        self.base, self.green, self.river, self.sea = cached("map", egypt_map)
        self.parts = make_parts(S)
        self.g8 = cached("g8", lambda: blur(self.green, 8)); self.g14 = cached("g14", lambda: blur(self.green, 14))
        self.g30 = cached("g30", lambda: blur(self.green, 30))

    def P(self, k): return PLACES[k] if isinstance(k, str) else k

    def frame(self, u, dur):
        S = self.S
        cz = keyed(S.get("cam", [(0, 1.0, 1600, 1500, 0)]), u)
        zoom, cx, cy = cz[0], cz[1], cz[2]; ang = cz[3] if len(cz) > 3 else 0
        M = affine(cx, cy, zoom, ang)
        img = warp(self.base, M)
        def wm(m): return warp(m, M, cv2.BORDER_CONSTANT)
        if "flood" in S:
            a, b = S["flood"]; k = ramp(u, a, b)
            if 0 < k < 1:
                fl = math.sin(k * math.pi)
                gmask = wm(self.g8)
                img = over(img, col("#3f86a8"), np.clip(gmask * 1.3, 0, 1) * fl * 0.85)
            if k >= 1 or k > 0.5:
                rich = ease(ramp(u, (a + b) / 2, b + 0.5))
                img = over(img, col("#1a2a12"), wm(self.green) * 0.55 * rich)
        if "kemet" in S:
            k = ease(ramp(u, S["kemet"], S["kemet"] + 0.8)) * (1 - 0.5 * ease(ramp(u, S["kemet"] + 3, S["kemet"] + 4)))
            img += wm(self.g14)[..., None] * col("#a8ff7a") * 0.35 * k
        if "deshret" in S:
            k = ease(ramp(u, S["deshret"], S["deshret"] + 0.8))
            des = np.clip(1 - wm(self.g30) * 2 - wm(self.sea) * 1.5, 0, 1)
            img = img * (1 - 0.35 * k * des[..., None]) + des[..., None] * col("#b8401c") * 0.35 * k
        if "tide" in S:
            a, b = S["tide"]; k = ease(ramp(u, a, b))
            yfront = lerp(2900, 300, k)
            yy = np.arange(MH, dtype=np.float32)[:, None]
            front = np.clip((yy - yfront) / 120, 0, 1) * np.ones((1, MW), np.float32)
            key = ("tidegreen",)
            gw = cached(key, lambda: blur(np.clip(self.green * 1.4, 0, 1), 18))
            m = wm((gw * front).astype(np.float32))
            edge = wm((gw * np.exp(-((yy - yfront) / 60) ** 2)).astype(np.float32))
            img = over(img, col("#e8b04a"), m * 0.55 * (k > 0))
            img += edge[..., None] * col("#ffd27a") * 1.4
        if "flow" in S and u >= S["flow"]:
            fa = ease(ramp(u, S["flow"], S["flow"] + 1))
            path = NILE  # south -> north
            layer = np.zeros((H, W), np.float32)
            n = 26
            for i in range(n):
                k = ((i / n) + u * 0.06) % 1.0
                p, _ = along(path, k)
                q = tx(M, p)
                if 0 <= q[0] < W and 0 <= q[1] < H:
                    cv2.circle(layer, (int(q[0]), int(q[1])), max(2, int(7 * zoom)), 1.0, -1, cv2.LINE_AA)
            img += blur(layer, 4)[..., None] * col("#bff0ff") * 1.3 * fa
        if "split" in S:
            u0, ysplit = S["split"]
            k = ease(ramp(u, u0, u0 + 0.8))
            if k > 0:
                p0, p1 = tx(M, (0, ysplit)), tx(M, (MW * k, ysplit))
                lay = np.zeros((H, W), np.float32)
                cv2.line(lay, (int(p0[0]), int(p0[1])), (int(p1[0]), int(p1[1])), 1.0, 4, cv2.LINE_AA)
                img += (lay + blur(lay, 8) * 2)[..., None] * col("#ffcf70")
        if "storm" in S:
            s0 = S["storm"]
            k = ease(ramp(u, s0, s0 + 0.6))
            img *= 1 - 0.45 * k
            for f in (s0 + 0.5, s0 + 1.3, s0 + 1.55):
                if f <= u < f + 0.18:
                    img += (1 - (u - f) / 0.18) * col("#dfe8ff") * 0.9
        # routes
        for R in S.get("routes", []):
            pts, a, d_ = [self.P(p) for p in R[0]], R[1], R[2]
            c = R[3] if len(R) > 3 else "#ff5a2a"
            k = ease(ramp(u, a, a + d_))
            if k <= 0: continue
            head, done = along(pts, k)
            sp = [tx(M, p) for p in done]
            lay = np.zeros((H, W), np.float32)
            cv2.polylines(lay, [np.int32(sp)], False, 1.0, max(3, int(7 * zoom)), cv2.LINE_AA)
            hq = tx(M, head)
            cv2.circle(lay, (int(hq[0]), int(hq[1])), max(6, int(14 * zoom)), 1.0, -1, cv2.LINE_AA)
            img = over(img, col(c), np.clip(lay, 0, 1) * 0.95)
            img += blur(lay, 10)[..., None] * col(c) * 0.8
        # cities / seals
        for C in S.get("cities", []):
            name, key, a = C[0], C[1], C[2]
            opt = C[3] if len(C) > 3 else {}
            if u < a: continue
            p = tx(M, self.P(key))
            k = ease_out(ramp(u, a, a + 0.4))
            dead = opt.get("kill") is not None and u > opt["kill"]
            blaze = opt.get("blaze") is not None and u > opt["blaze"]
            r = int((16 if not opt.get("seal") else 30) * (0.4 + 0.6 * k) * (1.5 if blaze else 1) * (1 + (0.08 * math.sin(u * 6) if blaze else 0)))
            colr = (0.25, 0.22, 0.2) if dead else ((1.0, 0.72, 0.25) if not blaze else (1.0, 0.85, 0.4))
            lay = np.zeros((H, W), np.float32)
            cv2.circle(lay, (int(p[0]), int(p[1])), r + 4, 1.0, -1, cv2.LINE_AA)
            img = over(img, col("#2a1608"), lay * k)
            lay2 = np.zeros((H, W), np.float32)
            cv2.circle(lay2, (int(p[0]), int(p[1])), r, 1.0, -1, cv2.LINE_AA)
            img = over(img, np.array(colr, np.float32), lay2 * k)
            if not dead:
                img += blur(lay2, 12 if blaze else 6)[..., None] * np.array(colr, np.float32) * (1.6 if blaze else 0.6) * k
            if dead and opt.get("kill") is not None:
                q = u - opt["kill"]
                if q < 0.6:
                    img += blur(lay2, 20)[..., None] * col("#ff6a2a") * (1 - q / 0.6) * 1.5
            if opt.get("label", True):
                lr, lm = text_layer(name, "label", opt.get("size", 34))
                off = opt.get("off", (lm.shape[1] / 2 + r + 14, 0))
                sh = np.clip(blur(lm, 4) * 1.6, 0, 1)
                place_c(img, np.zeros(lm.shape + (3,), np.float32), sh, p[0] + off[0] + 2, p[1] + off[1] + 3, 1.0, k * (0.4 if dead else 0.8))
                place_c(img, lr, lm, p[0] + off[0], p[1] + off[1], 1.0, k * (0.45 if dead else 1))
        # pins
        for (key, a) in S.get("pins", []):
            if u < a: continue
            p = tx(M, self.P(key))
            k = ease_out(ramp(u, a, a + 0.35))
            y = p[1] - 60 - (1 - k) * 300
            lay = np.zeros((H, W), np.float32)
            cv2.circle(lay, (int(p[0]), int(y)), 22, 1.0, -1, cv2.LINE_AA)
            cv2.fillConvexPoly(lay, np.int32([(p[0] - 18, y + 10), (p[0] + 18, y + 10), (p[0], p[1])]), 1.0, cv2.LINE_AA)
            img = over(img, col("#c0281a"), lay)
            if a <= u < a + 1.0:
                q = u - a - 0.35
                if q > 0:
                    ring = np.zeros((H, W), np.float32)
                    cv2.circle(ring, (int(p[0]), int(p[1])), int(20 + q * 220), 1.0, 3, cv2.LINE_AA)
                    img += ring[..., None] * col("#ffd27a") * (1 - q / 0.65)
        # region labels in map space (fixed screen size)
        for L in S.get("labels", []):
            s, key, a, b = L[0], L[1], L[2], L[3]
            st = L[4] if len(L) > 4 else "caps"; size = L[5] if len(L) > 5 else 46
            if u < a - 0.01 or u > b + 0.5: continue
            p = tx(M, self.P(key))
            al = ease(ramp(u, a, a + 0.5)) * (1 - ease(ramp(u, b, b + 0.5)))
            draw_texts(img, [dict(s=s, x=p[0], y=p[1], u0=a, u1=b, st=st, size=size, anim="rise")], u, 1e9)
        if "border" in S:
            a, b = S["border"]; k = ease(ramp(u, a, b))
            if k > 0:
                cont = cached("cont", lambda: max(cv2.findContours((self.green > 0.4).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=len)[:, 0, :])
                n = int(len(cont) * k)
                if n > 2:
                    pts = cont[::-1][:n].astype(np.float32)
                    sp = np.stack([M[0, 0] * pts[:, 0] + M[0, 1] * pts[:, 1] + M[0, 2], M[1, 0] * pts[:, 0] + M[1, 1] * pts[:, 1] + M[1, 2]], 1)
                    lay = np.zeros((H, W), np.float32)
                    cv2.polylines(lay, [np.int32(sp)], False, 1.0, 3, cv2.LINE_AA)
                    img += (lay * 1.5 + blur(lay, 8) * 3)[..., None] * col("#ffcf60")
        img = common_fx(img, S, u, dur, self.parts)
        if S.get("dim"): img *= S["dim"]
        draw_texts(img, S.get("txt", []), u, dur)
        return shake(img, S, u)


# ================================================================== RELIEF
class ReliefShot:
    """Torch-lit carved relief from figure items. Optional palette slab frame."""

    def __init__(self, **S):
        self.S = S
        RW, RH = S.get("size", (2400, 1350))
        self.RW, self.RH = RW, RH
        items = S["items"]
        m = F.draw(RW, RH, items, 2)
        inc = F.draw(RW, RH, S.get("incise", []), 2) if S.get("incise") else np.zeros_like(m)
        stone = fbm(RH, RW, S.get("seed", 11), 7, 3); fine = fbm(RH, RW, S.get("seed", 11) + 1, 4, 60)
        dt = cv2.distanceTransform((m > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
        depth = S.get("depth", 14.0)
        h = np.sqrt(np.clip(dt / depth, 0, 1)) * 0.9 + blur(m, 3) * 0.15 - blur(inc, 1.3) * 0.45
        frame_m = None
        if S.get("slab"):
            sx0, sy0, sx1, sy1 = S["slab"]
            frame_m = F.draw(RW, RH, [(lambda p: p.poly(F.curve((sx0, sy1), (sx0 - 60, (sy0 + sy1) / 2), (sx0 + 80, sy0), 30) + F.curve((sx1 - 80, sy0), (sx1 + 60, (sy0 + sy1) / 2), (sx1, sy1), 30)), 0, 0, 1)], 2)
            h = h * frame_m + blur(frame_m, 10) * 0.6
        h += (stone - 0.5) * 0.18 + (fine - 0.5) * 0.06
        h = blur(h, 1.2)
        gx = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=5) / 32; gy = cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=5) / 32
        k = 7.0
        nx, ny, nz = -gx * k, -gy * k, np.ones_like(gx); n = np.sqrt(nx * nx + ny * ny + nz * nz)
        mat = col(S.get("stone", "#4a5446"))
        base = mat * (0.75 + 0.5 * stone[..., None]) + (fine[..., None] - 0.5) * 0.08
        if S.get("paint"):  # painted plaster: ochre figures
            base = col("#d8c09a") * (0.8 + 0.3 * stone[..., None])
            base = over(base, col(S["paint"]), blur(m, 0.8) * 0.9)
        base = base * (1 - 0.25 * blur(inc, 1.2)[..., None])
        if frame_m is not None:
            bg = col("#120c08") * (0.8 + 0.4 * fine[..., None])
            base = base * frame_m[..., None] + bg * (1 - frame_m[..., None])
        self.stack = np.dstack([nx / n, ny / n, nz / n, base, h]).astype(np.float32)
        self.groups = {}
        for name, gitems in S.get("groups", {}).items():
            self.groups[name] = F.draw(RW, RH, gitems, 1)
        self.parts = make_parts(S)
        self._g = np.mgrid[0:H, 0:W].astype(np.float32)

    def frame(self, u, dur):
        S = self.S
        cz = keyed(S.get("cam", [(0, 0.8, self.RW / 2, self.RH / 2)]), u)
        zoom, cx, cy = cz[0], cz[1], cz[2]
        M = affine(cx, cy, zoom)
        st = warp(self.stack, M)
        nx, ny, nz, base, h = st[..., 0], st[..., 1], st[..., 2], st[..., 3:6], st[..., 6]
        lx, ly, rad, inten = keyed(S.get("light", [(0, self.RW / 2, self.RH / 2 - 200, 1400, 1.0)]), u)
        fl = 0.9 + 0.1 * math.sin(u * 13) * math.sin(u * 7.7)
        sx, sy = tx(M, (lx, ly))
        yy, xx = self._g
        Lx, Ly, Lz = sx - xx, sy - yy, 260.0 * zoom - h * 40
        Ln = np.sqrt(Lx * Lx + Ly * Ly + Lz * Lz)
        ndl = np.clip((nx * Lx + ny * Ly + nz * Lz) / Ln, 0, 1)
        d = np.sqrt((xx - sx) ** 2 + (yy - sy) ** 2) / (rad * zoom)
        att = 1 / (1 + d * d * 2.2)
        torch = col(S.get("light_col", "#ffb867"))
        spec = ndl ** 24 * 0.3
        img = base * (ndl * att * inten * fl * 1.9)[..., None] * torch + (spec * att * inten)[..., None] * torch
        img += base * col("#6f86b0") * S.get("ambient", 0.07)
        # highlight groups
        for (name, a, b, c) in S.get("glow", []):
            k = ease(ramp(u, a, a + 0.5)) * (1 - ease(ramp(u, b, b + 0.5)))
            if k <= 0: continue
            g = warp(self.groups[name], M, cv2.BORDER_CONSTANT)
            img += (blur(g, 3) * 0.45 + blur(g, 16) * 0.4)[..., None] * col(c) * k
        # gold fill groups (carving turns gold, stays)
        for (name, a, c) in S.get("gild", []):
            k = ease(ramp(u, a, a + 0.6))
            if k <= 0: continue
            g = warp(self.groups[name], M, cv2.BORDER_CONSTANT)
            img = over(img, (base * 0 + col(c)) * (0.6 + 0.6 * ndl[..., None]), g * k * 0.85)
            img += blur(g, 14)[..., None] * col(c) * 0.5 * k
        # decode labels with leader lines
        for (s, p, a, b, off) in S.get("labels", []):
            if u < a or u > b + 0.5: continue
            k = ease(ramp(u, a, a + 0.4)) * (1 - ease(ramp(u, b, b + 0.4)))
            q = tx(M, p); lp = (q[0] + off[0], q[1] + off[1])
            lay = np.zeros((H, W), np.float32)
            cv2.line(lay, (int(q[0]), int(q[1])), (int(lp[0]), int(lp[1])), 1.0, 2, cv2.LINE_AA)
            cv2.circle(lay, (int(q[0]), int(q[1])), 7, 1.0, -1, cv2.LINE_AA)
            img += lay[..., None] * col("#ffd27a") * k * 1.2
            rgb, m = text_layer(s, "label", 32)
            bx = lp[0] + (m.shape[1] / 2 + 10) * (1 if off[0] >= 0 else -1)
            pad_ = np.zeros((m.shape[0] + 16, m.shape[1] + 30), np.float32); pad_[8:-8, 15:-15] = 1
            place_c(img, np.zeros(pad_.shape + (3,), np.float32), blur(pad_, 4), bx, lp[1], 1.0, k * 0.65)
            place_c(img, rgb, m, bx, lp[1], 1.0, k)
        img = common_fx(img, S, u, dur, self.parts)
        draw_texts(img, S.get("txt", []), u, dur)
        return shake(img, S, u)


# ================================================================== LAND / SILHOUETTE
SKIES = {
    "dawn": [(0, "#1c1c3e"), (0.4, "#5b3a66"), (0.62, "#c0607a"), (0.75, "#f3a060"), (1, "#f7c27a")],
    "day": [(0, "#3a6a9a"), (0.5, "#8ab4cc"), (0.75, "#e8d6a8"), (1, "#e8c890")],
    "sunset": [(0, "#200a18"), (0.4, "#7a2a2a"), (0.65, "#f08040"), (0.78, "#ffc070"), (1, "#ffcf80")],
    "night": [(0, "#04060e"), (0.5, "#0c1426"), (0.8, "#1c2440"), (1, "#2a2a40")],
    "red": [(0, "#14040a"), (0.45, "#5a1010"), (0.72, "#c8401c"), (1, "#f07a30")],
    "storm": [(0, "#06080e"), (0.5, "#1a2030"), (0.8, "#3a3a48"), (1, "#5a4a40")],
    "mist": [(0, "#26404e"), (0.45, "#6f8f90"), (0.65, "#c8bc98"), (1, "#b8b090")],
    "sepia": [(0, "#4a3a28"), (0.5, "#a8885a"), (0.8, "#d8bc88"), (1, "#c8a870")],
    "murk": [(0, "#0a1a12"), (0.5, "#16342a"), (1, "#0c2018")],
    "dusk": [(0, "#141030"), (0.45, "#4a2850"), (0.7, "#c8604a"), (1, "#e8a060")],
}
GROUNDS = {"desert": ("#7a4a26", "#3a1e0e"), "valley": ("#3a4a24", "#1a2410"), "dark": ("#1a1410", "#0a0806"),
           "delta": ("#4a6a40", "#1e3018"), "water": ("#1e3a4a", "#0a1820"), "sepia": ("#8a6a44", "#4a3a24"), "none": None}


def landscape(sky, ground, horizon, sun=None, hills=True, seed=1):
    img = vgrad(H, W + 400, [(p, col(c)) for p, c in SKIES[sky]])
    if sun:
        sx, sy, r, c = sun
        img += radial(H, W + 400, sx, sy, r * 4, 1.8)[..., None] * col(c) * 0.6
        img = over(img, solid(np.zeros((H, W + 400)), "#fff0c8"), radial(H, W + 400, sx, sy, r, 0.3))
    if hills and GROUNDS.get(ground):
        r = np.random.default_rng(seed)
        for k, (yb, shade) in enumerate(((horizon - 40, 0.55), (horizon - 10, 0.75))):
            pts = [(x, yb + r.uniform(-28, 18)) for x in range(-100, W + 600, 160)]
            m = mask_draw(W + 400, H, lambda d, s: d.polygon([(x * s, y * s) for x, y in pts + [(W + 600, H), (-100, H)]], fill=255), 1)
            img = over(img, col(GROUNDS[ground][0]) * shade + col(SKIES[sky][-1][1]) * (0.35 - k * 0.15), blur(m, 1.5))
    if GROUNDS.get(ground):
        g = vgrad(H, W + 400, [(0, col(GROUNDS[ground][0])), (1, col(GROUNDS[ground][1]))])
        n = fbm(H, W + 400, seed + 3, 5, 8)
        g = g * (0.8 + 0.35 * n[..., None])
        m = np.zeros((H, W + 400), np.float32); m[int(horizon):] = 1
        img = over(img, g, blur(m, 2))
    return img.astype(np.float32)


class LandShot:
    def __init__(self, **S):
        self.S = S
        bg = S.get("bg")
        if bg == "valley":
            from land2 import upper_egypt, compose_land
            self.L = cached("UE", upper_egypt); self.comp = compose_land; self.base = None
        elif bg == "delta":
            from land2 import lower_egypt, compose_land
            self.L = cached("LE", lower_egypt); self.comp = compose_land; self.base = None
        else:
            self.base = landscape(S.get("sky", "sunset"), S.get("ground", "desert"), S.get("horizon", 760), S.get("sun"), seed=S.get("seed", 1))
        self.layers = []
        for Ly in S.get("sil", []):
            m = F.draw(Ly.get("w", W + 600), Ly.get("h", H), Ly["items"], 2)
            rim = np.clip(m - cv2.warpAffine(m, np.float32([[1, 0, Ly.get("rimdx", -6)], [0, 1, 5]]), (m.shape[1], m.shape[0])), 0, 1)
            self.layers.append((Ly, m, blur(rim, 1.2)))
        self.parts = make_parts(S)

    def frame(self, u, dur):
        S = self.S
        if self.base is None:
            img = self.comp(self.L, u + S.get("t0", 0), sway=True)
        else:
            dx = S.get("pan", 0) * u
            x0 = int(np.clip(200 + dx, 0, 400))
            img = self.base[:, x0:x0 + W].copy()
        if S.get("smoke_back"): fx_smoke(img, u, S["smoke_back"])
        for (Ly, m, rim) in self.layers:
            a0 = Ly.get("u0", 0)
            if u < a0: continue
            al = ease(ramp(u, a0, a0 + Ly.get("fade", 0.6)))
            x = Ly.get("x", 0) + Ly.get("vx", 0) * (u - a0)
            y = Ly.get("y", 0)
            if "grow" in Ly:  # rising (e.g. walls being built): reveal from bottom
                k = ease(ramp(u, Ly["grow"][0], Ly["grow"][1]))
                cut = int(m.shape[0] - (m.shape[0] - Ly.get("top", 0)) * k)
                mm = m.copy(); mm[:cut] = 0; rr = rim.copy(); rr[:cut] = 0
            else:
                mm, rr = m, rim
            if "bob" in Ly: y -= abs(math.sin(u * Ly["bob"][1])) * Ly["bob"][0]
            if Ly.get("wrap"):
                off = int(x) % mm.shape[1]
                mm = np.roll(mm, off, axis=1); rr = np.roll(rr, off, axis=1); x = 0
            sl = slice(None)
            c = col(Ly.get("c", "#120a06"))
            a = mm[:, :] * al * Ly.get("alpha", 1.0)
            place(img, np.broadcast_to(c, mm.shape + (3,)), a, x - (mm.shape[1] - W) / 2 if not Ly.get("wrap") else -(mm.shape[1] - W) / 2, y)
            if Ly.get("rim", True):
                place_add(img, rr[..., None] * col(Ly.get("rimc", "#ffb060")) * 1.4 * al, x - (mm.shape[1] - W) / 2 if not Ly.get("wrap") else -(mm.shape[1] - W) / 2, y)
            if Ly.get("glowc"):
                place_add(img, blur(mm, 18)[..., None] * col(Ly["glowc"]) * 0.6 * al, x - (mm.shape[1] - W) / 2, y)
        for (lx, ly, r, c, a0) in S.get("lamps", []):
            if u < a0: continue
            fl = 0.85 + 0.15 * math.sin(u * 11 + lx)
            img += radial(H, W, lx, ly, r, 2.0)[..., None] * col(c) * fl
        if S.get("smoke"): fx_smoke(img, u, S["smoke"])
        if "lightning" in S:
            for f in S["lightning"]:
                if f <= u < f + 0.2: img += (1 - (u - f) / 0.2) * col("#dfe8ff") * 0.8
        if S.get("tint"):
            c, a = S["tint"]; img = img * (1 - a) + img.mean(2, keepdims=True) * col(c) * 1.6 * a
        if S.get("stone_at") is not None and u > S["stone_at"]:
            k = ease(ramp(u, S["stone_at"], S["stone_at"] + 0.6))
            gray = img.mean(2, keepdims=True) * col("#8a8478") * 1.4
            n = cached("stone_n", lambda: fbm(H, W, 91, 6, 6))
            img = lerp(img, gray * (0.7 + 0.5 * n[..., None]), k)
        img = common_fx(img, S, u, dur, self.parts)
        if S.get("grain_old"):
            img = img * (0.92 + 0.08 * np.random.default_rng(int(u * 24)).random((H, 1, 1)).astype(np.float32))
        draw_texts(img, S.get("txt", []), u, dur)
        return shake(img, S, u)


def fx_smoke(img, u, n):
    sm = cached("smoke", lambda: blur(radial(400, 400, 200, 200, 190, 1.2), 20))
    r = np.random.default_rng(5)
    for i in range(n):
        x0, sp, sc = r.uniform(-200, W), r.uniform(20, 60), r.uniform(1.4, 2.6)
        x = (x0 + u * sp) % (W + 600) - 300; y = r.uniform(250, 700) + math.sin(u * 0.4 + i) * 40
        m = cv2.resize(sm, None, fx=sc, fy=sc)
        place(img, solid(m, "#3a302a"), m * 0.55, x - m.shape[1] / 2, y - m.shape[0] / 2)


# ================================================================== OBJECTS
def obj_asset(kind):
    from land2 import crown_masks, shade_obj
    if kind in ("white", "red"):
        wm, rm = cached("crowns", crown_masks)
        return shade_obj(wm, "#6f685e", "#ece4d4", "#fffdf6", R=90) if kind == "white" else shade_obj(rm, "#3a0605", "#b0261c", "#ff7a58", R=60, rim="#ffb080")
    if kind == "double":
        from land2 import double_crown
        return cached("double", double_crown)
    if kind == "palette":
        m = F.draw(700, 1000, [(lambda p: p.poly(F.curve((140, 960), (40, 520), (200, 60), 30) + F.curve((500, 60), (660, 520), (560, 960), 30)), 0, 0, 1),
                               ], 2)
        sh = shade_obj(m, "#0e1a14", "#3e5a48", "#9ab8a0", R=40, spec=0.6)
        rgb = sh[0] * (0.85 + 0.3 * fbm(1000, 700, 3, 5, 8)[..., None])
        return rgb, m
    if kind == "macehead":
        m = F.draw(600, 600, [(lambda p: (p.ell(300, 330, 230, 210), p.rect(260, 80, 340, 160)), 0, 0, 1)], 2)
        rgb, a = shade_obj(m, "#5a4a30", "#d8c8a0", "#fff8e0", R=160, spec=0.4)
        bands = F.draw(600, 600, [(lambda p: [p.line([(90 + k * 30, 260 + k * 8), (510 - k * 30, 260 + k * 8)], 3) for k in range(3)], 0, 0, 1)], 1)
        return rgb * (1 - 0.3 * bands[..., None]), a
    if kind == "jar":
        m = F.draw(300, 400, [(F.jar, 150, 380, 1.2)], 2)
        return shade_obj(m, "#4a2410", "#b06a3a", "#f0b080", R=70, spec=0.3)
    if kind == "sherd":
        m = F.draw(420, 320, [(lambda p: p.poly([(20, 140), (120, 30), (330, 20), (400, 160), (300, 290), (80, 300)]), 0, 0, 1)], 2)
        return shade_obj(m, "#3a1e10", "#a8643a", "#e8a070", R=30, spec=0.2)
    if kind == "seal":
        m = F.draw(260, 520, [(lambda p: p.rect(40, 20, 220, 500), 0, 0, 1)], 2)
        return shade_obj(m, "#2a2420", "#8a8070", "#e0d8c8", R=90, spec=0.7)
    if kind == "vulture":
        m = F.draw(500, 360, [(F.falcon, 250, 330, 0.9, False, {"wings": True})], 2)
        return shade_obj(m, "#5a3608", "#e0b040", "#fff4b0", R=12)
    if kind == "cobra":
        m = F.draw(300, 400, [(lambda p: (p.line(F.curve((80, 380), (260, 360), (200, 240)) + F.curve((200, 240), (120, 160), (160, 60)), 26), p.ell(160, 70, 40, 46)), 0, 0, 1)], 2)
        return shade_obj(m, "#5a3608", "#e0b040", "#fff4b0", R=12)
    if kind == "lotus":
        m = F.draw(300, 400, [(F.lotus, 150, 390, 1.0)], 2)
        return shade_obj(m, "#0c2a4a", "#3a7ac8", "#b8dcff", R=10)
    if kind == "papyrus":
        m = F.draw(400, 400, [(F.papyrus, 200, 390, 1.0)], 2)
        return shade_obj(m, "#0c2a10", "#3a8a3a", "#b8f0a0", R=10)
    if kind == "clay":
        m = np.zeros((300, 1300), np.float32); m[40:260, 20:1280] = 1; m = blur(m, 6)
        return shade_obj(m, "#3a2414", "#8a5a34", "#c89060", R=40, spec=0.2)
    raise KeyError(kind)


class ObjectShot:
    def __init__(self, **S):
        self.S = S
        bgk = S.get("bg", "stone")
        n = fbm(H, W, 81, 6, 5)
        if bgk == "sand":
            self.bg = col("#4a3018") * (0.6 + 0.6 * n[..., None])
        elif bgk == "sky":
            self.bg = landscape("dusk", "none", 900)
        else:
            self.bg = col("#1e1a16") * (0.6 + 0.6 * n[..., None])
        self.objs = [(o, obj_asset(o["k"])) for o in S["objs"]]
        self.parts = make_parts(S)

    def frame(self, u, dur):
        S = self.S
        img = self.bg.copy()
        lx, ly = keyed(S.get("spot", [(0, W / 2, 380)]), u)[:2]
        img = img * (0.25 + 1.3 * radial(H, W, lx, ly + 200, 900, 1.4)[..., None])
        for o, (rgb, a) in self.objs:
            a0 = o.get("u0", 0)
            if u < a0: continue
            k = ease_out(ramp(u, a0, a0 + o.get("fade", 0.6)))
            x, y, s = keyed(o.get("path", [(0, o.get("x", W / 2), o.get("y", 540), o.get("s", 1.0))]), u)
            y += math.sin(u * 1.5 + x) * o.get("bob", 0)
            rgb2, a2 = rgb, a
            if o.get("spin"):
                c = math.cos(u * o["spin"])
                sxk = 0.55 + 0.45 * abs(c)
                rgb2 = cv2.resize(rgb, (max(1, int(rgb.shape[1] * sxk)), rgb.shape[0])); a2 = cv2.resize(a, (rgb2.shape[1], rgb.shape[0]))
                hl = np.exp(-((np.linspace(-1, 1, rgb2.shape[1]) - math.sin(u * o["spin"]) * 0.6) / 0.25) ** 2).astype(np.float32)
                rgb2 = rgb2 + hl[None, :, None] * 0.25
            if o.get("glow"):
                g = blur(a2, 26); gs = cv2.resize(g, None, fx=s, fy=s)
                place_add(img, gs[..., None] * col(o["glow"]) * 0.8 * k, x - gs.shape[1] / 2, y - gs.shape[0] / 2)
            shadow = cv2.resize(blur(a2, 12), None, fx=s, fy=s * 0.25)
            place(img, np.zeros(shadow.shape + (3,), np.float32), shadow * 0.5 * k, x - shadow.shape[1] / 2, y + a2.shape[0] * s * 0.45)
            place_c(img, rgb2, a2, x, y, s * (0.9 + 0.1 * k), k)
            if o.get("ignite") is not None and u > o["ignite"]:
                q = ease(ramp(u, o["ignite"], o["ignite"] + 0.5))
                gs = cv2.resize(blur(a2, 8), None, fx=s, fy=s)
                place_add(img, gs[..., None] * col("#ffb040") * 1.4 * q, x - gs.shape[1] / 2, y - gs.shape[0] / 2)
        if S.get("smokefig"):
            for (items, a0, x0) in S["smokefig"]:
                if u < a0: continue
                m = cached(("sf", id(items)), lambda: blur(F.draw(W, H, items, 1), 3))
                n = cached("sfn", lambda: fbm(H, W, 33, 5, 6))
                k = ease(ramp(u, a0, a0 + 1.2)) * (1 - ease(ramp(u, a0 + 2.8, a0 + 3.6)))
                wob = np.roll(m, int(math.sin(u * 2) * 6), axis=1) * (0.5 + 0.5 * n)
                img += wob[..., None] * col("#8a8090") * 0.55 * k
        img = common_fx(img, S, u, dur, self.parts)
        draw_texts(img, S.get("txt", []), u, dur)
        return shake(img, S, u)


# ================================================================== TYPE
class TypeShot:
    def __init__(self, **S):
        self.S = S
        n = fbm(H, W, 85, 6, 5)
        b = S.get("bg", "stone")
        if b == "black": self.bg = np.zeros((H, W, 3), np.float32) + col("#06050a")
        elif b == "parch": self.bg = col("#c8a874") * (0.7 + 0.45 * n[..., None])
        else: self.bg = col("#1a1612") * (0.6 + 0.6 * n[..., None])
        self.parts = make_parts(S)

    def frame(self, u, dur):
        S = self.S
        img = self.bg * (0.5 + 0.9 * radial(H, W, W / 2, 480, 1000, 1.3)[..., None])
        z = 1 + 0.04 * ease(u / max(dur, 0.1))
        img = cam(img, z)
        for (s, x, y, a, b, size) in S.get("counters", []):
            if u < a - 0.3: continue
            k = ease(ramp(u, a, b))
            v = int(round(s * k))
            draw_texts(img, [dict(s=f"{v:,}", x=x, y=y, u0=a, u1=1e9, st="metal", size=size)], u, 1e9)
        img = common_fx(img, S, u, dur, self.parts)
        draw_texts(img, S.get("txt", []), u, dur)
        return shake(img, S, u)


# ================================================================== SPLIT
class SplitShot:
    def __init__(self, **S):
        self.S = S; self.a = build(S["a"]); self.b = build(S["b"])

    def frame(self, u, dur):
        A = self.a.frame(u, dur); B = self.b.frame(u, dur)
        k = ease(ramp(u, 0, 0.6)); half = int(W / 2 + (1 - k) * W / 2)
        out = A.copy()
        out[:, :half] = A[:, W // 4:W // 4 + half] if half <= W * 3 // 4 else A[:, :half]
        out[:, half:] = B[:, W // 4:W // 4 + (W - half)]
        out[:, max(0, half - 3):half + 3] = col("#ffcf70") * 1.4
        draw_texts(out, self.S.get("txt", []), u, dur)
        return out


KINDS = {"map": MapShot, "relief": ReliefShot, "land": LandShot, "obj": ObjectShot, "type": TypeShot, "split": SplitShot}


def build(spec):
    spec = dict(spec); k = spec.pop("k")
    return KINDS[k](**spec)
