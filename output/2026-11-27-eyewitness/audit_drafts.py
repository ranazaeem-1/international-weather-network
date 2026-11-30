"""Check the installed IWN timelines, field cuts and project-specific uploads."""
import json
import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
library = Path.home() / "AppData/Local/CapCut/User Data/Projects/com.lveditor.draft"
rows = json.loads((library / "root_meta_info.json").read_bytes())["all_draft_store"]
for episode in sorted((root / "episodes").glob("2026-11-27-iwn-*")):
    if sys.argv[1:] and episode.name not in sys.argv[1:]:
        continue
    delivery = episode / "delivery"
    staged, = [*delivery.glob("IWN_*/draft_content.json"), *episode.glob("exports/native/IWN_*/draft_content.json")]
    name = staged.parent.name
    item, = [r for r in rows if r["draft_name"] == name]
    native = Path(item["draft_json_file"])
    assert native.parent == library / name
    draft = json.loads(native.read_bytes())
    assert 600_000_000 <= draft["duration"] == item["tm_duration"] <= 720_000_000
    tracks = {t["name"]:t["segments"] for t in draft["tracks"]}
    assert {"main", "cards", "vo", "bg", "watermark", "subscribe", "lt", "ticker", "source_tag"} <= tracks.keys()
    media = {m["id"]:Path(m["path"]) for kind in ["videos","audios"] for m in draft["materials"][kind]}
    assert all(f.is_file() and f.stat().st_size for f in media.values())
    cover = []
    for track, segments in tracks.items():
        last = 0
        for segment in sorted(segments, key=lambda s: s["target_timerange"]["start"]):
            timing = segment["target_timerange"]
            t, d = timing["start"], timing["duration"]
            assert d > 0 and t >= last - 2, (name,track,t,last)
            assert segment["material_id"] in media or track not in {"main","vo"}
            last = t+d
            if track in {"main","cards"}:
                cover.append((t, last))
    end = 0
    for start, stop in sorted(cover):
        assert start-end < 50_000, (name,"uncovered picture",start,end)
        end = max(end,stop)
    assert draft["duration"] - end < 50_000
    tags_field = re.compile(r"^[#*\s]*Tags\b[*: \t]*(?:\n\s*)?[^\n]*,", re.M | re.I)
    uploads = [p for p in delivery.glob("*.md") if tags_field.search(p.read_text(encoding="utf-8-sig"))]
    assert uploads, (name,"missing upload copy")
    captions = list(delivery.glob("*.srt"))
    assert captions and "-->" in captions[0].read_text(encoding="utf-8-sig")
    print(f'{name}: {draft["duration"]/1e6:.2f}s, {len(tracks["main"])} picture cuts, {len(tracks["vo"])} Andrew parts, {len(media)} linked assets, {len(tracks["source_tag"])} source tags')
