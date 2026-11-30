"""Review the original X files acquired for the November 26 eyewitness edit."""
from pathlib import Path
from io import BytesIO
import json, subprocess
from PIL import Image, ImageDraw

here = Path(__file__).resolve().parent
root = here.parents[1]
rows = []
for folder in sorted((root / "episodes").glob("2026-11-26-iwn-*/clips/root-eyewitness")):
    for meta_file in sorted(folder.glob("*.info.json")):
        if "Mike_Eva" in meta_file.name:
            continue
        clip = meta_file.with_suffix("").with_suffix(".mp4")
        if clip.exists():
            meta = json.loads(meta_file.read_bytes())
            rows.append((clip, meta))
img = Image.new("RGB", (800, 130 * len(rows)), "#17202c")
draw = ImageDraw.Draw(img)
for i, (clip, meta) in enumerate(rows):
    duration = float(meta["duration"])
    for j, fraction in enumerate((.15, .48, .82)):
        data = subprocess.check_output(["ffmpeg", "-loglevel", "error", "-threads", "1", "-ss", str(duration*fraction),
            "-i", str(clip), "-frames:v", "1", "-vf", "scale=260:98:force_original_aspect_ratio=decrease,pad=260:98:(ow-iw)/2:(oh-ih)/2",
            "-threads", "1", "-f", "image2pipe", "-c:v", "mjpeg", "-"])
        img.paste(Image.open(BytesIO(data)), (8+j*262, 6+i*130))
    draw.text((8, i*130+108), f'{meta.get("uploader","")} | {duration:.1f}s | {clip.stem}', fill="white")
img.save(here / "social-review.jpg", quality=90)
