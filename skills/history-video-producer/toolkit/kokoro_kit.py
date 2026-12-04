"""Make the Windows Kokoro narration kit for a project. Usage: python3 kokoro_kit.py PROJ OUT_ZIP [voice] [speed]"""
import sys, os, json, zipfile, re
proj, out = os.path.abspath(sys.argv[1]), sys.argv[2]
voice = sys.argv[3] if len(sys.argv) > 3 else "bm_george"
speed = float(sys.argv[4]) if len(sys.argv) > 4 else 0.95
S = json.load(open(os.path.join(proj, "script.json"), encoding="utf-8"))
texts = [s.get("tts", s["text"]) for s in S["scenes"]]
slug = re.sub(r"[^A-Za-z0-9]+", "_", S["title"]).strip("_")[:40]
n = len(texts)
py = f'''# {S["title"]}: narration batch. Makes scene01.wav ... scene{n:02d}.wav with Kokoro-82M, then zips them.
VOICE = "{voice}"   # bm_george, am_michael, am_adam, bm_lewis, af_heart, bf_emma
SPEED = {speed}
LANG = "{voice[0]}"     # "b" British, "a" American (first letter of the voice)
import os, shutil
import numpy as np
import soundfile as sf
from kokoro import KPipeline
SCENES = {json.dumps(texts, indent=1, ensure_ascii=False)}
here = os.path.dirname(os.path.abspath(__file__))
out = os.path.join(here, "{slug}_audio")
os.makedirs(out, exist_ok=True)
print("Loading Kokoro (first run downloads the model)...")
pipe = KPipeline(lang_code=LANG, repo_id="hexgrad/Kokoro-82M")
for i, text in enumerate(SCENES, 1):
    path = os.path.join(out, f"scene{{i:02d}}.wav")
    if os.path.exists(path):
        print(f"[{{i:02d}}/{n}] already done"); continue
    parts = [np.asarray(a, dtype=np.float32) for _, _, a in pipe(text, voice=VOICE, speed=SPEED, split_pattern=None) if a is not None]
    if not parts: print(f"[{{i:02d}}] WARNING: no audio"); continue
    wav = np.concatenate(parts); sf.write(path, wav, 24000)
    print(f"[{{i:02d}}/{n}] scene{{i:02d}}.wav  {{len(wav)/24000:.1f}} s")
done = sorted(f for f in os.listdir(out) if f.endswith(".wav"))
print(f"\\n{{len(done)}} of {n} files ready.")
if len(done) == {n}:
    zp = shutil.make_archive(os.path.join(here, "{slug}_audio"), "zip", out)
    print("Zipped:", zp, "-> upload this zip to Claude.")
else:
    print("Some scenes are missing. Run RUN_ME.bat again to finish them.")
'''
bat = r'''@echo off
setlocal
cd /d "%~dp0"
set PY=
for %%V in (3.12 3.11 3.10) do (
  if not defined PY ( py -%%V -c "import sys" >nul 2>&1 && set PY=py -%%V )
)
if not defined PY (
  echo Python 3.10-3.12 not found. Install Python 3.12 from python.org and tick "Add python.exe to PATH".
  pause & exit /b 1
)
if not exist ".venv\Scripts\python.exe" ( %PY% -m venv .venv || (echo Could not create .venv & pause & exit /b 1) )
".venv\Scripts\python.exe" -m pip install --upgrade pip >nul
".venv\Scripts\python.exe" -m pip install "kokoro>=0.9.4" soundfile numpy || (echo Install failed - check internet. & pause & exit /b 1)
".venv\Scripts\python.exe" make_audio.py
pause
'''
readme = f"{S['title']} - narration kit\r\n\r\n1. Unzip anywhere. 2. Double-click RUN_ME.bat (first run installs Kokoro, ~1 GB).\r\n3. Upload {slug}_audio.zip to Claude when it finishes.\r\nRe-running skips finished scenes. Change VOICE/SPEED at the top of make_audio.py.\r\n"
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr(f"{slug}_kokoro_kit/make_audio.py", py)
    z.writestr(f"{slug}_kokoro_kit/RUN_ME.bat", bat.replace("\n", "\r\n"))
    z.writestr(f"{slug}_kokoro_kit/README.txt", readme)
print("kit ->", out, f"({n} scenes, {sum(len(t.split()) for t in texts)} words)")
