# Carver Weather Desk

Pipeline for the YouTube weather-news channel **Carver Weather Desk** (@CarverWeatherDesk).

- **Host:** Glenn Carver, an AI avatar rendered in HeyGen.
- **Separate from IWN** (`../worflow.md`). The two channels share only research, footage sourcing and weather-data tools.

## How an episode is made

1. **The owner** gives a topic, sometimes with clips.
2. **Research, footage and script.** We research it, scout footage and write **ONE HeyGen script** (`script/heygen_paste.txt`). The finished video is **12:00 at most**.
3. **The owner** renders it in HeyGen as one continuous video, saved as `episodes/<ep>/host/glenn_raw.mp4`.
4. **The pipeline** builds the finished MP4 and an editable CapCut draft.

Where to find the rules:
- Full process: [workflow.md](workflow.md)
- Script rules: [docs/script-guide.md](docs/script-guide.md)
- Card specs: [docs/cards.md](docs/cards.md)
- Edit formats: [docs/timeline-schema.md](docs/timeline-schema.md)

## Setup (once per machine)

- **System:** Windows 10/11, Python 3.11+, and `ffmpeg` on PATH. Use a full build with `libx264`, `h264_qsv` and `prores_ks`.
  - The production PC (checked 11 Nov 2026) is an i7-1165G7 laptop: 4 cores, Intel Iris Xe graphics, **no NVIDIA GPU**.
  - Video encoder (`pipeline/enc.py`): NVIDIA NVENC if present, else **Intel Quick Sync** (`h264_qsv`, used on this PC), else libx264. A failed hardware encode retries on libx264.
  - `CARVER_ENCODER=cpu|qsv|nvenc` forces one.
- **Machine load (11 Nov 2026).** Before these settings, a build took about 1 h 45 min of a maxed-out CPU and froze the PC: about 25 heavy jobs ran at once, all on the CPU.
  - Every script runs below normal priority, so the PC stays usable (`CARVER_PRIORITY=normal` turns this off).
  - Parallel jobs are capped: video jobs get cores − 1, browser jobs half the cores (3 and 2 here). `CARVER_WORKERS=N` overrides.
  - The headless Chromium that draws cards and overlays uses the GPU, about 1.5× faster. `CARVER_CHROME_GPU=0` turns it off.
- **Install:**
  - `pip install -r requirements.txt`
  - `python -m playwright install chromium`
- **GPU speech sync (optional, NVIDIA only):** `pip install nvidia-cublas-cu12 "nvidia-cudnn-cu12>=9,<10"`.
  - Without an NVIDIA GPU, `align_host.py` runs `medium.en` greedy on the CPU: about 4 min for a 9:30 voice.
- **Brand kit, once:** `python pipeline/make_brand_motion.py`.
  - It renders `brand-kit/graphics`, `brand-kit/motion` and `brand-kit/sfx` in about 3 minutes.
  - These are generated files and are not in git.
- **CapCut desktop:** drafts are written to `%LOCALAPPDATA%\CapCut\User Data\Projects\com.lveditor.draft`.

## Per episode (run from `pipeline/`, `<ep>` = `../episodes/<YYYY-MM-DD-slug>`)

```
python script_tools.py build <ep>        # lint + the ONE HeyGen script (fails over 12:00)
# owner renders HeyGen -> <ep>/host/glenn_raw.mp4
python prep_host.py <ep>                 # face crop boxes + voice at -16 LUFS (about 1 min; no video copies)
python align_host.py <ep>                # word-level sync of the script to Glenn's voice
#   write card specs in <ep>/graphics/cards/<id>.json (docs/cards.md)
python plan_edit.py <ep> --render        # timeline + cards, straps, CTAs, ticker, base shots
python build_capcut.py <ep>              # CapCut draft (same timeline); CapCut crops Glenn from glenn_raw.mp4
python compose.py <ep> --sheet           # only if the owner asks for an MP4 (default delivery is the CapCut draft)
```

## Not in git

- `episodes/`: footage, HeyGen renders and exports stay local.
- `brand-kit/graphics`, `motion` and `sfx`: regenerate them with `make_brand_motion.py`.
- Review renders (`brand-kit/styleframes`, `brand-kit/logo`) and Glenn's source photos.
- The YuNet face model: `prep_host.py` downloads it on first use.
