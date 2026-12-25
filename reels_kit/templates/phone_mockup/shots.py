import subprocess, os
from edit import *
os.makedirs('seg', exist_ok=True)
TAGS = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']
ENC = ['-c:v', 'libx264', '-preset', 'medium', '-qp', '0', '-pix_fmt', 'yuv420p'] + TAGS
def nfr(a, b): return round(b * FPS) - round(a * FPS)
def push(nf, z):
    Z = f"(1+{z}*in/{max(1, nf - 1)})"
    return (f"perspective=x0='W/2-W/2/{Z}':y0='H/2-H/2/{Z}':x1='W/2+W/2/{Z}':y1='H/2-H/2/{Z}':"
            f"x2='W/2-W/2/{Z}':y2='H/2+H/2/{Z}':x3='W/2+W/2/{Z}':y3='H/2+H/2/{Z}':interpolation=cubic:eval=frame")
items = sorted([('b',) + b for b in BROLL] + [('p',) + p for p in PHONES], key=lambda x: x[3] if x[0] == 'b' else x[1])
lst = []
for k, it in enumerate(items):
    o = f'seg/{k:02d}.mp4'; lst.append(o)
    if it[0] == 'b':
        _, s, i0, o0, o1 = it; nf = nfr(o0, o1); dur = nf / FPS
        pre = 'delogo=x=582:y=294:w=86:h=86,' if s == 'v3' else ''
        vf = (f'{pre}fps={FPS},scale=1080:1920:flags=lanczos,{push(nf, 0.045)},'
              f'eq=contrast=1.03:saturation=1.06,cas=0.25,setsar=1,format=yuv420p')
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', f'{i0:.3f}', '-t', f'{dur + 0.3:.3f}', '-i', SRC + s + '.mp4', '-an',
                        '-vf', vf, '-frames:v', str(nf), '-r', str(FPS)] + ENC + [o], check=True)
    else:
        _, p0, p1, (bs, bi), pcs = it; nf = nfr(p0, p1); D = nf / FPS
        last = abs(p1 - END) < 1e-6
        inp = ['-ss', f'{bi:.3f}', '-t', f'{D * 0.5 + 0.5:.3f}', '-i', SRC + bs + '.mp4',
               '-loop', '1', '-i', 'screen_mask.png', '-loop', '1', '-i', 'phone_frame.png']
        fc = [f'[0:v]setpts=2*(PTS-STARTPTS),fps={FPS},scale=1080:1920:flags=bicubic,gblur=sigma=34,'
              f'eq=brightness=-0.20:saturation=1.35,vignette=PI/4,trim=end_frame={nf},format=yuv420p[bg]']
        cat = []
        for j, (s, a, b, c0, c1) in enumerate(pcs):
            n = nfr(c0, c1); f = (c1 - c0) / (b - a)
            inp += ['-ss', f'{a:.3f}', '-t', f'{b - a + 0.2:.3f}', '-i', SRC + s + '.mp4']
            fc.append(f'[{3 + j}:v]setpts=(PTS-STARTPTS)*{f:.5f},fps={FPS},scale={SW}:{SH}:flags=lanczos,setsar=1,'
                      f'trim=end_frame={n},setpts=PTS-STARTPTS,format=yuv420p[c{j}]')
            cat.append(f'[c{j}]')
        fc.append(''.join(cat) + f'concat=n={len(cat)}:v=1:a=0,format=yuva420p[sc0]')
        fc.append(f'[1:v]format=gray,trim=end_frame={nf}[m]')
        fc.append('[sc0][m]alphamerge[sc]')
        fc.append(f'[2:v]trim=end_frame={nf},format=rgba[fr]')
        ent = f"if(lt(t,0.5),1500*pow(1-t/0.5,3),0)"
        ext = "0" if last else f"if(gt(t,{D - 0.3:.4f}),1500*pow((t-{D - 0.3:.4f})/0.3,3),0)"
        dy = f"({ent}+{ext})"
        fc.append(f"[bg][sc]overlay=x={SX}:y='{SY}+{dy}':format=yuv420:eval=frame[b1]")
        fc.append(f"[b1][fr]overlay=x=0:y='{dy}':format=yuv420:eval=frame,setsar=1,format=yuv420p[v]")
        subprocess.run(['ffmpeg', '-y', '-v', 'error'] + inp + ['-filter_complex', ';'.join(fc), '-map', '[v]', '-an',
                        '-frames:v', str(nf), '-r', str(FPS)] + ENC + [o], check=True)
    print(k, it[0], it[1] if it[0] == 'b' else 'phone', flush=True)
open('seg/list.txt', 'w').write(''.join(f"file '{os.path.abspath(o)}'\n" for o in lst))
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', 'seg/list.txt', '-c', 'copy', 'base.mp4'], check=True)
