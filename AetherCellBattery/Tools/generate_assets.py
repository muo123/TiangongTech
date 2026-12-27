#!/usr/bin/env python3
"""Draw the Tiangong Aether Cell Battery sprite, ModIcon, and a restrained preview card.

The runtime PNG is a chamfered-square sci-fi battery with a deliberately
thick two-layer shell. An 8px deep-navy outer outline and a 7px teal casing
surround the central blue panel, keeping the frame unmistakable even at
small game scale. There are no end caps, LEDs, vents, handles, or socket
shapes. The mark is three circular arrows surrounding a lightning bolt,
traced from the supplied reference. All other artwork is original
procedural drawing at 4x, then downsampled.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
ICON_SIZE = 128
SUPERSAMPLE = 4
N = ICON_SIZE * SUPERSAMPLE

# Reference aqua palette, now used as a lit display set into a dark teal shell.
OUTLINE = (5, 20, 36, 255)
SHELL = (38, 95, 128, 255)
CORE_BLUE_LIGHT = (53, 173, 236, 255)
CORE_BLUE_DEEP = (24, 116, 190, 255)
CORE_RIM = (140, 224, 243, 255)
GLYPH = (151, 238, 253, 255)
CYCLE_POWER_SOURCE = ROOT / "Tools" / "assets" / "cycle_power_reference.png"


def box(x1: float, y1: float, x2: float, y2: float) -> tuple[int, int, int, int]:
    return tuple(int(round(value * SUPERSAMPLE)) for value in (x1, y1, x2, y2))


def rr(
    draw: ImageDraw.ImageDraw,
    bounds: tuple[float, float, float, float],
    radius: float,
    *,
    fill: tuple[int, int, int, int] | None = None,
    outline: tuple[int, int, int, int] | None = None,
    width: float = 0,
) -> None:
    draw.rounded_rectangle(
        box(*bounds),
        radius=int(round(radius * SUPERSAMPLE)),
        fill=fill,
        outline=outline,
        width=int(round(width * SUPERSAMPLE)) if width else 0,
    )


def polygon(draw: ImageDraw.ImageDraw, points: list[tuple[float, float]], fill: tuple[int, int, int, int]) -> None:
    draw.polygon(
        [(int(round(x * SUPERSAMPLE)), int(round(y * SUPERSAMPLE))) for x, y in points],
        fill=fill,
    )


def gradient_rr(
    bounds: tuple[float, float, float, float],
    radius: float,
    top: tuple[int, int, int, int],
    bottom: tuple[int, int, int, int],
) -> Image.Image:
    """Vertical two-colour gradient clipped to one rounded rectangle."""
    mask = Image.new("L", (N, N), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        box(*bounds),
        radius=int(round(radius * SUPERSAMPLE)),
        fill=255,
    )
    t = np.linspace(0.0, 1.0, N, dtype=np.float32)[:, None, None]
    top_rgb = np.array(top[:3], dtype=np.float32)[None, None, :]
    bottom_rgb = np.array(bottom[:3], dtype=np.float32)[None, None, :]
    column = top_rgb * (1.0 - t) + bottom_rgb * t
    rgb = np.repeat(column, N, axis=1)
    data = np.zeros((N, N, 4), dtype=np.uint8)
    data[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    data[..., 3] = np.asarray(mask, dtype=np.uint8)
    return Image.fromarray(data, "RGBA")


def cycle_power_glyph(size: int) -> Image.Image:
    """Recolour the supplied black-on-white mark for the blue panel."""
    with Image.open(CYCLE_POWER_SOURCE) as source:
        grey = source.convert("L")
        # Black becomes opaque and near-white becomes transparent while keeping
        # the anti-aliased edges of the reference silhouette.
        levels = [
            int(round(255 * max(0.0, min(1.0, (245 - value) / (245 - 15)))))
            for value in range(256)
        ]
        alpha = grey.point(levels).resize((size, size), Image.Resampling.LANCZOS)
        glyph = Image.new("RGBA", (size, size), GLYPH)
        glyph.putalpha(alpha)
        return glyph


def draw_icon() -> Image.Image:
    canvas = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    # Chamfered-square battery with an even thicker two-layer shell:
    # 8px deep-navy outer outline followed by a 7px teal casing.
    polygon(
        draw,
        [(17, 43), (31, 25), (97, 25), (111, 43), (111, 85), (97, 103), (31, 103), (17, 85)],
        OUTLINE,
    )
    polygon(
        draw,
        [(25, 44), (37.5, 33), (90.5, 33), (103, 44), (103, 84), (90.5, 95), (37.5, 95), (25, 84)],
        SHELL,
    )

    # One enlarged subtly graded blue panel, separated from the shell by a
    # single restrained cyan rim. No dark recess or extra frame.
    panel_bounds = (32, 40, 96, 88)
    panel = gradient_rr(panel_bounds, 8.5, CORE_BLUE_LIGHT, CORE_BLUE_DEEP)
    canvas = Image.alpha_composite(canvas, panel)
    draw = ImageDraw.Draw(canvas)
    rr(draw, panel_bounds, 8.5, outline=CORE_RIM, width=0.95)

    # Supplied cycle-power mark: three circular arrows around a lightning bolt,
    # recoloured to a bright electric cyan that reads as energy, not a white
    # medical emblem.
    glyph_size = 38
    glyph = cycle_power_glyph(glyph_size * SUPERSAMPLE)
    glyph_left = int(round((64.0 - glyph_size / 2.0) * SUPERSAMPLE))
    glyph_top = int(round((64.0 - glyph_size / 2.0) * SUPERSAMPLE))
    canvas.alpha_composite(glyph, (glyph_left, glyph_top))

    return canvas.resize((ICON_SIZE, ICON_SIZE), Image.Resampling.LANCZOS)


def load_font(path: str, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def draw_tracked(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    text: str,
    use_font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    fill: tuple[int, int, int],
    tracking: float,
) -> None:
    x, y = xy
    for char in text:
        draw.text((x, y), char, font=use_font, fill=fill)
        x += draw.textlength(char, font=use_font) + tracking


def make_background(width: int, height: int) -> Image.Image:
    """An ice-white field fading into a pale aqua wash."""
    yy = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None, None]
    top = np.array([250, 253, 254], dtype=np.float32)[None, None, :]
    bottom = np.array([209, 237, 248], dtype=np.float32)[None, None, :]
    rgb = np.repeat(top * (1.0 - yy) + bottom * yy, width, axis=1)
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


def make_preview(icon: Image.Image) -> Image.Image:
    width, height = 1234, 500
    img = make_background(width, height)
    draw = ImageDraw.Draw(img)

    # Airy ice-aqua icon field with a restrained teal-blue outline.
    draw.rounded_rectangle((48, 40, 468, 462), radius=25, fill=(15, 93, 132, 24))
    draw.rounded_rectangle((44, 34, 464, 458), radius=24, fill=(244, 251, 253, 255), outline=(91, 161, 199, 255), width=2)
    draw.rounded_rectangle((56, 46, 452, 446), radius=17, outline=(161, 207, 227, 255), width=1)
    large_icon = icon.resize((392, 392), Image.Resampling.LANCZOS)
    img.alpha_composite(large_icon, (58, 46))
    draw = ImageDraw.Draw(img)

    title_font = load_font(r"C:\Windows\Fonts\msyhbd.ttc", 72)
    kicker_font = load_font(r"C:\Windows\Fonts\bahnschrift.ttf", 18)
    subtitle_font = load_font(r"C:\Windows\Fonts\bahnschrift.ttf", 28)
    number_font = load_font(r"C:\Windows\Fonts\bahnschrift.ttf", 63)
    label_font = load_font(r"C:\Windows\Fonts\msyh.ttc", 25)
    chip_font = load_font(r"C:\Windows\Fonts\msyh.ttc", 20)
    footer_font = load_font(r"C:\Windows\Fonts\bahnschrift.ttf", 16)

    left = 522
    ink = (8, 39, 61)
    royal = (16, 108, 166)
    sky = (22, 126, 174)
    body = (36, 72, 95)

    draw_tracked(draw, (left, 51), "RIMWORLD 1.7 MOD  /  ONE-TILE POWER", kicker_font, royal, 2.1)
    draw.text((left - 3, 79), "天宫聚能电池", font=title_font, fill=ink)
    draw_tracked(draw, (left + 2, 176), "TIANGONG AETHER CELL BATTERY", subtitle_font, sky, 2.5)
    draw.line([(left, 225), (1187, 225)], fill=(141, 188, 210), width=2)
    draw.line([(left, 225), (left + 94, 225)], fill=(22, 151, 205), width=4)

    draw.text((left - 2, 249), "1 × 1", font=number_font, fill=royal)
    draw.text((left + 2, 322), "占地一格", font=label_font, fill=body)
    draw.text((left + 236, 249), "8,000 W", font=number_font, fill=ink)
    draw.text((left + 240, 322), "持续输出 · 无需燃料", font=label_font, fill=body)

    chips = ["大师级美观", "不可燃", "无技能门槛", "无需研究"]
    x = left
    for text in chips:
        chip_width = int(draw.textlength(text, font=chip_font)) + 31
        draw.rounded_rectangle((x, 373, x + chip_width, 416), radius=11, fill=(221, 243, 250, 255), outline=(112, 179, 211, 255), width=2)
        draw.text((x + 15, 381), text, font=chip_font, fill=(12, 74, 112))
        x += chip_width + 11

    draw.line([(left, 437), (1187, 437)], fill=(143, 193, 214), width=1)
    draw_tracked(
        draw,
        (left + 2, 454),
        "1 STEEL + 1 INDUSTRIAL COMPONENT   /   PURE XML   /   NO DEPENDENCIES",
        footer_font,
        (67, 111, 135),
        1.15,
    )
    return img.convert("RGB")


def make_mod_icon(icon: Image.Image) -> Image.Image:
    badge = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    draw = ImageDraw.Draw(badge)
    draw.rounded_rectangle((5, 5, 250, 250), radius=38, fill=(239, 250, 253, 255), outline=(76, 149, 187, 255), width=5)
    draw.rounded_rectangle((17, 17, 238, 238), radius=29, outline=(165, 208, 226, 255), width=2)
    badge.alpha_composite(icon.resize((220, 220), Image.Resampling.LANCZOS), (18, 18))
    return badge


def main() -> None:
    texture_path = ROOT / "Textures" / "Things" / "Building" / "AetherCellBattery" / "AetherCellBattery.png"
    preview_path = ROOT / "About" / "Preview.png"
    icon_path = ROOT / "About" / "ModIcon.png"
    for output in (texture_path, preview_path, icon_path):
        output.parent.mkdir(parents=True, exist_ok=True)

    icon = draw_icon()
    icon.save(texture_path, format="PNG", optimize=True)
    preview = make_preview(icon)
    preview.save(preview_path, format="PNG", optimize=True)
    mod_icon = make_mod_icon(icon)
    mod_icon.save(icon_path, format="PNG", optimize=True)
    print(f"Wrote {texture_path} ({icon.size[0]}x{icon.size[1]})")
    print(f"Wrote {preview_path} ({preview.size[0]}x{preview.size[1]})")
    print(f"Wrote {icon_path} ({mod_icon.size[0]}x{mod_icon.size[1]})")


if __name__ == "__main__":
    main()
