"""Bake both coats' frontal layers and 25 registered headings from rabbit_profile.svg.

Run offline with Pillow, PyGObject and the GdkPixbuf SVG loader. The browser
only clips the resulting WebPs. All poses use the original 236 x 352 canvas.
"""
import math
import re
from pathlib import Path
from xml.etree import ElementTree as ET

import gi
from PIL import Image, ImageChops, ImageFilter

gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf

ART = Path(__file__).resolve().parents[2] / "static/avatars/rabbit"
MASTER = Path(__file__).with_name("rabbit_profile.svg")
CROP = (16, 110, 208, 240)
HALF = 12
COLORS = {
    "cream": ("#fff5df", "#f6dbb7", "#d8af85", "#fae6c9", "#e6c8a6", "#bd8b64", "#b18d6f"),
    "chestnut": ("#b67b55", "#9f6541", "#78462b", "#fff5e6", "#f4e4d3", "#532f1d", "#74513b"),
}
NUMBER = re.compile(r"-?\d*\.?\d+")


def pose(source, fraction, part, coat):
    root = ET.fromstring(source)
    # The nose advances quickly while the nearer eye rounds the cheek. The
    # bridge hides the far eye before the rabbit reaches full profile.
    turn = math.sin(fraction * math.pi / 2)
    near_x = 77 + 52 * fraction
    far_x = 139 + 36 * turn
    for el in root.iter():
        name = el.get("id")
        if "data-front" in el.attrib:
            front = iter(float(x) for x in NUMBER.findall(el.get("data-front")))
            travel = turn if el.get("data-travel") == "muzzle" else fraction

            def coordinate(match):
                start = next(front)
                return f"{start + travel * (float(match[0]) - start):.3f}"
            el.set("d", NUMBER.sub(coordinate, el.get("d")))
        if name in ("near-eye", "far-eye"):
            if name == "near-eye":
                x, y = near_x, 174 - 6 * fraction
                scale = 1
            else:
                x, y = far_x, 174 - 9 * fraction
                scale = -max(0, math.cos(min(1, fraction / .78) * math.pi / 2))
            el.set("transform", f"translate({x} {y}) scale({scale} {1.12 - .12 * turn}) translate(-129 -168)")
        if name in ("far-whisker", "far-mouth", "tooth"):
            el.set("opacity", str(1 - turn))
        if name == "fur-strokes":
            el.set("opacity", str(.32 * turn))
        hidden = (
            (name == "blaze" and coat == "cream")
            or (name == "nose" and part != "nose")
            or (name == "skull" and part in ("nose", "detail"))
            or (name == "features" and part in ("back", "nose"))
            or el.get("class") == ("open" if part == "lids" else "shut")
        )
        if hidden:
            el.set("display", "none")
    loader = GdkPixbuf.PixbufLoader.new_with_type("svg")
    loader.set_size(472, 704)
    loader.write(ET.tostring(root))
    loader.close()
    bitmap = loader.get_pixbuf()
    return Image.frombytes("RGBA", (472, 704), bitmap.get_pixels()).resize((236, 352), Image.Resampling.LANCZOS)


def bake(coat):
    source = MASTER.read_text()
    for token, value in zip(("FUR_LIGHT", "FUR_MID", "FUR_SHADE", "CHEEK", "CHEEK_SHADE", "INK", "WHISKER"), COLORS[coat]):
        source = re.sub(rf"\b{token}\b", value, source)
    width, height = CROP[2] - CROP[0], CROP[3] - CROP[1]
    parts = ("head", "back", "nose", "lids")
    sheets = {part: Image.new("RGBA", (width * (2 * HALF + 1), height)) for part in parts}
    for step in range(HALF + 1):
        fraction = step / HALF
        detail = pose(source, fraction, "detail", coat)
        back = pose(source, fraction, "back", coat)
        opened = Image.alpha_composite(back, detail)
        closed = pose(source, fraction, "lids", coat)
        # Only the eye patches need to cover the face during a blink.
        difference = ImageChops.difference(opened.convert("RGB"), closed.convert("RGB"))
        mask = difference.convert("L").point(lambda value: 255 if value > 3 else 0)
        lids = Image.new("RGBA", opened.size)
        lids.paste(closed, mask=mask.filter(ImageFilter.MaxFilter(3)))
        layers = dict(head=detail, back=back, nose=pose(source, fraction, "nose", coat), lids=lids)
        for part, image in layers.items():
            sheet = sheets[part]
            sheet.paste(image.crop(CROP), (width * (HALF + step), 0))
            if step:
                mirrored = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                # Mirror around the planted neck at x=108 on the 236px canvas.
                offset = image.width - 216
                left = mirrored.crop((CROP[0] + offset, CROP[1], CROP[2] + offset, CROP[3]))
                sheet.paste(left, (width * (HALF - step), 0))
            else:
                resting = opened if part == "head" else image
                resting.save(ART / f"{coat}-{part}.webp", quality=90, method=6)
    for part, sheet in sheets.items():
        sheet.save(ART / f"{coat}-turn-{part}.webp", quality=90, method=6)


if __name__ == "__main__":
    for name in COLORS:
        bake(name)
