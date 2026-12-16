"""Render the two perched owls rotating about their feet. Requires NumPy and Pillow."""
from math import cos, sin, radians

import numpy as np
from PIL import Image

from owl_fish_views import ART, sample

FRAMES = 72
SCALE = 3
Y, X = (np.mgrid[:120*SCALE, :100*SCALE].astype(np.float32)+.5)/SCALE
X -= 50
Y += 8


def smooth(t):
    t = np.clip(t, 0, 1)
    return t*t*(3-2*t)


def surface(x, radius, depth, yaw):
    """Near ray intersection with a horizontal ellipse, in object space."""
    c, s = cos(yaw), sin(yaw)
    span = np.hypot(radius*c, depth*s)
    screen = x / np.maximum(.01, span)
    angle = np.arcsin(np.clip(screen, -1, 1)) - np.arctan2(depth*s, radius*c)
    return np.sin(angle), np.cos(angle), screen, angle


def paint(texture, u, v, mask):
    h, w = texture.shape[:2]
    return sample(texture, (w-1)*u, (h-1)*v, mask)


def shade(layer, light):
    pixels = np.array(layer)
    pixels[:, :, :3] = np.clip(pixels[:, :, :3]*light[..., None], 0, 255)
    return Image.fromarray(pixels)


def contour(texture, t):
    row = texture[np.clip((t[:, :1]*(len(texture)-1)).astype(int), 0, len(texture)-1).ravel(), :, 3] > 100
    left = row.argmax(axis=1)[:, None]/texture.shape[1]
    right = 1-row[:, ::-1].argmax(axis=1)[:, None]/texture.shape[1]
    return left, right


def plumage(wing, angle, t, screen):
    # Wrap the mantle in repeating bands of the coat’s coverts.
    u = .676+.16*np.arcsin(np.cos(4*angle+.28*np.sin(3*angle)*t))
    v = .18+.53*t+.045*np.cos(angle*7)
    layer = paint(wing, u, v, abs(screen) <= 1)
    return shade(layer, .98-.20*screen**2-.13*screen-.32*t**3+.06*np.cos(7*angle))


def head(art, pearl, yaw, lift):
    source = art['head']
    w, top = (38.5, 11.5) if pearl else (43, 12.5)
    t = (Y+lift-top)/70
    left, right = contour(source, t)
    # The horn tufts sit above the skull and turn on their own attachment points.
    dome = np.sqrt(np.maximum(0, 1-((t-.54)/.49)**2))
    radius = w*((right-left)*smooth((t-.19)/.14)+dome*(1-smooth((t-.19)/.14)))
    if pearl:
        radius = w*(right-left)
    cap = w*np.sqrt(np.maximum(0, 1-((t-.55)/(.54 if pearl else .50))**2))
    radius = radius + (cap-radius)*sin(yaw)**2*(1-smooth((t-.10)/.22))
    u, z, screen, angle = surface(X, radius, .88*radius, yaw)
    visible = (abs(screen) <= 1) & (t >= 0) & (t <= 1)
    nape = plumage(art['wing'], angle, t, screen)
    nape.putalpha(Image.fromarray((255*visible*smooth((1-abs(screen))*25)).astype('uint8')))
    # Sample cheek down in place of the bill, which is projected separately.
    center = .53 if pearl else .523
    coord = .5+.5*u*radius/w
    length = .137 if pearl else .148
    b = (t-(.587 if pearl else .571))/length
    under_bill = (abs(coord-center)<.06) & (b>=0) & (b<=1.1)
    front = paint(source, np.where(under_bill, coord, coord),
                  np.where(under_bill, .742+.04*b, t), visible)
    blend = smooth((z-.15)/.4)
    front.putalpha(Image.fromarray((np.asarray(front)[:,:,3]*blend).astype('uint8')))
    nape.alpha_composite(front)
    if not pearl:
        for side in (-1, 1):
            tuft_x = side*31*cos(yaw)+6*sin(yaw)
            local = (X-tuft_x)*side
            scale = np.hypot(cos(yaw), .26*sin(yaw))
            if cos(yaw) < 0:
                local = -local
            tu = .5+side*(31+local/scale)/86
            tuft = paint(source, tu, t, (side*(tu-.5)>.18) & (t < .29) & (t >= 0))
            tuft.putalpha(Image.fromarray((np.asarray(tuft)[:,:,3]*smooth((.29-t)/.12)
                                           *smooth((side*(tu-.5)-.18)/.13)).astype('uint8')))
            if -side*sin(yaw) > .1:
                nape.alpha_composite(tuft)
            else:
                tuft.alpha_composite(nape)
                nape = tuft
    # A short downward hooked bill stands proud of the facial disc at profile.
    reach = .88*w*(.98+.13*np.sin(np.pi*b)-.05*b)
    bill_x = X - reach*sin(yaw) - 2*w*(center-.5)*cos(yaw)
    width = np.hypot(cos(yaw), .84*sin(yaw))
    bill_u = bill_x/(2*w*width)
    edge = .058-.054*smooth((b-.42)/.65)-.025*(1-smooth(b/.31))
    bill = paint(source, center+bill_u, t, (b>=0) & (b<=1.05))
    alpha = smooth((edge-abs(bill_u))/.009)*smooth(b/.08)*smooth((1.05-b)/.11)
    bill.putalpha(Image.fromarray((np.asarray(bill)[:,:,3]*alpha).astype('uint8')))
    if cos(yaw) < 0:
        bill.alpha_composite(nape)
        return bill
    nape.alpha_composite(bill)
    return nape


