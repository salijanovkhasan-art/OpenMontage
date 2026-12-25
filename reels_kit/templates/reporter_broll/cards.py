import numpy as np, subprocess, sys, os, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from edit import END, T, FPS
W = '/home/user/OpenMontage/projects/reel-1224d/work'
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


LRED = (255, 70, 80)
def T0(x): return T(x) - 0.08
def kTitle(fr, t, t0, t1):
    w, h = 800, 290
    r = card_panel(fr, t, t0, t1, w, h)
    if not r: return
    a, dy, sc = r; x0 = CX - w / 2 + 48
    accent(fr, a, dy, h, w)
    rise(fr, pill('ТАКСИСТАМ И КУРЬЕРАМ', 28), t, t0 + 0.05, x0, TOP + 30 + dy, a, ax=0, dur=0.3)
    rise(fr, fit('ВЕРНУТ ДЕНЬГИ', BLACK, 66, w - 150), t, T0(3.60), x0, TOP + 96 + dy, a, ax=0, dur=0.3)
    rise(fr, fit('ЗА БЕНЗИН', BLACK, 66, w - 150, fill=LRED), t, T0(4.32), x0, TOP + 182 + dy, a, ax=0, dur=0.3)

def kWho(fr, t, t0, t1):
    w, h = 800, 380
    r = card_panel(fr, t, t0, t1, w, h)
    if not r: return
    a, dy, sc = r; x0 = CX - w / 2 + 48
    accent(fr, a, dy, h, w)
    rise(fr, pill('ДО 1 МАЯ 2027 ГОДА', 28), t, t0 + 0.05, x0, TOP + 30 + dy, a, ax=0, dur=0.3)
    rise(fr, fit('ВОЗВРАТ НДС', BLACK, 70, w - 96), t, t0 + 0.05, x0, TOP + 88 + dy, a, ax=0, dur=0.3)
    chh = 66
    chips = [('ТАКСИСТЫ', 8.76, 0, 0, 330), ('КУРЬЕРЫ', 9.16, 354, 0, 330), ('ГРУЗОПЕРЕВОЗЧИКИ', 9.68, 0, 1, 684)]
    for i, (nm, ts, xo, row, cw) in enumerate(chips):
        cx = x0 + xo + cw / 2; cy = TOP + 182 + row * (chh + 16) + chh / 2 + dy
        sp = pill(nm, 32, RED if i != 1 else WHITE, WHITE if i != 1 else (20, 20, 28), 30, chh, BLACK, 3)
        pop(fr, sp, t, max(t0 + 0.05, T0(ts)), cx, cy, a, dur=0.3)
    rise(fr, text_sprite('за бензин и пропан на заправках', BOLD, 32, (210, 210, 222)), t, T0(12.84), x0, TOP + 330 + dy, a, ax=0, dur=0.3)

def kHow(fr, t, t0, t1):
    w, h = 800, 300
    r = card_panel(fr, t, t0, t1, w, h)
    if not r: return
    a, dy, sc = r; x0 = CX - w / 2 + 48
    accent(fr, a, dy, h, w)
    rise(fr, pill('КАК ВЕРНУТЬ', 28), t, t0 + 0.05, x0, TOP + 30 + dy, a, ax=0, dur=0.3)
    for i, (n, l1, l2, ts) in enumerate([('1', 'ЧЕК — В ПРИЛОЖЕНИЕ', 'Soliq', t0 + 0.05), ('2', 'ДЕНЬГИ — СРАЗУ', 'на электронный кошелёк', T0(17.76))]):
        y = TOP + 96 + i * 100 + dy
        pop(fr, pill(n, 40, RED if i == 0 else WHITE, WHITE if i == 0 else (20, 20, 28), 22, 72, BLACK, 0), t, ts, x0 + 36, y + 38, a, dur=0.3)
        rise(fr, fit(l1, BLACK, 44, w - 96 - 100), t, ts + 0.03, x0 + 96, y, a, ax=0, dur=0.3)
        rise(fr, text_sprite(l2, BOLD, 30, (210, 210, 222)), t, ts + 0.03, x0 + 96, y + 52, a, ax=0, dur=0.3)

