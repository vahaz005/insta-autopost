"""Publish a story from stories.json to Instagram. Standard library only.
  python post_story.py            publish the story that has waited longest (COUNT=2 publishes two)
  python post_story.py --check    validate everything, publish nothing
STORY=yaad picks one story by its id. Stories vanish after 24 hours, so the list goes round and round.
Uses the same secrets as post.py."""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request
import post
from post import BASE, POLL, ROOT, call

LOG = ROOT / "posted_stories.json"
STAMP = "%Y-%m-%dT%H:%M:%SZ"

def reachable(item):
    url = f"{BASE}/{urllib.parse.quote(item['file'])}"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=60) as r:
            if not r.headers.get("Content-Type", "").startswith("video/"): sys.exit(f"{url} is not served as a video.")
    except urllib.error.URLError as e: sys.exit(f"Instagram would not be able to reach {url}: {e}")
    return url

def prepare(me, item):
    """Hand the video to Instagram. Nothing is public until media_publish is called."""
    args = dict(media_type="STORIES", video_url=reachable(item))
    if item.get("ai_label", True): args["is_ai_generated"] = "true"
    box = call("POST", f"{me['user_id']}/media", **args)["id"]
    for _ in range(20):
        s = call("GET", box, fields="status_code,status")
        if s["status_code"] == "FINISHED": return box
        if s["status_code"] in ("ERROR", "EXPIRED"): sys.exit(f"Instagram could not process the story: {s}")
        time.sleep(POLL)
    sys.exit("Instagram is still processing the story. Run it again later.")

def main():
    stories, log = json.loads((ROOT / "stories.json").read_text("utf8")), json.loads(LOG.read_text("utf8"))
    if len({s["id"] for s in stories}) != len(stories): sys.exit("Two stories share an id.")
    for s in stories:
        if not (ROOT / s["file"]).exists(): sys.exit(f"{s['id']}: video file missing")
    last = {p["id"]: p["at"] for p in log}          # the latest time each one went up
    day_ago = time.strftime(STAMP, time.gmtime(time.time() - 86400))
    ready = sorted((s for s in stories if not s.get("paused") and last.get(s["id"], "") < day_ago), key=lambda s: last.get(s["id"], ""))
    pick = os.environ.get("STORY", "").strip().lower()
    if pick:
        if pick not in {s["id"] for s in stories}: sys.exit(f"No story called {pick}. Choose from: {', '.join(s['id'] for s in stories)}")
        ready = [s for s in ready if s["id"] == pick]
    print("Ready:", ", ".join(s["id"] for s in ready) or "none (each story waits 24 hours before it goes up again)")
    if not post.TOKEN or not BASE: sys.exit("IG_TOKEN or MEDIA_BASE_URL is not set.")
    me = post.account(); print(f"The token works for @{me['username']}")
    if "--check" in sys.argv:
        if ready: prepare(me, ready[0]); print(f"Instagram accepted the story '{ready[0]['id']}'. Nothing was published.")
        return
    for item in ready[:max(1, min(5, int(os.environ.get("COUNT") or 1)))]:
        media_id = call("POST", f"{me['user_id']}/media_publish", creation_id=prepare(me, item))["id"]
        log.append({"id": item["id"], "media_id": media_id, "at": time.strftime(STAMP, time.gmtime())})
        LOG.write_text(json.dumps(log, indent=1) + "\n", "utf8")
        print(f"Story '{item['id']}' is live on @{me['username']}")

if __name__ == "__main__":
    main()
