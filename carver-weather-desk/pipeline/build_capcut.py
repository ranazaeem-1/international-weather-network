"""Build an editable CapCut desktop draft from edit/timeline.json (Carver Weather Desk).

compose.py (the ffmpeg MP4) and this builder read the same timeline (docs/timeline-schema.md §2), so the MP4 and the
draft match. Nothing is re-encoded: every item is its own source file, cut at its source in-point and placed with
CapCut transform/scale. Conventions follow the IWN builder the owner already opens in CapCut
(international-weather-network/episodes/2026-10-29-sakurajima-eruption/project/build_capcut.py).

Tracks: one CapCut track per timeline track, with the same name, in the same bottom-to-top order. Video tracks get
relative_index 0, 1, 2 ... in list order. Audio tracks are added after them, with relative_index 0, 1 ... among the
audio tracks. pycapcut sorts the saved track array by render_index, so the vo track lands right after the bottom video
track, as in the IWN drafts ([bg, vo, main, ...]). CapCut groups the tracks by type.
One exception: CapCut's bottom video track is its magnetic main track. When it does not start at 0 or has gaps
(full-host moments with no base footage), CapCut slides its clips to 0 and closes the gaps. In that case an extra
bottom track, "canvas", is added: one black 1920x1080 still for the whole video, like IWN's "bg" track. The timeline's
own bottom track then sits above it and keeps its exact times. The black frame is the same thing the MP4 shows in
those gaps.

Placement (x, y, w, h in canvas pixels, top-left origin) -> CapCut clip settings:
  At scale 1.0, CapCut fits ("contains") every material inside the canvas, so it shows at (mw*f) x (mh*f) with
  f = min(W/mw, H/mh). The IWN drafts prove this both ways: 1280x720 clips at scale 1.0 fill 1920x1080 (scaled up 1.5x),
  and the 1920x192 ticker strip at scale 1.0 stays 1920x192 (f = 1).
      scale_x     = w / (mw * f)              scale_y     = h / (mh * f)
      transform_x = (x + w/2 - W/2) / (W/2)   transform_y = -(y + h/2 - H/2) / (H/2)    (half-canvas units, y up)
  A source rendered at exactly w x h gets one uniform scale, 1/f (536x302 host box: 0.2796). A still drawn into a
  rectangle with a different aspect gets scale_x != scale_y, and its uniform-scale lock is turned off.

Crop (11 Nov 2026): an item with "crop": [x, y, w, h] (source pixels) gets its own material of the same file with
  CapCut crop settings (corner fractions, as IWN's 16:9 clips use since 21 Oct). CapCut fits the cropped area like a
  material of that size, so placement() uses the crop's w x h. This is how Glenn's Desk Window looks and end-screen frame
  are cut straight from host/glenn_raw.mp4 instead of from pre-encoded copies.
Alpha: ProRes 4444 .mov files are plain VideoMaterials, as with IWN's intro.mov. CapCut keeps their alpha.
Volume: each video item gets the timeline volume (default 0 = mute). Stills keep CapCut's default, because they
have no audio. Opacity: ClipSettings.alpha.

What pycapcut 0.0.3 cannot express, and what this builder does instead:
  - Markers: there is no API, and "time_marks" is never written. They are printed, so they can be added by hand
    in CapCut (M key).
  - Audio fades on VIDEO items (nat sound in breaks): pycapcut has fades only for audio segments. They are written as
    linear volume keyframes (0 -> volume over fade_in, volume -> 0 over fade_out), at offsets from the segment start.
    That is the same keyframe mechanism as the IWN card alpha fades.
  - Audio items get native CapCut fades (AudioSegment.add_fade).

Usage:
  python build_capcut.py <episode_dir> [--timeline edit/timeline.json] [--name NAME] [--drafts-dir DIR]
  The default name is the timeline "name". The default drafts dir is CapCut's own drafts folder (production only:
  for tests, always pass --drafts-dir).
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

import pycapcut as cc
import pymediainfo
from pycapcut.exceptions import SegmentOverlap

SEC = 1_000_000
DEFAULT_DRAFTS = os.path.join(os.environ.get("LOCALAPPDATA", ""), "CapCut", "User Data", "Projects", "com.lveditor.draft")
CLAMP_QUIET = 0.07      # s: an item running past its file's end by up to ~2 frames is shortened without a warning
UNIFORM_TOL = 1e-4      # relative scale_x/scale_y difference treated as uniform (< 0.2 px on 1920)


def us(s):
    return int(round(float(s) * SEC))


def tc(s):
    return f"{int(s // 60)}:{s % 60:05.2f}"


def fit_factor(mw, mh, W, H):
    """Factor CapCut applies at scale 1.0: the material is fitted (contained) inside the canvas."""
    return min(W / mw, H / mh)


def placement(x, y, w, h, mw, mh, W, H):
    """Pixel rect -> (scale_x, scale_y, transform_x, transform_y) for a mw x mh material on a W x H canvas."""
    f = fit_factor(mw, mh, W, H)
    sx, sy = w / (mw * f), h / (mh * f)
    if abs(sx - sy) <= UNIFORM_TOL * max(sx, sy):
        sx = sy = (sx + sy) / 2
    tx = (x + w / 2 - W / 2) / (W / 2) + 0.0
    ty = -(y + h / 2 - H / 2) / (H / 2) + 0.0          # + 0.0: no "-0.0" in the JSON
    return sx, sy, tx, ty


def next_name(name):
    m = re.search(r"_v(\d+)$", name)
    return f"{name[:m.start()]}_v{int(m[1]) + 1}" if m else f"{name}_v2"


def lock_files(draft_dir):
    """CapCut leaves a .locked file in a draft's folder while the draft is open."""
    if not draft_dir.is_dir():
        return []
    return [p for p in draft_dir.iterdir() if p.name == ".locked" or p.name.endswith(".locked")]


