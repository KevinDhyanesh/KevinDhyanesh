"""Draws every picture on the profile page and writes README.md.

    pip install pillow numpy fonttools brotli uharfbuzz
    (in the portfolio folder) npm ci
    python tools/build.py ../portfolio

Text is stored as outlines and artwork is embedded, so each SVG stands alone:
GitHub does not let a README picture load anything else.
"""
import base64, io, math, random, re, sys
from pathlib import Path
import numpy as np
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT.parent / 'portfolio').resolve()
OUT = ROOT / 'assets'
GH = 'https://github.com/KevinDhyanesh'
SITE = 'https://kevindhyanesh.vercel.app'
LINKEDIN = 'https://www.linkedin.com/in/kevin-dhyanesh-vr-3480a7357'

INK, RED, YELLOW, BLUE = '#17110d', '#b3231f', '#dcae33', '#1d4180'
STOCK, GOLD, PALE = '#fff3d6', '#ffd27a', '#e9d3ab'

# ---------------------------------------------------------------- content
PROJECTS = [
    dict(id='stacksense', name='StackSense 3D', repo='stacksense-3d', live='https://stacksense-3d.vercel.app',
         what='Turns a dispatch bill into a 3D loading plan for a truck, then guides the loader one box at a time.',
         proof='When a box goes missing, 0.06 boxes change place on average. Planning again from scratch moves 5.78.',
         tools='React, TypeScript, React Three Fiber, Express, Gemini'),
    dict(id='livecase', name='LiveCase', repo='LiveCase', live='https://livecase-five.vercel.app',
         what='An AI interviewer for consulting cases. Ask the right question and the data unlocks as an exhibit.',
         proof='10 cases built on Indian companies’ own filings, with 232 automated tests.',
         tools='Next.js, TypeScript, Supabase, Gemini'),
    dict(id='tsfmgrid', name='tsfmgrid', face='d', repo='tsfmgrid', live=None,
         what='Predicts next-day electricity demand for 15 U.S. grid regions by correcting the operators’ own forecasts.',
         proof='Average error fell from 2.88% to 2.29% on 2025 data, and improved in 13 of 15 regions.',
         tools='Python, Chronos-Bolt, LightGBM'),
    dict(id='entryatlas', name='EntryAtlas', repo='Entryatlas', live=None,
         what='A campus entrance guide for visitors who need to know about ramps, doors and steps before setting out.',
         proof='Every detail is marked verified, reported or unknown. It’s a prototype, on a fictional campus.',
         tools='React, TypeScript, Vite, Supabase'),
    dict(id='dripcheck', name='DripCheck', repo='DripCheck', live='https://dripcheck-kappa.vercel.app',
         what='Compares your measurements with a brand’s size chart and picks your closest size, with the reasons.',
         proof='Reads a photo of the size chart inside your own browser. No account, and nothing uploaded.',
         tools='JavaScript, Node.js, PaddleOCR'),
    dict(id='prove', name='Prove Me Wrong', repo='prove-me-wrong', live=None,
         what='Enter a feature idea and get the strongest case against building it, using only real user quotes.',
         proof='Code checks every quote word for word against its source, or removes it.',
         tools='TypeScript, Python, Claude'),
]
SKILLS = [
    ('Machine learning', 'scikit-learn, pandas, NumPy, LightGBM, Chronos-Bolt'),
    ('Data', 'Jupyter, Tableau, Power BI, Plotly'),
    ('Web', 'React, Next.js, Three.js, Express, Flask, Streamlit'),
    ('Languages', 'Python, TypeScript, JavaScript, Java, C, C++, SQL, PHP'),
    ('Databases', 'MySQL, PostgreSQL, Supabase'),
]

# ---------------------------------------------------------------- type
class Font:
    def __init__(self, path, space=0):
        self.space = space; t = TTFont(path); t.flavor = None
        b = io.BytesIO(); t.save(b)
        self.t, self.gs, self.order = t, t.getGlyphSet(), t.getGlyphOrder()
        self.hb = hb.Font(hb.Face(b.getvalue())); self.upm = t['head'].unitsPerEm
    def shape(self, s):
        buf = hb.Buffer(); buf.add_str(s); buf.guess_segment_properties(); hb.shape(self.hb, buf)
        return [(self.order[i.codepoint], p.x_advance + (self.space if s[i.cluster] == ' ' else 0), p.x_offset) for i, p in zip(buf.glyph_infos, buf.glyph_positions)]
    def width(self, s, size): return sum(a for _, a, _ in self.shape(s)) * size / self.upm
    def path(self, g):
        p = SVGPathPen(self.gs, ntos=lambda v: str(round(v))); self.gs[g].draw(p); return p.getCommands()

G = SRC / 'node_modules/@fontsource/grenze/files'
FONTS = {'t': Font(SRC / 'src/fonts/enchanted.woff2', 130), 'd': Font(SRC / 'src/fonts/cloister.woff2'),
         'b': Font(G / 'grenze-latin-400-normal.woff2'), 's': Font(G / 'grenze-latin-600-normal.woff2')}

def wrap(s, size, f, w):
    lines, cur = [], ''
    for word in s.split():
        if cur and FONTS[f].width(cur + ' ' + word, size) > w: lines.append(cur); cur = word
        else: cur = (cur + ' ' + word).strip()
    return lines + [cur]

# ---------------------------------------------------------------- pictures
def uri(im, q=62, fmt='WEBP'):
    b = io.BytesIO(); im.save(b, fmt, quality=q, method=6); return f'data:image/webp;base64,{base64.b64encode(b.getvalue()).decode()}'

def art(name, w, q=66):
    im = Image.open(SRC / f'src/art/{name}.webp'); im = im.convert('RGBA' if im.mode == 'RGBA' else 'RGB')
    return uri(im.resize((w, round(im.height * w / im.width)), Image.LANCZOS), q)

WOOD = Image.open(SRC / 'src/art/wood.webp').convert('RGB')
SEAMS = [(278, 526), (526, 770), (770, 1050), (1050, 1302)]
rng = random.Random(7)

