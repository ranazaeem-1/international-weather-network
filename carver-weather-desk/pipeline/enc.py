"""Encoder choice and machine load for the Carver pipeline.

    from enc import h264, run, workers, low_priority, CHROME_ARGS

h264("final" | "inter" | "fast")   ffmpeg -c:v argument lists for the best H.264 encoder this PC has:
                                   NVIDIA NVENC, else Intel Quick Sync (h264_qsv), else libx264 on the CPU.
                                   final: the delivery render; inter: high-quality intermediates (base shots); fast: tests.
run(cmd)                           subprocess.run for an ffmpeg command. If a hardware encoder fails, it retries once with
                                   libx264 at the same quality kind.
workers("video" | "browser")       how many jobs to run at once. Video jobs (ffmpeg) get physical cores - 1, browser jobs
                                   (headless Chromium cards/overlays) half the physical cores: 3 and 2 on a 4-core laptop.
low_priority()                     this process and everything it starts (ffmpeg, Chromium) run below normal priority, so the
                                   PC stays usable while the pipeline works.
CHROME_ARGS                        headless Chromium flags that draw on the GPU (Intel Iris Xe: cards ~1.5x faster, same pixels).

The 11 Nov 2026 machine is an i7-1165G7 laptop (4 cores, Intel Iris Xe, no NVIDIA GPU). Before these settings every job
fell back to libx264 and up to ~25 heavy jobs ran at once: builds took ~1 h 45 min and froze the PC.
Env overrides: CARVER_ENCODER=cpu|qsv|nvenc, CARVER_WORKERS=N, CARVER_PRIORITY=normal, CARVER_CHROME_GPU=0.
"""
import os, subprocess
from functools import lru_cache

_ARGS = {
    "nvenc": {"final": ["-c:v", "h264_nvenc", "-preset", "p6", "-tune", "hq", "-rc", "vbr", "-cq", "19", "-b:v", "0", "-maxrate", "28M", "-bufsize", "56M"],
              "inter": ["-c:v", "h264_nvenc", "-preset", "p5", "-tune", "hq", "-rc", "vbr", "-cq", "16", "-b:v", "0"],
              "fast": ["-c:v", "h264_nvenc", "-preset", "p4", "-cq", "20"]},
    # ICQ quality mode (lower = better). 17 for intermediates: CapCut re-encodes on export anyway (IWN uses 20).
    "qsv": {"final": ["-c:v", "h264_qsv", "-preset", "slow", "-global_quality", "18", "-profile:v", "high"],
            "inter": ["-c:v", "h264_qsv", "-preset", "medium", "-global_quality", "17", "-profile:v", "high"],
            "fast": ["-c:v", "h264_qsv", "-preset", "faster", "-global_quality", "22"]},
    "cpu": {"final": ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-maxrate", "28M", "-bufsize", "56M"],
            "inter": ["-c:v", "libx264", "-preset", "fast", "-crf", "15"],
            "fast": ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20"]},
}


def _works(codec):
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=256x144:d=0.1", "-frames:v", "1",
                        "-c:v", codec, "-f", "null", "-"], capture_output=True)
    return r.returncode == 0 and not r.stderr.strip()


@lru_cache(None)
def encoder():
    """'nvenc', 'qsv' or 'cpu' (CARVER_ENCODER forces one)."""
    want = os.environ.get("CARVER_ENCODER", "").lower()
    if want in _ARGS:
        return want
    if _works("h264_nvenc"):
        return "nvenc"
    if _works("h264_qsv"):
        return "qsv"
    return "cpu"


def has_nvenc():
    return encoder() == "nvenc"


def h264(kind="inter"):
    return list(_ARGS[encoder()][kind])


def _to_cpu(cmd):
    """Swap our hardware encoder arguments in an ffmpeg command for the libx264 ones of the same kind."""
    for hw in ("nvenc", "qsv"):
        for kind, args in _ARGS[hw].items():
            n = len(args)
            for i in range(len(cmd) - n + 1):
                if cmd[i:i + n] == args:
                    return cmd[:i] + _ARGS["cpu"][kind] + cmd[i + n:]
    return None


def run(cmd, check=False, **kw):
    """subprocess.run(cmd, capture_output=True, text=True); a failed hardware encode is retried once on libx264."""
    cmd = [str(c) for c in cmd]
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode:
        cpu = _to_cpu(cmd)
        if cpu:
            print(f"note: hardware encode failed ({r.stderr.strip()[-160:]}); retrying on the CPU", flush=True)
            r = subprocess.run(cpu, capture_output=True, text=True, **kw)
    if check and r.returncode:
        raise subprocess.CalledProcessError(r.returncode, cmd, r.stdout, r.stderr)
    return r


def workers(kind="video"):
    env = os.environ.get("CARVER_WORKERS")
    if env and env.isdigit() and int(env) > 0:
        return int(env)
    cores = max(1, (os.cpu_count() or 4) // 2)          # logical processors / 2 = physical cores (hyper-threading)
    return max(1, cores - 1) if kind == "video" else max(1, cores // 2)


def low_priority():
    """Below-normal priority for this process; on Windows every child process (ffmpeg, Chromium) inherits it."""
    if os.environ.get("CARVER_PRIORITY", "").lower() == "normal":
        return
    try:
        if os.name == "nt":
            import ctypes
            from ctypes import wintypes
            k32 = ctypes.WinDLL("kernel32", use_last_error=True)
            k32.GetCurrentProcess.restype = wintypes.HANDLE
            k32.SetPriorityClass.argtypes = [wintypes.HANDLE, wintypes.DWORD]
            k32.SetPriorityClass(k32.GetCurrentProcess(), 0x4000)          # BELOW_NORMAL_PRIORITY_CLASS
        else:
            os.nice(10)
    except Exception:
        pass


CHROME_ARGS = [] if os.environ.get("CARVER_CHROME_GPU") == "0" else \
    ["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist", "--enable-gpu-rasterization"]
