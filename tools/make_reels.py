"""Cut a finished video into vertical reels.
  python tools/make_reels.py song.mp4 cuts.json
cuts.json: [{"id":"song-01-hook","start":16.9,"end":24.7,"focus":0.5}]
A wide video is cropped to 9:16; focus is where to look, 0 = left edge, 1 = right edge. Needs ffmpeg."""
import json, subprocess, sys
from pathlib import Path
video, cuts = sys.argv[1], json.loads(Path(sys.argv[2]).read_text("utf8"))
out = Path(__file__).parent.parent / "reels"; out.mkdir(exist_ok=True)
for c in cuts:
    d = c["end"] - c["start"]
    vf = f"crop='min(iw,ih*9/16)':ih:(iw-ow)*{c.get('focus', 0.5)}:0,scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(c["start"]), "-t", str(d), "-i", video, "-vf", vf,
        "-af", f"afade=t=in:d=0.08,afade=t=out:st={d-0.5}:d=0.5,aresample=48000", "-c:v", "libx264", "-crf", "20",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out / f"{c['id']}.mp4")], check=True)
    print("made", c["id"])
