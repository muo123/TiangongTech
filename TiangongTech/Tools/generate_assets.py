#!/usr/bin/env python3
"""Draw all Tiangong Tech sprites, ModIcon, and the series preview card.

Generates:
- Textures/Things/Building/TiangongPowerSupply/TiangongPowerSupply.png (128x128)
- Textures/Things/Item/Resource/TiangongAlloy/TiangongAlloy.png (128x128)
- Textures/Things/Building/Research/TiangongArchiveTerminal/TiangongArchiveTerminal.png (256x256)
- Textures/Things/Building/Production/TiangongAlloyFurnace/TiangongAlloyFurnace.png (256x256)
- Textures/Things/Building/TiangongSuperconductingRing/TiangongSuperconductingRing.png (256x256)
- About/Preview.png (1234x500 deep-space brand banner with five module cards) and About/ModIcon.png (256x256 orbital 「天宫」 emblem)

All artwork is original procedural drawing at 4x (or 2x for the terminal),
then downsampled.
"""

from __future__ import annotations

from pathlib import Path
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont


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
    draw.text((left + 236, 249), "4,000 W", font=number_font, fill=ink)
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


BRAND_GOLD = (228, 196, 122)
BRAND_CYAN = (104, 212, 240)
BRAND_ICE = (234, 249, 255)


def _tracked_width(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, tracking: float) -> float:
    if not text:
        return 0.0
    return sum(draw.textlength(ch, font=font) for ch in text) + tracking * (len(text) - 1)


def _draw_tracked_centered(
    draw: ImageDraw.ImageDraw,
    cx: float,
    top: float,
    text: str,
    font: ImageFont.ImageFont,
    fill: tuple[int, int, int] | tuple[int, int, int, int],
    tracking: float,
) -> tuple[float, float, float, float]:
    width = _tracked_width(draw, text, font, tracking)
    bbox = draw.textbbox((0, 0), text, font=font)
    ink_h = bbox[3] - bbox[1]
    x = cx - width / 2.0
    y = top - bbox[1]
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill)
        x += draw.textlength(ch, font=font) + tracking
    return (cx - width / 2.0, top, cx + width / 2.0, top + ink_h)


def _draw_centered_ink(
    draw: ImageDraw.ImageDraw,
    cx: float,
    top: float,
    text: str,
    font: ImageFont.ImageFont,
    fill: tuple[int, int, int] | tuple[int, int, int, int],
) -> tuple[float, float, float, float]:
    """Draw text centered horizontally with its exact glyph ink box starting at `top`."""
    bbox = draw.textbbox((0, 0), text, font=font)
    ink_w = bbox[2] - bbox[0]
    ink_h = bbox[3] - bbox[1]
    x = cx - ink_w / 2.0 - bbox[0]
    y = top - bbox[1]
    draw.text((x, y), text, font=font, fill=fill)
    return (cx - ink_w / 2.0, top, cx + ink_w / 2.0, top + ink_h)


