"""Render the retro GIFs used by the /pinnacle/ pages.

Usage:
    uv run --with pillow --with numpy bin/pinnacle_graphics.py LOGO.png pinnacle/gr
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT_DIR = Path("/System/Library/Fonts/Supplemental")
WORK_SIZE = (900, 675)
PRISM = [(450, 188), (283, 472), (617, 472)]
INNER_RAYS = [(355, 335), (505, 286), (528, 290), (565, 382), (540, 380)]
OUTER_RAYS = [(495, 292), (900, 135), (900, 385), (535, 385)]
BEAM = [(0, 115), (385, 290), (385, 385), (0, 235)]

SKY = (102, 153, 255)
NAVY = (0, 0, 102)
RED = (153, 0, 0)
BAR_BLUE = (0, 51, 102)
YELLOW = (255, 255, 51)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)

# Every entry is a colour from the 216-colour web-safe cube.
PALETTE = np.array(
    [
        (0x00, 0x00, 0x00),
        (0x00, 0x00, 0x33),
        (0x00, 0x00, 0x66),
        (0x33, 0x00, 0x66),
        (0x33, 0x33, 0x66),
        (0x33, 0x66, 0x99),
        (0x66, 0x99, 0xCC),
        (0x99, 0xCC, 0xCC),
        (0xCC, 0xFF, 0xFF),
        (0xFF, 0xFF, 0xFF),
        (0xFF, 0x00, 0x00),
        (0x99, 0x00, 0x00),
        (0xFF, 0xFF, 0x00),
        (0xFF, 0xCC, 0x00),
        (0x99, 0x66, 0x00),
        (0x00, 0x33, 0xCC),
        (0x33, 0x66, 0xFF),
        (0x99, 0x33, 0x99),
        (0x00, 0x66, 0x66),
        (0x66, 0x33, 0x99),
    ],
    dtype=float,
)
BAYER = (
    np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5
) / 16 - 0.5
# Columns of the degree-6 basis for 1, v, v^2, u, uv and u^2.
QUADRATIC = [0, 1, 2, 7, 8, 13]
DITHER_SPREAD = 72

NAV_ITEMS = {
    "index": "Welcome",
    "new": "What's New",
    "only": "Only at Pinnacle",
    "corp": "About the Company",
    "search": "Search Our Site",
    "contact": "Contact Us",
}
HEADINGS = {
    "new": "New!",
    "announce": "Pinnacle Announces",
    "other": "Other Pinnacle Sites",
    "sections": "About the Sections",
    "whatsnew": "What's New",
    "only": "Only at Pinnacle",
    "corp": "About the Company",
    "search": "Search Our Site",
    "contact": "Contact Us",
    "try": "Try Pinnacle",
    "copyright": "Copyright",
}


def main() -> None:
    """Write every graphic to the output directory."""
    logo_path, out = Path(sys.argv[1]), Path(sys.argv[2])
    logo = Image.open(logo_path).convert("RGB").resize(WORK_SIZE, Image.LANCZOS)
    lit = np.asarray(logo, dtype=float)
    dark = remove_light(lit)

    save_light_show(lit, dark, (138, 128, 762, 650), (124, 104), 1, out / "logo")
    save_light_show(lit, dark, (0, 0, 900, 675), (197, 148), 2, out / "hero")
    save_light_show(lit, dark, (0, 150, 900, 381), (234, 60), 1, out / "banner")
    for page in [*NAV_ITEMS, "try"]:
        save_gif(draw_navbar(page), out / f"nav_{page}.gif")
    for name, text in HEADINGS.items():
        save_gif(draw_heading(text), out / f"head_{name}.gif")
    save_gif(draw_title(), out / "title.gif")
    save_gif(draw_tile("PINNACLE", "Access"), out / "access.gif")
    save_gif(draw_tile("PINNACLE", "Find"), out / "find.gif")
    save_gif(draw_background(), out / "backgrnd.gif")


def polygon_mask(points: list[tuple[int, int]]) -> np.ndarray:
    """Return a boolean mask of a polygon in working coordinates."""
    mask = Image.new("1", WORK_SIZE)
    ImageDraw.Draw(mask).polygon(points, fill=1)
    return np.asarray(mask)


def remove_light(lit: np.ndarray) -> np.ndarray:
    """Return the logo with its beam and rays painted out."""
    height, width, _ = lit.shape
    y, x = np.mgrid[0:height, 0:width]
    u, v = x / width - 0.5, y / height - 0.5
    basis = np.stack([u**i * v**j for i in range(7) for j in range(7 - i)], axis=-1)
    prism = polygon_mask(PRISM)
    outside_light = (polygon_mask(BEAM) | polygon_mask(OUTER_RAYS)) & ~prism
    inside_light = polygon_mask(INNER_RAYS) & prism
    core = polygon_mask([(450, 215), (305, 460), (595, 460)])
    dark = lit.copy()
    for target, known in (
        (outside_light, ~prism & ~outside_light & (y < 570)),
        (inside_light & core, core & ~inside_light),
    ):
        terms = basis if target is outside_light else basis[..., QUADRATIC]
        weights, *_ = np.linalg.lstsq(terms[known][::7], lit[known][::7], rcond=None)
        dark[target] = np.clip(terms[target] @ weights, 0, 255)
    # The prism's bright edge is patched with a clean stretch from further up it.
    rows, columns = np.nonzero(inside_light & ~core & (x > 450))
    dark[rows, columns] = lit[rows - 94, columns - 55]
    return dark


def save_light_show(
    lit: np.ndarray,
    dark: np.ndarray,
    box: tuple[int, int, int, int],
    size: tuple[int, int],
    scale: int,
    stem: Path,
) -> None:
    """Save an animated GIF of light splitting, and a still for reduced motion."""
    small_lit, small_dark = (shrink(layer, box, size) for layer in (lit, dark))
    x = np.linspace(box[0], box[2], size[0])[None, :, None]
    enter, hold, leave = 14, 36, 14
    frames = []
    for step in range(enter + hold + leave):
        head = box[0] + (box[2] - box[0]) * step / enter
        tail = box[0] + (box[2] - box[0]) * (step - enter - hold) / leave
        visible = (x <= head) & (x >= tail)
        pulse = 0.74 + 0.26 * np.sin(2 * np.pi * (x / 225 - step / 12))
        light = small_dark + (small_lit - small_dark) * visible * pulse
        frames.append(dither(light, scale))
    frames[0].save(
        stem.with_suffix(".gif"),
        save_all=True,
        append_images=frames[1:],
        duration=90,
        loop=0,
        optimize=False,
    )
    dither(small_lit, scale).save(stem.with_name(f"{stem.name}_still.gif"))


def shrink(
    layer: np.ndarray, box: tuple[int, int, int, int], size: tuple[int, int]
) -> np.ndarray:
    """Crop and downsample one layer."""
    image = Image.fromarray(layer.astype(np.uint8)).crop(box)
    return np.asarray(image.resize(size, Image.LANCZOS), dtype=float)


def dither(pixels: np.ndarray, scale: int) -> Image.Image:
    """Apply 4x4 ordered dithering against the web-safe palette."""
    height, width, _ = pixels.shape
    threshold = np.tile(BAYER, (height // 4 + 1, width // 4 + 1))[:height, :width]
    noisy = pixels + threshold[..., None] * DITHER_SPREAD
    distance = ((noisy[:, :, None] - PALETTE) ** 2).sum(axis=-1)
    image = Image.fromarray(distance.argmin(axis=-1).astype(np.uint8), mode="P")
    image.putpalette(PALETTE.astype(np.uint8).tobytes())
    return image.resize((width * scale, height * scale), Image.NEAREST)


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    """Load a period-appropriate system font."""
    return ImageFont.truetype(str(FONT_DIR / f"{name}.ttf"), size)


def shadow_text(
    draw: ImageDraw.ImageDraw,
    centre: tuple[int, int],
    text: str,
    face: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int],
    shadow: tuple[int, int, int] = BLACK,
) -> None:
    """Draw centred text with a hard one-pixel drop shadow."""
    x, y = centre
    draw.text((x + 1, y + 1), text, font=face, fill=shadow, anchor="mm")
    draw.text((x, y), text, font=face, fill=fill, anchor="mm")


def draw_title() -> Image.Image:
    """Draw the company wordmark that sits above the logo."""
    image = Image.new("RGB", (132, 44), SKY)
    draw = ImageDraw.Draw(image)
    shadow_text(draw, (66, 15), "PINNACLE", font("Arial Black", 20), WHITE)
    shadow_text(draw, (66, 33), "SPARSE SYSTEMS", font("Arial Bold", 12), WHITE)
    return image


def draw_navbar(current: str) -> Image.Image:
    """Draw the navigation image, highlighting the current page."""
    image = Image.new("RGB", (132, 370), SKY)
    draw = ImageDraw.Draw(image)
    draw.rectangle((9, 4, 122, 17), fill=(0, 51, 153))
    draw.text(
        (66, 11),
        "Visit these areas:",
        font=font("Arial Bold", 11),
        fill=WHITE,
        anchor="mm",
    )
    for row, (page, label) in enumerate(NAV_ITEMS.items()):
        y = 36 + row * 33
        active = page == current
        shadow_text(
            draw,
            (66, y),
            label,
            font("Arial Bold", 12),
            NAVY if active else WHITE,
            (153, 204, 255) if active else BLACK,
        )
        draw.line((9, y + 16, 122, y + 16), fill=(51, 102, 204))
    draw.polygon([(66, 228), (28, 294), (104, 294)], fill=(102, 102, 153))
    draw.polygon([(66, 244), (42, 286), (90, 286)], fill=SKY)
    shadow_text(draw, (66, 266), "Try", font("Arial Bold", 17), YELLOW)
    shadow_text(draw, (66, 289), "PINNACLE", font("Arial Black", 20), YELLOW)
    shadow_text(draw, (66, 310), "Now!", font("Arial Bold", 17), YELLOW)
    shadow_text(draw, (66, 336), "You Already", font("Arial Bold", 12), WHITE)
    shadow_text(draw, (66, 351), "Have.", font("Arial Bold", 12), WHITE)
    return image


def draw_heading(text: str) -> Image.Image:
    """Draw a section heading: red text over a blue tab and rule."""
    image = Image.new("RGB", (394, 19), WHITE)
    draw = ImageDraw.Draw(image)
    face = font("Arial Black", 13)
    tab = max(90, int(draw.textlength(text, font=face)) + 8)
    draw.rectangle((0, 12, tab, 18), fill=BAR_BLUE)
    draw.line((0, 18, 393, 18), fill=BAR_BLUE)
    draw.text(
        (1, 13),
        text,
        font=face,
        fill=RED,
        anchor="ls",
        stroke_width=1,
        stroke_fill=WHITE,
    )
    draw.text((1, 13), text, font=face, fill=RED, anchor="ls")
    return image


def draw_tile(top: str, bottom: str) -> Image.Image:
    """Draw a 90x50 product button with a dithered spectrum."""
    width, height = 90, 50
    y, x = np.mgrid[0:height, 0:width].astype(float)
    pixels = np.zeros((height, width, 3))
    pixels[..., 2] = 40 + 70 * y / height
    slope = (y - 25) / np.maximum(x - 30, 1)
    for low, high, colour in (
        (-0.42, -0.16, (255, 0, 0)),
        (-0.13, 0.13, (255, 224, 0)),
        (0.16, 0.42, (20, 70, 230)),
    ):
        ray = (x > 30) & (slope > low) & (slope < high)
        pixels[ray] = np.array(colour) * (0.45 + 0.55 * x[ray] / width)[:, None]
    pixels[(x <= 30) & (abs(y - 25) < 1.5)] = 255
    image = dither(pixels, 1).convert("RGB")
    draw = ImageDraw.Draw(image)
    draw.polygon([(30, 10), (14, 39), (46, 39)], fill=(153, 204, 204), outline=WHITE)
    shadow_text(draw, (45, 9), top, font("Arial Bold", 11), WHITE)
    shadow_text(draw, (54, 39), bottom, font("Arial Black", 15), YELLOW)
    draw.rectangle((0, 0, width - 1, height - 1), outline=(102, 153, 204))
    return image


def draw_background() -> Image.Image:
    """Draw the wide page tile: a blue rail, then white."""
    image = Image.new("RGB", (2600, 3), WHITE)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 141, 2), fill=SKY)
    draw.line((142, 0, 142, 2), fill=(51, 102, 204))
    return image


def save_gif(image: Image.Image, path: Path) -> None:
    """Quantise to a small palette and save."""
    image.quantize(48, dither=Image.Dither.NONE).save(path)


if __name__ == "__main__":
    main()
