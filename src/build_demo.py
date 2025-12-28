from __future__ import annotations

import json
import random
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))  # allow `from src...` when running as a script

from src.cards import make_card
from src.tts import tts_espeak
from src.audio import pad_or_trim
from src.ffmpeg_render import img_audio_to_mp4, concat_mp4

THEME = json.loads((BASE / "data" / "themes" / "jungle.json").read_text())

def pick(lst):
    return random.choice(lst)

def make_beats(n: int = 4):
    beats = []
    for i in range(1, n + 1):
        noun = pick(THEME["nouns"])
        verb = pick(THEME["verbs"])
        adj  = pick(THEME["adjectives"])
        emo  = pick(THEME["emotions"])
        scene = f"We found a clue! Look—there's a {adj} {noun}.\nSay: 'The {noun} can {verb}.'"
        pause = f"PAUSE: 1) Say the sentence.\n2) Choose a feeling: {emo} / happy / worried."
        beats.append((f"Beat {i}: {noun}", scene, pause))
    return beats

def main():
    random.seed(7)
    assets = BASE / "output" / "demo_assets"
    assets.mkdir(parents=True, exist_ok=True)

    # Fast demo timings for quick rendering; set to 105/15 for real 2-minute beats.
    scene_seconds = 18
    pause_seconds = 4

    segments = []
    for i, (title, scene_text, pause_text) in enumerate(make_beats(2), start=1):
        scene_png = assets / f"scene_{i:02d}.png"
        pause_png = assets / f"pause_{i:02d}.png"
        scene_wav = assets / f"scene_{i:02d}.wav"
        pause_wav = assets / f"pause_{i:02d}.wav"
        scene_mp4 = assets / f"scene_{i:02d}.mp4"
        pause_mp4 = assets / f"pause_{i:02d}.mp4"

        make_card(scene_png, THEME["name"], scene_text,
                  footer=f"Next pause in {int(scene_seconds + pause_seconds)}s • {title}")
        make_card(pause_png, "PAUSE & ANSWER", pause_text, footer="Press play when you're done.")

        tts_espeak(scene_text, scene_wav, speed=155)
        tts_espeak(pause_text, pause_wav, speed=150)

        pad_or_trim(scene_wav, scene_seconds)
        pad_or_trim(pause_wav, pause_seconds)

        img_audio_to_mp4(scene_png, scene_wav, scene_seconds, scene_mp4)
        img_audio_to_mp4(pause_png, pause_wav, pause_seconds, pause_mp4)

        segments.extend([scene_mp4, pause_mp4])

    out = BASE / "output" / "demo.mp4"
    concat_mp4(segments, out)
    print(out)

if __name__ == "__main__":
    main()
