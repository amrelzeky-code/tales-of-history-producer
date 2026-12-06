"""Image toolkit: float32 RGB in [0,1], numpy + OpenCV."""
import math, random, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
FONTS = "/usr/share/fonts/truetype/google-fonts/ofl"
CARDO_B = f"{FONTS}/cardo/Cardo-Bold.ttf"
CARDO = f"{FONTS}/cardo/Cardo-Regular.ttf"
MONT = f"{FONTS}/montserrat/Montserrat[wght].ttf"
if not os.path.exists(CARDO_B):  # Windows fallbacks (no Cardo/Montserrat installed)
    CARDO_B, CARDO, MONT = "C:/Windows/Fonts/palab.ttf", "C:/Windows/Fonts/pala.ttf", "C:/Windows/Fonts/bahnschrift.ttf"


def ease(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


def ease_out(x):
    x = min(1.0, max(0.0, x)); return 1 - (1 - x) ** 3


def ease_in(x):
    x = min(1.0, max(0.0, x)); return x ** 3


def ramp(t, a, b):
    return 0.0 if t <= a else 1.0 if t >= b else (t - a) / (b - a)


def fbm(h, w, seed=0, octaves=6, base=4, persistence=0.55):
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        n = base * (2 ** o)
        g = rng.random((max(2, int(n * h / w) + 2), n + 2)).astype(np.float32)
        out += cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC) * amp
        tot += amp; amp *= persistence
    out /= tot
    out -= out.min(); out /= max(1e-6, out.max())
    return out


def blur(a, s):
    if s <= 0: return a
    k = int(s * 3) * 2 + 1
    return cv2.GaussianBlur(a, (k, k), s)


def lerp(a, b, t):
    return a + (b - a) * t


