"""Bake 60-view plant rotations from Office Connect's own SVG and WebP artwork.

Run from the project root with .venv/bin/python scripts/avatar_release/plant_orbits.py.
Chromium paints the individual parts. At runtime each companion only needs one WebP.
"""
from io import BytesIO
from itertools import count
from math import cos, pi, sin
from pathlib import Path
import sys

from jinja2 import Environment, FileSystemLoader
import numpy as np
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

from gallery import ROOT
from owl_fish_views import ART, sample

FORMS = {
    'plant': ('rose_posy', 'meadow_arc'),
    'sunflower': ('golden_mantle', 'copper_chorus'),
    'fern': ('tideglass_fan', 'willowfall_fern'),
    'bonsai': ('ember_stair', 'eastward_pine'),
    'cactus': ('apricot_spire', 'carmine_cushion'),
    'succulent': ('blue_saucer', 'rose_spire'),
    'mushroom': ('honeyfold', 'lantern_bell'),
}
STEPS = 60
W, H = 240, 280
DEST = ART / 'turns'


def capture(page, kind, stage, form):
    # Paint each branch separately, including the hidden section behind its neighbours.
    ids = count()
    env = Environment(loader=FileSystemLoader(ROOT/'templates'), autoescape=True)
    env.globals.update(avatar_uid=lambda: 'shoot-'+str(next(ids)), avatar_family=lambda k: 'plant',
                       avatar_is_swimmer=lambda k: False, avatar_month=lambda: 0,
                       avatar_outfit=lambda: 'default', avatar_thresholds=lambda k: range(7))
    m = env.get_template('_avatars.html').module
    svg = m.avatar_svg(kind, stage, preferences=dict(mode='none', items=[], coat=form))
    page.set_content(f'<base href="http://localhost/">{m.avatar_defs()}'
                     '<style>body{margin:0} #tiles{display:grid;grid-template-columns:repeat(5,240px)}'
                     '#tiles>svg{width:240px;height:280px}*{animation:none!important}</style>'
                     f'<div id="tiles">{svg}</div>')
    roles = page.evaluate("""kind => {
        const tiles=document.querySelector('#tiles'), original=tiles.firstElementChild;
        const soil=original.querySelector('.av-soilwet');
        for (let node=soil; node; node=node.previousElementSibling) node.dataset.part='base';
        const parts=['base','stem'];
        function split(selector,role) {
            for (const el of original.querySelectorAll(selector)) {
                el.dataset.part=parts.length;
                parts.push(role);
            }
        }
        split('.blossom-eyes,.fern-eyes','eyes');
        split('.av-leaf,.blossom-leaf','leaf');
        split('.av-bloom,.sunflower-head,.blossom-nod,.cactus-flower','bloom');
        split('.fern-branch,[class^="av-frond-"]','frond');
        split('.succulent-stalk','spray');
        split('.mush-cap','cap');
        split('.mush-shoot','shoot');
        if(kind==='mushroom'){
            const cap=original.querySelector('.av-cap');
            if(cap){
                cap.dataset.part=parts.length;parts.push('cap');
                for(const small of [...original.querySelectorAll('.av-cap')].slice(1)){
                    small.parentElement.dataset.part=parts.length;parts.push('shoot');
                }
            }
        }
        for (let i=0; i<parts.length; i++){
            const node=original.cloneNode(true);
            // Leave definitions available even when a painted part is hidden.
            for(const el of node.querySelectorAll('path,ellipse,circle,polygon,line,use,image,rect')){
                if(el.closest('defs')) continue;
                const part=el.closest('[data-part]')?.dataset.part || 'stem';
                const id=part==='base'?0:part==='stem'?1:Number(part);
                if(id!==i)el.style.display='none';
            }
            tiles.appendChild(node);
        }
        original.remove();
        return parts;
    }""", kind)
    page.wait_for_function("Array.from(document.images).every(i=>i.complete)")
    page.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
    pixels = Image.open(BytesIO(page.locator('#tiles').screenshot(omit_background=True))).convert('RGBA')
    parts = []
    for i, role in enumerate(roles):
        x, y = i % 5 * W, i // 5 * H
        tile = pixels.crop((x, y, x+W, y+H))
        if tile.getbbox():
            parts.append((role, tile))
    return parts