def table(w, h, lights=(), planks=None):
    """A stretch of table whose top and bottom fall exactly on a gap between planks, so pictures stack without a visible join."""
    n = planks or max(1, round(h / 165)); im = Image.new('RGB', (w, h)); last = None
    for i in range(n):
        y0, y1 = round(i * h / n), round((i + 1) * h / n)
        k = rng.choice([s for s in SEAMS if s != last]); last = k
        cw = round(w * 1.45); x = rng.randint(0, 3000 - cw)
        p = WOOD.crop((x, k[0], x + cw, k[1])).resize((w, y1 - y0), Image.LANCZOS)
        if rng.random() < .5: p = p.transpose(Image.FLIP_LEFT_RIGHT)
        im.paste(p, (0, y0))
    a = np.asarray(im).astype(float)
    yy, xx = np.mgrid[0:h, 0:w]
    side = 1 - .35 * np.abs(xx / w - .5) ** 2 * 4
    lum = np.full((h, w), .36)
    ease = np.clip(np.minimum(yy, h - yy) / (h * .22), 0, 1); ease = ease * ease * (3 - 2 * ease)
    for cx, cy, r, k in lights:
        lum += k * np.exp(-(((xx - cx) ** 2 + ((yy - cy) * 1.15) ** 2) / (r * r))) * ease
    lum = np.clip(lum, .2, 1.4) * side
    a *= lum[..., None] * np.array([1.06, .93, .8])
    return Image.fromarray(np.clip(a, 0, 255).astype('uint8'))

# ---------------------------------------------------------------- an SVG being written
# README.md asks for picture.svg#still when the visitor prefers less motion; the media query covers opening the file by itself
MOTION = 'svg:target *{animation:none!important}@media (prefers-reduced-motion:reduce){*{animation:none!important}}'
class Doc:
    def __init__(s, w, h, title, corners=''):
        s.w, s.h, s.title, s.corners = w, h, title, corners
        s.g, s.body, s.css, s.defs, s.n = {}, [], {}, [], 0
    def add(s, *x): s.body += x
    def style(s, k, v): s.css[k] = v
    def text(s, x, y, t, size, f='b', fill=STOCK, a='start', extra=''):
        F = FONTS[f]; w = F.width(t, size); x -= {'start': 0, 'middle': w / 2, 'end': w}[a]
        k, pen, o = size / F.upm, 0, []
        for g, adv, dx in F.shape(t):
            i = s.g.setdefault((f, g), f'{f}{len(s.g)}')
            if F.path(g): o.append(f'<use href="#{i}" x="{round(pen + dx)}"/>')
            pen += adv
        return f'<g transform="translate({x:.1f} {y:.1f}) scale({k:.5f} {-k:.5f})" fill="{fill}"{extra}>{"".join(o)}</g>'
    def para(s, x, y, t, size, w, lead=1.22, **k):
        L = wrap(t, size, k.get('f', 'b'), w)
        return ''.join(s.text(x, y + i * size * lead, l, size, **k) for i, l in enumerate(L)), y + len(L) * size * lead
    def carved(s, x, y, t, size, a='start', f='t'):
        """Cut into the wood: a lit lower lip, then the dark hollow."""
        d = max(1.4, size / 58)
        return s.text(x + d, y + d * 1.1, t, size, f, '#e8a865', a, ' opacity=".8"') + s.text(x, y, t, size, f, '#120602', a)
    def save(s, name):
        gl = ''.join(f'<path id="{i}" d="{FONTS[f].path(g)}"/>' for (f, g), i in s.g.items())
        clip = ''
        if s.corners:
            r, w, h = 20, s.w, s.h
            clip = f'<clipPath id="edge"><path d="' + (f'M0 {r}Q0 0 {r} 0H{w-r}Q{w} 0 {w} {r}V{h}H0Z' if s.corners == 'top' else f'M0 0H{w}V{h-r}Q{w} {h} {w-r} {h}H{r}Q0 {h} 0 {h-r}Z') + '"/></clipPath>'
        body = '\n'.join(s.body)
        out = (f'<svg id="still" xmlns="http://www.w3.org/2000/svg" width="{s.w}" height="{s.h}" viewBox="0 0 {s.w} {s.h}" preserveAspectRatio="none" role="img"><title>{s.title}</title>'
               f'<style>{"".join(s.css.values())}{MOTION}</style><defs>{gl}{clip}{"".join(s.defs)}</defs>'
               + (f'<g clip-path="url(#edge)">{body}</g>' if clip else body) + '</svg>\n')
        (OUT / name).write_text(out, encoding='utf-8')
        print(f'{name:28}{len(out)//1024:5} KB')

def wood(d, lights=(), planks=None, q=44, im=None):
    im = im or table(d.w, d.h, lights, planks)
    d.add(f'<image width="{d.w}" height="{d.h}" preserveAspectRatio="none" href="{uri(im, q)}"/>')

def glow(d, x, y, r, dur=5.5, o=.42):
    d.n += 1; i = f'gl{d.n}'
    d.defs.append(f'<radialGradient id="{i}"><stop offset="0" stop-color="#ffc062" stop-opacity="{o}"/><stop offset=".45" stop-color="#ff8f2a" stop-opacity="{o*.36:.2f}"/><stop offset="1" stop-color="#ff7a10" stop-opacity="0"/></radialGradient>')
    d.style('flick', '@keyframes flick{0%,100%{opacity:.8}18%{opacity:1}31%{opacity:.66}52%{opacity:.94}74%{opacity:.74}}')
    d.add(f'<circle cx="{x}" cy="{y}" r="{r}" fill="url(#{i})" style="animation:flick {dur}s ease-in-out infinite"/>')

def flies(d, n, box, seed=3):
    r = random.Random(seed); x0, y0, x1, y1 = box
    d.defs.append('<radialGradient id="fly"><stop offset="0" stop-color="#ffffd6"/><stop offset=".12" stop-color="#faf078"/><stop offset=".3" stop-color="#e2d63e" stop-opacity=".34"/><stop offset="1" stop-color="#b4c81e" stop-opacity="0"/></radialGradient>')
    d.style('blink', '@keyframes blink{0%,100%{opacity:.08}50%{opacity:1}}')
    for i in range(n):
        p = [(r.randint(-60, 60), r.randint(-45, 45)) for _ in range(3)]
        d.style(f'w{i}', f'@keyframes w{i}{{' + ''.join(f'{(j+1)*25}%{{transform:translate({a}px,{b}px)}}' for j, (a, b) in enumerate(p)) + '}')
        d.add(f'<g transform="translate({r.randint(x0,x1)} {r.randint(y0,y1)})"><g style="animation:w{i} {r.randint(14,24)}s ease-in-out infinite"><circle r="{r.randint(13,20)}" fill="url(#fly)" style="animation:blink {r.uniform(2.6,5):.1f}s ease-in-out -{r.uniform(0,4):.1f}s infinite"/></g></g>')

