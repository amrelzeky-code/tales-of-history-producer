#!/usr/bin/env python3
"""Tales of History - channel manager (YouTube Data API v3).

Commands
  auth                         one-time Google sign-in in your browser; saves .secrets/token.json
  status                       channel + every video: category, tags, captions, privacy
  playlists                    create the 5 pillar playlists if missing (idempotent)
  publish  <package.json>      upload long video + thumbnail + captions + playlist + Shorts
  fix      <package.json>      update an EXISTING video (package must contain "video_id")
  comment  <video_id> <text>   post a top-level comment (pin it in Studio; the API cannot pin)
  schedule-next                print the next free episode slot (every 2 days, 17:00 Cairo) as UTC
  reschedule <video_id> <utc>  move a private scheduled video to a new publish time

Safety: every upload goes up PRIVATE with a scheduled publish time (publishAt), so you
can watch it in Studio before it goes live. Nothing is made public immediately unless
the package says "privacy": "public" and "publish_at" is empty.
"""
import datetime as dt
import json
import os
import sys
import time
from pathlib import Path
from zoneinfo import ZoneInfo

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

ROOT = Path(__file__).resolve().parent.parent          # tales-of-history/
SECRETS = ROOT / ".secrets"
CLIENT = SECRETS / "client_secret.json"
TOKEN = SECRETS / "token.json"
LOG = ROOT / "channel_manager" / "upload_log.jsonl"
SCOPES = ["https://www.googleapis.com/auth/youtube.force-ssl",
          "https://www.googleapis.com/auth/youtube.upload"]
EDUCATION = "27"
PILLARS = {
    "Rise of the Pharaohs": "Egypt from the first kings to the pyramids, one episode at a time. Hand-built animations, sourced scripts.",
    "Rulers & Rivals": "One ruler, a contested reputation, and the sources that disagree.",
    "Lost Kingdoms": "Forgotten states of the ancient world: Mitanni, Kush, Elam, Aksum and more.",
    "Evidence That Survived": "One artifact or document tells the whole story.",
    "Collapses & Turning Points": "One date, one break in history.",
}
try:
    CAIRO = ZoneInfo("Africa/Cairo")
except Exception:                      # no tzdata on this PC: Egypt winter time (UTC+2)
    CAIRO = dt.timezone(dt.timedelta(hours=2), "Cairo")


# ---------------------------------------------------------------- auth
def creds():
    c = None
    if TOKEN.exists():
        c = Credentials.from_authorized_user_file(str(TOKEN), SCOPES)
    if c and c.valid:
        return c
    if c and c.expired and c.refresh_token:
        c.refresh(Request())
    else:
        if not CLIENT.exists():
            sys.exit(f"Missing {CLIENT}. See channel_manager/SETUP.md step 1.")
        flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT), SCOPES)
        c = flow.run_local_server(port=0, prompt="consent")
    SECRETS.mkdir(exist_ok=True)
    TOKEN.write_text(c.to_json(), encoding="utf-8")
    return c


def yt():
    return build("youtube", "v3", credentials=creds(), cache_discovery=False)


def log(event, **kw):
    kw.update(event=event, at=dt.datetime.now(dt.timezone.utc).isoformat())
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(kw, ensure_ascii=False) + "\n")


# ---------------------------------------------------------------- helpers
def next_slot(weekday=3, hour=17, after=None):
    """Next Thursday (weekday=3) 17:00 Cairo, at least 2 h from now. Returns RFC3339 UTC."""
    now = after or dt.datetime.now(CAIRO)
    d = now.replace(hour=hour, minute=0, second=0, microsecond=0)
    d += dt.timedelta(days=(weekday - d.weekday()) % 7)
    if d - now < dt.timedelta(hours=2):
        d += dt.timedelta(days=7)
    return d.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


CADENCE_DAYS = 2                    # a new long episode every 2 days at 17:00 Cairo
SHORT_OFFSETS_H = (19, 27, 43)      # Shorts: next day 12:00 + 20:00, day after 12:00 (before the next episode)


