from __future__ import annotations

import json
import random
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))  # allow `from src...` when running as a script

from src.audio import pad_or_trim
from src.ffmpeg_render import concat_mp4
from src.tts import tts_espeak
from src.animate import render_animated_segment

THEME = json.loads((BASE / "data" / "themes" / "jungle.json").read_text())


def pick(lst):
    return random.choice(lst)


def make_beats(n: int = 4):
    beats = []
    for i in range(1, n + 1):
        noun = pick(THEME["nouns"])
        verb = pick(THEME["verbs"])
        adj = pick(THEME["adjectives"])
        emo = pick(THEME["emotions"])
        scene = f"We found a clue! Look—there's a {adj} {noun}.\nSay: 'The {noun} can {verb}.'"
        pause = f"PAUSE: 1) Say the sentence.\n2) Choose a feeling: {emo} / happy / worried."
        beats.append((f"Beat {i}: {noun}", scene, pause))
    return beats


def main():
    random.seed(7)
    assets = BASE / "output" / "demo_animated_assets"
    assets.mkdir(parents=True, exist_ok=True)

    # Fast demo timings for quick rendering; set to 105/15 for real 2-minute beats.
    scene_seconds = 18
    pause_seconds = 4
    fps = 24

    segments = []
    for i, (title, scene_text, pause_text) in enumerate(make_beats(2), start=1):
        scene_wav = assets / f"scene_{i:02d}.wav"
        pause_wav = assets / f"pause_{i:02d}.wav"
        scene_mp4 = assets / f"scene_{i:02d}.mp4"
        pause_mp4 = assets / f"pause_{i:02d}.mp4"

        tts_espeak(scene_text, scene_wav, speed=155)
        tts_espeak(pause_text, pause_wav, speed=150)

        pad_or_trim(scene_wav, scene_seconds)
        pad_or_trim(pause_wav, pause_seconds)

        render_animated_segment(
            title=THEME["name"],
            body=scene_text,
            footer=f"Next pause in {int(scene_seconds + pause_seconds)}s • {title}",
            wav_path=scene_wav,
            seconds=scene_seconds,
            out_mp4=scene_mp4,
            work_dir=assets / f"scene_{i:02d}_frames",
            fps=fps,
        )
        render_animated_segment(
            title="PAUSE & ANSWER",
            body=pause_text,
            footer="Press play when you're done.",
            wav_path=pause_wav,
            seconds=pause_seconds,
            out_mp4=pause_mp4,
            work_dir=assets / f"pause_{i:02d}_frames",
            fps=fps,
        )

        segments.extend([scene_mp4, pause_mp4])

    out = BASE / "output" / "demo_animated.mp4"
    concat_mp4(segments, out)
    print(out)


if __name__ == "__main__":
    main()
