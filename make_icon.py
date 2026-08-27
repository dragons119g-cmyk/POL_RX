from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

output = Path("POL_RX.ico")
sizes = [256, 128, 64, 48, 32, 16]
images = []

for size in sizes:
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    margin = max(2, size // 32)
    draw.rounded_rectangle((margin, margin, size - margin, size - margin), radius=size // 7, fill="#0879c9", outline="#b9e5ff", width=max(1, size // 32))
    draw.ellipse((size * 0.09, size * 0.09, size * 0.91, size * 0.91), outline="#56bdf2", width=max(1, size // 24))
    font_size = max(8, int(size * 0.27))
    font = None
    for font_path in ("C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"):
        try:
            font = ImageFont.truetype(font_path, font_size)
            break
        except OSError:
            pass
    if font is None:
        font = ImageFont.load_default()
    for text, y_factor in (("POL", 0.25), ("RX", 0.55)):
        bounds = draw.textbbox((0, 0), text, font=font)
        text_width = bounds[2] - bounds[0]
        text_height = bounds[3] - bounds[1]
        x = (size - text_width) / 2
        y = size * y_factor - text_height / 2
        draw.text((x + max(1, size // 128), y + max(1, size // 128)), text, font=font, fill="#064d83")
        draw.text((x, y), text, font=font, fill="white")
    images.append(image)

images[0].save(output, format="ICO", sizes=[(size, size) for size in sizes])
print(output)
