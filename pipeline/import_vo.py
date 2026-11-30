"""Import the owner's HeyGen voiceover (one audio file + one SRT) and split it per chapter (17 Nov 2026).

Since 17 Nov 2026 IWN narration is recorded by the owner in HeyGen from script/heygen_paste.txt, instead of
make_narration.py / edge-tts. This script replaces make_narration.py and writes the same outputs:
  audio/narration/{seg}_0.mp3 + {seg}_0.srt  (one part per chapter) and audio/narration/manifest.json

How the cuts are found (tested on the first HeyGen VO, 17 Nov 2026):
  1. Script paragraphs (## S01 ... in script/narration.md) are aligned to the SRT words (difflib on normalised
     words): this decides which paragraph every SRT word belongs to.
  2. HeyGen's SRT times drift up to ~1 s from the speech, so word times come from faster-whisper (small.en,
     word timestamps, about 1.5 min for 7 min of VO, cached as <audio>.words.json). SRT words are aligned to the
     whisper words; unmatched words are interpolated. Without faster-whisper the SRT times are used (rougher).
  3. Each cut goes in the middle of the longest quiet run (under -40 dBFS on the decoded waveform) between the
     previous paragraph's last word and the next paragraph's first word.
  4. Cues keep HeyGen's text and line grouping, re-timed to the whisper word times and to their segment; a cue
     that straddles a cut is split at the paragraph boundary.
It also writes audio/narration/cuts.json and cuts.png (waveform around each cut) for checking.

Usage (from the episode's project/ folder):
  python import_vo.py <vo audio (mp3/mp4/wav)> <vo.srt>
  python import_vo.py               # uses audio/vo/vo.* and audio/vo/vo.srt
"""
import difflib, json, re, subprocess, sys, wave
from pathlib import Path

EP = Path(__file__).resolve().parents[1]
SCRIPT = EP / "script" / "narration.md"
OUT = EP / "audio" / "narration"
SR = 16000
WIN = 0.03          # energy frame, seconds
PAD = 0.08          # the pause search may reach this far into the neighbouring words, seconds
QUIET = 330         # int16 RMS, about -40 dBFS


def norm(w):
    w = w.lower().replace("’", "'")
    return re.sub(r"[^a-z0-9']", "", w)


def ts(s):
    h, m, rest = s.strip().split(":")
    sec, ms = rest.replace(".", ",").split(",")
    return int(h) * 3600 + int(m) * 60 + int(sec) + int(ms) / 1000


def fmt(t):
    t = max(0.0, t)
    ms = int(round(t * 1000))
    return "%02d:%02d:%02d,%03d" % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)


def read_srt(p):
    cues = []
    for block in re.split(r"\n\s*\n", Path(p).read_text(encoding="utf-8-sig").strip()):
        lines = [l for l in block.splitlines() if l.strip()]
        i = next((k for k, l in enumerate(lines) if "-->" in l), None)
        if i is None:
            continue
        a, b = lines[i].split("-->")
        cues.append({"start": ts(a), "end": ts(b), "text": " ".join(lines[i + 1:]).strip()})
    return cues


def segments():
    text = SCRIPT.read_text(encoding="utf8")
    for block in re.split(r"\n## ", text)[1:]:
        lines = block.split("\n")
        seg_id = lines[0].split(" ")[0]
        title = lines[0].split("—", 1)[1].split("[")[0].strip() if "—" in lines[0] else lines[0]
        body = [l for l in lines[1:] if l.strip() and not l.startswith("Clips:") and not l.startswith("---")]
        yield seg_id, title, " ".join(body)


def cue_words(cues):
    """Every word of every cue with an estimated start/end (cue time spread over characters)."""
    words = []
    for ci, c in enumerate(cues):
        toks = c["text"].split()
        total = sum(len(t) + 1 for t in toks) or 1
        t, dur = c["start"], c["end"] - c["start"]
        for tok in toks:
            d = dur * (len(tok) + 1) / total
            words.append({"w": tok, "n": norm(tok), "start": t, "end": t + d, "cue": ci})
            t += d
    return words


def decode(audio):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(audio), "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    import array
    a = array.array("h"); a.frombytes(raw)
    return a


def energy(samples, t0, t1):
    i0, i1 = max(0, int(t0 * SR)), min(len(samples), int(t1 * SR))
    if i1 <= i0:
        return 1e18
    seg = samples[i0:i1]
    return sum(x * x for x in seg[::4]) / max(1, len(seg[::4]))


