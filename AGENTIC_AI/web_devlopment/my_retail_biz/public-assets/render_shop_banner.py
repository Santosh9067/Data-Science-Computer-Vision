from PIL import Image, ImageEnhance, ImageFilter, ImageOps
from pathlib import Path

source = Path(__file__).with_name("shop.png")
with Image.open(source).convert("RGB") as original:
    # Preserve the original sign and tighten the crop around its important content.
    width, height = original.size
    left = int(width * 0.035)
    top = int(height * 0.04)
    right = int(width * 0.965)
    bottom = int(height * 0.985)
    sign = original.crop((left, top, right, bottom))

    sign = ImageEnhance.Sharpness(sign).enhance(1.18)
    sign = ImageEnhance.Contrast(sign).enhance(1.08)
    sign = ImageEnhance.Color(sign).enhance(1.08)

    canvas = Image.new("RGB", (1600, 900), "#f7f0e2")
    fitted = ImageOps.contain(sign, (1528, 828), method=Image.Resampling.LANCZOS)
    x = (1600 - fitted.width) // 2
    y = (900 - fitted.height) // 2

    canvas.paste(fitted, (x, y))

    # Draw clean gold and cream frame insets with Pillow primitives.
    from PIL import ImageDraw
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((18, 18, 1581, 881), outline="#c99a48", width=6)
    draw.rectangle((30, 30, 1569, 869), outline="#fffaf0", width=3)

    canvas.save(source, format="PNG", quality=95, optimize=True)
