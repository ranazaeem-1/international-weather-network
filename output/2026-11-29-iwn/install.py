"""Register a verified November 29 channel timeline in the local CapCut library."""
import json
import hashlib
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from uuid import NAMESPACE_URL, uuid4, uuid5


repo = Path(__file__).resolve().parents[2]
library = Path("C:/Users/hp/AppData/Local/CapCut/User Data/Projects/com.lveditor.draft")
allowed = [repo / "episodes" / name for name in (
    "2026-11-29-iwn-manhattan-beach-quake", "2026-11-29-iwn-san-clemente-rail-washout"
)]
carver = repo / "carver-weather-desk/episodes/2026-11-29-carver-manhattan-beach-quake"


def write_json(path, value):
    temporary = path.with_name(f"{path.name}.{uuid4().hex}.tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
    os.replace(temporary, path)


def install(source):
    assert source.is_relative_to(carver) or any(source.is_relative_to(p) for p in allowed)
    draft = json.loads((source / "draft_content.json").read_bytes())
    meta = json.loads((source / "draft_meta_info.json").read_bytes())
    name = source.name
    assert name.startswith("CWD_Manhattan_Beach_") if source.is_relative_to(carver) else name.startswith("IWN_")
    target = library / name
    index = library / "root_meta_info.json"
    original = index.read_bytes()
    db = json.loads(original)
    rows = db["all_draft_store"]
    duration = draft["duration"]
    assert 600_000_000 <= duration <= 720_000_000 and len(draft["tracks"]) >= 4
    materials = {m["id"]: m for key in ("videos", "audios") for m in draft["materials"][key]}
    paths = {Path(m["path"]) for m in materials.values()}
    missing = [str(p) for p in paths if not p.is_file() or not p.stat().st_size]
    assert not missing, missing
    media_cuts = [s["target_timerange"] for tr in draft["tracks"] for s in tr["segments"]
                  if s["material_id"] in materials]
    assert max(r["start"] + r["duration"] for r in media_cuts) == duration
    meta_id = str(uuid5(NAMESPACE_URL, target.as_posix())).upper()
    draft["id"] = str(uuid5(NAMESPACE_URL, (target / "draft_content.json").as_posix())).upper()
    matches = [r for r in rows if r["draft_name"] == name or r["draft_id"] == meta_id]
    if target.exists():
        present = (target / "draft_content.json").read_bytes()
        if json.loads(present) != draft:
            # Only the registered, unedited first cut of this episode can be refreshed.
            assert name == "IWN_Manhattan_Beach_Quake_2026_11_29_v1"
            assert hashlib.sha256(present).hexdigest() == "eeac857b29f6f766d6234ed88d978959f4491277541ea4d4bbb311c027e0f7cf"
            assert len(matches) == 1 and matches[0]["draft_id"] == meta_id
            assert matches[0]["tm_duration"] == duration and not list(target.glob("*.locked"))
            prior = Path(__file__).with_name("quake-before-caption-correction.json")
            if not prior.exists():
                prior.write_bytes(present)
            assert index.read_bytes() == original and (target / "draft_content.json").read_bytes() == present
            write_json(target / "draft_content.json",draft)
            matches[0]["draft_timeline_materials_size"] = sum(p.stat().st_size for p in paths)
            write_json(index,db)
            assert json.loads((target / "draft_content.json").read_bytes()) == draft
        assert (target / "draft_cover.jpg").is_file()
        if matches:
            # CapCut can discover the new folder and assign its own library ID during staging.
            assert len(matches) == 1 and matches[0]["tm_duration"] == duration
            assert Path(matches[0]["draft_fold_path"]).samefile(target)
            assert Path(matches[0]["draft_json_file"]).samefile(target / "draft_content.json")
            print(f"Verified installed project {target} | {duration / 1e6:.3f}s")
            return
    assert not matches
    now = time.time_ns() // 1000
    meta.update(draft_fold_path=target.as_posix(), draft_root_path=library.as_posix(),
                draft_id=meta_id, draft_name=name, draft_cover="draft_cover.jpg",
                tm_duration=duration, tm_draft_create=now, tm_draft_modified=now)
    if not target.exists():
        staging = library / f"{name}.{uuid4().hex}.staging"
        shutil.copytree(source, staging)
        write_json(staging / "draft_content.json", draft)
        write_json(staging / "draft_meta_info.json", meta)
        cover = staging / "draft_cover.jpg"
        if not cover.is_file() or not cover.stat().st_size:
            candidates = [t for t in draft["tracks"] if t["type"] == "video" and t["segments"]]
            main = next((t for t in candidates if t.get("name", "").lower() in {"main","base"}), candidates[0])
            first = main["segments"][0]
            source_range = first.get("source_timerange") or {"start": 0}
            media_path = materials[first["material_id"]]["path"]
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-threads", "2",
                            "-ss", str(source_range["start"] / 1e6 + 0.3), "-i", media_path,
                            "-frames:v", "1", "-vf", "scale=480:270:force_original_aspect_ratio=decrease,pad=480:270:(ow-iw)/2:(oh-ih)/2", str(cover)], check=True)
        assert cover.stat().st_size > 0
        staging.rename(target)
    template = rows[0]
    row = {k: meta.get(k, False if isinstance(v, bool) else 0 if isinstance(v, int) else "") for k, v in template.items()}
    row.update(draft_cover=(target / "draft_cover.jpg").as_posix(),
               draft_json_file=(target / "draft_content.json").as_posix(),
               draft_timeline_materials_size=sum(p.stat().st_size for p in paths),
               draft_new_version=meta.get("draft_new_version") or template["draft_new_version"],
               streaming_edit_draft_ready=True)
    rows.insert(0, row)
    db["draft_ids"] += 1
    backup = Path(__file__).with_name(f"library-before-{name}.json")
    if not backup.exists():
        backup.write_bytes(original)
    if index.read_bytes() != original:
        raise RuntimeError("CapCut library changed during staging. Retry with the latest index.")
    write_json(index, db)
    registered = json.loads(index.read_bytes())["all_draft_store"]
    assert [r["draft_id"] for r in registered if r["draft_name"] == name] == [meta_id]
    assert json.loads((target / "draft_content.json").read_bytes()) == draft
    print(f"{target} | {duration / 1e6:.3f}s | {len(paths)} linked media files | {len(draft['tracks'])} tracks")


if __name__ == "__main__":
    for argument in sys.argv[1:]:
        install(Path(argument).resolve())
