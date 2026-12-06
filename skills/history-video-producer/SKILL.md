---
name: history-video-producer
description: Produces a full faceless history documentary for YouTube from a video title and target length — researched script, Kokoro TTS voice kit, code-drawn motion-graphics video with music and sound effects, closed captions, 5 vertical Shorts, a ready thumbnail and YouTube metadata. Use when the user says "make a video about X", "produce a documentary on X, N minutes", "create a Tales of History episode", or uploads a Kokoro audio zip for a video in progress.
---

# History Video Producer (Tales of History)

Input: **video title** (topic) and **target length in minutes**. Optional: Kokoro voice (default `bm_george`), speed (default 1.0), notes.

The work runs in TWO PHASES, because Kokoro TTS runs on the user's own PC:
- **Phase A**: research → script doc → script.json → Kokoro kit zip → STOP and wait for the audio zip.
- **Phase B** (after the user uploads `<slug>_audio.zip`): storyboard spec → preview → render + score + captions + reels → thumbnail + metadata → deliver.

Keep every file for one video in one folder named after the video: `PROJ="$WORK/videos/<Title>"`, where `WORK` is the working directory (`pwd`).

## 0. Setup (both phases)
1. The toolkit ships inside this skill at `<this skill's base directory>/toolkit`. Copy it to the working directory once and point `TOOLKIT` at the copy:
   `cp -rn "<skill base dir>/toolkit" "$WORK/toolkit"` and use `TOOLKIT="$WORK/toolkit"` (export it in every Bash call that runs toolkit scripts; spec files read it via `os.environ["TOOLKIT"]`).
2. Read `$TOOLKIT/README.md` fully — it is the API reference for shot types and keys, timing anchors, score moods, reels and the spec skeleton. Read `$TOOLKIT/examples/minimal_spec_example.py` (tested) and skim `examples/narmer_spec_reference.py` for richer shot ideas (its paths are from the original project; borrow patterns, not paths).
3. Check `which ffmpeg ffprobe`, Python packages `numpy cv2 PIL scipy`, and fonts `fc-list | grep -iE 'cardo|montserrat'`. If something is missing and cannot be installed, say which and continue with fallbacks.
4. Create a task list with the phase's steps.

## Phase A — Script and voice kit

### A1. Research
WebSearch the topic with several distinct queries (dates, key people, primary sources and artifacts, surprising facts, scholarly debates). Phrase uncertain claims carefully ("historians believe…").

### A2. Script
- ~140 spoken words per minute of target length.
- 5–6 acts (`hook`, story acts, `legacy`), 20–34 scenes; each scene 2–5 sentences = one VO file.
- Hook within the first 5 seconds (question, paradox, striking image). Close with a callback to the hook and a soft channel CTA.
- Write for the ear: short sentences, concrete images. Add a `tts` override where spoken form differs from display text ("3100 BCE" → "thirty-one hundred B.C.E.").
- Put the script + storyboard in a shareable doc (per scene: VO, [SFX]/[MUSIC] cues, visual, motion/camera note, AI video prompt).

### A3. script.json
```json
{"title": "...",
 "acts": [{"id": "hook", "title": "...", "card": false}, {"id": "a1", "title": "Act I — ...", "card": true}],
 "scenes": [{"act": "hook", "text": "...", "tts": "optional spoken override"}]}
```

### A4. Kokoro kit
- `python3 "$TOOLKIT/kokoro_kit.py" "$PROJ" "$PROJ/<slug>_kokoro_kit.zip" [voice] [speed]`
- Send the zip to the user. Tell them: unzip on Windows, double-click `RUN_ME.bat` (first run installs Kokoro into a local venv), then upload the generated `<slug>_audio.zip`.
- **STOP** until the audio zip arrives.

## Phase B — Build the video

### B1. Audio intake
Unzip the audio zip into a new empty folder, then copy the wavs to `PROJ/audio/scene01.wav … sceneNN.wav`. Verify count == scenes and durations with ffprobe. Total audio sets the video length.

