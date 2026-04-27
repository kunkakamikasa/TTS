from __future__ import annotations

import asyncio
import subprocess
from pathlib import Path


async def synthesize_with_say(*, text: str, voice_name: str, output_path: Path) -> None:
    aiff_path = output_path.with_suffix(".aiff")
    if aiff_path.exists():
        aiff_path.unlink()
    cmd = ["say", "-v", voice_name, "-o", str(aiff_path), text]
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    _, stderr = await proc.communicate()
    if proc.returncode != 0:
        raise RuntimeError(stderr.decode("utf-8", errors="ignore").strip() or "say failed")
    if output_path.exists():
        output_path.unlink()
    if not aiff_path.exists():
        raise RuntimeError("say did not create output file")
    aiff_path.rename(output_path)
