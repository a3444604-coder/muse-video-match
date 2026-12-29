"""Make a local, self-contained framing and continuity viewer from sample.py folders."""
import argparse, base64, bisect, csv, json, math
from pathlib import Path

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('source',type=Path,help='source sample folder')
p.add_argument('out',type=Path,help='new private .html file')
p.add_argument('--render',type=Path,help='render sample folder')
p.add_argument('--ref',type=Path,nargs='+',default=[],help='main reference first, then optional alternates')
p.add_argument('--offset',type=float,default=0,help='target render second = source second + offset')
p.add_argument('--tolerance',type=float,default=.08,help='maximum time difference in seconds')
p.add_argument('--look',type=Path,help='fixed look panel for reviewing generated frames against the main reference')
a=p.parse_args()
if a.look and (not a.ref or a.render or a.offset):
    p.error('For --look, supply render samples as first argument, --ref and no --render or --offset')
if a.out.suffix.lower()!='.html' or not math.isfinite(a.offset) or not 0<=a.tolerance<math.inf:
    p.error('Check output extension, offset and tolerance')
def embed(file):
    data=file.read_bytes()
    if data.startswith(b'\xff\xd8\xff'): fmt='jpeg'
    elif data.startswith(b'\x89PNG\r\n\x1a\n'): fmt='png'
    elif data[:4]==b'RIFF' and data[8:12]==b'WEBP': fmt='webp'
    else: p.error('Use JPEG, PNG or WebP references')
    return 'data:image/'+fmt+';base64,'+base64.b64encode(data).decode()
def read(root):
    root=root.resolve()
    result=[]
    with (root/'frames.csv').open(encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f):
            file=(root/r['file']).resolve()
            t=float(r['seconds'])
            if file.parent!=root or not math.isfinite(t) or t<0 or (result and t<=result[-1][0]):
                p.error('Invalid frame path or non-increasing timestamp')
            result.append((t,file,int(r['possible_cut'])))
    if not result: p.error('Empty frame manifest')
    return result
source=read(a.source)
render=read(a.render) if a.render else []
times=[r[0] for r in render]
pairs=[]
for t,file,cut in source:
    goal=t+a.offset
    pos=bisect.bisect_left(times,goal)
    best=min(render[max(0,pos-1):pos+1],key=lambda r:abs(r[0]-goal),default=None)
    if best and abs(best[0]-goal)>a.tolerance+1e-9: best=None
    pairs.append([t,embed(file),cut,best[0] if best else None,embed(best[1]) if best else None])