def k707(fr, t, t0, t1):
    w, h = 800, 290
    r = card_panel(fr, t, t0, t1, w, h)
    if not r: return
    a, dy, sc = r; x0 = CX - w / 2 + 48
    accent(fr, a, dy, h, w)
    rise(fr, pill('МАКСИМУМ В МЕСЯЦ', 28), t, t0 + 0.05, x0, TOP + 30 + dy, a, ax=0, dur=0.3)
    rise(fr, text_sprite('ДО', BLACK, 56), t, t0 + 0.05, x0, TOP + 128 + dy, a, ax=0, dur=0.3)
    odometer(fr, '707', t, T0(20.44), x0 + 104 + 135, TOP + 86 + dy, BLACK, 150, a)
    rise(fr, text_sprite('ТЫС.', BLACK, 56), t, T0(21.08), x0 + 400, TOP + 104 + dy, a, ax=0, dur=0.3)
    rise(fr, text_sprite('СУМ', BLACK, 56, LRED), t, T0(21.32), x0 + 400, TOP + 168 + dy, a, ax=0, dur=0.3)

def xmark(r=26):
    k = ('xm', r)
    if k in _cache: return _cache[k]
    S = 4; n = r * 2 * S; im = Image.new('RGBA', (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([0, 0, n - 1, n - 1], fill=RED + (255,)); m = n * 0.3; wd = int(n * 0.11)
    d.line([(m, m), (n - m, n - m)], fill=(255, 255, 255, 255), width=wd); d.line([(n - m, m), (m, n - m)], fill=(255, 255, 255, 255), width=wd)
    im = im.resize((r * 2, r * 2), Image.LANCZOS); _cache[k] = im; return im
def check(r=26):
    k = ('chk', r)
    if k in _cache: return _cache[k]
    S = 4; n = r * 2 * S; im = Image.new('RGBA', (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([0, 0, n - 1, n - 1], fill=(40, 170, 90, 255))
    d.line([(n * 0.27, n * 0.52), (n * 0.44, n * 0.68), (n * 0.74, n * 0.34)], fill=(255, 255, 255, 255), width=int(n * 0.11), joint='curve')
    im = im.resize((r * 2, r * 2), Image.LANCZOS); _cache[k] = im; return im

def kNo(fr, t, t0, t1):
    w, h = 800, 280
    r = card_panel(fr, t, t0, t1, w, h)
    if not r: return
    a, dy, sc = r; x0 = CX - w / 2 + 48
    accent(fr, a, dy, h, w)
    rise(fr, pill('ЕСТЬ НЮАНСЫ', 28), t, t0 + 0.05, x0, TOP + 30 + dy, a, ax=0, dur=0.3)
    for i, (txt, ts) in enumerate([('МЕТАН', 23.16), ('ДИЗЕЛЬ', 23.68)]):
        y = TOP + 96 + i * 78 + dy; st = T0(ts)
        pop(fr, xmark(28), t, st, x0 + 28, y + 32, a, dur=0.3)
        rise(fr, text_sprite(txt, BLACK, 52), t, st + 0.03, x0 + 76, y, a, ax=0, dur=0.3)
        rise(fr, text_sprite('— деньги не вернут', BOLD, 32, (210, 210, 222)), t, T0(24.32), x0 + 76 + text_sprite(txt, BLACK, 52).width + 14, y + 18, a, ax=0, dur=0.3)

def kLic(fr, t, t0, t1):
    w, h = 800, 280
    r = card_panel(fr, t, t0, t1, w, h)
    if not r: return
    a, dy, sc = r; x0 = CX - w / 2 + 48
    accent(fr, a, dy, h, w)
    rise(fr, pill('ВОЗВРАТ ПОЛУЧАТ ТОЛЬКО', 28), t, t0 + 0.05, x0, TOP + 30 + dy, a, ax=0, dur=0.3)
    for i, (txt, ts) in enumerate([('САМОЗАНЯТЫЕ ИЛИ ИП', None), ('ТАКСИСТЫ — С ЛИЦЕНЗИЕЙ', 28.68)]):
        st = t0 + 0.05 if ts is None else T0(ts); y = TOP + 96 + i * 80 + dy
        pop(fr, check(28), t, st, x0 + 28, y + 32, a, dur=0.3)
        rise(fr, fit(txt, BLACK, 48, w - 96 - 76), t, st + 0.03, x0 + 76, y, a, ax=0, dur=0.3)

CARDS = [
    (0.12, T(4.92) - 0.05, kTitle),
    (T(8.76) + 0.03, T(14.40) - 0.05, kWho),
    (T(17.32) + 0.03, T(19.56) - 0.05, kHow),
    (T(19.56) + 0.03, T(22.24) - 0.05, k707),
    (T(22.24) + 0.03, T(24.84) - 0.05, kNo),
    (T(27.84) + 0.03, END - 0.05, kLic),
]
if __name__ == '__main__':
    for c in CARDS: print(f'{c[2].__name__:8s} {c[0]:6.2f}-{c[1]:6.2f}')
