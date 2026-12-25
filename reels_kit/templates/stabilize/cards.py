import numpy as np, subprocess, sys, os, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, '/home/user/OpenMontage/projects/reel-1223f/work')
from timeline import END, aud, T
W = '/home/user/OpenMontage/projects/reel-1223f/work'
FPS = 50; WW, HH = 1080, 1920
FD = '/usr/share/fonts/opentype/inter/'
def F(n, s): return ImageFont.truetype(FD + n, s)
BLACK = 'InterDisplay-Black.otf'; XB = 'InterDisplay-ExtraBold.otf'; BOLD = 'Inter-Bold.otf'
BLUE1 = (28, 92, 255); BLUE2 = (8, 34, 140); RED = (230, 16, 52); WHITE = (255, 255, 255)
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

def env(t, t0, t1, ti=0.45, to=0.32):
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


# ---------------------------------------------------------------- cards
def kTitle(fr, t, t0, t1):
    w, h = 760, 250
    r = card_panel(fr, t, t0, t1, w, h)
    if not r: return
    a, dy, sc = r; x0 = CX - w / 2 + 44
    rise(fr, pill('ТАШКЕНТ', 28), t, t0 + 0.18, x0, TOP + 34 + dy, a, ax=0)
    rise(fr, text_sprite('ГЛАВНАЯ НОВОГОДНЯЯ', BLACK, 56), t, t0 + 0.28, x0, TOP + 98 + dy, a, ax=0)
    rise(fr, text_sprite('ПЛОЩАДКА', BLACK, 56, (190, 214, 255)), t, t0 + 0.36, x0, TOP + 158 + dy, a, ax=0)
    sparkles(fr, t, t0, t1, (CX + 200, TOP - 10, CX + 370, TOP + 90), 4, 3, a)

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

def kTime(fr, t, t0, t1):
    w, h = 640, 300
    r = card_panel(fr, t, t0, t1, w, h)
    if not r: return
    a, dy, sc = r
    rise(fr, text_sprite('КАЖДЫЙ ПРАЗДНИЧНЫЙ ВЕЧЕР', XB, 28, (200, 220, 255), 2), t, t0 + 0.15, CX, TOP + 30 + dy, a)
    odometer(fr, '20:27', t, t0 + 0.2, CX, TOP + 64 + dy, BLACK, 150, a)
    sl = T('S2', 7.4)
    if t > sl: rise(fr, pill('ОБРАТНЫЙ ОТСЧЁТ', 26), t, sl, CX, TOP + 232 + dy, a)
    sparkles(fr, t, t0, t1, (CX - 330, TOP - 20, CX + 330, TOP + 60), 5, 5, a)

def kZones(fr, t, t0, t1):
    w, h = 700, 230
    r = card_panel(fr, t, t0, t1, w, h)
    if not r: return
    a, dy, sc = r; x0 = CX - w / 2 + 50
    n = int(clamp((t - t0 - 0.1) / 0.75) * 4.999) + 1
    p = clamp((t - t0 - 0.1) / 0.75)
    num = text_sprite(str(n), BLACK, 190)
    put(fr, num, x0 + 70, TOP + h / 2 + dy + 4, a * eoc(p * 3), 0.96 + 0.04 * eob(p), 0.5, 0.5)
    rise(fr, fit('ИНТЕРАКТИВНЫХ', BLACK, 54, int(CX + w / 2 - 44 - (x0 + 170))), t, t0 + 0.25, x0 + 170, TOP + 52 + dy, a, ax=0)
    rise(fr, text_sprite('ЗОН', BLACK, 54, (190, 214, 255)), t, t0 + 0.33, x0 + 170, TOP + 112 + dy, a, ax=0)
    sparkles(fr, t, t0, t1, (CX + 180, TOP - 10, CX + 340, TOP + 70), 3, 9, a)

