#!/usr/bin/env python3
"""Draw all Tiangong Tech sprites, ModIcon, and the series preview card.

Generates:
- Textures/Things/Building/TiangongPowerSupply/TiangongPowerSupply.png (256x256, 2x2 footprint)
- Textures/Things/Item/Resource/TiangongAlloy/TiangongAlloy.png (128x128)
- Textures/Things/Building/Research/TiangongArchiveTerminal/TiangongArchiveTerminal.png (256x256)
- Textures/Things/Building/Production/TiangongAlloyFurnace/TiangongAlloyFurnace.png (256x256)
- Textures/Things/Building/TiangongSuperconductingRing/TiangongSuperconductingRing.png (256x256)
- Textures/Things/Item/Resource/TiangongSuperconductingAlloy/TiangongSuperconductingAlloy.png (128x128)
- Textures/Things/Building/Production/TiangongMatterReconstructor/TiangongMatterReconstructor.png (256x256)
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
    """Tiangong Power Supply: 2x2 top-down superconducting arc-core generator (256x256, stator coils + plasma core)."""
    global SUPERSAMPLE, N
    saved_s, saved_n = SUPERSAMPLE, N
    SUPERSAMPLE, N = saved_s * 2, saved_n * 2
    try:
        return _draw_power_supply_2x2()
    finally:
        SUPERSAMPLE, N = saved_s, saved_n


def _draw_power_supply_2x2() -> Image.Image:
    s = SUPERSAMPLE
    canvas = Image.new("RGBA", (N, N), (0, 0, 0, 0))

    # Soft plasma corona glow, strictly masked to radius 50 (keeps >=14px transparent margin on every side).
    glow = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse(box(24, 24, 104, 104), fill=(48, 206, 248, 90))
    glow = glow.filter(ImageFilter.GaussianBlur(7 * s))
    mask = Image.new("L", (N, N), 0)
    ImageDraw.Draw(mask).ellipse(box(14, 14, 114, 114), fill=255)
    clipped_alpha = Image.fromarray(
        (np.asarray(glow.getchannel("A"), dtype=np.uint16) * np.asarray(mask, dtype=np.uint16) // 255).astype(np.uint8),
        mode="L",
    )
    glow.putalpha(clipped_alpha)
    canvas = Image.alpha_composite(canvas, glow)
    draw = ImageDraw.Draw(canvas)

    # Four diagonal shock-absorbing floor anchor plates for the heavy 2x2 machine base.
    import math as _m
    for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        cx0, cy0 = 64.0 + sx * 37.0, 64.0 + sy * 37.0
        # Strut from housing toward diagonal foot
        draw.line(
            [(int(round((64.0 + sx * 26.0) * s)), int(round((64.0 + sy * 26.0) * s))),
             (int(round((64.0 + sx * 39.0) * s)), int(round((64.0 + sy * 39.0) * s)))],
            fill=(28, 48, 68, 255), width=int(round(8.0 * s)),
        )
        # Chamfered square foot pad centered at cx0, cy0 (half-extent 7.2 -> stays >= 18 logical margin)
        hw, ch = 7.2, 2.2
        pad = [
            (cx0 - hw + ch, cy0 - hw), (cx0 + hw - ch, cy0 - hw),
            (cx0 + hw, cy0 - hw + ch), (cx0 + hw, cy0 + hw - ch),
            (cx0 + hw - ch, cy0 + hw), (cx0 - hw + ch, cy0 + hw),
            (cx0 - hw, cy0 + hw - ch), (cx0 - hw, cy0 - hw + ch),
        ]
        polygon(draw, pad, (28, 48, 68, 255))
        draw.line([(int(round(x * s)), int(round(y * s))) for x, y in pad + [pad[0]]], fill=(104, 162, 192, 255), width=int(round(1.5 * s)), joint="curve")
        draw.ellipse(box(cx0 - 2.2, cy0 - 2.2, cx0 + 2.2, cy0 + 2.2), fill=(96, 228, 250, 255))

    # Four radial heat-sink / busbar fins (cardinal directions) with cyan energy tips.
    fin_fill = (36, 62, 84, 255)
    fin_edge = (104, 160, 190, 255)
    for pts in (
        [(54, 15), (74, 15), (72, 36), (56, 36)],   # top fin
        [(54, 113), (74, 113), (72, 92), (56, 92)], # bottom fin
        [(15, 54), (15, 74), (36, 72), (36, 56)],   # left fin
        [(113, 54), (113, 74), (92, 72), (92, 56)], # right fin
    ):
        polygon(draw, pts, OUTLINE)
        inner = [(x * 0.94 + 64 * 0.06, y * 0.94 + 64 * 0.06) for x, y in pts]
        polygon(draw, inner, fin_fill)
    # Cyan busbar tip strips on the 4 fins
    for bx1, by1, bx2, by2 in ((58, 17, 70, 21), (58, 107, 70, 111), (17, 58, 21, 70), (107, 58, 111, 70)):
        draw.rectangle(box(bx1, by1, bx2, by2), fill=(96, 230, 250, 255))

    # Octagonal heavy alloy stator housing.
    cx = cy = 64.0
    import math
    outer_pts = []
    for i in range(8):
        a = math.radians(22.5 + i * 45)
        outer_pts.append((cx + 46 * math.cos(a), cy + 46 * math.sin(a)))
    polygon(draw, outer_pts, (24, 36, 52, 255))
    # Stroke outline around outer octagon
    draw.line([(int(round(x * s)), int(round(y * s))) for x, y in outer_pts + [outer_pts[0]]], fill=(110, 158, 188, 255), width=int(round(2.2 * s)), joint="curve")

    # Dark recess ring for the stator coils.
    draw.ellipse(box(24, 24, 104, 104), fill=(16, 26, 40, 255), outline=(72, 112, 140, 255), width=int(round(1.5 * s)))

    # 8 copper-cyan stator coil segments arranged around the plasma core.
    for i in range(8):
        a = math.radians(i * 45)
        ca, sa = math.cos(a), math.sin(a)
        px, py = cx + 33.5 * ca, cy + 33.5 * sa
        # Oriented coil block via 4 rotated corners (radial depth 15, tangential width 14)
        ux, uy = ca, sa
        vx, vy = -sa, ca
        corners = []
        for dr, dt in ((-7.5, -7.0), (7.5, -7.0), (7.5, 7.0), (-7.5, 7.0)):
            corners.append((px + dr * ux + dt * vx, py + dr * uy + dt * vy))
        polygon(draw, corners, (36, 108, 144, 255))
        draw.line([(int(round(x * s)), int(round(y * s))) for x, y in corners + [corners[0]]], fill=(110, 214, 240, 255), width=int(round(1.2 * s)), joint="curve")
        # Inner bright copper/cyan coil bar facing the core
        bx1, by1 = px - 4.0 * ux - 5.0 * vx, py - 4.0 * uy - 5.0 * vy
        bx2, by2 = px - 4.0 * ux + 5.0 * vx, py - 4.0 * uy + 5.0 * vy
        draw.line([(int(round(bx1 * s)), int(round(by1 * s))), (int(round(bx2 * s)), int(round(by2 * s)))], fill=(170, 246, 255, 255), width=int(round(2.5 * s)))

    # Inner containment rim and bright plasma core.
    draw.ellipse(box(41, 41, 87, 87), fill=(20, 86, 128, 255), outline=(150, 238, 255, 255), width=int(round(2 * s)))
    core = gradient_rr((44.5, 44.5, 83.5, 83.5), 19.5, (128, 238, 255, 255), (36, 168, 230, 255))
    canvas = Image.alpha_composite(canvas, core)
    draw = ImageDraw.Draw(canvas)
    # White-hot central star spark
    draw.ellipse(box(54, 54, 74, 74), fill=(236, 254, 255, 255))
    draw.line([(int(64 * s), int(50 * s)), (int(64 * s), int(78 * s))], fill=(248, 255, 255, 255), width=int(round(2.2 * s)))
    draw.line([(int(50 * s), int(64 * s)), (int(78 * s), int(64 * s))], fill=(248, 255, 255, 255), width=int(round(2.2 * s)))

    return canvas.resize((256, 256), Image.Resampling.LANCZOS)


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
    draw.text((left - 3, 79), "天宫聚能核心", font=title_font, fill=ink)
    draw_tracked(draw, (left + 2, 176), "TIANGONG AETHER CELL BATTERY", subtitle_font, sky, 2.5)
    draw.line([(left, 225), (1187, 225)], fill=(141, 188, 210), width=2)
    draw.line([(left, 225), (left + 94, 225)], fill=(22, 151, 205), width=4)

    draw.text((left - 2, 249), "1 × 1", font=number_font, fill=royal)
    draw.text((left + 2, 322), "占地一格", font=label_font, fill=body)
    draw.text((left + 236, 249), "5,000 W", font=number_font, fill=ink)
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
    sc_alloy: Image.Image | None = None,
    reconstructor: Image.Image | None = None,
    printer: Image.Image | None = None,
    listener: Image.Image | None = None,
) -> Image.Image:
    """Standalone item showcase banner for optional Steam Workshop screenshot/gallery upload.

    Stored outside mod runtime dirs (repo docs/workshop/). All card text is centered
    below the icon in a clean 7-column landscape layout with width checks.
    """
    card_w, card_top, card_bottom = 256, 142, 498
    gap = 20
    n_cards_est = 7 + (1 if printer is not None else 0) + (1 if listener is not None else 0)
    width, height = int(2 * 40 + n_cards_est * card_w + (n_cards_est - 1) * gap + 40), 560
    img = _make_space_background(width, height, seed=31415)
    _draw_ice_giant(img, 1480, 30, 210, ring_angle=-16.0, ring_alpha=110)
    halo = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    ImageDraw.Draw(halo).ellipse((width / 2 - 560, 16, width / 2 + 560, 136), fill=(3, 12, 24, 170))
    img.alpha_composite(halo.filter(ImageFilter.GaussianBlur(28)))
    draw = ImageDraw.Draw(img)

    kicker_font = load_font(r"C:\Windows\Fonts\bahnschrift.ttf", 14)
    title_font = load_font(r"C:\Windows\Fonts\msyhbd.ttc", 44)
    sub_font = load_font(r"C:\Windows\Fonts\msyh.ttc", 17)
    label_font = load_font(r"C:\Windows\Fonts\msyhbd.ttc", 21)
    body_font = load_font(r"C:\Windows\Fonts\msyh.ttc", 14)
    tag_font = load_font(r"C:\Windows\Fonts\bahnschrift.ttf", 12)
    footer_font = load_font(r"C:\Windows\Fonts\msyh.ttc", 14)

    r_k = _draw_tracked_centered(draw, width / 2, 22, "TIANGONG TECH  /  MODULE OVERVIEW", kicker_font, (*BRAND_GOLD, 255), 2.8)
    r_t = _draw_centered_ink(draw, width / 2, 46, "天宫科技 · 模块图鉴", title_font, (*BRAND_ICE, 255))
    r_s = _draw_centered_ink(draw, width / 2, 106, "纯闭环制造 · 天宫设备只消耗天宫合金与超导合金 · 四档难度按殖民地锁定", sub_font, (174, 216, 236, 255))
    assert r_k[3] < r_t[1] - 4 and r_t[3] < r_s[1] - 4, f"Header overlap: {r_k}, {r_t}, {r_s}"

    cards = [
        (furnace, "天宫合金熔炉", ["2×2 · 0 W 自供电", "开局附赠一台", "10 合金扩建 · 可炼二级合金"], "ALLOY FURNACE"),
        (alloy, "天宫合金", ["价值 0 · 闭环基础建材", "按矿物价值自动配比", "6 种矿物可熔炼"], "TIANGONG ALLOY"),
        (battery, "天宫聚能核心", ["2×2 · 5,000 W 发电", "不可燃 · 美观 +50", "30 合金 · 1,600 研究点"], "POWER CORE"),
        (ring, "天宫超导储能环", ["2×2 · 2,000 Wd 储能", "效率 95% · 不短路不爆炸", "30 合金 · 1,100 研究点"], "SUPERCONDUCTING"),
        (terminal, "天宫档案终端", ["2×2 · 研究设施", "高级研究台 +0.15 速度", "40 合金 · 2,400 研究点"], "ARCHIVE TERMINAL"),
    ]
    if sc_alloy is not None:
        cards.append((sc_alloy, "天宫超导合金", ["二级闭环材料 · 价值 0", "5 合金 + 矿物价值 30", "每批产出 2 超导合金"], "SUPERCONDUCTING ALLOY"))
    if reconstructor is not None:
        cards.append((reconstructor, "天宫物质重构台", ["2×2 · 1,500 W 持续耗电", "6 种矿物双向互转", "40 合金 + 10 超导合金"], "MATTER RECONSTRUCTOR"))
    if printer is not None:
        cards.append((printer, "天宫组件打印台", ["5×2 · 与原版装配台同宽", "2,000 W 持续耗电", "30 合金 + 15 超导合金"], "COMPONENT PRINTER"))
    if listener is not None:
        cards.append((listener, "深空信号监听站", ["1×1 · 1,000 W 持续耗电", "解码轨道档案片段", "20 合金 + 6 超导合金"], "SIGNAL LISTENER"))
    n_cards = len(cards)
    total_w = n_cards * card_w + (n_cards - 1) * gap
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


def draw_superconducting_alloy_icon() -> Image.Image:
    """Miniature superconducting torus coil with four clamps and a levitating plasma core.

    Intentionally NOT an ingot silhouette: TiangongAlloy is two stacked angular blocks,
    while this item is a circular cryogenic coil ring with a bright cyan core so players
    can tell the two tiers apart at a glance in stockpiles and bills.
    """
    design_size = 256
    s = 2  # 512x512 supersample -> 128x128
    canvas = Image.new("RGBA", (design_size * s, design_size * s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    cx = cy = 128 * s

    def circle(radius: float, fill=None, outline=None, width: float = 1.0) -> None:
        r = radius * s
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=fill, outline=outline, width=int(round(width * s)) if outline else 0)

    # Round metallic outer shell and dark bevel (distinct round silhouette).
    circle(108, fill=(5, 20, 36, 255))
    circle(102, fill=(40, 84, 122, 255))
    circle(95, fill=(122, 176, 210, 255))
    circle(89, fill=(22, 54, 86, 255))

    # Glowing superconducting torus winding channel.
    circle(76, outline=(56, 222, 255, 255), width=11)
    circle(76, outline=(150, 244, 255, 255), width=4)
    circle(64, fill=(7, 22, 38, 255))

    # Four silver-blue radial clamp blocks at the diagonals bridging bezel to coil.
    import math
    for deg in (45, 135, 225, 315):
        a = math.radians(deg)
        px, py = 128 + math.cos(a) * 91, 128 + math.sin(a) * 91
        half = 12.0
        draw.rounded_rectangle(
            ((px - half) * s, (py - half) * s, (px + half) * s, (py + half) * s),
            radius=int(4 * s),
            fill=(18, 48, 78, 255),
            outline=(172, 226, 248, 255),
            width=int(2 * s),
        )
        ir = 4.5 * s
        draw.ellipse((px * s - ir, py * s - ir, px * s + ir, py * s + ir), fill=(92, 236, 255, 255))

    # Thin orbital confinement ring and bright levitating core in the center.
    circle(45, outline=(76, 198, 236, 255), width=2.5)
    circle(32, fill=(28, 158, 226, 255))
    circle(21, fill=(118, 240, 255, 255))
    circle(10, fill=(242, 254, 255, 255))

    canvas = canvas.resize((ICON_SIZE, ICON_SIZE), Image.Resampling.LANCZOS)
    return canvas


def draw_matter_reconstructor_icon() -> Image.Image:
    """2x2 recomposition chamber: octagonal frame, rotating flux rings and tri-cycle glyph."""
    size = 256
    s = 2
    canvas = Image.new("RGBA", (size * s, size * s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    def sp_pts(pts: list[tuple[float, float]]) -> list[tuple[int, int]]:
        return [(int(round(x * s)), int(round(y * s))) for x, y in pts]

    outline_pts = [(24, 70), (70, 24), (186, 24), (232, 70), (232, 186), (186, 232), (70, 232), (24, 186)]
    draw.polygon(sp_pts(outline_pts), fill=OUTLINE)
    shell_pts = [(33, 73), (73, 33), (183, 33), (223, 73), (223, 183), (183, 223), (73, 223), (33, 183)]
    draw.polygon(sp_pts(shell_pts), fill=SHELL)
    deck_pts = [(44, 78), (78, 44), (178, 44), (212, 78), (212, 178), (178, 212), (78, 212), (44, 178)]
    draw.polygon(sp_pts(deck_pts), fill=(13, 40, 64, 255))
    draw.line(sp_pts(deck_pts + [deck_pts[0]]), fill=(84, 172, 206, 255), width=3)

    cx = cy = 128 * s

    def ring(radius: float, fill=None, outline=None, width: float = 1.0) -> None:
        r = radius * s
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=fill, outline=outline, width=int(round(width * s)) if outline else 0)

    ring(86, fill=(24, 76, 108, 255))
    ring(78, outline=(112, 204, 232, 255), width=3)
    ring(62, fill=(8, 28, 46, 255))

    # Segmented induction coils on outer ring.
    for deg in (0, 60, 120, 180, 240, 300):
        import math
        a = math.radians(deg)
        px, py = 128 + math.cos(a) * 74, 128 + math.sin(a) * 74
        half = 9.0
        draw.rounded_rectangle(
            ((px - half) * s, (py - half) * s, (px + half) * s, (py + half) * s),
            radius=int(3 * s),
            fill=(22, 62, 90, 255),
            outline=CORE_RIM,
            width=int(2 * s),
        )

    # Tri-cycle conversion arrows around central core (three curved arrows).
    import math
    for base_deg in (-90, 30, 150):
        bbox = ((128 - 46) * s, (128 - 46) * s, (128 + 46) * s, (128 + 46) * s)
        draw.arc(bbox, start=base_deg + 8, end=base_deg + 82, fill=(104, 232, 255, 255), width=int(7 * s))
        tip_angle = math.radians(base_deg + 82)
        tx, ty = 128 + math.cos(tip_angle) * 46, 128 + math.sin(tip_angle) * 46
        a1, a2 = math.radians(base_deg + 58), math.radians(base_deg + 96)
        p1 = (128 + math.cos(a1) * 32, 128 + math.sin(a1) * 32)
        p2 = (128 + math.cos(a2) * 56, 128 + math.sin(a2) * 56)
        draw.polygon(sp_pts([(tx, ty), p1, p2]), fill=(168, 248, 255, 255))

    ring(20, fill=CORE_BLUE_LIGHT)
    ring(11, fill=CORE_RIM)
    ring(5, fill=(238, 254, 255, 255))

    return canvas.resize((size, size), Image.Resampling.LANCZOS)


def draw_component_printer_icon() -> Image.Image:
    """5:2 wide gantry component printer matching FabricationBench footprint (640x256 RGBA)."""
    w, h = 640, 256
    s = 2
    canvas = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    def pts(coords):
        return [(int(round(x * s)), int(round(y * s))) for x, y in coords]

    def rr2(b, radius, fill=None, outline=None, width=1.0):
        draw.rounded_rectangle(tuple(int(round(v * s)) for v in b), radius=int(round(radius * s)), fill=fill, outline=outline, width=int(round(width * s)) if outline else 0)

    # Chamfered elongated navy frame and teal shell.
    draw.polygon(pts([(18, 62), (52, 24), (588, 24), (622, 62), (622, 194), (588, 232), (52, 232), (18, 194)]), fill=OUTLINE)
    draw.polygon(pts([(28, 66), (58, 34), (582, 34), (612, 66), (612, 190), (582, 222), (58, 222), (28, 190)]), fill=SHELL)
    draw.polygon(pts([(40, 72), (64, 46), (576, 46), (600, 72), (600, 184), (576, 210), (64, 210), (40, 184)]), fill=(14, 42, 68, 255))
    draw.line(pts([(40, 72), (64, 46), (576, 46), (600, 72), (600, 184), (576, 210), (64, 210), (40, 184), (40, 72)]), fill=(90, 180, 212, 255), width=int(2 * s))

    # Three horizontal precision rails across the 5x2 deck.
    for y in (72, 128, 184):
        rr2((56, y - 5, 584, y + 5), 3, fill=(40, 104, 140, 255), outline=(108, 198, 226, 255), width=1.2)

    # Four vertical gantry crossbeams.
    for x in (112, 252, 388, 528):
        rr2((x - 12, 56, x + 12, 200), 4, fill=(24, 66, 98, 255), outline=(150, 226, 246, 255), width=1.8)
        rr2((x - 4, 66, x + 4, 190), 2, fill=CORE_BLUE_LIGHT)

    # Central glowing print-head bar and three mould bays along the front rail.
    rr2((134, 112, 506, 144), 8, fill=(10, 32, 52, 255), outline=CORE_RIM, width=2)
    rr2((142, 120, 498, 136), 5, fill=CORE_BLUE_LIGHT)
    rr2((248, 115, 392, 141), 5, fill=(140, 236, 255, 255))

    for cx in (82, 180, 460, 558):
        rr2((cx - 18, 154, cx + 18, 178), 4, fill=(20, 58, 86, 255), outline=CORE_RIM, width=1.4)
        rr2((cx - 9, 161, cx + 9, 171), 2, fill=(96, 234, 255, 255))

    return canvas.resize((w, h), Image.Resampling.LANCZOS)


def draw_signal_listener_icon() -> Image.Image:
    """1x1 narrowband listening dish with broadcast arcs (128x128 RGBA)."""
    s = 4
    canvas = Image.new("RGBA", (128 * s, 128 * s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    def pts(coords):
        return [(int(round(x * s)), int(round(y * s))) for x, y in coords]

    # Compact chamfered plinth in shared navy/teal shell.
    draw.polygon(pts([(30, 86), (40, 76), (88, 76), (98, 86), (98, 104), (88, 114), (40, 114), (30, 104)]), fill=OUTLINE)
    draw.polygon(pts([(36, 88), (44, 81), (84, 81), (92, 88), (92, 102), (84, 109), (44, 109), (36, 102)]), fill=SHELL)
    draw.rounded_rectangle((54 * s, 100 * s, 74 * s, 105 * s), radius=2 * s, fill=CORE_BLUE_LIGHT)

    # Support mast and angled strut.
    draw.polygon(pts([(58, 82), (61, 52), (67, 52), (70, 82)]), fill=(54, 120, 156, 255), outline=OUTLINE)
    draw.line(pts([(62, 76), (78, 54)]), fill=(120, 200, 228, 255), width=3 * s)

    # Parabolic dish bowl tilted toward the upper-right sky.
    bowl = [(26, 50), (28, 34), (42, 20), (68, 14), (84, 16), (76, 34), (60, 50), (42, 58)]
    draw.polygon(pts(bowl), fill=OUTLINE)
    inner = [(31, 49), (33, 35), (45, 25), (67, 20), (77, 21), (70, 33), (57, 46), (42, 53)]
    draw.polygon(pts(inner), fill=(88, 166, 202, 255))
    inner2 = [(36, 47), (39, 36), (49, 28), (66, 24), (71, 25), (64, 35), (53, 45), (43, 50)]
    draw.polygon(pts(inner2), fill=(170, 230, 248, 255))

    # Feed horn node and three concentric narrowband signal arcs.
    draw.line(pts([(56, 40), (68, 30)]), fill=CORE_RIM, width=int(2.5 * s))
    fx, fy = int(68 * s), int(30 * s)
    draw.ellipse((fx - 4 * s, fy - 4 * s, fx + 4 * s, fy + 4 * s), fill=(210, 252, 255, 255))
    for r in (11, 18, 25):
        box = ((68 - r) * s, (30 - r) * s, (68 + r) * s, (30 + r) * s)
        draw.arc(box, start=-80, end=-10, fill=(104, 236, 255, 255), width=int(2.4 * s))

    return canvas.resize((128, 128), Image.Resampling.LANCZOS)


def draw_power_guardian_icon() -> Image.Image:
    """128x128 shield-emblem grid protection node for TiangongPowerGuardian."""
    s = 4
    canvas = Image.new("RGBA", (128 * s, 128 * s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    # Alloy octagon/chamfered housing
    pts = [(38*s, 14*s), (90*s, 14*s), (114*s, 38*s), (114*s, 90*s), (90*s, 114*s), (38*s, 114*s), (14*s, 90*s), (14*s, 38*s)]
    draw.polygon(pts, fill=(28, 40, 54, 255), outline=(104, 140, 164, 255), width=3 * s)
    draw.ellipse((24 * s, 24 * s, 104 * s, 104 * s), fill=(18, 30, 42, 255), outline=(66, 200, 232, 255), width=int(2.5 * s))

    # Protective shield silhouette
    shield = [(64*s, 32*s), (92*s, 42*s), (88*s, 74*s), (64*s, 94*s), (40*s, 74*s), (36*s, 42*s)]
    draw.polygon(shield, fill=(34, 96, 124, 255), outline=(152, 240, 255, 255), width=int(2.5 * s))
    # Lightning bolt inside shield
    bolt = [(68*s, 42*s), (54*s, 64*s), (64*s, 64*s), (59*s, 82*s), (76*s, 58*s), (66*s, 58*s)]
    draw.polygon(bolt, fill=(224, 252, 255, 255))

    # Four terminal nodes on cardinal points
    for cx, cy in ((64, 18), (64, 110), (18, 64), (110, 64)):
        draw.ellipse(((cx - 5) * s, (cy - 5) * s, (cx + 5) * s, (cy + 5) * s), fill=(96, 228, 250, 255), outline=(20, 40, 56, 255), width=int(1.5 * s))

    return canvas.resize((128, 128), Image.Resampling.LANCZOS)


def main() -> None:
    texture_path = ROOT / "Textures" / "Things" / "Building" / "TiangongPowerSupply" / "TiangongPowerSupply.png"
    alloy_path = ROOT / "Textures" / "Things" / "Item" / "Resource" / "TiangongAlloy" / "TiangongAlloy.png"
    terminal_path = ROOT / "Textures" / "Things" / "Building" / "Research" / "TiangongArchiveTerminal" / "TiangongArchiveTerminal.png"
    furnace_path = ROOT / "Textures" / "Things" / "Building" / "Production" / "TiangongAlloyFurnace" / "TiangongAlloyFurnace.png"
    ring_path = ROOT / "Textures" / "Things" / "Building" / "TiangongSuperconductingRing" / "TiangongSuperconductingRing.png"
    sc_alloy_path = ROOT / "Textures" / "Things" / "Item" / "Resource" / "TiangongSuperconductingAlloy" / "TiangongSuperconductingAlloy.png"
    reconstructor_path = ROOT / "Textures" / "Things" / "Building" / "Production" / "TiangongMatterReconstructor" / "TiangongMatterReconstructor.png"
    printer_path = ROOT / "Textures" / "Things" / "Building" / "Production" / "TiangongComponentPrinter" / "TiangongComponentPrinter.png"
    listener_path = ROOT / "Textures" / "Things" / "Building" / "TiangongSignalListener" / "TiangongSignalListener.png"
    guardian_path = ROOT / "Textures" / "Things" / "Building" / "TiangongPowerGuardian" / "TiangongPowerGuardian.png"
    preview_path = ROOT / "About" / "Preview.png"
    icon_path = ROOT / "About" / "ModIcon.png"
    for output in (texture_path, alloy_path, terminal_path, furnace_path, ring_path, sc_alloy_path, reconstructor_path, printer_path, listener_path, guardian_path, preview_path, icon_path):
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
    sc_alloy = draw_superconducting_alloy_icon()
    sc_alloy.save(sc_alloy_path, format="PNG", optimize=True)
    reconstructor = draw_matter_reconstructor_icon()
    reconstructor.save(reconstructor_path, format="PNG", optimize=True)
    printer = draw_component_printer_icon()
    printer.save(printer_path, format="PNG", optimize=True)
    listener = draw_signal_listener_icon()
    listener.save(listener_path, format="PNG", optimize=True)
    guardian = draw_power_guardian_icon()
    guardian.save(guardian_path, format="PNG", optimize=True)
    preview = make_series_preview()
    preview.save(preview_path, format="PNG", optimize=True)
    mod_icon = make_mod_icon()
    mod_icon.save(icon_path, format="PNG", optimize=True)
    # Optional Steam Workshop gallery image (kept outside mod runtime dirs in repo docs/workshop/).
    workshop_dir = ROOT.parent / "docs" / "workshop"
    workshop_dir.mkdir(parents=True, exist_ok=True)
    workshop_overview = workshop_dir / "Modules_Overview.png"
    make_workshop_modules_overview(icon, alloy, terminal, furnace, ring, sc_alloy, reconstructor, printer, listener).save(workshop_overview, format="PNG", optimize=True)
    # Uniform 160x160 module icons for inline Steam Workshop [img] links (native size on Steam, no text scaling).
    icons_dir = workshop_dir / "icons"
    icons_dir.mkdir(parents=True, exist_ok=True)
    inline_icons = [
        ("TiangongAlloyFurnace.png", furnace),
        ("TiangongAlloy.png", alloy),
        ("TiangongPowerSupply.png", icon),
        ("TiangongSuperconductingRing.png", ring),
        ("TiangongArchiveTerminal.png", terminal),
        ("TiangongSuperconductingAlloy.png", sc_alloy),
        ("TiangongMatterReconstructor.png", reconstructor),
        ("TiangongComponentPrinter.png", printer),
        ("TiangongSignalListener.png", listener),
        ("TiangongPowerGuardian.png", guardian),
    ]
    for fname, sprite in inline_icons:
        if sprite.width > sprite.height:
            # Preserve 5:2 aspect ratio on a square canvas instead of squashing the wide sprite.
            sq = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
            fitted = sprite.resize((156, max(1, int(round(156 * sprite.height / sprite.width)))), Image.Resampling.LANCZOS)
            sq.alpha_composite(fitted, (2, (160 - fitted.height) // 2))
            sq.save(icons_dir / fname, format="PNG", optimize=True)
        else:
            sprite.resize((160, 160), Image.Resampling.LANCZOS).save(icons_dir / fname, format="PNG", optimize=True)
    for path in (texture_path, alloy_path, terminal_path, furnace_path, ring_path, sc_alloy_path, reconstructor_path, printer_path, listener_path, guardian_path, preview_path, icon_path, workshop_overview):
        with Image.open(path) as im:
            print(f"Wrote {path} ({im.size[0]}x{im.size[1]}, {im.mode})")


if __name__ == "__main__":
    main()
