"""Compare the three registered CapCut drafts with their delivered timelines."""
import json
import re
import sys
from pathlib import Path


repo = Path(__file__).resolve().parents[2]
library = Path("C:/Users/hp/AppData/Local/CapCut/User Data/Projects/com.lveditor.draft")
rows = json.loads((library / "root_meta_info.json").read_bytes())["all_draft_store"]


def time_range(segment):
    time = segment["target_timerange"]
    return time["start"], time["start"] + time["duration"]


def verify(folder):
    source = Path(folder).resolve()
    name = source.name
    installed = library / name
    matches = [r for r in rows if r["draft_name"] == name]
    assert len(matches) == 1 and Path(matches[0]["draft_fold_path"]).samefile(installed)
    draft = json.loads((installed / "draft_content.json").read_bytes())
    original = json.loads((source / "draft_content.json").read_bytes())
    original["id"] = draft["id"]
    assert original == draft
    duration = draft["duration"]
    assert 600_000_000 <= duration == matches[0]["tm_duration"] <= 720_000_000
    assert Path(matches[0]["draft_cover"]).stat().st_size > 1000
    media = {item["id"]:item for key in ("videos","audios") for item in draft["materials"][key]}
    paths = {Path(item["path"]) for item in media.values()}
    assert all(p.is_file() and p.stat().st_size for p in paths)
    tracks = {t["name"]:t for t in draft["tracks"]}
    for track in tracks.values():
        last = 0
        for segment in sorted(track["segments"], key=time_range):
            start, end = time_range(segment)
            assert last <= start < end <= duration, (name, track["name"], last, start, end)
            last = end
    episode = next(parent for parent in source.parents if parent.parent.name == "episodes")
    delivery = next(parent for parent in source.parents if parent.name == "delivery")
    version = source.relative_to(delivery).parts[0]
    if re.fullmatch(r"v\d+", version):
        delivery = delivery / version
    srt = (delivery / "captions.srt").read_text(encoding="utf-8-sig")
    timestamps = re.findall(r"^(\d\d):(\d\d):(\d\d),(\d{3}) --> (\d\d):(\d\d):(\d\d),(\d{3})",srt,re.M)
    assert len(timestamps) > 60
    last_end = 0
    for line in timestamps:
        h,m,s,ms,h2,m2,s2,ms2 = map(int,line)
        start, end = (3600*h+60*m+s)*1000+ms, (3600*h2+60*m2+s2)*1000+ms2
        assert start+2 >= last_end and end > start and end <= duration/1000+50,(name,start,end,last_end)
        last_end = end
    print(f"{name} | {duration/1e6:.2f}s | {len(paths)} files | {len(timestamps)} cues | {len(tracks)} tracks")


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        verify(arg)
