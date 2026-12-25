import numpy as np, subprocess, sys, os, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from edit import *
W = '/home/user/OpenMontage/projects/reel-1224b/work'
WW, HH = 1080, 1920
FD = '/usr/share/fonts/opentype/inter/'
def F(n, s): return ImageFont.truetype(FD + n, s)
BLACK = 'InterDisplay-Black.otf'; XB = 'InterDisplay-ExtraBold.otf'; BOLD = 'Inter-Bold.otf'
BLUE1 = (46, 46, 58); BLUE2 = (12, 12, 18); RED = (226, 18, 40); WHITE = (255, 255, 255)
CX = 535; TOP = 355          # safe area x 120..950

def clamp(x, a=0, b=1): return max(a, min(b, x))
def eoc(x): x = clamp(x); return 1 - (1 - x) ** 3
def eob(x, s=1.5): x = clamp(x); x -= 1; return x * x * ((s + 1) * x + s) + 1
def eio(x): x = clamp(x); return 3 * x * x - 2 * x * x * x

_cache = {}
def text_sprite(txt, font, size, fill=WHITE, track=0):
    k = ('t', txt, font, size, fill, track)
    if k in _cache: return _cache[k]
    f = F(font, size); asc, desc = f.getmetrics()
    w = int(sum(f.getlength(ch) + track for ch in txt) - track) + 8
    im = Image.new('RGBA', (w, asc + desc + 8), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = 4
    for ch in txt:
        d.text((x, 4), ch, font=f, fill=fill); x += f.getlength(ch) + track
    _cache[k] = im; return im
def fit(txt, font, size, maxw, **kw):
    while size > 20:
        s = text_sprite(txt, font, size, **kw)
        if s.width <= maxw: return s
        size -= 2
    return s

def panel(w, h, r=38, c1=BLUE1, c2=BLUE2, alpha=236, border=True):
    k = ('p', w, h, r, c1, c2, alpha, border)
    if k in _cache: return _cache[k]
    S = 2; pad = 40
    big = Image.new('RGBA', ((w + 2 * pad) * S, (h + 2 * pad) * S), (0, 0, 0, 0))
    # shadow
    sh = Image.new('L', big.size, 0); ImageDraw.Draw(sh).rounded_rectangle([pad * S, (pad + 10) * S, (pad + w) * S, (pad + h + 10) * S], r * S, fill=150)
    sh = sh.filter(ImageFilter.GaussianBlur(18 * S))
    big.paste(Image.new('RGBA', big.size, (2, 8, 40, 255)), (0, 0), sh)
    # gradient fill (diagonal)
    yy, xx = np.mgrid[0:h * S, 0:w * S]
    t = np.clip((yy / (h * S)) * 0.75 + (xx / (w * S)) * 0.25, 0, 1)[..., None]
    g = (np.array(c1) * (1 - t) + np.array(c2) * t)
    # soft highlight top-left
    hl = np.exp(-(((xx - w * S * 0.2) / (w * S * 0.6)) ** 2 + ((yy) / (h * S * 0.7)) ** 2))[..., None]
    g = np.clip(g + hl * 40, 0, 255)
    fill = Image.fromarray(np.dstack([g, np.full(g.shape[:2] + (1,), alpha)]).astype(np.uint8), 'RGBA')
    m = Image.new('L', (w * S, h * S), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w * S - 1, h * S - 1], r * S, fill=255)
    big.paste(fill, (pad * S, pad * S), m)
    if border:
        d = ImageDraw.Draw(big)
        d.rounded_rectangle([pad * S + 1, pad * S + 1, (pad + w) * S - 2, (pad + h) * S - 2], r * S, outline=(255, 255, 255, 90), width=2 * S)
    im = big.resize((w + 2 * pad, h + 2 * pad), Image.LANCZOS)
    _cache[k] = (im, pad); return _cache[k]

