"""Acts II-VI storyboard as shot specs, timed to the narration (scenes 5-32)."""
import sys, re, math
sys.path.insert(0, "/home/claude/narmer"); sys.path.insert(0, "/home/claude/narmer/full"); sys.path.insert(0, "/home/claude/narmer/act1")
from narration import VO as TEXT
import figs as F
from scene3 import draw_glyph, GLYPHS
from mapart import PLACES

W, H = 1920, 1080
PRE, POST, CARD = 0.55, 0.85, 3.6

# ------------------------------------------------------------- phrase timing
PH = {}
DUR = {}
for line in open("/home/claude/narmer/phrases.txt"):
    v = line.split(); sc = int(v[0]); nums = [float(x) for x in v[1:]]
    ph = [(nums[i], nums[i + 1]) for i in range(1, len(nums) - 1, 2)]
    PH[sc] = ph
import subprocess
for sc in range(5, 33):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f"/home/claude/narmer/audio/scene{sc:02d}.wav"], capture_output=True, text=True).stdout
    DUR[sc] = float(out)
    # last phrase runs to file end (minus trailing silence)
    if PH[sc] and PH[sc][-1][1] < DUR[sc] - 0.8:
        pass


def word_time(sc, word, nth=1):
    text = TEXT[sc - 1]
    idx = -1
    for _ in range(nth):
        idx = text.find(word, idx + 1)
    if idx < 0: raise ValueError(f"{word!r} not in scene {sc}")
    f = idx / len(text)
    ph = PH[sc]; tot = sum(b - a for a, b in ph); target = f * tot; acc = 0
    for a, b in ph:
        if acc + (b - a) >= target:
            t = a + (target - acc)
            for a2, _ in ph:
                if abs(a2 - t) < 0.45: return a2
            return t
        acc += b - a
    return ph[-1][1]


# ------------------------------------------------------------- layout
ACTS = {5: "II", 10: "III", 15: "IV", 22: "V", 28: "VI"}
ACT_TITLES = {"II": "THE DIVIDED LAND", "III": "THE KINGS BEFORE THE KING", "IV": "THE WAR OF THE TWO LANDS", "V": "BUILDING A STATE", "VI": "LEGACY"}
VO_START = {}
SCENE_SPAN = {}
CARDS = []
t = 0.0
for sc in range(5, 33):
    if sc in ACTS:
        CARDS.append((t, ACTS[sc])); t += CARD
    t += PRE
    VO_START[sc] = t
    t += DUR[sc] + POST
    SCENE_SPAN[sc] = (VO_START[sc] - PRE, t)
TOTAL = t + 3.0


def at(sc, w, nth=1, off=0.0):
    return VO_START[sc] + word_time(sc, w, nth) + off


# ------------------------------------------------------------- helpers
def T(s, x=960, y=540, u0=0.3, u1=None, st="metal", size=90, anim="fade", strike=None):
    d = dict(s=s, x=x, y=y, u0=u0, st=st, size=size, anim=anim)
    if u1 is not None: d["u1"] = u1
    if strike is not None: d["strike"] = strike
    return d


def cowhead(p):
    p.ell(0, -60, 55, 64); p.line(F.curve((-40, -100), (-90, -150), (-50, -190)), 14); p.line(F.curve((40, -100), (90, -150), (50, -190)), 14)
    p.ell(-70, -70, 20, 12); p.ell(70, -70, 20, 12)


def fallen(p):
    p.poly([(-170, -40), (60, -48), (90, -20), (80, 0), (-180, 0), (-190, -20)]); p.ell(110, -30, 30, 30); p.limb((-150, -30), (-260, -60), 28, 22)


def landsign(p):
    p.rect(-90, -30, 90, 0); p.ell(-120, -15, 34, 34)


def hoe(p):
    p.line([(0, 0), (60, -260)], 10); p.line([(0, 0), (90, -40)], 14)


def standard_bird(p):
    p.line([(0, 0), (0, -360)], 8); p.rect(-50, -370, 50, -360)
    for dx in (-30, 30):
        p.line([(dx, -360), (dx, -300)], 4); p.ell(dx, -280, 14, 22); p.poly([(dx - 6, -262), (dx + 6, -262), (dx, -240)])


