# Tales of History Producer

A Claude plugin that produces faceless history documentaries for YouTube from just a **title** and a **target length**.

## What it makes
For each video, in a folder named after the video:
- Researched script and storyboard (VO, SFX/music cues, visuals, AI video prompts)
- A **Kokoro TTS kit** (`RUN_ME.bat`) to generate the narration on your Windows PC
- A code-drawn motion-graphics documentary (1080p and 720p, 24 fps) with music, sound effects and loudness at −14 LUFS
- English closed captions (`.srt`)
- 5 vertical YouTube Shorts with titles
- A ready **1280×720 thumbnail** (3 variants from the best video frames, with brand text) plus YouTube metadata (titles, description, chapters, tags)

## How to use
1. Ask Claude: *"Make a video: The Fall of Constantinople, 12 minutes."*
2. Claude writes the script and sends a Kokoro kit zip. Unzip it on your PC, run `RUN_ME.bat`, and upload the `<slug>_audio.zip` it creates.
3. Claude builds the video, captions, Shorts, thumbnail and metadata.

## Install
In Claude Code:

```
/plugin install tales-of-history-producer --marketplace amrelzeky-code/tales-of-history-producer
```

Or add this repository (`amrelzeky-code/tales-of-history-producer`) as a plugin marketplace in Claude, then install **tales-of-history-producer**.

## Contents
- `skills/history-video-producer/SKILL.md` — the workflow
- `skills/history-video-producer/toolkit/` — rendering engine (shots, maps, landscapes, figures), timing, score/SFX synth, captions, reels, Kokoro kit builder, `pipeline.sh`. See its `README.md` for the API.

- `agents/tales-channel-manager.md`: the **channel manager agent**. It runs the channel: produces the next episode every 2 days, builds the thumbnail, tags, description, chapters, captions and Shorts, and uploads through the YouTube Data API as private + scheduled.
- `channel-manager/`: the agent's tools and setup:
  - `ytm.py`: YouTube API tool (status, publish, fix, comment, schedule)
  - `SETUP.md`: one-time Google API setup
  - `scheduled-tasks/`: the daily manager and weekly channel-watch prompts
  - `strategy/`: channel audit, competitor analysis and the 30-topic plan (`CHANNEL_REPORT.md`, `validated_ideas.json`)

Credentials (`.secrets/`) are never stored in this repo. Each user creates their own (see `channel-manager/SETUP.md`).

## Requirements
Python 3 with numpy, opencv-python, pillow, scipy; ffmpeg/ffprobe; Cardo and Montserrat fonts. Kokoro runs on the user's PC (Python 3.10–3.12).

## Limits
- Build time is roughly 1 hour per 10 minutes of video on 2 CPU cores.
- Maps and landscapes ship for Ancient Egypt; other eras get new assets drawn per project.

## License
MIT
