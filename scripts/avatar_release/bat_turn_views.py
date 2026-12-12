"""Bake nine registered bat views from each coat's original artwork (Pillow and NumPy)."""
from pathlib import Path

import numpy as np
from PIL import Image

ART = Path(__file__).resolve().parents[2] / "static/avatars/bat"
CROP = (108, 48, 372, 480)
ANGLES = range(-40, 41, 10)


def turn_mesh(angle):
    # Invert the horizontal projection of a rounded torso, cheek ruff and
    # protruding muzzle. Both ears stay behind the cheeks and the feet taper
    # back to their original positions. Each expression uses the same mesh.
    y, x = np.mgrid[:500, :480]
    offset = x - 240
    torso = 31 * np.exp(-(offset / 91)**2 - ((y - 338) / 94)**2)
    cheek = 52 * np.exp(-(offset / 92)**2 - ((y - 218) / 73)**2)
    muzzle = 32 * np.exp(-(offset / 48)**2 - ((y - 238) / 29)**2)
    ears = 13 * np.exp(-((y - 133) / 67)**2)
    radians = np.radians(angle)
    projected = 240 + offset * np.cos(radians) + np.sin(radians) * (torso + cheek + muzzle + ears)
    grid = range(0, 481, 8)
    mesh = []
    for top in range(0, 496, 8):
        bottom = top + 8
        upper = np.interp(grid, projected[top], x[top])
        lower = np.interp(grid, projected[bottom], x[bottom])
        for i, left in enumerate(grid[:-1]):
            mesh.append(((left, top, left + 8, bottom),
                         (upper[i], top, lower[i], bottom, lower[i+1], bottom, upper[i+1], top)))
    return mesh


def main():
    meshes = [turn_mesh(angle) if angle else None for angle in ANGLES]
    width, height = CROP[2] - CROP[0], CROP[3] - CROP[1]
    for folder in (ART, ART / "copper"):
        for part in ("body", "listen", "blink"):
            with Image.open(folder / f"{part}.webp") as source:
                layer = source.convert("RGBA")
            if part == "blink":
                canvas = Image.new("RGBA", (480, 500))
                canvas.paste(layer, (177, 182))
                layer = canvas
            sheet = Image.new("RGBA", (width * len(meshes), height))
            for index, mesh in enumerate(meshes):
                view = layer.transform(layer.size, Image.Transform.MESH, mesh, Image.Resampling.BICUBIC) if mesh else layer
                sheet.paste(view.crop(CROP), (index * width, 0))
            sheet.save(folder / f"turn-{part}.webp", quality=91, method=6)


if __name__ == "__main__":
    main()
