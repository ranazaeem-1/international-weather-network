"""Grab a window from a YouTube live stream DVR (e.g. USGS volcano cams) by fragment sequence number. Added 6 Nov 2026 (Kilauea ep 56).
usage: dvr.py <video_id> <out.mp4> <start_utc 'YYYY-mm-ddTHH:MM'> <seconds> [itag_video=136]"""
import sys, json, subprocess, urllib.request, datetime, os, concurrent.futures as cf
vid, out, start, secs = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
itag = sys.argv[5] if len(sys.argv) > 5 else "136"
info = json.loads(subprocess.run(["yt-dlp", "--live-from-start", "-j", f"https://www.youtube.com/watch?v={vid}"],
                                 capture_output=True, text=True, encoding="utf8").stdout)
fm = {f["format_id"]: f for f in info["formats"]}
H = {"User-Agent": "Mozilla/5.0"}

def get(url):
    for _ in range(4):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=30)
            return r.headers, r.read()
        except Exception as e:
            err = e
    raise err

h, _ = get(fm[itag]["url"])
head = int(h["X-Head-Seqnum"]); wall = int(h["X-Walltime-Ms"]) / 1000
t0 = datetime.datetime.strptime(start, "%Y-%m-%dT%H:%M").replace(tzinfo=datetime.timezone.utc).timestamp()
D = float(fm[itag].get('target_duration') or 2)
sq0 = head - int((wall - t0) / D)
n = int(secs / D) + 1
print("head", head, "wall", wall, "sq0", sq0, "n", n, file=sys.stderr)
tmp = out + ".parts"; os.makedirs(tmp, exist_ok=True)
for kind, it in (("v", itag), ("a", "140")):
    def dl(i):
        _, b = get(fm[it]["url"] + f"&sq={sq0 + i}")
        return i, b
    with cf.ThreadPoolExecutor(8) as ex:
        parts = dict(ex.map(dl, range(n)))
    with open(f"{tmp}/{kind}.mp4", "wb") as fh:
        for i in range(n):
            fh.write(parts[i])
    if kind == "v":
        _, b0 = get(fm[it]["url"] + f"&sq={sq0}")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{tmp}/v.mp4", "-i", f"{tmp}/a.mp4", "-c", "copy", out], check=True)
print("ok", out)
