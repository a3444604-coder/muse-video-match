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
p.add_argument('--look',type=Path,help='approved look image, enables strict role review')
p.add_argument('--source',type=Path,help='original motion video, required with --look')
a=p.parse_args()
if bool(a.look)!=bool(a.source):
    p.error('Supply both --look and --source for role replacement')
def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()
def fail(msg):
    raise SystemExit('未通过 / '+msg)
manifest=a.report.with_suffix('.review.json')
key=[digest(x) for x in (a.video,a.reference,a.samples/'frames.csv')]
with (a.samples/'frames.csv').open() as f:
    records=list(csv.DictReader(f))
times=[float(row['seconds']) for row in records]
if a.look:
    key.extend([digest(a.look),digest(a.source)])
    if key[0]==key[-1]: fail('提交的是原视频文件，不能作为换角成片')
    if key[1]==key[-2]: fail('主参考与换角图是同一文件，需单独提供新造型')
    for row in records:
        frame=(a.samples/row['file']).resolve()
        if frame.parent!=a.samples.resolve() or not frame.is_file(): fail('抽样图片缺失或路径异常')
        key.append(digest(frame))
if not times or times[0]>.05 or any(not 0<y-x<=.56 for x,y in zip(times,times[1:])):
    fail('请用完整视频按 0.5 秒或更密的间隔重新抽样')
headers=['秒','检查点','结论','观察依据']
if a.look:
    headers=['秒','检查点','结论','眉眼与眼距','脸型与下颌','鼻唇或其他可见依据']
if a.mode=='init':
    if manifest.exists() or a.report.exists(): fail('使用新的报告路径')
    events=set(float(t) for t in a.events.split(',') if t)
    if any(not math.isfinite(t) or t<0 or t>times[-1] for t in events): fail('事件超出范围')
    rows=[[f'{t:.6f}','关键动作' if t in events else '常规'] for t in sorted(set(times)|events)]
    if a.look:
        rows.insert(0,['LOOK','换角定妆图对主参考'])
    with a.report.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(headers)
        w.writerows([*row,'待检查']+['']*(len(headers)-3) for row in rows)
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
        if a.look:
            # Require concrete notes about at least two visible facial regions.
            notes={v.strip() for v in r[3:]}-{'','一致','通过','正常','合格','相似','看不清','不可见','无法判断','遮挡','无','-'}
            valid=len(r)==len(headers) and r[2]=='一致' and len(notes)>=2
            if len(r)==len(headers) and r[2]=='完全遮挡' and r[-1].strip():
                valid=1<i<len(rows)-1 and all(q[2:3]==['一致'] for q in [data[i],data[i+2]])
            if not valid: bad.append(r[0])
            continue
        valid=len(r)==4 and r[3].strip() and r[2]=='一致'
        if len(r)==4 and r[2]=='完全遮挡' and r[3].strip():
            valid=0<i<len(rows)-1 and all(q[2:3]==['一致'] for q in [data[i],data[i+2]])
        if not valid: bad.append(r[0])
    if bad: fail('需复核秒数 '+', '.join(bad))
    if a.look and len(data)>3 and len({tuple(r[3:]) for r in data[1:]})==1:
        fail('全部复核记录雷同，请实际看图并记录各时刻的可见特征')
    print('换角复核记录完整，仍需视觉判断' if a.look else '普通记录完整，未执行换角复核')