def free_slot():
    """Next free episode slot: CADENCE_DAYS after the last scheduled episode in
    channel_state.json, or the next 17:00 Cairo (at least 2 h away) if none is ahead."""
    now = dt.datetime.now(dt.timezone.utc)
    ahead = []
    st = ROOT / "channel_state.json"
    if st.exists():
        for e in json.loads(st.read_text(encoding="utf-8")).get("episodes", []):
            if e.get("publish_at"):
                t = dt.datetime.strptime(e["publish_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
                if t > now:
                    ahead.append(t)
    if ahead:
        d = max(ahead) + dt.timedelta(days=CADENCE_DAYS)
    else:
        loc = dt.datetime.now(CAIRO)
        d = loc.replace(hour=17, minute=0, second=0, microsecond=0)
        if d - loc < dt.timedelta(hours=2):
            d += dt.timedelta(days=1)
    return d.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def short_times(publish_at, n):
    base = dt.datetime.strptime(publish_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    hrs = SHORT_OFFSETS_H[n - 1] if n <= len(SHORT_OFFSETS_H) else 24 * n
    return (base + dt.timedelta(hours=hrs)).strftime("%Y-%m-%dT%H:%M:%SZ")


def reschedule(y, vid, publish_at):
    y.videos().update(part="status", body={"id": vid, "status": status_block("private", publish_at)}).execute()
    print(f"  {vid} rescheduled to {publish_at}")
    log("reschedule", video_id=vid, publish_at=publish_at)


def status_block(privacy, publish_at):
    if publish_at:
        return {"privacyStatus": "private", "publishAt": publish_at,
                "selfDeclaredMadeForKids": False, "embeddable": True}
    return {"privacyStatus": privacy or "private", "selfDeclaredMadeForKids": False, "embeddable": True}


def check_meta(title, description, tags):
    problems = []
    if len(title) > 100:
        problems.append(f"title is {len(title)} chars (YouTube max 100)")
    if len(description.encode("utf-8")) > 5000:
        problems.append("description over 5000 bytes")
    if any(c in description for c in "<>"):
        problems.append("description contains < or > (YouTube rejects them)")
    if sum(len(t) + (2 if " " in t else 0) + 1 for t in tags) > 500:
        problems.append("tags over 500 characters total")
    if problems:
        sys.exit("Package problems:\n - " + "\n - ".join(problems))


def resumable_upload(req, label):
    resp = None
    while resp is None:
        for attempt in range(6):
            try:
                st, resp = req.next_chunk()
                if st:
                    print(f"  {label}: {int(st.progress() * 100)}%", flush=True)
                break
            except HttpError as e:
                if e.resp.status in (500, 502, 503, 504) and attempt < 5:
                    time.sleep(2 ** attempt)
                    continue
                raise
    return resp


def upload_video(y, path, title, description, tags, privacy, publish_at, lang="en"):
    check_meta(title, description, tags)
    body = {"snippet": {"title": title, "description": description, "tags": tags,
                        "categoryId": EDUCATION, "defaultLanguage": lang, "defaultAudioLanguage": lang},
            "status": status_block(privacy, publish_at)}
    media = MediaFileUpload(str(path), chunksize=16 * 1024 * 1024, resumable=True)
    req = y.videos().insert(part="snippet,status", body=body, media_body=media, notifySubscribers=True)
    resp = resumable_upload(req, Path(path).name)
    vid = resp["id"]
    print(f"  uploaded {Path(path).name} -> https://youtu.be/{vid}")
    log("upload", video_id=vid, file=str(path), title=title, publish_at=publish_at)
    return vid


def set_thumbnail(y, vid, path):
    try:
        y.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(path))).execute()
        print(f"  thumbnail set ({Path(path).name})")
    except HttpError as e:
        print(f"  ! thumbnail failed: {e}. Custom thumbnails need a phone-verified channel "
              f"(youtube.com/verify).")


def set_captions(y, vid, srt, lang="en", name="English"):
    existing = y.captions().list(part="snippet", videoId=vid).execute().get("items", [])
    for c in existing:
        s = c["snippet"]
        if s.get("language") == lang and s.get("trackKind") != "asr":
            y.captions().update(part="snippet", body={"id": c["id"], "snippet": {"isDraft": False}},
                                media_body=MediaFileUpload(str(srt))).execute()
            print("  captions replaced")
            return
    y.captions().insert(part="snippet",
                        body={"snippet": {"videoId": vid, "language": lang, "name": name, "isDraft": False}},
                        media_body=MediaFileUpload(str(srt))).execute()
    print("  captions uploaded")


def playlist_ids(y):
    out, tok = {}, None
    while True:
        r = y.playlists().list(part="snippet", mine=True, maxResults=50, pageToken=tok).execute()
        for p in r.get("items", []):
            out[p["snippet"]["title"]] = p["id"]
        tok = r.get("nextPageToken")
        if not tok:
            return out


def logged_playlists():
    """Playlists this tool created (YouTube's list can lag a few seconds behind)."""
    out = {}
    if LOG.exists():
        for line in LOG.read_text(encoding="utf-8").splitlines():
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if e.get("event") == "playlist_create":
                out.setdefault(e["name"], e["playlist_id"])   # keep the first one made
            elif e.get("event") == "playlist_delete":
                if out.get(e["name"]) == e["playlist_id"]:
                    out.pop(e["name"])
    return out


def ensure_playlists(y):
    have = playlist_ids(y)
    for name, pid in logged_playlists().items():
        have.setdefault(name, pid)
    for name, desc in PILLARS.items():
        if name not in have:
            p = y.playlists().insert(part="snippet,status", body={
                "snippet": {"title": name, "description": desc, "defaultLanguage": "en"},
                "status": {"privacyStatus": "public"}}).execute()
            have[name] = p["id"]
            print(f"  created playlist: {name}")
            log("playlist_create", name=name, playlist_id=p["id"])
        else:
            print(f"  playlist exists: {name}")
    return have


def add_to_playlist(y, vid, name):
    have = playlist_ids(y)
    if name not in have:
        have = ensure_playlists(y)
    pid = have[name]
    items = y.playlistItems().list(part="snippet", playlistId=pid, maxResults=50).execute().get("items", [])
    if any(i["snippet"]["resourceId"]["videoId"] == vid for i in items):
        return
    y.playlistItems().insert(part="snippet", body={"snippet": {
        "playlistId": pid, "resourceId": {"kind": "youtube#video", "videoId": vid}}}).execute()
    print(f"  added to playlist '{name}'")


def already_commented(vid):
    if LOG.exists():
        for line in LOG.read_text(encoding="utf-8").splitlines():
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if e.get("event") == "comment" and e.get("video_id") == vid:
                return True
    return False


def post_comment(y, vid, text, force=False):
    if not force and already_commented(vid):
        print(f"  comment already posted on {vid}; skipped")
        return
    st = y.videos().list(part="status", id=vid).execute()["items"][0]["status"]["privacyStatus"]
    if st != "public":
        print(f"  {vid} is {st}; comment will be posted after it goes live")
        return
    r = y.commentThreads().insert(part="snippet", body={"snippet": {
        "videoId": vid, "topLevelComment": {"snippet": {"textOriginal": text}}}}).execute()
    print(f"  comment posted (pin it in Studio > Comments): {r['id']}")
    log("comment", video_id=vid, comment_id=r["id"])


# ---------------------------------------------------------------- commands
def cmd_status():
    y = yt()
    ch = y.channels().list(part="snippet,statistics,contentDetails,status", mine=True).execute()["items"][0]
    print(f"Channel: {ch['snippet']['title']}  subs={ch['statistics'].get('subscriberCount')}  "
          f"videos={ch['statistics'].get('videoCount')}  views={ch['statistics'].get('viewCount')}")
    uploads = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    ids, tok = [], None
    while True:
        r = y.playlistItems().list(part="contentDetails", playlistId=uploads, maxResults=50, pageToken=tok).execute()
        ids += [i["contentDetails"]["videoId"] for i in r.get("items", [])]
        tok = r.get("nextPageToken")
        if not tok:
            break
    for i in range(0, len(ids), 50):
        for v in y.videos().list(part="snippet,status,statistics,contentDetails", id=",".join(ids[i:i + 50])).execute()["items"]:
            s = v["snippet"]
            caps = y.captions().list(part="snippet", videoId=v["id"]).execute().get("items", [])
            manual = [c for c in caps if c["snippet"].get("trackKind") != "asr"]
            flags = []
            if s.get("categoryId") != EDUCATION: flags.append("category!=Education")
            if not s.get("tags"): flags.append("no tags")
            if len(s["title"]) > 60: flags.append(f"title {len(s['title'])}ch")
            if "#" not in s.get("description", ""): flags.append("no hashtags")
            if not manual: flags.append("auto captions only")
            print(f"- {v['id']}  [{v['status']['privacyStatus']}{' @'+v['status']['publishAt'] if v['status'].get('publishAt') else ''}]"
                  f"  {v['statistics'].get('viewCount', 0)} views  {s['title']}")
            print(f"    {'; '.join(flags) or 'OK'}")


def load_pkg(path):
    p = Path(path).resolve()
    pkg = json.loads(p.read_text(encoding="utf-8"))
    base = p.parent
    def rp(x):
        return (base / x).resolve() if x and not Path(x).is_absolute() else (Path(x) if x else None)
    return pkg, rp


def cmd_publish(path):
    pkg, rp = load_pkg(path)
    y = yt()
    publish_at = pkg.get("publish_at")
    if publish_at == "next":
        publish_at = free_slot()
        pkg["publish_at"] = publish_at
        Path(path).write_text(json.dumps(pkg, ensure_ascii=False, indent=2), encoding="utf-8")
    long = pkg["long"]
    print(f"Publishing '{long['title']}' scheduled for {publish_at or pkg.get('privacy','private')}")
    vid = pkg.get("video_id") or upload_video(y, rp(long["file"]), long["title"], long["description"],
                                              long["tags"], pkg.get("privacy"), publish_at)
    pkg["video_id"] = vid
    Path(path).write_text(json.dumps(pkg, indent=2, ensure_ascii=False), encoding="utf-8")  # resume-safe
    if long.get("thumbnail") and rp(long["thumbnail"]).exists():
        set_thumbnail(y, vid, rp(long["thumbnail"]))
    if long.get("captions"):
        set_captions(y, vid, rp(long["captions"]))
    if long.get("playlist"):
        add_to_playlist(y, vid, long["playlist"])
    if long.get("pinned_comment") and not publish_at:
        post_comment(y, vid, long["pinned_comment"])
    elif long.get("pinned_comment"):
        print("  (pinned comment will be posted after the video goes live: run `comment` then)")

    # Shorts: one per day after the long video, same 17:00 Cairo slot
    base = dt.datetime.strptime(publish_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc) if publish_at else None
    for n, s in enumerate(pkg.get("shorts", []), 1):
        if s.get("video_id"):
            continue
        sat = short_times(publish_at, n) if base else None
        desc = s["description"].replace("{LONG_URL}", f"https://youtu.be/{vid}")
        s["video_id"] = upload_video(y, rp(s["file"]), s["title"], desc, s.get("tags", long["tags"][:8]),
                                     pkg.get("privacy"), sat)
        Path(path).write_text(json.dumps(pkg, indent=2, ensure_ascii=False), encoding="utf-8")
    print("Done. Review in Studio: https://studio.youtube.com/video/" + vid + "/edit")


def cmd_fix(path):
    pkg, rp = load_pkg(path)
    y = yt()
    vid = pkg["video_id"]
    cur = y.videos().list(part="snippet", id=vid).execute()["items"][0]["snippet"]
    long = pkg["long"]
    snip = {"title": long.get("title", cur["title"]),
            "description": long.get("description", cur.get("description", "")),
            "tags": long.get("tags", cur.get("tags", [])),
            "categoryId": EDUCATION,
            "defaultLanguage": "en", "defaultAudioLanguage": "en"}
    check_meta(snip["title"], snip["description"], snip["tags"])
    y.videos().update(part="snippet", body={"id": vid, "snippet": snip}).execute()
    print(f"  updated title/description/tags/category for {vid}")
    log("fix", video_id=vid, title=snip["title"])
    if long.get("thumbnail") and rp(long["thumbnail"]).exists():
        set_thumbnail(y, vid, rp(long["thumbnail"]))
    if long.get("captions") and rp(long["captions"]).exists():
        set_captions(y, vid, rp(long["captions"]))
    if long.get("playlist"):
        add_to_playlist(y, vid, long["playlist"])
    if long.get("pinned_comment"):
        post_comment(y, vid, long["pinned_comment"])


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    c, a = sys.argv[1], sys.argv[2:]
    if c == "auth": creds(); print("Signed in. Token saved to", TOKEN)
    elif c == "status": cmd_status()
    elif c == "playlists": ensure_playlists(yt())
    elif c == "publish": cmd_publish(a[0])
    elif c == "fix": cmd_fix(a[0])
    elif c == "comment": post_comment(yt(), a[0], a[1])
    elif c == "schedule-next": print(free_slot())
    elif c == "reschedule": reschedule(yt(), a[0], a[1])
    else: sys.exit(__doc__)


if __name__ == "__main__":
    main()
