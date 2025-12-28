# SLP Video Factory (AI-assisted)

Generates kids' SLP-style videos that **pause every 2 minutes** (or any interval you set) to prompt a question.

This repo is designed so:
- ChatGPT/Copilot generate the **content plan** (beats/prompts)
- Code renders **cards + TTS audio + MP4 video** automatically

## Demo (fast)
```bash
pip install -r requirements.txt
python src/build_demo.py
```
Outputs: `output/demo.mp4`

## Demo (animated shapes)
Renders per-frame animated backgrounds (moving shapes) driven by the same text beats.
```bash
pip install -r requirements.txt
python src/build_demo_animated.py
```
Outputs: `output/demo_animated.mp4`

## No beats? Render directly from a story
If you just have a story paragraph (no JSONL beats), you can auto-split it into chunks and render an animated MP4:
```bash
python src/build_from_story_animated.py --story story.txt --out output/story_animated.mp4 --chunk_words 35 --seconds 10 --fps 24
```
Or inline text:
```bash
python src/build_from_story_animated.py --text "Once upon a time..." --out output/story_animated.mp4
```

> The demo uses short timings so it renders quickly. For production, set:
> `scene_seconds=105` and `pause_seconds=15` to get **exactly 2 minutes per beat**.

## Render from your beats file (JSONL)
Create `beats.jsonl`, one beat per line:
```json
{"title":"Beat 1","scene_text":"...","pause_text":"..."}
```

Then:
```bash
python src/build_from_beats.py --beats beats.jsonl --out output/full.mp4 --scene_seconds 105 --pause_seconds 15
```

Animated version:
```bash
python src/build_from_beats_animated.py --beats beats.jsonl --out output/full_animated.mp4 --scene_seconds 105 --pause_seconds 15 --fps 24
```

## Scaling to 16 hours
16 hours = 960 minutes = **480 beats**. Render in chapters (20–30 minutes) then concatenate:
```bash
ffmpeg -f concat -safe 0 -i chapters.txt -c copy output/full16h.mp4
```

## Copilot prompts (copy/paste)
- “Generate 480 beats for K–3. Each beat: title, scene_text (<=80 words), pause_text (question + 2–3 choices).”
- “Add new theme JSON with nouns/verbs/adjectives/emotions for Space/Ocean/City.”
