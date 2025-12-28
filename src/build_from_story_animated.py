from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))  # allow `from src...` when running as a script

from src.animate import render_animated_segment
from src.audio import pad_or_trim
from src.ffmpeg_render import concat_mp4
from src.tts import tts_espeak


DEFAULT_STORY = (
    "Maya found a mysterious map in the jungle. "
    "The map had bright shapes and strange arrows. "
    "She followed the clues, listened carefully, and stayed calm. "
    "At the end, she discovered a friendly monkey guarding a hidden treasure."
)


def chunk_story(text: str, *, chunk_words: int) -> list[str]:
    text = text.strip()
    if not text:
        return []

    # Prefer paragraph boundaries; otherwise fall back to sentence-ish splitting.
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n+", text) if p.strip()]

    chunks: list[str] = []
    for para in paragraphs:
        # Split into sentences but keep it robust.
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", para) if s.strip()]
        words: list[str] = []
        for s in sentences:
            s_words = s.split()
            if len(words) + len(s_words) <= chunk_words:
                words.extend(s_words)
            else:
                if words:
                    chunks.append(" ".join(words))
                    words = []
                # If a single sentence is too long, hard-split it.
                while len(s_words) > chunk_words:
                    chunks.append(" ".join(s_words[:chunk_words]))
                    s_words = s_words[chunk_words:]
                words.extend(s_words)
        if words:
            chunks.append(" ".join(words))

    return chunks


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--story", type=Path, help="Path to a .txt file containing the story")
    ap.add_argument("--text", type=str, help="Story text inline (alternative to --story)")
    ap.add_argument("--out", type=Path, default=BASE / "output" / "story_animated.mp4")
    ap.add_argument("--chunk_words", type=int, default=35)
    ap.add_argument("--seconds", type=float, default=10.0, help="Seconds per chunk")
    ap.add_argument("--fps", type=int, default=24)
    args = ap.parse_args()

    if args.story and args.text:
        raise SystemExit("Use only one of --story or --text")

    if args.story:
        story_text = args.story.read_text(encoding="utf-8")
    elif args.text:
        story_text = args.text
    else:
        story_text = DEFAULT_STORY

    chunks = chunk_story(story_text, chunk_words=args.chunk_words)
    if not chunks:
        raise SystemExit("Story is empty after parsing")

    assets = args.out.parent / (args.out.stem + "_story_animated_assets")
    assets.mkdir(parents=True, exist_ok=True)

    segments: list[Path] = []
    for i, chunk in enumerate(chunks, start=1):
        wav = assets / f"chunk_{i:04d}.wav"
        mp4 = assets / f"chunk_{i:04d}.mp4"
        frames_dir = assets / f"chunk_{i:04d}_frames"

        tts_espeak(chunk, wav, speed=155)
        pad_or_trim(wav, args.seconds)

        render_animated_segment(
            title=f"Story • Part {i}/{len(chunks)}",
            body=chunk,
            footer="",
            wav_path=wav,
            seconds=args.seconds,
            out_mp4=mp4,
            work_dir=frames_dir,
            fps=args.fps,
        )

        segments.append(mp4)

    concat_mp4(segments, args.out)
    print(args.out)


if __name__ == "__main__":
    main()
