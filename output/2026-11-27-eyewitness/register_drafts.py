import os, json, time, subprocess, shutil
from pathlib import Path
from uuid import uuid4, uuid5, NAMESPACE_URL
root=Path('C:/Users/hp/AppData/Local/CapCut/User Data/Projects/com.lveditor.draft')
import sys
names = sys.argv[1:]
permitted = {'IWN_Westport_Vancouver_Island_2026_11_27_v1', 'IWN_Thanksgiving_Noreaster_Virginia_Beach_Pier_v1'}
if not names or any(name not in permitted for name in names):
    raise SystemExit('Supply the installed November 27 IWN draft names.')
index=root/'root_meta_info.json'
def save(path,obj):
    temp=path.with_suffix('.'+uuid4().hex+'.tmp')
    temp.write_text(json.dumps(obj,ensure_ascii=False),encoding='utf8')
    os.replace(temp,path)
added=[]
existing_rows = json.loads(index.read_bytes())['all_draft_store']
other_ids = {row.get('draft_id') for row in existing_rows if row.get('draft_name') not in names}
other_content_ids = set()
for row in existing_rows:
    path = Path(row.get('draft_json_file') or '')
    if row.get('draft_name') not in names and path.is_file():
        try:
            other_content_ids.add(json.loads(path.read_bytes()).get('id'))
        except (ValueError, UnicodeDecodeError):
            pass
for name in names:
    folder=root/name
    content=folder/'draft_content.json'
    draft=json.loads(content.read_text(encoding='utf8'))
    mpath=folder/'draft_meta_info.json'
    meta=json.loads(mpath.read_text(encoding='utf8'))
    mats=draft['materials']['videos']+draft['materials']['audios']
    assert all(Path(m['path']).is_file() for m in mats)
    cover=folder/'draft_cover.jpg'
    if not cover.exists():
        first=next(track for track in draft['tracks'] if track.get('name') in {'main', 'base'})['segments'][0]
        m=next(x for x in mats if x['id']==first['material_id'])
        p=Path(m['path'])
        seek=['-ss',str(first['source_timerange']['start']/1e6+0.5)] if p.suffix.lower() in {'.mp4','.mov'} else []
        subprocess.run(['ffmpeg','-v','error','-nostdin','-y',*seek,'-i',str(p),'-frames:v','1','-vf','scale=480:270:force_original_aspect_ratio=decrease,pad=480:270:(ow-iw)/2:(oh-ih)/2',str(cover)],check=True)
        assert cover.is_file()
    now=int(time.time()*1e6)
    meta.update(draft_fold_path=folder.as_posix(),draft_root_path=root.as_posix(),draft_name=name,draft_cover=cover.name,tm_duration=draft['duration'],tm_draft_create=meta.get('tm_draft_create') or now,tm_draft_modified=now)
    if not meta.get('draft_id') or meta['draft_id'] in other_ids:
        meta['draft_id']=str(uuid5(NAMESPACE_URL,folder.as_posix())).upper()
    other_ids.add(meta['draft_id'])
    if not draft.get('id') or draft['id'] in other_content_ids:
        draft['id']=str(uuid5(NAMESPACE_URL,content.as_posix())).upper()
        save(content,draft)
    other_content_ids.add(draft['id'])
    save(mpath,meta)
    added.append((meta,content,cover,sum(p.stat().st_size for p in {Path(m['path']) for m in mats})))
original=index.read_bytes()
j=json.loads(original)
backup=Path(__file__).parent/'capcut_library_before_registration.json'
if not backup.exists():
    backup.write_bytes(original)
items=j['all_draft_store']
template=items[0]
for meta,content,cover,size in added:
    entry={k:meta.get(k,False if isinstance(v,bool) else 0 if isinstance(v,int) else '') for k,v in template.items()}
    entry.update(draft_cover=cover.as_posix(),draft_json_file=content.as_posix(),draft_timeline_materials_size=size,draft_new_version=meta.get('draft_new_version') or template['draft_new_version'],streaming_edit_draft_ready=True)
    prev=next((it for it in items if it['draft_name']==meta['draft_name']),None)
    if prev:
        prev.update(entry)
    else:
        items.insert(0,entry)
        j['draft_ids']+=1
if index.read_bytes()!=original:
    raise SystemExit('The library changed concurrently. Rerun registration.')
save(index,j)
check=json.loads(index.read_bytes())['all_draft_store']
for name in names:
    rows=[r for r in check if r['draft_name']==name]
    assert len(rows)==1 and Path(rows[0]['draft_json_file']).is_file()
    print(name,rows[0]['tm_duration']/1e6)
