# Carver Weather Desk: production workflow

For field footage, follow the November 26 owner direction in the repo’s `AGENTS.md`. Find the original on-scene recordings and preserve their sound during Glenn’s field breaks. When the brief calls for eyewitness-only footage, use creator originals for every field shot.

The channel is **Carver Weather Desk** (@CarverWeatherDesk). The host is **Glenn Carver**, an AI avatar the owner renders in HeyGen.
- Coverage: US weather events now, global later. English only, no Spanish edition for now.
- Reference channel: youtube.com/@WaltMercerReport. Studied 4 Nov 2026; findings are in `docs/script-guide.md` §1.
- Titles and thumbnails: to be decided with the owner later.

## The flow (owner, 4 Nov 2026)

1. **The owner** gives the idea or topic of the video, sometimes with clips or links.
2. **I** research it, scout footage, and write **ONE HeyGen script**: `script/heygen_paste.txt`.
   - I also paste it in the reply, ready to copy.
   - There are no part files and no extra instructions.
3. **The owner** renders it later as **one continuous HeyGen video** of Glenn. HeyGen's voice is the final voiceover. They send the video, which I save as `host/glenn_raw.mp4`.
4. **I** create the video as a **CapCut draft only** (owner, 6 Nov 2026: no final MP4 render; the owner exports from CapCut).

**November 25, 2026 owner update. Every finished video runs 10:00–12:00.** Count the recorded host, field breaks and end screen together. Verify the installed CapCut timeline duration. Deliver the editable draft.

**Glenn’s HeyGen narration must fit within 5:00** (owner, November 26, 2026). Match the November 25 parade episode for length. Its 832-word script rendered at 4:25.36. Aim for about 820 words and check the estimate against that recorded pace before handoff. Use event footage and audible field breaks to reach the finished 10:00–12:00 runtime. Check Glenn’s actual duration when the HeyGen render arrives.

## Steps

### Episode design rotation

Starting with the episode after the November 25 parade report, rotate through the following six designs in order. At intake, run `python pipeline/designs.py` from the Carver directory. Copy its `design_number` line into the YAML header of the new episode’s `script/script.md`. Keep the number across revisions of that episode. Episode seven returns to the first design. The planner selects the matching Desk Window transitions. Use the row below to write Glenn’s opening and payoff and to storyboard the main graphic.

| Design | How Glenn tells the story | What moves on screen |
|---|---|---|
| Forecast clock | Open on the hour a decision has to be made. Work through arrival, peak and improvement. Close by answering when the window opens again. | A horizontal time bar advances between three local-time labels. Cut to matching field footage as each label lights. Slide the desk window in from the edge. |
| Field report | Open on one verified observation. Let an eyewitness or agency clip be heard, identify when and where it was recorded, then explain what that observation means for the forecast. Return to the same location at the end. | Start on the recorded scene with Glenn in the desk window. Reveal place and time in two beats, then pull back to a locator map. The window rises back into frame after the field break. |
| Route briefing | Follow one real journey from origin through the exposed stretch to the destination. Answer when conditions change along the way. | Trace the route between labeled stops. Pause on the affected crossing or pass, cut to its footage, then resume the trace. Use lateral slides for movement along the route. |
| The deciding number | Start with a verified threshold and the local decision it controls. Explain the units, compare a timestamped reading or forecast, and say who makes the call. | Draw a fixed threshold line on a gauge, then reveal separate observed and forecast markers. Use a blinds reveal for the comparison and hold the completed scale for reading. |
| Two places | Open with one practical question in two named places. Give each place the same comparison, then explain why timing or impacts diverge. | Open two labeled panels with a doors transition. Use matching axes, units and local-time labels. Expand one panel for field footage, then reunite the pair for the takeaway. |
| Forecast update | Start with what changed since a dated advisory. Explain the evidence for the change, what is still uncertain and what the next official update can resolve. | Reveal the earlier advisory first, then the newer issue time. Highlight only the changed area, time or value. Use the radar sweep to introduce the evidence. |

