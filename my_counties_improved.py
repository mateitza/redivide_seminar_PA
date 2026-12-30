import bisect
import json
import time

from my_counties import BASE, BUCHAREST, MAX_AREA, read_data, unemployment

MIN_AREA = 8500.0
MAX_PASSES = 30
EPSILON = 1e-8


def deviation(sorted_rates):
    # The sum of distances from the median equals the difference between
    # the upper and lower halves, excluding the middle value for odd sizes.
    n = len(sorted_rates)
    return sum(sorted_rates[(n + 1) // 2:]) - sum(sorted_rates[:n // 2])


def connected_after_removal(members, removed, neighbors):
    remaining = members - {removed}
    if not remaining:
        return False
    start = min(remaining)
    seen = {start}
    stack = [start]
    while stack:
        u = stack.pop()
        for v in neighbors[u] & remaining - seen:
            seen.add(v)
            stack.append(v)
    return len(seen) == len(remaining)


def improve(groups, uats, neighbors):
    rates = {u: unemployment(row) for u, row in uats.items()}
    size = {u: float(row["area_km2"]) for u, row in uats.items()}
    owner = {u: name for name, members in groups.items() for u in members}
    areas = {name: sum(size[u] for u in members) for name, members in groups.items()}
    ordered = {name: sorted(rates[u] for u in members) for name, members in groups.items()}
    costs = {name: deviation(values) for name, values in ordered.items()}
    initial = sum(costs.values())
    moves = 0

    for pass_number in range(1, MAX_PASSES + 1):
        changed = 0
        for u in sorted(uats):
            if u == BUCHAREST:
                continue
            donor = owner[u]
            if areas[donor] - size[u] < MIN_AREA or len(groups[donor]) <= 1:
                continue
            recipients = sorted({owner[v] for v in neighbors[u]} - {donor, "București"})
            if not recipients:
                continue
            reduced = ordered[donor].copy()
            reduced.pop(bisect.bisect_left(reduced, rates[u]))
            donor_cost = deviation(reduced)
            options = []
            for recipient in recipients:
                if areas[recipient] + size[u] > MAX_AREA:
                    continue
                expanded = ordered[recipient].copy()
                bisect.insort(expanded, rates[u])
                recipient_cost = deviation(expanded)
                gain = costs[donor] + costs[recipient] - donor_cost - recipient_cost
                if gain > EPSILON:
                    options.append((gain, recipient, expanded, recipient_cost))
            if not options or not connected_after_removal(groups[donor], u, neighbors):
                continue
            _, recipient, expanded, recipient_cost = max(options, key=lambda x: (x[0], x[1]))
            groups[donor].remove(u)
            groups[recipient].add(u)
            owner[u] = recipient
            areas[donor] -= size[u]
            areas[recipient] += size[u]
            ordered[donor] = reduced
            ordered[recipient] = expanded
            costs[donor] = donor_cost
            costs[recipient] = recipient_cost
            moves += 1
            changed += 1
        if changed == 0:
            break

    return initial / len(uats), sum(costs.values()) / len(uats), moves, pass_number, areas


def main():
    start = time.perf_counter()
    uats, localities, neighbors = read_data()
    loc_to_uat = {sid: u for u, ids in localities.items() for sid in ids}
    source = json.loads((BASE / "maps/my_counties.json").read_text(encoding="utf-8"))
    groups = {name: {loc_to_uat[sid] for sid in ids} for name, ids in source.items()}
    assert groups["București"] == {BUCHAREST}
    assert sum(map(len, groups.values())) == len(uats)
    for name, members in groups.items():
        if name != "București":
            area = sum(float(uats[u]["area_km2"]) for u in members)
            assert MIN_AREA <= area <= MAX_AREA

    before, after, moves, passes, areas = improve(groups, uats, neighbors)
    result = {
        name: sorted(sid for u in members for sid in localities[u])
        for name, members in groups.items()
    }
    output = BASE / "maps/my_counties_improved.json"
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    non_capital = [area for name, area in areas.items() if name != "București"]
    print(f"Gap: {before:.4f} to {after:.4f} percentage points")
    print(f"Moves: {moves} | Passes: {passes}")
    print(f"Non-Bucharest area range: {min(non_capital):.1f}–{max(non_capital):.1f} km²")
    print(f"Runtime: {time.perf_counter() - start:.2f}s | Output: {output}")


if __name__ == "__main__":
    main()