def locked_exit(name, why):
    print(f"\nDraft '{name}' is open in CapCut ({why}), so it can't be replaced.\n"
          f"Close it in CapCut and run again, or build a new copy:  --name {next_name(name)}")
    sys.exit(2)


def black_canvas(path, W, H):
    if not path.exists():
        from PIL import Image
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", (W, H), (0, 0, 0)).save(path)
    return path


def main():
    ap = argparse.ArgumentParser(description="edit/timeline.json -> editable CapCut desktop draft")
    ap.add_argument("episode_dir")
    ap.add_argument("--timeline", default="edit/timeline.json", help="relative to episode_dir, or absolute")
    ap.add_argument("--name", help="draft name (default: the timeline's name)")
    ap.add_argument("--drafts-dir", default=DEFAULT_DRAFTS, help="CapCut drafts folder (default: CapCut's own)")
    a = ap.parse_args()

    ep = Path(a.episode_dir).resolve()
    tl_path = Path(a.timeline) if Path(a.timeline).is_absolute() else ep / a.timeline
    if not tl_path.exists() and Path(a.timeline).exists():          # a path relative to the current folder
        tl_path = Path(a.timeline).resolve()
    if not tl_path.exists():
        raise SystemExit(f"timeline not found: {tl_path}")
    tl = json.loads(tl_path.read_text(encoding="utf-8"))
    if "design_number" in tl:
        subscribe = [item for track in tl["tracks"] if track["name"] == "cta"
                     for item in track["items"] if Path(item["src"]).stem.startswith("cta_subscribe_")]
        if len(subscribe) != 1 or subscribe[0]["start"] + subscribe[0]["dur"] >= 180:
            raise SystemExit("Place one subscribe card with Glenn's spoken ask and finish it before 3:00 on the final edit.")
    if tl.get("version", 1) != 1:
        print(f"note: timeline version {tl.get('version')} (this builder knows version 1)")
    W, H = int(tl.get("w", 1920)), int(tl.get("h", 1080))
    fps = tl.get("fps", 30)
    fps = int(fps) if float(fps).is_integer() else float(fps)
    name = a.name or tl.get("name") or ep.name
    drafts = Path(a.drafts_dir)
    if not drafts.is_dir():
        raise SystemExit(f"drafts folder not found: {drafts}")
    draft_dir = drafts / name
    locks = lock_files(draft_dir)                      # check first: no point building a draft we can't write
    if locks:
        locked_exit(name, f"found {locks[0]}")

    root = Path(tl["root"]) if tl.get("root") else ep
    if not root.is_dir():
        print(f"note: timeline root {root} not found; resolving sources against {ep}")
        root = ep
    elif root.resolve() != ep:
        print(f"note: timeline root {root} is not the episode dir {ep}; sources are looked up in the root first")
    tried = []

    def resolve(src):
        p = Path(src)
        for c in ([p] if p.is_absolute() else [root / p, ep / p]):
            if c.exists():
                return c.resolve()
        tried.append(src)
        return None

    warnings, notes = [], []
    vmats, amats, has_audio = {}, {}, {}
    bake_windows(tl, resolve, ep)
    cut_host_items(tl, resolve, ep)

    def vmat(p, crop=None):
        key = (p, tuple(crop) if crop else None)
        if key not in vmats:
            cs = cc.CropSettings()
            if crop:
                full = vmats.get((p, None)) or cc.VideoMaterial(str(p))
                sw, sh = full.width, full.height
                x, y, w, h = (float(v) for v in crop)
                if w <= 0 or h <= 0 or x < 0 or y < 0 or x + w > sw + 0.5 or y + h > sh + 0.5:
                    raise SystemExit(f"{p.name}: crop {crop} is outside the {sw}x{sh} frame")
                l, t, r, b = x / sw, y / sh, min(1.0, (x + w) / sw), min(1.0, (y + h) / sh)
                cs = cc.CropSettings(upper_left_x=l, upper_left_y=t, upper_right_x=r, upper_right_y=t,
                                     lower_left_x=l, lower_left_y=b, lower_right_x=r, lower_right_y=b)
            vmats[key] = cc.VideoMaterial(str(p), crop_settings=cs)
            if p not in has_audio:
                has_audio[p] = vmats[key].material_type == "video" and bool(pymediainfo.MediaInfo.parse(str(p)).audio_tracks)
        return vmats[key]

    def amat(p):
        if p not in amats:
            try:
                amats[p] = cc.AudioMaterial(str(p))
            except ValueError as e:
                raise SystemExit(f"audio item {p.name}: {e} (audio tracks take audio files such as .wav; put video "
                                 f"files on a video track with a volume)")
        return amats[p]

    def times(item, src_len, still, where):
        """(start_us, dur_us, in_us), shortened if the item runs past the end of its file."""
        start = us(item["start"])
        dur = us(float(item["start"]) + float(item["dur"])) - start      # end rounded once: butt cuts stay exact
        tin = 0 if still else us(item.get("in", 0.0))
        if dur <= 0:
            return None
        if not still and tin + dur > src_len:
            over = (tin + dur - src_len) / SEC
            if tin >= src_len:
                raise SystemExit(f"{where}: in-point {tin / SEC:.3f}s is past the end of the file ({src_len / SEC:.3f}s)")
            dur = src_len - tin
            if over > CLAMP_QUIET:
                warnings.append(f"{where}: runs {over:.3f}s past the end of its file; shortened to {dur / SEC:.3f}s")
        return start, dur, tin

    tracks = tl.get("tracks", [])
    bad = [t.get("name") for t in tracks if t.get("type", "video") not in ("video", "audio")]
    if bad:
        raise SystemExit(f"unsupported track type on {bad} (video and audio only)")
    vtracks = [t for t in tracks if t.get("type", "video") == "video"]
    atracks = [t for t in tracks if t.get("type") == "audio"]
    names = [t["name"] for t in tracks]
    if len(set(names)) != len(names):
        raise SystemExit(f"track names must be unique: {names}")

    # Does the bottom video track need the canvas under it (CapCut's magnetic main track)?
    end_all = max([us(float(i["start"]) + float(i["dur"])) for t in tracks for i in t.get("items", [])] + [us(tl.get("duration", 0))])
    bottom = sorted(vtracks[0].get("items", []), key=lambda i: float(i["start"])) if vtracks else []
    canvas_why = None
    if vtracks and any(t.get("items") for t in vtracks):
        if not bottom:
            canvas_why = f"'{vtracks[0]['name']}' is empty"
        elif us(bottom[0]["start"]) > 0:
            canvas_why = f"'{vtracks[0]['name']}' starts at {float(bottom[0]['start']):.2f}s"
        else:
            gaps = [(us(float(p["start"]) + float(p["dur"])), us(q["start"])) for p, q in zip(bottom, bottom[1:])]
            gaps = [(e, s) for e, s in gaps if s - e > 1]
            if gaps:
                canvas_why = f"'{vtracks[0]['name']}' has {len(gaps)} gap(s), first at {gaps[0][0] / SEC:.2f}s"
    canvas_name = "canvas" if "canvas" not in names else "canvas_bg"

    # Build the whole draft in memory first: a bad timeline must never wipe an existing draft (create_draft replaces it).
    script = cc.ScriptFile(W, H, fps)
    vbase = 1 if canvas_why else 0
    if canvas_why:
        script.add_track(cc.TrackType.video, canvas_name, relative_index=0)
    for i, t in enumerate(vtracks):
        script.add_track(cc.TrackType.video, t["name"], relative_index=vbase + i)
    for j, t in enumerate(atracks):
        script.add_track(cc.TrackType.audio, t["name"], relative_index=j)

    def add(seg, track, where):
        try:
            script.add_segment(seg, track)
        except SegmentOverlap:
            raise SystemExit(f"{where}: overlaps the previous item on track '{track}' (items on one track must not overlap)")

    if canvas_why:
        cm = vmat(black_canvas(ep / "edit" / f"capcut_canvas_{W}x{H}.png", W, H))
        add(cc.VideoSegment(cm, cc.Timerange(0, end_all), source_timerange=cc.Timerange(0, end_all)), canvas_name, "canvas")
        notes.append(f"added bottom track '{canvas_name}' (black still, 0-{end_all / SEC:.2f}s) because {canvas_why}: "
                     f"CapCut's magnetic main track would otherwise move those clips")

    counts, kf_fades = {}, 0
    for t in vtracks:
        items = sorted(t.get("items", []), key=lambda i: float(i["start"]))
        counts[t["name"]] = 0
        for k, it in enumerate(items):
            where = f"{t['name']}[{k}] {it.get('src')}"
            p = resolve(it["src"])
            if p is None:
                continue
            crop = it.get("crop")
            m = vmat(p, crop)
            still = m.material_type == "photo"
            tt = times(it, m.duration, still, where)
            if tt is None:
                warnings.append(f"{where}: zero duration, skipped")
                continue
            start, dur, tin = tt
            x, y = float(it.get("x", 0)), float(it.get("y", 0))
            w, h = float(it.get("w", W)), float(it.get("h", H))
            mw, mh = (float(crop[2]), float(crop[3])) if crop else (m.width, m.height)     # CapCut fits the cropped area
            sx, sy, tx, ty = placement(x, y, w, h, mw, mh, W, H)
            vol = 1.0 if still else float(it.get("volume", 0.0))
            seg = cc.VideoSegment(m, cc.Timerange(start, dur), source_timerange=cc.Timerange(tin, dur), volume=vol,
                                  clip_settings=cc.ClipSettings(alpha=float(it.get("opacity", 1.0)), scale_x=sx,
                                                                scale_y=sy, transform_x=tx, transform_y=ty))
            if sx != sy:
                seg.uniform_scale = False
            # Desk Window 'slide'/'rise' transitions: pixel-offset keys -> CapCut position keyframes (half-canvas units, y up),
            # alpha_in/alpha_out -> opacity keyframes. compose.py interpolates the same keys linearly, so MP4 and draft match.
            for keys, prop, base, k in ((it.get("kf_x"), cc.KeyframeProperty.position_x, tx, 1 / (W / 2)),
                                        (it.get("kf_y"), cc.KeyframeProperty.position_y, ty, -1 / (H / 2))):
                for kt, v in keys or []:
                    seg.add_keyframe(prop, min(dur, us(float(kt))), base + float(v) * k)
            ai, ao = float(it.get("alpha_in", 0) or 0), float(it.get("alpha_out", 0) or 0)
            if ai or ao:
                akf = {}
                if ai:
                    akf.update({0: 0.0, us(ai): 1.0})
                if ao:
                    akf.update({dur - us(ao): 1.0, dur: 0.0})
                for off, v in sorted(akf.items()):
                    seg.add_keyframe(cc.KeyframeProperty.alpha, off, v)
            fi, fo = max(0.0, float(it.get("fade_in", 0) or 0)), max(0.0, float(it.get("fade_out", 0) or 0))
            if (fi or fo) and not still:
                if not has_audio[p]:
                    notes.append(f"{where}: fade_in/fade_out ignored, the file has no audio")
                elif vol > 0:
                    if fi + fo > dur / SEC:                                    # fades longer than the clip: share it
                        fi, fo = fi * (dur / SEC) / (fi + fo), fo * (dur / SEC) / (fi + fo)
                    kf = {}
                    if fi:
                        kf.update({0: 0.0, us(fi): vol})
                    if fo:
                        kf.update({dur - us(fo): vol, dur: 0.0})
                    for off, v in sorted(kf.items()):
                        seg.add_keyframe(cc.KeyframeProperty.volume, off, v)
                    kf_fades += 1
            if vol > 0 and not still and not has_audio[p]:
                notes.append(f"{where}: volume {vol} but the file has no audio")
            add(seg, t["name"], where)
            counts[t["name"]] += 1

    native_fades = 0
    for t in atracks:
        items = sorted(t.get("items", []), key=lambda i: float(i["start"]))
        counts[t["name"]] = 0
        for k, it in enumerate(items):
            where = f"{t['name']}[{k}] {it.get('src')}"
            p = resolve(it["src"])
            if p is None:
                continue
            m = amat(p)
            tt = times(it, m.duration, False, where)
            if tt is None:
                warnings.append(f"{where}: zero duration, skipped")
                continue
            start, dur, tin = tt
            seg = cc.AudioSegment(m, cc.Timerange(start, dur), source_timerange=cc.Timerange(tin, dur),
                                  volume=float(it.get("volume", 1.0)))
            fi, fo = us(max(0.0, float(it.get("fade_in", 0) or 0))), us(max(0.0, float(it.get("fade_out", 0) or 0)))
            if fi or fo:
                if fi + fo > dur:
                    fi, fo = fi * dur // (fi + fo), fo * dur // (fi + fo)
                seg.add_fade(fi, fo)
                native_fades += 1
            add(seg, t["name"], where)
            counts[t["name"]] += 1

    if tried:
        raise SystemExit("missing source files (draft not written):\n  " + "\n  ".join(tried))

    # Write: create_draft makes the folder + draft_meta_info.json (replacing an older build), then save our content.
    if lock_files(draft_dir):
        locked_exit(name, "a .locked file appeared while building")
    try:
        shell = cc.DraftFolder(str(drafts)).create_draft(name, W, H, fps=fps, allow_replace=True)
    except OSError as e:                                # Windows: files still held open by CapCut
        locked_exit(name, f"replacing the old draft failed: {e}")
    script.save_path = shell.save_path
    script.save()

    # Summary
    total = script.duration / SEC
    print(f"draft '{name}' -> {draft_dir}")
    print("tracks, bottom to top:")
    if canvas_why:
        print(f"  video  {canvas_name:<12} 1 item   (added, see notes)")
    for t in vtracks + atracks:
        n = counts.get(t["name"], 0)
        print(f"  {t.get('type', 'video'):<6} {t['name']:<12} {n} item{'s' if n != 1 else ''}")
    n_items = sum(counts.values())
    print(f"{n_items} items, {len(vmats)} video/still materials, {len(amats)} audio materials (one per source file)")
    want = float(tl.get("duration", total))
    print(f"duration {total:.2f}s ({tc(total)}), timeline says {want:.2f}s"
          + ("" if abs(total - want) < 1.5 / float(fps) else "  <-- differs"))
    if native_fades or kf_fades:
        print(f"audio fades: {native_fades} native (audio items), {kf_fades} as volume keyframes (video items)")
    markers = tl.get("markers") or []
    if markers:
        print(f"markers ({len(markers)}): pycapcut can't write CapCut markers; add them by hand (M key):")
        for mk in sorted(markers, key=lambda m: float(m["t"])):
            print(f"  {tc(float(mk['t']))}  {mk.get('label', '')}")
    for n in notes:
        print(f"note: {n}")
    # Non-square pixels: CapCut 9.7 shows such a video as a thin full-width line (empty Desk Window, 12 Nov 2026).
    bad_sar = set()
    for m in d_json.get("materials", {}).get("videos", []) if (d_json := _read_json(draft_dir / "draft_content.json")) else []:
        p = m.get("path", "")
        if m.get("type") == "video" and p.lower().endswith(".mp4") and p not in bad_sar:
            try:
                tr = [t for t in pymediainfo.MediaInfo.parse(p).tracks if t.track_type == "Video"]
                par = float(tr[0].pixel_aspect_ratio or 1) if tr else 1.0
            except Exception:
                continue
            if abs(par - 1) > 1e-6:
                bad_sar.add(p)
    for p in sorted(bad_sar):
        warnings.append(f"non-square pixels in {Path(p).name}: CapCut 9.7 draws it as a thin line. Fix: "
                        f"ffmpeg -i IN -c copy -aspect 16:9 -bsf:v h264_metadata=sample_aspect_ratio=1/1 OUT")
    for w in warnings:
        print(f"WARNING: {w}")