def _make_space_background(width: int, height: int, seed: int = 14040) -> Image.Image:
    """Deep-space navy-teal gradient with soft nebula glow, blueprint grid and seeded stars."""
    yy = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None, None]
    c0 = np.array([5, 13, 26], dtype=np.float32)
    c1 = np.array([9, 29, 50], dtype=np.float32)
    c2 = np.array([12, 47, 73], dtype=np.float32)
    first_half = np.minimum(1.0, yy * 2.0)
    second_half = np.maximum(0.0, yy * 2.0 - 1.0)
    base_col = np.where(yy <= 0.5, c0 * (1.0 - first_half) + c1 * first_half, c1 * (1.0 - second_half) + c2 * second_half)
    rgb = np.broadcast_to(base_col, (height, width, 3)).copy()

    xs = np.arange(width, dtype=np.float32)[None, :]
    ys = np.arange(height, dtype=np.float32)[:, None]
    for gx, gy, sigma, boost in (
        (width * 0.86, height * 0.14, width * 0.24, (8.0, 34.0, 50.0)),
        (width * 0.12, height * 0.88, width * 0.20, (5.0, 22.0, 36.0)),
    ):
        g = np.exp(-((xs - gx) ** 2 + (ys - gy) ** 2) / (2.0 * sigma ** 2))[..., None]
        rgb += g * np.array(boost, dtype=np.float32)[None, None, :]

    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB").convert("RGBA")

    grid_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid_layer)
    for x in range(0, width, 34):
        gd.line([(x, 0), (x, height)], fill=(96, 180, 212, 10), width=1)
    for y in range(0, height, 34):
        gd.line([(0, y), (width, y)], fill=(96, 180, 212, 10), width=1)
    img = Image.alpha_composite(img, grid_layer)

    star_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    sd = ImageDraw.Draw(star_layer)
    rng = random.Random(seed)
    for _ in range(max(40, int(width * height / 2400))):
        sx = rng.uniform(0, width)
        sy = rng.uniform(0, height)
        r = rng.choice((0.7, 0.8, 1.0, 1.2, 1.5))
        a = int(rng.uniform(45, 160))
        sd.ellipse((sx - r, sy - r, sx + r, sy + r), fill=(200, 236, 250, a))
    for _ in range(max(6, int(width * height / 60000))):
        sx = rng.uniform(0, width)
        sy = rng.uniform(0, height)
        sd.ellipse((sx - 1.4, sy - 1.4, sx + 1.4, sy + 1.4), fill=(230, 248, 255, 210))
        sd.line([(sx - 5, sy), (sx + 5, sy)], fill=(140, 218, 244, 70), width=1)
        sd.line([(sx, sy - 5), (sx, sy + 5)], fill=(140, 218, 244, 70), width=1)
    return Image.alpha_composite(img, star_layer)