### B2. Storyboard spec (`PROJ/spec.py`)
- `TM = Timing(PROJ)`; anchor beats to spoken words with `TM.at(scene, "word", nth, off)`.
- Use `chapter_cards(TM)`, `title_card(...)`; set `ACT_MOODS` (hook, wonder, mystery, war, build, legacy), `BRAND`, `FILM_OFFSET`.
- Vary shot types: MapShot (geography, movement), ReliefShot (torch-lit carved figures), LandShot (painted landscapes), ObjectShot (artifacts), TypeShot (kinetic dates/numbers/quotes), SplitShot (comparisons). Vary transitions (fade, dip, flash, whip, sand, cut); `card=True` for orchestral hits on act cards.
- `mapart` and `land2` are Egypt-specific. For other regions/eras write `PROJ/assets.py` with new map outlines and places, landscapes, figures (Pen class) and objects, reusing `lib.py` helpers.
- Rules: no gore; keep on-screen text between y=170 and y=900 (132 px letterbox bars); every shot must move (camera keyframes, particles, light).
- `REELS = [(name, first_scene, last_scene, "Line1\\NLine2", brand?)]` — 5 self-contained moments, each < 60 s, with punchy 2-line titles.
- Optional `extra_sound(A, sfx, music, amb)` for one-off effects.

### B3. Preview
`python3 "$TOOLKIT/preview.py" "$PROJ" "$PROJ/build/preview.jpg"`; view the image; fix empty, weak or overlapping shots; repeat until it looks right.

### B4. Build
- `nohup bash "$TOOLKIT/pipeline.sh" "$PROJ" > "$PROJ/build/pipeline.out" 2>&1 &`
- Time ≈ length_s × 24 × 0.8 / CPU cores seconds. Poll `PROJ/build/status.log` with sleeps under 10 minutes until it shows `ALL DONE`. Run no other heavy jobs meanwhile (memory).
- Outputs: `video/<SAFE>_1080p.mp4` (~380 MB cap), `video/<SAFE>_720p.mp4`, `captions/<SAFE>.en.srt`, `reels/*.mp4` + `reels.md`, `build/contact_sheet.jpg`.

### B5. QA
View the contact sheet; confirm duration ≈ audio total + intro/outro; check loudness ≈ −14 LUFS and true peak ≤ −1 dB (`ffmpeg -i X -af ebur128=peak=true -f null -`); spot-check captions and one reel.

### B6. Thumbnail + metadata
- **Thumbnail (required).** Write `PROJ/thumbnail.json` with the script, e.g. `{"words": "NOT A|KING?", "badge": "2670 BC", "side": "auto"}`. Use 2–4 ALL-CAPS words that differ from the title and raise a question or surprise. `|` splits the lines and the last line is drawn in gold. `pipeline.sh` then runs `toolkit/thumbnail.py`, which writes `PROJ/thumbnail/thumbnail_A/B/C.jpg`, `thumbnail.jpg`, `preview_sheet.jpg` and `thumbnail.json` (real 1280×720 JPGs under 2 MB, made from the best frames of the rendered video, with letterbox removed, warm grade and brand text).
- Look at `preview_sheet.jpg`: check that the words are readable at phone size, there is one clear subject not covered by text, and there are no labels drawn in the video. If none passes, rerun with `--times <sec,...>` or `--image build/hero.png`. Choose with `python3 "$TOOLKIT/thumbnail.py" "$PROJ" --pick B`.
- Also write `PROJ/thumbnail/thumbnail_prompt.md` with 2 alternative concepts as image prompts (optional, for an image generator).
- `PROJ/youtube/metadata.md`: 3 title options, description (hook paragraph, summary, chapters from `python3 "$TOOLKIT/chapters.py" "$PROJ"`, sources), 15–20 tags, hashtags, and a reels table (file, title, description, hashtags).

### B7. Deliver
- If a folder on the user's computer is connected, write the whole `<Title>` folder there.
- Otherwise send: the 1080p video if under 400 MiB (else 720p, or split into parts), the SRT, the 5 reels, thumbnail/thumbnail.jpg and metadata.md.
- Final reply: what was made, where it is, one next step.

## Known limits
- Kokoro must run on the user's PC.
- Visuals are code-drawn motion graphics; new eras need new asset code.
- Sent files are limited to 400 MiB each.
