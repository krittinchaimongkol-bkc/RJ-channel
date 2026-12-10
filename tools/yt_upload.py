#!/usr/bin/env python3
"""Upload and schedule one day's เรื่องจริงบ้านเรา Shorts directly through the YouTube Data API v3.

Reads the same uploads/<date>/manifest.json the pipeline already writes, so it can replace the
Chrome-based upload task. Each manifest item:
  file, title, description, publish_at ("YYYY-MM-DD HH:MM" Bangkok), tags [..],
  made_for_kids (false), altered_content (false)
  optional: category ("news" | "education" | "people"), comment (question posted as a channel comment)

Usage
  python yt_upload.py check  <package_dir>          validate manifest + files, print the plan (no network)
  python yt_upload.py auth   <client_secret.json>   one-time: sign in as the channel owner, saves token.json
  python yt_upload.py upload <package_dir> [--token token.json] [--dry-run]

One-time setup (done by the channel owner, not by Claude):
  1. console.cloud.google.com, new project, enable "YouTube Data API v3".
  2. OAuth consent screen: External, add the channel's Google account as a test user.
  3. Credentials, OAuth client ID, type "Desktop app", download as client_secret.json.
  4. pip install google-api-python-client google-auth-oauthlib
  5. python yt_upload.py auth client_secret.json   (browser opens, choose the account that owns the channel)
Keep client_secret.json and token.json private; never commit them.
"""
import datetime as dt, json, os, sys, time

SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.force-ssl"]
BKK = dt.timezone(dt.timedelta(hours=7))
CATEGORY = {"news": "25", "education": "27", "people": "22"}
CHANNEL_ID = "UCwuAorbXSsjWHMyyUH_VzDQ"


def load(pkg):
    m = json.load(open(os.path.join(pkg, "manifest.json"), encoding="utf-8"))
    problems, now = [], dt.datetime.now(BKK)
    taken = set()
    for v in m:
        f = os.path.join(pkg, v.get("file", ""))
        if not os.path.isfile(f): problems.append(f"missing file {v.get('file')}")
        t = v.get("title", "")
        if not t or len(t) > 100: problems.append(f"title empty or >100 chars: {t[:40]}")
        if len(v.get("description", "").encode("utf-8")) > 5000: problems.append(f"description >5000 bytes: {t[:40]}")
        if any(c in v.get("description", "") + t for c in "<>"): problems.append(f"'<' or '>' not allowed: {t[:40]}")
        tags = v.get("tags") or []
        if not tags or len(",".join(tags)) > 500: problems.append(f"tags missing or >500 chars: {t[:40]}")
        try:
            when = dt.datetime.strptime(v["publish_at"], "%Y-%m-%d %H:%M").replace(tzinfo=BKK)
        except Exception:
            problems.append(f"bad publish_at: {v.get('publish_at')}"); continue
        if when <= now + dt.timedelta(minutes=15):
            nxt = now + dt.timedelta(minutes=30)
            when = nxt.replace(minute=(nxt.minute // 15) * 15, second=0, microsecond=0)
            v["_moved"] = True
        while when in taken: when += dt.timedelta(minutes=15)  # never stack two videos on one slot
        taken.add(when); v["_when"] = when
    return m, problems


def category_id(c):
    """Accept a YouTube category number (25, "27") or a name ("news", "education")."""
    s = str(c).strip().lower()
    return s if s.isdigit() else CATEGORY.get(s, "25")


def body(v):
    return {
        "snippet": {"title": v["title"], "description": v["description"], "tags": v["tags"],
                    "categoryId": category_id(v.get("category", "news")),
                    "defaultLanguage": "th", "defaultAudioLanguage": "th"},
        "status": {"privacyStatus": "private",  # becomes public at publishAt
                   "publishAt": v["_when"].astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                   "selfDeclaredMadeForKids": bool(v.get("made_for_kids", False)),
                   "containsSyntheticMedia": bool(v.get("altered_content", False)),
                   "embeddable": True, "license": "youtube"},
    }


def service(token):
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    creds = Credentials.from_authorized_user_file(token, SCOPES)
    if not creds.valid:
        creds.refresh(Request()); open(token, "w").write(creds.to_json())
    return build("youtube", "v3", credentials=creds)


def existing_titles(yt):
    ch = yt.channels().list(part="contentDetails", mine=True).execute()["items"][0]
    if ch.get("id") and ch["id"] != CHANNEL_ID:
        sys.exit(f"signed in to channel {ch['id']}, expected {CHANNEL_ID}; re-run auth with the right account")
    up = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    titles, tok = set(), None
    while True:
        r = yt.playlistItems().list(part="snippet", playlistId=up, maxResults=50, pageToken=tok).execute()
        titles |= {i["snippet"]["title"] for i in r["items"]}
        tok = r.get("nextPageToken")
        if not tok: return titles


def upload(yt, pkg, v):
    from googleapiclient.http import MediaFileUpload
    media = MediaFileUpload(os.path.join(pkg, v["file"]), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True)
    req = yt.videos().insert(part="snippet,status", body=body(v), media_body=media, notifySubscribers=True)
    resp, tries = None, 0
    while resp is None:
        try:
            status, resp = req.next_chunk()
            if status: print(f"    {int(status.progress() * 100)}%", flush=True)
        except Exception as e:  # retry transient errors (5xx, broken connection)
            tries += 1
            if tries > 5: raise
            print(f"    retry {tries}: {e}"); time.sleep(2 ** tries)
    return resp["id"]


def main():
    if len(sys.argv) < 3: sys.exit(__doc__)
    cmd, arg = sys.argv[1], sys.argv[2]
    if cmd == "auth":
        from google_auth_oauthlib.flow import InstalledAppFlow
        creds = InstalledAppFlow.from_client_secrets_file(arg, SCOPES).run_local_server(port=0)
        open("token.json", "w").write(creds.to_json()); print("saved token.json"); return
    m, problems = load(arg)
    for v in m:
        if "_when" in v:
            moved = "  (moved: original time already passed)" if v.get("_moved") else ""
            print(f"{v['_when']:%a %d %b %H:%M} BKK  {v['title']}{moved}\n    tags: {', '.join(v['tags'])}")
    if problems: sys.exit("PROBLEMS:\n  " + "\n  ".join(problems))
    if cmd == "check" or "--dry-run" in sys.argv:
        print(f"ok: {len(m)} videos ready"); return
    token = sys.argv[sys.argv.index("--token") + 1] if "--token" in sys.argv else "token.json"
    yt = service(token); have = existing_titles(yt)
    for v in m:
        if v["title"] in have: print(f"skip (already on channel): {v['title']}"); continue
        print(f"uploading {v['file']} ...", flush=True)
        vid = upload(yt, arg, v)
        print(f"  scheduled {v['_when']:%d %b %H:%M} BKK  https://youtube.com/shorts/{vid}")
        if v.get("comment"):
            try:
                yt.commentThreads().insert(part="snippet", body={"snippet": {"videoId": vid,
                    "topLevelComment": {"snippet": {"textOriginal": v["comment"]}}}}).execute()
                print("  comment posted (pin it in Studio; the API can't pin)")
            except Exception as e:  # e.g. comments refused while the video is still private
                print(f"  comment NOT posted ({str(e)[:120]}); post and pin it after the video goes live")


if __name__ == "__main__":
    main()
