# Documentary video toolkit (code-drawn motion graphics + synthesized sound)

Everything runs offline with Python (numpy, OpenCV, scipy, Pillow) and ffmpeg. Narration comes from Kokoro, run on the user's PC.

## Project folder (one per video, named after the title)
```
<Title>/
  script.json            title, acts, scenes[{act, text, tts?}]       (written by Claude)
  spec.py                the storyboard: shots timed to the narration (written by Claude)
  audio/sceneNN.wav      Kokoro narration, one file per scene         (from the user)
  <slug>_kokoro_kit.zip  Windows kit that makes the audio             (kokoro_kit.py)
  video/  captions/  reels/  thumbnail/  youtube/                     (outputs)
  build/                 temp: phrases cache, render parts, mix, status.log
```

## Commands (TK = toolkit folder)
| Step | Command |
|---|---|
| Narration kit | `python3 TK/kokoro_kit.py PROJ PROJ/<slug>_kokoro_kit.zip [voice] [speed]` |
| Preview shots | `python3 TK/preview.py PROJ out.jpg [first] [last]` (mid-frame of each shot) |
| Full build | `nohup TK/pipeline.sh PROJ &` then watch `PROJ/build/status.log` until `ALL DONE` |
| Captions only | `python3 TK/captions.py PROJ out.srt` |
| Thumbnail | `python3 TK/thumbnail.py PROJ [--words "LINE 1\|GOLD WORD"] [--badge "2670 BC"] [--times 312,540] [--image build/hero.png]` → `PROJ/thumbnail/` (3 variants + preview_sheet.jpg). Then `--pick B --copy-to <package>/thumbnail.jpg`. Settings can live in `PROJ/thumbnail.json`. The pipeline runs it automatically at the end. |

Render speed is about 0.8 s per frame per core; the pipeline uses 2 cores. A 10-minute film takes about 60–90 minutes. Never run `score.py` alongside the renders: it can run out of memory. The pipeline runs it after them.

## spec.py skeleton
```python
import os, sys
PROJ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("TOOLKIT", "/home/claude/toolkit"))
from timing import Timing
from spec_helpers import *          # T(), chapter_cards(), title_card(), frame_rect, g_inc, cowhead, fallen, water
import figs as F                    # figure library (Pen-based drawings)
TM = Timing(PROJ); TOTAL = TM.TOTAL
ACT_MOODS = {"I": "hook", "II": "wonder", "III": "mystery", "IV": "war", "V": "build", "VI": "legacy"}
BRAND = "TALES OF HISTORY"
REELS = [("01_slug", first_scene, last_scene, "Title line 1\\NLine 2"), ...]   # 5 reels, each < 60 s
def scenes():
    S = chapter_cards(TM)           # act title cards (acts with "card": true)
    s0 = TM.SCENE_SPAN[1][0]; a = lambda w: TM.at(1, w) - s0      # local time of a spoken word
    S.append((s0, dict(k="land", ...), "dip"))
    S.append((TM.at(1, "pyramids") - 0.2, dict(k="map", ...), "whip"))   # cut on a word
    S.append(title_card(TM.SCENE_SPAN[TM.N][1], "Title", "Tales of History"))
    return S
```
Every shot is `(absolute_start, spec, transition)`. A shot lasts until the next one starts. Times inside a spec are **local seconds from the shot start**: use `TM.at(scene, "word") - shot_start`. Transitions: `fade`, `dip` (through black), `flash`, `whip`, `sand` (gold-edged dissolve) and `cut`.

Timing API: `TM.VO_START[i]`, `TM.SCENE_SPAN[i] = (start, end)`, `TM.DUR[i]`, `TM.at(i, word, nth=1, off=0)`, `TM.CARDS`, `TM.ACTS`, `TM.N`, `TM.TEXT`.

## Shot types (`k=`) and their keys
**Common:** `txt=[T(...)]`, `fx=["dust","embers","sand","stars","snow"]`, `flash=[u]`, `shake=[u]`, `shock=[(u,x,y)]` (shockwave), `burst=[(u,x,y)]` (sparks).
`T(s, x, y, u0, u1, st, size, anim, strike)` with `st` = metal | stamp | caps | label | serif | red | dark and `anim` = fade | slam | rise | grow. Keep `y` between 170 and 900, because the letterbox bars cover the rest.

