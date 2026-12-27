"""Publish the next reel in queue.json to Instagram. Standard library only.
  python post.py            publish the next reel
  python post.py --check    validate everything, publish nothing
Needs: IG_TOKEN (secret), MEDIA_BASE_URL (public address where /reels is served)."""
import json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

BASE = os.environ.get("MEDIA_BASE_URL", "").rstrip("/")
TOKEN = os.environ.get("IG_TOKEN", "").strip()
# Tokens from Instagram Login start with IG. Tokens from Facebook or Unified Login start with EA and use Facebook's address.
VIA_FACEBOOK = TOKEN.startswith("EA")
API = os.environ.get("IG_API") or f"https://graph.{'facebook' if VIA_FACEBOOK else 'instagram'}.com/v26.0"
POLL = float(os.environ.get("POLL_SECONDS", "30"))
ROOT = Path(__file__).parent

def call(method, path, **params):
    data = urllib.parse.urlencode(params)
    url = f"{API}/{path}"
    if method == "GET" and data:
        url += "?" + data
    req = urllib.request.Request(url, data=data.encode() if method == "POST" else None, method=method,
                                 headers={"Authorization": f"Bearer {TOKEN}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"Instagram refused {method} {path.split('?')[0]}: {e.read().decode(errors='replace')[:600]}")

def problems(item):
    out, cap = [], item.get("caption", "")
    if len(re.findall(r"#\w+", cap)) > 5: out.append("more than 5 hashtags")
    if len(cap) > 2200: out.append("caption over 2,200 characters")
    if len(re.findall(r"(?<!\w)@[\w.]+", cap)) > 2: out.append("more than 2 mentions, which looks like spam")
    f = ROOT / item["file"]
    if not f.exists(): out.append("video file missing")
    elif f.stat().st_size > 95e6: out.append("video over 95 MB (GitHub's limit is 100)")
    return out

def quiet(method, path, **params):
    """Like call(), but gives {} when the token is not allowed to ask."""
    try: return call(method, path, **params)
    except SystemExit: return {}

def account():
    """The Instagram account this token can post to, whichever login made the token."""
    global TOKEN
    if not VIA_FACEBOOK: return call("GET", "me", fields="user_id,username")
    if os.environ.get("IG_USER_ID"):
        me = call("GET", os.environ["IG_USER_ID"].strip(), fields="id,username")
        return {"user_id": me["id"], "username": me["username"]}
    ig = "instagram_business_account{id,username}"
    found = quiet("GET", "me", fields=ig).get("instagram_business_account")      # a Page token
    pages = [] if found else quiet("GET", "me/accounts", fields=f"name,access_token,{ig}").get("data", [])   # a user token
    linked = [p for p in pages if p.get("instagram_business_account")]
    if len(linked) > 1: sys.exit("This token reaches several Instagram accounts. Save the right one's ID as the secret IG_USER_ID.")
    if linked: found, TOKEN = linked[0]["instagram_business_account"], linked[0].get("access_token", TOKEN)
    if not found: sys.exit("No Instagram account found for this token. Link the Instagram account to the Facebook Page, then make the token again.")
    return {"user_id": found["id"], "username": found["username"]}

def describe_token():
    """Say how long a Facebook token lasts and which needed permissions it lacks. Never prints the token."""
    if not VIA_FACEBOOK: return
    d = quiet("GET", "debug_token", input_token=TOKEN).get("data", {})
    if not d: return print("Could not read the token's details.")
    end = d.get("expires_at", 0)
    print("Token type:", d.get("type"), "| expires:", f"in {(end - time.time()) / 86400:.1f} days" if end else "no expiry date")
    data_end = d.get("data_access_expires_at", 0)
    if data_end: print(f"Data access ends in {(data_end - time.time()) / 86400:.0f} days")
    need = {"instagram_basic", "instagram_content_publish", "instagram_manage_comments", "pages_show_list", "pages_read_engagement"}
    print("Missing permissions:", ", ".join(sorted(need - set(d.get("scopes", [])))) or "none")

def first_comment(media_id, text):
    """The reel is already live and logged here, so a refused comment must never fail the run."""
    if not text: return
    try:
        old = call("GET", f"{media_id}/comments", fields="text").get("data", [])
        if any((c.get("text") or "").strip() == text.strip() for c in old): return print("First comment is already there.")
        call("POST", f"{media_id}/comments", message=text)
        print("Added the first comment. Pin it in the Instagram app: hold the comment > Pin.")
    except (SystemExit, Exception) as e:
        print(f"::warning::The reel is live, but the first comment was not added. Paste it by hand: {text} ({e})")

def main():
    queue = json.loads((ROOT / "queue.json").read_text("utf8"))
    log = ROOT / "posted.json"
    posted = json.loads(log.read_text("utf8"))
    bad = {i["id"]: problems(i) for i in queue if problems(i)}
    if len({i["id"] for i in queue}) != len(queue): sys.exit("Two queue items share an id.")
    done = {p["id"] for p in posted}
    todo = [i for i in queue if i["id"] not in done and not i.get("paused")]
    print(f"{len(done)} posted, {len(todo)} waiting")
    if "--check" in sys.argv:
        for i in todo: print(" next:" if i is todo[0] else "      ", i["id"])
        if TOKEN:
            describe_token()
            print(f"The token works and posts to @{account()['username']}")
            url = f"{BASE}/{urllib.parse.quote(todo[0]['file'])}" if BASE and todo else ""
            if url:
                try:
                    with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=60) as r:
                        print("Next video link:", r.status, r.headers.get("Content-Type"), r.headers.get("Content-Length"), "bytes")
                except urllib.error.URLError as e: print(f"::error::Instagram cannot reach {url}: {e}")
        else: print("IG_TOKEN is not set yet.")
        sys.exit("\n".join(f"{k}: {', '.join(v)}" for k, v in bad.items()) or 0)
    if not todo: return print("Queue is empty. Add reels to queue.json.")
    item = todo[0]
    if item["id"] in bad: sys.exit(f"{item['id']}: {', '.join(bad[item['id']])}")
    if not TOKEN or not BASE: sys.exit("IG_TOKEN or MEDIA_BASE_URL is not set.")

    url = f"{BASE}/{urllib.parse.quote(item['file'])}"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=60) as r:
            if not r.headers.get("Content-Type", "").startswith("video/"): sys.exit(f"{url} is not served as a video.")
    except urllib.error.URLError as e:
        sys.exit(f"Instagram would not be able to reach {url}: {e}")

    me = account()
    # If a run published but failed to save its log, do not publish the same reel twice.
    recent = call("GET", f"{me['user_id']}/media", fields="id,caption", limit=25).get("data", [])
    match = next((m for m in recent if (m.get("caption") or "").strip() == item["caption"].strip()), None)
    if match:
        media_id = match["id"]; print("Already on Instagram, logging it:", item["id"])
    else:
        args = dict(media_type="REELS", video_url=url, caption=item["caption"], share_to_feed="true",
                    thumb_offset=item.get("cover_ms", 0), is_ai_generated=str(item.get("ai_label", True)).lower())
        if item.get("audio_name"): args["audio_name"] = item["audio_name"]
        box = call("POST", f"{me['user_id']}/media", **args)["id"]
        for _ in range(20):
            s = call("GET", box, fields="status_code,status")
            if s["status_code"] == "FINISHED": break
            if s["status_code"] in ("ERROR", "EXPIRED"): sys.exit(f"Instagram could not process the video: {s}")
            time.sleep(POLL)
        else: sys.exit("Instagram is still processing the video. The next run will try again.")
        media_id = call("POST", f"{me['user_id']}/media_publish", creation_id=box)["id"]
        print(f"Published {item['id']} to @{me['username']}")
    posted.append({"id": item["id"], "media_id": media_id, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
    log.write_text(json.dumps(posted, indent=1), "utf8")
    first_comment(media_id, item.get("comment", ""))

if __name__ == "__main__":
    main()
