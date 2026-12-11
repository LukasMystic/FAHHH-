"""Blind label check for F5.

Picks N random photos per class (fixed seed), copies them to Dataset/f5_blind/
with neutral names (b01.jpg ...) so the current label can't be seen, writes the
answer key separately, and builds Dataset/f5_blind_check.html.

Usage: python3 make_blind_check.py <Dataset path> [per_class=15] [seed=7]
Score with: python3 score_blind_check.py <Dataset path> <exported csv>
"""
import csv, os, random, shutil, sys, json

root = sys.argv[1]
per = int(sys.argv[2]) if len(sys.argv) > 2 else 15
seed = int(sys.argv[3]) if len(sys.argv) > 3 else 7
src = os.path.join(root, "F5_sorted")
rows = list(csv.DictReader(open(os.path.join(src, "manifest.csv"))))
rng = random.Random(seed)
classes = ["line_block", "plain_floor", "warning_block", "train_crossing"]
pick = []
for c in classes:
    pick += rng.sample([r for r in rows if r["class"] == c], per)
rng.shuffle(pick)

out = os.path.join(root, "f5_blind")
os.makedirs(out, exist_ok=True)
with open(os.path.join(root, "f5_blind_key.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["blind_id", "split", "current_label", "file"])
    for i, r in enumerate(pick, 1):
        bid = f"b{i:02d}"
        shutil.copyfile(os.path.join(src, r["file"]), os.path.join(out, bid + ".jpg"))
        w.writerow([bid, r["split"], r["class"], r["file"]])
ids = [f"b{i:02d}" for i in range(1, len(pick) + 1)]

html = """<!doctype html><html><head><meta charset="utf-8"><title>F5 blind label check</title>
<style>
body{font-family:-apple-system,system-ui,sans-serif;margin:0;background:#f4f4f2;color:#222}
header{padding:12px 20px;background:#fff;border-bottom:1px solid #ddd;display:flex;gap:16px;align-items:center;flex-wrap:wrap}
main{display:flex;gap:20px;padding:20px;align-items:flex-start}
#imgwrap{position:relative}
#img{width:640px;max-width:60vw;border-radius:6px;display:block}
#line{position:absolute;left:0;right:0;border-top:2px dashed rgba(255,255,255,.8)}
.panel{background:#fff;padding:16px;border-radius:8px;min-width:280px}
button{font-size:15px;padding:10px 12px;margin:4px 0;width:100%;border:1px solid #bbb;border-radius:6px;background:#fafafa;cursor:pointer;text-align:left}
button.sel{background:#2d6cdf;color:#fff;border-color:#2d6cdf}
.row{display:flex;gap:8px}.row button{width:auto;flex:1;text-align:center}
small{color:#666}
</style></head><body>
<header><b>F5 blind label check</b><span id="prog"></span>
<button style="width:auto" onclick="exportCsv()">Export CSV</button>
<small>Keys: 1 line · 2 warning · 3 plain · 4 crossing · 5 discard · E edge-only · ←/→ move</small></header>
<main><div id="imgwrap"><img id="img"><div id="line"></div></div>
<div class="panel">
<div><b id="bid"></b></div>
<p><small>Rule: label what is physically on the floor <b>below the dashed line</b> (lower 60%).
Junction: warning if dots are clearly visible there. Discard if you can't tell.</small></p>
<div id="opts"></div>
<p><label><input type="checkbox" id="edge"> Block is only at the left/right edge (E)</label></p>
<div class="row"><button onclick="go(-1)">← Prev</button><button onclick="go(1)">Next →</button></div>
</div></main>
<script>
const IDS=__IDS__, KEY='f5blind_v1';
const OPTS=[['line_block','1 Line block'],['warning_block','2 Warning block'],['plain_floor','3 Plain floor'],['train_crossing','4 Train crossing'],['discard','5 Discard / can\\'t tell']];
let st={}; try{st=JSON.parse(localStorage.getItem(KEY)||'{}')}catch(e){}
let i=0; const save=()=>{try{localStorage.setItem(KEY,JSON.stringify(st))}catch(e){}};
function render(){const id=IDS[i]; const a=st[id]||{};
 document.getElementById('img').src='f5_blind/'+id+'.jpg'; document.getElementById('bid').textContent=id+'  ('+(i+1)+'/'+IDS.length+')';
 document.getElementById('opts').innerHTML=OPTS.map(o=>`<button class="${a.label===o[0]?'sel':''}" onclick="setL('${o[0]}')">${o[1]}</button>`).join('');
 document.getElementById('edge').checked=!!a.edge;
 const done=IDS.filter(x=>st[x]&&st[x].label).length; document.getElementById('prog').textContent=done+' / '+IDS.length+' labelled';}
const img=document.getElementById('img'); img.onload=()=>{document.getElementById('line').style.top=(img.clientHeight*0.4)+'px'};
function setL(l){const id=IDS[i]; st[id]=Object.assign(st[id]||{}, {label:l}); save(); if(i<IDS.length-1)i++; render();}
function go(d){i=Math.max(0,Math.min(IDS.length-1,i+d)); render();}
document.getElementById('edge').onchange=e=>{const id=IDS[i]; st[id]=Object.assign(st[id]||{}, {edge:e.target.checked}); save(); render();};
document.onkeydown=e=>{const k=e.key.toLowerCase(); if('12345'.includes(k)&&k.length===1)setL(OPTS[+k-1][0]);
 else if(k==='e'){const id=IDS[i]; st[id]=Object.assign(st[id]||{}, {edge:!(st[id]&&st[id].edge)}); save(); render();}
 else if(k==='arrowright')go(1); else if(k==='arrowleft')go(-1);};
function exportCsv(){const lines=['blind_id,label,edge_only'].concat(IDS.map(id=>`${id},${(st[id]&&st[id].label)||''},${st[id]&&st[id].edge?1:0}`));
 const a=document.createElement('a'); a.href=URL.createObjectURL(new Blob([lines.join('\\n')+'\\n'],{type:'text/csv'})); a.download='f5_blind_answers.csv'; a.click();}
render();
</script></body></html>"""
open(os.path.join(root, "f5_blind_check.html"), "w").write(html.replace("__IDS__", json.dumps(ids)))
print(f"{len(ids)} photos -> {out}; page -> f5_blind_check.html; key -> f5_blind_key.csv (don't open before labelling)")
