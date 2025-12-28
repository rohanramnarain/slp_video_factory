from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))  # allow `from src...` when running as a script

from src.audio import pad_or_trim
from src.ffmpeg_render import concat_mp4
from src.tts import tts_espeak
from src.animate import render_animated_segment


def iter_beats(path: Path):
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--beats", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--scene_seconds", type=float, default=105.0)
    ap.add_argument("--pause_seconds", type=float, default=15.0)
    ap.add_argument("--fps", type=int, default=24)
    args = ap.parse_args()

    assets = args.out.parent / (args.out.stem + "_animated_assets")
    assets.mkdir(parents=True, exist_ok=True)

    segments = []
    for i, beat in enumerate(iter_beats(args.beats), start=1):
        title = beat.get("title", f"Beat {i}")
        scene_text = beat["scene_text"]
        pause_text = beat["pause_text"]

        scene_wav = assets / f"scene_{i:04d}.wav"
        pause_wav = assets / f"pause_{i:04d}.wav"
        scene_mp4 = assets / f"scene_{i:04d}.mp4"
        pause_mp4 = assets / f"pause_{i:04d}.mp4"

        tts_espeak(scene_text, scene_wav, speed=155)
        tts_espeak(pause_text, pause_wav, speed=150)

        pad_or_trim(scene_wav, args.scene_seconds)
        pad_or_trim(pause_wav, args.pause_seconds)

        render_animated_segment(
            title=title,
            body=scene_text,
            footer="Next pause in 2 minutes",
            wav_path=scene_wav,
            seconds=args.scene_seconds,
            out_mp4=scene_mp4,
            work_dir=assets / f"scene_{i:04d}_frames",
            fps=args.fps,
        )
        render_animated_segment(
            title="PAUSE & ANSWER",
            body=pause_text,
            footer="Press play when you're done.",
            wav_path=pause_wav,
            seconds=args.pause_seconds,
            out_mp4=pause_mp4,
            work_dir=assets / f"pause_{i:04d}_frames",
            fps=args.fps,
        )

        segments.extend([scene_mp4, pause_mp4])

    concat_mp4(segments, args.out)
    print(args.out)


if __name__ == "__main__":
    main()
