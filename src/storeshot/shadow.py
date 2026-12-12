"""Drop shadow generation for rounded screenshots."""

from __future__ import annotations

from typing import Optional, Tuple
from PIL import Image, ImageChops, ImageDraw, ImageFilter

RGBAColor = Tuple[int, int, int, int]


def create_drop_shadow(
    width: int,
    height: int,
    border_radius: int,
    shadow_blur: int,
    shadow_color: RGBAColor,
    offset_x: int = 0,
    offset_y: int = 24
) -> Tuple[Optional[Image.Image], int, int]:
    """Generate a drop shadow image matching the rounded silhouette of a screenshot."""
    sr, sg, sb, sa = shadow_color
    if sa <= 0 or width <= 0 or height <= 0:
        return None, 0, 0

    effective_radius = min(border_radius, width // 2, height // 2)
    blur_margin = max(int(shadow_blur * 3), 10) if shadow_blur > 0 else 0
    shadow_canvas_w = width + 2 * blur_margin
    shadow_canvas_h = height + 2 * blur_margin

    mask = Image.new("L", (shadow_canvas_w, shadow_canvas_h), 0)
    draw = ImageDraw.Draw(mask)

    box = (blur_margin, blur_margin, blur_margin + width, blur_margin + height)
    if effective_radius > 0:
        draw.rounded_rectangle(box, radius=effective_radius, fill=255)
    else:
        draw.rectangle(box, fill=255)

    if shadow_blur > 0:
        mask = mask.filter(ImageFilter.GaussianBlur(radius=shadow_blur))

    if sa < 255:
        alpha_table = [int(round(i * (sa / 255.0))) for i in range(256)]
        mask = mask.point(alpha_table)

    if shadow_blur > 0:
        # Break 8-bit integer banding on dark backgrounds using 4x4 Bayer ordered dithering
        # only where the shadow mask is non-zero.
        bayer_4x4 = [
            0, 8, 2, 10,
            12, 4, 14, 6,
            3, 11, 1, 9,
            15, 7, 13, 5,
        ]
        # Build positive and negative 4x4 tiles (±4 alpha units) to dither cleanly in uint8
        pos_tile = Image.new("L", (4, 4))
        neg_tile = Image.new("L", (4, 4))
        pos_vals = [max(0, int(round((v / 15.0 - 0.5) * 8))) for v in bayer_4x4]
        neg_vals = [max(0, -int(round((v / 15.0 - 0.5) * 8))) for v in bayer_4x4]
        pos_tile.putdata(pos_vals)
        neg_tile.putdata(neg_vals)

        pos_full = Image.new("L", (shadow_canvas_w, shadow_canvas_h), 0)
        neg_full = Image.new("L", (shadow_canvas_w, shadow_canvas_h), 0)
        for ty in range(0, shadow_canvas_h, 4):
            for tx in range(0, shadow_canvas_w, 4):
                pos_full.paste(pos_tile, (tx, ty))
                neg_full.paste(neg_tile, (tx, ty))

        nonzero = mask.point(lambda p: 255 if p > 0 else 0)
        pos_full = ImageChops.darker(pos_full, nonzero)
        neg_full = ImageChops.darker(neg_full, nonzero)
        mask = ImageChops.add(mask, pos_full)
        mask = ImageChops.subtract(mask, neg_full)

    shadow_img = Image.new("RGBA", (shadow_canvas_w, shadow_canvas_h), (sr, sg, sb, 0))
    shadow_img.putalpha(mask)

    relative_x = offset_x - blur_margin
    relative_y = offset_y - blur_margin

    return shadow_img, relative_x, relative_y