def _draw_ice_giant(
    canvas: Image.Image,
    cx: float,
    cy: float,
    radius: float,
    ring_angle: float = -16.0,
    ring_alpha: int = 130,
    ry_factor: float = 0.40,
) -> None:
    """Composite a shaded banded ice giant with back/front orbital ring segments and limb glow."""
    w, h = canvas.size

    # Limb atmospheric glow behind the planet.
    glow_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow_layer)
    gd.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), outline=(88, 204, 238, int(150 * (ring_alpha / 130.0))), width=max(6, int(radius * 0.07)))
    canvas.alpha_composite(glow_layer.filter(ImageFilter.GaussianBlur(radius=radius * 0.06)))

    # Back half of tilted ring (angles 180..360 in screen coords).
    ring_back = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    rb = ImageDraw.Draw(ring_back)
    rx, ry = radius * 1.62, radius * ry_factor
    rb.arc((cx - rx, cy - ry, cx + rx, cy + ry), start=180, end=360, fill=(*BRAND_GOLD, ring_alpha), width=max(2, int(radius * 0.035)))
    rb.arc((cx - rx * 0.88, cy - ry * 0.88, cx + rx * 0.88, cy + ry * 0.88), start=180, end=360, fill=(*BRAND_CYAN, int(ring_alpha * 0.8)), width=max(1, int(radius * 0.02)))
    ring_back = ring_back.rotate(ring_angle, center=(cx, cy), resample=Image.Resampling.BICUBIC)
    canvas.alpha_composite(ring_back)

    # Shaded latitude bands of the ice giant.
    x0 = max(0, int(cx - radius - 4))
    x1 = min(w, int(cx + radius + 4))
    y0 = max(0, int(cy - radius - 4))
    y1 = min(h, int(cy + radius + 4))
    if x1 > x0 and y1 > y0:
        px = np.arange(x0, x1, dtype=np.float32)[None, :]
        py = np.arange(y0, y1, dtype=np.float32)[:, None]
        nx = (px - cx) / radius
        ny = (py - cy) / radius
        r2 = nx * nx + ny * ny
        inside = r2 <= 1.0
        nz = np.sqrt(np.maximum(0.0, 1.0 - r2))
        bands = (
            np.sin(ny * 13.0 + nx * 1.6) * 0.5
            + np.sin(ny * 29.0 - nx * 2.4) * 0.3
            + np.sin(ny * 53.0) * 0.2
        )
        t = np.clip(0.5 + bands * 0.5, 0.0, 1.0)[..., None]
        dark_teal = np.array([14, 52, 82], dtype=np.float32)
        pale_ice = np.array([88, 170, 198], dtype=np.float32)
        base = dark_teal * (1.0 - t) + pale_ice * t
        # Directional lighting (upper-left sun) + limb darkening.
        light = np.clip(0.42 + 0.58 * np.clip((-nx * 0.55 - ny * 0.65 + nz * 0.5 + 0.4), 0.0, 1.0), 0.25, 1.1)[..., None]
        planet_rgb = np.clip(base * light, 0, 255).astype(np.uint8)
        alpha = (inside * 255).astype(np.uint8)
        planet_rgba = np.dstack([planet_rgb, alpha])
        patch = Image.fromarray(planet_rgba, "RGBA")
        canvas.alpha_composite(patch, (x0, y0))

    # Front half of tilted ring crossing in front of the planet's lower hemisphere.
    ring_front = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    rf = ImageDraw.Draw(ring_front)
    rf.arc((cx - rx, cy - ry, cx + rx, cy + ry), start=0, end=180, fill=(*BRAND_GOLD, ring_alpha), width=max(2, int(radius * 0.035)))
    rf.arc((cx - rx * 0.88, cy - ry * 0.88, cx + rx * 0.88, cy + ry * 0.88), start=0, end=180, fill=(*BRAND_CYAN, int(ring_alpha * 0.85)), width=max(1, int(radius * 0.02)))
    ring_front = ring_front.rotate(ring_angle, center=(cx, cy), resample=Image.Resampling.BICUBIC)
    canvas.alpha_composite(ring_front)


def _draw_broadcast_waves(canvas: Image.Image, origin: tuple[float, float], radii: tuple[float, ...]) -> None:
    """Faint concentric narrow-band broadcast arcs fanning out into deep space."""
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    ox, oy = origin
    for r in radii:
        d.arc((ox - r, oy - r, ox + r, oy + r), start=128, end=212, fill=(120, 212, 240, 42), width=2)
    canvas.alpha_composite(layer)


