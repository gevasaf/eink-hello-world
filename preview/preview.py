#!/usr/bin/env python3
"""
preview.py — PC preview for hello_eink.ino

Renders the same layout that will appear on the Seeed XIAO 7.5" ePaper Panel
(800x480, 1-bit black/white) and saves it as preview.png.

Usage:
    pip install -r requirements.txt
    python preview.py           # saves preview.png
    python preview.py --show    # also opens the image
"""

import argparse
import sys
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit("Pillow not installed. Run: pip install -r requirements.txt")

WIDTH  = 800
HEIGHT = 480

# ---------------------------------------------------------------------------
# Font helpers
# ---------------------------------------------------------------------------

def _load_font(size: int) -> ImageFont.FreeTypeFont:
    """Try common monospace bold paths; fall back to Pillow default."""
    candidates = [
        # Linux
        "/usr/share/fonts/truetype/freefont/FreeMonoBold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        # macOS
        "/Library/Fonts/Courier New Bold.ttf",
        "/System/Library/Fonts/Supplemental/Courier New Bold.ttf",
        # Windows
        "C:/Windows/Fonts/courbd.ttf",
        "C:/Windows/Fonts/consola.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    # Pillow built-in bitmap font (no size param)
    return ImageFont.load_default()


def _text_size(draw: ImageDraw.Draw, text: str, font) -> tuple[int, int]:
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]


def _text_offset(draw: ImageDraw.Draw, text: str, font) -> tuple[int, int]:
    """Return (left-bearing, top-bearing) for accurate centering."""
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[0], bbox[1]

# ---------------------------------------------------------------------------
# Drawing — mirrors drawContent() in hello_eink.ino
# ---------------------------------------------------------------------------

def draw_content(draw: ImageDraw.Draw) -> None:
    BLACK = 0
    WHITE = 255

    draw.rectangle([0, 0, WIDTH - 1, HEIGHT - 1], fill=WHITE)

    # Outer border (2 px wide)
    draw.rectangle([8,  8,  WIDTH - 9,  HEIGHT - 9],  outline=BLACK, width=1)
    draw.rectangle([10, 10, WIDTH - 11, HEIGHT - 11], outline=BLACK, width=1)

    font_title = _load_font(48)   # ~18pt at 72 dpi → ~48px for a screen preview
    font_sub   = _load_font(24)

    title    = "Hello, World!"
    subtitle = 'Seeed XIAO 7.5" ePaper'

    tw, th = _text_size(draw, title, font_title)
    tx_off, ty_off = _text_offset(draw, title, font_title)

    cx = (WIDTH  - tw) // 2 - tx_off
    cy = (HEIGHT // 2) - th // 2 - ty_off - 20

    draw.text((cx, cy), title, fill=BLACK, font=font_title)

    sw, sh = _text_size(draw, subtitle, font_sub)
    sx_off, _ = _text_offset(draw, subtitle, font_sub)
    draw.text(((WIDTH - sw) // 2 - sx_off, cy + 80), subtitle, fill=BLACK, font=font_sub)

    # Decorative horizontal rule
    rule_y = cy + 120
    rule_x = (WIDTH - 300) // 2
    draw.line([(rule_x, rule_y), (rule_x + 300, rule_y)], fill=BLACK, width=1)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Preview hello_eink layout")
    parser.add_argument("--show", action="store_true", help="Open the image after saving")
    parser.add_argument("--out",  default="preview.png", help="Output file (default: preview.png)")
    args = parser.parse_args()

    # 1-bit image (like the real display)
    img  = Image.new("L", (WIDTH, HEIGHT), 255)
    draw = ImageDraw.Draw(img)
    draw_content(draw)

    # Quantise to strict 1-bit to show exactly what the display renders
    img_1bit = img.convert("1")

    out = Path(args.out)
    img_1bit.save(out)
    print(f"Saved {out}  ({WIDTH}x{HEIGHT}, 1-bit B&W)")

    if args.show:
        img_1bit.show()


if __name__ == "__main__":
    main()
