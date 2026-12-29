"""Interpolate a 30 fps CFR clip at original speed. Input must have constant cadence."""
import sys,subprocess as sp,shutil,argparse
from pathlib import Path
local=Path(sys.prefix)/'vision'
if local.exists(): sys.path.insert(0,str(local))
import cv2 as cv,numpy as np
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('source')
p.add_argument('out',type=Path)
a=p.parse_args()
ff=shutil.which('ffmpeg')
if not ff:
    import imageio_ffmpeg
    ff=imageio_ffmpeg.get_ffmpeg_exe()
cv.setNumThreads(3)
cap=cv.VideoCapture(a.source)
if not cap.isOpened() or abs(cap.get(cv.CAP_PROP_FPS)-30)>.001 or a.out.exists():
    p.error("Require 30 fps input and unused output path")
ok,prev=cap.read()
if not ok: p.error('Cannot decode')
h,w=prev.shape[:2]
size=(max(48,w//3),max(48,h//3))
def gray(frame):
    return cv.cvtColor(cv.resize(frame,size,interpolation=cv.INTER_AREA),cv.COLOR_BGR2GRAY)
flow=cv.DISOpticalFlow_create(1)
grid=np.indices((size[1],size[0]),dtype=np.float32)[::-1].transpose(1,2,0).copy()
scale=np.array([w/size[0],h/size[1]],np.float32)
def warp(im,d):
    mid=grid-.5*d
    d=cv.remap(d,mid,None,cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
    coords=(grid-.5*d+.5)*scale-.5
    return cv.remap(im,cv.resize(coords,(w,h)),None,cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
cmd=[ff,'-nostdin','-n','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{w}x{h}','-r','60','-i','pipe:0','-i',a.source,'-map','0:v','-map','1:a?','-c:a','copy','-c:v','libx264','-pix_fmt','yuv420p','-crf','16','-threads','3','-preset','veryfast','-movflags','+faststart',str(a.out)]
g=gray(prev)
n=1
with sp.Popen(cmd,stdin=sp.PIPE) as enc:
    enc.stdin.write(prev)
    while True:
        ok,cur=cap.read()
        if not ok: break
        k=gray(cur)
        if cv.mean(cv.absdiff(g,k))[0]>35:
            mid=prev
        else:
            left=warp(prev,flow.calc(g,k,None))
            right=warp(cur,flow.calc(k,g,None))
            mid=cv.addWeighted(left,.5,right,.5,0)
        enc.stdin.write(mid)
        enc.stdin.write(cur)
        prev,g=cur,k
        n+=1
        if n%50==0: print(n,flush=True)
    enc.stdin.write(prev)
if enc.returncode or n!=round(cap.get(cv.CAP_PROP_FRAME_COUNT)):
    raise SystemExit('Incomplete encode, do not deliver')
print(n,'->',n*2)
