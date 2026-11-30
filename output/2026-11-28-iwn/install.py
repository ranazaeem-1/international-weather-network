"""Install one of the two November 28 IWN drafts and verify its library entry."""
import json
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from uuid import uuid4, uuid5, NAMESPACE_URL

repo = Path(__file__).resolve().parents[2]
episodes = {
    "greece": "2026-11-28-iwn-greece-argos",
    "california": "2026-11-28-iwn-socal-atmospheric-river",
}
episode = repo/"episodes"/episodes[sys.argv[1]]
source = Path(sys.argv[2]).resolve()
assert source.is_relative_to(episode) and source.name.startswith("IWN_")
library = Path("C:/Users/hp/AppData/Local/CapCut/User Data/Projects/com.lveditor.draft")
target = library/source.name
index = library/"root_meta_info.json"
original = index.read_bytes()
db = json.loads(original)
draft = json.loads((source/"draft_content.json").read_bytes())
td = draft["duration"]
assert 600_000_000 <= td <= 720_000_000 and len(draft["tracks"]) >= 6
media = {m["id"]:m for section in ("videos","audios") for m in draft["materials"][section]}
files = {Path(m["path"]) for m in media.values()}
assert all(p.is_file() and p.stat().st_size for p in files)
used = [s for tr in draft["tracks"] for s in tr["segments"] if s["material_id"] in media]
assert used and max(s["target_timerange"]["start"]+s["target_timerange"]["duration"] for s in used) == td
rows = db["all_draft_store"]
def identity(path):
    return str(uuid5(NAMESPACE_URL, path.as_posix())).upper()
content_id = identity(target/"draft_content.json")
meta_id = identity(target)
entry = next((r for r in rows if r["draft_name"] == source.name), None)
if entry and target.is_dir():
    assert entry["draft_id"] == meta_id and entry["tm_duration"] == td
    print(target, td/1e6)
    sys.exit(0)
assert not entry and all(r["draft_id"] != meta_id for r in rows)
now = time.time_ns()//1000

def store(p, obj):
    temp = p.with_name(p.name+"."+uuid4().hex+".tmp")
    temp.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
    os.replace(temp,p)

draft["id"] = content_id
meta = json.loads((source/"draft_meta_info.json").read_bytes())
meta.update(draft_fold_path=target.as_posix(),draft_root_path=library.as_posix(),draft_id=meta_id,
            draft_name=source.name,draft_cover="draft_cover.jpg",tm_duration=td,
            tm_draft_create=now,tm_draft_modified=now)
if target.exists():
    # A previous attempt may have copied the project before a live index change.
    present=(target/"draft_content.json").read_bytes()
    if json.loads(present)!=draft:
        assert sys.argv[1]=="greece" and hashlib.sha256(present).hexdigest()=="ee38457480d7d587f8654cc808a02e093d5e3265c80163d93a7595c53dd31418"
        assert not list(target.glob("*.locked"))
        backup_base=Path(__file__).with_name("greece-pre-registration")
        if not backup_base.exists():
            shutil.copytree(target,backup_base)
        shutil.copytree(source,target,dirs_exist_ok=True)
        store(target/"draft_content.json",draft)
        store(target/"draft_meta_info.json",meta)
    if not (target/"draft_cover.jpg").is_file():
        first=next(t for t in draft["tracks"] if t["name"]=="main")["segments"][0]
        subprocess.run(["ffmpeg","-nostdin","-v","error","-threads","2","-ss",str(first["source_timerange"]["start"]/1e6+.5),"-i",media[first["material_id"]]["path"],"-frames:v","1","-vf","scale=480:270",str(target/"draft_cover.jpg")],check=True)
else:
    staging = library/(source.name+"."+uuid4().hex+".staging")
    shutil.copytree(source,staging)
    store(staging/"draft_content.json",draft)
    store(staging/"draft_meta_info.json",meta)
    cover = staging/"draft_cover.jpg"
    main = next(tr for tr in draft["tracks"] if tr["name"] in {"main","base"})
    first = main["segments"][0]
    path = media[first["material_id"]]["path"]
    seek = first["source_timerange"]["start"]/1e6+0.5
    subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-threads","2","-ss",str(seek),"-i",path,
                    "-frames:v","1","-vf","scale=480:270:force_original_aspect_ratio=decrease,pad=480:270:(ow-iw)/2:(oh-ih)/2",str(cover)],check=True)
    staging.rename(target)
template = rows[0]
row = {k:meta.get(k,False if isinstance(v,bool) else 0 if isinstance(v,int) else "") for k,v in template.items()}
row.update(draft_cover=(target/"draft_cover.jpg").as_posix(),draft_json_file=(target/"draft_content.json").as_posix(),
           draft_timeline_materials_size=sum(p.stat().st_size for p in files),
           draft_new_version=meta.get("draft_new_version") or template["draft_new_version"],streaming_edit_draft_ready=True)
rows.insert(0,row)
db["draft_ids"]+=1
if index.read_bytes()!=original: raise RuntimeError("Library changed during install. Retry against its current index.")
backup = Path(__file__).with_name("library-before-"+sys.argv[1]+".json")
if not backup.exists(): backup.write_bytes(original)
store(index,db)
installed=json.loads((target/"draft_content.json").read_bytes())
assert installed==draft
assert [r["draft_id"] for r in json.loads(index.read_bytes())["all_draft_store"] if r["draft_name"]==source.name]==[meta_id]
print(f"{target} | {td/1e6:.2f} seconds | {len(files)} linked files | {len(draft['tracks'])} tracks")
