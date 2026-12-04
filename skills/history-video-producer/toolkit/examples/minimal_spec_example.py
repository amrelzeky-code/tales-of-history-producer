import os, sys
PROJ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("TOOLKIT", "/home/claude/toolkit"))
from timing import Timing
from spec_helpers import *
import figs as F

TM = Timing(PROJ)
TOTAL = TM.TOTAL
ACT_MOODS = {"I": "war"}
BRAND = "TALES OF HISTORY"
REELS = [("01_palette", 1, 2, "Decoding the World's\\NOldest Propaganda")]

SLAB = (760, 40, 1640, 1310)
SMITE = [(F.serekh, 1200, 300, 0.42, False, {"inner": "catfish", "falcon_on": False}), (cowhead, 900, 260, 1.0), (cowhead, 1500, 260, 1.0),
         (F.king_smite, 1100, 1010, 0.62, False, {"kind": "white"}), (F.captive, 1255, 1010, 0.62),
         (F.papyrus, 1470, 760, 0.6), (F.falcon, 1470, 610, 0.6), (fallen, 1060, 1210, 0.62), (fallen, 1380, 1230, 0.62, True)]
G = {"king": [SMITE[3]], "horus": [SMITE[6]]}


def scenes():
    S = chapter_cards(TM)
    a = lambda w: TM.at(1, w) - TM.SCENE_SPAN[1][0]
    S.append((TM.SCENE_SPAN[1][0], dict(k="relief", items=SMITE, slab=SLAB, groups=G, stone="#3e5244", fx=["dust"],
              cam=[(0, 0.62, 1200, 675), (a("Narmer,") + 1, 1.05, 1080, 560), (a("Above") + 0.8, 1.15, 1430, 640), (TM.DUR[1], 0.62, 1200, 675)],
              light=[(0, 1000, 300, 1200, 1.3), (a("Above"), 1500, 400, 1100, 1.3)],
              glow=[("king", a("Narmer,"), a("Above"), "#ffd27a"), ("horus", a("the falcon"), 99, "#ffd27a")],
              labels=[("NARMER", (1050, 620), a("Narmer,"), a("Above"), (-330, 60)), ("HORUS", (1490, 560), a("the falcon"), 99, (300, -60))],
              txt=[T("THE GOD DELIVERS THE NORTH", y=880, size=58, u0=a("The god delivers"), anim="rise")]), "dip"))
    s2 = TM.SCENE_SPAN[2][0]
    S.append((s2, dict(k="relief", items=[(F.serpopards, 1200, 1040, 0.8)], stone="#3e5244", groups={"n": [(F.serpopards, 1200, 1040, 0.8)]},
              glow=[("n", TM.at(2, "entwined") - s2, 99, "#ffd27a")], cam=[(0, 0.8, 1200, 700)], light=[(0, 1200, 400, 1300, 1.3)],
              txt=[T("TWO LANDS BOUND?", y=200, size=70, u0=TM.at(2, "symbol") - s2, anim="slam")]), "flash"))
    s3 = TM.SCENE_SPAN[3][0]
    S.append((s3, dict(k="type", counters=[(120000, 960, 330, TM.at(3, "one hundred") - s3, TM.at(3, "one hundred") - s3 + 1.4, 100)],
              txt=[T("PRISONERS", x=1530, y=330, st="caps", size=30, u0=TM.at(3, "prisoners") - s3)]), "dip"))
    s4 = TM.SCENE_SPAN[4][0]
    S.append((s4, dict(k="map", cam=[(0, 0.42, 1500, 1500)], tide=(0.5, 6), txt=[T("ONE LAND", y=860, size=86, u0=TM.at(4, "One land") - s4, anim="slam")]), "sand"))
    S.append(title_card(TM.SCENE_SPAN[4][1], "The First Pharaoh", "Tales of History"))
    return S
