import csv
import heapq
import json
import statistics
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent
BUCHAREST = 179132
TARGET = 14
MAX_AREA = 34000.0


def read_data():
    with (BASE / "data/uats.csv").open(encoding="utf-8") as f:
        uats = {int(r["uat_siruta"]): r for r in csv.DictReader(f)}
    with (BASE / "data/localities.csv").open(encoding="utf-8") as f:
        localities = {}
        for r in csv.DictReader(f):
            localities.setdefault(int(r["uat_siruta"]), []).append(int(r["siruta"]))
    with (BASE / "data/uat_neighbors.json").open(encoding="utf-8") as f:
        raw = json.load(f)
    neighbors = {
        int(u): {e["neighbor_siruta"] for e in edges if e["shared_border_km"] >= 2.0}
        for u, edges in raw.items()
    }
    return uats, localities, neighbors


def unemployment(row):
    active = int(row["active_pop_2021"])
    return 100 * int(row["unemployed_pop_2021"]) / active if active else 0.0


def merge_regions(uats, neighbors):
    # Each region stores its UATs, area, sum of UAT rates and adjacent regions.
    # A heap chooses the adjacent pair with the smallest increase in squared
    # deviations from the region mean (Ward's merge cost), plus an area penalty.
    regions = {}
    for u, row in uats.items():
        if u == BUCHAREST:
            continue
        regions[u] = {
            "members": {u},
            "area": float(row["area_km2"]),
            "rate_sum": unemployment(row),
            "neighbors": set(neighbors[u]) - {BUCHAREST},
        }
    heap = []

    def offer(a, b):
        if a > b:
            a, b = b, a
        first, second = regions[a], regions[b]
        if first["area"] + second["area"] > MAX_AREA:
            return
        n, m = len(first["members"]), len(second["members"])
        difference = first["rate_sum"] / n - second["rate_sum"] / m
        cost = n * m / (n + m) * difference ** 2 + 20.0 * ((first["area"] + second["area"]) / 1000) ** 2
        heapq.heappush(heap, (cost, a, b))

    for a in sorted(regions):
        for b in sorted(regions[a]["neighbors"]):
            if a < b:
                offer(a, b)

    next_id = max(uats) + 1
    while len(regions) > TARGET and heap:
        _, a, b = heapq.heappop(heap)
        if a not in regions or b not in regions:
            continue
        first, second = regions.pop(a), regions.pop(b)
        adjacent = (first["neighbors"] | second["neighbors"]) - {a, b}
        merged = {
            "members": first["members"] | second["members"],
            "area": first["area"] + second["area"],
            "rate_sum": first["rate_sum"] + second["rate_sum"],
            "neighbors": adjacent,
        }
        new = next_id
        next_id += 1
        regions[new] = merged
        for other in sorted(adjacent):
            regions[other]["neighbors"].difference_update({a, b})
            regions[other]["neighbors"].add(new)
            offer(new, other)

    if len(regions) != TARGET:
        raise RuntimeError(f"Area cap prevented merging to {TARGET} regions: {len(regions)} remain")
    return [region["members"] for _, region in sorted(regions.items())]


def build_map(groups, uats, localities):
    result = {"București": sorted(localities[BUCHAREST])}
    for group in groups:
        # Name the region after the current county contributing most area.
        area_by_name = {}
        for u in sorted(group):
            row = uats[u]
            name = row["county_name"]
            area_by_name[name] = area_by_name.get(name, 0) + float(row["area_km2"])
        base_name = min(area_by_name, key=lambda name: (-area_by_name[name], name))
        name = base_name
        suffix = 2
        while name in result:
            name = f"{base_name} {suffix}"
            suffix += 1
        result[name] = sorted(s for u in group for s in localities[u])
    return result


def main():
    start = time.perf_counter()
    uats, localities, neighbors = read_data()
    groups = merge_regions(uats, neighbors)
    result = build_map(groups, uats, localities)
    output = BASE / "maps/my_counties.json"
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    all_groups = groups + [{BUCHAREST}]
    rates = [[unemployment(uats[u]) for u in sorted(group)] for group in all_groups]
    gap = sum(sum(abs(r - statistics.median(values)) for r in values) for values in rates) / len(uats)
    areas = [sum(float(uats[u]["area_km2"]) for u in group) for group in groups]
    print(f"Counties: {len(result)} | Mean absolute gap: {gap:.4f} percentage points")
    print(f"Non-Bucharest area range: {min(areas):.1f}–{max(areas):.1f} km²")
    print(f"Runtime: {time.perf_counter() - start:.2f}s | Output: {output}")


if __name__ == "__main__":
    main()
