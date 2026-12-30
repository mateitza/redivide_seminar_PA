import csv
import json
import sys
from collections import deque
from pathlib import Path

BASE = Path(__file__).resolve().parent
arg = sys.argv[1] if len(sys.argv) > 1 else "maps/my_counties.json"
map_path = Path(arg) if Path(arg).is_file() else BASE / "maps" / arg

with (BASE / "data" / "localities.csv").open(encoding="utf-8") as f:
    loc_to_uat = {int(r["siruta"]): int(r["uat_siruta"]) for r in csv.DictReader(f)}

with (BASE / "data" / "uats.csv").open(encoding="utf-8") as f:
    uat_pop = {int(r["uat_siruta"]): int(r["pop_2021"]) for r in csv.DictReader(f)}

with (BASE / "data" / "demographics.csv").open(encoding="utf-8") as f:
    loc_pop = {int(r["siruta"]): int(r["pop_2021"]) for r in csv.DictReader(f)}

with (BASE / "data" / "uat_neighbors.json").open(encoding="utf-8") as f:
    raw_nbrs = json.load(f)
adj = {
    int(u): {e["neighbor_siruta"] for e in edges if e["shared_border_km"] >= 2.0}
    for u, edges in raw_nbrs.items()
}

data = json.loads(map_path.read_text(encoding="utf-8"))
seen = []
empty = [name for name, ids in data.items() if not ids]
for ids in data.values():
    seen.extend(ids)

seen_set = set(seen)
all_ids = set(loc_to_uat)
missing = len(all_ids - seen_set)
duplicates = len(seen) - len(seen_set)
unknown = len(seen_set - all_ids)
is_valid = (len(empty) == 0 and missing == 0 and duplicates == 0 and unknown == 0)

print(f"File: {map_path.name} | Status: {'VALID' if is_valid else 'INVALID'}")
print(f"Counties: {len(data)} | Localities: {len(seen)} (missing={missing}, dup={duplicates}, unknown={unknown}, empty={len(empty)})")

uat_owners = {}
for cname, ids in data.items():
    for sid in ids:
        if sid in loc_to_uat:
            uat_owners.setdefault(loc_to_uat[sid], set()).add(cname)
split_uats = sum(1 for cs in uat_owners.values() if len(cs) > 1)

pops = []
disconnected = []
for cname, ids in data.items():
    if split_uats == 0 and all(sid in loc_to_uat for sid in ids):
        cuats = {loc_to_uat[sid] for sid in ids}
        pops.append(sum(uat_pop[u] for u in cuats))
        unvisited = set(cuats)
        comps = 0
        while unvisited:
            comps += 1
            q = deque([unvisited.pop()])
            while q:
                cur = q.popleft()
                for nb in adj[cur]:
                    if nb in unvisited:
                        unvisited.remove(nb)
                        q.append(nb)
        if comps > 1:
            disconnected.append((cname, comps))
    else:
        pops.append(sum(loc_pop.get(sid, 0) for sid in ids))

print(f"Split UATs: {split_uats}")
print(f"Population: min={min(pops):,}, max={max(pops):,}, avg={sum(pops) // len(pops):,}")
if split_uats == 0:
    print(f"Disconnected counties (shared_border_km >= 2.0): {disconnected}")
