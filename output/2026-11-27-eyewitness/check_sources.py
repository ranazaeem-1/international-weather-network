"""Build contact sheets from downloaded Facebook originals for the two IWN edits."""
from pathlib import Path
import subprocess
import json
import io
from PIL import Image, ImageDraw

root = Path(__file__).resolve().parents[2]
for topic, folder in (("noreaster-pier", "root-social"), ("westport-island", "originals")):
    episode = root / "episodes" / ("2026-11-27-iwn-" + topic)
    sheets = []
    for record in sorted((episode / "clips" / folder).glob("*.info.json")):
        name = record.name.removesuffix(".info.json")
        if topic == "westport-island" and not name.startswith("FB_"):
            continue
        path = record.with_name(name + ".mp4")
        if not path.is_file():
            continue
        meta = json.loads(record.read_bytes())
        info = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)]))
        duration = float(info["format"]["duration"])
        stream = next(s for s in info["streams"] if s["codec_type"] == "video")
        audio = any(s["codec_type"] == "audio" for s in info["streams"])
        row = Image.new("RGB", (960, 158), "#172331")
        for i, fraction in enumerate((.12, .38, .64, .89)):
            frame = subprocess.check_output(["ffmpeg", "-v", "error", "-threads", "1", "-ss", str(duration*fraction), "-i", str(path), "-frames:v", "1", "-vf", "scale=240:130:force_original_aspect_ratio=decrease,pad=240:130:(ow-iw)/2:(oh-ih)/2", "-threads", "1", "-f", "image2pipe", "-c:v", "mjpeg", "-"])
            row.paste(Image.open(io.BytesIO(frame)), (240*i, 0))
        label = f"{meta.get('uploader')} | uploaded {meta.get('upload_date')} | {duration:.1f}s | {stream['width']}x{stream['height']} | audio {audio} | {name}"
        ImageDraw.Draw(row).text((8, 135), label, fill="white")
        print(label, flush=True)
        sheets.append(row)
    if sheets:
        sheet = Image.new("RGB", (960, len(sheets)*158))
        for ix, row in enumerate(sheets):
            sheet.paste(row, (0, ix*158))
        sheet.save(episode / "research/eyewitness-review.jpg", quality=88)
