"""Gradient image generation module."""

from __future__ import annotations

from typing import Tuple
from PIL import Image

RGBAColor = Tuple[int, int, int, int]

_BAYER_4X4 = (
    (0, 8, 2, 10),
    (12, 4, 14, 6),
    (3, 11, 1, 9),
    (15, 7, 13, 5),
)


def _clamp_u8(val: float) -> int:
    if val <= 0.0:
        return 0
    if val >= 255.0:
        return 255
    return int(round(val))


def create_gradient_image(
    width: int,
    height: int,
    color1: RGBAColor,
    color2: RGBAColor,
    orientation: str = "vertical"
) -> Image.Image:
    """Create a 2-color linear gradient image in RGBA mode with 4x4 Bayer dithering."""
    if width <= 0 or height <= 0:
        raise ValueError(f"Dimensions must be positive, got {width}x{height}")

    r1, g1, b1, a1 = color1
    r2, g2, b2, a2 = color2

    if orientation == "vertical":
        if height == 1:
            return Image.new("RGBA", (width, 1), color1)
        out_bytes = bytearray()
        repeats = (width + 3) // 4
        row_byte_len = width * 4
        for y in range(height):
            t = y / (height - 1)
            rf = r1 + (r2 - r1) * t
            gf = g1 + (g2 - g1) * t
            bf = b1 + (b2 - b1) * t
            af = a1 + (a2 - a1) * t
            bayer_row = _BAYER_4X4[y & 3]
            pattern = bytearray()
            for x in range(4):
                d = bayer_row[x] / 16.0 - 0.5
                pattern.extend((
                    _clamp_u8(rf + d),
                    _clamp_u8(gf + d),
                    _clamp_u8(bf + d),
                    _clamp_u8(af + d),
                ))
            out_bytes.extend((bytes(pattern) * repeats)[:row_byte_len])
        return Image.frombytes("RGBA", (width, height), bytes(out_bytes))

    elif orientation == "horizontal":
        if width == 1:
            return Image.new("RGBA", (1, height), color1)
        band_bytes = bytearray()
        for y in range(4):
            bayer_row = _BAYER_4X4[y]
            for x in range(width):
                t = x / (width - 1)
                d = bayer_row[x & 3] / 16.0 - 0.5
                band_bytes.extend((
                    _clamp_u8(r1 + (r2 - r1) * t + d),
                    _clamp_u8(g1 + (g2 - g1) * t + d),
                    _clamp_u8(b1 + (b2 - b1) * t + d),
                    _clamp_u8(a1 + (a2 - a1) * t + d),
                ))
        row_len = width * 4
        repeats = (height + 3) // 4
        full_bytes = (bytes(band_bytes) * repeats)[: height * row_len]
        return Image.frombytes("RGBA", (width, height), full_bytes)

    else:
        raise ValueError(
            f"Invalid orientation '{orientation}'. Expected 'vertical' or 'horizontal'."
        )
