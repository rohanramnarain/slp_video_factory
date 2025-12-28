from __future__ import annotations
import subprocess
from pathlib import Path

def tts_espeak(text: str, wav_path: Path, voice: str = "en-us", speed: int = 150) -> Path:
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["espeak", "-v", voice, "-s", str(speed), "-w", str(wav_path), text], check=True)
    return wav_path
