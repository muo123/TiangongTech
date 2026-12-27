#!/usr/bin/env python3
"""Draw all Tiangong Tech sprites, ModIcon, and the series preview card.

Generates:
- Textures/Things/Building/TiangongPowerSupply/TiangongPowerSupply.png (128x128)
- Textures/Things/Item/Resource/TiangongAlloy/TiangongAlloy.png (128x128)
- Textures/Things/Building/Research/TiangongArchiveTerminal/TiangongArchiveTerminal.png (256x256)
- Textures/Things/Building/Production/TiangongAlloyFurnace/TiangongAlloyFurnace.png (256x256)
- About/Preview.png (1234x500 four-module series card) and About/ModIcon.png (256x256)

All artwork is original procedural drawing at 4x (or 2x for the terminal),
then downsampled.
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
    draw.text((left - 3, 79), "天宫聚能电源", font=title_font, fill=ink)
    draw_tracked(draw, (left + 2, 176), "TIANGONG AETHER CELL BATTERY", subtitle_font, sky, 2.5)
    draw.line([(left, 225), (1187, 225)], fill=(141, 188, 210), width=2)
    draw.line([(left, 225), (left + 94, 225)], fill=(22, 151, 205), width=4)

    draw.text((left - 2, 249), "1 × 1", font=number_font, fill=royal)
    draw.text((left + 2, 322), "占地一格", font=label_font, fill=body)
    draw.text((left + 236, 249), "8,000 W", font=number_font, fill=ink)
    draw.text((left + 240, 322), "持续输出 · 无需燃料", font=label_font, fill=body)

    chips = ["精致美观", "不可燃", "无需燃料", "合金建造"]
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


def make_series_preview(battery: Image.Image, alloy: Image.Image, terminal: Image.Image, furnace: Image.Image) -> Image.Image:
    """Series preview card featuring the four modules currently in the archive."""
    width, height = 1234, 500
    img = make_background(width, height)
    draw = ImageDraw.Draw(img)

    title_font = load_font(r"C:\Windows\Fonts\msyhbd.ttc", 50)
    kicker_font = load_font(r"C:\Windows\Fonts\bahnschrift.ttf", 17)
    label_font = load_font(r"C:\Windows\Fonts\msyhbd.ttc", 23)
    body_font = load_font(r"C:\Windows\Fonts\msyh.ttc", 15)
    footer_font = load_font(r"C:\Windows\Fonts\msyh.ttc", 16)

    ink = (8, 39, 61)
    royal = (16, 108, 166)
    body = (36, 72, 95)

    draw_tracked(draw, (32, 24), "RIMWORLD 1.7  /  TIANGONG TECHNOLOGY ARCHIVE", kicker_font, royal, 1.8)
    draw.text((28, 46), "天宫科技", font=title_font, fill=ink)
    draw.text((245, 72), "纯闭环制造 · 只用天宫合金 · 不可交易", font=body_font, fill=body)

    cards = [
        (28, battery, "天宫聚能电源", "8,000 W 供电 · 合金建造"),
        (326, alloy, "天宫合金", "多矿物按价值熔炼"),
        (624, terminal, "天宫档案终端", "高级研究台 +0.25 速度"),
        (922, furnace, "天宫合金熔炉", "开局附赠 · 0 W 自供电"),
    ]
    card_w = 284
    for x0, sprite, title, subtitle in cards:
        draw.rounded_rectangle((x0 + 4, 133, x0 + card_w + 4, 456), radius=24, fill=(15, 93, 132, 18))
        draw.rounded_rectangle((x0, 129, x0 + card_w, 452), radius=24, fill=(246, 252, 254, 255), outline=(126, 186, 214, 255), width=2)
        draw.rounded_rectangle((x0 + 12, 141, x0 + card_w - 12, 440), radius=17, outline=(176, 216, 233, 255), width=1)
        sprite_size = 192
        resized = sprite.resize((sprite_size, sprite_size), Image.Resampling.LANCZOS)
        img.alpha_composite(resized, (int(x0 + (card_w - sprite_size) / 2), 150))
        draw = ImageDraw.Draw(img)
        title_width = draw.textlength(title, font=label_font)
        draw.text((x0 + (card_w - title_width) / 2, 354), title, font=label_font, fill=ink)
        sub_width = draw.textlength(subtitle, font=body_font)
        draw.text((x0 + (card_w - sub_width) / 2, 398), subtitle, font=body_font, fill=body)

    draw.text((32, 467), "开局自带合金科技 + 一台合金熔炉 · 用普通矿物熔出合金 · 建造全部天宫设备", font=footer_font, fill=(67, 111, 135))
    return img.convert("RGB")


def draw_alloy_icon() -> Image.Image:
    """Two stacked, bevelled alloy ingots in the mod's navy/teal/aqua palette."""
    design_size = 256
    canvas = Image.new("RGBA", (design_size * SUPERSAMPLE, design_size * SUPERSAMPLE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    outline = (5, 20, 36, 255)
    side_left = (22, 62, 92, 255)
    side_right = (38, 95, 128, 255)
    top_metal = (146, 190, 212, 255)
    top_bevel = (94, 148, 178, 255)
    seam = (120, 230, 250, 255)

    def ingot(ox: float, oy: float) -> None:
        nonlocal canvas, draw
        polygon(draw, [
            (ox + 8, oy + 40), (ox + 40, oy + 6), (ox + 100, oy + 6), (ox + 132, oy + 37),
            (ox + 132, oy + 66), (ox + 100, oy + 96), (ox + 40, oy + 96), (ox + 8, oy + 66),
        ], outline)
        left = [(ox + 16, oy + 40), (ox + 44, oy + 66), (ox + 44, oy + 88), (ox + 16, oy + 62)]
        front = [(ox + 44, oy + 66), (ox + 96, oy + 66), (ox + 124, oy + 40), (ox + 124, oy + 62), (ox + 96, oy + 88), (ox + 44, oy + 88)]
        top = [(ox + 16, oy + 40), (ox + 44, oy + 14), (ox + 96, oy + 14), (ox + 124, oy + 40), (ox + 96, oy + 66), (ox + 44, oy + 66)]
        polygon(draw, left, side_left)
        polygon(draw, front, side_right)
        polygon(draw, top, top_bevel)
        inner = [(ox + 24, oy + 40), (ox + 48, oy + 20), (ox + 92, oy + 20), (ox + 116, oy + 40), (ox + 92, oy + 60), (ox + 48, oy + 60)]
        polygon(draw, inner, top_metal)
        # Glowing energy seam across the ingot's core.
        rr(draw, (ox + 52, oy + 34, ox + 88, oy + 46), 3, fill=seam)

    # Back/upper ingot and front/lower ingot.
    ingot(102, 28)
    ingot(20, 112)
    canvas = canvas.resize((ICON_SIZE, ICON_SIZE), Image.Resampling.LANCZOS)
    return canvas


def draw_terminal_icon() -> Image.Image:
    """2x2 archive terminal plinth with concentric holographic decoding rings."""
    size = 256
    n = size * 2
    canvas = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    def b2(x1: float, y1: float, x2: float, y2: float) -> tuple[int, int, int, int]:
        return (int(x1 * 2), int(y1 * 2), int(x2 * 2), int(y2 * 2))

    # Outer plinth silhouette (chamfered square, matches battery family).
    outline_pts = [(28, 74), (74, 28), (182, 28), (228, 74), (228, 182), (182, 228), (74, 228), (28, 182)]
    draw.polygon([(x * 2, y * 2) for x, y in outline_pts], fill=OUTLINE)
    shell_pts = [(38, 78), (78, 38), (178, 38), (218, 78), (218, 178), (178, 218), (78, 218), (38, 178)]
    draw.polygon([(x * 2, y * 2) for x, y in shell_pts], fill=SHELL)

    # Recessed dark-teal deck.
    deck_pts = [(52, 82), (82, 52), (174, 52), (204, 82), (204, 174), (174, 204), (82, 204), (52, 174)]
    draw.polygon([(x * 2, y * 2) for x, y in deck_pts], fill=(16, 48, 74, 255))
    draw.line([(x * 2, y * 2) for x, y in deck_pts + [deck_pts[0]]], fill=(76, 164, 196, 255), width=3)

    # Concentric decoding rings.
    cx, cy = 128 * 2, 128 * 2
    for radius, width, colour in (
        (66, 6, (36, 118, 158, 255)),
        (54, 5, CORE_BLUE_LIGHT),
        (34, 4, CORE_RIM),
    ):
        r = radius * 2
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=colour, width=width)

    # Glowing central core.
    r_core = 18 * 2
    draw.ellipse((cx - r_core, cy - r_core, cx + r_core, cy + r_core), fill=CORE_RIM)
    r_inner = 11 * 2
    draw.ellipse((cx - r_inner, cy - r_inner, cx + r_inner, cy + r_inner), fill=(235, 253, 255, 255))

    # Three orbiting data nodes at 120-degree intervals, echoing the three cycle arrows.
    import math
    for deg in (-90, 30, 150):
        angle = math.radians(deg)
        nx = cx + int(round(math.cos(angle) * 60 * 2))
        ny = cy + int(round(math.sin(angle) * 60 * 2))
        nr = 10 * 2
        draw.ellipse((nx - nr, ny - nr, nx + nr, ny + nr), fill=OUTLINE)
        nr2 = 7 * 2
        draw.ellipse((nx - nr2, ny - nr2, nx + nr2, ny + nr2), fill=CORE_BLUE_LIGHT)
        # Data trace from deck corner toward node.
    for (x1, y1, x2, y2) in ((62, 82, 86, 98), (194, 82, 170, 98), (128, 194, 128, 186)):
        draw.line((x1 * 2, y1 * 2, x2 * 2, y2 * 2), fill=CORE_RIM, width=5)

    return canvas.resize((size, size), Image.Resampling.LANCZOS)


def draw_furnace_icon() -> Image.Image:
    """2x2 arc furnace with a glowing cyan chamber and magnetic clamp frame."""
    size = 256
    canvas = Image.new("RGBA", (size * 2, size * 2), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    outline_pts = [(26, 72), (72, 26), (184, 26), (230, 72), (230, 184), (184, 230), (72, 230), (26, 184)]
    draw.polygon([(x * 2, y * 2) for x, y in outline_pts], fill=OUTLINE)
    shell_pts = [(36, 76), (76, 36), (180, 36), (220, 76), (220, 180), (180, 220), (76, 220), (36, 180)]
    draw.polygon([(x * 2, y * 2) for x, y in shell_pts], fill=SHELL)

    body_pts = [(48, 80), (80, 48), (176, 48), (208, 80), (208, 176), (176, 208), (80, 208), (48, 176)]
    draw.polygon([(x * 2, y * 2) for x, y in body_pts], fill=(20, 56, 84, 255))
    draw.line([(x * 2, y * 2) for x, y in body_pts + [body_pts[0]]], fill=(110, 196, 224, 255), width=4)

    for pts in (
        [(62, 62), (98, 62), (98, 78), (78, 98), (62, 98)],
        [(158, 62), (194, 62), (194, 98), (178, 98), (158, 78)],
        [(62, 158), (78, 158), (98, 178), (98, 194), (62, 194)],
        [(178, 158), (194, 158), (194, 194), (158, 194), (158, 178)],
    ):
        draw.polygon([(x * 2, y * 2) for x, y in pts], fill=(72, 142, 176, 255), outline=CORE_RIM)

    cx, cy = 128 * 2, 128 * 2
    for radius, colour in ((56, CORE_BLUE_DEEP), (44, CORE_BLUE_LIGHT), (28, (150, 235, 255, 255)), (14, (242, 254, 255, 255))):
        r = radius * 2
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=colour)

    import math
    for deg in (0, 120, 240):
        a = math.radians(deg)
        x1, y1 = cx + int(round(math.cos(a) * 20 * 2)), cy + int(round(math.sin(a) * 20 * 2))
        x2, y2 = cx + int(round(math.cos(a) * 44 * 2)), cy + int(round(math.sin(a) * 44 * 2))
        draw.line((x1, y1, x2, y2), fill=OUTLINE, width=6)

    return canvas.resize((size, size), Image.Resampling.LANCZOS)


def main() -> None:
    texture_path = ROOT / "Textures" / "Things" / "Building" / "TiangongPowerSupply" / "TiangongPowerSupply.png"
    alloy_path = ROOT / "Textures" / "Things" / "Item" / "Resource" / "TiangongAlloy" / "TiangongAlloy.png"
    terminal_path = ROOT / "Textures" / "Things" / "Building" / "Research" / "TiangongArchiveTerminal" / "TiangongArchiveTerminal.png"
    furnace_path = ROOT / "Textures" / "Things" / "Building" / "Production" / "TiangongAlloyFurnace" / "TiangongAlloyFurnace.png"
    preview_path = ROOT / "About" / "Preview.png"
    icon_path = ROOT / "About" / "ModIcon.png"
    for output in (texture_path, alloy_path, terminal_path, furnace_path, preview_path, icon_path):
        output.parent.mkdir(parents=True, exist_ok=True)

    icon = draw_icon()
    icon.save(texture_path, format="PNG", optimize=True)
    alloy = draw_alloy_icon()
    alloy.save(alloy_path, format="PNG", optimize=True)
    terminal = draw_terminal_icon()
    terminal.save(terminal_path, format="PNG", optimize=True)
    furnace = draw_furnace_icon()
    furnace.save(furnace_path, format="PNG", optimize=True)
    preview = make_series_preview(icon, alloy, terminal, furnace)
    preview.save(preview_path, format="PNG", optimize=True)
    mod_icon = make_mod_icon(icon)
    mod_icon.save(icon_path, format="PNG", optimize=True)
    for path in (texture_path, alloy_path, terminal_path, furnace_path, preview_path, icon_path):
        with Image.open(path) as im:
            print(f"Wrote {path} ({im.size[0]}x{im.size[1]}, {im.mode})")


if __name__ == "__main__":
    main()