Choose the local example before writing the hook. If an episode lacks a numeric threshold, use a documented decision point for that graphic. When an advisory is unchanged, compare the forecast with a new timestamped observation. Use the Carver brand kit, Glenn’s Desk Window, and the channel’s existing label and type styles for all six.

**Subscribe timing.** Give the spoken ask a reason tied to the opening question, such as the next tide reading or a road reopening update. Target **1:30–2:30** on the edited timeline. Anchor the card to Glenn’s actual subscribe words. Verify that the spoken ask and its animation both finish **before 3:00** in the installed draft, counting the intro, interviews and field breaks. If an insert pushes the ask late, place that insert after the ask and recheck.

1. **Intake.** Confirm the channel first: the "IWN or Carver?" question in the IWN repo's `AGENTS.md`. Then confirm the story and the owner's links. Create `episodes/YYYY-MM-DD-slug/` with `research/ script/ clips/ graphics/ host/ edit/ exports/ delivery/`.
2. **Research and footage, in parallel and time-boxed.** Same rules as IWN `worflow.md` §4–6:
   - a fact agent (about 15 min)
   - a footage scout covering X, local news and agency feeds (about 25 min)
   - the owner's links, each checked for place and date
   - every viral clip checked for an older original
   - topic-sheet numbers verified; they are usually wrong
   Output: `research/facts.csv` (an ID, source and time for every number) and `research/sources.csv`.
   - **Viewer reports, from episode 2 on.** These feed the inbox-callback beat (`docs/script-guide.md` §6).
     - Pull the comments of the previous Carver upload: `yt-dlp --write-comments --skip-download <url>`.
     - Pick at most one real report that fits this story: a handle, a town and what they saw.
     - Save it in `research/viewer_reports.md`. Never invent or embellish one.
3. **Script.** Follow `docs/script-guide.md` exactly. That covers the 12-section, 12:00-max structure, Glenn's voice, the TTS rules and the two open loops. Allow at most 2 full-host moments, none before 2:30; the sign-off runs over the end screen.
   - Write `script/script.md`, the master. Each section has `layout`, `strap`, `ticker`, `visual`, `facts`, `cue` and `spoken`.
   - Run `python pipeline/script_tools.py build <ep>`. It writes the ONE script, `heygen_paste.txt`, plus `sections.json`, and fails if the estimated video runs over 12:00.
   - Add new hard names to `docs/pronunciation-glossary.csv`. The owner enters them in HeyGen's Brand Glossary.
   - **CTA beats** (owner, 6 Nov: "more subs and engagement, but not typical"). Follow guide §6:
     - desk report (S02)
     - inbox callback (S04, when one fits)
     - pinned list (S06)
     - share to one person (S08)
     - early subscribe for the next update, timed on the edited clock as described above
     - question of the day + watch next (S12)

     Each has its `cta:` kind and `cta_copy` card. A pinned beat needs `pinned_comment:`, which the build writes to `script/pinned_comment.txt`. The lint checks the beat plan and the spacing.
   - Give the owner the one script, both as the file and pasted in the reply.
4. **While the owner renders HeyGen:**
   - Build the footage library and trim clips.
   - Build map, radar and satellite cards in Carver style (`pipeline/goes_px.py` places cities on GOES CONUS frames).
   - Build headline straps, ticker copy and CTA copy from `script.md`.
5. **HeyGen video in** (`host/glenn_raw.mp4`):
   1. Align with faster-whisper word timestamps and the guide's §5.3 cues. Output: `edit/section_times.json`.
   2. Matte the host if the chosen frame style needs a cut-out.
   3. Plan the timeline: layout per section, cards at their spoken hand-off words, breaks only at section ends.
6. **Compose and render.** Layer order:
   - footage or card base
   - host (box, cut-out or full)
   - strap, ticker and bug
   - CTAs
   - intro sting at the name line, and outro / end screen
   Build the CapCut draft. Do not render the final MP4 (owner, 6 Nov 2026); `compose.py` is only for a render the owner asks for.
