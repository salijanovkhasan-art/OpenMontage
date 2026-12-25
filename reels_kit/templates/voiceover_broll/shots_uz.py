import subprocess, os
from edit_uz import *
os.makedirs('seg_uz', exist_ok=True); lst = []
TAGS = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']
def push(nf, z):
    Z = f"(1+{z}*in/{max(1, nf - 1)})"
    return (f"perspective=x0='W/2-W/2/{Z}':y0='H/2-H/2/{Z}':x1='W/2+W/2/{Z}':y1='H/2-H/2/{Z}':"
            f"x2='W/2-W/2/{Z}':y2='H/2+H/2/{Z}':x3='W/2+W/2/{Z}':y3='H/2+H/2/{Z}':interpolation=cubic:eval=frame")
FY = 800   # top of horizontal media (cards sit above)
for k, (kind, c, cin, s0, s1) in enumerate(SHOTS):
    t0, t1 = q(s0), q(s1); n = round((t1 - t0) * FPS)
    o = f'seg_uz/{k:02d}.mp4'; lst.append(o)
    if os.environ.get('REDO') and str(k) not in os.environ['REDO'].split(','):
        continue
    if kind in ('v', 'h', 'c'):
        inp = ['-ss', f'{cin:.3f}', '-i', SRC + c + '.mp4']
    else:
        inp = ['-loop', '1', '-framerate', str(FPS), '-i', ASSETS + c + '.png']
    g = 'eq=contrast=1.03:saturation=1.05'
    if kind == 'v':
        fc = f"[0:v]fps={FPS},scale=1080:1920:flags=lanczos,{push(n, 0.035)},{g},cas=0.2,setsar=1,format=yuv420p[o]"
    elif kind == 'c':   # v6: stove flame, cut away burned-in text (top) and side panel (right)
        fc = f"[0:v]fps={FPS},crop=480:853:8:390,scale=1080:1920:flags=lanczos,{push(n, 0.03)},{g},cas=0.3,setsar=1,format=yuv420p[o]"
    elif kind == 'p':   # p1: 1280x853 -> crop around the patch
        fc = f"[0:v]format=rgb24,crop=480:853:400:0,scale=1080:1920:flags=lanczos,{push(n, 0.06)},{g},setsar=1,format=yuv420p[o]"
    else:
        pre = f"fps={FPS}," if kind == 'h' else "format=rgb24,"
        fw, fh = 1080, 606
        fc = (f"[0:v]{pre}split[a][b];"
              f"[a]scale=-2:1920:flags=bilinear,crop=1080:1920,gblur=sigma=40,eq=brightness=-0.22:saturation=1.2,vignette=PI/4[bg];"
              f"[b]scale={round(fw*1.06)}:-2:flags=lanczos,crop={fw}:{fh},{push(n, 0.04)},{g},cas=0.25[fg];"
              f"[bg][fg]overlay=0:{FY},setsar=1,format=yuv420p[o]")
    subprocess.run(['ffmpeg', '-y', '-v', 'error'] + inp + ['-an', '-filter_complex', fc, '-map', '[o]', '-r', str(FPS),
                    '-frames:v', str(n), '-c:v', 'libx264', '-preset', 'medium', '-crf', '8', '-pix_fmt', 'yuv420p'] + TAGS + [o], check=True)
    print(k, kind, c, t0, t1, n, flush=True)
open('seg_uz/list.txt', 'w').write(''.join(f"file '{os.path.abspath(o)}'\n" for o in lst))
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', 'seg_uz/list.txt', '-c', 'copy', 'base_uz.mp4'], check=True)
