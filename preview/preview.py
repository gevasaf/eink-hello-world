#!/usr/bin/env python3
"""
preview.py — PC preview for hello_eink.ino

Renders the 800x480 1-bit layout:
  Left  panel: Hello, World!
  Right panel: Tel Aviv live weather (fetched from wttr.in — no API key needed)

Usage:
    pip install -r requirements.txt
    python preview.py           # fetches real weather, saves preview.png
    python preview.py --show    # also opens the image
    python preview.py --weather "Rain,14,12,80,3.5"  # override with manual data
      format: condition,temp,feels_like,humidity,wind_mps
      conditions: Clear | Clouds | PartlyCloudy | Rain | Thunderstorm | Snow | Mist
"""

import argparse
import json
import math
import urllib.request
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    raise SystemExit("Pillow not installed. Run: pip install -r requirements.txt")

# ---------------------------------------------------------------------------
# Weather fetch (wttr.in — free, no key required)
# ---------------------------------------------------------------------------

# wttr.in weather codes → our icon condition names
_WTTR_CODE_MAP = {
    113: "Clear",
    116: "PartlyCloudy",
    119: "Clouds", 122: "Clouds",
    143: "Mist",   248: "Mist",  260: "Mist",
    176: "Rain",   263: "Rain",  266: "Rain",
    281: "Rain",   284: "Rain",  293: "Rain",
    296: "Rain",   299: "Rain",  302: "Rain",
    305: "Rain",   308: "Rain",  311: "Rain",
    314: "Rain",   317: "Rain",  320: "Rain",
    353: "Rain",   356: "Rain",  359: "Rain",
    179: "Snow",   182: "Snow",  185: "Snow",
    227: "Snow",   230: "Snow",  323: "Snow",
    326: "Snow",   329: "Snow",  332: "Snow",
    335: "Snow",   338: "Snow",  350: "Snow",
    362: "Snow",   365: "Snow",  368: "Snow",
    371: "Snow",   374: "Snow",  377: "Snow",
    200: "Thunderstorm", 386: "Thunderstorm",
    389: "Thunderstorm", 392: "Thunderstorm", 395: "Thunderstorm",
}

def fetch_weather(city: str = "Tel Aviv") -> dict:
    url = f"https://wttr.in/{urllib.parse.quote(city)}?format=j1"
    print(f"Fetching weather from wttr.in for {city}...")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "curl/7.0"})
        with urllib.request.urlopen(req, timeout=8) as r:
            data = json.loads(r.read())
        cur = data["current_condition"][0]
        code = int(cur["weatherCode"])
        condition = _WTTR_CODE_MAP.get(code, "Mist")
        desc = cur["weatherDesc"][0]["value"].lower()
        temp = float(cur["temp_C"])
        feels = float(cur["FeelsLikeC"])
        humidity = int(cur["humidity"])
        wind_mps = round(float(cur["windspeedKmph"]) / 3.6, 1)
        print(f"  {temp}°C  {desc}  (code {code} → {condition})")
        return {"condition": condition, "description": desc,
                "temp": temp, "feels_like": feels,
                "humidity": humidity, "wind_mps": wind_mps}
    except Exception as e:
        print(f"  fetch failed ({e}), using mock data")
        return MOCK_WEATHER

import urllib.parse  # needed by fetch_weather above

# ---------------------------------------------------------------------------
# Canvas
# ---------------------------------------------------------------------------
WIDTH  = 800
HEIGHT = 480
DIVIDER_X = WIDTH // 2

BLACK = 0
WHITE = 255

# ---------------------------------------------------------------------------
# Fonts
# ---------------------------------------------------------------------------

def _load_font(size: int) -> ImageFont.FreeTypeFont:
    candidates = [
        "/usr/share/fonts/truetype/freefont/FreeMonoBold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/Library/Fonts/Courier New Bold.ttf",
        "/System/Library/Fonts/Supplemental/Courier New Bold.ttf",
        "C:/Windows/Fonts/courbd.ttf",
        "C:/Windows/Fonts/consola.ttf",
    ]
    for p in candidates:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _bbox(draw, text, font):
    b = draw.textbbox((0, 0), text, font=font)
    return b[2] - b[0], b[3] - b[1], b[0], b[1]   # w, h, off_x, off_y


def _centered_x(draw, text, font, left, right):
    w, _, ox, _ = _bbox(draw, text, font)
    return left + (right - left - w) // 2 - ox

