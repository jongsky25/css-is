"""Bake full turns from the original companion artwork.

Run .venv/bin/python scripts/avatar_release/animal_orbits.py [cat dog ...]
from the repository root. The browser paints the source layers only. Geometry,
depth testing and lighting are evaluated here, never on the user's device.
"""
from io import BytesIO
from itertools import count
from math import cos, sin, pi
import sys

from jinja2 import Environment, FileSystemLoader
import numpy as np
from PIL import Image, ImageColor, ImageDraw
from playwright.sync_api import sync_playwright

from gallery import ROOT
from owl_fish_views import ART, sample
from plant_orbits import browser, smooth

FORMS = {
    'cat': ('ochre', 'sable'), 'dog': ('farmdog', 'spaniel'),
    'rabbit': ('cream', 'chestnut'), 'bird': ('cloverfan', 'tideplume'),
    'turtle': ('ambervault', 'jadestream'), 'bat': ('plum', 'copper'),
    'fish': ('marigold', 'moonveil'), 'dolphin': ('suncrest', 'duskwake'),
}
STEPS = 60
S = 2
W, H = 120*S, 140*S
LAYERS = {
    'front': '.swim-front',
    'left': '.av-ear-l,.rabbit-ear-root-l',
    'right': '.av-ear-r,.rabbit-ear-root-r',
    'head': '.av-head,.vesper-anatomy',
    'tail': '.av-tail,.bird-tail,.turtle-tail,.farmdog-tail',
    'wing': '.av-wing-l,.av-wing-r,.bird-wing,.vesper-wings',
    'leg0': '.hind-near', 'leg1': '.hind-far',
    'leg2': '.fore-near', 'leg3': '.fore-far',
}


def sources(page, kind):
    ids = count()
    env = Environment(loader=FileSystemLoader(ROOT/'templates'), autoescape=True)
    env.globals.update(avatar_uid=lambda: 'spin-'+str(next(ids)), avatar_family=lambda k: 'animal',
                       avatar_is_swimmer=lambda k: k in ('fish','dolphin'), avatar_month=lambda: 0,
                       avatar_outfit=lambda: 'default', avatar_thresholds=lambda k: range(7))
    m = env.get_template('_avatars.html').module
    for n in range(8):
        stage = min(n+1, 7)
        form = FORMS[kind][n-6] if stage == 7 else ''
        svg = m.avatar_svg(kind, stage, preferences=dict(mode='none', items=[], coat=form))
        page.set_content(f'<base href="http://localhost/">{m.avatar_defs()}'
                         '<style>body{margin:0} #tiles{display:flex;width:max-content}'
                         '#tiles>svg{width:240px;height:280px;overflow:hidden}'
                         '.av-water,.av-rest-shadow,.av-ground-shadow,.av-regalia{display:none}'
                         '*{animation:none!important;transition:none!important}</style>'
                         f'<div id="tiles">{svg}</div>')
        parts = page.evaluate("""layers => {
            const tiles=document.querySelector('#tiles'), base=tiles.firstElementChild;
            const names=new Set(['body']);
            for(const [name,selector] of Object.entries(layers)){
                for(const node of base.querySelectorAll(selector)){
                    node.dataset.layer=name;
                    names.add(name);
                }
            }
            for(const name of names){
                const tile=base.cloneNode(true);
                for (const node of tile.querySelectorAll('path,ellipse,circle,rect,image,use,line,polygon')){
                    if (node.closest('defs')) continue;
                    if((node.closest('[data-layer]')?.dataset.layer||'body')!==name)
                        node.style.display='none';
                }
                if (name==='front') tile.querySelector('.swim-front').style.opacity='1';
                tiles.appendChild(tile);
            }
            return ['rest', ...names];
        }""", LAYERS)
        page.wait_for_load_state('load')
        pixels = Image.open(BytesIO(page.locator('#tiles').screenshot(omit_background=True))).convert('RGBA')
        layers = {}
        for i, key in enumerate(parts):
            layer = pixels.crop((i*W, 0, (i+1)*W, H))
            if layer.getbbox():
                layers[key] = layer
        yield stage, form, layers


def region(image, box):
    out = Image.new('RGBA', image.size)
    xy = tuple(int(v*S) for v in box)
    out.paste(image.crop(xy), xy[:2])
    return out


