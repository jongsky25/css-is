"""Generate bend fields for the two painted bonsai in their 120 x 140 frame."""
from math import exp, hypot, sin
from pathlib import Path

from PIL import Image

ART = Path(__file__).resolve().parents[2] / "static/avatars/bonsai"
BLOSSOMS = {
    "ember_stair": [(73,20), (40,37), (90,44), (36,59), (88,75)],
    "eastward_pine": [(73,52), (69,74), (104,83)],
}


def field(form, part):
    image = Image.new("RGB", (120, 140))
    for y in range(140):
        height = max(0, min(1, (100 - y) / 22))
        spine = 53 + 6 * sin(y / 12) if form == "ember_stair" else 48 + (102 - y) * .45
        for x in range(120):
            reach = (x - spine) / 42
            if part == "flowers":
                weight = max(exp(-(hypot(x-bx, y-by) / 4)**2) for bx, by in BLOSSOMS[form])
                dx, dy = .45 * weight, weight
            else:
                side = max(0, min(1, .5 + (x - spine) / 16))
                weight = height * (.12 + .88 * min(1, abs(reach))**1.35)
                weight *= side if part == "right" else 1 - side
                dx, dy = weight * .68, weight * max(-1, min(1, reach))
            image.putpixel((x,y), (round(128 + dx*126), round(128 + dy*126), 128))
    return image


if __name__ == "__main__":
    for form in BLOSSOMS:
        for part in ("left", "right", "flowers"):
            field(form, part).save(ART / f"{form}-{part}.png", optimize=True)
