from __future__ import annotations
import subprocess
from pathlib import Path

def img_audio_to_mp4(img: Path, wav: Path, seconds: float, out_mp4: Path, fps: int = 30) -> Path:
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    # Static image + audio → mp4 segment
    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-i", str(img),
        "-i", str(wav),
        "-t", str(seconds),
        "-r", str(fps),
        "-vf", "format=yuv420p",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "28",
        "-c:a", "aac", "-b:a", "96k",
        "-shortest",
        str(out_mp4)
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return out_mp4

def concat_mp4(segments: list[Path], out_mp4: Path) -> Path:
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    list_file = out_mp4.parent / (out_mp4.stem + "_concat.txt")
    # Use absolute paths so ffmpeg doesn't resolve them relative to list_file's directory.
    list_file.write_text("\n".join([f"file '{p.resolve().as_posix()}'" for p in segments]) + "\n")
    # Fast path: stream copy (requires identical codecs/params across segments).
    cmd_copy = [
        "ffmpeg",
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(list_file),
        "-c",
        "copy",
        str(out_mp4),
    ]
    try:
        subprocess.run(cmd_copy, check=True, stdout=subprocess.DEVNULL)
        return out_mp4
    except subprocess.CalledProcessError:
        # Robust path: re-encode at concat stage.
        cmd_reencode = [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(list_file),
            "-vf",
            "format=yuv420p",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "28",
            "-c:a",
            "aac",
            "-b:a",
            "96k",
            str(out_mp4),
        ]
        subprocess.run(cmd_reencode, check=True, stdout=subprocess.DEVNULL)
    return out_mp4