def bake_windows(tl, resolve, ep):
    """Pre-render each Desk Window appearance (Glenn + its chrome PNG + fade) as ONE transparent ProRes 4444 .mov.

    CapCut 9.7 (owner, 12 Nov 2026) kept showing the chrome empty, or Glenn jumping between two boxes, however the
    separate host_box layer was made (CapCut crops, pre-cut copies, square pixels, per-item clips). ProRes alpha
    overlays (straps, CTAs, wipes) always render right there, so the window becomes one of those: no host_box layer,
    no keyframes. Slides/rises become a 0.3 s fade. Set CARVER_SPLIT_WINDOW=1 to get the old separate layers."""
    if os.environ.get("CARVER_SPLIT_WINDOW") == "1":
        return
    from concurrent.futures import ThreadPoolExecutor
    from enc import run, workers
    T = {t.get("name"): t for t in tl.get("tracks", [])}
    hb, ch = T.get("host_box"), T.get("chrome")
    if not hb or not ch:
        return
    out_dir = ep / "edit" / "windows"
    jobs, keep_host, n = [], [], 0
    for h in hb.get("items", []):
        c = next((c for c in ch.get("items", []) if abs(float(c["start"]) - float(h["start"])) < 0.01
                  and str(c["src"]).lower().endswith(".png")), None)
        hsrc = resolve(h["src"])
        csrc = resolve(c["src"]) if c else None
        if not c or hsrc is None or csrc is None or hsrc.suffix.lower() == ".png":
            keep_host.append(h)                                  # end screen etc.: left as it was
            continue
        dur, t_in = float(h["dur"]), float(h.get("in", 0))
        animated = any(k in h for k in ("kf_x", "kf_y", "alpha_in", "alpha_out"))
        fi = float(h.get("alpha_in", 0.3 if animated else 0))
        fo = float(h.get("alpha_out", 0.3 if animated else 0))
        cw, chh = int(c["w"]), int(c["h"])
        ox, oy = int(h["x"]) - int(c["x"]), int(h["y"]) - int(c["y"])
        fps = tl.get("fps", 25)
        out = out_dir / f"win_{int(round(float(h['start']) * 1000)):07d}_{int(round(dur * 1000)):06d}_{hsrc.stem}.mov"
        fades = []
        if fi > 0:
            fades.append(f"fade=t=in:st=0:d={fi}:alpha=1")
        if fo > 0:
            fades.append(f"fade=t=out:st={max(0.0, dur - fo):.3f}:d={fo}:alpha=1")
        fc = (f"color=c=black@0.0:s={cw}x{chh}:r={fps}:d={dur:.3f},format=yuva444p[bg];"
              f"[1:v]scale={int(h['w'])}:{int(h['h'])}:flags=lanczos,setsar=1,format=yuva444p[g];"
              f"[bg][g]overlay={ox}:{oy}:eof_action=repeat[t];[0:v]format=yuva444p[c];"
              f"[t][c]overlay=0:0:shortest=1,setsar=1" + ("," + ",".join(fades) if fades else "") + "[w]")
        if not (out.exists() and out.stat().st_size > 0 and out.stat().st_mtime > max(hsrc.stat().st_mtime, csrc.stat().st_mtime)):
            jobs.append(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", str(fps), "-t", f"{dur:.3f}", "-i", str(csrc),
                         "-ss", f"{t_in:.3f}", "-t", f"{dur + 0.2:.3f}", "-i", str(hsrc), "-filter_complex", fc, "-map", "[w]",
                         "-t", f"{dur:.3f}", "-an", "-c:v", "prores_ks", "-profile:v", "4", "-pix_fmt", "yuva444p10le",
                         "-alpha_bits", "8", "-qscale:v", "9", "-vendor", "apl0", str(out)])
        c["src"], c["in"] = str(out), 0.0
        for k in ("kf_x", "kf_y", "alpha_in", "alpha_out"):
            c.pop(k, None)
        n += 1
    hb["items"] = keep_host
    if jobs:
        out_dir.mkdir(parents=True, exist_ok=True)
        with ThreadPoolExecutor(max(1, workers("video"))) as ex:
            for r in ex.map(run, jobs):
                if getattr(r, "returncode", 0):
                    raise SystemExit(f"window bake failed: {getattr(r, 'stderr', '')[-400:]}")
    print(f"desk window: {n} appearance(s) baked as Glenn+chrome .mov ({len(jobs)} rendered), {len(keep_host)} host item(s) kept")


