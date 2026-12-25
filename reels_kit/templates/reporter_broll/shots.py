import subprocess, os
from edit import *
os.makedirs('seg', exist_ok=True); lst = []
TAGS = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']
def push(nf, z):
    Z = f"(1+{z}*in/{max(1, nf - 1)})"
    return (f"perspective=x0='W/2-W/2/{Z}':y0='H/2-H/2/{Z}':x1='W/2+W/2/{Z}':y1='H/2-H/2/{Z}':"
            f"x2='W/2-W/2/{Z}':y2='H/2+H/2/{Z}':x3='W/2+W/2/{Z}':y3='H/2+H/2/{Z}':interpolation=cubic:eval=frame")
for k, (c, cin, s0, s1) in enumerate(SHOTS):
    t0, t1 = q(T(s0)), q(T(s1)); n = round((t1 - t0) * FPS)
    o = f'seg/{k:02d}.mp4'; lst.append(o)
    if c.startswith('rep'):
        inn = s0; vf = 'scale=1080:1920:flags=lanczos,setsar=1'          # reporter: picture untouched, only scaled
    else:
        inn = cin
        vf = f"fps={FPS},scale=1080:1920:flags=lanczos,{push(n, 0.035)},eq=contrast=1.03:saturation=1.05,cas=0.2,setsar=1,format=yuv420p"
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', f'{inn:.3f}', '-i', SRC + c + '.mp4', '-an', '-vf', vf, '-r', str(FPS),
                    '-frames:v', str(n), '-c:v', 'libx264', '-preset', 'medium', '-qp', '0', '-pix_fmt', 'yuv420p'] + TAGS + [o], check=True)
    print(k, c, t0, t1, n, flush=True)
open('seg/list.txt', 'w').write(''.join(f"file '{os.path.abspath(o)}'\n" for o in lst))
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', 'seg/list.txt', '-c', 'copy', 'base.mp4'], check=True)