def water(p, w=1400):
    for k in range(3):
        y = -k * 26
        p.line([(x, y + (10 if (x // 40) % 2 else -10)) for x in range(-w // 2, w // 2 + 1, 40)], 6)


def g_inc(gname, k=1.0):
    return lambda p: draw_glyph(p.d, p.s, gname, p.ox, p.oy, k * p.k)


def frame_rect(x0, y0, x1, y1, w=10):
    return lambda p: (p.rect(x0, y0, x1, y0 + w), p.rect(x0, y1 - w, x1, y1), p.rect(x0, y0, x0 + w, y1), p.rect(x1 - w, y0, x1, y1))


def cam_map(*keys): return [tuple(k) for k in keys]


# Narmer Palette - smiting side (canvas 2400x1350)
SLAB = (760, 40, 1640, 1310)
SMITE = [
    (F.serekh, 1200, 300, 0.42, False, {"inner": "catfish", "falcon_on": False}),
    (cowhead, 900, 260, 1.0), (cowhead, 1500, 260, 1.0),
    (lambda p: p.rect(-420, -6, 420, 6), 1200, 330, 1.0),
    (F.king_smite, 1100, 1010, 0.62, False, {"kind": "white"}),
    (F.captive, 1255, 1010, 0.62),
    (F.papyrus, 1470, 760, 0.6), (F.falcon, 1470, 610, 0.6), (landsign, 1470, 790, 0.9),
    (lambda p: p.line([(1488, 545), (1420, 700), (1360, 760)], 6), 0, 0, 1),
    (F.bearer, 880, 1000, 0.35),
    (lambda p: p.rect(-420, -6, 420, 6), 1200, 1040, 1.0),
    (fallen, 1060, 1210, 0.62), (fallen, 1380, 1230, 0.62, True),
]
SMITE_G = {
    "king": [(F.king_smite, 1100, 1010, 0.62, False, {"kind": "white"})],
    "crown": [(lambda p: F.crown(p, "white", -40, -862), 1100, 1010, 0.62)],
    "horus": [(F.falcon, 1470, 610, 0.6)],
    "papyrus": [(F.papyrus, 1470, 760, 0.6), (landsign, 1470, 790, 0.9)],
    "captive": [(F.captive, 1255, 1010, 0.62)],
    "fallen": [(fallen, 1060, 1210, 0.62), (fallen, 1380, 1230, 0.62, True)],
    "serekh": [(F.serekh, 1200, 300, 0.42, False, {"inner": "catfish", "falcon_on": False})],
}
PROC = [
    (F.serekh, 1200, 300, 0.42, False, {"inner": "catfish", "falcon_on": False}),
    (cowhead, 900, 260, 1.0), (cowhead, 1500, 260, 1.0),
    (lambda p: p.rect(-420, -6, 420, 6), 1200, 330, 1.0),
    (F.king_walk, 940, 720, 0.4, False, {"kind": "red"}),
] + [(F.bearer, 1080 + i * 70, 720, 0.33, False, {"emblem": e}) for i, e in enumerate(["falcon", "falcon", "jackal", "other"])] + [
    (F.headless, 1440 + (i % 5) * 0 + 0, 420 + i * 30, 0.28) for i in range(0)] + [
    (F.headless, 1460, 400 + r * 64, 0.3) for r in range(5)] + [
    (F.headless, 1560, 400 + r * 64, 0.3) for r in range(5)] + [
    (lambda p: p.rect(-420, -6, 420, 6), 1200, 740, 1.0),
    (F.serpopards, 1200, 1040, 0.5),
    (lambda p: p.rect(-420, -6, 420, 6), 1200, 1080, 1.0),
    (F.bull, 1080, 1270, 0.42), (F.fortress, 1420, 1270, 0.36),
]
PROC_G = {
    "crown": [(lambda p: F.crown(p, "red", -20, -862), 940, 720, 0.4)],
    "king": [(F.king_walk, 940, 720, 0.4, False, {"kind": "red"})],
    "bearers": [(F.bearer, 1080 + i * 70, 720, 0.33, False, {"emblem": e}) for i, e in enumerate(["falcon", "falcon", "jackal", "other"])],
    "dead": [(F.headless, 1460, 400 + r * 64, 0.3) for r in range(5)] + [(F.headless, 1560, 400 + r * 64, 0.3) for r in range(5)],
    "necks": [(F.serpopards, 1200, 1040, 0.5)],
    "bull": [(F.bull, 1080, 1270, 0.42), (F.fortress, 1420, 1270, 0.36)],
}


def scenes():
    S = []  # list of (abs_start, spec, transition)

    def add(start, spec, tr="fade"):
        S.append((start, spec, tr))

    # chapter cards
    for (t0, act) in CARDS:
        add(t0, dict(k="type", bg="stone", fx=["dust"], txt=[T(f"ACT {act}", y=400, st="caps", size=40, u0=0.3), T(ACT_TITLES[act], y=500, size=92, u0=0.6, anim="grow"),
                                                           ]), "dip")
    # ---------------- 5 the river
    sc = 5; v = VO_START[sc]
    add(SCENE_SPAN[sc][0], dict(k="land", bg="valley", fx=["dust"], t0=3, txt=[T("THE NILE", y=780, st="caps", size=40, u0=1.0, u1=3.4)]), "dip")
    m = at(sc, "The Nile cuts") - 0.2
    add(m, dict(k="map", cam=cam_map((0, 0.32, 1600, 1500), (4.0, 0.42, 1500, 1500), (9, 0.45, 1450, 1450), (14, 0.42, 1500, 1500)),
                flow=0.3, flood=(at(sc, "flooded") - m, at(sc, "The Egyptians") - m), kemet=at(sc, "Kemet") - m, deshret=at(sc, "Deshret") - m,
                labels=[("KEMET · THE BLACK LAND", (1500, 1650), at(sc, "Kemet") - m, 99, "caps", 40),
                        ("DESHRET", (800, 1900), at(sc, "Deshret") - m, 99, "red", 64), ("DESHRET", (2300, 2400), at(sc, "Deshret") - m + 0.2, 99, "red", 64),
                        ("1,000+ KM", (1050, 1700), 0.8, at(sc, "Every summer") - m, "caps", 34)],
                txt=[T("DESERT · AND DEATH", y=860, st="caps", size=34, u0=at(sc, "desert,") - m)]), "flash")
    # ---------------- 6 upside-down kingdoms
    sc = 6
    s0 = SCENE_SPAN[sc][0]
    add(s0, dict(k="map", cam=cam_map((0, 0.42, 1500, 1500), (2.0, 0.42, 1500, 1500)), split=(0.9, 1000),
                 labels=[("UPPER EGYPT", (1500, 2300), at(sc, "Upper Egypt") - s0, 99, "metal", 64), ("LOWER EGYPT", (1270, 600), at(sc, "Lower Egypt") - s0, 99, "metal", 64)]))
    add(at(sc, "a narrow valley") - 0.2, dict(k="land", bg="valley", t0=8, txt=[T("UPPER EGYPT · THE VALLEY", y=790, st="caps", size=38, u0=0.3)]), "whip")
    add(at(sc, "In the north"), dict(k="land", bg="delta", t0=4, txt=[T("LOWER EGYPT · THE DELTA", y=790, st="caps", size=38, u0=0.3)]), "whip")
    f0 = at(sc, "If that sounds") - 0.1
    add(f0, dict(k="map", cam=cam_map((0, 0.4, 1450, 1550, 0), (1.2, 0.4, 1450, 1550, 0), (2.4, 0.4, 1450, 1550, 180), (4.2, 0.4, 1450, 1550, 180), (5.4, 0.4, 1450, 1550, 360)),
                 flow=at(sc, "flows north") - f0,
                 txt=[T("THE NILE FLOWS NORTH", y=860, st="caps", size=40, u0=at(sc, "flows north") - f0), T("UPPER = UPSTREAM", y=250, size=70, u0=at(sc, "Upper Egypt was") - f0)]), "fade")
    # ---------------- 7 two crowns
    sc = 7; s0 = SCENE_SPAN[sc][0]
    add(s0, dict(k="obj", bg="stone", fx=["dust"], spot=[(0, 960, 300)],
                 objs=[dict(k="white", x=560, y=560, s=0.75, u0=at(sc, "White Crown") - s0 - 0.4, glow="#ffe0a0", spin=0.0,
                            path=[(0, 560, 560, 0.75), (at(sc, "wear them both") - s0, 560, 560, 0.75), (at(sc, "wear them both") - s0 + 1.2, 860, 540, 0.75)]),
                       dict(k="vulture", x=560, y=220, s=0.6, u0=at(sc, "Nekhbet") - s0, glow="#ffcf70"),
                       dict(k="lotus", x=300, y=820, s=0.8, u0=at(sc, "lotus") - s0),
                       dict(k="red", x=1360, y=600, s=0.75, u0=at(sc, "Red Crown") - s0 - 0.4, glow="#ff9a70",
                            path=[(0, 1360, 600, 0.75), (at(sc, "wear them both") - s0, 1360, 600, 0.75), (at(sc, "wear them both") - s0 + 1.2, 1060, 590, 0.75)]),
                       dict(k="cobra", x=1360, y=220, s=0.6, u0=at(sc, "Wadjet") - s0, glow="#ffcf70"),
                       dict(k="papyrus", x=1640, y=820, s=0.8, u0=at(sc, "papyrus") - s0)],
                 txt=[T("NEKHBET", x=560, y=380, st="caps", size=30, u0=at(sc, "Nekhbet") - s0 + 0.3, u1=at(sc, "These were") - s0),
                      T("WADJET", x=1360, y=380, st="caps", size=30, u0=at(sc, "Wadjet") - s0 + 0.3, u1=at(sc, "These were") - s0),
                      T("SOUTH", x=560, y=890, st="caps", size=34, u0=at(sc, "The south") - s0, u1=at(sc, "These were") - s0),
                      T("NORTH", x=1360, y=890, st="caps", size=34, u0=at(sc, "The north") - s0, u1=at(sc, "These were") - s0),
                      T("IDENTITIES", y=880, size=76, u0=at(sc, "identities") - s0, anim="slam")]), "dip")
    # ---------------- 8 rise of the south
    sc = 8; s0 = SCENE_SPAN[sc][0]
    add(s0, dict(k="map", cam=cam_map((0, 0.5, 1500, 2100), (6, 0.62, 1600, 2150)), txt=[T("c. 3500 BCE", y=230, st="stamp", size=80, u0=0.4, u1=4.5)],
                 cities=[("NAQADA", "Naqada", at(sc, "At Naqada") - s0, {"seal": True}), ("ABYDOS", "Abydos", at(sc, "at Abydos") - s0, {"seal": True}),
                         ("HIERAKONPOLIS", "Hierakonpolis", at(sc, "Hierakonpolis") - s0, {"seal": True})],
                 routes=[(["Eastern Desert gold", (1750, 2150), "Naqada"], at(sc, "gold") - s0, 1.2, "#ffcf40"),
                         (["Eastern Desert gold", (1700, 2350), "Hierakonpolis"], at(sc, "gold") - s0 + 0.4, 1.2, "#ffcf40")],
                 labels=[("GOLD", "Eastern Desert gold", at(sc, "gold") - s0, 99, "metal", 50)]), "dip")
    t1 = at(sc, "They were buried") - 0.2
    add(t1, dict(k="land", sky="sunset", ground="valley", horizon=760, sun=(1200, 640, 70, "#ffc070"), fx=["dust"],
                 sil=[dict(items=[(F.town, 700, 780, 1.0, False, {"n": 10})], c="#2a1a10", y=0), dict(items=[(F.boat, 1300, 840, 0.4, False, {"rowers": 6})], vx=-30, y=0),
                      dict(items=[(F.jar, 500 + i * 120, 1000, 0.5) for i in range(5)], c="#3a2014", y=0, u0=0.8)]), "fade")
    t2 = at(sc, "In one painted tomb") - 0.15
    add(t2, dict(k="relief", paint="#8a2a1a", stone="#c8a878", ambient=0.35, depth=6,
                 items=[(F.boat, 700, 600, 0.45, False, {"rowers": 5}), (F.boat, 1500, 520, 0.4, False, {"rowers": 4}), (F.boat, 1000, 980, 0.42, False, {"rowers": 5}),
                        (F.king_smite, 1700, 1150, 0.42, False, {"kind": "none"}), (F.captive, 1810, 1150, 0.4), (F.captive, 1910, 1150, 0.4), (F.bull, 500, 1150, 0.4)],
                 groups={"smite": [(F.king_smite, 1700, 1150, 0.42, False, {"kind": "none"})]},
                 cam=[(0, 0.8, 1200, 675), (at(sc, "a figure") - t2, 0.85, 1150, 700), (at(sc, "a figure") - t2 + 2.0, 1.25, 1720, 880)],
                 light=[(0, 1200, 300, 2200, 1.1)], glow=[("smite", at(sc, "raised weapon") - t2, 99, "#ffb060")],
                 txt=[T("PAINTED TOMB · HIERAKONPOLIS", y=870, st="caps", size=34, u0=0.5, u1=3.5)]), "sand")
    # ---------------- 9 slow tide
    sc = 9; s0 = SCENE_SPAN[sc][0]
    add(s0, dict(k="map", cam=cam_map((0, 0.36, 1500, 1700), (8, 0.36, 1500, 1600)), tide=(at(sc, "southern pottery") - s0, at(sc, "disappeared") - s0 + 1.0),
                 txt=[T("3500 BCE", x=380, y=880, st="caps", size=40, u0=0.4, u1=at(sc, "disappeared") - s0), T("3200 BCE", x=380, y=880, st="caps", size=40, u0=at(sc, "disappeared") - s0 + 0.5)]), "fade")
    w0 = at(sc, "Was it") - 0.2
    add(w0, dict(k="type", bg="stone", txt=[T("CONQUEST?", y=320, size=96, u0=at(sc, "conquest") - w0, anim="slam"), T("TRADE?", y=500, size=96, u0=at(sc, "Trade") - w0, anim="slam"),
                                             T("SETTLEMENT?", y=680, size=96, u0=at(sc, "Settlement") - w0, anim="slam"), T("ALL THREE", y=860, st="caps", size=40, u0=at(sc, "Probably") - w0)]), "whip")
    w1 = at(sc, "Unification") - 0.2
    add(w1, dict(k="map", cam=cam_map((0, 0.4, 1350, 1000), (5, 0.5, 1300, 800)), tide=(-10, -9), storm=at(sc, "storm") - w1 - 0.3, flash=[at(sc, "storm") - w1 + 0.2],
                 txt=[T("A SLOW TIDE...", y=300, st="serif", size=60, u0=at(sc, "slow tide") - w1), T("...THEN A STORM", y=820, size=84, u0=at(sc, "storm") - w1, anim="slam")]), "fade")
    # ---------------- 10 tomb U-j
    sc = 10; s0 = SCENE_SPAN[sc][0]
    add(s0, dict(k="land", sky="night", ground="dark", horizon=700, fx=["stars", "dust"],
                 sil=[dict(items=[(F.archaeologist, 600, 940, 0.6), (F.archaeologist, 1300, 950, 0.55, True)], c="#0a0806", rimc="#ffc070"),
                      dict(items=[(lambda p: (p.rect(-600, -60, 600, 0), p.rect(-560, -200, -360, -60), p.rect(260, -200, 560, -60)), 960, 1080, 1.0)], c="#3a2414", rim=False)],
                 lamps=[(700, 760, 260, "#ffb060", 0), (1250, 780, 240, "#ffb060", 0.5)],
                 txt=[T("ABYDOS, 1988", y=240, st="caps", size=40, u0=0.6, u1=4.0), T("TOMB U-j", y=320, size=80, u0=at(sc, "U-j") - s0, u1=at(sc, "Inside") - s0)]), "dip")
    j0 = at(sc, "Inside lay") - 0.2
    add(j0, dict(k="obj", bg="sand", objs=[dict(k="jar", x=400 + i * 190, y=520 + (i % 2) * 70, s=0.8, u0=0.2 + i * 0.12) for i in range(7)],
                 txt=[T("HUNDREDS OF WINE JARS · FROM CANAAN", y=870, st="caps", size=36, u0=0.6)]), "fade")
    j1 = at(sc, "around two hundred") - 0.2
    tags = []
    for i in range(12):
        x, y = 560 + (i % 6) * 260, 470 + (i // 6) * 380
        tags += [(lambda p: (p.rect(-80, -120, 80, 120), p.ring(-52, -92, 13, 13, 6, f=0)), x, y, 1.0)]
    inc = [(g_inc(GLYPHS[i % 12], 0.9), 560 + (i % 6) * 260, 480 + (i // 6) * 380, 1.0) for i in range(12)]
    add(j1, dict(k="relief", items=tags, incise=inc, stone="#d8c8a8", ambient=0.12, depth=8,
                 cam=[(0, 0.75, 1200, 670), (6, 0.9, 1200, 640)], light=[(0, 600, 300, 1300, 1.2), (6, 1800, 400, 1400, 1.2)],
                 txt=[T("c. 3200 BCE", y=200, st="stamp", size=80, u0=0.5, anim="slam"),
                      T("SOME OF THE EARLIEST WRITING ON EARTH", y=880, st="caps", size=36, u0=at(sc, "earliest writing") - j1 - 0.6)]), "sand")
    # ---------------- 11 serekh
    sc = 11; s0 = SCENE_SPAN[sc][0]
    sx = [(F.serekh, 1200, 1180, 1.55, False, {"inner": "glyph", "falcon_on": True})]
    add(s0, dict(k="relief", items=sx, stone="#3a3a36", groups={"facade": [(F.serekh, 1200, 1180, 1.55, False, {"inner": "none", "falcon_on": False})],
                                                                   "falcon": [(F.falcon, 1200, 1180 - 520 * 1.55, 1.4)]},
                 cam=[(0, 0.72, 1200, 700), (8, 0.8, 1200, 640), (12, 1.05, 1200, 380), (19, 0.72, 1200, 700)],
                 light=[(0, 900, 200, 1300, 1.2), (12, 1300, 200, 1300, 1.3)],
                 glow=[("facade", at(sc, "front of a palace") - s0 - 0.6, at(sc, "The falcon") - s0, "#ffc060"), ("falcon", at(sc, "The falcon") - s0, 99, "#ffd27a")],
                 labels=[("PALACE FAÇADE", (1200, 1000), at(sc, "front of a palace") - s0 - 0.6, at(sc, "The falcon") - s0, (380, 20)),
                         ("HORUS", (1230, 260), at(sc, "Horus") - s0, at(sc, "The message") - s0, (360, -20))],
                 txt=[T("SEREKH", y=200, size=84, u0=at(sc, "serekh") - s0, u1=at(sc, "The falcon") - s0, anim="slam"),
                      T("THE KING IS HORUS ON EARTH", y=880, size=64, u0=at(sc, "the king is Horus") - s0, anim="rise")]), "dip")
    # ---------------- 12 dynasty zero
    sc = 12; s0 = SCENE_SPAN[sc][0]
    crowned = [(F.profile_bust, 500 + i * 460, 1000, 0.9, False, {"kind": k}) for i, k in enumerate(["white", "none", "white", "red"])]
    add(s0, dict(k="obj", bg="sand", fx=["embers"], smokefig=[(crowned, 0.4, 0)],
                 objs=[dict(k="sherd", x=640, y=640, s=0.9, u0=at(sc, "Iry-Hor") - s0 - 0.6, ignite=at(sc, "Iry-Hor") - s0),
                       dict(k="sherd", x=1280, y=660, s=0.9, u0=at(sc, "Ka.") - s0 - 0.6, ignite=at(sc, "Ka.") - s0)],
                 txt=[T("DYNASTY 0", y=230, size=110, u0=at(sc, "Dynasty Zero") - s0, u1=at(sc, "Iry-Hor") - s0 - 0.5, anim="slam"),
                      T("IRY-HOR", x=640, y=640, st="stamp", size=64, u0=at(sc, "Iry-Hor") - s0), T("KA", x=1280, y=660, st="stamp", size=74, u0=at(sc, "Ka.") - s0),
                      T("SHADOWS WITH CROWNS", y=880, st="caps", size=38, u0=at(sc, "Shadows") - s0)]), "dip")
    # ---------------- 13 scorpion king
    sc = 13; s0 = SCENE_SPAN[sc][0]
    add(s0, dict(k="obj", bg="stone", objs=[dict(k="macehead", x=960, y=520, s=1.1, spin=0.9, u0=0.1)],
                 txt=[T("THE SCORPION KING", y=880, size=70, u0=0.5, anim="rise"), T("MACE-HEAD · HIERAKONPOLIS", y=200, st="caps", size=34, u0=1.0)]), "dip")
    f0 = at(sc, "he wears") - 0.3
    sk = [(F.king_walk, 900, 1060, 0.62, False, {"kind": "white", "mace": False}), (hoe, 860, 1060, 0.62),
          (lambda p: F.water(p, 1500) if hasattr(F, "water") else None, 0, 0, 1)]
    add(f0, dict(k="relief", stone="#a89878", ambient=0.12,
                 items=[(F.king_walk, 900, 1060, 0.62, False, {"kind": "white", "mace": False}), (hoe, 830, 760, 0.9), (water, 1200, 1260, 1.0)] +
                       [(standard_bird, 1350 + i * 170, 700, 1.0) for i in range(4)] + [(F.worker, 1350, 1080, 0.5), (F.worker, 1550, 1080, 0.5, True)],
                 groups={"king": [(F.king_walk, 900, 1060, 0.62, False, {"kind": "white", "mace": False}), (hoe, 830, 760, 0.9)],
                         "water": [(water, 1200, 1260, 1.0)], "birds": [(standard_bird, 1350 + i * 170, 700, 1.0) for i in range(4)]},
                 cam=[(0, 0.75, 1150, 700), (5, 0.95, 1000, 700), (9, 0.95, 1550, 520), (14, 0.78, 1200, 700)],
                 light=[(0, 800, 300, 1400, 1.2), (8, 1600, 300, 1400, 1.2)],
                 glow=[("king", 0.2, at(sc, "Above him") - f0, "#ffd27a"), ("water", at(sc, "canal") - f0 - 0.4, at(sc, "Above him") - f0, "#7ad0ff"),
                       ("birds", at(sc, "Above him") - f0, 99, "#ff9a50")],
                 labels=[("WHITE CROWN", (870, 450), 0.4, at(sc, "Above him") - f0, (-320, -40)), ("HOE · OPENING A CANAL", (860, 720), at(sc, "hoe") - f0, at(sc, "Above him") - f0, (-340, 120)),
                         ("LAPWINGS · CONQUERED PEOPLE?", (1600, 400), at(sc, "lapwings") - f0, 99, (300, -120))],
                 txt=[T("POWER OVER WATER", y=230, size=70, u0=at(sc, "Power over water") - f0, anim="slam"),
                      T("POWER OVER PEOPLE", y=860, size=70, u0=at(sc, "Power over people") - f0, anim="slam")]), "sand")
    # ---------------- 14 rivals
    sc = 14; s0 = SCENE_SPAN[sc][0]
    add(s0, dict(k="map", cam=cam_map((0, 0.55, 1550, 2150), (at(sc, "One by one") - s0, 0.55, 1550, 2150), (at(sc, "And from that") - s0, 1.3, 1450, 1850), (DUR[sc] + 2, 1.8, 1450, 1850)),
                 cities=[("NAQADA", "Naqada", at(sc, "Naqada") - s0, {"seal": True, "kill": at(sc, "rivals faded") - s0}),
                         ("HIERAKONPOLIS", "Hierakonpolis", at(sc, "Hierakonpolis") - s0, {"seal": True, "kill": at(sc, "rivals faded") - s0 + 0.6}),
                         ("THINIS", "Thinis", at(sc, "Thinis") - s0, {"seal": True, "blaze": at(sc, "The kings of Thinis") - s0})],
                 txt=[T("A NAME LIKE A WEAPON", y=860, st="caps", size=40, u0=at(sc, "a name like") - s0)]), "dip")
    # ---------------- 15 catfish
    sc = 15; s0 = SCENE_SPAN[sc][0]
    add(s0, dict(k="land", sky="murk", ground="none", horizon=2000, fx=["dust"],
                 sil=[dict(items=[(F.catfish, 960, 560, 1.6)], c="#06100a", rimc="#9ad8a0", vx=60, x=-500, y=0),
                      dict(items=[(lambda p: [p.poly([(x, 0), (x + 60, 0), (x - 140, 1100), (x - 260, 1100)]) for x in (300, 800, 1300, 1800)], 0, 0, 1)], c="#9ad8a0", alpha=0.08, rim=False)],
                 txt=[T("NARMER", y=860, size=90, u0=at(sc, "Narmer.") - s0, u1=at(sc, "It is often") - s0 + 0.2, anim="slam")]), "dip")
    n0 = at(sc, "It is often") - 0.3
    add(n0, dict(k="relief", items=[(F.serekh, 1200, 1180, 1.5, False, {"inner": "catfish", "falcon_on": True})], stone="#2e2a26",
                 groups={"name": [(lambda p: (F.catfish(F.Pen(p.d, p.s, p.ox, p.oy + (-520 * 0.72) * p.k, p.k * 0.5)), p.rect(-70, -520 * 0.5 - 14, 40, -520 * 0.5 + 12), p.poly([(40, -268), (90, -264), (96, -250), (40, -250)])), 1200, 1180, 1.5)]},
                 gild=[("name", 0.4, "#ffc040")], cam=[(0, 0.75, 1200, 680), (8, 0.95, 1200, 640)], light=[(0, 1000, 250, 1400, 1.2)], fx=["embers"],
                 labels=[("CATFISH · N'R", (1150, 780), 0.8, 99, (-420, -60)), ("CHISEL · MR", (1200, 920), 1.6, 99, (420, 40))],
                 txt=[T("“RAGING CATFISH”?", y=200, st="serif", size=60, u0=0.4)]), "sand")
    # ---------------- 16 missing battle
    sc = 16; s0 = SCENE_SPAN[sc][0]
    add(s0, dict(k="type", bg="black", txt=[T("NO CHRONICLE", y=360, st="serif", size=72, u0=at(sc, "No chronicle") - s0, strike=at(sc, "No chronicle") - s0 + 0.6),
                                            T("NO LETTER", y=500, st="serif", size=72, u0=at(sc, "no letter") - s0, strike=at(sc, "no letter") - s0 + 0.5),
                                            T("NO EYEWITNESS", y=640, st="serif", size=72, u0=at(sc, "no eyewitness") - s0, strike=at(sc, "no eyewitness") - s0 + 0.6)]), "dip")
    b0 = at(sc, "We can only") - 0.2
    add(b0, dict(k="land", sky="red", ground="water", horizon=720, sun=(1500, 600, 60, "#ff9a40"), fx=["embers"], smoke_back=4,
                 sil=[dict(items=[(F.boat, 300 + i * 520, 820, 0.42, False, {"rowers": 7, "sail": i % 2 == 0}) for i in range(4)], vx=50, x=-200, bob=(5, 2), c="#0e0604", rimc="#ff8a40"),
                      dict(items=[(F.walls, 1650, 700, 0.5)], c="#2a1008", y=0, u0=at(sc, "Delta towns") - b0 - 0.3, rimc="#ff6a20")],
                 txt=[T("DRAMATISATION", x=1720, y=170, st="caps", size=24, u0=0.2)]), "flash")
    b1 = at(sc, "What survives") - 0.2
    add(b1, dict(k="land", sky="red", ground="desert", horizon=900, fx=["embers"], smoke=3,
                 sil=[dict(items=[(F.soldier, 300 + i * 190, 1000, 0.75, i % 3 == 0, {"weapon": ["mace", "bow", "spear"][i % 3]}) for i in range(9)], c="#100604", rimc="#ff9a50", vx=25)],
                 stone_at=at(sc, "carved in stone") - b1 - 0.2, txt=[T("CARVED IN STONE", y=200, size=80, u0=at(sc, "carved in stone") - b1, anim="slam")],
                 shake=[at(sc, "carved in stone") - b1]), "fade")
    # ---------------- 17 discovery
    sc = 17; s0 = SCENE_SPAN[sc][0]
    add(s0, dict(k="land", sky="sepia", ground="sepia", horizon=720, grain_old=True, fx=["dust"],
                 sil=[dict(items=[(F.archaeologist, 700, 960, 0.75), (F.archaeologist, 1200, 970, 0.7, True)], c="#2a1e12", rim=False),
                      dict(items=[(lambda p: (p.rect(-700, -80, 700, 0), p.rect(-300, -260, -100, -80), p.rect(300, -200, 520, -80)), 960, 1080, 1.0)], c="#5a4428", rim=False)],
                 tint=("#c8a070", 0.6), txt=[T("HIERAKONPOLIS · 1897", y=200, st="caps", size=40, u0=0.6, u1=6),
                                            T("JAMES QUIBELL & FREDERICK GREEN", y=870, st="caps", size=32, u0=at(sc, "James") - s0, u1=at(sc, "In a buried") - s0 + 1)]), "dip")
    p0 = at(sc, "a slab") - 0.3
    add(p0, dict(k="obj", bg="stone", spot=[(0, 960, 260)], objs=[dict(k="palette", x=960, y=560, s=0.62, u0=0.2, glow="#5a8a6a", spin=0.5)],
                 fx=["dust"], txt=[T("64 cm", x=1400, y=560, st="caps", size=40, u0=at(sc, "sixty-four") - p0),
                                    T("NOT A TOOL · A MONUMENT", y=880, st="caps", size=36, u0=at(sc, "It was a monument") - p0 - 0.2),
                                    T("THE NARMER PALETTE", y=200, size=80, u0=at(sc, "Narmer Palette") - p0 - 0.3, anim="slam")]), "flash")
    # ---------------- 18 smiting side
    sc = 18; s0 = SCENE_SPAN[sc][0]
    a = lambda w, n=1: at(sc, w, n) - s0
    add(s0, dict(k="relief", items=SMITE, slab=SLAB, groups=SMITE_G, stone="#3e5244", fx=["dust"],
                 cam=[(0, 0.62, 1200, 675), (a("Narmer,") - 0.2, 0.62, 1200, 675), (a("Narmer,") + 1.0, 1.05, 1080, 560), (a("Above") - 0.3, 1.05, 1080, 560),
                      (a("Above") + 0.8, 1.15, 1430, 640), (a("Below") - 0.2, 1.15, 1430, 640), (a("Below") + 0.8, 1.0, 1220, 1150), (DUR[sc] + 1, 0.62, 1200, 675)],
                 light=[(0, 1000, 300, 1200, 1.3), (a("Above"), 1500, 400, 1100, 1.3), (a("Below"), 1200, 900, 1300, 1.3), (DUR[sc] + 1, 1200, 400, 1600, 1.3)],
                 glow=[("king", a("Narmer,"), a("Above") - 0.3, "#ffd27a"), ("crown", a("White Crown"), a("Above") - 0.3, "#ffffff"),
                       ("horus", a("the falcon"), a("The god delivers") + 2, "#ffd27a"), ("papyrus", a("papyrus"), a("Below") - 0.2, "#7aff9a"),
                       ("fallen", a("Below"), 99, "#ff8a5a")],
                 labels=[("NARMER", (1050, 620), a("Narmer,"), a("Above") - 0.4, (-330, 60)), ("WHITE CROWN · THE SOUTH", (1075, 440), a("White Crown"), a("Above") - 0.4, (-360, -60)),
                         ("HORUS", (1490, 560), a("the falcon"), a("Below") - 0.3, (300, -60)), ("PAPYRUS = THE DELTA", (1470, 700), a("papyrus"), a("Below") - 0.3, (320, 50)),
                         ("ENEMIES", (1220, 1200), a("Below") + 0.4, 99, (360, 30))],
                 txt=[T("THE GOD DELIVERS THE NORTH", y=880, size=58, u0=a("The god delivers"), u1=a("Below") - 0.2, anim="rise")]), "dip")
    # ---------------- 19 procession side
    sc = 19; s0 = SCENE_SPAN[sc][0]
    a = lambda w, n=1: at(sc, w, n) - s0
    add(s0, dict(k="relief", items=PROC, slab=SLAB, groups=PROC_G, stone="#3e5244", fx=["dust"],
                 cam=[(0, 0.62, 1200, 675), (a("Red Crown") - 0.4, 1.1, 1020, 540), (a("headless") - 0.3, 1.1, 1300, 540), (a("Below them") - 0.2, 1.1, 1300, 540),
                      (a("Below them") + 0.8, 1.15, 1200, 900), (a("At the bottom") - 0.2, 1.15, 1200, 900), (a("At the bottom") + 0.8, 1.1, 1250, 1170), (DUR[sc] + 1, 0.62, 1200, 675)],
                 light=[(0, 1000, 300, 1200, 1.3), (a("Below them"), 1200, 700, 1100, 1.3), (a("At the bottom"), 1250, 1000, 1200, 1.3)],
                 glow=[("crown", a("Red Crown"), a("Below them") - 0.4, "#ff6a4a"), ("bearers", a("standard-bearers"), a("Below them") - 0.4, "#ffd27a"),
                       ("dead", a("headless"), a("Below them") - 0.4, "#ff7a5a"), ("necks", a("entwined"), a("At the bottom") - 0.2, "#ffd27a"), ("bull", a("as a bull"), 99, "#ff9a50")],
                 labels=[("RED CROWN · THE NORTH", (930, 330), a("Red Crown"), a("Below them") - 0.4, (-380, -40)), ("STANDARD-BEARERS", (1170, 520), a("standard-bearers"), a("headless") - 0.2, (300, -150)),
                         ("THE DEFEATED", (1510, 560), a("headless"), a("Below them") - 0.4, (300, 120)),
                         ("TWO LANDS BOUND?", (1200, 900), a("symbol"), a("At the bottom") - 0.2, (420, -80)), ("THE KING AS A BULL", (1080, 1170), a("as a bull"), 99, (-380, -80))],
                 shake=[a("smashes")], flash=[a("smashes")]), "flash")
    # ---------------- 20 numbers
    sc = 20; s0 = SCENE_SPAN[sc][0]
    a = lambda w, n=1: at(sc, w, n) - s0
    add(s0, dict(k="type", bg="stone", fx=["dust"],
                 counters=[(120000, 960, 330, a("one hundred"), a("one hundred") + 1.4, 100), (400000, 960, 530, a("four hundred thousand cattle") , a("four hundred thousand cattle") + 1.2, 100),
                           (1422000, 960, 730, a("one million"), a("one million") + 2.4, 110)],
                 txt=[T("THE NARMER MACE-HEAD", y=180, st="caps", size=34, u0=0.3, u1=a("one hundred")), T("PRISONERS", x=1530, y=330, st="caps", size=30, u0=a("prisoners")),
                      T("CATTLE", x=1500, y=530, st="caps", size=30, u0=a("cattle")), T("GOATS", x=1560, y=730, st="caps", size=30, u0=a("goats"))],
                 shake=[a("one hundred") + 1.4, a("four hundred thousand cattle") + 1.2, a("one million") + 2.4]), "dip")
    # ---------------- 21 truth & propaganda
    sc = 21; s0 = SCENE_SPAN[sc][0]
    a = lambda w, n=1: at(sc, w, n) - s0
    add(s0, dict(k="type", bg="stone", txt=[T("EXAGGERATED", y=300, st="red", size=110, u0=a("exaggerated") - 0.2, anim="slam", u1=a("Some scholars") - 0.2),
                                            T("A REAL VICTORY?", x=560, y=520, st="serif", size=64, u0=a("real victory") - 0.2), T("A RITUAL?", x=1360, y=520, st="serif", size=64, u0=a("a ritual") - 0.1),
                                            T("A UNION ALREADY WON?", y=700, st="serif", size=64, u0=a("already mostly won") - 0.8)]), "dip")
    c0 = at(sc, "But the message") - 0.2
    add(c0, dict(k="obj", bg="stone", fx=["dust"], spot=[(0, 960, 300)],
                 objs=[dict(k="white", x=600, y=520, s=0.6, glow="#ffe0a0", path=[(0, 600, 520, 0.6), (a("Both crowns") - (c0 - s0), 600, 520, 0.6), (a("Both crowns") - (c0 - s0) + 0.6, 900, 500, 0.6)], fade=0.3),
                       dict(k="red", x=1320, y=560, s=0.6, glow="#ff9a70", path=[(0, 1320, 560, 0.6), (a("Both crowns") - (c0 - s0), 1320, 560, 0.6), (a("Both crowns") - (c0 - s0) + 0.6, 1020, 540, 0.6)], fade=0.3),
                       dict(k="double", x=960, y=480, s=0.62, u0=a("One land") - (c0 - s0) - 0.2, glow="#ffd070", fade=0.25)],
                 txt=[T("ONE KING", y=860, size=70, u0=a("One king") - (c0 - s0), u1=a("Both crowns") - (c0 - s0) - 0.1, anim="slam"),
                      T("BOTH CROWNS", y=860, size=70, u0=a("Both crowns") - (c0 - s0), u1=a("One land") - (c0 - s0) - 0.1, anim="slam"),
                      T("ONE LAND", y=860, size=86, u0=a("One land") - (c0 - s0), anim="slam")],
                 flash=[a("One land") - (c0 - s0)], shock=[(a("One land") - (c0 - s0), 960, 480)], burst=[(a("One land") - (c0 - s0), 960, 480)]), "fade")
    # ---------------- 22 Memphis
    sc = 22; s0 = SCENE_SPAN[sc][0]
    a = lambda w, n=1: at(sc, w, n) - s0
    add(s0, dict(k="map", cam=cam_map((0, 0.42, 1500, 1500), (a("At the hinge"), 0.42, 1500, 1500), (a("At the hinge") + 1.5, 1.0, 1290, 850)),
                 txt=[T("1,000 KM", y=860, st="caps", size=40, u0=a("a thousand"), u1=a("At the hinge"))],
                 pins=[("Memphis", a("a new city") - 0.3)], labels=[("INEB-HEDJ · WHITE WALLS", (1290, 760), a("Ineb-hedj"), 99, "metal", 48), ("MEMPHIS", (1290, 960), a("Memphis"), 99, "caps", 40)]), "dip")
    w0 = at(sc, "Two thousand") - 0.3
    add(w0, dict(k="land", sky="day", ground="valley", horizon=820, sun=(1400, 380, 60, "#fff0c0"), fx=["dust"],
                 sil=[dict(items=[(F.walls, 960, 880, 1.0, False, {"h": 380, "w": 1600})], c="#cfc2a8", rimc="#fff4dc", grow=(0.2, 4.5), top=880 - 420, y=0),
                      dict(items=[(F.worker, 300 + i * 220, 1000, 0.5, i % 2 == 1) for i in range(7)], c="#2a1a10", vx=20, rimc="#ffd090")],
                 txt=[T("HERODOTUS · c. 440 BCE", y=200, st="caps", size=34, u0=0.3), T("“HE TURNED THE NILE”", y=290, st="serif", size=56, u0=at(sc, "turned the course") - w0)]), "fade")
    # ---------------- 23 Menes
    sc = 23; s0 = SCENE_SPAN[sc][0]
    a = lambda w, n=1: at(sc, w, n) - s0
    busts = [(frame_rect(260, 160, 900, 1240), 0, 0, 1), (frame_rect(880, 160, 1520, 1240), 0, 0, 1), (frame_rect(1500, 160, 2140, 1240), 0, 0, 1),
             (F.profile_bust, 580, 1180, 1.0, False, {"kind": "white"}), (F.profile_bust, 1200, 1180, 1.0, False, {"kind": "double"}), (F.profile_bust, 1820, 1180, 1.0, False, {"kind": "red"})]
    add(s0, dict(k="type", bg="parch", txt=[T("MENES", y=420, size=140, u0=a("Menes") - 0.2, anim="slam"), T("FIRST KING OF ALL EGYPT", y=580, st="dark", size=40, u0=a("first king")),
                                           T("MANETHO · 3rd CENTURY BCE", y=200, st="dark", size=32, u0=a("Manetho"))]), "dip")
    h0 = at(sc, "Legend") - 0.2
    add(h0, dict(k="land", sky="dusk", ground="water", horizon=720, sil=[dict(items=[(F.hippo, 960, 900, 1.2), (F.papyrus, 300, 1060, 1.5), (F.papyrus, 1700, 1060, 1.6)], c="#0a0606", rimc="#ff9a60")],
                 txt=[T("…CARRIED OFF BY A HIPPOPOTAMUS", y=200, st="serif", size=52, u0=0.4)]), "whip")
    q0 = at(sc, "But the name") - 0.2
    add(q0, dict(k="relief", items=busts, stone="#5a5048", cam=[(0, 0.8, 1200, 700), (12, 0.82, 1200, 680)], light=[(0, 600, 300, 1500, 1.2), (8, 1800, 300, 1500, 1.2)],
                 groups={"n": [busts[3]], "m": [busts[4]], "a": [busts[5]]},
                 glow=[("n", at(sc, "another name for Narmer") - q0, 99, "#ffd27a"), ("a", at(sc, "Hor-Aha") - q0, 99, "#ff9a5a"), ("m", at(sc, "fused them") - q0, 99, "#ffffff")],
                 txt=[T("NARMER", x=580, y=880, st="caps", size=40, u0=at(sc, "another name for Narmer") - q0), T("MENES?", x=960, y=880, st="caps", size=40, u0=at(sc, "Was Menes") - q0),
                      T("HOR-AHA", x=1340, y=880, st="caps", size=40, u0=at(sc, "Hor-Aha") - q0), T("?", y=360, size=260, u0=at(sc, "The debate") - q0, anim="slam")]), "sand")
    # ---------------- 24 Neithhotep
    sc = 24; s0 = SCENE_SPAN[sc][0]
    a = lambda w, n=1: at(sc, w, n) - s0
    add(s0, dict(k="land", bg="delta", t0=10, fx=["dust"],
                 sil=[dict(items=[(F.queen, 1150, 1010, 0.75)], c="#0c0806", rimc="#ffc080", u0=0.4), dict(items=[(F.lotus, 1350, 1040, 0.8), (F.lotus, 1420, 1040, 0.7)], c="#0c1a10")],
                 txt=[T("NEITHHOTEP", y=230, size=90, u0=a("Neithhotep") - 0.1, anim="rise"), T("“NEITH IS SATISFIED” · A GODDESS OF THE DELTA", y=320, st="caps", size=30, u0=a("Neith,"))]), "dip")
    g0 = at(sc, "Some historians") - 0.2
    add(g0, dict(k="map", cam=cam_map((0, 0.42, 1350, 1450), (6, 0.42, 1350, 1400)), cities=[("SAIS", "Sais", 0.2, {}), ("NAQADA", "Naqada", 0.4, {})],
                 routes=[(["Sais", (1150, 900), (1300, 1500), "Naqada"], 0.8, 2.2, "#ffd27a")], txt=[T("A ROYAL MARRIAGE?", y=860, size=64, u0=1.0, anim="rise")]), "fade")
    # ---------------- 25 machinery
    sc = 25; s0 = SCENE_SPAN[sc][0]
    a = lambda w, n=1: at(sc, w, n) - s0
    imp = [(F.serekh, 420 + i * 520, 1050, 0.95, False, {"inner": "catfish", "falcon_on": True}) for i in range(4)]
    add(s0, dict(k="relief", items=imp, stone="#8a5a34", ambient=0.1, depth=9, groups={"all": imp},
                 cam=[(0, 0.9, 500, 640), (9, 0.9, 1900, 640)], light=[(0, 300, 300, 900, 1.3), (9, 2100, 300, 900, 1.3)],
                 txt=[T("CYLINDER SEAL IMPRESSIONS", y=200, st="caps", size=36, u0=0.4)]), "dip")
    m0 = at(sc, "Writing, once") - 0.2
    add(m0, dict(k="map", cam=cam_map((0, 0.42, 1450, 1650), (8, 0.45, 1450, 1650)), cities=[("MEMPHIS", "Memphis", 0.0, {"seal": True, "blaze": 0.2})],
                 routes=[(["Memphis", p], 0.6 + i * 0.25, 0.9, "#ffd27a") for i, p in enumerate(["Buto", "Sais", "Fayum", "Abydos", "Naqada", "Hierakonpolis", "Elephantine", (1700, 1300)])],
                 txt=[T("COUNT · TAX · COMMAND", y=860, size=68, u0=at(sc, "count, tax") - m0, anim="slam")]), "fade")
    # ---------------- 26 god-king
    sc = 26; s0 = SCENE_SPAN[sc][0]
    a = lambda w, n=1: at(sc, w, n) - s0
    add(s0, dict(k="land", sky="storm", ground="dark", horizon=980, smoke_back=3,
                 sil=[dict(items=[(F.falcon, 960, 640, 2.2, False, {"wings": True})], c="#1a1410", rimc="#ffd27a", u0=a("Horus") - 0.2, alpha=0.7),
                      dict(items=[(F.king_smite, 980, 1080, 0.95, False, {"kind": "double"}), (F.captive, 1220, 1080, 0.95)], c="#050304", rimc="#ffcf80")],
                 lightning=[a("Horus"), a("chaos"), a("job description") + 0.2], shake=[a("chaos")],
                 txt=[T("ORDER", x=520, y=300, size=96, u0=a("order"), anim="slam"), T("CHAOS", x=1400, y=300, st="red", size=96, u0=a("chaos"), anim="slam"),
                      T("HIS JOB DESCRIPTION", y=880, st="caps", size=40, u0=a("job description"))]), "dip")
    # ---------------- 27 beyond borders
    sc = 27; s0 = SCENE_SPAN[sc][0]
    a = lambda w, n=1: at(sc, w, n) - s0
    add(s0, dict(k="map", cam=cam_map((0, 0.45, 1400, 900), (a("far to the northeast"), 0.45, 1400, 900), (a("far to the northeast") + 2, 0.5, 1900, 700)),
                 routes=[(["Memphis", (1700, 800), "Sinai", (2300, 650), "Tel Arad"], a("found scratched"), 2.5, "#ffd27a")],
                 cities=[("SOUTHERN LEVANT", "Tel Arad", a("southern Levant"), {"seal": True, "blaze": a("southern Levant") + 0.3})], pins=[("Tel Arad", a("southern Levant") + 0.6)]), "dip")
    c1 = at(sc, "Wherever") - 0.2
    add(c1, dict(k="land", sky="sunset", ground="desert", horizon=800, sun=(1400, 700, 80, "#ffb060"), fx=["sand"],
                 sil=[dict(items=[(F.donkey, 300 + i * 360, 960, 0.6) for i in range(4)] + [(F.worker, 150 + i * 360, 960, 0.45) for i in range(4)], vx=60, x=-300, c="#100804", bob=(3, 4))]), "fade")
    # ---------------- 28 tomb at Abydos
    sc = 28; s0 = SCENE_SPAN[sc][0]
    add(s0, dict(k="land", sky="sunset", ground="desert", horizon=760, sun=(1500, 680, 70, "#ffb060"), fx=["sand"],
                 sil=[dict(items=[(F.mudbrick_tomb, 960, 900, 1.2, False, {"ruined": True})], c="#8a5432", rimc="#ffc070"),
                      dict(items=[(F.mudbrick_tomb, 960, 900, 1.2, False, {"ruined": False})], c="#ffd8a0", alpha=0.16, rim=False, u0=3.0, fade=2.0)],
                 txt=[T("ABYDOS · UMM EL-QA'AB", y=200, st="caps", size=36, u0=0.5, u1=5), T("THE PYRAMIDS: CENTURIES AWAY", y=870, st="caps", size=34, u0=at(sc, "The pyramids") - s0)]), "dip")
    # ---------------- 29 seal lists
    sc = 29; s0 = SCENE_SPAN[sc][0]
    a = lambda w, n=1: at(sc, w, n) - s0
    inners = ["catfish", "glyph", "none", "glyph", "none", "glyph", "none"]
    row = [(F.serekh, 300 + i * 300, 980, 0.62, False, {"inner": inners[i], "falcon_on": True}) for i in range(7)]
    add(s0, dict(k="relief", items=row, stone="#8a6a48", ambient=0.1, groups={f"s{i}": [row[i]] for i in range(7)},
                 gild=[(f"s{i}", a("listing") + 0.4 + (6 - i) * 0.45, "#ffc040" if i else "#ffe070") for i in range(7)],
                 cam=[(0, 0.8, 1500, 640), (a("Both lists") - 0.3, 0.8, 1300, 640), (a("Narmer") , 1.3, 330, 660)],
                 light=[(0, 2000, 300, 1200, 1.3), (a("Both lists"), 600, 300, 1200, 1.3)], fx=["dust"],
                 txt=[T("SEAL IMPRESSIONS · TOMBS OF DEN & QA'A", y=200, st="caps", size=32, u0=0.4, u1=a("Both lists")),
                      T("NARMER · FIRST OF THE LINE", y=880, size=64, u0=a("Narmer") + 0.2, anim="rise")]), "dip")
    # ---------------- 30 echoes
    sc = 30; s0 = SCENE_SPAN[sc][0]
    a = lambda w, n=1: at(sc, w, n) - s0
    eras = [("white", "OLD KINGDOM"), ("double", "NEW KINGDOM"), ("red", "PTOLEMAIC"), ("double", "ROMAN")]
    panels = []
    for i, (k, _) in enumerate(eras):
        panels += [(frame_rect(100 + i * 560, 120, 620 + i * 560, 1230, 12), 0, 0, 1), (F.king_smite, 360 + i * 560, 1150, 0.82, False, {"kind": k}), (F.captive, 520 + i * 560, 1150, 0.6)]
    add(s0, dict(k="relief", size=(2400, 1350), items=panels, stone="#b8986a", ambient=0.1,
                 cam=[(0, 0.95, 400, 680), (a("Even Greek") + 1.0, 0.95, 2000, 680)], light=[(0, 300, 300, 1000, 1.3), (a("Even Greek") + 1, 2100, 300, 1000, 1.3)],
                 txt=[T(e, x=200 + i * 520, y=880, st="caps", size=30, u0=0.4 + i * (a("Even Greek") / 3.5)) for i, (_, e) in enumerate(eras)]), "dip")
    y0 = at(sc, "The symbol") - 0.2
    add(y0, dict(k="relief", items=[(F.sema_tawy, 1200, 1100, 2.2)], stone="#5a4a3a", groups={"s": [(F.sema_tawy, 1200, 1100, 2.2)]},
                 gild=[("s", at(sc, "knotted") - y0, "#ffc040")], cam=[(0, 0.7, 1200, 680), (8, 0.85, 1200, 640)], light=[(0, 900, 300, 1400, 1.3)], fx=["dust"],
                 txt=[T("SEMA-TAWY · “UNION OF THE TWO LANDS”", y=880, st="caps", size=34, u0=0.6)]), "sand")
    # ---------------- 31 first great state
    sc = 31; s0 = SCENE_SPAN[sc][0]
    a = lambda w, n=1: at(sc, w, n) - s0
    add(s0, dict(k="map", cam=cam_map((0, 0.38, 2300, 900), (a("In Egypt") - 0.3, 0.38, 2300, 900), (a("In Egypt") + 1.0, 0.36, 1500, 1550)),
                 cities=[("UR", (3100, 700), 0.2, {"seal": True}), ("URUK", (3050, 560), 0.4, {"seal": True}), ("KISH", (2960, 380), 0.6, {"seal": True})],
                 labels=[("MESOPOTAMIA · RIVAL CITIES", (2900, 250), 0.4, a("In Egypt") - 0.2, "caps", 34)],
                 border=(a("a single ruler") - 0.3, DUR[sc] - 0.5), txt=[T("ONE RULER · ONE COUNTRY", y=870, size=64, u0=a("entire country") - 0.2, anim="rise")]), "dip")
    # ---------------- 32 finale
    sc = 32; s0 = SCENE_SPAN[sc][0]
    a = lambda w, n=1: at(sc, w, n) - s0
    add(s0, dict(k="relief", items=SMITE, slab=SLAB, groups=SMITE_G, stone="#3e5244", fx=["dust", "embers"],
                 cam=[(0, 2.0, 950, 380), (a("It never") - 0.2, 2.0, 950, 380), (a("Two kingdoms"), 0.62, 1200, 675), (DUR[sc] + 3, 0.58, 1200, 675)],
                 light=[(0, 800, 280, 500, 1.4), (a("It never"), 900, 300, 600, 1.4), (a("Two kingdoms"), 1200, 400, 1700, 1.4)],
                 gild=[("king", a("His name"), "#ffc040")],
                 txt=[T("TWO KINGDOMS BECAME ONE", y=170, size=60, u0=a("Two kingdoms"), u1=a("His name") - 0.2, anim="rise"),
                      T("THE WORLD'S FIRST GREAT STATE", y=900, size=52, u0=a("first great state") - 0.6, u1=a("His name") - 0.2, anim="rise"),
                      T("NARMER", y=900, size=110, u0=a("Narmer") - 0.15, anim="slam")], flash=[a("Narmer") - 0.15]), "dip")
    end0 = SCENE_SPAN[32][1]
    add(end0, dict(k="type", bg="black", fx=["embers"], txt=[T("THE FIRST PHARAOH", y=480, size=110, u0=0.3, anim="grow"), T("TALES OF HISTORY", y=620, st="caps", size=36, u0=1.0)]), "dip")
    S.sort(key=lambda x: x[0])
    return S


if __name__ == "__main__":
    print("TOTAL", round(TOTAL, 1))
    for sc in range(5, 33): print(sc, round(VO_START[sc], 2), DUR[sc])
    print(len(scenes()), "shots")
