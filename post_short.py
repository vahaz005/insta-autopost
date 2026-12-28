"""Publish the next Shorts in shorts.json to YouTube. Standard library only.
  python post_short.py            publish the next Short (COUNT=2 publishes two)
  python post_short.py --check    validate everything, publish nothing
Needs the secrets YT_CLIENT_ID, YT_CLIENT_SECRET and YT_REFRESH_TOKEN (scope: youtube.force-ssl)."""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).parent
API = os.environ.get("YT_API", "https://www.googleapis.com")
AUTH = os.environ.get("YT_AUTH", "https://oauth2.googleapis.com/token")
KEYS = ["YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"]
MAX_PER_RUN = 5
TOKEN = ""

def send(method, url, data=None, headers=None, timeout=60):
    req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.headers, r.read()
    except urllib.error.HTTPError as e:
        sys.exit(f"YouTube refused {method} {urllib.parse.urlsplit(url).path}: {e.code} {e.read().decode(errors='replace')[:600]}")

def call(method, path, body=None, **params):
    head = {"Authorization": f"Bearer {TOKEN}"}
    if body is not None: head["Content-Type"] = "application/json; charset=UTF-8"
    data = json.dumps(body).encode() if body is not None else None
    return json.loads(send(method, f"{API}/youtube/v3/{path}?{urllib.parse.urlencode(params)}", data, head)[1])

def login():
    global TOKEN
    form = dict(zip(["client_id", "client_secret", "refresh_token"], (os.environ[k].strip() for k in KEYS)), grant_type="refresh_token")
    TOKEN = json.loads(send("POST", AUTH, urllib.parse.urlencode(form).encode())[1])["access_token"]

def channel():
    found = call("GET", "channels", part="snippet,contentDetails", mine="true").get("items", [])
    if not found: sys.exit("This Google account has no YouTube channel. Authorise again and pick the right channel.")
    return found[0]

def recent(ch):
    """Title -> video id for the last 50 uploads."""
    pl = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    if not ch.get("snippet") or not pl: return {}
    items = call("GET", "playlistItems", part="snippet", playlistId=pl, maxResults=50).get("items", [])
    return {i["snippet"]["title"].strip(): i["snippet"]["resourceId"]["videoId"] for i in items}

def problems(i):
    out, f = [], ROOT / i["file"]
    if not f.exists(): out.append("video file missing")
    if not 0 < len(i["title"]) <= 100: out.append("title must be 1-100 characters")
    if len(i["description"].encode()) > 5000: out.append("description over 5,000 bytes")
    if set("<>") & set(i["title"] + i["description"]): out.append("YouTube does not allow < or >")
    return out

def upload(i):
    video = (ROOT / i["file"]).read_bytes()
    body = {"snippet": {"title": i["title"], "description": i["description"], "tags": i.get("tags", []), "categoryId": "10"},
            "status": {"privacyStatus": i.get("privacy", "public"), "selfDeclaredMadeForKids": False,
                       "containsSyntheticMedia": i.get("ai_label", True)}}
    head = {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(len(video))}
    h, _ = send("POST", f"{API}/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status", json.dumps(body).encode(), head)
    return json.loads(send("PUT", h["Location"], video, {"Authorization": f"Bearer {TOKEN}", "Content-Type": "video/mp4"}, 600)[1])

def first_comment(vid, text):
    """The Short is already live and logged, so a refused comment must never fail the run."""
    if not text: return
    try:
        call("POST", "commentThreads", {"snippet": {"videoId": vid, "topLevelComment": {"snippet": {"textOriginal": text}}}}, part="snippet")
        print("Added the first comment. Pin it in YouTube.")
    except (SystemExit, Exception) as e:
        print(f"::warning::The Short is live, but the first comment was not added. Paste it by hand: {text} ({e})")

def main():
    queue = json.loads((ROOT / "shorts.json").read_text("utf8"))
    log = ROOT / "posted_shorts.json"
    posted = json.loads(log.read_text("utf8"))
    if len({i["id"] for i in queue}) != len(queue) or len({i["title"] for i in queue}) != len(queue):
        sys.exit("Two Shorts share an id or a title.")
    bad = {i["id"]: problems(i) for i in queue if problems(i)}
    done = {p["id"] for p in posted}
    todo = [i for i in queue if i["id"] not in done and not i.get("paused")]
    print(f"{len(done)} Shorts posted, {len(todo)} waiting")
    missing = [k for k in KEYS if not os.environ.get(k, "").strip()]
    if "--check" in sys.argv:
        for n, i in enumerate(todo): print(" next:" if n == 0 else "      ", i["id"], "|", i["title"])
        if bad: sys.exit("\n".join(f"{k}: {', '.join(v)}" for k, v in bad.items()))
        if missing: sys.exit(f"The queue is fine. Secrets not set yet: {', '.join(missing)}")
        login(); print("The login works and posts to the channel:", channel()["snippet"]["title"])
        return
    if missing: sys.exit(f"Secrets not set: {', '.join(missing)}")
    if not todo: return print("Queue is empty. Add Shorts to shorts.json.")
    try: count = int(os.environ.get("COUNT") or 1)
    except ValueError: sys.exit("COUNT must be a number.")
    if not 1 <= count <= MAX_PER_RUN: sys.exit(f"COUNT must be 1 to {MAX_PER_RUN}.")
    login(); ch = channel(); live = recent(ch)
    for i in todo[:count]:
        if i["id"] in bad: sys.exit(f"{i['id']}: {', '.join(bad[i['id']])}")
        vid = live.get(i["title"].strip())   # an earlier run may have uploaded it but failed to save its log
        fresh = not vid
        if vid: print("Already on YouTube, logging it:", i["id"])
        else:
            v = upload(i); vid = v["id"]
            print(f"Published {i['id']} to {ch['snippet']['title']}: https://youtube.com/shorts/{vid}")
            got = v.get("status", {}).get("privacyStatus")
            if got != i.get("privacy", "public"): print(f"::warning::YouTube set this Short to {got}. Change it in YouTube Studio.")
        posted.append({"id": i["id"], "video_id": vid, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
        log.write_text(json.dumps(posted, indent=1), "utf8")
        if fresh: first_comment(vid, i.get("comment", ""))

if __name__ == "__main__":
    main()
