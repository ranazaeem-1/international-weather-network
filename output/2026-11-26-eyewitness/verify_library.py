"""Check registered November 26 revisions against the native timelines on disk."""
import json
import sys
from pathlib import Path

library = Path.home() / "AppData/Local/CapCut/User Data/Projects/com.lveditor.draft"
rows = json.loads((library / "root_meta_info.json").read_bytes())["all_draft_store"]
for name in sys.argv[1:]:
    row, = [r for r in rows if r["draft_name"] == name]
    draft = json.loads(Path(row["draft_json_file"]).read_bytes())
    duration = draft["duration"]
    assert 600_000_000 <= duration == row["tm_duration"] <= 720_000_000
    paths = {m["id"]: Path(m["path"]) for k in ("videos", "audios") for m in draft["materials"][k]}
    assert all(p.is_file() and p.stat().st_size for p in paths.values())
    tracks = {t["name"]: t["segments"] for t in draft["tracks"]}
    primary = tracks["base" if name.startswith("CWD_") else "main"]
    assert all(s["material_id"] in paths for s in primary)
    assert Path(row["draft_cover"]).is_file()
    print(f"{name} | {duration / 1e6:.2f}s | {len(primary)} base cuts | {len(paths)} local assets")
    if name.startswith("CWD_"):
        sub, = [s["target_timerange"] for s in tracks["cta"] if "subscribe" in paths[s["material_id"]].name]
        assert 90_000_000 <= sub["start"] <= 150_000_000 and sub["start"] + sub["duration"] < 180_000_000
    else:
        assert set(("vo","bg","watermark","source_tag","cards","lt","subscribe","ticker")) <= tracks.keys()
        assert tracks["vo"] and tracks["source_tag"] and tracks["cards"]
