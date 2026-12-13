"""Bake the mature rabbit's painted rig. Run offline with NumPy, SciPy and Pillow.

The source sheets contain two coats. The portrait columns show front, quarter
and profile. All runtime layers register to the same 236 x 352 design canvas.
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps
from scipy.ndimage import distance_transform_edt, map_coordinates
from scipy.spatial import Delaunay

SOURCE = Path(__file__).with_name("rabbit_paint")
ART = Path(__file__).resolve().parents[2] / "static/avatars/rabbit"
CELL = (192, 130)
CROP = (16, 110)
HALF = 12
# Sheet coordinates for the nose, the near eye and the far eye in each drawing.
# The last far-eye landmark collapses at the far edge of the profile.
NOSES = [(273, 303, 35, 20), (401, 302, 28, 21), (466, 299, 17, 18)]
NEAR = [(166, 228, 66, 50), (240, 227, 73, 51), (339, 228, 55, 50)]
FAR = [(364, 227, 63, 51), (417, 222, 28, 46), (423, 228, 1, 6)]
# Crown, temples, cheeks, chin, lip and muzzle corners.
CONTOURS = [
    [(263,47),(125,91),(401,95),(56,193),(465,195),(34,310),(492,312),
     (100,414),(426,410),(267,470),(272,347),(209,364),(337,364)],
    [(256,45),(113,93),(370,92),(58,198),(432,190),(34,313),(473,311),
     (98,410),(426,411),(266,464),(404,345),(335,365),(442,351)],
    [(247,50),(112,90),(347,94),(49,199),(402,188),(32,311),(473,313),
     (97,411),(418,402),(258,463),(463,341),(405,359),(470,338)],
]


def save(image, filename):
    image.save(ART / filename, quality=90, method=6)


def ellipse_mask(oval, padding=0, blur=0):
    x, y, rx, ry = oval
    mask = Image.new("L", (512, 512))
    ImageDraw.Draw(mask).ellipse((x-rx-padding, y-ry-padding, x+rx+padding, y+ry+padding), fill=255)
    return mask.filter(ImageFilter.GaussianBlur(blur)) if blur else mask


def patch(image, mask):
    result = image.copy()
    result.putalpha(ImageChops.multiply(image.getchannel("A"), mask))
    return result


def key_layers(opened, closed, key):
    nose = NOSES[key]
    x, y, rx, ry = nose
    nose_mask = ellipse_mask(nose, 3, 1)
    # The sniffing nose moves independently. Paint muzzle fur underneath it.
    fur = opened.crop((x-rx-4, y+ry+3, x+rx+5, y+ry+18))
    under = opened.copy()
    under.paste(fur.resize((2*rx+9, 2*ry+9)), (x-rx-4, y-ry-4))
    face = Image.composite(under, opened, nose_mask)
    face.putalpha(opened.getchannel("A"))
    lids = ellipse_mask(NEAR[key], 15, 4)
    if key < 2:
        lids = ImageChops.lighter(lids, ellipse_mask(FAR[key], 12, 3))
    return {"head":face, "lids":patch(closed, lids), "nose":patch(opened, nose_mask)}


def landmarks(key):
    points = [(0,0), (511,0), (0,511), (511,511), (0,255), (511,255), *CONTOURS[key]]
    for x, y, rx, ry in (NEAR[key], FAR[key], NOSES[key]):
        points.extend([(x-rx,y), (x,y-ry), (x+rx,y), (x,y+ry), (x,y)])
    return np.array(points, dtype=float)


def texture(image):
    pixels = np.asarray(image, dtype=np.float32).copy()
    pixels[..., :3] *= pixels[..., 3:] / 255
    return pixels


def sample_map(a, b, weight, xy):
    # Warp each key to common facial landmarks before interpolating its paint.
    mesh = Delaunay(a + (b-a) * weight)
    simplex = mesh.find_simplex(xy)
    transform = mesh.transform[simplex]
    bary = np.einsum("...ij,...j->...i", transform[..., :2, :], xy-transform[..., 2, :])
    bary = np.dstack((bary, 1-bary.sum(axis=-1)))
    maps = []
    for points in (a, b):
        source = np.einsum("...k,...kj->j...", bary, points[mesh.simplices[simplex]])[::-1]
        source[:, simplex < 0] = -1
        maps.append(source)
    return maps


def frame(first, second, maps, weight):
    mixed = np.zeros((*maps[0].shape[1:], 4), dtype=np.float32)
    for image, coords, amount in zip((first,second), maps, (1-weight,weight)):
        for channel in range(4):
            mixed[...,channel] += amount * map_coordinates(image[...,channel], coords, order=1, prefilter=False)
    mixed[..., :3] *= 255 / np.maximum(1, mixed[..., 3:])
    return Image.fromarray(mixed.clip(0,255).astype("uint8")).resize(CELL, Image.Resampling.LANCZOS)


def portrait(coat, row, heads, closed):
    keys = []
    for key in range(3):
        box = (key*512,row*512,(key+1)*512,(row+1)*512)
        layers = key_layers(heads.crop(box), closed.crop(box), key)
        keys.append({part:texture(layer) for part,layer in layers.items()})
    # Render at double resolution, then filter down to the shipped atlas cells.
    y,x = np.mgrid[:CELL[1]*2,:CELL[0]*2] / 2 + .25
    xy = np.dstack(((x+CROP[0]-20)*512/172, (y+CROP[1]-103)*512/143))
    sheets = {part:Image.new("RGBA",(CELL[0]*(2*HALF+1),CELL[1])) for part in keys[0]}
    for step in range(HALF+1):
        section = min(step//6,1)
        weight = (step-section*6)/6
        maps = sample_map(landmarks(section),landmarks(section+1),weight,xy)
        for part,sheet in sheets.items():
            cell = frame(keys[section][part],keys[section+1][part],maps,weight)
            sheet.paste(cell,((HALF+step)*CELL[0],0))
            if step:
                # The neck hinge is at design x=108, four pixels left of cell center.
                left = Image.new("RGBA", CELL)
                left.paste(ImageOps.mirror(cell),(-8,0))
                sheet.paste(left,((HALF-step)*CELL[0],0))
            else:
                resting = Image.new("RGBA",(236,352))
                resting.paste(cell,CROP)
                save(resting,f"{coat}-{part}.webp")
    for part,sheet in sheets.items():
        save(sheet,f"{coat}-turn-{part}.webp")

    # The map's rear-facing pose shows the fur on the back of the skull.
    # Sample the nape of the profile drawing, well behind the visible eye.
    profile = heads.crop((1024,row*512,1536,(row+1)*512))
    nape = profile.crop((33,45,240,466)).resize((250,425),Image.Resampling.LANCZOS)
    back = Image.new("RGBA",(512,512))
    back.paste(nape,(10,45))
    back.paste(ImageOps.mirror(nape),(260,45))
    # Extend fur into the silhouette's boundary before applying its matte.
    pixels = np.asarray(back)
    nearest = distance_transform_edt(pixels[...,3] < 180, return_distances=False, return_indices=True)
    back = Image.fromarray(pixels[tuple(nearest)])
    back.putalpha(heads.crop((0,row*512,512,(row+1)*512)).getchannel("A"))
    resting = Image.new("RGBA",(236,352))
    resting.paste(back.resize((172,143),Image.Resampling.LANCZOS),(20,103))
    save(resting,f"{coat}-back.webp")


def body_parts(coat, row, sheet):
    top = row*512
    def cut(left,right):
        cell = sheet.crop((left,top,right,top+512))
        return cell.crop(cell.getchannel("A").point(lambda a: 255 if a>8 else 0).getbbox())

    def registered(image, box):
        x,y,w,h = box
        layer = Image.new("RGBA",(472,704))
        layer.paste(image.resize((2*w,2*h),Image.Resampling.LANCZOS),(2*x,2*y))
        return layer

    upright = ImageOps.mirror(cut(640,980))
    save(registered(upright,(53,7,51,143)),f"{coat}-ear-l.webp")
    save(registered(cut(990,1536),(120,30,87,120)),f"{coat}-ear-r.webp")
    body = registered(cut(0,638),(29,189,176,152))
    with Image.open(SOURCE/"collar.webp") as collar:
        body.alpha_composite(collar.resize((118,94),Image.Resampling.LANCZOS),(150,424))
    # Separate the two outside paws at their upper crease. Keep a small fur
    # overlap at the cuffs so the hind-foot push can lift without a gap.
    feet = Image.new("L",body.size)
    draw = ImageDraw.Draw(feet)
    for polygon in ([(29,323),(48,321),(55,316),(65,313),(75,315),(82,322),(83,343),(29,343)],
                    [(140,324),(147,316),(158,313),(172,315),(187,322),(189,343),(140,343)]):
        draw.polygon([(2*x,2*y) for x,y in polygon],fill=255)
    feet = feet.filter(ImageFilter.GaussianBlur(1))
    save(patch(body,feet),f"{coat}-feet.webp")
    keep = ImageOps.invert(feet.filter(ImageFilter.MinFilter(13)))
    save(patch(body,keep),f"{coat}-body.webp")


if __name__ == "__main__":
    with (Image.open(SOURCE/"heads.webp") as heads, Image.open(SOURCE/"closed.webp") as closed,
          Image.open(SOURCE/"body-parts.webp") as parts):
        for row,coat in enumerate(("cream","chestnut")):
            portrait(coat,row,heads,closed)
            body_parts(coat,row,parts)