def shadow(d):
    if not any('id="sh"' in x for x in d.defs):
        d.defs.append('<filter id="sh" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="9"/></filter>')

def image(href, w, h, r=0):
    return f'<image x="{-w/2:.1f}" y="{-h/2:.1f}" width="{w}" height="{h:.1f}" preserveAspectRatio="none" href="{href}"' + (f' style="clip-path:inset(0 round {r}px)"' if r else '') + '/>'

def card(d, name, w, px):
    """One card centred on 0,0. The embedded picture has its corners cut by a clip."""
    h = w * 1132 / 720
    if not any(f'id="cc{w}"' in x for x in d.defs):
        d.defs.append(f'<clipPath id="cc{w}"><rect x="{-w/2}" y="{-h/2:.1f}" width="{w}" height="{h:.1f}" rx="{w*.05:.1f}"/></clipPath>')
    return f'<g clip-path="url(#cc{w})">{image(art(name, px), w, h)}</g>'

def drop(d, w, h, r, o=.6, dx=7, dy=12):
    shadow(d); return f'<rect x="{-w/2+dx:.1f}" y="{-h/2+dy:.1f}" width="{w}" height="{h:.1f}" rx="{r}" fill="#000" opacity="{o}" filter="url(#sh)"/>'

def flipping(d, name, w, px, delay):
    h = w * 1132 / 720
    d.style('flip', '@keyframes ff{0%,84%{transform:scaleX(1)}87.5%,97.5%{transform:scaleX(0)}100%{transform:scaleX(1)}}'
            '@keyframes fb{0%,87.5%{transform:scaleX(0)}91%,94%{transform:scaleX(1)}97.5%,100%{transform:scaleX(0)}}'
            '@keyframes lift{0%,82%{transform:none}90%,95%{transform:translateY(-14px) scale(1.035)}100%{transform:none}}'
            '.ff,.fb,.lift{animation:11s infinite}.ff{animation-name:ff;animation-timing-function:cubic-bezier(.45,0,.55,1)}.fb{animation-name:fb;transform:scaleX(0);animation-timing-function:cubic-bezier(.45,0,.55,1)}.lift{animation-name:lift;animation-timing-function:ease-in-out}')
    t = f' style="animation-delay:-{delay}s"'
    return (f'<g class="ff"{t}>{drop(d, w, h, w*.05)}</g><g class="fb"{t}>{drop(d, w, h, w*.05)}</g><g class="lift"{t}>'
            f'<g class="ff"{t}>{card(d, name, w, px)}</g><g class="fb"{t}>{card(d, "back", w, 300)}</g></g>')

