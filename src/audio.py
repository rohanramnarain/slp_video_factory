from __future__ import annotations
from pathlib import Path
import subprocess


def _run_ffmpeg(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)

def pad_or_trim(wav_path: Path, target_seconds: float) -> Path:
    tmp_path = wav_path.with_name(wav_path.stem + ".tmp.wav")
    # `apad` extends audio with silence as needed; `-t` forces exact duration.
    _run_ffmpeg([
        "ffmpeg", "-y",
        "-i", str(wav_path),
        "-t", f"{target_seconds:.3f}",
        "-af", "apad",
        "-acodec", "pcm_s16le",
        str(tmp_path),
    ])
    tmp_path.replace(wav_path)
    return wav_path


def wav_duration_seconds(wav_path: Path) -> float:
    """Return WAV duration in seconds using ffprobe."""
    proc = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=nw=1:nk=1",
            str(wav_path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return float(proc.stdout.strip())
