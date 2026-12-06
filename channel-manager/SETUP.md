# Channel manager – one-time setup (about 15 minutes)

The manager uploads through the official YouTube Data API. Google needs **you** to create the access key and sign in. Claude cannot do these two steps for you.

## 1. Create the Google API key (OAuth client)
1. Open https://console.cloud.google.com/ and sign in with the Google account that owns the channel.
2. Top bar → project menu → **New project** → name it `tales-of-history-manager` → Create.
3. Menu → **APIs & Services → Library** → search **YouTube Data API v3** → **Enable**.
4. **APIs & Services → OAuth consent screen** (Google Auth Platform):
   - User type **External**, app name `Tales of History Manager`, your email as support + developer contact.
   - **Audience → Test users → Add users**: add the channel's Google account.
5. **Clients (Credentials) → Create client → OAuth client ID → Application type: Desktop app** → Create → **Download JSON**.
6. Save that file as:
   `C:\newlap\Injaz Tech\Remote Sensing\Claude Workspace\tales-of-history\.secrets\client_secret.json`
   (create the `.secrets` folder). Never share or upload this file.

## 2. Sign in once
```powershell
cd "C:\newlap\Injaz Tech\Remote Sensing\Claude Workspace\tales-of-history"
python channel_manager\ytm.py auth
```
A browser opens. Choose the **Tales of History** channel (brand account if asked), accept the warning "Google hasn't verified this app" (it is your own app) → Continue → Allow. The token is saved in `.secrets\token.json`.

Note: in "Testing" mode Google expires the token after 7 days. To avoid re-signing weekly, on the consent screen click **Publish app** (it stays your private app; you will still see the "unverified" warning once).

## 3. IMPORTANT – Google's "private lock" on new API projects
YouTube locks videos uploaded by a **new, unaudited** API project to **Private** (they can't be made public).
Fix it once: fill in the **YouTube API Services – Audit and Quota Extension form**
(https://support.google.com/youtube/contact/yt_api_form), saying: "Personal tool that uploads my own channel's videos (Tales of History). Single user, no other channels." Approval usually takes a few days to a few weeks.
Until it is approved, the manager still does everything else (fix Narmer, playlists, captions, tags, thumbnails), and for new uploads you can upload the file in Studio yourself and run `ytm.py fix` with its video ID to apply all the metadata.

## 4. Verify the channel (custom thumbnails)
https://www.youtube.com/verify – phone verification, needed for custom thumbnails.

## 5. Check
```powershell
python channel_manager\ytm.py status
```

## Things the API cannot do (do them in Studio, ~5 min)
- Rename channel to **Tales of History** (Customization → Basic info).
- End screens (Subscribe + Best for viewer) on each long video.
- Pin the question comment the manager posts.
