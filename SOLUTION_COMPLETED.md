## Student Solution — Unemployment-Based County Redistricting

- **Student:** Spatareanu Matei-Andrei (Group 144)
- **Counties (K):** 15
- **Granularity:** UAT-level (3,181 UATs), expanded to 13,750 locality IDs
- **Generator scripts:** [my_counties.py](my_counties.py) and [my_counties_improved.py](my_counties_improved.py)
- **Output map:** [maps/my_counties_improved.json](maps/my_counties_improved.json)

### 1. Approach & Algorithm

**Algorithm:** Bottom-up agglomerative clustering with an area penalty, followed by local border search.

**How it works**

1. Keep Bucharest as its own county and start with each of the other 3,180 UATs as a separate group.
2. Build the neighbor graph using shared borders of at least 2 km.
3. Merge adjacent groups using a cost based on the increase in squared deviations of UAT unemployment rates from their group mean. Add an area penalty to discourage oversized groups. A priority queue selects the next merge.
4. Stop when 14 groups remain outside Bucharest. Reject merges that would exceed 34,000 km².
5. Improve the borders by trying to move individual UATs into adjacent counties. Accept a move when it reduces the total absolute distance from the county medians, keeps both counties within the area limits and leaves the donor connected.
6. Expand each UAT to its locality IDs and write the map as JSON.

**Complexity & runtime:** Let V be the number of UATs, E the number of neighbor edges, M the number of heap entries offered during merging, and P the number of local-search passes. Heap operations take O(M log M) time. Updating group membership and neighbors adds work as groups grow. A conservative bound for the local search is O(PV(V + E)), including connectivity checks and updates to sorted rate lists. On the tested computer, the first generator took about 0.22 seconds and the improvement took about 1.58 seconds. These times depend on the computer.

**Why this choice:** Fifteen counties allow a direct comparison with the CCIR proposal. Whole UATs preserve existing local administrative units. Merging neighbors groups similar unemployment rates geographically, and local search can correct some early border choices.

Run from the project root using Python 3

```bash
python my_counties.py
python my_counties_improved.py
python check_map.py maps/my_counties_improved.json
```

### 2. Optimization Criteria & Data Used

- `data/uats.csv` supplies active and unemployed population counts. Each UAT's rate is 100 × unemployed / active. Each UAT has equal weight in the gap metric. A county-wide unemployment rate, if needed, is calculated from the summed counts.
- `data/uats.csv` also supplies UAT areas. The 14 counties outside Bucharest are constrained to 8,500–34,000 km² during border search. Population is reported for comparison and is not an optimization target.
- `data/uat_neighbors.json` supplies shared-border lengths. Only borders of at least 2 km are used for connectivity.
- `data/localities.csv` supplies the locality IDs belonging to each UAT.

The area penalty encourages balanced sizes. The algorithm does not explicitly optimize river crossings, mountains, road links or geometric compactness.

### 3. Results & Key Metrics

- **Validity:** VALID — 15 counties, 13,750 localities, 0 missing, 0 duplicates, 0 unknown IDs, 0 empty counties and 0 split UATs.
- **Population (2021):** min = 525,284, max = 3,070,082, average = 1,270,254 (rounded down).
- **Contiguity:** 0 disconnected counties using the 2 km shared-border threshold.
- **Area:** 11,270.1–25,610.8 km² across the 14 counties outside Bucharest.
- **Border search:** 433 accepted moves over 8 passes, including the final pass with no accepted moves.

The gap is the mean absolute distance, in percentage points, between each UAT's unemployment rate and the median UAT rate in its county. Lower values indicate more similar rates within counties.

| Map | Counties | Gap (percentage points) |
|---|---:|---:|
| Current counties | 42 | 5.2928 |
| CCIR proposal | 15 | 5.3933 |
| Divide and conquer | 16 | 5.4868 |
| Greedy example | 16 | 5.5341 |
| Dynamic programming | 16 | 5.4227 |
| Initial clustering | 15 | 4.7010 |
| Clustering + border search | 15 | **4.1969** |

### 4. Map Previews

**Generated County Map**

![Improved counties](images/my_counties.png)

**Comparison with Current Counties**

![Improved and current counties](images/my_counties_compare_current.png)

**Comparison with CCIR**

![Improved and CCIR counties](images/my_counties_compare_ccir.png)

### 5. Comparison & Trade-offs

The improved map has a gap of 4.1969 percentage points, compared with 5.3933 for CCIR. Both maps have 15 counties, making this the closest comparison by county count. The current map and the three examples use different county counts.

The improved borders are more irregular in places. Similar unemployment rates can occur along winding boundaries. The map also has a wide population range because population balance was not a goal. County names are based on the current county contributing the most area to each initial group and are retained during border search.

The search stops when a pass finds no improving single-UAT move, or when the pass limit is reached. This does not guarantee a globally optimal map. Whole-UAT connectivity is checked in the neighbor graph, so small geographic exclaves may still appear in the rendered map.
