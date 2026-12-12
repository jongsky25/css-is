"""Bake the fully grown rabbit's horizontal turn from its registered coat layers.

Run with Python, NumPy, SciPy and Pillow. Each sheet has 17 head views. The
stationary front pose is cell 8. Rebuild after changing either coat's face art.
"""
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates

ART = Path(__file__).resolve().parents[2] / "static/avatars/rabbit"
CROP = (16, 110, 208, 240)
ANGLES = np.linspace(-36, 36, 17)


def source_coordinates(size, degrees):
    width, height = size
    y, x = np.mgrid[:height, :width]
    offset = x - 107
    # Keep the forehead registered under the ear hinges. The cheeks curve away
    # from the viewer, and the central muzzle projects farther forward.
    cheek_weight = np.clip((y - 119) / 46, 0, 1)
    cheek_weight = cheek_weight**2 * (3 - 2 * cheek_weight)
    cheek_depth = 9 + 32 * np.exp(-(offset / 50)**2)
    muzzle_depth = 11 * np.exp(-(offset / 26)**2 - ((y - 194) / 14)**2)
    angle = np.radians(degrees)
    displacement = offset * (np.cos(angle) - 1) * .45 + np.sin(angle) * (cheek_depth + muzzle_depth)
    projected = x + np.sin(angle) * 5 + cheek_weight * displacement
    source_x = np.array([np.interp(row, target, row, left=-2, right=width + 2)
                         for row, target in zip(x, projected)])
    return y, source_x


def project(layer, coordinates):
    pixels = np.asarray(layer, dtype=float).copy()
    # Interpolate premultiplied colors to avoid dark lines around whiskers.
    pixels[:, :, :3] *= pixels[:, :, 3:] / 255
    result = np.stack([map_coordinates(channel, coordinates, order=1, mode="constant", prefilter=False)
                       for channel in pixels.transpose(2, 0, 1)], axis=-1)
    result[:, :, :3] *= 255 / np.maximum(1, result[:, :, 3:])
    return Image.fromarray(result.clip(0, 255).astype("uint8"))


def main():
    cell_width = CROP[2] - CROP[0]
    for coat in ("cream", "chestnut"):
        for part in ("head", "back", "nose", "lids"):
            with Image.open(ART / f"{coat}-{part}.webp") as original:
                layer = original.convert("RGBA")
            sheet = Image.new("RGBA", (cell_width * len(ANGLES), CROP[3] - CROP[1]))
            for index, angle in enumerate(ANGLES):
                pose = project(layer, source_coordinates(layer.size, angle)) if angle else layer
                sheet.paste(pose.crop(CROP), (index * cell_width, 0))
            sheet.save(ART / f"{coat}-turn-{part}.webp", quality=90, method=6)


if __name__ == "__main__":
    main()
