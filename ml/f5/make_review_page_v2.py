"""Review page v2: starts from an exported f5_labels CSV, fills unlabelled photos from their
labelled neighbours in the same folder ("suggested"), and marks single photos whose label differs
from both neighbours ("check"). Usage: make_review_page_v2.py scan.json labels.csv out.html"""
import csv, json, re, sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
scan = json.loads(Path(sys.argv[1]).read_text())
rows = list(csv.DictReader(open(sys.argv[2])))
by = defaultdict(list)
for r in rows: by[r["folder"]].append(r)
seed = {}
for f, rs in by.items():
    rs.sort(key=lambda r: r["file"])
    lab = {i: r["class"] for i, r in enumerate(rs) if r["class"] not in ("discard", "unlabelled")}
    for i, r in enumerate(rs):
        pj = max((j for j in lab if j < i), default=None); nj = min((j for j in lab if j > i), default=None)
        pc, nc = lab.get(pj), lab.get(nj)
        key = f + "/" + r["file"]
        if r["class"] == "discard":
            seed[key] = {"cls": "", "drop": True}
        elif r["class"] == "unlabelled":
            if pc and nc and pc == nc: s, why = pc, "suggested: both neighbours are " + pc
            elif pc or nc:
                s = pc if (nj is None or (pj is not None and i - pj <= nj - i)) else nc
                why = "suggested from the closest labelled neighbour: please check"
            else: s, why = "", "no labelled neighbour: please set"
            seed[key] = {"cls": s, "drop": False, "tag": "suggested", "why": why}
        else:
            t = {"cls": r["class"], "drop": False}
            if pc and nc and pc == nc and r["class"] != pc:
                t.update(tag="check", why=f"labelled {r['class']}, both neighbours are {pc}")
            seed[key] = t
gen = (Path(__file__).parent / "make_review_page.py").read_text()
html = gen[gen.index('html = r"""') + 11: gen.index('"""\nout.write_text')]
html = html.replace('const KEY = "f5review_v1";', 'const KEY = "f5review_v2";')
html = html.replace("let st = {folders:{}, photos:{}};", "const SEED = __SEED__;\nlet st = {folders:{}, photos:JSON.parse(JSON.stringify(SEED))};")
html = html.replace('<h1>F5 photo review: guiding blocks</h1>', '<h1>F5 photo review v2: check the suggestions</h1>')
html = html.replace('<div class="muted">1) Set each folder',
  '<div class="muted"><b>v2:</b> starts from your exported labels. <span style="background:#f1c40f;padding:0 4px">suggested</span> = was unlabelled, filled from its neighbours. <span style="background:#e67e22;color:#fff;padding:0 4px">check</span> = label differs from both neighbours. Use <b>Show only suggested &amp; check</b>, fix what is wrong, then Export. Everything else stays as you had it.<br>1) Set each folder')
html = html.replace('(p.dup?\'<span class="badge dup">dup</span>\':"") +',
  '(p.dup?\'<span class="badge dup">dup</span>\':"") + (SEED[id(p)]&&SEED[id(p)].tag ? `<span class="badge" title="${SEED[id(p)].why}" style="top:auto;bottom:40px;background:${SEED[id(p)].tag==="check"?"#e67e22":"#f1c40f"};color:${SEED[id(p)].tag==="check"?"#fff":"#000"}">${SEED[id(p)].tag}</span>` : "") +')
html = html.replace('d.className = "ph" + ((p.broken||p.blurry||p.dup) ? " flag" : "");',
  'd.className = "ph" + ((SEED[id(p)]&&SEED[id(p)].tag) ? " flag" : "");')
html = html.replace('<button id="flag">Show only flagged</button>', '<button id="flag">Show only suggested &amp; check</button>')
html = html.replace('[p.broken&&"broken",p.blurry&&"blurry",p.dup&&"dup"]', '[p.broken&&"broken",p.blurry&&"blurry",p.dup&&"dup",SEED[id(p)]&&SEED[id(p)].tag]')
html = html.replace('st = {folders:{},photos:{}}; save(); location.reload();', 'st = {folders:{},photos:JSON.parse(JSON.stringify(SEED))}; save(); location.reload();')
out = html.replace("__SCAN__", json.dumps(scan)).replace("__SEED__", json.dumps(seed))
Path(sys.argv[3]).write_text(out)
tags = [v.get("tag") for v in seed.values()]
print("wrote", sys.argv[3], "suggested", tags.count("suggested"), "check", tags.count("check"))
