"""Bake the approved whole-turtle study into SVG-friendly motion and floor strips."""
import base64
import io
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
STUDY = ROOT / "docs/design/turtle-field-study"
OUTPUT = ROOT / "static/avatars/turtle"
WIDTH, HEIGHT = 240, 138  # 120 × 69 units, cropped from y=54 at 2x
COLUMNS = 12

# Crown and collar in the profile, three-quarter and frontal paintings.
MOUNTS = {
    "ambervault": [(101, 73, 94, 89), (93, 72, 85, 92), (61, 73, 61, 94)],
    "jadestream": [(103, 79, 96, 91), (94, 79, 87, 94), (61, 84, 61, 99)],
}


def mounts(form, pose):
    side = math.cos(pose["angle"])
    yaw = math.acos(min(1, abs(side))) * 4 / math.pi
    i = min(1, int(yaw))
    a, b = MOUNTS[form][i:i + 2]
    coordinates = [left + (right - left) * (yaw - i) for left, right in zip(a, b)]
    tuck = pose["tuck"]
    for j in (0, 2):
        # Both mounts travel back under the rim with the painted neck.
        x = coordinates[j] + abs(side) * (3 * pose["reach"] - 28 * tuck)
        coordinates[j] = (120 - x if side < 0 else x) + pose["travel"] + 5 * pose.get("lane", 0)
        coordinates[j + 1] += 22 * tuck - 2 * pose["reach"]
    return [round(v, 1) for v in coordinates] + [round(max(0, 1 - tuck * 1.45), 2)]


def blink_on_peek(tile, form, frame):
    # Frames 121–125 hold the same front-facing peek. Pull a sliver of
    # the painted upper lid down across each eye, then open it again.
    closure = math.sin(math.pi * (frame - 121) / 4)
    eye_y = 109 if form == "ambervault" else 110
    depth = round(7 * closure)
    if depth <= 0:
        return
    for eye_x in (121, 142):
        left, top = eye_x - 3, eye_y - 3
        lid = tile.crop((left, top - 1, left + 6, top + 1)).resize((6, depth))
        mask = Image.new("L", (6, 7))
        ImageDraw.Draw(mask).ellipse((0, 0, 5, 6), fill=255)
        tile.paste(lid, (left, top), mask.crop((0, 0, 6, depth)))


def bake(page, kind, form):
    size = (WIDTH, HEIGHT)
    sheet = Image.new("RGBA", (COLUMNS * WIDTH, 15 * HEIGHT))
    floor = Image.new("RGBA", (16 * WIDTH, HEIGHT))
    coordinates = []
    for frame in range(170):
        data, pose = page.evaluate("""([frame, kind]) => {
          const pose = {angle:0, stride:0, walk:0, reach:0, travel:0, blink:0, tuck:0};
          if (frame < 17) pose.angle = Math.PI / 2 * (1 - frame / 16);
          else if (frame < 33) {
            pose.walk = 1;
            pose.stride = (frame - 17) / (16 * (kind === 2 ? .91 : .73));
          } else if (frame < 49) pose.reach = (frame - 33) / 15;
          else Object.assign(pose, hideAndPeek((frame - 49) / 15));
          drawCandidate(canvas, kind, pose);
          return [canvas.toDataURL(), pose];
        }""", [frame, kind])
        image = Image.open(io.BytesIO(base64.b64decode(data.split(",")[1])))
        tile = Image.new("RGBA", size)
        tile.paste(image.crop((0, 108, WIDTH, 108 + HEIGHT)), (round(pose.get("lane", 0) * 10), 0))
        if 121 < frame < 125:
            blink_on_peek(tile, form, frame)
        sheet.paste(tile, (frame % COLUMNS * WIDTH, frame // COLUMNS * HEIGHT))
        if frame == 0:
            tile.save(OUTPUT / f"{form}.webp", quality=94)
        if 17 <= frame < 33:
            floor.paste(tile, ((frame - 17) * WIDTH, 0))
        coordinates.append(mounts(form, pose))
    sheet.save(OUTPUT / f"{form}-motion.webp", quality=90)
    floor.save(OUTPUT / f"{form}-stride.webp", quality=90)
    (OUTPUT / f"{form}.json").write_text(json.dumps(coordinates, separators=(",", ":")) + "\n")


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        page.route("https://study.invalid/**", lambda route: route.fulfill(
            path=STUDY / route.request.url.rsplit("/", 1)[1]))
        page.goto("https://study.invalid/index.html")
        page.evaluate("ready")
        page.evaluate("window.canvas=document.createElement('canvas'); canvas.width=240; canvas.height=280")
        for kind, form in enumerate(MOUNTS, 1):
            bake(page, kind, form)
        browser.close()


if __name__ == "__main__":
    main()