def cut_host_items(tl, resolve, ep):
    """Give every item on a host_* track its own clip that starts at 0 (edit/host_cuts/), like the base shots.

    CapCut 9.7 (owner, 12 Nov 2026): Glenn's window items that started minutes into the 10-minute host file came out
    empty, while keyframed items starting at 0 of their file (chrome stills, base shots) were fine. Keyframe times seem
    to be read against the source clock there, so a fade or slide left Glenn invisible or off screen for the whole item.
    One short clip per item, in point 0, removes that dependency (and any shared-material effect)."""
    from concurrent.futures import ThreadPoolExecutor
    from enc import h264, run, workers
    jobs = []
    out_dir = ep / "edit" / "host_cuts"
    for tr in tl.get("tracks", []):
        if not str(tr.get("name", "")).startswith("host"):
            continue
        for it in tr.get("items", []):
            src = resolve(it["src"])
            if src is None or src.suffix.lower() not in (".mp4", ".mov") or float(it.get("in", 0)) < 0.005:
                continue
            t_in, dur = float(it["in"]), float(it["dur"])
            out = out_dir / f"{src.stem}_{int(round(t_in * 1000)):07d}_{int(round(dur * 1000)):06d}.mp4"
            if not (out.exists() and out.stat().st_size > 0 and out.stat().st_mtime > src.stat().st_mtime):
                jobs.append(["ffmpeg", "-v", "error", "-y", "-ss", f"{t_in:.3f}", "-i", str(src), "-t", f"{dur + 0.2:.3f}",
                             "-vf", "setsar=1", "-an", *h264("inter"), "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)])
            it["src"], it["in"] = str(out), 0.0
    if jobs:
        out_dir.mkdir(parents=True, exist_ok=True)
        with ThreadPoolExecutor(workers("video")) as ex:
            for r in ex.map(lambda j: run(j), jobs):
                if getattr(r, "returncode", 0):
                    raise SystemExit(f"host cut failed: {getattr(r, 'stderr', '')[-400:]}")
    print(f"host items: {len(jobs)} clip(s) cut to edit/host_cuts (every host item now starts at 0 of its own file)")


def _read_json(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


if __name__ == "__main__":
    main()