def ring(r, frac, width=14):
    S = 3; n = (r * 2 + width) * S; im = Image.new('RGBA', (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    bb = [width * S / 2, width * S / 2, n - width * S / 2, n - width * S / 2]
    d.ellipse(bb, outline=(255, 255, 255, 60), width=width * S)
    if frac > 0: d.arc(bb, -90, -90 + 360 * frac, fill=(255, 255, 255, 255), width=width * S)
    return im.resize((n // S, n // S), Image.LANCZOS)

def kCube(fr, t, t0, t1):
    w, h = 760, 250
    r = card_panel(fr, t, t0, t1, w, h)
    if not r: return
    a, dy, sc = r; x0 = CX - w / 2 + 40
    cyc = clamp((t - t0 - 0.2) / 0.5)
    remain = 30 - clamp(t - t0 - 0.6, 0, 30)
    put(fr, ring(88, eoc(cyc) * remain / 30), x0 + 100, TOP + h / 2 + dy, a * eoc(cyc * 2), 0.9 + 0.1 * eob(cyc))
    put(fr, text_sprite(str(int(math.ceil(remain))), BLACK, 76), x0 + 100, TOP + h / 2 + dy - 12, a * eoc(cyc * 2), 1, 0.5, 0.5)
    put(fr, text_sprite('СЕК', XB, 22, (200, 220, 255), 3), x0 + 100, TOP + h / 2 + dy + 38, a * eoc(cyc * 2), 1, 0.5, 0.5)
    rise(fr, text_sprite('СНЕЖНЫЙ КУБ', BLACK, 54), t, t0 + 0.25, x0 + 220, TOP + 52 + dy, a, ax=0)
    rise(fr, text_sprite('поймай этикетки Pepsi', BOLD, 32, (205, 222, 255)), t, t0 + 0.35, x0 + 222, TOP + 122 + dy, a, ax=0)
    rise(fr, pill('= ПОДАРКИ', 24, WHITE, BLUE2, 18), t, T('S3b', 7.9), x0 + 222, TOP + 172 + dy, a, ax=0)

def poster_bg(w, h):
    k = ('pb', w, h)
    if k in _cache: return _cache[k]
    im, pad = panel(w, h, c1=(36, 70, 230), c2=(10, 18, 92))
    im = im.copy(); S = 1
    # light rays from top
    ray = Image.new('L', (w, h), 0); d = ImageDraw.Draw(ray)
    for i in range(9):
        ang = -60 + i * 15; L = h * 1.6
        x2 = w / 2 + L * math.sin(math.radians(ang)); y2 = L * math.cos(math.radians(ang))
        d.polygon([(w / 2 - 6, -10), (w / 2 + 6, -10), (x2 + 40, y2), (x2 - 40, y2)], fill=26)
    ray = ray.filter(ImageFilter.GaussianBlur(8))
    ray = Image.fromarray((np.array(ray) * (np.array(rmask(w, h)) / 255)).astype(np.uint8))
    im.paste(Image.new('RGBA', (w, h), (255, 255, 255, 255)), (pad, pad), ray)
    _cache[k] = (im, pad); return _cache[k]

ART = '/home/user/OpenMontage/projects/reel-1223f/assets/artists/'
ARTISTS = [  # (lines, photo file, crop box (l,t,r,b) in source px, word time in S4 source)
    (['SHOHRUXON'], 'shohruxon.jpg', None, 14.16),
    (['MERIDIAN', 'BAND'], None, None, 14.88),
    (['DJ KING', 'MACARELLA'], 'djkingmacarella.jpg', None, 15.92),
]
TW, TH, TR = 236, 300, 26
def photo_tile(fn):
    k = ('ph', fn)
    if k in _cache: return _cache[k]
    if fn:
        im = Image.open(ART + fn).convert('RGB'); W0, H0 = im.size
        # portrait crop: head near top third, centred horizontally on the subject
        if fn.startswith('benom'):
            # duo on white backdrop: keep both, sit them at the bottom of a white canvas
            src = im.crop((int(W0 * 0.07), int(H0 * 0.06), int(W0 * 0.86), H0))
            nw = TW * 2; nh = int(src.height * nw / src.width)
            src = src.resize((nw, nh), Image.LANCZOS)
            im = Image.new('RGB', (TW * 2, TH * 2), src.getpixel((6, 6)))
            im.paste(src, (0, TH * 2 - nh))
        else:
            if fn.startswith('shohruxon'):
                ch = int(H0 * 0.78); cx = int(W0 * 0.405); cy0 = int(H0 * 0.02)
            elif fn.startswith('konsta'):
                ch = int(H0 * 0.56); cx = int(W0 * 0.50); cy0 = int(H0 * 0.08)
            else:
                ch = int(H0 * 0.62); cx = int(W0 * 0.50); cy0 = int(H0 * 0.015)
            cw = int(ch * TW / TH)
            l = max(0, min(W0 - cw, cx - cw // 2))
            im = im.crop((l, cy0, l + cw, cy0 + ch)).resize((TW * 2, TH * 2), Image.LANCZOS)
        im = im.convert('RGBA')
        # bottom brand gradient for depth
        g = np.zeros((TH * 2, TW * 2, 4), np.uint8); yy = np.linspace(0, 1, TH * 2)[:, None]
        g[..., 0] = 10; g[..., 1] = 30; g[..., 2] = 120; g[..., 3] = (np.clip((yy - 0.62) / 0.38, 0, 1) ** 1.5 * 150).astype(np.uint8)
        im.alpha_composite(Image.fromarray(g, 'RGBA'))
    else:
        yy, xx = np.mgrid[0:TH * 2, 0:TW * 2]; t = np.clip(yy / (TH * 2) * 0.7 + xx / (TW * 2) * 0.3, 0, 1)[..., None]
        g = np.array((60, 110, 255)) * (1 - t) + np.array((14, 26, 120)) * t
        im = Image.fromarray(np.dstack([g, np.full(g.shape[:2] + (1,), 255)]).astype(np.uint8), 'RGBA')
        d = ImageDraw.Draw(im)
        # equalizer bars
        u = TW * 2 / 472.0
        hs = [0.35, 0.7, 0.5, 0.95, 0.6, 0.8, 0.4]; bw = int(30 * u); gap = int(16 * u); x = (TW * 2 - (len(hs) * bw + (len(hs) - 1) * gap)) // 2
        base = int(TH * 2 * 0.80)
        for hh in hs:
            bh = int(hh * TH * 2 * 0.30); d.rounded_rectangle([x, base - bh, x + bw, base], int(12 * u), fill=(255, 255, 255, 235)); x += bw + gap
        mf = F(BLACK, int(120 * u)); tx = 'MB'; d.text(((TW * 2 - mf.getlength(tx)) / 2, int(TH * 2 * 0.12)), tx, font=mf, fill=(255, 255, 255, 255))
    m = Image.new('L', (TW * 2, TH * 2), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, TW * 2 - 1, TH * 2 - 1], TR * 2, fill=255)
    out = Image.new('RGBA', (TW * 2, TH * 2), (0, 0, 0, 0)); out.paste(im, (0, 0), m)
    ImageDraw.Draw(out).rounded_rectangle([1, 1, TW * 2 - 2, TH * 2 - 2], TR * 2, outline=(255, 255, 255, 170), width=4)
    out = out.resize((TW, TH), Image.LANCZOS)
    _cache[k] = out; return out

PW, PH, PB, PS = 210, 296, 10, 54
def polaroid(lines, fn):
    k = ('pol', tuple(lines), fn)
    if k in _cache: return _cache[k]
    S = 2; pad = 40
    big = Image.new('RGBA', ((PW + 2 * pad) * S, (PH + 2 * pad) * S), (0, 0, 0, 0))
    sh = Image.new('L', big.size, 0)
    ImageDraw.Draw(sh).rounded_rectangle([pad * S, (pad + 14) * S, (pad + PW) * S, (pad + PH + 14) * S], 22 * S, fill=170)
    big.paste(Image.new('RGBA', big.size, (2, 8, 40, 255)), (0, 0), sh.filter(ImageFilter.GaussianBlur(16 * S)))
    card = Image.new('RGBA', (PW * S, PH * S), (0, 0, 0, 0))
    m = Image.new('L', card.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, PW * S - 1, PH * S - 1], 22 * S, fill=255)
    card.paste(Image.new('RGBA', card.size, (250, 251, 255, 255)), (0, 0), m)
    iw, ih = PW - 2 * PB, PH - PB - PS
    global TW, TH
    TW0, TH0 = TW, TH; TW, TH = iw, ih
    _cache.pop(('ph', fn), None)
    ph = photo_tile(fn); TW, TH = TW0, TH0; _cache.pop(('ph', fn), None)
    ph = ph.resize((iw * S, ih * S), Image.LANCZOS)
    card.alpha_composite(ph, (PB * S, PB * S))
    nm = ' '.join(lines)
    f = F(BLACK, 34 * S)
    size = 30
    while size > 18 and F(BLACK, size * S).getlength(nm) > (PW - 2 * PB - 10) * S: size -= 1
    f = F(BLACK, size * S); d = ImageDraw.Draw(card)
    tw = f.getlength(nm); asc, desc = f.getmetrics()
    d.text(((PW * S - tw) / 2, (PH - PS / 2) * S - (asc + desc) / 2 - 2 * S), nm, font=f, fill=(14, 34, 140, 255))
    big.alpha_composite(card, (pad * S, pad * S))
    im = big.resize((PW + 2 * pad, PH + 2 * pad), Image.LANCZOS)
    _cache[k] = im; return im

# landing spots inside safe area (centre x, centre y, final angle) and entry vectors
SPOTS = [(290, 645, -7.0, (-560, -80, -38)), (535, 635, 2.0, (0, -700, -20)), (780, 645, 6.0, (560, -80, 40)),
         (290, 965, -4.0, (-620, 200, -30)), (535, 975, 3.0, (0, 760, 22)), (780, 965, 5.0, (620, 200, 34))]
def kPosters(fr, t, t0, t1):
    gi, go = env(t, t0, t1, 0.45, 0.32)
    if gi <= 0 or go >= 1: return
    ga = eoc(gi * 1.6) * (1 - eoc(go))
    pl = pill('25 ДЕКАБРЯ', 34)
    rise(fr, pl, t, t0, CX, TOP + 4 - 30 * eoc(go), 1 - eoc(go), ax=0.5, ay=0)
    sub = text_sprite('ВЫСТУПЯТ', XB, 26, WHITE, 6)
    rise(fr, sub, t, t0 + 0.1, CX, TOP + 4 + pl.height + 10 - 30 * eoc(go), 1 - eoc(go), ax=0.5, ay=0)
    order = [0, 1, 2]
    for j in order:
        lines, fn, _, ts = ARTISTS[j]
        x1, y1, a1, (dx, dy0, da) = SPOTS[j]
        ts_ = T('S4', ts) - 0.18
        p = clamp((t - ts_) / 0.62)
        if p <= 0: continue
        e = eob(p, 1.25)
        x = x1 + dx * (1 - e); y = y1 + dy0 * (1 - e)
        ang = a1 + da * (1 - eoc(p))
        # idle float after landing
        if p >= 1:
            ph = (t - ts_ - 0.62)
            y += 5 * math.sin(ph * 2.2 + j * 1.7); ang += 0.8 * math.sin(ph * 1.6 + j)
        # exit: fly up and away
        if go > 0:
            q = eio(go); y -= 140 * q; x += (x1 - CX) * 0.5 * q; ang += (a1 * 1.5) * q
        sc = 1.18 - 0.18 * eoc(p)
        sp = polaroid(lines, fn)
        if abs(sc - 1) > 0.004: sp = sp.resize((int(sp.width * sc), int(sp.height * sc)), Image.BILINEAR)
        sp = sp.rotate(ang, resample=Image.BICUBIC, expand=True)
        put(fr, sp, x, y, eoc(p * 2.2) * (1 - eoc(go)))
    # free entry badge (replaces the second row)
    fts = T('S4', 18.40) - 0.15
    p = clamp((t - fts) / 0.55)
    if p > 0:
        bw, bh = 700, 190
        im, pad = poster_bg(bw, bh)
        lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); lay.alpha_composite(im)
        st = text_sprite('НА ПЛОЩАДКУ', XB, 28, (200, 220, 255), 6); lay.alpha_composite(st, (int(im.width / 2 - st.width / 2), pad + 22))
        bt = fit('ВХОД СВОБОДНЫЙ', BLACK, 76, bw - 70); lay.alpha_composite(bt, (int(im.width / 2 - bt.width / 2), pad + 62))
        by = 975 - 26 * eoc(go); ang = 3.0 * (1 - eoc(p)) - 1.0
        sp = lay
        sc_ = 0.6 + 0.4 * eob(p, 1.8)
        sp = sp.resize((int(sp.width * sc_), int(sp.height * sc_)), Image.BILINEAR).rotate(ang, resample=Image.BICUBIC, expand=True)
        put(fr, sp, CX, by + 40 * (1 - eoc(p)), eoc(p * 2) * (1 - eoc(go)))
        sparkles(fr, t, fts, t1, (CX - 380, 870, CX + 380, 905), 6, 31, eoc(p) * (1 - eoc(go)))
    sparkles(fr, t, t0, t1, (CX - 400, TOP - 20, CX + 400, TOP + 120), 7, 11, ga)

def pin(r):
    k = ('pin', r)
    if k in _cache: return _cache[k]
    S = 4; w, h = r * 2 * S, int(r * 2.7 * S); im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([0, 0, w - 1, w - 1], fill=RED + (255,)); d.polygon([(w * 0.16, w * 0.68), (w * 0.84, w * 0.68), (w / 2, h - 1)], fill=RED + (255,))
    d.ellipse([w * 0.31, w * 0.31, w * 0.69, w * 0.69], fill=(255, 255, 255, 255))
    im = im.resize((w // S, h // S), Image.LANCZOS); _cache[k] = im; return im

def hyatt_photo(w, h):
    k = ('hy', w, h)
    if k in _cache: return _cache[k]
    im = Image.open(ART + 'hyatt.jpg').convert('RGB'); W0, H0 = im.size
    # wide crop around the facade and the HYATT sign
    ch = int(W0 * h / w); top = int(H0 * 0.30)
    top = max(0, min(H0 - ch, top))
    im = im.crop((0, top, W0, top + ch)).resize((w * 2, h * 2), Image.LANCZOS).convert('RGBA')
    m = Image.new('L', (w * 2, h * 2), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w * 2 - 1, h * 2 - 1], 44, fill=255)
    out = Image.new('RGBA', (w * 2, h * 2), (0, 0, 0, 0)); out.paste(im, (0, 0), m)
    ImageDraw.Draw(out).rounded_rectangle([1, 1, w * 2 - 2, h * 2 - 2], 44, outline=(255, 255, 255, 150), width=4)
    out = out.resize((w, h), Image.LANCZOS); _cache[k] = out; return out

def kLoc(fr, t, t0, t1):
    w, h = 780, 470
    r = card_panel(fr, t, t0, t1, w, h)
    if not r: return
    a, dy, sc = r
    pw, ph = w - 44, 320
    pp = clamp((t - t0 - 0.08) / 0.55)
    # photo slowly pushes in while on screen
    zoom = 1.0 + 0.04 * clamp((t - t0) / max(0.1, t1 - t0))
    photo = hyatt_photo(pw, ph)
    put(fr, photo, CX, TOP + 22 + ph / 2 + dy + 16 * (1 - eoc(pp)), a * eoc(pp * 1.8), (0.96 + 0.04 * eoc(pp)) * 1.0)
    x0 = CX - w / 2 + 34; ty = TOP + 22 + ph + 18
    pq = clamp((t - t0 - 0.3) / 0.5)
    put(fr, pin(24), x0 + 26, ty + 54 + dy - 16 * (1 - eob(pq, 2.2)), a * eoc(pq * 2), 1.0)
    rise(fr, text_sprite('ЛОКАЦИЯ', XB, 24, (200, 220, 255), 6), t, t0 + 0.32, x0 + 70, ty + 6 + dy, a, ax=0)
    rise(fr, fit('HYATT REGENCY TASHKENT', BLACK, 54, w - 70 - 68), t, t0 + 0.4, x0 + 70, ty + 38 + dy, a, ax=0)
    sparkles(fr, t, t0, t1, (CX + 200, TOP - 20, CX + 380, TOP + 50), 3, 41, a)

def kFair(fr, t, t0, t1):
    gi, go = env(t, t0, t1)
    if gi <= 0 or go >= 1: return
    a = 1 - eoc(go); dy = -24 * eoc(go)
    c1 = pill('НОВОГОДНЯЯ ЯРМАРКА', 40, WHITE, BLUE2, 34, 84, BLACK, 1)
    c2 = pill('ФУД-КОРТ', 40, RED, WHITE, 34, 84, BLACK, 1)
    pop(fr, c1, t, T('S5a', 29.95), CX, TOP + 50 + dy, a)
    pop(fr, c2, t, T('S5a', 30.55), CX, TOP + 150 + dy, a)
    sparkles(fr, t, t0, t1, (CX - 380, TOP - 10, CX + 380, TOP + 200), 5, 13, a)

def kDates(fr, t, t0, t1):
    w, h = 720, 250
    r = card_panel(fr, t, t0, t1, w, h)
    if not r: return
    a, dy, sc = r
    rise(fr, text_sprite('ПРАЗДНИЧНЫЕ ВЕЧЕРА', BLACK, 40), t, t0 + 0.15, CX, TOP + 26 + dy, a)
    tiles = [('25', 'ДЕК', 2.52), ('31', 'ДЕК', 3.44), ('1', 'ЯНВ', 5.20)]
    for i, (b, s, ts) in enumerate(tiles):
        pop(fr, tile(b, s, 196, 140), t, T('S5b', ts) - 0.1, CX + (i - 1) * 216, TOP + 168 + dy, a)
    sparkles(fr, t, t0, t1, (CX - 360, TOP - 20, CX + 360, TOP + 40), 4, 17, a)

def kStart(fr, t, t0, t1):
    w, h = 600, 210
    r = card_panel(fr, t, t0, t1, w, h)
    if not r: return
    a, dy, sc = r
    rise(fr, text_sprite('НАЧАЛО', XB, 30, (200, 220, 255), 6), t, t0 + 0.12, CX, TOP + 26 + dy, a)
    odometer(fr, '18:00', t, t0 + 0.15, CX, TOP + 58 + dy, BLACK, 120, a)
    sparkles(fr, t, t0, t1, (CX - 300, TOP - 10, CX + 300, TOP + 50), 4, 19, a)

def kFinal(fr, t, t0, t1):
    w, h = 760, 230
    r = card_panel(fr, t, t0, t1, w, h, c1=(30, 96, 255), c2=(6, 26, 120))
    if not r: return
    a, dy, sc = r
    rise(fr, text_sprite('ВСТРЕЧАЙТЕ НОВЫЙ ГОД', BLACK, 52), t, t0 + 0.15, CX, TOP + 36 + dy, a)
    rise(fr, text_sprite('вместе с', BOLD, 34, (200, 220, 255)), t, t0 + 0.3, CX - 92, TOP + 120 + dy, a, ax=1)
    pop(fr, pill('PEPSI', 46, RED, WHITE, 30, 78, BLACK, 4), t, T('S5b', 9.7) - 0.05, CX - 70, TOP + 146 + dy, a, ax=0)
    sparkles(fr, t, t0, t1, (CX - 380, TOP - 30, CX + 380, TOP + 240), 9, 23, a)

CARDS = [
    (0.30, 3.0, kTitle),
    (T('S2', 5.62), T('S2', 8.50) + 0.03, kTime),
    (T('S3b', 2.2), T('S3b', 4.15), kZones),
    (T('S3b', 4.2), T('S3b', 9.26) + 0.2, kCube),
    (T('S1b', 3.45), T('S1b', 5.85), kLoc),
    (T('S4', 12.40), T('S4', 20.12) + 0.25, kPosters),
    (T('S5a', 28.9), T('S5a', 33.88) + 0.2, kFair),
    (T('S5b', 2.2), T('S5b', 5.9), kDates),
    (T('S5b', 5.95), T('S5b', 7.85), kStart),
    (T('S5b', 7.9), END - 0.05, kFinal),
]
if __name__ == '__main__':
    for c in CARDS: print(f'{c[2].__name__:9s} {c[0]:6.2f}-{c[1]:6.2f}')
