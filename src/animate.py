from __future__ import annotations

import hashlib
import math
import random
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def _clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else hi if v > hi else v


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge0 == edge1:
        return 0.0
    t = _clamp((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _contains_any(text: str, words: list[str]) -> bool:
    t = text.lower()
    return any(w in t for w in words)


def _draw_tree(draw: ImageDraw.ImageDraw, x: float, y: float, scale: float = 1.0) -> None:
    trunk_w = 46 * scale
    trunk_h = 170 * scale
    canopy_r = 105 * scale
    # Trunk
    draw.rounded_rectangle(
        (x - trunk_w / 2, y - trunk_h, x + trunk_w / 2, y),
        radius=12 * scale,
        fill=(126, 90, 62, 255),
    )
    # Canopy (3 circles)
    cx = x
    cy = y - trunk_h - canopy_r * 0.3
    draw.ellipse((cx - canopy_r, cy - canopy_r, cx + canopy_r, cy + canopy_r), fill=(62, 156, 88, 255))
    draw.ellipse((cx - canopy_r * 1.1, cy - canopy_r * 0.6, cx - canopy_r * 0.1, cy + canopy_r * 0.4), fill=(56, 146, 82, 255))
    draw.ellipse((cx + canopy_r * 0.1, cy - canopy_r * 0.6, cx + canopy_r * 1.1, cy + canopy_r * 0.4), fill=(56, 146, 82, 255))


def _draw_robot(draw: ImageDraw.ImageDraw, x: float, y: float, scale: float = 1.0, arm_extend: float = 0.0) -> None:
    # Robot stands on "ground" at y.
    body_w = 140 * scale
    body_h = 160 * scale
    head_w = 120 * scale
    head_h = 80 * scale

    # Wheels
    wheel_r = 28 * scale
    draw.ellipse((x - body_w * 0.35 - wheel_r, y - wheel_r, x - body_w * 0.35 + wheel_r, y + wheel_r), fill=(55, 55, 55, 255))
    draw.ellipse((x + body_w * 0.35 - wheel_r, y - wheel_r, x + body_w * 0.35 + wheel_r, y + wheel_r), fill=(55, 55, 55, 255))
    draw.ellipse((x - body_w * 0.35 - wheel_r * 0.55, y - wheel_r * 0.55, x - body_w * 0.35 + wheel_r * 0.55, y + wheel_r * 0.55), fill=(100, 100, 100, 255))
    draw.ellipse((x + body_w * 0.35 - wheel_r * 0.55, y - wheel_r * 0.55, x + body_w * 0.35 + wheel_r * 0.55, y + wheel_r * 0.55), fill=(100, 100, 100, 255))

    # Body
    body_top = y - wheel_r * 1.1 - body_h
    body_bottom = y - wheel_r * 1.1
    draw.rounded_rectangle(
        (x - body_w / 2, body_top, x + body_w / 2, body_bottom),
        radius=22 * scale,
        fill=(215, 222, 230, 255),
        outline=(160, 170, 180, 255),
        width=max(1, int(4 * scale)),
    )
    # Chest light
    draw.ellipse((x - 18 * scale, body_top + 55 * scale, x + 18 * scale, body_top + 91 * scale), fill=(90, 190, 255, 255))

    # Head
    head_bottom = body_top - 10 * scale
    head_top = head_bottom - head_h
    draw.rounded_rectangle(
        (x - head_w / 2, head_top, x + head_w / 2, head_bottom),
        radius=20 * scale,
        fill=(225, 232, 240, 255),
        outline=(160, 170, 180, 255),
        width=max(1, int(4 * scale)),
    )
    # Eyes
    eye_r = 10 * scale
    draw.ellipse((x - 28 * scale - eye_r, head_top + 30 * scale - eye_r, x - 28 * scale + eye_r, head_top + 30 * scale + eye_r), fill=(35, 45, 55, 255))
    draw.ellipse((x + 28 * scale - eye_r, head_top + 30 * scale - eye_r, x + 28 * scale + eye_r, head_top + 30 * scale + eye_r), fill=(35, 45, 55, 255))

    # Arm extending upward/right.
    shoulder_x = x + body_w / 2 - 10 * scale
    shoulder_y = body_top + 45 * scale
    arm_len = (70 + 220 * _clamp(arm_extend, 0.0, 1.0)) * scale
    arm_end_x = shoulder_x + 22 * scale
    arm_end_y = shoulder_y - arm_len
    draw.line((shoulder_x, shoulder_y, arm_end_x, arm_end_y), fill=(170, 180, 190, 255), width=max(1, int(10 * scale)))
    draw.ellipse((arm_end_x - 14 * scale, arm_end_y - 14 * scale, arm_end_x + 14 * scale, arm_end_y + 14 * scale), fill=(190, 200, 210, 255))


def _draw_cat(draw: ImageDraw.ImageDraw, x: float, y: float, scale: float = 1.0) -> None:
    # Simple cat head/body.
    body_w = 90 * scale
    body_h = 60 * scale
    head_r = 32 * scale
    # Body
    draw.ellipse((x - body_w / 2, y - body_h, x + body_w / 2, y), fill=(160, 160, 170, 255))
    # Head
    hx = x
    hy = y - body_h - head_r * 0.2
    draw.ellipse((hx - head_r, hy - head_r, hx + head_r, hy + head_r), fill=(175, 175, 185, 255))
    # Ears
    ear = 18 * scale
    draw.polygon([(hx - head_r * 0.6, hy - head_r * 0.55), (hx - head_r * 0.2, hy - head_r * 1.05), (hx, hy - head_r * 0.55)], fill=(175, 175, 185, 255))
    draw.polygon([(hx, hy - head_r * 0.55), (hx + head_r * 0.2, hy - head_r * 1.05), (hx + head_r * 0.6, hy - head_r * 0.55)], fill=(175, 175, 185, 255))
    # Eyes
    draw.ellipse((hx - 12 * scale, hy - 6 * scale, hx - 4 * scale, hy + 6 * scale), fill=(30, 30, 35, 255))
    draw.ellipse((hx + 4 * scale, hy - 6 * scale, hx + 12 * scale, hy + 6 * scale), fill=(30, 30, 35, 255))
    # Tail
    draw.line((x + body_w * 0.45, y - body_h * 0.3, x + body_w * 0.85, y - body_h * 0.85), fill=(150, 150, 160, 255), width=max(1, int(8 * scale)))


def _font(size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype("DejaVuSans.ttf", size)
    except Exception:
        return ImageFont.load_default()


def _run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)


def _stable_seed(text: str) -> int:
    h = hashlib.sha256(text.encode("utf-8")).digest()
    return int.from_bytes(h[:8], "big", signed=False)


def _wrap_lines(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    lines: list[str] = []
    for paragraph in text.split("\n"):
        words = paragraph.split()
        line = ""
        for w in words:
            test = (line + " " + w).strip()
            if draw.textlength(test, font=font) <= max_width:
                line = test
            else:
                if line:
                    lines.append(line)
                line = w
        if line:
            lines.append(line)
        lines.append("")
    if lines and lines[-1] == "":
        lines.pop()
    return lines


def _text_overlay_rgba(
    size: tuple[int, int],
    title: str,
    body: str,
    footer: str,
) -> Image.Image:
    w, h = size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Semi-transparent panel for readability.
    pad = 36
    panel = (pad, pad, w - pad, h - pad)
    draw.rounded_rectangle(panel, radius=28, fill=(245, 245, 245, 220), outline=(220, 220, 220, 220), width=3)

    title_font = _font(60)
    body_font = _font(44)
    footer_font = _font(32)

    draw.text((pad + 28, pad + 18), title, font=title_font, fill=(10, 10, 10, 255))

    max_width = w - (pad + 28) * 2
    lines = _wrap_lines(draw, body, body_font, max_width)

    y = pad + 130
    for ln in lines:
        draw.text((pad + 28, y), ln, font=body_font, fill=(20, 20, 20, 255))
        y += 56

    if footer:
        draw.text((pad + 28, h - pad - 70), footer, font=footer_font, fill=(40, 40, 40, 255))

    return overlay


@dataclass
class Shape:
    kind: str  # "circle" | "square" | "triangle"
    base_x: float
    base_y: float
    vx: float
    vy: float
    radius: float
    color: tuple[int, int, int, int]
    wobble: float
    spin: float
    phase: float


def _palette_from_text(text: str) -> list[tuple[int, int, int, int]]:
    # Pleasant, kid-friendly saturated-ish palette (RGBA).
    # Keep it small and deterministic; we avoid depending on a theme system.
    base = [
        (255, 99, 132, 180),
        (54, 162, 235, 180),
        (255, 206, 86, 180),
        (75, 192, 192, 180),
        (153, 102, 255, 180),
        (255, 159, 64, 180),
    ]
    rnd = random.Random(_stable_seed(text))
    rnd.shuffle(base)
    return base


def _make_shapes(text: str, size: tuple[int, int], count: int = 6) -> list[Shape]:
    w, h = size
    rnd = random.Random(_stable_seed(text) ^ 0xA5A5A5A5)
    palette = _palette_from_text(text)
    kinds = ["circle", "square", "triangle"]

    shapes: list[Shape] = []
    for i in range(count):
        kind = rnd.choice(kinds)
        radius = rnd.uniform(22, 80)
        base_x = rnd.uniform(0.15 * w, 0.85 * w)
        base_y = rnd.uniform(0.18 * h, 0.88 * h)
        vx = rnd.uniform(-60, 60)
        vy = rnd.uniform(-50, 50)
        wobble = rnd.uniform(0.6, 1.4)
        spin = rnd.uniform(-1.8, 1.8)
        phase = rnd.uniform(0, math.tau)
        color = palette[i % len(palette)]
        shapes.append(Shape(kind, base_x, base_y, vx, vy, radius, color, wobble, spin, phase))
    return shapes


def _draw_shape(draw: ImageDraw.ImageDraw, shape: Shape, x: float, y: float, t: float) -> None:
    r = shape.radius * (1.0 + 0.06 * math.sin(t * 2.0 + shape.phase))
    fill = shape.color

    angle = shape.spin * t
    if shape.kind == "circle":
        draw.ellipse((x - r, y - r, x + r, y + r), fill=fill)
        return

    if shape.kind == "square":
        # Rotated square (draw polygon).
        pts = []
        for dx, dy in [(-r, -r), (r, -r), (r, r), (-r, r)]:
            px = x + dx * math.cos(angle) - dy * math.sin(angle)
            py = y + dx * math.sin(angle) + dy * math.cos(angle)
            pts.append((px, py))
        draw.polygon(pts, fill=fill)
        return

    # Triangle
    pts = []
    for ang in [angle, angle + 2.094395102, angle + 4.188790205]:
        pts.append((x + r * math.cos(ang), y + r * math.sin(ang)))
    draw.polygon(pts, fill=fill)


def render_animated_segment(
    *,
    title: str,
    body: str,
    footer: str,
    wav_path: Path,
    seconds: float,
    out_mp4: Path,
    work_dir: Path,
    fps: int = 24,
    size: tuple[int, int] = (1280, 720),
) -> Path:
    """Render an animated segment MP4 driven by text.

    Generates PNG frames into work_dir and uses ffmpeg to encode a video with audio.
    """
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)

    # Clean any previous frames to avoid ffmpeg picking up old files.
    for p in work_dir.glob("frame_*.png"):
        p.unlink()

    overlay = _text_overlay_rgba(size, title=title, body=body, footer=footer)
    shapes = _make_shapes(title + "\n" + body, size=size, count=7)

    full_text = (title + "\n" + body + "\n" + footer)
    wants_robot = _contains_any(full_text, ["robot", "beep"])
    wants_cat = _contains_any(full_text, ["cat", "whiskers", "kitten"])
    wants_tree = _contains_any(full_text, ["tree"]) 

    w, h = size
    frame_count = max(1, int(round(seconds * fps)))
    for idx in range(frame_count):
        t = idx / fps
        progress = 0.0 if seconds <= 0 else _clamp(t / seconds, 0.0, 1.0)

        # Background (subtle gradient-like bands via two rectangles).
        bg = Image.new("RGBA", (w, h), (235, 248, 245, 255))
        bg_draw = ImageDraw.Draw(bg)
        bg_draw.rectangle((0, 0, w, h // 2), fill=(232, 242, 255, 255))

        # Animated shapes.
        draw = ImageDraw.Draw(bg)
        for s in shapes:
            x = s.base_x + s.vx * t + 38 * math.sin(t * s.wobble + s.phase)
            y = s.base_y + s.vy * t + 32 * math.cos(t * s.wobble * 0.9 + s.phase)

            # Wrap around for continuous motion.
            x = (x + w) % w
            y = (y + h) % h

            _draw_shape(draw, s, x, y, t)

        # Story characters (simple sprites) when mentioned.
        if wants_tree:
            tree_x = w * 0.80
            ground_y = h * 0.86
            _draw_tree(draw, tree_x, ground_y, scale=1.0)

        if wants_robot or wants_cat:
            ground_y = h * 0.86
            # Robot rolls toward the tree, then extends arm.
            robot_start_x = w * 0.18
            robot_end_x = w * 0.58
            roll = _smoothstep(0.05, 0.45, progress)
            arm = _smoothstep(0.48, 0.82, progress)
            robot_x = robot_start_x + (robot_end_x - robot_start_x) * roll
            robot_y = ground_y
            _draw_robot(draw, robot_x, robot_y, scale=1.0, arm_extend=arm)

            # Cat starts in the tree and descends toward robot near the end.
            if wants_cat:
                tree_x = w * 0.80 if wants_tree else w * 0.72
                cat_start_y = h * 0.30
                cat_end_x = robot_x + 70
                cat_end_y = ground_y - 40
                lift = _smoothstep(0.55, 0.92, progress)
                cat_x = tree_x + 10 - 90 * lift
                cat_y = cat_start_y + (cat_end_y - cat_start_y) * lift
                _draw_cat(draw, cat_x, cat_y, scale=1.0)

        # Composite text overlay.
        bg.alpha_composite(overlay)

        frame_path = work_dir / f"frame_{idx + 1:06d}.png"
        bg.convert("RGB").save(frame_path, optimize=True)

    # Encode frames + mux audio.
    pattern = str(work_dir / "frame_%06d.png")
    _run([
        "ffmpeg",
        "-y",
        "-framerate",
        str(fps),
        "-i",
        pattern,
        "-i",
        str(wav_path),
        "-t",
        f"{seconds:.3f}",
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
        "-shortest",
        str(out_mp4),
    ])

    return out_mp4


def cleanup_dir(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)