def make_mod_icon(icon: Image.Image | None = None) -> Image.Image:
    """Minimalist tech ModIcon: flat deep-navy tile, clean broken-ring glyph and single crisp 「天」."""
    s = 2
    size = 256 * s
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    navy = (13, 30, 50, 255)
    cyan = (82, 210, 234, 255)
    off_white = (232, 246, 250, 255)

    # Flat solid rounded square with a restrained hairline border.
    draw.rounded_rectangle((6 * s, 6 * s, 250 * s, 250 * s), radius=42 * s, fill=navy, outline=(46, 108, 136, 255), width=2 * s)

    cx = cy = 128 * s
    # Single clean geometric ring arc with a deliberate technical break at upper-right.
    r_ring = 86 * s
    draw.arc((cx - r_ring, cy - r_ring, cx + r_ring, cy + r_ring), start=-48, end=292, fill=cyan, width=10 * s)
    # Crisp square node marking the ring terminals.
    import math
    for deg in (-48, 292):
        a = math.radians(deg)
        nx, ny = cx + r_ring * math.cos(a), cy + r_ring * math.sin(a)
        half = 6.5 * s
        draw.rectangle((nx - half, ny - half, nx + half, ny + half), fill=cyan)

    # Single bold glyph 「天」: only four strokes, highly legible even at 32x32 list size.
    font = load_font(r"C:\Windows\Fonts\msyhbd.ttc", 92 * s)
    ch = "天"
    bbox = draw.textbbox((0, 0), ch, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    assert math.hypot(tw / s, th / s) <= 128.0, f"ModIcon glyph exceeds inner ring: {tw / s:.1f}x{th / s:.1f}px"
    tx, ty = cx - tw / 2.0 - bbox[0], cy - th / 2.0 - bbox[1]
    draw.text((tx, ty), ch, font=font, fill=off_white)

    return canvas.resize((256, 256), Image.Resampling.LANCZOS)


def make_series_preview(
    battery: Image.Image | None = None,
    alloy: Image.Image | None = None,
    terminal: Image.Image | None = None,
    furnace: Image.Image | None = None,
    ring: Image.Image | None = None,
) -> Image.Image:
    """Pure brand key-art banner with generous, measured ink-to-ink line spacing."""
    width, height = 1234, 500
    img = _make_space_background(width, height, seed=202607)
    draw = ImageDraw.Draw(img)
    cx_mid = width / 2.0

    kicker_font = load_font(r"C:\Windows\Fonts\bahnschrift.ttf", 24)
    title_font = load_font(r"C:\Windows\Fonts\msyhbd.ttc", 140)
    lore1_font = load_font(r"C:\Windows\Fonts\msyhbd.ttc", 30)
    lore2_font = load_font(r"C:\Windows\Fonts\msyh.ttc", 27)
    tag_font = load_font(r"C:\Windows\Fonts\msyhbd.ttc", 23)

    # Pre-measure exact glyph ink boxes to lay out lines with fixed ink-to-ink gaps (no cramped baselines).
    def ink_metrics(text: str, font: ImageFont.ImageFont) -> tuple[int, int, tuple[int, int, int, int]]:
        b = draw.textbbox((0, 0), text, font=font)
        return b[2] - b[0], b[3] - b[1], b

    kicker_text = "TIANGONG TECH"
    kw_w = _tracked_width(draw, kicker_text, kicker_font, 5.0)
    kb = draw.textbbox((0, 0), kicker_text, font=kicker_font)
    kicker_h = kb[3] - kb[1]

    title_text = "天宫科技"
    tw, th, tb = ink_metrics(title_text, title_font)
    l1_text = "来自冰巨星轨道的沉默档案库"
    l1w, l1h, l1b = ink_metrics(l1_text, lore1_font)
    l2_text = "让光、热与金属，在循环中延续"
    l2w, l2h, l2b = ink_metrics(l2_text, lore2_font)
    tag_text = "纯闭环制造  ·  只用天宫合金"
    tagw, tagh, tagb = ink_metrics(tag_text, tag_font)

    # Vertical rhythm: explicit ink-to-ink gaps in pixels.
    kicker_top = 30
    title_top = kicker_top + kicker_h + 24
    l1_top = title_top + th + 34
    l2_top = l1_top + l1h + 22
    tag_cy = (l2_top + l2h + 26) + 25  # 26px gap below lore2 to pill top, pill height 50

    # Planet horizon placed safely below the tag pill.
    planet_r = 200
    planet_top = int(round(tag_cy + 25 + 18))
    planet_cy = planet_top + planet_r
    assert planet_top <= 425, f"Hero stack pushed planet horizon too low: {planet_top}px"

    # Background story art with the lower planet horizon.
    _draw_ice_giant(img, cx_mid, planet_cy, planet_r, ring_angle=0.0, ring_alpha=165, ry_factor=0.95)
    _draw_broadcast_waves(img, (cx_mid, planet_cy + 30), (260, 360, 470, 580))

    # Soft dark halo behind the whole text stack (keeps background art visible around it, text ultra crisp).
    halo = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    ImageDraw.Draw(halo).rounded_rectangle((247, 10, width - 247, planet_top - 8), radius=90, fill=(3, 11, 22, 210))
    img.alpha_composite(halo.filter(ImageFilter.GaussianBlur(28)))
    draw = ImageDraw.Draw(img)

    r_kicker = _draw_tracked_centered(draw, cx_mid, kicker_top, kicker_text, kicker_font, (242, 212, 140, 255), 5.0)

    title_glow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    ImageDraw.Draw(title_glow).text((cx_mid - tw / 2.0 - tb[0], title_top - tb[1]), title_text, font=title_font, fill=(64, 196, 238, 175))
    img.alpha_composite(title_glow.filter(ImageFilter.GaussianBlur(12)))
    draw = ImageDraw.Draw(img)
    draw.text((cx_mid - tw / 2.0 - tb[0], title_top - tb[1]), title_text, font=title_font, fill=(240, 252, 255))
    r_title = (cx_mid - tw / 2.0, float(title_top), cx_mid + tw / 2.0, float(title_top + th))

    r_lore1 = _draw_centered_ink(draw, cx_mid, l1_top, l1_text, lore1_font, (224, 245, 254, 255))
    r_lore2 = _draw_centered_ink(draw, cx_mid, l2_top, l2_text, lore2_font, (196, 232, 248, 255))

    pill_box = (cx_mid - tagw / 2.0 - 30, tag_cy - 25, cx_mid + tagw / 2.0 + 30, tag_cy + 25)
    draw.rounded_rectangle(pill_box, radius=25, fill=(8, 25, 44, 245), outline=(96, 186, 220, 255), width=2)
    draw.text((cx_mid - tagw / 2.0 - tagb[0], tag_cy - tagh / 2.0 - tagb[1]), tag_text, font=tag_font, fill=(236, 250, 255))
    r_tag = (cx_mid - tagw / 2.0, tag_cy - tagh / 2.0, cx_mid + tagw / 2.0, tag_cy + tagh / 2.0)

    # Verify comfortable ink-to-ink gaps and canvas/planet clearance.
    gaps = {
        "kicker->title": r_title[1] - r_kicker[3],
        "title->lore1": r_lore1[1] - r_title[3],
        "lore1->lore2": r_lore2[1] - r_lore1[3],
        "lore2->pill": pill_box[1] - r_lore2[3],
        "pill->planet": planet_top - pill_box[3],
    }
    expected_min = {"kicker->title": 20, "title->lore1": 30, "lore1->lore2": 20, "lore2->pill": 22, "pill->planet": 14}
    for k, g in gaps.items():
        assert g >= expected_min[k], f"Line spacing too tight ({k}): {g:.1f}px (min {expected_min[k]}px)"
    for rect, max_w in ((r_kicker, width - 120), (r_title, width - 120), (r_lore1, width - 120), (r_lore2, width - 120), (r_tag, width - 120)):
        assert (rect[2] - rect[0]) <= max_w, f"Horizontal overflow: {rect}"
    assert pill_box[3] < height - 30, f"Bottom stack too low: {pill_box}"

    print("Preview line gaps (px):", {k: round(v, 1) for k, v in gaps.items()}, f"planet_top={planet_top}")
    return img.convert("RGB")


def make_workshop_modules_overview(
    battery: Image.Image,
    alloy: Image.Image,
    terminal: Image.Image,
    furnace: Image.Image,
    ring: Image.Image,
) -> Image.Image:
    """Standalone item showcase banner for optional Steam Workshop screenshot/gallery upload.

    Stored outside mod runtime dirs (repo docs/workshop/). All card text is centered
    below the icon in a single clean 5-column landscape layout with width checks.
    """
    width, height = 1600, 560
    img = _make_space_background(width, height, seed=31415)
    _draw_ice_giant(img, 1480, 30, 210, ring_angle=-16.0, ring_alpha=110)
    halo = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    ImageDraw.Draw(halo).ellipse((width / 2 - 560, 16, width / 2 + 560, 136), fill=(3, 12, 24, 170))
    img.alpha_composite(halo.filter(ImageFilter.GaussianBlur(28)))
    draw = ImageDraw.Draw(img)

    kicker_font = load_font(r"C:\Windows\Fonts\bahnschrift.ttf", 14)
    title_font = load_font(r"C:\Windows\Fonts\msyhbd.ttc", 44)
    sub_font = load_font(r"C:\Windows\Fonts\msyh.ttc", 17)
    label_font = load_font(r"C:\Windows\Fonts\msyhbd.ttc", 22)
    body_font = load_font(r"C:\Windows\Fonts\msyh.ttc", 14)
    tag_font = load_font(r"C:\Windows\Fonts\bahnschrift.ttf", 12)
    footer_font = load_font(r"C:\Windows\Fonts\msyh.ttc", 14)

    r_k = _draw_tracked_centered(draw, width / 2, 22, "TIANGONG TECH  /  MODULE OVERVIEW", kicker_font, (*BRAND_GOLD, 255), 2.8)
    r_t = _draw_centered_ink(draw, width / 2, 46, "天宫科技 · 模块图鉴", title_font, (*BRAND_ICE, 255))
    r_s = _draw_centered_ink(draw, width / 2, 106, "纯闭环制造 · 所有天宫设备只消耗「天宫合金」· 四档难度按殖民地锁定", sub_font, (174, 216, 236, 255))
    assert r_k[3] < r_t[1] - 4 and r_t[3] < r_s[1] - 4, f"Header overlap: {r_k}, {r_t}, {r_s}"

    cards = [
        (furnace, "天宫合金熔炉", ["2×2 · 0 W 自供电", "开局附赠一台", "10 合金扩建 · 6 矿物熔炼"], "ALLOY FURNACE"),
        (alloy, "天宫合金", ["价值 0 · 闭环唯一建材", "按矿物价值自动配比", "6 种矿物可熔炼"], "TIANGONG ALLOY"),
        (battery, "天宫聚能电源", ["1×1 · 4,000 W 发电", "不可燃 · 美观 +50", "30 合金 · 1,600 研究点"], "POWER SUPPLY"),
        (ring, "天宫超导储能环", ["2×2 · 2,000 Wd 储能", "效率 95% · 不短路不爆炸", "30 合金 · 1,100 研究点"], "SUPERCONDUCTING"),
        (terminal, "天宫档案终端", ["2×2 · 研究设施", "高级研究台 +0.15 速度", "40 合金 · 2,400 研究点"], "ARCHIVE TERMINAL"),
    ]
    card_w, card_top, card_bottom = 284, 142, 498
    gap = 24
    total_w = 5 * card_w + 4 * gap
    margin_x = (width - total_w) / 2.0

    for i, (sprite, title, lines, tag) in enumerate(cards):
        x0 = margin_x + i * (card_w + gap)
        draw.rounded_rectangle((x0, card_top, x0 + card_w, card_bottom), radius=20, fill=(11, 34, 56, 240), outline=(64, 138, 174, 255), width=2)
        sprite_size = 136
        resized = sprite.resize((sprite_size, sprite_size), Image.Resampling.LANCZOS)
        img.alpha_composite(resized, (int(x0 + (card_w - sprite_size) / 2), 156))
        draw = ImageDraw.Draw(img)

        cx = x0 + card_w / 2.0
        r_ct = _draw_centered_ink(draw, cx, 300, title, label_font, (*BRAND_ICE, 255))
        assert (r_ct[2] - r_ct[0]) <= card_w - 24, f"Title overflows card: {title}"
        prev_bottom = r_ct[3]
        for j, line in enumerate(lines):
            r_l = _draw_centered_ink(draw, cx, 334 + j * 28, line, body_font, (178, 218, 236, 255))
            assert (r_l[2] - r_l[0]) <= card_w - 20, f"Spec line overflows card ({line}): {r_l[2] - r_l[0]:.1f}px"
            assert r_l[1] > prev_bottom + 3, f"Spec line overlap on {title}: {r_l} vs {prev_bottom}"
            prev_bottom = r_l[3]
        r_tag = _draw_tracked_centered(draw, cx, 468, tag, tag_font, (*BRAND_CYAN, 255), 1.4)
        assert (r_tag[2] - r_tag[0]) <= card_w - 20 and r_tag[3] < card_bottom - 8, f"Tag out of bounds on {title}: {r_tag}"

    footer = "注：造价与研究点均为标准难度基础值 · 熔炉与合金冶炼开局即解锁"
    r_f = _draw_centered_ink(draw, width / 2, 516, footer, footer_font, (134, 184, 210, 255))
    assert r_f[1] > card_bottom + 8 and r_f[3] <= height - 6, f"Footer out of bounds: {r_f}"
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


def draw_superconducting_ring_icon() -> Image.Image:
    """2x2 superconducting torus: bevelled teal stator ring, glowing flux arcs and suspended core."""
    size = 256
    s = 2  # 2x supersampling (512x512 -> 256x256)
    canvas = Image.new("RGBA", (size * s, size * s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    def sp_pts(pts: list[tuple[float, float]]) -> list[tuple[int, int]]:
        return [(int(round(x * s)), int(round(y * s))) for x, y in pts]

    def ellipse(radius: float, fill=None, outline=None, width: float = 1.0) -> None:
        r = radius * s
        cx = cy = 128 * s
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=fill, outline=outline, width=int(round(width * s)) if outline else 0)

    # Outer octagonal plinth in the shared navy/teal family silhouette.
    outline_pts = [(24, 70), (70, 24), (186, 24), (232, 70), (232, 186), (186, 232), (70, 232), (24, 186)]
    draw.polygon(sp_pts(outline_pts), fill=OUTLINE)
    shell_pts = [(33, 73), (73, 33), (183, 33), (223, 73), (223, 183), (183, 223), (73, 223), (33, 183)]
    draw.polygon(sp_pts(shell_pts), fill=SHELL)
    deck_pts = [(44, 78), (78, 44), (178, 44), (212, 78), (212, 178), (178, 212), (78, 212), (44, 178)]
    draw.polygon(sp_pts(deck_pts), fill=(14, 42, 66, 255))

    # Cryogenic torus body with bevelled outer and inner metallic rims.
    ellipse(90, fill=(26, 78, 108, 255))
    ellipse(85, fill=(62, 142, 176, 255), outline=(110, 198, 224, 255), width=2)
    ellipse(80, fill=(42, 108, 142, 255))

    # Magnetic flux channel (hollow ring groove).
    ellipse(60, fill=(10, 30, 48, 255))
    ellipse(73, outline=CORE_BLUE_DEEP, width=10)
    ellipse(73, outline=CORE_BLUE_LIGHT, width=5)

    import math
    # Bright superconducting arc segments around the flux channel.
    for base_deg in (0, 90, 180, 270):
        bbox = ((128 - 73) * s, (128 - 73) * s, (128 + 73) * s, (128 + 73) * s)
        draw.arc(bbox, start=base_deg + 14, end=base_deg + 76, fill=(196, 250, 255, 255), width=int(4 * s))

    # Four stator coil pods at the cardinal points, bridging plinth and torus.
    for deg in (-90, 0, 90, 180):
        a = math.radians(deg)
        cx = 128 + math.cos(a) * 76
        cy = 128 + math.sin(a) * 76
        half = 11.5
        draw.rounded_rectangle(
            ((cx - half) * s, (cy - half) * s, (cx + half) * s, (cy + half) * s),
            radius=int(4 * s),
            fill=(18, 52, 78, 255),
            outline=CORE_RIM,
            width=int(1.8 * s),
        )
        inner = 5.0
        draw.rounded_rectangle(
            ((cx - inner) * s, (cy - inner) * s, (cx + inner) * s, (cy + inner) * s),
            radius=int(2 * s),
            fill=CORE_BLUE_LIGHT,
        )

    # Suspended glowing energy core floating in the hollow center of the ring.
    ellipse(26, outline=(64, 178, 216, 255), width=2)
    ellipse(18, fill=CORE_BLUE_LIGHT)
    ellipse(11, fill=CORE_RIM)
    ellipse(6, fill=(238, 254, 255, 255))

    return canvas.resize((size, size), Image.Resampling.LANCZOS)


def main() -> None:
    texture_path = ROOT / "Textures" / "Things" / "Building" / "TiangongPowerSupply" / "TiangongPowerSupply.png"
    alloy_path = ROOT / "Textures" / "Things" / "Item" / "Resource" / "TiangongAlloy" / "TiangongAlloy.png"
    terminal_path = ROOT / "Textures" / "Things" / "Building" / "Research" / "TiangongArchiveTerminal" / "TiangongArchiveTerminal.png"
    furnace_path = ROOT / "Textures" / "Things" / "Building" / "Production" / "TiangongAlloyFurnace" / "TiangongAlloyFurnace.png"
    ring_path = ROOT / "Textures" / "Things" / "Building" / "TiangongSuperconductingRing" / "TiangongSuperconductingRing.png"
    preview_path = ROOT / "About" / "Preview.png"
    icon_path = ROOT / "About" / "ModIcon.png"
    for output in (texture_path, alloy_path, terminal_path, furnace_path, ring_path, preview_path, icon_path):
        output.parent.mkdir(parents=True, exist_ok=True)

    icon = draw_icon()
    icon.save(texture_path, format="PNG", optimize=True)
    alloy = draw_alloy_icon()
    alloy.save(alloy_path, format="PNG", optimize=True)
    terminal = draw_terminal_icon()
    terminal.save(terminal_path, format="PNG", optimize=True)
    furnace = draw_furnace_icon()
    furnace.save(furnace_path, format="PNG", optimize=True)
    ring = draw_superconducting_ring_icon()
    ring.save(ring_path, format="PNG", optimize=True)
    preview = make_series_preview()
    preview.save(preview_path, format="PNG", optimize=True)
    mod_icon = make_mod_icon()
    mod_icon.save(icon_path, format="PNG", optimize=True)
    # Optional Steam Workshop gallery image (kept outside mod runtime dirs in repo docs/workshop/).
    workshop_dir = ROOT.parent / "docs" / "workshop"
    workshop_dir.mkdir(parents=True, exist_ok=True)
    workshop_overview = workshop_dir / "Modules_Overview.png"
    make_workshop_modules_overview(icon, alloy, terminal, furnace, ring).save(workshop_overview, format="PNG", optimize=True)
    # Uniform 160x160 module icons for inline Steam Workshop [img] links (native size on Steam, no text scaling).
    icons_dir = workshop_dir / "icons"
    icons_dir.mkdir(parents=True, exist_ok=True)
    inline_icons = [
        ("TiangongAlloyFurnace.png", furnace),
        ("TiangongAlloy.png", alloy),
        ("TiangongPowerSupply.png", icon),
        ("TiangongSuperconductingRing.png", ring),
        ("TiangongArchiveTerminal.png", terminal),
    ]
    for fname, sprite in inline_icons:
        sprite.resize((160, 160), Image.Resampling.LANCZOS).save(icons_dir / fname, format="PNG", optimize=True)
    for path in (texture_path, alloy_path, terminal_path, furnace_path, ring_path, preview_path, icon_path, workshop_overview):
        with Image.open(path) as im:
            print(f"Wrote {path} ({im.size[0]}x{im.size[1]}, {im.mode})")


if __name__ == "__main__":
    main()
