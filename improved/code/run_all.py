"""Recomputes the United States share of employment in the occupations at the highest risk of automation, 2019
(OECD Employment Outlook 2023, Figure 3.5), from the expert ratings drawn in the companion paper, O*NET 26.2 and the CPS.

  python3 code/run_all.py <inputs folder> [<output folder>]
"""
import collections, csv, gzip, io, os, random, re, sys, zipfile
import openpyxl, xlrd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import read_figures as rf

IN = sys.argv[1] if len(sys.argv) > 1 else sys.exit("usage: run_all.py <inputs folder> [<output folder>]")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out")
os.makedirs(OUT, exist_ok=True)
MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
NEED = ["companion.pdf", "db_26_2_text.zip", "census2010occ.xls", "onet_2010_to_2019.csv", "soc2019_structure.csv",
        "figure3-4.xlsx", "figure3-5.xlsx", "cps_employment_2019.csv"] + ["cps2019/%s19pub.dat.gz" % m for m in MONTHS]
missing = [f for f in NEED if not os.path.exists(os.path.join(IN, f))]
if missing:
    sys.exit("STOP: missing inputs: " + ", ".join(missing) + " (addresses in SOURCES.tsv)")
P = lambda f: os.path.join(IN, f)
checks = []


def check(name, ours, target, ok):
    checks.append((name, ours, target, "passed" if ok else "FAILED"))


# A. Average expert ratings, read off Figures 1 and 2 of the companion paper
fig1, fig2 = rf.ratings(P("companion.pdf"), 28), rf.ratings(P("companion.pdf"), 29)
rows = fig1 + fig2
rating = {r["item"]: r["mean"] for r in rows}
off = max(abs(r["mode"] - round(r["mode"])) for r in rows)
mid = max(abs((r["low"] + r["high"]) / 2 - r["mean"]) for r in rows if r["high"] is not None)
check("items read from Figures 1 and 2 (the paper: 98)", len(rating), 98, len(rating) == 98)
check("scale: largest distance of a mode from a whole number", "%.4f" % off, "under 0.02", off < 0.02)
check("scale: largest distance between the mean and the middle of its interval", "%.4f" % mid, "under 0.02", mid < 0.02)
halves = max(r["mean"] for r in fig1) < 2 <= min(r["mean"] for r in fig2)
check("Figure 1 below 2, Figure 2 at 2 or more", "%.2f / %.2f" % (max(r["mean"] for r in fig1), min(r["mean"] for r in fig2)), "2", halves)

# B. Items with an O*NET importance value
files = ["Skills", "Abilities", "Work Activities", "Knowledge"]
imp = {f: collections.defaultdict(dict) for f in files}        # file -> element -> occupation -> importance
with zipfile.ZipFile(P("db_26_2_text.zip")) as z:
    for f in files:
        name = [n for n in z.namelist() if n.endswith("/" + f + ".txt")][0]
        for r in csv.DictReader(io.TextIOWrapper(z.open(name), "utf-8"), delimiter="\t"):
            if r["Scale ID"] == "IM":
                imp[f][r["Element Name"]][r["O*NET-SOC Code"]] = float(r["Data Value"])
ALIAS = {"Provide Consultation and Advice": "Providing Consultation and Advice to Others"}
items, left_out = {}, []
for it in rating:
    src = [f for f in files if ALIAS.get(it, it) in imp[f]]
    if src:
        items[it] = imp[src[0]][ALIAS.get(it, it)]
    else:
        left_out.append(it)
check("items without an O*NET importance value, left out (the paper: 5 digital, 1 cramped work space)", len(left_out), 6, len(left_out) == 6)
used = {f: sum(1 for i in items if ALIAS.get(i, i) in imp[f] and f == next(g for g in files if ALIAS.get(i, i) in imp[g])) for f in files}
check("all 35 skills and all 52 abilities of O*NET are used", "%d, %d" % (used["Skills"], used["Abilities"]), "35, 52", (used["Skills"], used["Abilities"]) == (35, 52))