def pill(txt, size=30, bg=RED, fg=WHITE, padx=24, h=None, font=XB, track=2):
    k = ('pl', txt, size, bg, fg, padx, h, font)
    if k in _cache: return _cache[k]
    t = text_sprite(txt, font, size, fg, track); h = h or int(size * 1.75); w = t.width + 2 * padx
    S = 3; im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, w * S - 1, h * S - 1], h * S // 2, fill=bg + (255,))
    im = im.resize((w, h), Image.LANCZOS)
    f = F(font, size); asc, desc = f.getmetrics()
    im.alpha_composite(t, (padx - 4, (h - (asc + desc)) // 2 - 4 + int(size * 0.04)))
    _cache[k] = im; return im

def tile(big, small, w=200, h=150):
    k = ('tl', big, small, w, h)
    if k in _cache: return _cache[k]
    S = 3; im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, w * S - 1, h * S - 1], 26 * S, fill=(255, 255, 255, 255))
    im = im.resize((w, h), Image.LANCZOS)
    b = text_sprite(big, BLACK, 78, BLUE2); s = text_sprite(small, XB, 28, RED, 3)
    im.alpha_composite(b, ((w - b.width) // 2, 6)); im.alpha_composite(s, ((w - s.width) // 2, h - 48))
    _cache[k] = im; return im

def star(r):
    k = ('st', r)
    if k in _cache: return _cache[k]
    S = 4; n = r * 2 * S; im = Image.new('L', (n, n), 0); d = ImageDraw.Draw(im); c = n / 2
    pts = []
    for i in range(8):
        a = i * math.pi / 4; rr = c if i % 2 == 0 else c * 0.22
        pts.append((c + rr * math.cos(a - math.pi / 2), c + rr * math.sin(a - math.pi / 2)))
    d.polygon(pts, fill=255)
    im = im.filter(ImageFilter.GaussianBlur(S * 0.6)).resize((r * 2, r * 2), Image.LANCZOS)
    glow = im.filter(ImageFilter.GaussianBlur(r * 0.35))
    a = np.maximum(np.array(im), (np.array(glow) * 0.8).astype(np.uint8))
    out = Image.fromarray(np.dstack([np.full(a.shape + (3,), 255, np.uint8), a]), 'RGBA')
    _cache[k] = out; return out

def put(fr, sp, x, y, a=1.0, sc=1.0, ax=0.5, ay=0.5):
    """paste sprite with alpha a, scale sc around anchor (x,y) where (ax,ay) is anchor inside sprite"""
    if a <= 0.004: return
    if abs(sc - 1) > 0.004:
        sp = sp.resize((max(1, int(sp.width * sc)), max(1, int(sp.height * sc))), Image.BILINEAR)
    if a < 0.999:
        sp = sp.copy(); al = sp.getchannel('A').point(lambda v: int(v * a)); sp.putalpha(al)
    fr.alpha_composite(sp, (int(round(x - sp.width * ax)), int(round(y - sp.height * ay))))

def env(t, t0, t1, ti=0.26, to=0.25):
    """returns (in_progress, out_progress)"""
    return clamp((t - t0) / ti), clamp((t - (t1 - to)) / to)

def card_panel(fr, t, t0, t1, w, h, x=CX, y=TOP, **kw):
    pi, po = env(t, t0, t1)
    if pi <= 0 or po >= 1: return None
    im, pad = panel(w, h, **kw)
    sc = 0.9 + 0.1 * eob(pi, 1.3) - 0.03 * eoc(po)
    a = eoc(pi * 1.6) * (1 - eoc(po))
    dy = -26 * eoc(po)
    put(fr, im, x, y + h / 2 + dy, a, sc)
    # sheen sweep
    sp = clamp((t - t0 - 0.25) / 0.7)
    if 0 < sp < 1:
        sh = sheen(w, h)
        off = int((-0.6 + 1.6 * eio(sp)) * w)
        layer = Image.new('RGBA', (w, h), (0, 0, 0, 0)); layer.alpha_composite(sh, (off, 0))
        m = rmask(w, h); layer.putalpha(Image.fromarray((np.array(layer.getchannel('A')) * (np.array(m) / 255.0) * a).astype(np.uint8)))
        put(fr, layer, x, y + h / 2 + dy, 1.0, sc)
    return a, dy, sc
def sheen(w, h):
    k = ('sh', w, h)
    if k in _cache: return _cache[k]
    xx = np.arange(int(w * 0.5)); a = np.exp(-((xx - w * 0.25) / (w * 0.07)) ** 2) * 70
    a = np.tile(a, (h, 1))
    # slant
    out = np.zeros((h, int(w * 0.5) + h // 2))
    for y in range(h): out[y, (h - y) // 2:(h - y) // 2 + a.shape[1]] = a[y]
    im = Image.fromarray(np.dstack([np.full(out.shape + (3,), 255, np.uint8), out.astype(np.uint8)]), 'RGBA')
    _cache[k] = im; return im
def rmask(w, h, r=38):
    k = ('rm', w, h, r)
    if k in _cache: return _cache[k]
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], r, fill=255)
    _cache[k] = m; return m

def rise(fr, sp, t, ts, x, y, base_a=1.0, dy0=26, ax=0.5, ay=0, dur=0.45, extra_dy=0, sc=1.0):
    p = clamp((t - ts) / dur)
    if p <= 0: return
    put(fr, sp, x, y + dy0 * (1 - eoc(p)) + extra_dy, eoc(p) * base_a, sc, ax, ay)

def pop(fr, sp, t, ts, x, y, base_a=1.0, extra_dy=0, ax=0.5, ay=0.5, dur=0.4):
    p = clamp((t - ts) / dur)
    if p <= 0: return
    put(fr, sp, x, y + extra_dy, eoc(p * 1.5) * base_a, 0.6 + 0.4 * eob(p, 2.0), ax, ay)

random.seed(7)
def sparkles(fr, t, t0, t1, box, n=7, seed=1, a=1.0):
    rnd = random.Random(seed); x0, y0, x1, y1 = box
    for i in range(n):
        px = rnd.uniform(x0, x1); py = rnd.uniform(y0, y1); ph = rnd.uniform(0, 6.28); r = rnd.choice([9, 12, 16, 20])
        sp0 = t0 + rnd.uniform(0.2, 0.9)
        if t < sp0 or t > t1: continue
        tw = 0.5 + 0.5 * math.sin((t - sp0) * 4.0 + ph)
        life = clamp((t - sp0) / 0.3) * (1 - clamp((t - (t1 - 0.3)) / 0.3))
        put(fr, star(r), px, py, a * life * (0.35 + 0.65 * tw), 0.7 + 0.3 * tw)


def odometer(fr, txt, t, ts, x, y, font, size, a, fill=WHITE, stagger=0.09, dur=0.7):
    # each digit rolls in from below through a few random digits (clipped)
    widths = [text_sprite(ch, font, size).width - 8 for ch in txt]; tw = sum(widths); cx = x - tw / 2
    hgt = text_sprite('0', font, size).height
    for i, ch in enumerate(txt):
        p = clamp((t - ts - i * stagger) / dur)
        if p <= 0: cx += widths[i]; continue
        if ch.isdigit():
            seq = [str((int(ch) + k) % 10) for k in range(4, 0, -1)] + [ch]
            pos = eoc(p) * (len(seq) - 1)
            cell = Image.new('RGBA', (widths[i] + 8, hgt), (0, 0, 0, 0))
            for k, dch in enumerate(seq):
                off = (k - pos) * hgt * 0.8
                if abs(off) < hgt: cell.alpha_composite(text_sprite(dch, font, size, fill), (0, int(off)))
            m = np.ones(hgt); fade = int(hgt * 0.18); m[:fade] = np.linspace(0, 1, fade); m[-fade:] = np.linspace(1, 0, fade)
            al = (np.array(cell.getchannel('A')) * m[:, None]).astype(np.uint8); cell.putalpha(Image.fromarray(al))
            put(fr, cell, cx - 4, y, a * eoc(p * 2), 1.0, 0, 0)
        else:
            put(fr, text_sprite(ch, font, size, fill), cx - 4, y, a * eoc(p), 1.0, 0, 0)
        cx += widths[i]


def accent(fr, a, dy, h, w, x=CX, y=TOP):
    bar = Image.new('RGBA', (8, h - 44), RED + (255,))
    put(fr, bar, x - w / 2 + 18, y + h / 2 + dy, a)


XR1 = (236, 30, 44); XR2 = (150, 6, 18); XRD = (200, 16, 30)
PK = dict(c1=XR1, c2=XR2, alpha=246)
def T0(x): return x - 0.08
def wpill(txt, size=28): return pill(txt, size, bg=WHITE, fg=XRD)
def R(fr, sp, t, ts, x, y, a, ax=0): rise(fr, sp, t, ts, x, y, a, ax=ax, dy0=16, dur=0.22)

def flake(r):
    k = ('fl', r)
    if k in _cache: return _cache[k]
    S = 4; n = r * 2 * S; im = Image.new('RGBA', (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = n / 2
    for i in range(6):
        an = math.pi / 3 * i; x1 = c + math.cos(an) * c * 0.95; y1 = c + math.sin(an) * c * 0.95
        d.line([c, c, x1, y1], fill=(255, 255, 255, 235), width=max(2, int(S * r / 7)))
        for f in (0.55,):
            bx = c + math.cos(an) * c * f; by = c + math.sin(an) * c * f
            for s_ in (-1, 1):
                a2 = an + s_ * 0.7
                d.line([bx, by, bx + math.cos(a2) * c * 0.3, by + math.sin(a2) * c * 0.3], fill=(255, 255, 255, 235), width=max(2, int(S * r / 9)))
    im = im.resize((r * 2, r * 2), Image.LANCZOS); _cache[k] = im; return im

def deco(fr, t, t0, w, h, y, a):
    # two snowflakes on the panel's top-right corner, slowly turning
    for (dx, dy_, r, sp) in [(-58, 34, 22, 20), (-104, 64, 13, -30)]:
        f = flake(r).rotate((t - t0) * sp, resample=Image.BICUBIC)
        put(fr, f, CX + w / 2 + dx, y + dy_, a * 0.9)

def kTitle(fr, t, t0, t1):
    w, h = 800, 300; y = 340
    r = card_panel(fr, t, t0, t1, w, h, y=y, **PK)
    if not r: return
    a, dy, sc = r; x0 = CX - w / 2 + 44
    deco(fr, t, t0, w, h, y + dy, a)
    R(fr, wpill('НОВОГОДНИЙ КАРАВАН', 28), t, t0, x0, y + 30 + dy, a)
    R(fr, fit('COCA-COLA', BLACK, 96, w - 88), t, t0, x0, y + 78 + dy, a)
    R(fr, fit('ЕДЕТ ПО УЗБЕКИСТАНУ', BLACK, 54, w - 88), t, T0(2.92), x0, y + 200 + dy, a)
    sparkles(fr, t, t0, t1, (CX - 380, y - 20, CX + 380, y + 30), 5, 3, a)

def kCity(fr, t, t0, t1):
    w, h = 760, 150; y = 340
    r = card_panel(fr, t, t0, t1, w, h, y=y, **PK)
    if not r: return
    a, dy, sc = r; x0 = CX - w / 2 + 44
    deco(fr, t, t0, w, h, y + dy, a)
    R(fr, wpill('БОЛЬШЕ НЕ НУЖНО', 26), t, t0, x0, y + 24 + dy, a)
    R(fr, fit('ИСКАТЬ ПО ГОРОДУ', BLACK, 56, w - 170), t, t0, x0, y + 68 + dy, a)

def kDates(fr, t, t0, t1):
    w, h = 800, 260; y = 340
    r = card_panel(fr, t, t0, t1, w, h, y=y, **PK)
    if not r: return
    a, dy, sc = r; x0 = CX - w / 2 + 44
    deco(fr, t, t0, w, h, y + dy, a)
    R(fr, wpill('МАРШРУТ КАРАВАНА', 26), t, t0, x0, y + 28 + dy, a)
    R(fr, fit('24–29 ДЕКАБРЯ', BLACK, 96, w - 160), t, t0, x0, y + 72 + dy, a)
    R(fr, fit('ГРУЗОВИКИ ПОСЕТЯТ', BLACK, 46, w - 88), t, T0(18.48), x0, y + 188 + dy, a)

# ---------- route map
CITY = [('САМАРКАНД', 66.96, 39.65, 19.40, (0, 46)), ('НАВОИ', 65.38, 40.10, 20.12, (0, -46)), ('БУХАРА', 64.42, 39.77, 20.52, (0, 46)),
        ('ХИВА', 60.36, 41.38, 21.00, (0, 46)), ('УРГЕНЧ', 60.63, 41.55, 21.48, (86, -30)), ('НУКУС', 59.61, 42.46, 22.28, (86, 0))]
TASH = ('ТАШКЕНТ', 69.24, 41.30, 24.92)
MW, MH, MY = 830, 660, 335
def proj(lon, lat):
    k = 690 / ((69.24 - 59.61) * 0.755)
    x = CX - 345 + (lon - 59.61) * 0.755 * k
    y = MY + 160 + (42.46 - lat) * k * 1.50
    return x, y
def bez(p0, p1, n=40, bend=0.14):
    (x0, y0), (x1, y1) = p0, p1; mx, my = (x0 + x1) / 2, (y0 + y1) / 2; L = math.hypot(x1 - x0, y1 - y0)
    nx, ny = -(y1 - y0) / (L + 1e-9), (x1 - x0) / (L + 1e-9); cx, cy = mx + nx * L * bend, my + ny * L * bend
    return [((1 - u) ** 2 * x0 + 2 * (1 - u) * u * cx + u * u * x1, (1 - u) ** 2 * y0 + 2 * (1 - u) * u * cy + u * u * y1) for u in np.linspace(0, 1, n)]
def truck(face_left):
    k = ('tr', face_left)
    if k in _cache: return _cache[k]
    S = 4; im = Image.new('RGBA', (76 * S, 40 * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([2 * S, 4 * S, 50 * S, 30 * S], 4 * S, fill=(255, 255, 255, 255))
    d.rounded_rectangle([7 * S, 10 * S, 45 * S, 24 * S], 3 * S, fill=XRD + (255,))
    d.rounded_rectangle([52 * S, 10 * S, 72 * S, 30 * S], 5 * S, fill=(255, 255, 255, 255))
    d.rectangle([60 * S, 13 * S, 69 * S, 20 * S], fill=(40, 60, 90, 255))
    for wx in (12, 40, 63):
        d.ellipse([(wx - 5) * S, 26 * S, (wx + 5) * S, 36 * S], fill=(30, 30, 34, 255))
    im = im.resize((76, 40), Image.LANCZOS)
    if face_left: im = im.transpose(Image.FLIP_LEFT_RIGHT)
    _cache[k] = im; return im
def dotpin(r=13):
    k = ('dp', r)
    if k in _cache: return _cache[k]
    S = 4; n = r * 2 * S + 8 * S; im = Image.new('RGBA', (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = n / 2
    d.ellipse([c - r * S, c - r * S, c + r * S, c + r * S], fill=(255, 255, 255, 255))
    d.ellipse([c - r * S * 0.48, c - r * S * 0.48, c + r * S * 0.48, c + r * S * 0.48], fill=XRD + (255,))
    im = im.resize((n // S, n // S), Image.LANCZOS); _cache[k] = im; return im
def dots_bg(w, h):
    k = ('dots', w, h)
    if k in _cache: return _cache[k]
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for yy in range(10, h, 26):
        for xx in range(10 + (13 if (yy // 26) % 2 else 0), w, 26): d.ellipse([xx - 1.5, yy - 1.5, xx + 1.5, yy + 1.5], fill=(255, 255, 255, 34))
    _cache[k] = im; return im
def kMap(fr, t, t0, t1):
    r = card_panel(fr, t, t0, t1, MW, MH, y=MY, **PK)
    if not r: return
    a, dy, sc = r; x0 = CX - MW / 2 + 40
    put(fr, dots_bg(MW - 40, MH - 130), CX, MY + 100 + (MH - 130) / 2 + dy, a)
    deco(fr, t, t0, MW, MH, MY + dy, a)
    # header: date pill switches to Tashkent dates
    if t < T0(22.96):
        pl = wpill('24–29 ДЕКАБРЯ', 30); R(fr, pl, t, t0, x0, MY + 30 + dy, a)
        R(fr, text_sprite('ПО РЕГИОНАМ', XB, 30, WHITE, 2), t, t0, x0 + pl.width + 18, MY + 36 + dy, a)
    else:
        pl = wpill('25–30 ДЕКАБРЯ', 30); R(fr, pl, t, T0(22.96), x0, MY + 30 + dy, a)
        R(fr, text_sprite('И СТОЛИЦА', XB, 30, WHITE, 2), t, T0(22.96), x0 + pl.width + 18, MY + 36 + dy, a)
    P = [proj(c[1], c[2]) for c in CITY]
    lay = Image.new('RGBA', fr.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    head = None
    for i in range(len(P) - 1):
        ta, tb = T0(CITY[i][3]), T0(CITY[i + 1][3]); p = clamp((t - ta) / (tb - ta))
        if p <= 0: continue
        pts = bez(P[i], P[i + 1]); n = max(2, int(len(pts) * eio(p)))
        seg = [(x, y + dy) for x, y in pts[:n]]
        d.line(seg, fill=(255, 255, 255, int(255 * a)), width=7, joint='curve')
        if p < 1 or i == len(P) - 2: head = (seg[-1], P[i + 1][0] < P[i][0])
    # Tashkent: dashed connection from Samarkand
    pt = clamp((t - T0(23.08)) / (T0(24.92) - T0(23.08)))
    if pt > 0:
        pts = bez(P[0], proj(TASH[1], TASH[2]), 60, -0.18); n = max(2, int(len(pts) * eio(pt)))
        for j in range(0, n - 1, 2): d.line([(pts[j][0], pts[j][1] + dy), (pts[j + 1][0], pts[j + 1][1] + dy)], fill=(255, 255, 255, int(235 * a)), width=6)
    glow = lay.filter(ImageFilter.GaussianBlur(6)); fr.alpha_composite(glow); fr.alpha_composite(lay)
    for i, (nm, lon, lat, ts, off) in enumerate(CITY):
        x, y = P[i]; pp = clamp((t - T0(ts)) / 0.25)
        if pp <= 0: continue
        put(fr, dotpin(13), x, y + dy, a * eoc(pp * 2), 0.5 + 0.5 * eob(pp, 2.2))
        lab = wpill(nm, 24 if nm != 'САМАРКАНД' else 26)
        pop(fr, lab, t, T0(ts), x + off[0], y + dy + off[1], a, dur=0.24)
    if head is not None and t < T0(22.28):
        (hx, hy), left = head
        put(fr, truck(left), hx, hy - 30, a)
    if pt > 0:
        x, y = proj(TASH[1], TASH[2]); pp = clamp((t - T0(TASH[3])) / 0.3)
        if pp > 0:
            for k_ in range(2):
                ph = ((t - T0(TASH[3])) * 0.9 + k_ * 0.5) % 1.0
                rr = 16 + 46 * ph; im = Image.new('RGBA', (240, 240), (0, 0, 0, 0))
                ImageDraw.Draw(im).ellipse([120 - rr, 120 - rr, 120 + rr, 120 + rr], outline=(255, 255, 255, int(220 * (1 - ph) * a)), width=4)
                fr.alpha_composite(im, (int(x - 120), int(y + dy - 120)))
            put(fr, dotpin(18), x, y + dy, a * eoc(pp * 2), 0.5 + 0.5 * eob(pp, 2.2))
            pop(fr, wpill('ТАШКЕНТ', 40), t, T0(TASH[3]), x - 130, y + dy + 64, a, dur=0.26)
    sparkles(fr, t, t0, t1, (CX - 400, MY + 90, CX + 400, MY + MH - 40), 6, 9, a * 0.8)

# ---------- phone headers
HTOP = 252
def hdr_panel(fr, t, t0, t1, items, w=780, h=118, big=46):
    r = card_panel(fr, t, t0, t1, w, h, y=HTOP, **PK)
    if not r: return
    a, dy, sc = r; x0 = CX - w / 2 + 36
    deco(fr, t, t0, w, h, HTOP + dy - 6, a * 0.8)
    cur = max(i for i, it in enumerate(items) if t >= T0(it[0]) or i == 0)
    ts, small, bigt = items[cur]
    st = t0 if cur == 0 else T0(ts)
    R(fr, wpill(small, 24), t, st, x0, HTOP + 14 + dy, a)
    R(fr, fit(bigt, BLACK, big, w - 150), t, st, x0, HTOP + 54 + dy, a)
def kH1(fr, t, t0, t1):
    hdr_panel(fr, t, t0, t1, [(6.60, 'ОТСЛЕЖИВАЙТЕ', 'В ЯНДЕКС КАРТАХ'), (9.00, 'В ПРИЛОЖЕНИИ', 'ЗНАЧОК С НОВОГОДНЕЙ ШАПКОЙ'),
                              (12.04, 'НАЖИМАЕТЕ И ВИДИТЕ', 'ГДЕ СЕЙЧАС КАРАВАН')])
def kH3(fr, t, t0, t1):
    hdr_panel(fr, t, t0, t1, [(26.72, 'ШАГ 1', 'ОТКРОЙТЕ ЯНДЕКС КАРТЫ'), (28.00, 'ШАГ 2', 'НАЖМИТЕ НА ЗНАЧОК ШАПКИ'),
                              (29.80, 'ШАГ 3', 'ВЫБЕРИТЕ УДОБНОЕ МЕСТО'), (31.20, 'ПРАЗДНИК', 'ТЕПЕРЬ ПРЯМО НА КАРТЕ')])
def ring(fr, t, t0, t1, fx, fy, r=36):
    p = clamp((t - t0) / 0.3); q_ = clamp((t1 - t) / 0.15)
    if p <= 0 or q_ <= 0: return
    a = eoc(p) * q_
    x, y = scr(fx, fy)
    S = 3; R = int(r * 1.9)
    puls = 0.5 + 0.5 * math.sin((t - t0) * 2 * math.pi * 1.6)
    im = Image.new('RGBA', (R * 2 * S, R * 2 * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    rr_ = r * (1.0 + 0.12 * puls) * (0.6 + 0.4 * eob(p, 2))
    d.ellipse([(R - rr_) * S, (R - rr_) * S, (R + rr_) * S, (R + rr_) * S], outline=(255, 255, 255, int(255 * a)), width=5 * S)
    r2 = rr_ + 10 + 10 * puls
    d.ellipse([(R - r2) * S, (R - r2) * S, (R + r2) * S, (R + r2) * S], outline=RED + (int(200 * a * (1 - 0.6 * puls)),), width=4 * S)
    im = im.resize((R * 2, R * 2), Image.LANCZOS); fr.alpha_composite(im, (int(x - R), int(y - R)))
def tap(fr, t, ts, fx, fy):
    p = (t - ts) / 0.55
    if p < 0 or p > 1: return
    x, y = scr(fx, fy); S = 3; R = 70
    im = Image.new('RGBA', (R * 2 * S, R * 2 * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    # finger press dot
    pd = clamp(p / 0.35); r1 = 26 * (1 - 0.25 * eio(pd)); a1 = (1 - clamp((p - 0.35) / 0.3))
    d.ellipse([(R - r1) * S, (R - r1) * S, (R + r1) * S, (R + r1) * S], fill=(255, 255, 255, int(150 * a1)))
    r2 = 20 + 48 * eoc(clamp((p - 0.2) / 0.8)); a2 = 1 - clamp((p - 0.2) / 0.8)
    d.ellipse([(R - r2) * S, (R - r2) * S, (R + r2) * S, (R + r2) * S], outline=(255, 255, 255, int(255 * a2)), width=4 * S)
    im = im.resize((R * 2, R * 2), Image.LANCZOS); fr.alpha_composite(im, (int(x - R), int(y - R)))
def kFx(fr, t, t0, t1):
    ring(fr, t, 10.15, 12.02, *HAT_V6)
    tap(fr, t, 11.92, *HAT_V6)
    ring(fr, t, 28.20, 29.30, *HAT_V7)
    tap(fr, t, 29.20, *HAT_V7)
    tap(fr, t, 30.30, *SYUDA)


# ---------- snowfall (drawn first, under the cards; never over the phone screen)
PH = [(p[0], p[1]) for p in PHONES]
_rs = random.Random(5)
FL = [(_rs.uniform(0, 1080), _rs.uniform(0, 1920), _rs.uniform(55, 130), _rs.choice([4, 5, 6, 8, 10]), _rs.uniform(0, 6.28), _rs.uniform(0.45, 0.85)) for _ in range(44)]
def kSnow(fr, t, t0, t1):
    inph = any(a - 0.05 <= t <= b for a, b in PH)
    for x0, y0, v, r, ph, al in FL:
        y = (y0 + v * t) % 2000 - 40; x = x0 + 22 * math.sin(t * 0.8 + ph)
        if inph and BX - 20 < x < BX + BW + 20 and BY - 20 < y < BY + BH + 20: continue
        put(fr, flake(r), x, y, al * (0.7 if r < 6 else 0.55), 1.0)

CARDS = [
    (0.0, END, kSnow),
    (0.10, 4.42, kTitle),
    (4.56, 6.58, kCity),
    (6.62, 16.08 - 0.30, kH1),
    (10.10, 30.90, kFx),
    (16.12, 19.34, kDates),
    (19.30, 25.80, kMap),
    (26.74, END - 0.05, kH3),
]
if __name__ == '__main__':
    for c in CARDS: print(f'{c[2].__name__:8s} {c[0]:6.2f}-{c[1]:6.2f}')