def col(hexs):
    hexs = hexs.lstrip("#")
    return np.array([int(hexs[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def vgrad(h, w, stops):
    """Vertical gradient. stops = [(pos, rgb), ...]"""
    ys = np.linspace(0, 1, h, dtype=np.float32)
    out = np.zeros((h, w, 3), np.float32)
    for c in range(3):
        xs = [s[0] for s in stops]; vs = [s[1][c] for s in stops]
        out[:, :, c] = np.interp(ys, xs, vs)[:, None]
    return out


def radial(h, w, cx, cy, r, power=2.0):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt((x - cx) ** 2 + (y - cy) ** 2) / r
    return np.clip(1 - d, 0, 1) ** power


def mask_draw(w, h, fn, ss=2):
    """Draw with PIL at ss supersampling -> float mask [0,1]."""
    im = Image.new("L", (w * ss, h * ss), 0)
    fn(ImageDraw.Draw(im), ss)
    return cv2.resize(np.asarray(im, np.float32) / 255, (w, h), interpolation=cv2.INTER_AREA)


def over(dst, rgb, a):
    a = a[..., None] if a.ndim == 2 else a
    return dst * (1 - a) + rgb * a


def screen(dst, rgb):
    return 1 - (1 - dst) * (1 - np.clip(rgb, 0, 1))


def place(dst, rgb, a, x, y):
    """Alpha-composite rgb/a (h,w) onto dst with top-left at x,y (clipped)."""
    H_, W_ = dst.shape[:2]; h, w = a.shape[:2]
    x, y = int(round(x)), int(round(y))
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W_, x + w), min(H_, y + h)
    if x1 <= x0 or y1 <= y0: return dst
    sa = a[y0 - y:y1 - y, x0 - x:x1 - x][..., None]
    dst[y0:y1, x0:x1] = dst[y0:y1, x0:x1] * (1 - sa) + rgb[y0 - y:y1 - y, x0 - x:x1 - x] * sa
    return dst


def place_add(dst, rgb, x, y):
    H_, W_ = dst.shape[:2]; h, w = rgb.shape[:2]
    x, y = int(round(x)), int(round(y))
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W_, x + w), min(H_, y + h)
    if x1 <= x0 or y1 <= y0: return dst
    dst[y0:y1, x0:x1] += rgb[y0 - y:y1 - y, x0 - x:x1 - x]
    return dst


def scale_rgba(rgb, a, s):
    if abs(s - 1) < 1e-3: return rgb, a
    h, w = a.shape[:2]
    nw, nh = max(1, int(w * s)), max(1, int(h * s))
    return cv2.resize(rgb, (nw, nh), interpolation=cv2.INTER_LINEAR), cv2.resize(a, (nw, nh), interpolation=cv2.INTER_LINEAR)


def place_c(dst, rgb, a, cx, cy, s=1.0, alpha=1.0):
    rgb2, a2 = scale_rgba(rgb, a, s)
    return place(dst, rgb2, a2 * alpha, cx - a2.shape[1] / 2, cy - a2.shape[0] / 2)


def cam(img, zoom=1.0, cx=None, cy=None, angle=0.0, out=(W, H)):
    """Camera crop: zoom around (cx,cy) in source px."""
    h, w = img.shape[:2]
    cx = w / 2 if cx is None else cx; cy = h / 2 if cy is None else cy
    s = zoom * min(out[0] / w, out[1] / h) if False else zoom * max(out[0] / w, out[1] / h)
    M = cv2.getRotationMatrix2D((cx, cy), angle, s)
    M[0, 2] += out[0] / 2 - cx; M[1, 2] += out[1] / 2 - cy
    return cv2.warpAffine(img, M, out, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


# --------------------------------------------------------------- text
def text_mask(s, font=CARDO_B, size=120, tracking=0.0, wght=None):
    f = ImageFont.truetype(font, size)
    if wght is not None:
        try: f.set_variation_by_axes([wght])
        except Exception: pass
    widths = [f.getlength(ch) for ch in s]
    tw = int(sum(widths) + tracking * size * (len(s) - 1)) + size
    hgt = int(size * 1.5)
    im = Image.new("L", (tw, hgt), 0)
    d = ImageDraw.Draw(im)
    x = size / 2
    for ch, wd in zip(s, widths):
        d.text((x, size * 0.15), ch, font=f, fill=255)
        x += wd + tracking * size
    m = np.asarray(im, np.float32) / 255
    ys, xs = np.where(m > 0.01)
    if len(xs) == 0: return m
    pad = int(size * 0.25)
    return m[max(0, ys.min() - pad):ys.max() + pad, max(0, xs.min() - pad):xs.max() + pad]


def metallic(mask, base=("#5a3a0e", "#f6d77a", "#fff4c8", "#b07a1c", "#4a2c08"), light=(-0.6, -0.8), bevel=3.0, glow=0.0, glow_col="#ffb040"):
    """Gold bevelled fill for a mask. Returns rgb, alpha."""
    h, w = mask.shape
    stops = [(i / (len(base) - 1), col(c)) for i, c in enumerate(base)]
    g = vgrad(h, w, stops)
    hb = blur(mask, bevel)
    gx = cv2.Sobel(hb, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(hb, cv2.CV_32F, 0, 1, ksize=3)
    sh = (gx * light[0] + gy * light[1]) * 2.2
    rgb = np.clip(g * (0.75 + 0.5 * sh[..., None]) + np.clip(sh, 0, 1)[..., None] * 0.35, 0, 1.2)
    a = mask.copy()
    if glow > 0:
        gl = blur(mask, 14) * glow
        rgb = rgb * a[..., None] + col(glow_col) * gl[..., None] * (1 - a[..., None])
        a = np.clip(a + gl, 0, 1)
        rgb = rgb / np.maximum(a[..., None], 1e-4)
    return rgb.astype(np.float32), a.astype(np.float32)


def pad(mask, p):
    return cv2.copyMakeBorder(mask, p, p, p, p, cv2.BORDER_CONSTANT, value=0)


# --------------------------------------------------------------- post
_grain = None


def post(img, t, bloom=0.35, grain=0.035, vig=0.45, bars=True, ca=0.0, grade=None):
    global _grain
    out = np.clip(img, 0, 4)
    if bloom > 0:
        small = cv2.resize(out, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        br = np.clip(small - 0.65, 0, None)
        b = blur(br, 6) + blur(br, 18) * 0.7
        out = out + cv2.resize(b, (W, H), interpolation=cv2.INTER_LINEAR) * bloom
    if grade is not None:
        lift, gain = grade
        out = out * np.array(gain, np.float32) + np.array(lift, np.float32)
    if ca > 0:
        sh = int(ca)
        out[:, :, 0] = np.roll(out[:, :, 0], sh, axis=1)
        out[:, :, 2] = np.roll(out[:, :, 2], -sh, axis=1)
    if vig > 0:
        if "v" not in post.__dict__:
            y, x = np.mgrid[0:H, 0:W].astype(np.float32)
            d = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.62)) ** 2)
            post.v = np.clip(1 - np.clip(d - 0.45, 0, 1) ** 1.6, 0, 1).astype(np.float32)
        out = out * (1 - vig + vig * post.v[..., None])
    # filmic tone curve
    out = out / (1 + 0.25 * out) * 1.25
    if grain > 0:
        if _grain is None:
            _grain = [np.random.default_rng(i).normal(0, 1, (H // 2, W // 2)).astype(np.float32) for i in range(6)]
        g = cv2.resize(_grain[int(t * 24) % 6], (W, H), interpolation=cv2.INTER_LINEAR)
        out = out + g[..., None] * grain * (0.4 + 0.6 * out)
    if bars:
        bh = 132
        out[:bh] = 0; out[-bh:] = 0
    return np.clip(out, 0, 1)


# --------------------------------------------------------------- particles
class Motes:
    """Deterministic drifting particles; positions a pure function of time."""

    def __init__(self, n, seed, area=(W, H), speed=(5, 25), size=(1.0, 3.0), drift=(-1, -0.3)):
        r = np.random.default_rng(seed)
        self.x = r.random(n) * area[0]; self.y = r.random(n) * area[1]
        self.sp = r.uniform(*speed, n); self.sz = r.uniform(*size, n)
        self.ph = r.random(n) * 6.28; self.area = area; self.drift = np.array(drift)
        self.br = r.uniform(0.4, 1.0, n)

    def pos(self, t):
        x = (self.x + self.drift[0] * self.sp * t + np.sin(t * 0.7 + self.ph) * 18) % self.area[0]
        y = (self.y + self.drift[1] * self.sp * t + np.cos(t * 0.5 + self.ph) * 12) % self.area[1]
        return x, y

    def draw(self, img, t, color, lightfn=None, gain=1.0):
        x, y = self.pos(t)
        layer = np.zeros(img.shape[:2], np.float32)
        for i in range(len(x)):
            b = self.br[i] * gain * (lightfn(x[i], y[i]) if lightfn else 1.0)
            if b < 0.02: continue
            cv2.circle(layer, (int(x[i] * 4), int(y[i] * 4)), int(self.sz[i] * 4), float(b), -1, cv2.LINE_AA, shift=2)
        layer = blur(layer, 1.2)
        img += layer[..., None] * np.array(color, np.float32)
        return img


class Burst:
    """Radial burst of sparks/sand from a point at time t0."""

    def __init__(self, n, seed, cx, cy, t0, speed=(300, 1400), life=(0.6, 1.8), grav=400, size=(1.5, 4)):
        r = np.random.default_rng(seed)
        a = r.random(n) * 6.283
        v = r.uniform(*speed, n)
        self.vx, self.vy = np.cos(a) * v, np.sin(a) * v * 0.7
        self.life = r.uniform(*life, n); self.sz = r.uniform(*size, n)
        self.cx, self.cy, self.t0, self.g = cx, cy, t0, grav

    def draw(self, img, t, color, gain=1.0):
        dt = t - self.t0
        if dt < 0 or dt > self.life.max(): return img
        layer = np.zeros(img.shape[:2], np.float32)
        drag = (1 - np.exp(-2.5 * dt)) / 2.5
        x = self.cx + self.vx * drag; y = self.cy + self.vy * drag + 0.5 * self.g * dt * dt
        fade = np.clip(1 - dt / self.life, 0, 1)
        for i in range(len(x)):
            if fade[i] <= 0: continue
            cv2.circle(layer, (int(x[i] * 4), int(y[i] * 4)), int(self.sz[i] * 4), float(fade[i] * gain), -1, cv2.LINE_AA, shift=2)
        layer = blur(layer, 1.0)
        img += layer[..., None] * np.array(color, np.float32)
        return img


def shockwave(img, cx, cy, radius, width=60, strength=25):
    """Radial displacement ring (refraction-style)."""
    h, w = img.shape[:2]
    if not hasattr(shockwave, "grid") or shockwave.grid[0].shape != (h, w):
        shockwave.grid = np.mgrid[0:h, 0:w].astype(np.float32)
    yy, xx = shockwave.grid
    dx, dy = xx - cx, yy - cy
    d = np.sqrt(dx * dx + dy * dy) + 1e-3
    ring = np.exp(-((d - radius) / width) ** 2) * strength
    mx = xx - dx / d * ring; my = yy - dy / d * ring
    return cv2.remap(img, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def god_rays(src_bright, cx, cy, steps=24, decay=0.94, scale=0.5):
    """Cheap radial blur of a brightness image toward (cx,cy)."""
    h, w = src_bright.shape[:2]
    sw, sh = int(w * scale), int(h * scale)
    b = cv2.resize(src_bright, (sw, sh))
    acc = np.zeros_like(b); wt = 1.0
    for i in range(steps):
        s = 1 + i * 0.025
        M = cv2.getRotationMatrix2D((cx * scale, cy * scale), 0, s)
        acc += cv2.warpAffine(b, M, (sw, sh)) * wt
        wt *= decay
    return cv2.resize(acc / steps, (w, h))
