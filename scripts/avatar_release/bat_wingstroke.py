"""Project the painted membranes through a jointed wingstroke (NumPy, Pillow).

Each column is a moment in the stroke. Each row is the same moment viewed
from a different heading, so turning never resets the wingbeat.
"""
from pathlib import Path

import numpy as np
from PIL import Image

ART = Path(__file__).resolve().parents[2] / "static/avatars/bat"
FRAMES = 24
HEADINGS = range(-40, 41, 10)
SIZE = (192, 200)
OVERSAMPLE = 2
# Coordinates in the original 480 x 500 painting, on its right wing.
U, V = np.meshgrid(np.linspace(310, 478, 13), np.linspace(189, 393, 15))
UV = np.stack([U, V], axis=-1)


def project(phase, heading, side):
    # Shoulder, wrist, and outer fingers carry successively later parts of
    # the stroke. The trailing membrane follows the leading bones.
    yaw = np.radians(heading)
    inner_wing = side * np.sin(yaw)
    span = (U - 340) * .35
    upper = np.clip(span, 0, 26.6)
    hand = span - upper
    lag = np.clip((V - 220) / 155, 0, 1)
    beat = phase - .40 * lag + .16 * inner_wing
    recovery = np.maximum(0, -np.sin(beat))
    arm_angle = np.radians(42 - 8 * inner_wing) * np.cos(beat)
    hand_angle = np.radians(55) * np.cos(beat - .54) - .28 * recovery
    reach = 1 - .23 * recovery - .09 * inner_wing
    x = side * (8 + reach * (upper * np.cos(arm_angle) + hand * np.cos(hand_angle)))
    y = (V - 226) * .068 - upper * np.sin(arm_angle) - hand * np.sin(hand_angle)
    # A loaded membrane bows between the wrist and trailing edge; on the
    # recovery stroke it slackens and folds aft with the outer fingers.
    camber = np.sin(np.pi * lag) * np.clip((U - 320) / 70, 0, 1)
    y -= camber * (3.2 + 2.1 * np.sin(beat))
    z = (225 - V) * .25 - (upper + hand) * .28 * recovery
    # The wing roots lie under the shoulder fur. The camera sees some of
    # the underside, especially as the wrist pitches up on the return.
    camera_z = z * np.cos(yaw) - x * np.sin(yaw)
    perspective = 225 / (225 - camera_z)
    screen_x = 60 + (x * np.cos(yaw) + z * np.sin(yaw)) * perspective
    screen_y = 64 + (y - .41 * camera_z) * perspective
    return (SIZE[0] / 120) * np.stack([screen_x, screen_y, camera_z], axis=-1)


def surface():
    triangles = []
    cols = U.shape[1]
    for row in range(U.shape[0] - 1):
        for col in range(cols - 1):
            i = row * cols + col
            triangles.extend(((i, i+1, i+cols+1), (i, i+cols+1, i+cols)))
    return np.array(triangles)


def paint(frame, surface_points, texels, triangles, texture):
    # Interpolate light over the curved panels, allowing the membrane to
    # catch the light differently on the power and recovery strokes.
    normals = np.cross(np.gradient(surface_points, axis=1), np.gradient(surface_points, axis=0))
    normals /= np.maximum(np.linalg.norm(normals, axis=-1, keepdims=True), 1e-6)
    light = (.86 + .22 * np.abs(normals @ np.array([-.35, -.58, .73]))).reshape(-1)
    vertices = surface_points.reshape(-1, 3) * OVERSAMPLE

    for tri in triangles[np.argsort(vertices[triangles, 2].mean(axis=1))]:
        a, b, c = vertices[tri, :2]
        lo = np.maximum(0, np.floor(np.min([a, b, c], axis=0)).astype(int))
        hi = np.minimum(frame.shape[1::-1], np.ceil(np.max([a, b, c], axis=0)).astype(int))
        if np.any(lo >= hi):
            continue
        bx, by = b-a
        cx, cy = c-a
        det = bx*cy - by*cx
        if abs(det) < .01:
            continue
        y, x = np.mgrid[lo[1]:hi[1], lo[0]:hi[0]]
        dx, dy = x+.5-a[0], y+.5-a[1]
        wb, wc = (cy*dx-cx*dy)/det, (bx*dy-by*dx)/det
        inside = (wb >= 0) & (wc >= 0) & (wb+wc <= 1)
        t0, t1, t2 = texels[tri]
        uv = t0 + wb[inside,None]*(t1-t0) + wc[inside,None]*(t2-t0)
        u, v = uv.astype(int).T
        fu, fv = (uv - uv.astype(int)).T
        top = texture[v,u] * (1-fu[:,None]) + texture[v,u+1] * fu[:,None]
        bottom = texture[v+1,u] * (1-fu[:,None]) + texture[v+1,u+1] * fu[:,None]
        samples = top * (1-fv[:,None]) + bottom * fv[:,None]
        l0, l1, l2 = light[tri]
        shade = l0 + wb[inside]*(l1-l0) + wc[inside]*(l2-l0)
        samples[:,:3] *= shade[:,None]
        samples = np.clip(samples, 0, 255).astype(np.uint8)
        visible = samples[:,3] > 0
        frame[y[inside][visible], x[inside][visible]] = samples[visible]


def main():
    triangles = surface()
    for folder in (ART, ART / "copper"):
        texture = np.asarray(Image.open(folder / "spread.webp").convert("RGBA"))
        sheet = Image.new("RGBA", (SIZE[0]*FRAMES, SIZE[1]*len(HEADINGS)))
        for row, heading in enumerate(HEADINGS):
            for column in range(FRAMES):
                phase = 2 * np.pi * column / FRAMES
                frame = np.zeros((SIZE[1]*OVERSAMPLE, SIZE[0]*OVERSAMPLE, 4), dtype=np.uint8)
                sides = (1, -1) if heading >= 0 else (-1, 1)
                for side in sides:
                    vertices = project(phase, heading, side)
                    texels = UV.reshape(-1, 2).copy()
                    if side < 0:
                        texels[:,0] = texture.shape[1]-1-texels[:,0]
                    paint(frame, vertices, texels, triangles, texture)
                sheet.paste(Image.fromarray(frame).resize(SIZE, Image.Resampling.LANCZOS), (column*SIZE[0], row*SIZE[1]))
        sheet.save(folder / "flight-turn.webp", quality=86, method=4)


if __name__ == "__main__":
    main()