def best_pause(samples, lo, hi, est):
    """Cut point inside the longest quiet run in [lo, hi] (frames under -40 dBFS); ties go to the run nearest est.
    Falls back to the quietest frame. Returns (time, rms at that time)."""
    frames, t = [], lo
    while t + WIN <= hi:
        frames.append((t + WIN / 2, energy(samples, t, t + WIN) ** 0.5))
        t += 0.01
    if not frames:
        return est, 0.0
    runs, cur = [], []
    for f in frames:
        if f[1] < QUIET:
            cur.append(f)
        elif cur:
            runs.append(cur); cur = []
    if cur:
        runs.append(cur)
    if runs:
        run = max(runs, key=lambda r: (round(len(r) / 5), -abs(r[len(r) // 2][0] - est)))
        mid = run[len(run) // 2]
        return mid[0], mid[1]
    return min(frames, key=lambda f: f[1])


def whisper_words(audio):
    cache = Path(str(audio) + ".words.json")
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf8"))
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        print("faster-whisper not installed: using SRT times (cuts may need checking)")
        return None
    print("whisper word timestamps (small.en)...", flush=True)
    m = WhisperModel("small.en", device="cpu", compute_type="int8")
    segs, _ = m.transcribe(str(audio), word_timestamps=True, beam_size=1, vad_filter=False)
    ww = [{"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)} for sg in segs for w in sg.words]
    cache.write_text(json.dumps(ww), encoding="utf8")
    return ww


def retime(words, ww):
    """Give SRT words whisper times; interpolate the ones whisper heard differently. Returns share matched."""
    sm = difflib.SequenceMatcher(None, [w["n"] for w in words], [norm(x["w"]) for x in ww], autojunk=False)
    hit = {}
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            hit[a + k] = ww[b + k]
    for i, w in enumerate(words):
        if i in hit:
            w["start"], w["end"], w["timed"] = hit[i]["s"], hit[i]["e"], True
    timed = [i for i, w in enumerate(words) if w.get("timed")]
    for i, w in enumerate(words):
        if w.get("timed"):
            continue
        p = max((j for j in timed if j < i), default=None)
        q = min((j for j in timed if j > i), default=None)
        if p is not None and q is not None:
            t0, t1 = words[p]["end"], words[q]["start"]
            f0, f1 = (i - p) / (q - p), (i - p + 1) / (q - p)
            w["start"], w["end"] = t0 + (t1 - t0) * f0, t0 + (t1 - t0) * f1
    return len(hit) / max(1, len(words))


def main():
    if len(sys.argv) >= 3:
        audio, srt = Path(sys.argv[1]), Path(sys.argv[2])
    else:
        vo = EP / "audio" / "vo"
        audio = next(p for p in sorted(vo.glob("vo.*")) if p.suffix.lower() != ".srt")
        srt = vo / "vo.srt"
    cues = read_srt(srt)
    segs = list(segments())
    words = cue_words(cues)
    ww = whisper_words(audio)
    if ww:
        print(f"whisper timing for {retime(words, ww):.1%} of SRT words")
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(audio)]).strip())

    # 2. align script words to SRT words
    script_words, owner = [], []
    for si, (_, _, body) in enumerate(segs):
        for tok in body.split():
            if norm(tok):
                script_words.append(norm(tok)); owner.append(si)
    srt_norm = [w["n"] for w in words]
    sm = difflib.SequenceMatcher(None, script_words, srt_norm, autojunk=False)
    s2t = {}
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            s2t[a + k] = b + k
    matched = len(s2t) / max(1, len(script_words))
    print(f"aligned {len(s2t)}/{len(script_words)} script words ({matched:.1%}) to {len(words)} SRT words")
    if matched < 0.85:
        raise SystemExit("SRT does not match the script (under 85% of words aligned): check that the VO was made from script/heygen_paste.txt")

    t2seg = {}
    for i, j in s2t.items():
        t2seg[j] = owner[i]
    last = 0
    for j in range(len(words)):      # unmatched SRT words inherit the previous word's paragraph
        last = t2seg.setdefault(j, last)
    for j, w in enumerate(words):
        w["seg"] = t2seg[j]

    first_srt = []   # index of the first SRT word of each segment
    for si in range(len(segs)):
        idx = [s2t[i] for i, o in enumerate(owner) if o == si and i in s2t]
        if not idx:
            raise SystemExit(f"{segs[si][0]}: no words found in the SRT")
        first_srt.append(min(idx[:5]))   # first few matched words: robust to one dropped word

    # 3. cut points in the pause before each paragraph's first word
    samples = decode(audio)
    cuts = [0.0]
    report = []
    for si in range(1, len(segs)):
        wi = first_srt[si]
        prev_end, nxt = words[wi - 1]["end"], words[wi]["start"]
        lo, hi = max(min(prev_end, nxt) - PAD, cuts[-1] + 1.0), max(prev_end, nxt) + PAD
        t, rms = best_pause(samples, lo, hi, (prev_end + nxt) / 2)
        cuts.append(round(t, 3))
        report.append({"seg": segs[si][0], "prev_word_end": round(prev_end, 3), "next_word_start": round(nxt, 3), "cut": round(t, 3), "rms_at_cut": round(rms, 1),
                       "before": words[wi - 1]["w"], "after": words[wi]["w"]})
    cuts.append(dur)

    # 4. write audio + srt per segment
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = []
    for si, (seg_id, title, body) in enumerate(segs):
        a, b = cuts[si], cuts[si + 1]
        pid = f"{seg_id}_0"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-to", f"{b:.3f}", "-i", str(audio),
                        "-vn", "-ac", "2", "-ar", "44100", "-c:a", "libmp3lame", "-b:a", "192k", str(OUT / f"{pid}.mp3")], check=True)
        lines, n = [], 0
        for c in cues:
            cw = [w for w in words if cues[w["cue"]] is c]
            inside = [w for w in cw if w["seg"] == si]
            if not inside:
                continue
            s0 = max(inside[0]["start"] - 0.05, a)
            e0 = min(inside[-1]["end"] + 0.15, b)
            n += 1
            lines.append(f"{n}\n{fmt(s0 - a)} --> {fmt(e0 - a)}\n{' '.join(w['w'] for w in inside)}\n")
        (OUT / f"{pid}.srt").write_text("\n".join(lines), encoding="utf8")
        d = round(b - a, 2)
        manifest.append({"id": seg_id, "title": title, "duration": d, "words": len(body.split()),
                         "parts": [{"id": pid, "duration": d}], "vo_start": round(a, 3), "vo_end": round(b, 3)})
        print(f"{seg_id:5s} {a:7.2f}-{b:7.2f}  {d:6.1f}s  {title}")
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")
    (OUT / "cuts.json").write_text(json.dumps({"audio": str(audio), "srt": str(srt), "aligned": round(matched, 4),
                                               "cuts": report}, indent=2), encoding="utf8")
    plot(samples, report)
    print("TOTAL %.1fs (%.2f min)  cuts: %s" % (dur, dur / 60, OUT / "cuts.json"))
    loud = [r for r in report if r["rms_at_cut"] > QUIET]
    if loud:
        print("CHECK these cuts (not silent):", ", ".join(r["seg"] for r in loud))


def plot(samples, report):
    """cuts.png: 3 s of waveform around every cut, red line = cut. Skipped if Pillow is missing."""
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return
    W, H, cols = 600, 90, 2
    rows = (len(report) + cols - 1) // cols
    img = Image.new("RGB", (W * cols, H * rows), "white")
    d = ImageDraw.Draw(img)
    for k, r in enumerate(report):
        ox, oy = (k % cols) * W, (k // cols) * H
        t0 = r["cut"] - 1.5
        for x in range(W):
            i0 = int((t0 + 3.0 * x / W) * SR); i1 = int((t0 + 3.0 * (x + 1) / W) * SR)
            seg = samples[max(0, i0):max(0, i1)] or [0]
            amp = max(abs(min(seg)), abs(max(seg))) / 32768
            d.line([(ox + x, oy + H / 2 - amp * H / 2.2), (ox + x, oy + H / 2 + amp * H / 2.2)], fill=(60, 60, 60))
        d.line([(ox + W / 2, oy), (ox + W / 2, oy + H)], fill=(220, 0, 0), width=2)
        d.text((ox + 4, oy + 2), f"{r['seg']} @ {r['cut']:.2f}s  '{r['before']}' | '{r['after']}'", fill=(0, 0, 160))
    img.save(OUT / "cuts.png")


if __name__ == "__main__":
    main()