# C. Degree of automatability of each O*NET occupation
occs = sorted(set.intersection(*[set(v) for v in items.values()]))
dropped = sorted(set.union(*[set(v) for v in items.values()]) - set(occs))
check("O*NET occupations with all importance values / dropped", "%d / %d" % (len(occs), len(dropped)), "873 / 0", (len(occs), len(dropped)) == (873, 0))


def mean(v):
    v = list(v)
    return sum(v) / len(v)


def group(d, n):
    g = collections.defaultdict(list)
    for o, v in d.items():
        g[o[:n]].append(v)
    return {k: mean(v) for k, v in g.items()}


def degree(rate, standard=True):
    d = {}
    for o in occs:
        tot = sum(items[i][o] for i in items)
        d[o] = sum(rate[i] * items[i][o] for i in items) / tot if standard else sum(rate[i] * items[i][o] for i in items)
    return d


deg = degree(rating)
d2, d3 = group(deg, 2), group(deg, 4)
check("SOC 3-digit groups with a degree (bars in Figures A C.1 and A C.2: 95)", len(d3), 95, len(d3) == 95)

# F. Employment by SOC 3-digit group, CPS 2019
walk = collections.defaultdict(list)
with open(P("onet_2010_to_2019.csv"), encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        walk[r["O*NET-SOC 2010 Code"][:7]].append(r["O*NET-SOC 2019 Code"][:4])
sheet = xlrd.open_workbook(P("census2010occ.xls")).sheet_by_name("2010OccCodeList")
to_groups, fallback = {}, []
for i in range(sheet.nrows):
    c, s = (str(sheet.cell_value(i, j)).strip() for j in (2, 3))
    c = re.sub(r"\.0$", "", c)
    if not re.fullmatch(r"\d{3,4}", c) or not re.match(r"\d\d-", s):
        continue
    pat = re.sub(r"0$", "X", s) if s.endswith("0") else s
    pat = re.compile(pat.replace("X", r"\d"))
    hits = [g for k in walk if pat.fullmatch(k) for g in walk[k]]
    if not hits:
        fallback.append((c, s))
        hits = [s[:4]]
    to_groups[int(c)] = {g: n / len(hits) for g, n in collections.Counter(hits).items()}


def employment(months):
    emp, by_month, unknown = collections.Counter(), {}, collections.Counter()
    for m in months:
        total = 0.0
        with gzip.open(P("cps2019/%s19pub.dat.gz" % m), "rt", encoding="latin-1") as f:
            for line in f:
                if line[179:181].strip() not in ("1", "2"):
                    continue
                w, o = int(line[845:855]) / 1e4, int(line[859:863])
                total += w
                if o not in to_groups:
                    unknown[o] += w
                    continue
                for g, s in to_groups[o].items():
                    emp[g] += w * s
        by_month[m] = total
    return emp, by_month, unknown


emp, by_month, unknown = employment(MONTHS)
level = sum(by_month.values()) / 12
with open(P("cps_employment_2019.csv")) as f:        # BLS series LNU02000000, thousands, not seasonally adjusted
    bls = {MONTHS[int(r["observation_date"][5:7]) - 1]: float(r["LNU02000000"]) for r in csv.DictReader(f)}
gap = max(abs(by_month[m] / 1e3 - bls[m]) for m in MONTHS)
nogroup = {g: v for g, v in emp.items() if g not in d3}
check("CPS employment, each month of 2019: largest difference from the published monthly level, thousands (12-month means in brackets)", "%.2f (%.0f)" % (gap, level / 1e3), "at most 0.5 (%.0f)" % (sum(bls.values()) / 12), len(bls) == 12 and gap <= 0.5)
check("CPS employment without an occupation code of the list, or in a group without a degree", "%.4f / %.4f" % (sum(unknown.values()) / 12 / level, sum(nogroup.values()) / 12 / level), "0 / 0", not unknown and not nogroup)


# E and G. Top quartile and share
def top(d, n):
    return set(sorted(d, key=d.get, reverse=True)[:n])


def share(sel, e=None):
    e = e or emp
    return sum(e[g] for g in sel) / sum(e[g] for g in d3)


def xtile_count(n, q=0.75):
    """Number of values above Stata's percentile p75 when no two values are equal."""
    k = n * q
    return n - int(k) - 1 if k != int(k) else n - int(k)


N = xtile_count(len(d3))
best = top(d3, N)
main = share(best)
book = openpyxl.load_workbook(P("figure3-5.xlsx"), data_only=True)["g3-5"]
target = next(float(v) for r in book.iter_rows(values_only=True) if any(str(c).strip() in ("United States", "USA", "US") for c in r)
              for v in r if isinstance(v, (int, float)) and 0 < v < 1)
in_band = lambda x: abs(x / target - 1) <= 0.04
check("MAIN: share of US employment in the top quartile of occupations, percent (Figure 3.5)", "%.2f" % (100 * main), "%.2f" % (100 * target), in_band(main))
check("MAIN rounds to the same whole percent", round(100 * main), round(100 * target), round(100 * main) == round(100 * target))

# Second (1): 22 broad occupations against the data file of Figure 3.4
wb = openpyxl.load_workbook(P("figure3-4.xlsx"), data_only=True)
theirs2, name2 = {}, {}
for ws in wb:
    for r in ws.iter_rows(values_only=True):
        for a, b, c in zip(r, r[1:], r[2:]):
            if re.fullmatch(r"\d\d", str(a)) and isinstance(b, str) and isinstance(c, float) and 1 < c < 4:
                theirs2[str(a)], name2[str(a)] = c, b
diff2 = {k: d2[k] - theirs2[k] for k in theirs2}
worst2 = max(diff2, key=lambda k: abs(diff2[k]))
check("22 broad occupations: largest difference in degree (Figure 3.4 data file)", "%+.4f (%s)" % (diff2[worst2], name2[worst2]), "within 0.02", len(theirs2) == 22 and abs(diff2[worst2]) <= 0.02)
o1, o2 = sorted(theirs2, key=d2.get), sorted(theirs2, key=theirs2.get)
check("22 broad occupations: same order, places that agree", sum(a == b for a, b in zip(o1, o2)), 22, o1 == o2)

# Second (2): 95 detailed occupations against the bars of Figures A C.1 and A C.2
names = {}
with open(P("soc2019_structure.csv"), encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        if r["Minor Group"]:
            names[r["Minor Group"][:4]] = r["SOC or O*NET-SOC 2019 Title"].strip()
bars = [b for p in (55, 56) for b in rf.bars(P("companion.pdf"), p, 1.8, 2.7)[0]]
theirs3 = {}
for t, v in bars:
    stem = t.rstrip("\u2026. ").strip()
    hit = [g for g, n in names.items() if n == t] or [g for g, n in names.items() if n.startswith(stem)]
    if len(hit) != 1:
        check("bar label without one occupation group", t, len(hit), False)
        continue
    theirs3[hit[0]] = v
diff3 = {k: d3[k] - theirs3[k] for k in theirs3 if k in d3}
worst3 = max(diff3, key=lambda k: abs(diff3[k]))
check("95 detailed occupations: largest difference in degree (bars of Figures A C.1, A C.2)", "%+.4f (%s)" % (diff3[worst3], names[worst3]), "within 0.02", len(diff3) == 95 and abs(diff3[worst3]) <= 0.02)
b3 = top(theirs3, N)
check("top quartile: names shared with the %d longest bars of the paper" % N, len(best & b3), N, best == b3)

# Tests that must fail
low = set(sorted(d3, key=d3.get)[:N])
check("must miss: lowest quartile", "%.2f" % (100 * share(low)), "outside the band", not in_band(share(low)))
order = sorted(rating, key=rating.get)
rev = dict(zip(order, [rating[i] for i in reversed(order)]))
sr = share(top(group(degree(rev), 4), N))
check("must miss: ratings in reverse order", "%.2f" % (100 * sr), "outside the band", not in_band(sr))
random.seed(281)
IT = list(items)
gshare = {g: [mean(items[i][o] / sum(items[j][o] for j in IT) for o in occs if o[:4] == g) for i in IT] for g in d3}
two = {g: [mean(items[i][o] / sum(items[j][o] for j in IT) for o in occs if o[:2] == g) for i in IT] for g in d2}
hit = near = 0
same = []
for _ in range(1000):
    v = [rating[i] for i in IT]
    random.shuffle(v)
    t = top({g: sum(a * b for a, b in zip(v, s)) for g, s in gshare.items()}, N)
    hit += in_band(share(t))
    same.append(len(t & b3))
    near += all(abs(sum(a * b for a, b in zip(v, two[g])) - theirs2[g]) <= 0.02 for g in theirs2)
check("must miss: 1000 random orders of the ratings, share inside the band", "%.1f%%" % (hit / 10), "under 5%", hit < 50)
check("must miss: 1000 random orders, all 22 broad occupations within 0.02", near, 0, near == 0)
check("must miss: 1000 random orders, draws that share all %d names with the longest bars (in brackets: 20 or more names; most in one draw). Added by the second check" % N,
      "%d (%d; %d)" % (same.count(N), sum(x >= 20 for x in same), max(same)), 0, same.count(N) == 0)
gi = {g: {i: mean(items[i][o] for o in occs if o[:4] == g) for i in items} for g in d3}
# rounded to 2 decimals: two items drawn at 3.4999 stand in the paper's own box of items at 3.5 or more (Figure 2)
hr = {g for g in d3 if (lambda I: I and sum(round(rating[i], 2) >= 3.5 for i in I) / len(I) > 0.25)([i for i in items if gi[g][i] > 3])}
check("must miss: the companion's other definition (more than 25% of important items highly automatable)", "%.2f" % (100 * share(hr)), "below the band", bool(hr) and share(hr) < 0.96 * target)

# Variants, shown and never used
six = group(group(deg, 7), 4)
first = {g: sum(rating[i] * gi[g][i] for i in items) / sum(gi[g].values()) for g in d3}
raw = group(degree(rating, False), 4)
march = employment(["mar"])[0]
cum, by_workers = 0.0, set()
for g in sorted(d3, key=d3.get, reverse=True):
    if cum >= 0.25 * sum(emp[k] for k in d3):
        break
    cum += emp[g]
    by_workers.add(g)
variants = [("default", main), ("top 24 groups", share(top(d3, 24))), ("mean over 6-digit occupations first", share(top(six, N))),
            ("importance averaged over the group first", share(top(first, N))), ("importance not standardised", share(top(raw, N))),
            ("March 2019 only", share(best, march)), ("quartile of workers, not of occupations", share(by_workers))]

with open(os.path.join(OUT, "checks.txt"), "w") as f:
    for n, a, b, ok in checks:
        f.write("%s | ours %s | target %s | %s\n" % (n, a, b, ok))
    f.write("\nVariants (percent of US employment)\n")
    for n, v in variants:
        f.write("  %-45s %.2f%s\n" % (n, 100 * v, "" if in_band(v) else "  (outside the band)"))
    f.write("\nCensus occupation codes without a crosswalk line, kept in the group of the same three digits: %s\n" % (", ".join("%s (%s)" % x for x in fallback) or "none"))
    f.write("Census occupation codes split over several groups: %s\n" % (", ".join("%04d %s" % (c, dict((k, round(v, 2)) for k, v in g.items())) for c, g in sorted(to_groups.items()) if len(g) > 1) or "none"))
    f.write("Items left out: %s\n" % ", ".join(left_out))
with open(os.path.join(OUT, "occupations.tsv"), "w") as f:
    f.write("soc_2018_group\tname\tdegree\ttop_quartile\tus_employment_share_2019\n")
    for g in sorted(d3, key=d3.get, reverse=True):
        f.write("%s000\t%s\t%.4f\t%d\t%.5f\n" % (g, names[g], d3[g], g in best, emp[g] / sum(emp.values())))
print(open(os.path.join(OUT, "checks.txt")).read())
