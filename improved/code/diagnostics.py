"""Diagnostics after the miss: they explain, they replace nothing. Run by hand: python3 code/diagnostics.py <inputs folder> [<output folder>]"""
import contextlib, io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
with contextlib.redirect_stdout(io.StringIO()):
    from run_all import *


def deg_shift(shift, power=1, cut=None):
    d = {}
    for o in occs:
        w = {i: (items[i][o] - shift) ** power if cut is None or items[i][o] >= cut else 0 for i in items}
        d[o] = sum(rating[i] * w[i] for i in items) / sum(w.values())
    return d


def deg_item_standard():
    """Importance of each item divided by its sum over occupations first, then each occupation's weights divided by their sum."""
    tot = {i: sum(items[i].values()) for i in items}
    d = {}
    for o in occs:
        w = {i: items[i][o] / tot[i] for i in items}
        d[o] = sum(rating[i] * w[i] for i in items) / sum(w.values())
    return d


def deg_important():
    """Only items above 3, the paper's own mark of an important item; occupations with no such item are left out."""
    d = {}
    for o in occs:
        w = {i: items[i][o] for i in items if items[i][o] > 3}
        if w:
            d[o] = sum(rating[i] * w[i] for i in w) / sum(w.values())
    return d


def compare(label, d):
    a, b = group(d, 2), group(d, 4)
    e2 = max(abs(a[k] - theirs2[k]) for k in theirs2)
    e3 = max(abs(b[k] - theirs3[k]) for k in theirs3)
    s2 = sum(x == y for x, y in zip(sorted(theirs2, key=a.get), sorted(theirs2, key=theirs2.get)))
    t = top(b, N)
    return "%-58s 22 groups: max diff %.4f, places %d | 95 groups: max diff %.4f | top %d names %d | US share %.2f" % (label, e2, s2, e3, N, len(t & b3), 100 * share(t))


L = ["Degree of automatability under other readings of 'importance' (diagnostic)"]
L.append(compare("as frozen: importance 1 to 5, divided by its sum", deg))
L.append(compare("importance less 1 (0 to 4), divided by its sum", deg_shift(1)))
L.append(compare("importance made to sum to one for each item, then as frozen", deg_item_standard()))
L.append(compare("only items with importance above 3", deg_important()))
L.append("")
ra, rb = ({g: i for i, g in enumerate(sorted(x, key=x.get))} for x in ({g: d3[g] for g in theirs3}, theirs3))
n = len(ra)
L.append("Rank correlation of our 95 degrees with the bars of the paper: %.3f" % (1 - 6 * sum((ra[g] - rb[g]) ** 2 for g in ra) / (n * (n * n - 1))))
ra, rb = ({g: i for i, g in enumerate(sorted(x, key=x.get))} for x in ({g: d2[g] for g in theirs2}, theirs2))
n = len(ra)
L.append("Rank correlation of our 22 degrees with the data file of Figure 3.4: %.3f; range ours %.2f to %.2f, theirs %.2f to %.2f" % (1 - 6 * sum((ra[g] - rb[g]) ** 2 for g in ra) / (n * (n * n - 1)), min(d2.values()), max(d2.values()), min(theirs2.values()), max(theirs2.values())))
L.append("US share with the paper's own ranking (bars) in place of ours: top %d %.2f, top 24 %.2f" % (N, 100 * share(b3), 100 * share(top(theirs3, 24))))
L.append("Groups in the top quartile, in the paper's order, with our degree, their share of US employment in percent and the running sum")
run = 0
for g in sorted(theirs3, key=theirs3.get, reverse=True)[:27]:
    s = 100 * share({g})
    run += s
    L.append("  %-5s %-62s ours %.3f  %5.2f  %6.2f" % (g, names[g][:62], d3[g], s, run))