def rgb(value):
    return np.array(ImageColor.getrgb('#'+value), dtype='float32')


def cut(image, points):
    mask = Image.new('L',image.size)
    ImageDraw.Draw(mask).polygon([(int(x*S),int(y*S)) for x,y in points], fill=255)
    return Image.composite(image,Image.new('RGBA',image.size),mask)


def blur_line(row, radius=4):
    kernel = np.hanning(2*radius+1)
    return np.convolve(np.pad(row, radius, mode='edge'), kernel/kernel.sum(), mode='valid')


class Surface:
    """Stack of elliptical cross sections fitted to a painted anatomical part."""

    def __init__(self, image, depth=1., z=0., anchor=None, paint=None, pattern=''):
        self.tex = np.asarray(image.convert('RGBa'), dtype='float32')
        l, top, r, bottom = image.getbbox()
        rows = self.tex[top:bottom, :, 3] > 48
        valid = np.flatnonzero(rows.any(axis=1))
        def contour(a):
            return blur_line(np.interp(np.arange(len(rows)), valid, a[valid]), 8)[:,None]
        left = contour(rows.argmax(1))
        right = contour(W-1-rows[:,::-1].argmax(1))
        self.mid = (left+right)*.5
        self.radius = np.maximum((right-left+1)*.5, 1.)
        self.t = np.linspace(0, 1, bottom-top)[:,None]
        self.anchor = (l+r)/2 if anchor is None else anchor*S
        self.depth, self.z = depth, z*S
        self.paint, self.pattern = paint, pattern
        self.top = top
        self.y, self.x = np.mgrid[top:bottom, :W].astype('float32')

    def coat(self, angle, normal, u):
        # Colour sampled from the same coat, with markings in object space.
        t = self.t
        if isinstance(self.paint, str):
            color = rgb(self.paint)
        else:
            x, y, w, h = self.paint
            # Stagger the rows of guard hairs away from the spine.
            a = x+w*(.5+.48*np.sin(2*angle+.6*t))
            b = y+h*(.5-.48*np.cos(t*4.2+.4*np.cos(4*angle)))
            color = self.tex[(b*S).astype(int), (a*S).astype(int), :3]
            color = .45*color+.55*np.mean(color,axis=(0,1))
        value = 1.03-.18*(1-normal)-.09*u-.12*t
        if 'stripe' in self.pattern:
            band = np.cos((t+.065*np.cos(3*angle))*pi*10)
            value -= .26*smooth((band-.3)/.45)*smooth((abs(np.sin(angle))-.05)*2)
        if 'feather' in self.pattern:
            wave = np.cos(27*t+1.6*np.cos(10*angle))
            value += .09*wave+.055*np.sin(36*angle+11*t)+.05*np.cos(61*angle-22*t)
            value -= .12*abs(u)**2
        if 'fur' in self.pattern:
            flow = angle + .07*np.sin(9*t+np.cos(angle*4)) + .13*t
            value += .078*np.cos(86*flow+4*np.sin(17*t))+.05*np.cos(143*flow-29*t)
            value += .065*np.sin(34*flow+22*t)+.086*np.cos(12*flow-6*t)
            value -= .16*abs(u)**3
            if 'fold' in self.pattern:
                # Longer, darker locks down the sides of the spaniel's ears.
                edge = abs(np.sin(angle))
                value -= smooth((edge-.48)*5)*(.17+.13*np.cos(37*flow))
                value += .13*np.cos(7*angle+2*np.sin(7*t))
        return color * value[...,None]

    def render(self, yaw, shift=0., lift=0., bend=0.):
        c, s = cos(yaw), sin(yaw)
        # Orthographic ray through the rotated ellipse. The centre of each
        # section follows its own arc around the body's vertical axis.
        span = np.hypot(c, self.depth*s)
        axis = W/2 + (self.mid-W/2)*c + self.z*s + S*shift
        axis += S*bend*s*np.exp(-((self.t-.67)/.17)**2)
        u = (self.x-axis)/(self.radius*span)
        normal = np.sqrt(np.maximum(0, 1-u*u))
        angle = np.arcsin(np.clip(u,-1,1))-np.arctan2(self.depth*s,c)
        side, face = np.sin(angle), np.cos(angle)
        inside = abs(u)<=1
        # Use the circular silhouette independently of which side has paint.
        v = u*(1 if c>=0 else -1)
        tex = sample(self.tex, self.mid+self.radius*v, self.y, inside)
        rgba = np.asarray(tex).copy()
        if self.paint is not None:
            # A muzzle projects past the cheek. Its near eye remains in view
            # while the far eye disappears past the outline.
            if bend:
                angle = np.arctan2(side,face)
                face = np.cos(angle*(1-.25*s*s))
                side = np.sin(angle*(1-.25*s*s))
            front = np.asarray(sample(self.tex, self.mid+self.radius*side, self.y, inside))
            weight = smooth((face-.1)/.31)*front[:,:,3]/255
            shaded = self.coat(angle,normal,u)
            lit = front[:,:,:3]*(1-.15*(1-normal)-.08*u)[...,None]
            shaded += weight[...,None]*(lit-shaded)
            # Keep the illustrated outline on young companions.
            if isinstance(self.paint,str) and "fur" not in self.pattern:
                shaded *= (.57+.43*smooth((1-abs(u))*self.radius*.4))[...,None]
            if bend:
                base = np.clip((1-abs(u))*self.radius,0,1)
                edge = np.minimum(self.t,1-self.t)
                # Close the crown and chin, retaining a rounded silhouette.
                rgba[:,:,3] = (base*255*smooth(edge*49)).astype('uint8')
            rgba[:,:,:3] = np.clip(shaded,0,255)
        else:
            light = .97+.12*normal-.13*u-.12*max(0,-c)
            rgba[:,:,:3] = np.clip(rgba[:,:,:3]*light[...,None],0,255)
        return Image.fromarray(rgba), (0,self.top+round(S*lift))

    def distance(self, yaw):
        return self.z*cos(yaw)-(self.anchor-W/2)*sin(yaw)