def body(art, pearl, yaw, lift):
    top, w, foot = (55.5, 31, 115.53) if pearl else (59.5, 36, 115.4)
    t = (Y+lift-top)/(foot-top+1.25)
    left, right = contour(art['breast'], t)
    radius = w*(right-left)*(1-.23*smooth((t-.86)/.14)*sin(yaw/2)**2)
    u, z, screen, angle = surface(X, radius, .85*radius, yaw)
    visible = (abs(screen) <= 1) & (t >= 0) & (t <= 1)
    back = plumage(art['wing'], angle, t, screen)
    back.putalpha(Image.fromarray((255*visible).astype('uint8')))
    breast = paint(art['breast'], .5+.5*u*radius/w, t, visible)
    breast.putalpha(Image.fromarray((np.asarray(breast)[:,:,3]*smooth((z-.06)/.40)).astype('uint8')))
    back.alpha_composite(breast)
    # Folded flight feathers lie along each flank from shoulder to tail.
    for side in (-1, 1):
        longitude = np.arctan2(side*u, z)
        along = (longitude-1.02-.32*t)/1.75
        down = (t-.22-.21*along)/.70
        wing = paint(art['wing'], .98-.96*along, down, visible & (along>0) & (along<1) & (down>0) & (down<1))
        wing.putalpha(Image.fromarray((np.asarray(wing)[:,:,3]*smooth(along*5)*smooth((1-along)*6)).astype('uint8')))
        back.alpha_composite(shade(wing, 1-.23*screen**2-.09*screen))
    back = shade(back, 1-.32*np.exp(-((Y+lift-76)/9)**2))
    base = Image.new('RGBA', back.size)
    for side in (-1, 1):
        dx = X-side*.36*w*cos(yaw)-4*sin(yaw)
        step = max(0, side*sin(4*yaw))*2.8
        v = (Y+step-foot)/(124.5-foot)
        a = .5+side*.18+dx/(2*w*np.hypot(cos(yaw),.73*sin(yaw)))
        base.alpha_composite(paint(art['talons'], a, v, (abs(dx)<.235*w) & (v>=0) & (v<=1)))
    base.alpha_composite(back)
    return base


def render(art, pearl, frame):
    yaw = radians(360*(frame % FRAMES)/FRAMES)
    lift = 1.3*sin(4*yaw)**2
    pose = body(art, pearl, yaw, lift)
    pose.alpha_composite(head(art, pearl, yaw+.14*sin(2*yaw)**2, lift))
    return pose.resize((200, 240), Image.Resampling.LANCZOS)


def textures(form):
    return {name: np.array(Image.open(ART/'owl'/form/(name+'.webp')).convert('RGBa'), dtype=np.float32)
            for name in ('breast', 'head', 'wing', 'talons')}


if __name__ == '__main__':
    for form in ('honeyruff', 'pearlwing'):
        art = textures(form)
        strip = Image.new('RGBA', (200*(FRAMES+1), 240))
        for i in range(FRAMES+1):
            strip.paste(render(art, form == 'pearlwing', i), (200*i, 0))
        strip.save(ART/'owl'/form/'orbit.webp', quality=89, method=5)