def slip(d, x, y, label, size, rot=-1.5, icon=True):
    """The yellow label from the table, centred on x,y."""
    w = FONTS['d'].width(label, size) + size * 1.5; h = size * 1.62
    d.style('shine', '@keyframes shine{0%,70%{transform:translateX(-140%)}100%{transform:translateX(140%)}}')
    d.n += 1; i = f'sl{d.n}'
    if not any('id="gleam"' in q for q in d.defs):
        d.defs.append('<linearGradient id="gleam"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff6cf" stop-opacity=".75"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
    d.defs.append(f'<clipPath id="{i}"><rect x="{-w/2:.1f}" y="{-h/2:.1f}" width="{w:.1f}" height="{h:.1f}"/></clipPath>')
    d.add(f'<g transform="translate({x:.1f} {y}) rotate({rot})"><rect x="{-w/2+4:.1f}" y="{-h/2+6:.1f}" width="{w:.1f}" height="{h:.1f}" fill="#000" opacity=".5"/>'
          f'<rect x="{-w/2:.1f}" y="{-h/2:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{YELLOW}" stroke="{INK}" stroke-width="3"/>'
          f'<g clip-path="url(#{i})"><rect x="{-w/2:.1f}" y="{-h/2:.1f}" width="{w:.1f}" height="{h:.1f}" fill="url(#gleam)" style="transform:translateX(-140%);transform-box:fill-box;animation:shine 6s ease-in-out {-(x*7%60)/10:.1f}s infinite"/></g>'
          + d.text(0, size * .3, label, size, 'd', INK, 'middle') + '</g>')
    return w

# ---------------------------------------------------------------- the little drawings on paper, each in a 300 x 220 box
def cube(x, y, s, c, dark, light):
    a, b = s * .87, s * .5
    return (f'<g transform="translate({x} {y})" stroke="{INK}" stroke-width="2.4" stroke-linejoin="round"><path d="M0 0L{a} {-b}V{-b-s}L0 {-s}Z" fill="{dark}"/><path d="M0 0L{-a} {-b}V{-b-s}L0 {-s}Z" fill="{c}"/>'
            f'<path d="M0 {-s}L{a} {-b-s}L0 {-2*b-s}L{-a} {-b-s}Z" fill="{light}"/></g>')
R3, Y3, B3 = (RED, '#7f1613', '#d34a3c'), (YELLOW, '#a67d1c', '#f0cd6a'), (BLUE, '#122a57', '#4467a8')

def ill_stacksense(d):
    o = f'<g stroke="{INK}" stroke-width="3" stroke-linejoin="round"><path d="M32 168H214V178H32Z" fill="#8a5a2c"/><path d="M214 178V104H250L274 138V178Z" fill="{RED}"/><path d="M226 114H246L261 138H226Z" fill="#f3e3bd"/>' \
        f'<g fill="{INK}"><circle cx="72" cy="184" r="17"/><circle cx="240" cy="184" r="17"/></g><g fill="{YELLOW}"><circle cx="72" cy="184" r="6"/><circle cx="240" cy="184" r="6"/></g></g>'
    spots = [(70, 167, 40, B3), (140, 167, 40, Y3), (190, 167, 26, R3), (70, 127, 34, Y3), (140, 127, 34, R3), (105, 92, 25, B3)]
    d.style('fall', '@keyframes fall{0%{transform:translateY(-190px);opacity:0;animation-timing-function:cubic-bezier(.5,0,.9,.6)}2%{opacity:1}7%{transform:none;animation-timing-function:ease-out}8.6%{transform:translateY(-7px)}10%,90%{transform:none;opacity:1}94%,100%{transform:none;opacity:0}}')
    for i, (x, y, s, c) in enumerate(spots):
        o += f'<g style="animation:fall 11s {i*.55:.2f}s infinite backwards">{cube(x, y, s, *c)}</g>'
    return o

def ill_livecase(d):
    d.style('grow', '@keyframes grow{0%{transform:scaleY(0)}9%,92%{transform:scaleY(1)}98%,100%{transform:scaleY(0)}}@keyframes stamp{0%,20%{transform:scale(2.4);opacity:0}24%{transform:scale(.94);opacity:1}26%,92%{transform:none;opacity:1}97%,100%{transform:none;opacity:0}}')
    o = d.text(24, 38, 'Exhibit', 30, 'd', INK) + f'<path d="M24 50H276M30 188H270" stroke="{INK}" stroke-width="3" fill="none"/>'
    for i, (h, c) in enumerate([(52, BLUE), (78, YELLOW), (64, BLUE), (98, YELLOW), (122, RED)]):
        o += f'<rect x="{42+i*45}" y="{188-h}" width="32" height="{h}" fill="{c}" stroke="{INK}" stroke-width="2.5" style="transform-box:fill-box;transform-origin:50% 100%;animation:grow 11s {i*.14:.2f}s cubic-bezier(.2,.8,.3,1) infinite backwards"/>'
    return o + (f'<g transform="translate(140 118) rotate(-13)"><g style="animation:stamp 11s infinite"><rect x="-108" y="-28" width="216" height="54" rx="5" fill="#f0dfb6" fill-opacity=".9" stroke="{RED}" stroke-width="5"/>'
                + d.text(0, 14, 'Unlocked', 45, 'd', RED, 'middle') + '</g></g>')

def ill_tsfmgrid(d):
    d.style('bar', '@keyframes bar{0%{transform:scaleX(0)}14%,92%{transform:scaleX(1)}98%,100%{transform:scaleX(0)}}@keyframes zap{0%,44%,50%,56%,100%{opacity:1}47%,53%{opacity:.25}}')
    o = d.text(20, 36, 'Average error, 2025', 25, 's', INK) + f'<path d="M20 54V196" stroke="{INK}" stroke-width="3"/>'
    for i, (lab, v, c) in enumerate([('Grid operators', 2.88, BLUE), ('With my correction', 2.29, RED)]):
        y = 84 + i * 68; w = v / 2.88 * 182
        o += d.text(28, y - 7, lab, 22, 'b', INK) + f'<rect x="21" y="{y}" width="{w:.1f}" height="30" fill="{c}" stroke="{INK}" stroke-width="2.5" style="transform-box:fill-box;transform-origin:0 50%;animation:bar 11s {i*.6}s cubic-bezier(.2,.8,.3,1) infinite backwards"/>' + d.text(28 + w, y + 24, f'{v}%', 27, 's', INK)
    return o + f'<path d="M272 14L252 48H266L256 76L284 38H269L280 14Z" fill="{YELLOW}" stroke="{INK}" stroke-width="2.5" stroke-linejoin="round" style="animation:zap 3.4s infinite"/>'

def ill_entryatlas(d):
    d.style('walk', '@keyframes walk{0%,4%{transform:translate(-150px,34px)}12%{transform:translate(-112px,34px)}34%,90%{transform:none;opacity:1}95%{opacity:0;transform:none}96%{opacity:0;transform:translate(-150px,34px)}100%{opacity:1;transform:translate(-150px,34px)}}@keyframes ways{to{stroke-dashoffset:-34}}')
    o = (f'<g stroke="{INK}" stroke-width="3" stroke-linejoin="round"><path d="M150 136V40H276V136Z" fill="#c98b3a"/><path d="M142 40L213 10L284 40Z" fill="{RED}"/><path d="M190 136V84Q213 58 236 84V136Z" fill="{INK}"/><path d="M160 60H178V84H160ZM248 60H266V84H248Z" fill="{BLUE}"/>'
         f'<path d="M34 170L176 136H284V170Z" fill="#d9c08c"/></g><path d="M20 162H50L180 128H206" fill="none" stroke="{RED}" stroke-width="4" stroke-dasharray="10 7" style="animation:ways 1.4s linear infinite"/>'
         f'<g style="animation:walk 11s ease-in-out infinite"><circle cx="208" cy="126" r="10" fill="{YELLOW}" stroke="{INK}" stroke-width="3"/></g>')
    for x, m, lab in [(18, f'<circle r="8" fill="{BLUE}"/>', 'verified'), (113, f'<path d="M0-9L9 8H-9Z" fill="{YELLOW}"/>', 'reported'), (209, '<path d="M-7-7H7V7H-7Z" fill="none"/>', 'unknown')]:
        o += f'<g transform="translate({x+6} 200)" stroke="{INK}" stroke-width="2.4">{m}</g>' + d.text(x + 20, 207, lab, 20, 'b', INK)
    return o

def ill_dripcheck(d):
    d.style('tape', '@keyframes tape{0%{transform:scaleX(0)}16%,92%{transform:scaleX(1)}98%,100%{transform:scaleX(0)}}@keyframes ring{0%,22%{stroke-dashoffset:140}32%,92%{stroke-dashoffset:0}98%,100%{stroke-dashoffset:140}}')
    o = (f'<path d="M112 12Q150 40 188 12L250 44L228 86L204 74V160H96V74L72 86L50 44Z" fill="{RED}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/><path d="M112 12Q150 40 188 12" fill="none" stroke="{YELLOW}" stroke-width="5"/>'
         f'<g style="transform-box:fill-box;transform-origin:0 50%;animation:tape 11s cubic-bezier(.3,.7,.3,1) infinite"><rect x="88" y="86" width="124" height="20" fill="{YELLOW}" stroke="{INK}" stroke-width="2.4"/><path d="' + ''.join(f'M{98+i*11} 86v{12 if i%2 else 8}' for i in range(11)) + f'" stroke="{INK}" stroke-width="2"/></g>')
    for i, s in enumerate(['S', 'M', 'L', 'XL']): o += d.text(60 + i * 60, 204, s, 32, 's', INK, 'middle')
    return o + f'<circle cx="180" cy="193" r="21" fill="none" stroke="{RED}" stroke-width="5" stroke-dasharray="140" style="animation:ring 11s ease-in-out infinite"/>'

def ill_prove(d):
    d.style('tick', '@keyframes tick{0%,8%{stroke-dashoffset:60}14%,92%{stroke-dashoffset:0}98%,100%{stroke-dashoffset:60}}@keyframes cut{0%,24%{stroke-dashoffset:230}32%,92%{stroke-dashoffset:0}98%,100%{stroke-dashoffset:230}}@keyframes fade{0%,32%{opacity:1}38%,92%{opacity:.35}98%,100%{opacity:1}}')
    o = ''
    for i, w in enumerate([176, 150, 164]):
        y = 14 + i * 66; bad = i == 2
        o += '<g' + (' opacity=".35" style="animation:fade 11s infinite"' if bad else '') + '>'
        o += d.text(14, y + 50, '“', 78, 's', RED if not bad else INK) + f'<path d="M58 {y+16}H{58+w}M58 {y+36}H{34+w}" stroke="{INK}" stroke-width="6" stroke-linecap="round"/></g>'
        if bad: o += f'<path d="M16 {y+26}H244" stroke="{RED}" stroke-width="6" stroke-linecap="round" stroke-dasharray="230" style="animation:cut 11s ease-in-out infinite"/>'
        else: o += f'<path d="M250 {y+28}l11 13 23-31" fill="none" stroke="{BLUE}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="60" style="animation:tick 11s {i*.7}s ease-out infinite backwards"/>'
    return o

PAPER = Image.open(SRC / 'src/art/paper2.webp').convert('RGB')
def note(d, x, y, w, rot, inner, px=420):
    """A scrap of the same aged paper with a drawing on it, centred on x,y."""
    k = w / 344; h = 264 * k
    im = PAPER.rotate(90, expand=True).resize((px, round(px * 264 / 344)), Image.LANCZOS)
    d.style('sway', '@keyframes sway{0%,100%{transform:rotate(-.7deg)}50%{transform:rotate(.8deg)}}')
    d.add(f'<g transform="translate({x} {y}) rotate({rot})"><g style="animation:sway 7s ease-in-out infinite;transform-origin:0 {-h/2:.0f}px">{drop(d, w, h, 3, .55)}{image(uri(im, 50), w, h)}'
          f'<g transform="scale({k:.3f}) translate(-150 -110)">{inner}</g>'
          f'<circle cy="{-h/2+13:.0f}" r="8" fill="{RED}" stroke="{INK}" stroke-width="2"/><circle cx="-2.5" cy="{-h/2+10:.0f}" r="2.4" fill="#ff9d8c"/></g></g>')

# ---------------------------------------------------------------- scenes
FLAME = ('<g transform="translate({x} {y}) scale({k}) translate(-30 -112)"><g class="fl"><path class="f3" d="M30 118C10 118 5 98 9 80 13 61 27 46 31 4 37 38 50 58 52 80 54 100 48 118 30 118Z"/></g><g class="fl b"><path class="f2" d="M30 114C16 114 13 98 16 84 19 69 28 58 31 28 36 54 44 68 45 84 46 99 42 114 30 114Z"/></g>'
         '<g class="fl c"><path class="f1" d="M30 110C22 110 20 99 22 90 24 81 29 74 31 56 34 72 39 81 39 90 39 101 37 110 30 110Z"/></g><path class="f0" d="M30 116C25 116 24 110 25 105 26 101 29 98 30 94 32 98 35 101 35 105 36 111 35 116 30 116Z"/></g>')
def flame(d, x, y, k):
    d.style('lick', '@keyframes lick{0%,100%{transform:none}20%{transform:scale(.94,1.05) skewX(2deg)}45%{transform:scale(1.04,.94) skewX(-3deg)}70%{transform:scale(.96,1.08) skewX(1.5deg)}}'
            '.fl{transform-origin:30px 116px;animation:lick 1.7s ease-in-out infinite}.b{animation-duration:1.3s}.c{animation-duration:.9s}.f3{fill:#f08a1c;stroke:#5a2205;stroke-width:2}.f2{fill:#ffbf3f}.f1{fill:#fff3b8}.f0{fill:#7d6fb0;opacity:.75}')
    d.add(FLAME.format(x=x, y=y, k=k))

def hero(v):
    W, H = (1200, 720) if v == 'wide' else (600, 830)
    d = Doc(W, H, 'Kevin Dhyanesh', 'top')
    if v == 'wide': cx, cy, cw, size, tx, ty = 26, 132, 300, 168, 378, 206; lights = [(170, 150, 330, 1.05), (640, 560, 620, .6), (780, 200, 330, -.16)]
    else: cx, cy, cw, size, tx, ty = 12, 106, 200, 132, 226, 150; lights = [(110, 120, 300, 1.0), (300, 600, 340, .6), (330, 390, 200, -.1)]
    wood(d, lights, q=46)
    wx, wy = cx + cw * .432, cy + cw * .062
    glow(d, wx, wy, W * (.42 if v == 'wide' else .62))
    # the name: carved, then gilded from left to right as the light reaches it
    names = [('Kevin Dhyanesh', ty)] if v == 'wide' else [('Kevin', ty), ('Dhyanesh', ty + 118)]
    if v == 'narrow': size = min(size, 352 / FONTS['t'].width('Dhyanesh', 1))
    else: size = min(size, 770 / FONTS['t'].width('Kevin Dhyanesh', 1))
    d.defs.append('<filter id="soft" x="-20%" y="-40%" width="140%" height="180%"><feGaussianBlur stdDeviation="12"/></filter>'
                  f'<linearGradient id="sweep"><stop offset="0" stop-color="#fff"/><stop offset=".8" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient><mask id="reveal" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}"><rect class="sweep" x="{tx-60}" y="0" width="{(W-tx)*1.5:.0f}" height="{H}" fill="url(#sweep)"/></mask>')
    d.style('sweep', f'@keyframes sweep{{from{{transform:translateX({-(W-tx)*1.6:.0f}px)}}}}.sweep{{animation:sweep 2.6s .9s cubic-bezier(.4,0,.3,1) both}}@keyframes breathe{{0%,100%{{opacity:.55}}50%{{opacity:.95}}}}')
    for t, y in names: d.add(d.carved(tx, y, t, size))
    gold = ''.join(d.text(tx, y, t, size, 't', '#ffcf68') for t, y in names)
    halo = ''.join(d.text(tx, y, t, size, 't', '#ff9d1f') for t, y in names)
    d.add(f'<g mask="url(#reveal)"><g style="animation:breathe 4.6s ease-in-out infinite"><g filter="url(#soft)">{halo}</g></g>{gold}</g>')
    tag = 'I build machine-learning models, data dashboards and web apps.'
    if v == 'wide': d.add(d.para(tx + 6, ty + 64, tag, min(34, 770 / FONTS['b'].width(tag, 1)), 790)[0])
    else: d.add(d.para(34, 366, tag, 35, 540)[0])
    # candle
    d.add(f'<g transform="translate({cx+cw/2} {cy+cw*729/845/2:.0f})">{drop(d, cw*.8, cw*.42, 60, .6, 10, cw*.2)}{image(art("candle", 520 if v=="wide" else 400, 72), cw, cw*729/845)}</g>')
    flame(d, round(wx, 1), round(wy, 1), .92 if v == 'wide' else .68)
    # the deal
    names = ['stacksense', 'livecase', 'tsfmgrid', 'entryatlas', 'dripcheck', 'prove']
    if v == 'wide': w, pos = 188, [(128, 548, -8), (318, 528, 4), (506, 548, -3), (694, 530, 5), (882, 550, -5), (1072, 530, 7)]
    else: w, pos = 162, [(116, 652, -14), (190, 628, -8), (264, 614, -3), (338, 614, 3), (412, 628, 8), (484, 652, 14)]
    d.style('deal', '@keyframes deal{from{transform:translate(var(--x),var(--y)) rotate(var(--r))}}@keyframes nod{0%,8%,100%{transform:none}3.5%{transform:translateY(-20px) rotate(-1.5deg)}}')
    for i, (n, (x, y, r)) in enumerate(zip(names, pos)):
        h = w * 1132 / 720
        d.add(f'<g transform="translate({x} {y}) rotate({r})"><g style="--x:{W-x+260}px;--y:{H-y+60}px;--r:{200+i*25}deg;animation:deal .85s {.5+i*.2:.1f}s cubic-bezier(.15,.75,.25,1) backwards"><g style="animation:nod 14s {4+i*.45:.2f}s ease-in-out infinite">{drop(d, w, h, 9)}{card(d, n, w, 330 if v=="wide" else 270)}</g></g></g>')
    flies(d, 6, (int(W * .35), 60, W - 60, H - 120))
    d.save(f'hero-{v}.svg')

def project(p, i, v):
    left = i % 2 == 0
    W, H = (1200, 500) if v == 'wide' else (600, 830)
    f = p.get('face', 't'); d = Doc(W, H, p['name']); ill = globals()['ill_' + p['id']]
    if v == 'wide':
        cx, tx, nx = (190, 372, 1012) if left else (1010, 64, 690); w, tw = 258, 440
        wood(d, [(cx, 240, 300, .85), (nx, 250, 250, .5), (tx + 210, 260, 260, -.12)]); glow(d, cx, 240, 330, 5 + i * .4, .3)
        d.add(f'<g transform="translate({cx} 254) rotate({-4 if left else 4})">{flipping(d, p["id"], w, 440, 8.6 - i % 3 * .8)}</g>')
        note(d, nx, 262, 304, 3 if left else -3, ill(d))
        size = min(78, tw / FONTS[f].width(p['name'], 1))
        d.add(d.carved(tx, 118, p['name'], size, f=f), d.text(tx, 118, p['name'], size, f, GOLD, extra=' opacity=".93"'))
        a, y = d.para(tx, 166, p['what'], 28, tw, fill=STOCK); d.add(a)
        d.add(f'<path d="M{tx} {y-8:.0f}h54" stroke="{RED}" stroke-width="4"/>')
        a, y = d.para(tx, y + 26, p['proof'], 28, tw, f='s', fill=GOLD); d.add(a)
        a, y = d.para(tx, y + 12, p['tools'], 23, tw, fill=PALE); d.add(a)
        assert y < H + 12, (p['id'], y)
    else:
        cx, nx = (142, 432) if left else (458, 168)
        wood(d, [(cx, 210, 260, .85), (nx, 230, 230, .5), (300, 640, 300, -.08)]); glow(d, cx, 215, 260, 5 + i * .4, .3)
        note(d, nx, 230, 290, 3 if left else -3, ill(d), 380)
        d.add(f'<g transform="translate({cx} 226) rotate({-4 if left else 4})">{flipping(d, p["id"], 224, 380, 8.6 - i % 3 * .8)}</g>')
        size = min(84, 530 / FONTS[f].width(p['name'], 1)); tx = 36
        d.add(d.carved(tx, 494, p['name'], size, f=f), d.text(tx, 494, p['name'], size, f, GOLD, extra=' opacity=".93"'))
        a, y = d.para(tx, 546, p['what'], 33, 530, fill=STOCK); d.add(a)
        a, y = d.para(tx, y + 14, p['proof'], 33, 530, f='s', fill=GOLD); d.add(a)
        a, y = d.para(tx, y + 12, p['tools'], 27, 530, fill=PALE); d.add(a)
        assert y < H + 20, (p['id'], y)
    d.save(f'{p["id"]}-{v}.svg')

def strip(name, v, cuts, items, h=None):
    """A single plank cut across into separately clickable pieces. items: (x, label) on the full plank."""
    W = 1200 if v == 'wide' else 600; h = h or (100 if v == 'wide' else 96); size = 34 if v == 'wide' else 32
    im = table(W, h, planks=1); a = np.asarray(im).astype(float); im = Image.fromarray(np.clip(a * 1.25, 0, 255).astype('uint8'))
    x0 = 0
    for k, (pc, (x, label)) in enumerate(zip(cuts, items)):
        w = W * pc // 100; d = Doc(w, h, label); wood(d, q=46, im=im.crop((x0, 0, x0 + w, h)))
        sw = FONTS['d'].width(label, size) + size * 1.5
        px = min(max((x - x0) if x is not None else w / 2, sw / 2 + 12), w - sw / 2 - 12)
        slip(d, px, h / 2 - 1, label, size, [-1.6, 1.4, -1][k % 3]); d.save(f'{name}-{k+1}-{v}.svg'); x0 += w

def cuts_for(p, i): return [100] if not p['live'] else [50, 50]
def buttons(p, i, v):
    labels = (['Try it live'] if p['live'] else []) + ['See the code']; left = i % 2 == 0
    if v == 'narrow': pos = [None] * len(labels)
    elif len(labels) == 1: pos = [372 + 118 if left else 64 + 118]
    else: pos = [372 + 100, 600 + 130] if left else [600 - 130, 600 + 130]
    strip(p['id'] + '-go', v, cuts_for(p, i), list(zip(pos, labels)))

def heading(v):
    W, H = (1200, 150) if v == 'wide' else (600, 140)
    d = Doc(W, H, 'Projects'); wood(d, [(W / 2, H / 2, W * .3, .7)], 1); glow(d, W / 2, H / 2, W * .2, 6, .3)
    d.add(d.carved(W / 2, H / 2 + 28, 'The deck', 88, 'middle'), d.text(W / 2, H / 2 + 28, 'The deck', 88, 't', GOLD, 'middle', ' opacity=".93"'))
    for s, r in ((-1, RED), (1, RED)):
        d.add(f'<path transform="translate({W/2+s*(W*.235 if v=="wide" else W*.4):.0f} {H/2}) scale(.42) translate(-50 -50)" d="M50 4C60 24 74 38 90 50 74 62 60 76 50 96 40 76 26 62 10 50 26 38 40 24 50 4Z" fill="{r}" stroke="{YELLOW}" stroke-width="5"/>')
    d.save(f'deck-{v}.svg')

def work(v):
    W, H = (1200, 660) if v == 'wide' else (600, 1350)
    d = Doc(W, H, 'Experience and tools')
    wood(d, [(W / 2, H / 2, W * .55, .7)]); glow(d, W * .5, H * .3, W * .45, 6, .25)
    pw, ph = (860, 580) if v == 'wide' else (540, 1140)
    px, py = W / 2, (H / 2 if v == 'wide' else 730)
    d.style('sway', '@keyframes sway{0%,100%{transform:rotate(-.7deg)}50%{transform:rotate(.8deg)}}')
    cards = [('queen', 118, 300, -9), ('jack', 1084, 366, 8)] if v == 'wide' else [('queen', 190, 180, -9), ('jack', 410, 180, 8)]
    for n, x, y, r in cards:
        w = 226 if v == 'wide' else 210
        d.add(f'<g transform="translate({x} {y}) rotate({r})"><g style="animation:sway 8s ease-in-out {-x%5}s infinite">{drop(d, w, w*1.572, 11)}{card(d, n, w, 360)}</g></g>')
    im = PAPER.rotate(90, expand=True) if v == 'wide' else PAPER
    d.add(f'<g transform="translate({px} {py})">{drop(d, pw, ph, 4, .7)}{image(uri(im.resize((round(pw*.9), round(ph*.9)), Image.LANCZOS), 48), pw, ph)}</g>')
    x0 = px - pw / 2 + (46 if v == 'wide' else 40); y = py - ph / 2 + 74
    cw = 350 if v == 'wide' else pw - 80; b = 27 if v == 'wide' else 31
    d.add(d.text(x0, y, 'Where I’ve worked', 46, 'd', RED)); y += 50
    d.add(d.text(x0, y, 'Tech Mahindra', 36, 's', INK)); y += 34
    a, y = d.para(x0, y, 'AI and machine learning trainee, June to August 2025', b, cw, fill=INK); d.add(a); y += 14
    for t in ['Prepared data and engineered features on real-world datasets.', 'Built, tested and compared models across several prediction tasks.', 'Worked with mentors on documented team assignments.']:
        d.add(f'<path transform="translate({x0+8} {y-b*.3:.0f}) scale(.17) translate(-50 -50)" d="M50 4C60 24 74 38 90 50 74 62 60 76 50 96 40 76 26 62 10 50 26 38 40 24 50 4Z" fill="{RED}"/>')
        a, y = d.para(x0 + 26, y, t, b, cw - 26, fill=INK); d.add(a); y += 8
    end = y
    if v == 'wide': x1, y = px + 26, py - ph / 2 + 74; d.add(f'<path d="M{px-4} {y-34}V{py+ph/2-44}" stroke="{INK}" stroke-width="2" opacity=".45"/>')
    else: x1 = x0; y += 58
    d.add(d.text(x1, y, 'What I work with', 46, 'd', RED)); y += 50
    for h, t in SKILLS:
        d.add(d.text(x1, y, h, b + 2, 's', INK)); a, y = d.para(x1, y + b * 1.12, t, b, cw, lead=1.12, fill='#3a2a1c'); d.add(a); y += 14
    print('   work', v, 'left ends', round(end), 'right ends', round(y), 'paper ends', py + ph / 2)
    d.style('press', '@keyframes press{0%{transform:scale(1.9);opacity:0}4%{transform:scale(.95);opacity:1}6%,100%{transform:none;opacity:1}}')
    sx, sy = (px - 70, py + ph / 2 - 20) if v == 'wide' else (px + pw / 2 - 52, py + ph / 2 - 6)
    d.add(f'<g transform="translate({sx} {sy}) rotate(-8)"><g style="animation:press 9s .8s cubic-bezier(.4,0,.4,1) both">{image(art("seal", 220), 104, 111)}</g></g>')
    d.save(f'work-{v}.svg')

def joker(v):
    W, H = (1200, 500) if v == 'wide' else (600, 830)
    d = Doc(W, H, 'See the whole table at kevindhyanesh.vercel.app', 'bottom')
    cx, cy = (250, 252) if v == 'wide' else (300, 250)
    im = Image.fromarray((np.asarray(table(W, H, [(cx + 60, cy - 60, 250, .95)])) * .8).astype('uint8')); wood(d, im=im)
    glow(d, cx + 80, cy - 95, 330, 4.2, .5)
    d.style('sway', '@keyframes sway{0%,100%{transform:rotate(-.7deg)}50%{transform:rotate(.8deg)}}')
    d.add(f'<g transform="translate({cx} {cy}) rotate(-5)"><g style="animation:sway 6s ease-in-out infinite">{drop(d, 262, 412, 13, .8)}{card(d, "joker", 262, 440)}</g></g>')
    # the lantern in the Joker's hand
    glow(d, cx + 82, cy - 98, 92, 2.6, .75)
    tx, y, tw = (480, 158, 660) if v == 'wide' else (300, 556, 530); a = 'start' if v == 'wide' else 'middle'
    size = 84 if v == 'wide' else 80
    d.add(d.carved(tx, y, 'There’s more', size, a), d.text(tx, y, 'There’s more', size, 't', GOLD, a, ' opacity=".93"'))
    t, y = d.para(tx, y + 58, 'This page only shows the table. On my portfolio you can pick up the cards, blow out the candle and look for me in the dark.', 32 if v == 'wide' else 34, 610 if v == 'wide' else tw, a=a); d.add(t)
    label = 'Sit at the table'; s = 40
    slip(d, tx + (FONTS['d'].width(label, s) + s * 1.5) / 2 + 4 if v == 'wide' else tx, y + 40, label, s)
    flies(d, 11, (int(W * .1), 40, W - 60, H - 60), 9)
    d.save(f'joker-{v}.svg')

def snake_frame(v):
    """The workflow drops each day's snake into these frames (see tools/frame_snake.py)."""
    W, H = (1200, 400) if v == 'wide' else (600, 260)
    d = Doc(W, H, 'My contributions this year, being eaten by a snake')
    wood(d, [(W / 2, H / 2, W * .5, .5)], 2); glow(d, W / 2, 60, W * .35, 6, .22)
    size, y = (66, 92) if v == 'wide' else (56, 74); x, t, h = (44, 126, 236) if v == 'wide' else (22, 106, 124)
    d.add(d.carved(W / 2, y, 'A year of commits', size, 'middle'), d.text(W / 2, y, 'A year of commits', size, 't', GOLD, 'middle', ' opacity=".93"'))
    d.add(f'<rect x="{x}" y="{t}" width="{W-2*x}" height="{h}" rx="10" fill="#0d0603" opacity=".62"/><rect x="{x}" y="{t}" width="{W-2*x}" height="{h}" rx="10" fill="none" stroke="#dcae33" stroke-opacity=".5" stroke-width="2"/>',
          f'<!--SNAKE x="{x+14}" y="{t+4}" width="{W-2*x-28}" height="{h-8}"-->')
    d.save(f'snake-frame-{v}.svg')
    d = Doc(W, 80, 'The table'); wood(d, planks=1); d.save(f'snake-none-{v}.svg')

# ---------------------------------------------------------------- the page
def pic(name, alt, href=None, width=100, base='assets'):
    s = f'<picture><source media="(prefers-reduced-motion: reduce) and (max-width: 900px)" srcset="{base}/{name}-narrow.svg#still"/><source media="(prefers-reduced-motion: reduce)" srcset="{base}/{name}-wide.svg#still"/><source media="(max-width: 900px)" srcset="{base}/{name}-narrow.svg"/><img src="{base}/{name}-wide.svg" width="{width}%" align="top" alt="{alt}"/></picture>'
    return f'<a href="{href}">{s}</a>' if href else s

def readme():
    o = [pic('hero', 'Kevin Dhyanesh. I build machine-learning models, data dashboards and web apps. A candle flickers on a wooden table while six playing cards are dealt.', SITE),
         pic('links-1', 'Portfolio', SITE, 33), pic('links-2', 'LinkedIn', LINKEDIN, 34), pic('links-3', 'Repositories', GH + '?tab=repositories', 33),
         pic('deck', 'Projects', GH + '?tab=repositories')]
    for i, p in enumerate(PROJECTS):
        repo = f'{GH}/{p["repo"]}'; c = cuts_for(p, i)
        o.append(pic(p['id'], f'{p["name"]}. {p["what"]} {p["proof"]} Built with {p["tools"]}.', p['live'] or repo))
        t = ([(p['live'], 'Try ' + p['name'] + ' live')] if p['live'] else []) + [(repo, 'See the code for ' + p['name'])]
        o += [pic(f'{p["id"]}-go-{k+1}', alt, href, c[k]) for k, (href, alt) in enumerate(t)]
    o.append(pic('work', 'Where I’ve worked: Tech Mahindra, AI and machine learning trainee, June to August 2025. What I work with: ' + '. '.join(f'{a}: {b}' for a, b in SKILLS) + '.', LINKEDIN))
    o.append(pic('snake-table', 'My contributions this year', GH, base='https://raw.githubusercontent.com/KevinDhyanesh/KevinDhyanesh/output'))
    o.append(pic('joker', 'There’s more. On my portfolio you can pick up the cards, blow out the candle and look for the Joker in the dark. Sit at the table: kevindhyanesh.vercel.app', SITE))
    # no spaces between pictures, or gaps would open in the table
    (ROOT / 'README.md').write_text('<!-- Drawn by tools/build.py. Edit the text there, then run it again. -->\n<p>' + '<!--\n-->'.join(o) + '</p>\n', encoding='utf-8')

if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    for v in ('wide', 'narrow'):
        hero(v); heading(v); work(v); joker(v); snake_frame(v)
        strip('links', v, [33, 34, 33], [(None, 'Portfolio'), (None, 'LinkedIn'), (None, 'Repositories')], 116 if v == 'wide' else 96)
        for i, p in enumerate(PROJECTS): project(p, i, v); buttons(p, i, v)
    readme()