def smooth(x):
    x = np.clip(x, 0, 1)
    return x*x*(3-2*x)


def pixels(im):
    return np.array(im.convert('RGBa'), dtype=np.float32)


class Branch:
    """Elliptical sections along a bent stem. Each part has its own depth axis."""
    def __init__(self, role, texture, kind, stage, index):
        self.role = role
        self.kind = kind
        self.stage = stage
        self.texture = pixels(texture)
        l, top, r, bottom = texture.getbbox()
        self.center = (l+r)/2
        self.top, self.bottom = top, bottom
        self.width = r-l
        # Leaf and frond tips fan out along the third axis from their attachment.
        self.depth = 0
        if role == 'frond':
            self.depth = [-.58, -.40, .18, .46, .63, .81][index % 6]*(bottom-top)
        elif role == 'leaf':
            self.depth = [-.52, .4, -.57, .36, .27, -.31][index % 6]*(r-l)
        elif role == 'bloom':
            self.depth = 4
        elif role == 'spray':
            self.depth = -24
        elif role == 'shoot':
            self.depth = 4
        self.thickness = {'bloom':.46, 'leaf':.60,'frond':.74,'cap':.88,'shoot':.87,
                          'spray':.66}.get(role, {'succulent':.91,'bonsai':.79,
                          'cactus':.87,'mushroom':.93}.get(kind,.68))
        mask = self.texture[top:bottom,:,3]>10
        left = mask.argmax(1)
        right = W-1-mask[:,::-1].argmax(1)
        # A row of petals or needles can begin well away from the stem.
        # Fit one continuous centreline so a tiny notch in the silhouette
        # cannot displace the entire cross section on the back view.
        middle = (left+right)*.5
        valid = np.flatnonzero(mask.any(axis=1))
        middle = np.interp(np.arange(len(middle)),valid,middle[valid])
        spread = max(2,min(13,len(middle)//5))
        kernel = np.hanning(2*spread+1)
        centre = np.convolve(np.pad(middle,spread,mode='edge'),kernel/kernel.sum(),mode='valid')
        self.mid = centre[:,None]
        if kind=='bonsai' and role=='stem':
            # Trunk and branch tips wind around the root at different heights.
            self.depth = (np.sin(np.arange(top,bottom)[:,None]*.061)*13 *
                          np.clip((bottom-np.arange(top,bottom)[:,None])/45,0,1))
        if kind=='fern' and role=='frond':
            self.thickness = .92
        self.radius = np.maximum(1, np.maximum(right-centre, centre-left)+.5)[:,None]
        self.y, self.x = np.mgrid[top:bottom, :W].astype('float32')
        self.rise = np.clip((bottom-self.y)/(bottom-top),0,1)
        self.reverse = self.texture
        if role == 'stem' and (kind == 'mushroom' or (stage == 7 and kind in ('cactus','succulent'))):
            # Replace the eyes with a neighbouring band of the same stem or leaf.
            self.reverse = self.texture.copy()
            if kind == 'mushroom':
                a,b = ([0,94,85,74,64,54,47,53][stage]+10, [0,94,85,74,64,54,47,53][stage]+26)
                if stage == 7:
                    a,b = 56,82
                ref = min(103,b+2)
            elif kind == 'cactus':
                a,b,ref = (43,77,86) if top<100 else (62,94,98)
            else:
                a,b,ref = (60,92,97) if top<85 else (64,97,99)
            for row in range(2*a,min(2*b,H)):
                width = 17 if kind=='mushroom' else 31
                xs = np.arange(W//2-width*2,W//2+width*2)
                v = abs(row-2*a)
                if kind=='succulent':
                    src = self.texture[2*ref + 10 - (v//2),xs]
                elif kind=='cactus':
                    src = self.texture[2*ref + 7 - (v//2),xs]
                else:
                    src = self.texture[2*ref,xs]
                use = (src[:,3]>235) & (self.texture[row,xs,3]>235)
                # Feather the repair into the existing ribs or rosette.
                weight = smooth(min(row-2*a,2*b-row)/10)
                weight = weight * smooth((width*2-abs(xs-W//2))/14)
                alpha = (weight*use)[:,None]
                self.reverse[row,xs,:3] = self.texture[row,xs,:3]*(1-alpha)+src[:,:3]*alpha

    def project(self, c, s):
        # Orthographic ray / ellipse intersection. Front and back normals decide
        # which paint is visible, and screen-space light stays fixed as it turns.
        offset = self.depth * (self.rise if self.role in ('frond','leaf','spray') else 1)
        width = np.hypot(c,self.thickness*s)
        # The fronds and attached shoots swing out around their point of growth.
        axis = W/2+(self.mid-W/2)*c + offset*s
        if self.role=='frond':
            # Keep the longest fronds inside the same circular canopy
            # throughout the turn. Taper their reach near the outer rim.
            axis += (self.mid-self.center)*.33*s*s*self.rise
            rim = np.maximum(1, W/2-5-width*self.radius)
            distance = (axis-W/2)/rim
            reach = .75+.25*np.tanh((abs(distance)-.75)*4)
            axis = np.where(abs(distance)>.75, W/2+rim*np.sign(distance)*reach, axis)
        if self.kind in ('plant','sunflower'):
            # The blossom and its supporting fork share the same depth.
            if self.role=='stem':
                width = np.hypot(c,.35*s)
                axis += (self.mid-W/2)*.32*s
            elif self.role=='bloom':
                axis += (self.center-W/2)*.32*s
        if self.kind=='bonsai' and self.role=='stem':
            # The trunk curves in depth as well as from side to side.
            width = np.hypot(c,.68*s)
        half = width*self.radius
        view = (self.x-axis)/half
        normal = np.sqrt(np.maximum(0,1-view**2))
        phi = np.arctan2(self.thickness*s,c)
        local = view*np.cos(phi)-normal*np.sin(phi)
        facing = normal*np.cos(phi)+view*np.sin(phi)
        # A bounded arc preserves the fine outlines and avoids sampling the
        # same extreme texel over an entire hemisphere.
        surface = view - (.35 if self.role=='cap' else .19)*s*(1-view**2)
        visible = abs(view)<=1
        t = (self.y-self.top)/(self.bottom-self.top)
        # A feature on the far side of a leaf follows the opposite tangent.
        # Project both faces around the same centreline at the two profiles.
        tangent = self.radius*surface
        sign = 1 if c>=0 else -1
        result = sample(self.reverse,self.mid+sign*tangent,self.y,visible)
        if abs(c)<.32:
            # Occlusion at profile. The far side emerges from behind the
            # near one without making the overlapping branches transparent.
            exposed = max(.01,float(smooth(1-abs(c)/.32)))
            reverse = sample(self.reverse,self.mid-sign*tangent/exposed,self.y,
                             visible & (abs(surface)<=exposed))
            reverse.alpha_composite(result)
            result = reverse
        rgba = np.asarray(result).copy()
        if self.reverse is not self.texture:
            front = sample(self.texture,self.mid+self.radius*local,self.y,visible)
            alpha = smooth((facing-.20)/.33)*smooth((1-abs(view))/.13)
            alpha *= np.asarray(front)[:,:,3]/255
            rgba[:,:,:3] = (rgba[:,:,:3]*(1-alpha[:,:,None]) +
                            np.asarray(front)[:,:,:3]*alpha[:,:,None])
        if self.role=='bloom' and self.kind in ('sunflower','plant') and self.width>26:
            # Green sepals on the back of the flower head.
            yy = (t-.53)*2
            ray = np.arctan2(yy,local)
            radius = np.hypot(yy,local)
            back = smooth((-facing-.17)/.47)*smooth((.59+.14*np.cos(9*ray)-radius)/.08)
            shade = .74+.25*np.cos(9*ray)+.23*(1-radius)
            green = shade[...,None]*np.array([103,139,61])
            rgba[:,:,:3] = rgba[:,:,:3]*(1-back[...,None])+green*back[...,None]
        light = 1-(.28*(1-normal)+.13*view+.1*t)*(1-c*c)-.16*smooth(-facing)
        rgba[:,:,:3] = np.clip(rgba[:,:,:3]*light[...,None],0,255)
        return Image.fromarray(rgba)


def pose(parts, i):
    c,s = cos(2*pi*i/STEPS),sin(2*pi*i/STEPS)
    base, eyes, branches = parts
    image = base.copy()
    # Axisymmetric glazed pot. The glint travels around its curved rim.
    pen = ImageDraw.Draw(image,'RGBA')
    if eyes:
        for side in [-1,1]:
            angle = 2*pi*i/STEPS+side*.38
            if cos(angle)>0:
                x = 120+40*sin(angle)
                rx = 5.5*cos(angle)
                pen.ellipse((x-rx,239,x+rx,252),fill='#3c2922')
                pen.ellipse((x-rx*.5,241,x+rx*.1,244),fill='#fff4da')
    x = 120+32*sin(2*pi*i/STEPS-.55)
    glint = Image.new('RGBA',image.size)
    ImageDraw.Draw(glint).line((x,239,x*.85+18,256), fill=(255,233,181,
        int(90*s*s*max(0,cos(2*pi*i/STEPS-.55)))), width=4)
    image.alpha_composite(glint)
    def order(b):
        if b.role=='cap':
            return 300
        if b.role=='bloom':
            return 65*c-(b.center-W/2)*s
        return (b.depth if np.isscalar(b.depth) else 0)*c-(b.center-W/2)*s
    for b in sorted(branches,key=order):
        layer = b.project(c,s)
        image.alpha_composite(layer,(0,b.top))
    return image.resize((168,196),Image.Resampling.LANCZOS)


def model(paints,kind,stage):
    branches, counts = [],{}
    base = next(im for role,im in paints if role=='base')
    eyes = any(role=='eyes' for role,im in paints)
    for role,im in paints:
        if role in ('base','eyes'):
            continue
        index = counts.get(role,0)
        if role=='stem' and kind=='cactus' and stage>1:
            # The arms sit at either side of the round central column.
            width = 13 if stage<7 else (20 if im.getbbox()[1]<62 else 28)
            if stage==7:
                # The original portrait has a thin paint outline for the
                # petals under its separate flower layer.
                im.paste(0,(0,0,W,72 if width==20 else 111))
            for side in (-1,1):
                arm = im.copy()
                edge = int(W/2+side*(width-2)*2)
                arm.paste(0,(edge,0,W,H) if side<0 else (0,0,edge,H))
                if stage==7:
                    arm.paste(0,(0,0,W,76 if width==20 else 135))
                if arm.getbbox():
                    branch = Branch('arm',arm,kind,stage,index)
                    branch.depth = side*13
                    branches.append(branch)
            im.paste(0,(0,0,W//2-width*2,H))
            im.paste(0,(W//2+width*2,0,W,H))
        branches.append(Branch(role,im,kind,stage,index))
        counts[role]=index+1
    assert branches, (kind,stage)
    return base,eyes,branches


def render(kind,stage,form,paints):
    parts = model(paints,kind,stage)
    atlas = Image.new('RGBA',(168*(STEPS+1),196))
    for i in range(STEPS):
        atlas.paste(pose(parts,i),(i*168,0))
    atlas.paste(atlas.crop((0,0,168,196)),(STEPS*168,0))
    atlas.save(DEST/f'{kind}-{form or stage}.webp',quality=87,method=4)


def browser(pw):
    page = pw.chromium.launch().new_page(viewport={'width':1200,'height':1600},reduced_motion='reduce')
    def route(r):
        path = r.request.url.partition('http://localhost/')[2].split('?')[0]
        if path.startswith('static/') and (ROOT/path).is_file():
            r.fulfill(path=ROOT/path)
        else:
            r.fulfill(content_type='text/html',body='<html></html>')
    page.route('**/*',route)
    page.goto('http://localhost/')
    return page


if __name__=='__main__':
    DEST.mkdir(exist_ok=True)
    with sync_playwright() as pw:
        page = browser(pw)
        for kind in sys.argv[1:] or FORMS:
            for stage,form in [(s,'') for s in range(1,7)]+[(7,f) for f in FORMS[kind]]:
                print(kind,form or stage,flush=True)
                render(kind,stage,form,capture(page,kind,stage,form))
