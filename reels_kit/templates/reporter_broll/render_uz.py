import subprocess, sys, os, numpy as np
from PIL import Image
from cards_uz import CARDS, WW, HH
from edit_uz import END, FPS, SRC, PIECES, REP
BASE = 'base_uz.mp4'; N = round(END * FPS); OUT = sys.argv[1]
def active(t): return [c for c in CARDS if c[0] - 0.05 <= t <= c[1] + 0.05]
ONLY = [float(x) for x in os.environ.get('ONLY', '').split(',') if x]
(a0, a1), = PIECES
pre = 'pan=mono|c0=0.5*c0+0.5*c1,highpass=f=70'
afc = (f'[2:a]atrim={a0:.3f}:{a1:.3f},asetpts=PTS-STARTPTS,{pre},loudnorm=I=-14:TP=-1.5:LRA=9,volume=1.5dB,alimiter=limit=0.84:level=disabled,'
       f'afade=t=out:st={END - 0.3:.3f}:d=0.3,aresample=48000,aformat=channel_layouts=stereo[aout]')
# cards are rendered as a separate transparent layer; the base picture (reporter included) is never converted to RGB
fc = (f'[1:v]format=rgba,scale=out_color_matrix=bt709:out_range=tv,format=yuva420p[ov];'
      f'[0:v][ov]overlay=0:0:format=yuv420:eof_action=pass,fade=t=out:st={END - 0.3:.3f}:d=0.3:color=black[v]')
enc = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-i', BASE,
    '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{WW}x{HH}', '-r', str(FPS), '-i', '-',
    '-i', SRC + REP + '.mp4', '-filter_complex', fc + ';' + afc, '-map', '[v]', '-map', '[aout]',
    '-c:v', 'libx264', '-preset', 'slow', '-tune', 'film', '-crf', '9', '-profile:v', 'high', '-pix_fmt', 'yuv420p',
    '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
    '-c:a', 'aac', '-b:a', '192k', '-t', f'{END:.3f}', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
blank = bytes(WW * HH * 4)
for i in range(N):
    t = i / FPS; cs = active(t)
    if cs:
        fr = Image.new('RGBA', (WW, HH), (0, 0, 0, 0))
        for t0, t1, fn in cs: fn(fr, t, t0, t1)
        enc.stdin.write(fr.tobytes())
    else:
        enc.stdin.write(blank)
enc.stdin.close(); enc.wait(); print('done', OUT)
