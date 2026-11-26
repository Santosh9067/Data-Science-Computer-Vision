from PIL import Image, ImageDraw, ImageFont, ImageFilter
from pathlib import Path
import math

W, H = 1600, 900

MAROON = "#741f2d"
MAROON_DARK = "#4d111d"
GOLD = "#d0a24f"
CREAM = "#fbf5e7"
GREEN = "#1f4a3a"
INK = "#2d2522"

font_path = r"C:\Windows\Fonts\Nirmala.ttc"
serif_path = r"C:\Windows\Fonts\georgia.ttf"
serif_bold_path = r"C:\Windows\Fonts\georgiab.ttf"


def hindi(size, bold=False):
    try:
        return ImageFont.truetype(font_path, size, layout_engine=ImageFont.Layout.RAQM)
    except TypeError:
        return ImageFont.truetype(font_path, size)


def latin(size, bold=False):
    path = serif_bold_path if bold else serif_path
    return ImageFont.truetype(path, size)


canvas = Image.new("RGBA", (W, H), MAROON_DARK)
base = ImageDraw.Draw(canvas)

# Subtle traditional pattern and warm glow.
for y in range(0, H, 58):
    for x in range(0, W, 58):
        cx, cy = x + 29, y + 29
        base.ellipse((cx - 2, cy - 2, cx + 2, cy + 2), fill=(208, 162, 79, 22))
        base.arc((cx - 18, cy - 18, cx + 18, cy + 18), 20, 160, fill=(208, 162, 79, 24), width=2)

glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
gd = ImageDraw.Draw(glow)
gd.ellipse((780, -260, 1750, 700), fill=(201, 154, 72, 55))
glow = glow.filter(ImageFilter.GaussianBlur(46))
canvas.alpha_composite(glow)

base = ImageDraw.Draw(canvas)

# Left content panel.
base.rounded_rectangle((58, 58, 970, 842), radius=24, fill=(251, 245, 231, 246), outline=GOLD, width=4)
base.rounded_rectangle((74, 74, 954, 826), radius=18, outline=(116, 31, 45, 105), width=2)

# Decorative top marks.
for i, x in enumerate((112, 134, 156)):
    base.ellipse((x, 96, x + 12, 108), fill=GOLD)
base.line((180, 102, 430, 102), fill=GOLD, width=3)

base.text((112, 112), "चौरसिया पान पैलेस", font=hindi(62), fill=MAROON)
base.text((112, 205), "प्रीमियम स्वाद", font=hindi(86), fill=MAROON_DARK)
base.rounded_rectangle((112, 324, 765, 410), radius=10, fill=GREEN)
base.text((140, 335), "विशेष मीठा पान", font=hindi(40), fill=CREAM)

base.text((112, 448), "प्रीमियम पान विकल्प", font=hindi(34), fill=GREEN)
base.rounded_rectangle((112, 520, 830, 602), radius=36, fill=CREAM, outline=(208, 162, 79, 220), width=3)
base.text((150, 538), "मीठा पान  •  विशेष पान", font=hindi(28), fill=MAROON)

base.rounded_rectangle((112, 648, 644, 720), radius=36, fill=MAROON)
base.text((150, 661), "सौखीलाल चौरसिया  |  774592404", font=hindi(24), fill=CREAM)

# Right visual: premium paan platter, botanical detail and incense sticks.
base.rounded_rectangle((1000, 58, 1542, 842), radius=280, fill=(232, 208, 159, 255), outline=GOLD, width=5)

# Gold rings and leaf pattern.
base.ellipse((1028, 92, 1510, 574), outline=(116, 31, 45, 120), width=3)
base.ellipse((1062, 126, 1476, 540), outline=(201, 154, 72, 170), width=2)

# Paan plate shadow.
base.ellipse((1054, 450, 1488, 702), fill=(92, 55, 31, 95))
base.ellipse((1068, 418, 1474, 660), fill=(244, 235, 210, 255), outline=GOLD, width=8)
base.ellipse((1110, 458, 1432, 620), fill=(194, 145, 74, 255))

# Green betel leaves.
for angle, cx, cy in ((-28, 1235, 518), (18, 1288, 518), (72, 1338, 500)):
    leaf = Image.new("RGBA", (240, 120), (0, 0, 0, 0))
    ld = ImageDraw.Draw(leaf)
    ld.ellipse((12, 18, 228, 102), fill=(47, 112, 72, 255), outline=(25, 78, 47, 255), width=3)
    ld.line((22, 60, 218, 60), fill=(180, 194, 121, 190), width=3)
    leaf = leaf.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    canvas.alpha_composite(leaf, (cx - leaf.width // 2, cy - leaf.height // 2))

base = ImageDraw.Draw(canvas)
# Paan filling and garnish.
for cx, cy, r, color in ((1210, 520, 34, "#efe3a3"),(1270, 505, 26, "#b83043"),(1340, 530, 38, "#f7edd2"),(1290, 568, 22, "#d7a54a"),(1380, 562, 28, "#f7edd2"),(1168, 566, 18, "#c99a48")):
    base.ellipse((cx-r,cy-r,cx+r,cy+r), fill=color, outline="#7a342d", width=2)

# Incense sticks as elegant accents.
for i in range(7):
    x = 1445 - i * 12
    y = 650 + i * 6
    base.line((x, y, x - 210, y - 58), fill=(238, 216, 176, 210), width=5)

# Meetha paan label on the right keeps the visual product-focused.
base.rounded_rectangle((1018, 710, 1524, 806), radius=48, fill=MAROON)
base.text((1090, 728), "मीठा पान", font=hindi(27), fill=CREAM)

# Fine border and file metadata.
base.rounded_rectangle((18, 18, 1582, 882), radius=10, outline=GOLD, width=5)
base.rounded_rectangle((30, 30, 1570, 870), radius=8, outline=(251, 245, 231, 230), width=2)

canvas.convert("RGB").save(Path(__file__).with_name("shop.png"), quality=95, optimize=True)
