from __future__ import annotations

import asyncio
import shutil
import subprocess
from pathlib import Path


FFMPEG_BIN = shutil.which("ffmpeg") or "ffmpeg"
FFPROBE_BIN = shutil.which("ffprobe") or "ffprobe"
NORMALIZE_FILTER = "loudnorm=I=-17:TP=-2:LRA=7,alimiter=limit=0.92"


def _run_ffmpeg(args: list[str], timeout: int = 600) -> None:
    cmd = [FFMPEG_BIN, "-y", "-hide_banner", "-loglevel", "error"] + args
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or "ffmpeg failed")


def probe_duration(path: Path) -> float:
    proc = subprocess.run(
        [
            FFPROBE_BIN,
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if proc.returncode != 0:
        return 0.0
    try:
        return float(proc.stdout.strip())
    except (TypeError, ValueError):
        return 0.0


async def normalize_and_trim_audio(
    *,
    input_path: Path,
    output_path: Path,
    normalize_audio: bool,
    trim_silence: bool,
) -> float:
    filters: list[str] = []
    if trim_silence:
        filters.append("silenceremove=start_periods=1:start_silence=0.1:start_threshold=-45dB")
    if normalize_audio:
        filters.append(NORMALIZE_FILTER)
    if not filters:
        if input_path.suffix.lower() == ".mp3":
            output_path.write_bytes(input_path.read_bytes())
            return probe_duration(output_path)
        await asyncio.to_thread(
            _run_ffmpeg,
            [
                "-i",
                str(input_path),
                "-codec:a",
                "libmp3lame",
                "-q:a",
                "2",
                str(output_path),
            ],
        )
        return probe_duration(output_path)

    await asyncio.to_thread(
        _run_ffmpeg,
        [
            "-i",
            str(input_path),
            "-af",
            ",".join(filters),
            "-codec:a",
            "libmp3lame",
            "-q:a",
            "2",
            str(output_path),
        ],
    )
    return probe_duration(output_path)
