"""Conservative SDR luma sharpening with optional upscaling. Never synthesize a face."""
import argparse, shutil, subprocess, tempfile
from pathlib import Path

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('source',type=Path)
p.add_argument('out',type=Path)
p.add_argument('--strength',type=float,default=.38)
p.add_argument('--min-side',type=int,choices=[0,1080],default=0)
a=p.parse_args()
if not a.source.is_file() or a.out.exists() or a.out.suffix.lower()!='.mp4' or not 0<a.strength<=.65:
    p.error('Use an existing source, a new MP4 destination and strength in (0,0.65]')
ff=shutil.which('ffmpeg')
if not ff:
    import imageio_ffmpeg
    ff=imageio_ffmpeg.get_ffmpeg_exe()
filters=[]
if a.min_side:
    filters.append("scale=w='if(lte(iw,ih),max(1080,iw),-2)':h='if(gt(iw,ih),max(1080,ih),-2)':flags=lanczos")
filters.append(f'unsharp=5:5:{a.strength}:5:5:0')
with tempfile.TemporaryDirectory(dir=a.out.parent) as tmp:
    dest=Path(tmp)/'video.mp4'
    subprocess.run([ff,'-nostdin','-loglevel','error','-xerror','-i',str(a.source.resolve()),
        '-map','0:V:0','-map','0:a?','-vf',','.join(filters),'-fps_mode','passthrough',
        '-c:v','libx264','-preset','veryfast','-threads','4','-crf','15','-pix_fmt','yuv420p',
        '-c:a','copy','-movflags','+faststart',str(dest)],check=True)
    dest.replace(a.out)