7. **QC.** Watch these points:
   - every section start
   - each full-host moment
   - each card hand-off
   - the ticker spelling
   - no source credits on screen (owner's choice)
   - no Thai or other placeholder footage left in
   Then make a contact sheet per shot.
8. **Delivery.** Report the CapCut draft name, and put the upload copy (`youtube.md`) in `delivery/`, plus `pinned_comment.txt` when the script has a pinned beat. The owner pins that comment right after upload, because the script tells viewers it's there. The upload copy format follows once titles are decided.

## Screen layout rules (brand kit: `brand-kit/`)

- **Host frame.** Owner's pick (4 Nov 2026): **A, Desk Window**, a rectangle with **no labels**.
  - The owner's edit: no "WEATHER DESK" tag and no "GLENN CARVER | REPORTING" chip.
  - The circle (C) is rejected, and B is not used. **Not full-screen at the start**, and full-screen rarely: at most 3 moments per episode, each ≤ 30 s (guide §3). The closing full-host sign-off becomes the **end screen**.
- **The window comes and goes, and changes look** (owner, 6 Nov 2026). It is not on screen all the time: on for a while, off, on again. All of this is in `pipeline/host_box.py`, and `plan_edit.py` schedules it automatically.
  - The looks:
    - **main**: 640×360, head to upper chest (crop 4.6× face width). It is the most common look, about 40%.
      - It was 720×405 with a head-to-waist crop until 6 Nov. The owner then asked for it "a little smaller", and next "a little cropped so his hands don't show when he is talking".
      - A, B and C then moved one step down each, in both size and crop, so main stays the biggest and widest.
    - **A**: 608×342, head, collar and tie knot (4.2×).
    - **B**: 576×324, head and shoulders (3.8×).
    - **C**: 544×306, head and the top of the shoulders (3.5×).
    - Every look crops above the hands, and so does the end-screen frame.
    - Full-host moments still show the whole HeyGen frame.
  - The positions:
    - **TR**: top right, 40 px margins. This is the default.
    - **TL**: top left at y 128, under the bug.
    - **BR**: bottom right, 28 px above the ticker.
  - The rhythm:
    - The video opens on main TR.
    - Each section opens with the window ON for at least 5 s.
    - After that it alternates: ON for 10–17 s, OFF for 7–13 s.
    - No appearance is shorter than 5 s, and no gap shorter than 4 s.
  - Every card or map lands full-frame first: the window is OFF for the card's first 5 s. Over a card the window only appears TR, because cards keep that corner clear. TL and BR are used over footage only.
  - CTAs sit under main TR, so the window is ON as main TR for every CTA.
  - The window never switches during the intro sting or within 0.8 s of a layout wipe.
  - **Transitions** (owner, 6 Nov: "I like the animation, add other animations too"). Each appearance gets one transition, used for both its on and its off. They rotate in a fixed order (`host_box.FX` / `FX_SEQ`):
    - **panel** is the original skewed sweep, about 30% of transitions.
    - **radar**: a radar-scope disc with a rotating beam, plus a ping sound.
    - **doors**: navy doors with crimson edges and an emblem flash.
    - **blinds**: six slats.
    - **slide**: the window slides in from the nearest screen edge.
    - **rise**: the window fades in while rising, plus a tick sound.
  - How they render:
    - Panel, radar, doors and blinds are 0.6 s alpha overlays, one per window size (`brand-kit/motion/box_<fx>_<look>.mov`). Each fully covers the window from 0.25 to 0.35 s.
    - Slide and rise are position and opacity keyframes on the host item and its chrome item. `compose.py` renders them with `kf_x`, `kf_y`, `alpha_in` and `alpha_out`; `build_capcut.py` writes CapCut keyframes.
  - Preview reel of all six: `brand-kit/styleframes/host-box-2026-11-06/CWD_window-transitions-preview.mp4`.
  - `plan_report.txt` lists every appearance under "desk window".
- **Keep-clear zones.**
  - The host's corner is reserved: x ≥ 1130, y ≤ 475. Every look at TR fits inside it.
  - CTA cards sit 22 px under main TR, at the same left edge and width: x 1240, y 422, 640 wide (`host_box.cta_rect`).
  - The bottom 66 px is the ticker, with the strap and legend just above it.
  - Map cards keep their key places out of those zones.
- **Headline strap.** One line, ≤ 40 characters. The subline carries the numbers. The kicker is `WEATHER ALERT | DEVELOPING | FORECAST | AFTERMATH` plus the location.
- **Ticker.** "THE LATEST", 2–4 items from `script.md`. The right block reads `UPDATED <time> ET`, the as-of time, never a live clock.
- **Bug.** Top left, the white emblem and wordmark.

## Pipeline (`pipeline/`): run order for an episode

All commands run from `carver-weather-desk/pipeline/`, with `<ep>` = `../episodes/<YYYY-MM-DD-slug>`.

| # | Command | Output |
|---|---|---|
| 1 | `python script_tools.py build <ep>` (lint; fails if the estimated video is over 12:00; `--demo` relaxes the template checks) | `script/heygen_paste.txt` (ONE script for HeyGen), `sections.json` |
| 2 | The owner renders HeyGen. Save it as `host/glenn_raw.mp4` | |
| 3 | `python prep_host.py <ep>` (about 1 min) | `vo.wav` (-16 LUFS) and `host_meta.json`, with the face-placed crop box of every window look and the end screen. No video copies (11 Nov 2026): CapCut crops Glenn straight from `glenn_raw.mp4`. `--encode` brings back the old `host_*.mp4` copies |
| 4 | `python align_host.py <ep>` (faster-whisper word times + script matching, expect > 90% matched) | `edit/align.json`: section starts and every `@ "anchor"` time |
| 5 | Write card specs `graphics/cards/<id>.json` (format: `docs/cards.md`). Use `"at_words": "<spoken words>"` and the planner turns each into a time | |
| 6 | `python plan_edit.py <ep> --render` (cards 2 at a time, longest first; unchanged cards are skipped, `--force` renders all) | `edit/timeline.json`, plus rendered cards, straps, chips, CTAs, supers, ticker and base shots; `edit/plan_report.txt` lists shots and warnings |
| 7 | *Skipped by default (owner, 6 Nov 2026: CapCut draft only).* `python compose.py <ep> --sheet` only if the owner asks for an MP4 | `exports/<name>.mp4` + `_qc.jpg` |
| 8 | `python build_capcut.py <ep>` (`--name …_v2` if the draft is open in CapCut) | CapCut draft `<name>` in the CapCut drafts folder |

**Brand motion kit** (re-render only after design changes): `python make_brand_motion.py`. It produces:
- `brand-kit/motion/`: the wipes (one box wipe per window look), the 4.2 s sting, and the end-screen background and foreground
- `brand-kit/graphics/`: the bug, the window chrome (one per look) and the end plate
- `brand-kit/sfx/`
- `--preview` gives stills instead
- `--box` re-renders only the window chrome and wipes, after a change to `host_box.PRESETS`

**Demo (pipeline test, fictional, never upload):** `episodes/0000-00-00-pipeline-demo`. The footage is the Phuket flood clips as placeholders, and the voice is an edge-tts stand-in for HeyGen (`prep_host.py --standin`).

**Gotchas:**
- **This PC has no NVIDIA GPU** (checked 11 Nov 2026): an i7-1165G7 laptop, 4 cores, Intel Iris Xe. Before that day the pipeline assumed an RTX 4050, so everything ran on the CPU, about 25 heavy jobs ran at once, and a build took about 1 h 45 min while freezing the PC.
  - `pipeline/enc.py` now picks Intel Quick Sync for video, runs every script below normal priority, caps parallel jobs, and lets Chromium draw on the GPU. Details are in the README's Setup section.
  - Before adding parallel work, use `enc.workers()`, never `os.cpu_count()`.
- OpenCV 5 has no Haar cascades. `prep_host` uses YuNet (`pipeline/models/face_detection_yunet_2023mar.onnx`).
- faster-whisper uses an NVIDIA GPU only if there is one, through the pip wheels `nvidia-cublas-cu12` + `nvidia-cudnn-cu12` (`align_host` adds their DLL folders itself). This PC has none.
  - On the CPU, `align_host` runs `medium.en` greedy: about 4 min for 9:30 of voice, down from 13 min with beam 5 (tested 11 Nov 2026).
  - `small.en` was faster but missed sentence starts by up to 0.65 s, which is too loose for card hand-offs.
- **Empty Desk Window in CapCut 9.7 (owner, 11-12 Nov 2026).** After the owner's CapCut update (6.7 -> 9.7.1), Glenn's window showed its frame with no Glenn inside, plus a thin line across the screen. It happened with CapCut crops of `glenn_raw.mp4` (PNW, 11 Nov) and again with the pre-cut `host_box*.mp4` copies (Storm Charles, 12 Nov). Likely cause: the pre-cut copies had non-square pixels (SAR 1233:1232 and similar, from scaling a 1370x770 crop to 640x360); every layer that rendered had square pixels. `prep_host.py` now adds `setsar=1`, and `build_capcut.py` warns about any non-square `.mp4`. Keep `python prep_host.py <ep> --encode` (pre-cut copies, no CapCut crops). After `build_capcut.py`, check there is no non-square warning and that `host_box` items point at `host_box*.mp4`. To fix an old file without re-encoding: `ffmpeg -i IN -c copy -aspect 16:9 -bsf:v h264_metadata=sample_aspect_ratio=1/1 OUT`. **Second cause, found the same day:** CapCut 9.7 still showed empty windows on the keyframed (slide/rise/fade) Glenn items. Those items started minutes into the 10-minute host file, while every keyframed item that worked starts at 0 of its own file. `build_capcut.py` now cuts each host item into its own clip in `edit/host_cuts/` (in point 0, frame-exact), so check its "host items: N clip(s) cut" line. **Final fix, confirmed by the owner 12 Nov:** v3 still failed (empty frames, and Glenn flicking between two boxes). `build_capcut.py` now bakes every Desk Window appearance into one transparent ProRes 4444 `.mov` (Glenn + chrome + 0.3 s fades, in `edit/windows/`, about 1.2 GB per episode) on the chrome track. Only the end screen keeps a separate Glenn item. Slides and rises are now fades. `CARVER_SPLIT_WINDOW=1` restores the old separate layers.
- **Stale base shots (12 Nov 2026).** `build_base.py` skips any `edit/base/bNNN.mp4` that already exists, but the numbers are reassigned whenever the plan changes. After changing `visual:` lines and re-planning, delete `edit/base/*.mp4` first, or `build_capcut.py` warns that items run past the end of their files and the shots are wrong.
- On Windows, `ProcessPoolExecutor` can't start from a stdin script. Run multiprocessing code from a .py file.
- CapCut's bottom track is magnetic. `build_capcut.py` adds a `canvas` track whenever `base` has gaps.
- Timeline items on one track must not overlap by even one frame. The CapCut builder refuses them, so keep durations frame-quantized.

## Pipeline files (`pipeline/`)



**Built:**
- `render_html.py`: renders an HTML/CSS page to PNG, or a seeked animation to ProRes 4444 alpha or MP4.
- `goes_px.py`: GOES-19 CONUS lat/lon to pixel.

**Next:**
- script lint and paste-file generator
- `align_host.py`
- host matting (if style B)
- strap, ticker, bug and CTA motion
- intro/outro stings and section transitions
- Carver card templates
- `compose.py` and the CapCut draft builder

**Reused from IWN by copying, with the origin noted in each file:** footage prep, radar, satellite and zoom tools. Never edit IWN files (outside `carver-weather-desk/`) for Carver.
