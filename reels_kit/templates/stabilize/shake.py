import subprocess,numpy as np,cv2,json,sys,glob,os
M='/home/user/OpenMontage/projects/reel-1223f/mez'
out={}
W,H=180,320
for f in sorted(glob.glob(M+'/C3*.mp4')):
    b=os.path.basename(f)[:-4]
    p=subprocess.Popen(['ffmpeg','-v','error','-i',f,'-vf',f'fps=25,scale={W}:{H},format=gray','-f','rawvideo','-'],stdout=subprocess.PIPE)
    raw=p.stdout.read(); fr=np.frombuffer(raw,np.uint8).reshape(-1,H,W).astype(np.float32)
    if len(fr)<10: continue
    win=cv2.createHanningWindow((W,H),cv2.CV_32F)
    d=[cv2.phaseCorrelate(fr[i],fr[i+1],win)[0] for i in range(len(fr)-1)]
    d=np.array(d)  # px per frame at 180 wide
    # jitter: deviation from 0.5s moving average
    k=13; pad=np.pad(d,((k//2,k//2),(0,0)),mode='edge')
    sm=np.array([pad[i:i+k].mean(0) for i in range(len(d))])
    jit=np.linalg.norm(d-sm,axis=1); spd=np.linalg.norm(sm,axis=1)
    L=int(2.5*25)
    best=None
    for s in range(0,max(1,len(d)-L+1),5):
        sc=jit[s:s+L].mean()+0.15*np.abs(np.diff(sm[s:s+L],axis=0)).sum(1).mean()*10
        if best is None or sc<best[0]: best=(sc,s/25)
    out[b]={'jit_mean':float(jit.mean()),'best_score':float(best[0]),'best_t':best[1],'speed':float(spd.mean()),'dur':len(fr)/25}
    print(b,round(jit.mean(),3),round(best[0],3),best[1],round(spd.mean(),2),flush=True)
json.dump(out,open('/home/user/OpenMontage/projects/reel-1223f/work/shake.json','w'),indent=0)
