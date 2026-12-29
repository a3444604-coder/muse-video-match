"""Create or verify a visual review checklist. Does not identify people or score faces."""
import argparse,csv,hashlib,json,math
from pathlib import Path

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('mode',choices=['init','check'])
p.add_argument('video',type=Path)
p.add_argument('reference',type=Path)
p.add_argument('samples',type=Path,help='sample.py output for this render')
p.add_argument('report',type=Path)
p.add_argument('--events',default='',help='additional timestamps in seconds, comma separated at init')
a=p.parse_args()
def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()
def fail(msg):
    raise SystemExit('未通过 / '+msg)
manifest=a.report.with_suffix('.review.json')
key=[digest(x) for x in (a.video,a.reference,a.samples/'frames.csv')]
with (a.samples/'frames.csv').open() as f:
    times=[float(row['seconds']) for row in csv.DictReader(f)]
if not times or times[0]>.05 or any(not 0<y-x<=.56 for x,y in zip(times,times[1:])):
    fail('请用完整视频按 0.5 秒或更密的间隔重新抽样')
headers=['秒','检查点','结论','观察依据']
if a.mode=='init':
    if manifest.exists() or a.report.exists(): fail('使用新的报告路径')
    events=set(float(t) for t in a.events.split(',') if t)
    if any(not math.isfinite(t) or t<0 or t>times[-1] for t in events): fail('事件超出范围')
    rows=[[f'{t:.6f}','关键动作' if t in events else '常规'] for t in sorted(set(times)|events)]
    with a.report.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(headers)
        w.writerows([*row,'待检查',''] for row in rows)
    manifest.write_text(json.dumps([key,rows],ensure_ascii=False))
    print('待检查',len(rows))
else:
    old,rows=json.loads(manifest.read_text())
    if key!=old: fail('成片、定妆照或采样已变化，请重新复核')
    with a.report.open(encoding='utf-8-sig',newline='') as f:
        data=list(csv.reader(f))
    if not data or data[0]!=headers or [r[:2] for r in data[1:]]!=rows: fail('检查点不完整或已修改')
    bad=[]
    for i,r in enumerate(data[1:]):
        valid=len(r)==4 and r[3].strip() and r[2]=='一致'
        if len(r)==4 and r[2]=='完全遮挡' and r[3].strip():
            valid=0<i<len(rows)-1 and all(q[2:3]==['一致'] for q in [data[i],data[i+2]])
        if not valid: bad.append(r[0])
    if bad: fail('需复核秒数 '+', '.join(bad))
    print('抽样复核记录通过，不代表逐帧身份保证')