payload=json.dumps([pairs,[embed(path) for path in a.ref],a.offset,bool(render),embed(a.look) if a.look else None],allow_nan=False)
page="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>镜头复核</title>
<style>
body{background:#12191f;color:#edf4ef;font:16px/1.6 system-ui;margin:3vh auto;padding:0 4vw;max-width:1240px}
small,output{color:#9ce5cc}h1{margin:4px 0;font-size:26px}nav,footer{display:flex;flex-wrap:wrap;gap:12px;align-items:center;margin:14px 0}
button,select{background:#24353f;border:1px solid #506371;border-radius:8px;padding:8px 14px;color:inherit;font:inherit;cursor:pointer}
main{display:flex;gap:1.5vw}article{flex:1;min-width:0}figure{position:relative;margin:auto;line-height:0;width:fit-content;max-width:100%}
img{max-height:61vh;max-width:100%;width:auto;height:auto}figcaption{line-height:1.6}input[type=range]{width:100%;accent-color:#93e2be}
.grid figure:after{content:'';position:absolute;inset:0;background:linear-gradient(90deg,#abffe780 1px,transparent 1px),linear-gradient(#abffe780 1px,transparent 1px);background-size:10% 10%;pointer-events:none}
[hidden]{display:none}p{color:#bccad1;font-size:14px}@media(max-width:650px){main{flex-wrap:wrap}article{flex:1 1 45%}#identity{flex-basis:100%}#identity img{max-height:20vh}}
</style>
<small>MUSE VIDEO MATCH　 /　 本地复核</small><h1>构图与角色对照</h1>
<nav><button id="prev">← 上一帧</button><button id="next">下一帧 →</button><select id="choice" aria-label="定妆照"></select><label><input type="checkbox" id="toggle" checked> 10% 网格</label><output id="counter"></output></nav>
<input type="range" id="seek" min="0" value="0" aria-label="抽样帧">
<main class="grid" id="view">
<article id="identity">定妆照<figure><img alt="角色参考" id="ref"></figure></article>
<article id="lookbox" hidden>换角定妆图<figure><img id="lookpic" alt="换角定妆图"></figure></article>
<article><div id="at"></div><figure><img alt="原片" id="source"></figure></article>
<article id="made"><div id="bt"></div><figure><img alt="成片" id="result"></figure></article></main>
<footer><output id="loc">移动指针查看画面坐标</output><span id="offset"></span></footer>
<p id="guide">每格占对应画面宽高的 10%。用原片核对动作和构图，用定妆照核对角色。左右键切换抽样帧。时间匹配只代表采样时刻接近，不能证明动作或角色一致。此页内含私人图像，请勿公开。</p>
<script>
const [frames,refs,shift,hasRender,look]=__DATA__, $=id=>document.getElementById(id), bar=$('seek');
$('identity').hidden=$('choice').hidden=!refs.length;$('made').hidden=!hasRender;
refs.forEach((v,i)=>$('choice').add(new Option(i?'辅助图 '+i:'主参考',i)));
$('choice').onchange=()=>$('ref').src=refs[$('choice').selectedIndex];if(refs.length)$('choice').onchange();
if(look){
 $('lookbox').hidden=false;$('lookpic').src=look;$('source').alt='生成画面';
 $('guide').textContent='分别对照主参考检查换角定妆图和每一帧。点击图片查看大图。若五官不清晰，标记无法判断。页面含私人图片，请勿公开。';
 $('toggle').checked=false;$('view').classList.remove('grid');
}
bar.max=frames.length-1;
function show(i){bar.value=Math.max(0,Math.min(i,frames.length-1));let [t,img,cut,r,pic]=frames[+bar.value];
$('counter').textContent=(+bar.value+1)+' / '+frames.length;
$('at').textContent=(look?'生成画面 ':'原片 ')+t.toFixed(3)+' s'+(cut?' · 疑似切镜':'');$('source').src=img;
$('bt').textContent=pic?'成片 '+r.toFixed(3)+' s':'无匹配帧';$('result').hidden=!pic;
if(pic)$('result').src=pic;else $('result').removeAttribute('src');
$('offset').textContent=hasRender?'时间偏移 '+shift+' s'+(pic?' · 采样误差 '+Math.round((r-t-shift)*1000)+' ms':''):''}
bar.oninput=()=>show(+bar.value);$('prev').onclick=()=>show(+bar.value-1);$('next').onclick=()=>show(+bar.value+1);
$('toggle').onchange=e=>$('view').classList.toggle('grid',e.target.checked);
document.onkeydown=e=>{if(zoom.open)return;if(['ArrowLeft','ArrowRight'].includes(e.key)&&e.target.tagName!='SELECT'){e.preventDefault();show(+bar.value+(e.key=='ArrowLeft'?-1:1))}};
document.querySelectorAll('img').forEach(im=>im.onpointermove=e=>{let b=im.getBoundingClientRect();$('loc').textContent=im.alt+'　横向 '+Math.round(100*(e.clientX-b.left)/b.width)+'%　纵向 '+Math.round(100*(e.clientY-b.top)/b.height)+'%'});
const zoom=document.createElement('dialog'),big=document.createElement('img');
big.style.cssText='max-height:88vh;max-width:90vw';zoom.append(big);document.body.append(zoom);
zoom.onclick=()=>zoom.close();document.querySelectorAll('main img').forEach(im=>im.onclick=()=>{big.src=im.src;zoom.showModal()});
show(0)</script></html>"""
with a.out.open('x',encoding='utf-8') as f:
    f.write(page.replace('__DATA__',payload))
print('Source:',len(source),'Matched:',sum(r[3] is not None for r in pairs),'References:',len(a.ref))
