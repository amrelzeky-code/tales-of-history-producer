"""YouTube chapter timestamps from the act cards. Usage: python3 chapters.py PROJ"""
import sys, os
TK = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, TK)
from timing import Timing
TM = Timing(os.path.abspath(sys.argv[1]))
fmt = lambda t: f"{int(t // 60)}:{int(t % 60):02d}"
lines = ["0:00 Intro"] if not TM.CARDS or TM.CARDS[0][0] > 1 else []
for t, act, title in TM.CARDS: lines.append(f"{fmt(t)} {title}")
print("\n".join(lines))
