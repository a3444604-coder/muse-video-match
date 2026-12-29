"""Extract actual displayed frames with source timestamps and candidate cuts."""
import argparse, csv, math, re, shutil, subprocess
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("video", type=Path)
p.add_argument("out", type=Path)
p.add_argument("--step", type=float, default=.5, help="seconds, 0 for every frame")
p.add_argument("--start", type=float, default=0)
p.add_argument("--end", type=float)
p.add_argument("--width", type=int, default=960)
a = p.parse_args()
end = a.end if a.end is not None else 1e10
if not a.video.is_file() or not all(map(math.isfinite,[a.start,end,a.step])) or not (0 <= a.start < end and a.step >= 0 and a.width >= 2):
    p.error("Check input, width, step and time range")
ff = shutil.which("ffmpeg")
if not ff:
    try:
        import imageio_ffmpeg
        ff = imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        p.error("Install FFmpeg or run python3 -m pip install imageio-ffmpeg")
a.out.mkdir(parents=True, exist_ok=False)
grid = f"gt(floor((t-{a.start}+0.000001)/{a.step}),floor((prev_t-{a.start}+0.000001)/{a.step}))" if a.step else "1"
clip = f"setpts=PTS-STARTPTS,trim=start={a.start}:end={end}"
scale = f"scale='min(iw,{a.width})':-2"
filters = (f"{clip},showinfo@source,"
           f"select='isnan(prev_t)+{grid}+gt(scene,0.28)',"
           "metadata=mode=print:key=lavfi.scene_score,showinfo@picked,"
           f"{scale}")
cmd = [ff,"-nostdin","-hide_banner","-i",str(a.video.resolve()),"-map","0:V:0",
       "-vf",filters,"-fps_mode","passthrough","-q:v","2",str(a.out/"%06d.jpg")]
rows, score, last = [], 0., None
with (a.out/"decode.log").open("w") as log:
    proc = subprocess.Popen(cmd,stderr=subprocess.PIPE,text=True,errors="replace")
    for line in proc.stderr:
        if "lavfi.scene_score=" in line:
            score = float(line.split("lavfi.scene_score=")[1])
        match = re.search(r"showinfo@(source|picked).*? n:\s*([0-9]+).*?pts_time:\s*(\S+)",line)
        if match:
            kind, n, t = match.groups()
            if kind == "source":
                last = t
                source_index = int(n)
            else:
                rows.append((f"{int(n)+1:06d}.jpg",t,score,int(score>.28)))
        elif "showinfo@" not in line and "Parsed_metadata" not in line:
            log.write(line)
    if proc.wait() or not rows or len(rows)!=len(list(a.out.glob("*.jpg"))):
        raise SystemExit("No complete sample. Check decode.log and time range.")
if last != rows[-1][1]:
    name = f"{len(rows)+1:06d}.jpg"
    # Select by decoded frame index to avoid rounding variable frame timestamps.
    tail = f"{clip},select='eq(n,{source_index})',{scale}"
    subprocess.run(cmd[:cmd.index("-vf")]+["-loglevel","error","-vf",tail,"-frames:v","1","-q:v","2",str(a.out/name)],check=True)
    if not (a.out/name).is_file():
        raise SystemExit("Missing last frame")
    rows.append((name,last,"",0))
with (a.out/"frames.csv").open("w",newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["file","seconds","scene_score","possible_cut"])
    writer.writerows(rows)
print(len(rows),"frames in",a.out)
