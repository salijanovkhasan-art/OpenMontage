import sys,os,subprocess,numpy as np
sys.path.insert(0,'/home/user/OpenMontage/projects/reel-1223f/work')
from PIL import Image
from cards import CARDS,END,FPS,WW,HH
from timeline import aud
W='/home/user/OpenMontage/projects/reel-1223f/work'
BASE=os.environ.get('BASE',W+'/base.mp4'); OUT=sys.argv[1]
AS=os.environ.get('ASRC','/home/user/OpenMontage/projects/reel-1223f/mez'); AEXT=os.environ.get('AEXT','mp4')
ONLY=[float(x) for x in os.environ.get('ONLY','').split(',') if x]
N=int(round(END*FPS))
if ONLY:
    for tt in ONLY:
        fr=Image.open(subprocess.run(['ffmpeg','-v','error','-ss',str(tt),'-i',BASE,'-frames:v','1','-f','image2pipe','-vcodec','png','-'],capture_output=True).stdout and '/dev/null') if False else None
        raw=subprocess.run(['ffmpeg','-v','error','-ss',f'{tt:.3f}','-i',BASE,'-frames:v','1','-f','rawvideo','-pix_fmt','rgba','-'],capture_output=True).stdout
        fr=Image.frombuffer('RGBA',(WW,HH),raw,'raw','RGBA',0,1).copy()
        for t0,t1,fn in CARDS:
            if t0<=tt<=t1: fn(fr,tt,t0,t1)
        fr.convert('RGB').save(f'{OUT}_{tt:05.2f}.jpg',quality=88)
    sys.exit()
# audio graph
inp=[];fl=[]
for k,(T,c,i,o,n) in enumerate(aud):
    inp+=['-ss',f'{i:.3f}','-t',f'{o-i:.3f}','-i',f'{AS}/{c}.{AEXT}']
    vo=c in('C3117','C3118','C3119','FIX2')
    chain=f'[{k+1}:a]pan=mono|c0=0.5*c0+0.5*c1,highpass=f=80,'+('afftdn=nf=-40,' if not vo else 'afftdn=nf=-50,')+ \
          f'loudnorm=I=-16:TP=-2:LRA=7,afade=t=in:d=0.03,afade=t=out:st={o-i-0.06:.3f}:d=0.06,adelay={int(T*1000)}:all=1[a{k}]'
    fl.append(chain)
MUS=os.environ.get('MUSIC','')
if MUS:
    MOFF=float(os.environ.get('MOFF','2.0'))
    inp+=['-ss',str(MOFF),'-i',MUS]; mi=len(aud)+1
    mix=''.join(f'[a{k}]' for k in range(len(aud)))+f'amix=inputs={len(aud)}:normalize=0,apad,atrim=0:{END:.3f},asplit=2[vox][vsc];'+ \
        f'[{mi}:a]aformat=channel_layouts=stereo,atrim=0:{END:.3f},asetpts=PTS-STARTPTS,loudnorm=I=-25:TP=-4:LRA=11,afade=t=in:d=0.4,afade=t=out:st={END-1.4:.3f}:d=1.4[mus];'+ \
        '[vsc]aformat=channel_layouts=stereo[vsc2];[mus][vsc2]sidechaincompress=threshold=0.025:ratio=4:attack=20:release=380[mduck];'+ \
        f'[vox]aformat=channel_layouts=stereo[vox2];[vox2][mduck]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=9,afade=t=out:st={END-0.35:.3f}:d=0.35,aresample=48000[aout]'
else:
    mix=''.join(f'[a{k}]' for k in range(len(aud)))+f'amix=inputs={len(aud)}:normalize=0,apad,atrim=0:{END:.3f},aformat=channel_layouts=stereo,loudnorm=I=-14:TP=-1.5:LRA=9,afade=t=out:st={END-0.35:.3f}:d=0.35,aresample=48000[aout]'
fl.append(mix)
dec=subprocess.Popen(['ffmpeg','-v','error','-i',BASE,'-frames:v',str(N),'-f','rawvideo','-pix_fmt','rgba','-'],stdout=subprocess.PIPE)
enc=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgba','-s',f'{WW}x{HH}','-r',str(FPS),'-i','-']+inp+
    ['-filter_complex',';'.join(fl),'-map','0:v','-map','[aout]','-vf',f'fade=t=out:st={END-0.35:.3f}:d=0.35,format=yuv420p',
     '-c:v','libx264','-preset','slow','-crf','15','-profile:v','high','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
     '-c:a','aac','-b:a','192k','-movflags','+faststart','-t',f'{END:.3f}',OUT],stdin=subprocess.PIPE)
sz=WW*HH*4
for f in range(N):
    raw=dec.stdout.read(sz)
    if len(raw)<sz: raw=last
    last=raw; t=f/FPS
    act=[c for c in CARDS if c[0]<=t<=c[1]]
    if act:
        fr=Image.frombuffer('RGBA',(WW,HH),raw,'raw','RGBA',0,1).copy()
        for t0,t1,fn in act: fn(fr,t,t0,t1)
        raw=fr.tobytes()
    enc.stdin.write(raw)
enc.stdin.close(); enc.wait(); print('done',OUT)
