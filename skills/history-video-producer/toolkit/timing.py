"""Narration timing for a project: phrase detection, scene layout, word -> time anchors.

Project layout:  PROJ/script.json, PROJ/audio/sceneNN.wav (NN = 01..N)
script.json: {"title": str, "acts": [{"id": "I", "title": "...", "card": false}, ...],
              "scenes": [{"act": "I", "text": "...", ...}, ...]}
"""
import json, os, re, subprocess

PRE, POST, CARD, LEAD = 0.55, 0.85, 3.6, 0.6


def detect_phrases(wav, noise="-38dB", d=0.22):
    out = subprocess.run(["ffmpeg", "-hide_banner", "-i", wav, "-af", f"silencedetect=noise={noise}:d={d}", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([0-9.]+)", out)]
    ends = [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", out)]
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", wav],
                               capture_output=True, text=True).stdout)
    # speech = gaps between silences
    sil = sorted(zip(starts, ends + [dur] * (len(starts) - len(ends))))
    ph, t = [], 0.0
    for a, b in sil:
        if a - t > 0.05: ph.append((t, a))
        t = b
    if dur - t > 0.05: ph.append((t, dur))
    return ph, dur


class Timing:
    def __init__(self, proj):
        self.proj = proj
        self.script = json.load(open(os.path.join(proj, "script.json"), encoding="utf-8"))
        self.title = self.script["title"]
        self.scenes = self.script["scenes"]
        self.N = len(self.scenes)
        self.TEXT = [s["text"] for s in self.scenes]
        acts = {a["id"]: a for a in self.script.get("acts", [])}
        cache = os.path.join(proj, "build", "phrases.json")
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        if os.path.exists(cache) and json.load(open(cache)).get("n") == self.N:
            c = json.load(open(cache)); self.PH = {int(k): v for k, v in c["ph"].items()}; self.DUR = {int(k): v for k, v in c["dur"].items()}
        else:
            self.PH, self.DUR = {}, {}
            for i in range(1, self.N + 1):
                self.PH[i], self.DUR[i] = detect_phrases(os.path.join(proj, "audio", f"scene{i:02d}.wav"))
            json.dump({"n": self.N, "ph": self.PH, "dur": self.DUR}, open(cache, "w"))
        self.VO_START, self.SCENE_SPAN, self.CARDS = {}, {}, []
        t, prev_act = LEAD, None
        for i, sc in enumerate(self.scenes, 1):
            act = sc.get("act")
            if act != prev_act and acts.get(act, {}).get("card"):
                self.CARDS.append((t, act, acts[act]["title"])); t += CARD
            prev_act = act
            t += PRE
            self.VO_START[i] = t
            t += self.DUR[i] + POST
            self.SCENE_SPAN[i] = (self.VO_START[i] - PRE, t)
        self.TOTAL = t + 3.0
        self.ACTS = {}
        for i, sc in enumerate(self.scenes, 1):
            a = sc.get("act"); s, e = self.SCENE_SPAN[i]
            if a not in self.ACTS: self.ACTS[a] = [s, e]
            else: self.ACTS[a][1] = e

    def word_time(self, sc, word, nth=1):
        text = self.TEXT[sc - 1]; idx = -1
        for _ in range(nth):
            idx = text.find(word, idx + 1)
        if idx < 0: raise ValueError(f"{word!r} not found in scene {sc}: {text[:60]}...")
        return self.frac_time(sc, idx / len(text), snap=True)

    def frac_time(self, sc, f, snap=False):
        ph = self.PH[sc]; tot = sum(b - a for a, b in ph); target = f * tot; acc = 0
        for a, b in ph:
            if acc + (b - a) >= target:
                t = a + (target - acc)
                if snap:
                    for a2, _ in ph:
                        if abs(a2 - t) < 0.45: return a2
                return t
            acc += b - a
        return ph[-1][1]

    def at(self, sc, word, nth=1, off=0.0):
        """Absolute film time where `word` (first/nth occurrence) is spoken in scene sc."""
        return self.VO_START[sc] + self.word_time(sc, word, nth) + off
