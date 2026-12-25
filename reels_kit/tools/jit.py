import subprocess, sys, numpy as np
f=sys.argv[1]; W,H=270,480
raw=subprocess.run(['ffmpeg','-v','error','-i',f,'-vf',f'scale={W}:{H}:flags=area,format=gray','-f','rawvideo','-'],capture_output=True).stdout
fr=np.frombuffer(raw,np.uint8).reshape(-1,H,W).astype(np.float32)
win=np.outer(np.hanning(H),np.hanning(W))
def sh(a,b):
    A=np.fft.fft2((a-a.mean())*win); B=np.fft.fft2((b-b.mean())*win)
    R=A*np.conj(B); R/=np.abs(R)+1e-9; r=np.real(np.fft.ifft2(R))
    y,x=np.unravel_index(np.argmax(r),r.shape)
    # subpixel parabola
    def sp(c,m,p): d=(m-2*c+p); return 0 if d==0 else 0.5*(m-p)/d
    dy=sp(r[y,x],r[(y-1)%H,x],r[(y+1)%H,x]); dx=sp(r[y,x],r[y,(x-1)%W],r[y,(x+1)%W])
    y=y+dy; x=x+dx
    if y>H/2: y-=H
    if x>W/2: x-=W
    return x,y,r.max()
d=np.array([sh(fr[i+1],fr[i]) for i in range(len(fr)-1)])
np.save(sys.argv[2],d)
