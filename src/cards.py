from __future__ import annotations
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

def _font(size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype("DejaVuSans.ttf", size)
    except Exception:
        return ImageFont.load_default()

def make_card(path: Path, title: str, body: str, footer: str = "", size=(1280, 720)) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", size, (245, 245, 245))
    draw = ImageDraw.Draw(img)

    title_font = _font(60)
    body_font = _font(44)
    footer_font = _font(32)

    draw.text((60, 50), title, font=title_font, fill=(10, 10, 10))

    max_width = size[0] - 120
    lines = []
    for paragraph in body.split("\n"):
        words = paragraph.split()
        line = ""
        for w in words:
            test = (line + " " + w).strip()
            if draw.textlength(test, font=body_font) <= max_width:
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

    y = 160
    for ln in lines:
        draw.text((60, y), ln, font=body_font, fill=(20, 20, 20))
        y += 56

    if footer:
        draw.text((60, size[1] - 80), footer, font=footer_font, fill=(40, 40, 40))

    img.save(path)
    return path
