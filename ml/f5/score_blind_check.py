"""Score the blind check: agreement between blind labels and current labels.
Usage: python3 score_blind_check.py <Dataset path> <f5_blind_answers.csv>"""
import csv, sys, os, math, collections
root, ans = sys.argv[1], sys.argv[2]
key = {r["blind_id"]: r for r in csv.DictReader(open(os.path.join(root, "f5_blind_key.csv")))}
a = {r["blind_id"]: r for r in csv.DictReader(open(ans)) if r["label"]}
def wilson(k, n, z=1.96):
    if n == 0: return (0, 0)
    p = k / n; d = 1 + z*z/n; c = (p + z*z/(2*n)) / d; h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / d
    return (max(0, c-h), min(1, c+h))
ids = [i for i in key if i in a]
print(f"Answered {len(ids)}/{len(key)}")
agree = [i for i in ids if a[i]["label"] == key[i]["current_label"]]
disc = [i for i in ids if a[i]["label"] == "discard"]
lo, hi = wilson(len(agree), len(ids))
print(f"Agreement: {len(agree)}/{len(ids)} = {len(agree)/max(1,len(ids)):.0%}  (95% range {lo:.0%}-{hi:.0%})")
print(f"Marked discard: {len(disc)}")
print("\nPer current label:")
for c in sorted({key[i]['current_label'] for i in ids}):
    g = [i for i in ids if key[i]["current_label"] == c]; k = sum(a[i]["label"] == c for i in g); lo, hi = wilson(k, len(g))
    print(f"  {c:15} {k}/{len(g)} agree ({lo:.0%}-{hi:.0%})  blind said: {dict(collections.Counter(a[i]['label'] for i in g))}")
print("\nEdge-only flagged:", sum(a[i]["edge_only"] == "1" for i in ids))
print("\nDisagreements:")
for i in ids:
    if a[i]["label"] != key[i]["current_label"]:
        print(f"  {i} {key[i]['file']}: current={key[i]['current_label']} blind={a[i]['label']} edge={a[i]['edge_only']}")
