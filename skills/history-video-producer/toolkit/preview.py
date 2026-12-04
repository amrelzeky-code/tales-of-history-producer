"""Contact sheet of every shot (mid-frame) to review a storyboard before the full render.
Usage: python3 preview.py PROJ OUT.jpg [first_shot] [last_shot]"""
import sys, os, time, traceback
TK = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, TK)
proj = os.path.abspath(sys.argv[1]); sys.argv = [sys.argv[0], proj] + sys.argv[2:]
out = sys.argv[2]; a = int(sys.argv[3]) if len(sys.argv) > 3 else 0; b = int(sys.argv[4]) if len(sys.argv) > 4 else 999
import numpy as np, cv2
import render as R
tiles = []
for i in range(a, min(b, len(R.SHOTS))):
    s, e = R.span(i); T = s + min(e - s - 0.1, max(1.2, (e - s) * 0.6))
    try: f = R.frame(T)
    except Exception: traceback.print_exc(); f = np.zeros((1080, 1920, 3), np.float32); f[..., 0] = 0.6
    t = cv2.resize((f * 255).astype(np.uint8), (480, 270)); cv2.putText(t, f"#{i} {T:.0f}s", (6, 262), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
    tiles.append(t); print(i, R.SHOTS[i][1]["k"], round(T, 1), flush=True)
while len(tiles) % 4: tiles.append(np.zeros((270, 480, 3), np.uint8))
cv2.imwrite(out, cv2.cvtColor(np.vstack([np.hstack(tiles[i:i + 4]) for i in range(0, len(tiles), 4)]), cv2.COLOR_RGB2BGR))