# ---------------------------------------------------------------------------
# Icons  (mirror the Arduino primitive drawing)
# ---------------------------------------------------------------------------

def _draw_circle_outline(draw, cx, cy, r, width=3):
    for t in range(width):
        draw.ellipse([cx - r + t, cy - r + t, cx + r - t, cy + r - t], outline=BLACK)


def draw_sun(draw, cx, cy, r):
    inner = r // 2
    # rays
    for deg in range(0, 360, 45):
        rad = math.radians(deg)
        x1 = cx + int((inner + 4) * math.cos(rad))
        y1 = cy + int((inner + 4) * math.sin(rad))
        x2 = cx + int(r * math.cos(rad))
        y2 = cy + int(r * math.sin(rad))
        draw.line([x1, y1, x2, y2], fill=BLACK, width=3)
    # disc
    draw.ellipse([cx - inner, cy - inner, cx + inner, cy + inner], fill=BLACK)
    core = r // 3
    draw.ellipse([cx - core, cy - core, cx + core, cy + core], fill=WHITE)


def draw_cloud(draw, cx, cy, r, fill=BLACK, outline_only=False):
    br = r * 5 // 12
    parts = [
        (cx - br, cy,      br),
        (cx + br, cy,      br),
        (cx,      cy - br // 2, br * 3 // 2),
    ]
    for px, py, pr in parts:
        draw.ellipse([px - pr, py - pr, px + pr, py + pr],
                     fill=fill if not outline_only else None,
                     outline=BLACK if outline_only else None)
    draw.rectangle([cx - 2*br, cy, cx + 2*br, cy + br], fill=fill)
    if not outline_only:
        # re-draw top parts to clean up rectangle overlap
        for px, py, pr in parts:
            draw.ellipse([px - pr + 3, py - pr + 3, px + pr - 3, py + pr - 3], fill=fill)


def draw_cloud_outline(draw, cx, cy, r):
    """Draw a cloud as a filled black shape with a white inset (outline effect)."""
    draw_cloud(draw, cx, cy, r, fill=BLACK)
    draw_cloud(draw, cx, cy, r - 4, fill=WHITE)


def draw_partly_cloudy(draw, cx, cy, r):
    draw_sun(draw, cx - r // 4, cy - r // 4, r * 3 // 5)
    draw_cloud_outline(draw, cx + r // 5, cy + r // 5, r * 3 // 5)


def draw_rain(draw, cx, cy, r):
    draw_cloud_outline(draw, cx, cy - r // 5, r * 4 // 5)
    drops = 5
    for i in range(drops):
        dx = cx - r // 2 + i * (r // (drops - 1))
        dy = cy + r // 3 + (i % 2) * 8
        draw.line([dx, dy, dx - 4, dy + 14], fill=BLACK, width=2)


def draw_thunderstorm(draw, cx, cy, r):
    draw_cloud_outline(draw, cx, cy - r // 4, r * 4 // 5)
    bx, by = cx, cy + r // 5
    draw.polygon([(bx-10, by), (bx+5, by), (bx, by+18)], fill=BLACK)
    draw.polygon([(bx, by+12), (bx+14, by+12), (bx+4, by+30)], fill=BLACK)


def draw_snow(draw, cx, cy, r):
    for deg in range(0, 360, 60):
        rad = math.radians(deg)
        draw.line([cx, cy, cx + int(r * math.cos(rad)), cy + int(r * math.sin(rad))],
                  fill=BLACK, width=3)
    cr = r // 6
    draw.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=BLACK)


def draw_mist(draw, cx, cy, r):
    for i in range(-2, 3):
        y = cy + i * (r // 4)
        draw.line([cx - r, y, cx + r, y], fill=BLACK, width=3)


ICON_MAP = {
    "Clear":        draw_sun,
    "PartlyCloudy": draw_partly_cloudy,
    "Clouds":       draw_cloud_outline,
    "Rain":         draw_rain,
    "Drizzle":      draw_rain,
    "Thunderstorm": draw_thunderstorm,
    "Snow":         draw_snow,
    "Mist":         draw_mist,
    "Fog":          draw_mist,
    "Haze":         draw_mist,
}

# ---------------------------------------------------------------------------
# Panels
# ---------------------------------------------------------------------------

def draw_hello_panel(draw, font_large, font_small):
    left, right = 18, DIVIDER_X - 8

    title = "Hello, World!"
    w, h, ox, oy = _bbox(draw, title, font_large)
    cx = left + (right - left - w) // 2 - ox
    cy = HEIGHT // 2 - h - 10 - oy
    draw.text((cx, cy), title, fill=BLACK, font=font_large)

    sub = 'Seeed XIAO 7.5" ePaper'
    w2, _, ox2, _ = _bbox(draw, sub, font_small)
    draw.text((left + (right - left - w2) // 2 - ox2, cy + h + 18),
              sub, fill=BLACK, font=font_small)

    rule_len = 200
    rule_x = left + (right - left - rule_len) // 2
    rule_y = cy + h + 46
    draw.line([rule_x, rule_y, rule_x + rule_len, rule_y], fill=BLACK, width=1)


def draw_weather_panel(draw, font_large, font_small, wx: dict):
    left  = DIVIDER_X + 10
    right = WIDTH - 18
    pw    = right - left

    # City
    city = "Tel Aviv"
    w, _, ox, _ = _bbox(draw, city, font_small)
    draw.text((left + (pw - w) // 2 - ox, 40), city, fill=BLACK, font=font_small)

    # Icon
    icon_cx, icon_cy, icon_r = left + pw // 2, 165, 60
    icon_fn = ICON_MAP.get(wx["condition"], draw_mist)
    icon_fn(draw, icon_cx, icon_cy, icon_r)

    # Temperature
    temp_str = f"{wx['temp']:.0f}°C"
    w, _, ox, _ = _bbox(draw, temp_str, font_large)
    draw.text((left + (pw - w) // 2 - ox, 255), temp_str, fill=BLACK, font=font_large)

    # Description
    desc = wx["description"]
    w, _, ox, _ = _bbox(draw, desc, font_small)
    draw.text((left + (pw - w) // 2 - ox, 305), desc, fill=BLACK, font=font_small)

    # Detail lines
    line1 = f"Feels {wx['feels_like']:.0f}°C"
    line2 = f"Hum {wx['humidity']}%  Wind {wx['wind_mps']:.1f}m/s"
    for i, line in enumerate([line1, line2]):
        w, _, ox, _ = _bbox(draw, line, font_small)
        draw.text((left + (pw - w) // 2 - ox, 348 + i * 32),
                  line, fill=BLACK, font=font_small)

# ---------------------------------------------------------------------------
# Main canvas
# ---------------------------------------------------------------------------

def render(wx: dict) -> Image.Image:
    img  = Image.new("L", (WIDTH, HEIGHT), WHITE)
    draw = ImageDraw.Draw(img)

    font_large = _load_font(48)
    font_small = _load_font(22)

    # Background
    draw.rectangle([0, 0, WIDTH - 1, HEIGHT - 1], fill=WHITE)

    # Border
    draw.rectangle([8,  8,  WIDTH - 9,  HEIGHT - 9],  outline=BLACK, width=1)
    draw.rectangle([10, 10, WIDTH - 11, HEIGHT - 11], outline=BLACK, width=1)

    # Divider
    draw.line([DIVIDER_X, 18, DIVIDER_X, HEIGHT - 19], fill=BLACK, width=1)

    draw_hello_panel(draw, font_large, font_small)
    draw_weather_panel(draw, font_large, font_small, wx)

    return img.convert("1")

# ---------------------------------------------------------------------------

MOCK_WEATHER = {
    "condition":   "Clear",
    "description": "clear sky",
    "temp":        26.0,
    "feels_like":  25.0,
    "humidity":    65,
    "wind_mps":    4.2,
}

def parse_weather_arg(s: str) -> dict:
    parts = s.split(",")
    return {
        "condition":   parts[0],
        "description": parts[0].lower(),
        "temp":        float(parts[1]),
        "feels_like":  float(parts[2]),
        "humidity":    int(parts[3]),
        "wind_mps":    float(parts[4]),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--show",    action="store_true")
    parser.add_argument("--out",     default="preview.png")
    parser.add_argument("--weather", default=None,
                        help="condition,temp,feels,humidity,wind  e.g. Rain,14,12,80,3.5")
    args = parser.parse_args()

    wx = parse_weather_arg(args.weather) if args.weather else fetch_weather()

    img = render(wx)
    out = Path(args.out)
    img.save(out)
    print(f"Saved {out}  ({WIDTH}x{HEIGHT}, 1-bit)")

    if args.show:
        img.show()


if __name__ == "__main__":
    main()
