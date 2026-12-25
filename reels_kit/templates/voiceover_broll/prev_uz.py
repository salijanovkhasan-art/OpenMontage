import sys, subprocess, io
from PIL import Image
from cards_uz import CARDS
out = sys.argv[1]; ts = [float(x) for x in sys.argv[2:]]; ims = []
for t in ts:
    b = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', 'base_uz.mp4', '-frames:v', '1', '-f', 'image2', '-c:v', 'png', '-'], capture_output=True).stdout
    fr = Image.open(io.BytesIO(b)).convert('RGBA')
    for t0, t1, fn in CARDS:
        if t0 - 0.05 <= t <= t1 + 0.05: fn(fr, t, t0, t1)
    ims.append(fr.convert('RGB').resize((360, 640)))
sheet = Image.new('RGB', (360 * len(ims), 640))
for i, im in enumerate(ims): sheet.paste(im, (360 * i, 0))
sheet.save(out)
