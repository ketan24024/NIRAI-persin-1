"""Duplicate and shared-scene check for the figshare set. Run from the NIRAI root: python scripts/audit_scenes.py"""
import collections, hashlib, re, sys
from pathlib import Path
sys.path.insert(0, "ai_engine")
from training.dedup import group_images
root = Path("ai_engine/data/working/figshare_sesame/owndataset1")
imgs = sorted(root.glob("*/images/*"))
by = collections.defaultdict(list)
for p in imgs:
    by[hashlib.sha256(p.read_bytes()).hexdigest()].append(p)
lab = lambda p: sorted((p.parent.parent/"labels"/(p.stem+".txt")).read_text().split("\n"))
dups = [v for v in by.values() if len(v) > 1]
print("unique images", len(by), "redundant files", len(imgs)-len(by))
print("dup sets with differing labels", sum(len({tuple(x for x in lab(p) if x) for p in v}) > 1 for v in dups))
print("dup sets spanning splits", sum(len({p.parts[-3] for p in v}) > 1 for v in dups))
print("dup sets spanning different source names", sum(len({p.name.split('.rf.')[0] for p in v}) > 1 for v in dups))
# near-duplicate scenes: up to 2 files per source photo, plus the whole existing set
reps = collections.defaultdict(list)
for v in by.values():
    reps[v[0].name.split(".rf.")[0]].append(v[0])
fig = [p for k in sorted(reps) for p in sorted(reps[k])[:1]]
import csv
rows = list(csv.DictReader(open("ai_engine/data/processed/v1/manifest.csv")))
key = next(c for c in rows[0] if "group" in c.lower())
first = {}
for r in rows:
    name = next(v for v in r.values() if "agri_" in v)
    first.setdefault(r[key], "agri_" + name.split("agri_")[1].split(".")[0])
old = [Path("ai_engine/data/raw/sesame_cc0") / (n + ".jpeg") for n in sorted(first.values())]
assert all(p.is_file() for p in old)
print("existing representatives", len(old), "figshare representatives", len(fig))
sys.stdout.flush()
g = group_images(fig + old)
names = [p.name.split(".rf.")[0] for p in fig]
comp = collections.defaultdict(set)
for i, n in enumerate(names): comp[g[i]].add(n)
print("figshare-only: groups among 270 source photos:")
# merge groups that share a source name
par = {n: n for n in names}
def f(x):
    while par[x] != x: par[x] = par[par[x]]; x = par[x]
    return x
for s in comp.values():
    s = list(s)
    for x in s[1:]: par[f(x)] = f(s[0])
print(" independent scenes", len({f(n) for n in names}))
cross = set(g[:len(fig)]) & set(g[len(fig):])
print("scene groups shared with existing Kaggle set", len(cross))
for c in list(cross)[:5]:
    print([fig[i].name[:40] for i in range(len(fig)) if g[i]==c][:3], [old[i].name for i in range(len(old)) if g[len(fig)+i]==c][:3])
