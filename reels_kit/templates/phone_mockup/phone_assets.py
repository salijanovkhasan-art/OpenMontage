from PIL import Image, ImageDraw, ImageFilter
import numpy as np
from edit import *
S = 3
def rr(d, box, r, **kw): d.rounded_rectangle([int(v * S) for v in box], int(r * S), **kw)
W3, H3 = 1080 * S, 1920 * S
im = Image.new('RGBA', (1080, 1920), (0, 0, 0, 0))
# shadow
sh = Image.new('L', (1080, 1920), 0); ImageDraw.Draw(sh).rounded_rectangle([BX + 6, BY + 30, BX + BW - 6, BY + BH + 30], 90, fill=200)
sh = sh.filter(ImageFilter.GaussianBlur(38)); shadow = Image.new('RGBA', (1080, 1920), (0, 0, 0, 0)); shadow.putalpha(sh)
big = Image.new('RGBA', (W3, H3), (0, 0, 0, 0)); d = ImageDraw.Draw(big)
# side buttons
for (x0, y0, x1, y1) in [(BX - 5, BY + 230, BX + 2, BY + 300), (BX - 5, BY + 330, BX + 2, BY + 430), (BX - 5, BY + 450, BX + 2, BY + 550), (BX + BW - 2, BY + 360, BX + BW + 5, BY + 520)]:
    rr(d, (x0, y0, x1, y1), 3, fill=(58, 58, 64, 255))
# body: outer titanium rim + inner black bezel
rr(d, (BX, BY, BX + BW, BY + BH), 86, fill=(120, 122, 130, 255))
rr(d, (BX + 3, BY + 3, BX + BW - 3, BY + BH - 3), 83, fill=(40, 41, 46, 255))
rr(d, (BX + 7, BY + 7, BX + BW - 7, BY + BH - 7), 79, fill=(6, 6, 8, 255))
# screen hole
rr(d, (SX, SY, SX + SW, SY + SH), 70, fill=(0, 0, 0, 0))
big = big.resize((1080, 1920), Image.LANCZOS)
# punch hole precisely (resize may leave semi-alpha): build alpha mask
hole = Image.new('L', (W3, H3), 0); ImageDraw.Draw(hole).rounded_rectangle([SX * S, SY * S, (SX + SW) * S, (SY + SH) * S], 70 * S, fill=255)
hole = hole.resize((1080, 1920), Image.LANCZOS)
a = np.array(big.getchannel('A')).astype(float) * (1 - np.array(hole) / 255.0)
big.putalpha(Image.fromarray(a.astype(np.uint8)))
# island covering the recording's island + rec dot
isl = Image.new('RGBA', (W3, H3), (0, 0, 0, 0)); di = ImageDraw.Draw(isl)
rr(di, (SX + 133, SY + 12, SX + 387, SY + 72), 30, fill=(0, 0, 0, 255))
isl = isl.resize((1080, 1920), Image.LANCZOS)
# subtle glass reflection on the bezel rim
out = Image.alpha_composite(shadow, big)
ao = np.array(out.getchannel('A')).astype(float) * (1 - np.array(hole) / 255.0); out.putalpha(Image.fromarray(ao.astype(np.uint8)))
out = Image.alpha_composite(out, isl)
out.save('phone_frame.png')
m = Image.new('L', (SW * S, SH * S), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, SW * S - 1, SH * S - 1], 70 * S, fill=255)
m.resize((SW, SH), Image.LANCZOS).save('screen_mask.png')
print('ok')