L.append("")
L.append("US share of the same %d groups for other populations of the CPS (12 months of 2019)" % N)
pops = {"unweighted persons": lambda l: True, "ages 16 to 64": lambda l: int(l[121:123]) <= 64, "employees only (class of worker 1 to 5)": lambda l: l[431:433].strip() in "12345"}
tot = {k: collections.Counter() for k in pops}
for m in MONTHS:
    with gzip.open(P("cps2019/%s19pub.dat.gz" % m), "rt", encoding="latin-1") as f:
        for l in f:
            if l[179:181].strip() in ("1", "2"):
                for k, ok in pops.items():
                    if ok(l):
                        for g, s in to_groups[int(l[859:863])].items():
                            tot[k][g] += s * (1 if k.startswith("unw") else int(l[845:855]))
for k in pops:
    L.append("  %-45s %.2f" % (k, 100 * share(best, tot[k])))
L.append("  %-45s %.2f" % ("ages 16 and over, as frozen", 100 * main))

# Added by the second check, after the result was seen
soc10 = {}
for i in range(sheet.nrows):
    c, s = (re.sub(r"\.0$", "", str(sheet.cell_value(i, j)).strip()) for j in (2, 3))
    if re.fullmatch(r"\d{3,4}", c) and re.match(r"\d\d-", s):
        soc10[int(c)] = s[:4]
old = collections.Counter()
for m in MONTHS:
    with gzip.open(P("cps2019/%s19pub.dat.gz" % m), "rt", encoding="latin-1") as f:
        for l in f:
            if l[179:181].strip() in ("1", "2"):
                old[soc10[int(l[859:863])]] += int(l[845:855])
L += ["", "Occupation codes: the same %d groups with the SOC 2010 group of each Census code, no crosswalk to SOC 2018" % N,
      "  US share %.2f; material moving workers %.2f percent of employment in place of %.2f (stock clerks moved into this group in SOC 2018)" % (100 * share(best, old), 100 * share({"53-7"}, old), 100 * share({"53-7"}))]
page = rf.fitz.open(P("companion.pdf"))[36]
area = max((d["rect"] for d in page.get_drawings() if d["type"] == "f" and d["fill"] and 0.9 < min(d["fill"]) and max(d["fill"]) < 0.95),
           key=lambda r: r.height)        # the other grey box is the legend


def heights(colour):
    """Bars of Figure 5 from left to right, in percent (axis from 0 to 35)."""
    out = []
    for d in page.get_drawings():
        if d["type"] != "f" or not rf.close(d["fill"], colour) or d["rect"].height < 20:
            continue
        for it in d["items"]:
            if it[0] == "re":
                out.append((it[1].x0, it[1].y0))
            elif it[0] == "l" and abs(it[1].y - it[2].y) < 0.02 and abs(it[1].x - it[2].x) > 2 and it[1].y < area.y1 - 0.2:
                out.append((min(it[1].x, it[2].x), it[1].y))
    return [35 * (area.y1 - y) / area.height for x, y in sorted(out)]


# The names under the bars are shapes, not text: their order was read by eye
ORDER = "51 47 45 53 35 49 37 43 15 19 27 17 33 13 31 29 41 21 23 25 39 11".split()
gi2 = {g: {i: mean(items[i][o] for o in occs if o[:2] == g) for i in items} for g in d2}
part = lambda g, ok: (lambda I: 100 * sum(ok(round(rating[i], 2)) for i in I) / len(I))([i for i in items if gi2[g][i] > 3])
L += ["", "Figure 5 of the companion: share of the important items (group mean of importance above 3) of 22 broad occupations, percent"]
for label, colour, ok in (("highly automatable (3.5 or more)", (0.498, 0.659, 0.851), lambda v: v >= 3.5), ("bottleneck (1 or less)", rf.BLUE, lambda v: v <= 1)):
    h = heights(colour)
    assert len(h) == 22, len(h)
    d = {g: part(g, ok) - v for g, v in zip(ORDER, h)}
    L.append("  %-34s within 0.1 points of the bar: %d of 22; largest difference %+.2f (%s)" % ((label, sum(abs(v) < 0.1 for v in d.values())) + (lambda g: (d[g], name2[g]))(max(d, key=lambda g: abs(d[g])))))
text = "\n".join(L) + "\n"
open(os.path.join(OUT, "diagnostics.txt"), "w").write(text)
print(text)
