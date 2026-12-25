import json,subprocess,os,sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'/home/user/OpenMontage/projects/reel-1223f/work')
from timeline import shots,FPS
W='/home/user/OpenMontage/projects/reel-1223f/work'
SRC=os.environ.get('SRC','/home/user/OpenMontage/projects/reel-1223f/mez'); EXT=os.environ.get('EXT','mp4')
OUT=os.environ.get('OUT',W+'/raw')
os.makedirs(OUT,exist_ok=True); os.makedirs(W+'/trf',exist_ok=True)
SH=json.load(open(W+'/shake.json'))
PUSH={'C3075':0.04,'C3091':0.05,'C3097':0.06,'C3024':0.03,'C3057':0.03}
def job(k):
    T0,T1,c,s,kind=shots[k]; dur=T1-T0; nf=round(T1*FPS)-round(T0*FPS)
    f=f'{SRC}/{c}.{EXT}'; o=f'{OUT}/{k:02d}.mp4'
    if os.path.exists(o) and not os.environ.get('FORCE'): return
    w0=max(0,s-0.8); wd=dur+1.6; off=s-w0
    stab=True
    vf=['fps=50'] if stab else []
    if stab:
        trf=f'{W}/trf/{c}_{k}.trf'
        subprocess.run(['ffmpeg','-y','-v','error','-ss',f'{w0:.3f}','-t',f'{wd:.3f}','-i',f,'-vf',(vf[0]+',' if vf else '')+f'vidstabdetect=shakiness=8:accuracy=15:stepsize=6:result={trf}','-f','null','-'],check=True)
        sm=60 if kind=='broll' else 40
        vf.append(f'vidstabtransform=input={trf}:smoothing={sm}:optzoom=1:zoomspeed=0.1:interpol=bicubic')
    vf.append(f'trim=start={off:.3f}:duration={dur+0.2:.3f},setpts=PTS-STARTPTS,fps={FPS}')
    z=PUSH.get(c,0.0) if kind=='sync' else 0.025
    # smooth sub-pixel push-in (no integer size steps -> no jitter)
    vf.append("scale=w=-2:h=1920:flags=lanczos,crop=1080:1920")
    nfz=max(1,nf-1); Z=f"(1+{z}*in/{nfz})"
    vf.append(f"perspective=x0='W/2-W/2/{Z}':y0='H/2-H/2/{Z}':x1='W/2+W/2/{Z}':y1='H/2-H/2/{Z}':x2='W/2-W/2/{Z}':y2='H/2+H/2/{Z}':x3='W/2+W/2/{Z}':y3='H/2+H/2/{Z}':interpolation=cubic:eval=frame")
    vf.append('eq=contrast=1.03:saturation=1.06,cas=0.32,setsar=1,format=yuv420p')
    subprocess.run(['ffmpeg','-y','-v','error','-ss',f'{w0:.3f}','-t',f'{wd:.3f}','-i',f,'-an','-vf',','.join(vf),'-frames:v',str(nf),'-c:v','libx264','-preset','medium','-crf','10','-r',str(FPS),o],check=True)
    print(k,c,kind,'stab' if stab else '',nf,flush=True)
with ThreadPoolExecutor(3) as ex: list(ex.map(job,range(len(shots))))
