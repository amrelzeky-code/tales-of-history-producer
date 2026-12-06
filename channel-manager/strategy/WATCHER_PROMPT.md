# Weekly channel watcher (schedule: every Monday 09:00)

Paste this as the prompt of a scheduled task (Claude app → Scheduled tasks → New), or ask Claude: "create a weekly scheduled task from tales-of-history/WATCHER_PROMPT.md".

---
You are the weekly watcher for the YouTube channel "Tales of History" (https://www.youtube.com/@Talesofhistory26), a faceless channel of animated ancient-history documentaries. Project folder: C:/newlap/Injaz Tech/Remote Sensing/Claude Workspace/tales-of-history. Read CHANNEL_REPORT.md first.

Use only public data. Never sign in to YouTube or change the channel.

1. List channel videos and Shorts with `yt-dlp --flat-playlist -J`. For each new video, get metadata with `yt-dlp -J --skip-download <url>` and flag: category not Education, no tags, title >60 chars or without a name/date, no hashtags, no chapters, auto captions only, no "next episode" link. Lint titles with youtube-agent/skills/yt-package/title.py.
2. Flag if more than 8 days since the last long upload.
3. Compare views with the previous file in weekly-reports/.
4. Refresh the last 30 uploads of @HistoryTime @FallofCivilizations @KingsandGenerals @ToldinStone @InvictaHistory @EpicHistoryTV @HistoriaCivilis @StefanMilo and run youtube-agent/skills/yt-viral/swipe.py --min 3.0. Suggest one angle per new ancient-history outlier.
5. From validated_ideas.json, package the next unproduced topic: title (<60 chars), thumbnail text, 15 tags, 2-line description opening.

Write weekly-reports/YYYY-MM-DD.md: the ONE action for this week first, then per-video fixes, rhythm, views, outliers, next topic. Under one page, simple English.
