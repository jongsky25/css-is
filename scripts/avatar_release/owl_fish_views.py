"""Bake the mature owl and fish turn strips from the existing coat textures.

Run with NumPy and Pillow. All projection work happens here, outside the browser.
"""
from pathlib import Path

import numpy as np
from PIL import Image

ART = Path(__file__).resolve().parents[2] / "static/avatars"


def sample(source, u, v, mask):
    # Bilinear sampling in premultiplied colour keeps feather tips translucent.
    h, w = source.shape[:2]
    u, v = np.clip(u, 0, w-1), np.clip(v, 0, h-1)
    i, j = u.astype(int), v.astype(int)
    right, below = np.minimum(w-1, i+1), np.minimum(h-1, j+1)
    dx, dy = (u-i)[..., None], (v-j)[..., None]
    pixels = ((source[j, i]*(1-dx) + source[j, right]*dx)*(1-dy)
              + (source[below, i]*(1-dx) + source[below, right]*dx)*dy)
    pixels[~mask] = 0
    return Image.fromarray(pixels.astype('uint8'), 'RGBa').convert('RGBA')


def owl(source, angle, head, feathers):
    h, w = source.shape[:2]
    y, x = np.mgrid[:h, :w]
    # The facial disc leads the shoulders. The crown tufts are farther back
    # than the beak, and the shoulders taper to the fixed talons.
    t = y / h
    yaw = np.radians(angle)
    if head:
        depth = np.minimum(np.clip((t-.17)/.20,0,1), np.clip((.99-t)/.29,0,1))
        depth = depth**2 * (3-2*depth)
    else:
        depth = .44 * (1-t**3)

    offset = x - w/2
    width = 1 - (.11 if head else .08)*np.sin(yaw)**2
    local = offset / width
    # Use the scanline silhouette for the feathered rim. The rear of the
    # disc samples the outer band of feathers as it comes into view.
    opaque = source[:, :, 3] > 240
    left = opaque.argmax(axis=1)[:, None]
    right = w-1-opaque[:, ::-1].argmax(axis=1)[:, None]
    radius = w * .50
    longitude = np.arcsin(np.clip(local/radius, -1, 1)) - .88*yaw*depth
    u = w/2 + radius*np.sin(longitude)
    # Keep the outer strands fixed, including partially transparent tips.
    edge = np.clip((np.minimum(w/2+local-left, right-w/2-local)-2)/19, 0, 1)
    weight = edge * np.minimum(1, depth*8)
    # Roll the texture into the rim without stretching a column of pixels.
    margin = np.minimum(u-left, right-u)
    feather = np.clip((22-margin)/22, 0, 1)
    u = (1-weight)*(w/2+local) + weight*np.where(
        margin < 16, np.where(u < w/2, left+16, right-16) + np.sign(w/2-u)*(16-margin)*.33, u)
    face = sample(source, u, y, abs(local)<w/2)
    if head:
        # The nape comes into view past the edge of the disc. Sample the
        # same coat's wing feathers, preserving the original head silhouette.
        back = np.maximum(feather, np.clip((abs(longitude)-.93)/.32, 0, 1))*weight*min(1, abs(angle)/22)
        fh, fw = feathers.shape[:2]
        wing = sample(feathers, fw*(.10+.19*np.clip((abs(longitude)-.93)/1.25,0,1)), fh*(.18+.72*t), back>0)
        wing.putalpha(Image.fromarray((255*back).astype('uint8')))
        face.alpha_composite(wing)
    return face


def fish(source, angle, veil):
    h, w = source.shape[:2]
    y, x = np.mgrid[:h, :w]
    # The body is a stack of elliptical cross sections, with a much thinner
    # dorsal fin and a trailing tail. The far side shares the near side paint.
    if veil:
        axis, depth, center, height = 221, 42, 92, 37
    else:
        axis, depth, center, height = 174, 57, 119, 54
    yaw = np.radians(angle)
    c, s = np.cos(yaw), np.sin(yaw)
    silhouette = w - 1 - (source[:, ::-1, 3] > 190).argmax(axis=1)[:, None]
    front = np.minimum(silhouette, (280 if veil else 238) - .018*(y-center)**2)
    front = silhouette*(1-s*s) + front*s*s
    radius = depth*np.sqrt(np.maximum(0, 1-((y-center)/height)**2))
    radius = np.maximum(radius, 5*np.sin(np.pi*y/h))
    half = np.maximum(6, front-axis)
    # Project the nose and both eyes. The rear half runs into the tail
    # root at the tangent, then recedes behind the body as the fish turns.
    local = x - (w/2 + (axis-w/2)*c)
    extent = np.hypot(half*c, radius*s)
    phi = np.arctan2(radius*s, half*c)
    theta = np.arccos(np.clip(local/extent, -1, 1)) - phi
    u = axis + half*np.cos(theta)
    # Round the lips more tightly than the forehead.
    u -= 7*s*np.exp(-((y-center-5)/4)**2)*(1-np.exp(-(theta/.23)**2))*np.exp(-(theta/.51)**4)
    rear = (local + radius*s) / max(.001, c)
    u = np.where(local < -radius*s, axis+rear, u)
    result = sample(source, u, y, (u >= 0) & (local <= extent))
    # A pair of pectoral fins fans out from behind the cheeks.
    fx, fy, fw, fh = (221,119,17,10) if veil else (173,153,20,12)
    for side in (-1, 1):
        span = (x-w/2)*side - depth*.82 - side*(axis-w/2)*c
        rise = y - (center+height*.38) - span*.48
        fin = sample(source, fx-span*fw/18, fy+rise, (abs(span)<19) & (abs(rise)<fh))
        alpha = np.clip(1-(span/19)**2-(rise/fh)**2,0,1)
        fin.putalpha(Image.fromarray((np.minimum(1,alpha*6)*255*s**6).astype('uint8')))
        fin.alpha_composite(result)
        result = fin
    return result


def bake(folder, part, angles, render, width):
    with Image.open(folder / (part + '.webp')) as paint:
        src = np.array(paint.convert('RGBa'), dtype=float)
    height = round(width*len(src)/src.shape[1])
    strip = Image.new('RGBA', (width*len(angles), height))
    for index, angle in enumerate(angles):
        pose = render(src, angle) if angle else Image.fromarray(src.astype('uint8'), 'RGBa').convert('RGBA')
        strip.paste(pose.resize((width, height), Image.Resampling.LANCZOS), (index*width, 0))
    strip.save(folder / (part + '-turn.webp'), quality=90, method=5)


if __name__ == '__main__':
    for form in ('marigold', 'moonveil'):
        bake(ART/'fish'/form, 'rest', np.linspace(0, 90, 25),
             lambda src, a: fish(src, a, form == 'moonveil'), 288)
    for form in ('honeyruff', 'pearlwing'):
        feathers = np.array(Image.open(ART/'owl'/form/'breast.webp').convert('RGBa'), dtype=float)
        for part in ('head', 'breast'):
            bake(ART/'owl'/form, part, range(-48, 49, 3),
                 lambda src, a: owl(src, a, part == 'head', feathers), 224 if part == 'head' else 160)