class Model:
    def __init__(self, kind, stage, form, layers):
        self.kind, self.stage, self.form = kind, stage, form
        self.art = layers
        self.rest = layers['rest']
        self.parts = {}
        self.side = kind in ('fish','dolphin') or (kind=='turtle' and stage<7)
        if kind in ('cat','rabbit','dog') and not (kind=='dog' and form):
            self.seated()
        elif kind=='dog':
            self.hound()
        elif kind in ('bird','bat'):
            self.flight()
        elif kind=='turtle':
            self.turtle()
        else:
            self.swimmer()

    def add(self, part, *args, image=None, **kwargs):
        self.parts[part] = Surface(image if image is not None else self.art[part], *args, **kwargs)

    def seated(self):
        a, kind = self.art, self.kind
        color = dict(cat='e4a362',dog='bc8853',rabbit='e9dacc')[kind]
        head = body = color
        pattern = 'stripe' if kind=='cat' else ''
        if kind=='cat' and self.stage==6:
            # The free-standing sparkle next to the ear is not part of the chest.
            a['body'] = region(a['body'],(22,76,95,135))
        if kind=='cat' and self.form:
            grey = self.form=='sable'
            im = self.rest
            top = 30 if grey else 40
            a['left'] = cut(im,[(35,15),(46,15),(59,top+5),(40,top+10)])
            a['right'] = cut(im,[(85,15),(74,15),(61,top+5),(80,top+10)])
            a['head'] = cut(im,[(51,top),(69,top),(89,top+15),(89,59),
                                (70,71),(51,71),(30,59),(30,top+15)])
            a['body'] = cut(im,[(48,57),(72,57),(83,85),(83,111),(76,126),
                                (40,126),(25,99),(30,81)])
            a['tail'] = cut(im,[(68,126),(75,109),(81,80),(110,75),(115,130)])
            head = '76635b' if grey else 'b9612c'
            body = '76625c' if grey else 'bb642e'
            pattern += ' fur'
        elif self.form:
            head = (45,51,19,6)
            body = (40,92,9,18)
            pattern = 'fur'
            # The cotton tail emerges from behind the haunches.
            a['body'] = region(a['body'],(26,68,84,128))
            tail = Image.new('RGBA',(W,H))
            ImageDraw.Draw(tail).ellipse((139,191,181,232), fill='#fff3d4', outline='#cba681',width=2)
            a['tail'] = tail
        self.add('body',1.07,-2,60,body,pattern)
        self.add('head',.93,2,60,head,pattern)
        if not self.form and kind in ('cat','rabbit'):
            # Keep whiskers out of the fitted cheek radius.
            h = self.parts['head']
            h.radius = np.minimum(h.radius,np.percentile(h.radius,62)*1.05)
        for ear in ('left','right'):
            self.add(ear,.63,0,paint=color if not self.form else None)
        if self.form and kind=='rabbit':
            self.add('tail',1.,-24,paint='fff3db',pattern='fur')
        else:
            self.add('tail',.96,-17 if kind!='rabbit' else -17)

    def hound(self):
        spaniel = self.form=='spaniel'
        self.add('body',.55)
        face = self.art['head']
        x, y, w, h = (46,20,68,61) if spaniel else (68,18,47,60)
        # The central view in the dog's existing nine-pose head atlas.
        path = ART/'dog'/('spaniel' if spaniel else '')/'turn.webp'
        atlas = Image.open(path)
        portrait = atlas.crop((0,0,atlas.width//9,atlas.height))
        face = Image.new('RGBA',(W,H))
        face.paste(portrait.resize((w*S,h*S)),(x*S,y*S))
        self.add('head',.84,0,paint='a85321' if spaniel else 'bc6322',
                 pattern='fur fold',image=face)
        self.add('tail',.8)
        # Register each paw at its own hip and depth in the stance.
        for i in range(4):
            self.add('leg'+str(i),1., 9 if i%2==0 else -9)

    def flight(self):
        a = self.art
        bat = self.kind=='bat'
        color = {
            'plum':'56394f','copper':'824229','cloverfan':'76a87d',
            'tideplume':'4187ad',
        }.get(self.form, '655987' if bat else '62b9b3')
        pattern = 'fur' if bat else 'feather'
        if bat and self.form:
            im = a['head']
            a['left'] = cut(im,[(29,20),(40,20),(55,44),(35,57)])
            a['right'] = cut(im,[(91,20),(80,20),(65,44),(85,57)])
            a['body'] = cut(im,[(44,67),(76,67),(92,87),(90,127),(28,127),(30,87)])
            a['head'] = cut(im,[(52,39),(68,39),(89,58),(85,74),(60,88),(35,74),(31,58)])
        if bat:
            for ear in ('left','right'):
                self.add(ear,.65,-3)
        else:
            self.add('tail',.8,-24)
            # The paired crest tips turn on their own roots.
            if self.form:
                y = 33 if self.form=='tideplume' else 41
                for ear,x in [('left',0),('right',60)]:
                    self.add(ear,.55,0,image=region(a['head'],(x,0,x+60,y+3)))
                a['head'] = region(a['head'],(15,y,105,96))
        self.add('head',.94,4,60,color,pattern)
        self.add('body',1.,0,60,color,pattern)
        for sign, side in [(-1,'wingL'),(1,'wingR')]:
            x = 0 if sign<0 else 60
            self.add(side,.46,-5,image=region(a['wing'],(x,0,x+60,140)))

    def turtle(self):
        if self.form:
            # The original turtle field study already has front-to-side
            # views and a shell-only column. Turn the shell away over its
            # rear legs, with the neck passing behind the rim.
            name = 'amber' if self.form=='ambervault' else 'jade'
            self.study = Image.open(ROOT/'docs/design/turtle-field-study'/f'{name}-poses.webp')
        else:
            self.add('body',.84)
            self.add('tail',.67)
            head = self.art['head']
            self.add('head',.97)
            # Mirror the near eye about the snout at the frontal pose.
            face = head.copy()
            l,t,r,b = head.getbbox()
            right = head.crop((int((l+r)/2),t,r,b))
            face.paste(right.transpose(Image.Transpose.FLIP_LEFT_RIGHT),(l,t))
            self.front = Surface(face,.97)

    def shell(self, yaw):
        x, z = sin(yaw), cos(yaw)
        row = round(16*np.arccos(min(1,abs(x)))/(pi/2))
        def pose(col):
            cell = self.study.crop((col*336,row*182,(col+1)*336,(row+1)*182))
            return cell.resize((W,65*S), Image.Resampling.LANCZOS)
        view = pose(0)
        if z < 0:
            shell = pose(8)
            # The retracted pose sits on the ground. Raise its rim to
            # standing height, preserving the far feet below the carapace.
            combined = Image.new('RGBA', view.size)
            combined.alpha_composite(region(view,(0,44,120,65)))
            combined.alpha_composite(shell,(0,-23))
            if z>-.52:
                # Only the snout remains visible past the far rim.
                head = region(view,(77,12,120,44))
                combined = Image.new('RGBA',view.size)
                combined.paste(head,(round(65*z),round(-16*z)))
                combined.alpha_composite(region(view,(0,44,120,65)))
                combined.alpha_composite(shell,(0,-23))
            # A tapered tail sits in the gap between the rear feet.
            px = int(S*(60+24*x))
            tip = int(105+14*abs(z))
            ImageDraw.Draw(combined).polygon([(px-9,91),(px+10,91),(px+int(26*x),tip)],
                                            fill='#94832e' if self.form=='ambervault' else '#657a37')
            view = combined
        if x<0:
            view = view.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        scene = Image.new('RGBA',(W,H))
        scene.alpha_composite(view,(0,56*S))
        return scene

    def swimmer(self):
        self.dolphin = self.kind=='dolphin'
        self.scale = 1 if self.form else ((.64+.07*(self.stage-1)) if self.dolphin
                                         else .65+.066*(self.stage-1))
        # Body centre, length, depth, waterline, height and tail joint.
        self.shape = {
            'suncrest': (68,33,15,89,17,38),
            'duskwake': (70,34,13,89,16,36),
            'marigold': (72,26,20,95,19,50),
            'moonveil': (83,27,15,93,16,57),
        }.get(self.form, (65,29,16,91,18,40) if self.dolphin else (64,25,15,92,16,41))
        self.tex = np.asarray(self.rest.convert('RGBa'),dtype='float32')
        if self.form:
            src = 'turn.webp' if self.dolphin else 'rest-turn.webp'
            self.atlas = Image.open(ART/self.kind/self.form/src)

    def approach(self, phase):
        # The near half of each adult swim uses the actual reversal frames.
        if self.dolphin:
            frame = round(36*phase)
            w, h = self.atlas.width//6, self.atlas.height//7
            x,y = frame%6*w,frame//6*h
            width,cy = (105,88.3) if self.form=='duskwake' else (96,86.85)
            dw,dh = width*420/376,width*260/376
            left,top = 60-dw/2,cy-dh/2
        else:
            w,h = self.atlas.width//25,self.atlas.height
            x,y = round(24*phase)*w,0
            left,top,dw,dh = ((2,59,111,65.45) if self.form=='moonveil'
                              else (10,53,90,73.62))
        box = self.atlas.crop((x,y,x+w,y+h))
        view = Image.new('RGBA',(W,H))
        view.paste(box.resize((round(dw*S),round(dh*S)),Image.Resampling.LANCZOS),
                   (round(left*S),round(top*S)))
        return view

    def swim(self, yaw):
        c, s = abs(cos(yaw)),sin(yaw)
        if s<0 and self.form:
            return self.approach(np.arccos(c)*2/pi)
        k = self.scale
        y,x = np.mgrid[:H,:W].astype('float32')/S
        x,y = (x-60)/k+60,(y-92)/k+92
        center,length,depth,cy,height,joint = self.shape
        def paint(u, v, visible):
            return sample(self.tex,S*(60+(u-60)*k),S*(92+(v-92)*k),visible)
        # A turning fusiform body. Its cross section narrows at the dorsal
        # ridge and belly. The tail hinges independently about the peduncle.
        d = (y-cy)/height
        radius = np.maximum(2.6,depth*np.sqrt(np.maximum(0,1-d*d)))
        half = length*np.sqrt(np.maximum(.08,1-d*d))
        span = np.hypot(half*c,radius*s)
        across = x-60-(center-60)*c
        u = across/np.maximum(.1,span)
        normal = np.sqrt(np.maximum(0,1-u*u))
        phi = np.arctan2(radius*s,half*c)
        source = center + half*(u*np.cos(phi)-normal*np.sin(phi))
        source = np.where(u<-1,center-half+(across+span)/max(.14,c),source)
        source = np.where(u>1,center+half+(across-span)/max(.14,c),source)
        # The body extends beyond the painted edges when seen tail-on.
        # Roll the scales up to the silhouette and add the opposing fin.
        # Keep the distant dorsal ridge broad enough to shade. The near
        # flank occludes the eye and the beak when the nose points away.
        if s<0:
            # Keep the outlined juvenile mouth on the cheek up to the
            # point where the second eye appears.
            source = center+across/np.hypot(c,.66*s)
        base = paint(source,y,(source>=joint-6)&(source<=center+length+17))
        layer = np.asarray(base).copy()
        if s>0:
            shell = paint(center-4+depth*.4*u,cy+.69*height*d,abs(u)<1)
            skin = np.array(shell)
            light = np.clip(.79+.29*normal-.11*u-.07*d,.45,1.18)
            skin[:,:,:3] = np.clip(skin[:,:,:3]*light[...,None],0,255)
            weight = (smooth((s-.5)/.42)*smooth((1.1-np.abs(u))*8)
                      * smooth((1.1-abs(d))*9))[...,None]
            layer[:,:,3] = layer[:,:,3]*(1-smooth((s-.7)/.23)*smooth((u-.94)*12))
            layer = layer*(1-weight)+skin*weight
            layer[:,:,3] = np.maximum(layer[:,:,3],skin[:,:,3]*weight[:,:,0])
            layer[:,:,3] = layer[:,:,3]*(1-smooth((s-.88)/.1)*smooth((abs(d)-1)/.25))
        body = Image.fromarray(layer.astype('uint8'))
        root = 60+(joint-60)*c
        drift = 2*sin(2*yaw)
        tail_u = joint+(x-root-drift)/np.hypot(c,.28*s)
        tail = paint(tail_u,y,tail_u<=joint+5)
        if s>0:
            # Both dolphin flukes become visible as the tail sweeps toward
            # the camera. The fish's vertical fan keeps its folded edge.
            if self.dolphin and s>.52:
                reach = (x-root)*s
                section = np.minimum(1,abs(reach)/22)
                v = cy+5*section+7*np.sin(section*2.3)
                margin = 6*(1-section**2)
                flukes = paint(50+abs(reach)*.63,cy+(y-v)*.75,
                               (abs(y-v)<margin)&(section<1)&(abs(x-root)<22*s))
                flukes.putalpha(flukes.getchannel('A').point(lambda a:a*float(smooth((s-.52)/.39))))
                tail.alpha_composite(flukes)
            body.alpha_composite(tail)
        else:
            tail.alpha_composite(body)
            body = tail
            if -s>.78:
                # Bring the snout round in front of the receding body,
                # retaining opaque eyes while the profile disappears.
                blend = float(smooth((-s-.78)/.21))
                front = self.art['front'].copy()
                # The advancing forehead hides the near eye. The tail
                # withdraws behind the pair of spreading fins.
                span = .74+.26*blend
                width = round(W*span)
                front = front.resize((width,H),Image.Resampling.LANCZOS)
                visible = (1-smooth((blend+.60*u)/.38))*(1-smooth((blend-.65)/.35))
                visible *= smooth((y-cy+height)/4)
                body.putalpha(Image.fromarray((np.asarray(body.getchannel('A'))*visible).astype('uint8')))
                body.alpha_composite(front,(round((W-width)/2+15*S*k*c),0))
        return body

    def pose(self, i):
        yaw = i*2*pi/STEPS
        c, s = cos(yaw), sin(yaw)
        scene = Image.new('RGBA',(W,H))
        if not self.side or self.kind=='turtle':
            radius = min(33, (self.rest.getbbox()[2]-self.rest.getbbox()[0])/S*.4)
            y = self.rest.getbbox()[3]-2
            ImageDraw.Draw(scene).ellipse((W/2-radius*S,y-8,W/2+radius*S,y+6),fill=(29,39,53,27))
        if self.kind=='turtle' and self.form:
            scene.alpha_composite(self.shell(yaw))
        if self.kind in ('fish','dolphin'):
            scene = self.swim(yaw)
            if c<0:
                scene = scene.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        layers = []
        for name, part in self.parts.items():
            z = part.distance(yaw)
            turn = yaw
            dx = dy = bend = 0.
            if name=='head':
                turn += .11*s
                bend = 3
                z += 24
                if self.kind=='bird':
                    # Keep the bill visible in profile, in front of the cheek.
                    bend = 5
            if self.kind=='turtle':
                if name=='head':
                    if s>.68:
                        continue
                    if s<-.82:
                        part = self.front
                    bend = 0
                    dy = 5*s*s
                    z = -s*30
                elif name=='tail':
                    dx = 0
                    dy = 5*s
                    z = 30*s
            if name in ('left','right'):
                turn += .11*s
                z -= 11
                dx = (4 if name=='left' else -4)*s
                if self.kind=='dog':
                    z += 16
                    dx -= 9*s
            if self.kind=='dog' and self.form and name=='head':
                turn = yaw+pi/2-1.19*c
                dx = (part.anchor-W/2)*(c-cos(turn))/S
                z = part.distance(yaw)+8
            if name.startswith('leg'):
                dy = -3*sin(2*yaw)**2 if int(name[-1])%2==int(i//15)%2 else 0
            if name.startswith('wing'):
                # Fold the leading edge toward the tail as the shoulder
                # turns. A near wing covers the flank. The far wing recedes.
                side = -1 if name=='wingL' else 1
                fold = (12 if self.form else 2)*s*s
                dx = -fold*s
                dy = side*3*sin(2*yaw)
                if self.kind=='bird' and not self.form:
                    dx += 7*s
                    dy -= 4*s*s
                z = -side*20*s-10*c
            if name=='tail' and self.kind!='turtle':
                dx = 2*sin(2*yaw)
                if self.kind=='bird':
                    dx += (10 if self.form else 14)*s+9*c
                if self.kind in ('cat','rabbit','dog') and not (self.kind=='dog' and self.form):
                    dx -= (10 if self.kind=='rabbit' else 6)*c
                    z -= 4
                    if not self.form:
                        dx += 7*s
                        dy = 2*sin(2*yaw)
            layers.append((z, name, part.render(turn, dx, dy, bend)))
        for _,_,(layer,xy) in sorted(layers):
            scene.alpha_composite(layer,xy)
        if self.kind=='bird' and abs(s)>.6 and c>-.4:
            # The small bill projects beyond the cheek at profile.
            radius = (29 if self.form=='tideplume' else 33) if self.form else 23
            height = (68 if self.form=='tideplume' else 74) if self.form else 80
            size = 1 if self.form else .64+.072*(self.stage-1)
            peak = S*size*min(1,(abs(s)-.6)/.3,(c+.4)/.3)
            x = S*(60+(radius+5)*s*size)
            y = S*(98+(height-98)*size)
            side = 1 if s>0 else -1
            pen = ImageDraw.Draw(scene)
            pen.polygon([(x-side*4*peak,y-3*peak),(x+side*6*peak,y),
                         (x-side*3*peak,y+4*peak)],fill='#e99939',outline='#a96220')
            pen.line([(x-side*3*peak,y-2*peak),(x+side*4*peak,y)],fill='#ffce64',width=2)
        # The original front painting closes the seam at rest.
        if c>.93:
            scene = Image.blend(scene,self.rest,float(smooth((c-.93)/.07)))
        return scene.resize((168,196),Image.Resampling.LANCZOS)


def bake(kind, stage, form, art):
    model = Model(kind, stage, form, art)
    atlas = Image.new('RGBA',(168*(STEPS+1),196))
    for i in range(STEPS):
        atlas.paste(model.pose(i),(i*168,0))
    atlas.paste(atlas.crop((0,0,168,196)), (STEPS*168,0))
    atlas.save(ART/'orbits'/f'{kind}-{form or stage}.webp',quality=88,method=4)


if __name__ == '__main__':
    (ART/'orbits').mkdir(exist_ok=True)
    with sync_playwright() as pw:
        page = browser(pw)
        for species in sys.argv[1:] or FORMS:
            for age, coat, layers in sources(page,species):
                print(species, coat or age, flush=True)
                bake(species, age, coat, layers)