- **map**: painted map of Egypt/Near East (`mapart.PLACES` has named places; any `(x, y)` canvas point also works; canvas 3200×3000).
  - `cam=[(u, zoom, cx, cy[, angle])]` (zoom 0.36 = whole country, 1.0 = city detail)
  - `labels=[(text, place, u0, u1, style, size)]`
  - `cities=[(NAME, place, u, {seal, kill:u, blaze:u, off:(dx,dy)})]`
  - `routes=[([places], u0, dur, "#hex")]`
  - `pins=[(place, u)]`, `flow=u` (river flow), `flood=(u0, u1)`, `kemet=u`, `deshret=u`, `tide=(u0, u1)` (gold wash moving north)
  - `split=(u, y)`, `storm=u`, `border=(u0, u1)` (gold outline trace), `dim=0.6`
  - **For a non-Egypt topic**, add a `mapart`-style painter for the region in the project folder.
- **relief**: torch-lit carved stone made from figure items. `items=[(fn, x, y, scale[, flip, kwargs])]` on a 2400×1350 canvas, with keys:
  - `incise=[...]`, `slab=(x0, y0, x1, y1)`, `stone="#hex"`, `paint="#hex"` (painted plaster), `depth`, `ambient`
  - `groups={name: items}`, `glow=[(group, u0, u1, "#hex")]`, `gild=[(group, u, "#hex")]` (turns gold)
  - `labels=[(text, (x, y), u0, u1, (dx, dy))]` draws decode labels with leader lines
  - `cam=[(u, zoom, cx, cy)]` (0.62 shows a tall slab whole), `light=[(u, x, y, radius, intensity)]`
- **land**: landscape and silhouettes.
  - `bg="valley"|"delta"` (painted Nile scenes), or `sky=` dawn|day|sunset|night|red|storm|mist|sepia|murk|dusk with `ground=` desert|valley|dark|delta|water|sepia|none, `horizon=y`, `sun=(x, y, r, "#hex")`
  - `sil=[dict(items=[...], c, rimc, x, y, vx, bob=(amp, freq), u0, fade, alpha, rim, grow=(u0, u1), top, glowc)]`
  - `lamps=[(x, y, r, "#hex", u0)]`, `smoke=n`, `smoke_back=n`, `lightning=[u]`, `tint=("#hex", a)`, `stone_at=u` (turns to stone), `grain_old=True`
- **obj**: spotlit 3D objects on stone, sand or sky.
  - `objs=[dict(k=white|red|double|palette|macehead|jar|sherd|seal|vulture|cobra|lotus|papyrus|clay, x, y, s, u0, glow, spin, path=[(u, x, y, s)], ignite=u)]`
  - `spot=[(u, x, y)]`, `smokefig=[(items, u0, x)]`
- **type**: kinetic typography on `bg=stone|black|parch`. `counters=[(value, x, y, u0, u1, size)]`.
- **split**: `a=spec, b=spec` side by side with a gold seam.

**Figures (`figs.py`, origin at the feet, about 1000 units tall):** king_smite, king_walk, captive, bearer, headless, serpopards, bull, fortress, falcon, papyrus, lotus, boat, soldier(weapon), scribe, worker, queen, donkey, archaeologist, hippo, catfish, profile_bust(kind), serekh(inner), jar, sema_tawy, mudbrick_tomb, walls, town and crown(p, kind). `F.draw(w, h, items)` returns a mask. For new subjects (Romans, Vikings, Samurai…), write new `Pen` figures in a project `assets.py`, in the same style: a simple silhouette from `limb`/`poly`/`ell` that reads clearly as a relief or silhouette.

**Audio:** `ACT_MOODS` picks the music bed per act (hook, wonder, mystery, war, build, legacy). Hits, whooshes, thunder, ticks, shimmers and ambiences are added automatically from the shots: slams, flashes, shakes, lightning, transitions, maps, counters, labels, embers and landscapes. For one-off effects, define `extra_sound(A, sfx, music, amb)` in spec.py, using `audio_lib` instruments: cello, choir, taiko, drum_low, tek, boom, orch_hit, whoosh, riser, heartbeat, wind, river, chirp, falcon, chisel, shimmer, crackle, tick.

`examples/narmer_spec_reference.py` is the full 28-scene storyboard of *The First Pharaoh*, written against an older global API. Use it for style and density: about one new shot every 8–12 seconds, a word-synced event every few seconds.
