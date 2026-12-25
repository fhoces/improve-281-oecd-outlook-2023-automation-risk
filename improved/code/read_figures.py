"""Read the values that the companion paper prints only as drawings (vector graphics of the PDF)."""
import fitz

BLUE = (0.0, 0.184, 0.424)


def close(c, ref, tol=0.01):
    return c is not None and all(abs(a - b) < tol for a, b in zip(c, ref))


def plot_area(drawings):
    """The light grey rectangle behind the marks."""
    grey = [d for d in drawings if d["type"] == "f" and d["fill"] and min(d["fill"]) > 0.9 and max(d["fill"]) < 0.95]
    assert len(grey) == 1, "expected one plot area, found %d" % len(grey)
    return grey[0]["rect"]


def labels(page, area):
    """Text lines at the left of the plot area: (vertical centre, text), from top to bottom."""
    out = []
    for b in page.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            t = "".join(s["text"] for s in l["spans"]).strip()
            y = (l["bbox"][1] + l["bbox"][3]) / 2
            if t and l["bbox"][2] <= area.x0 + 5 and area.y0 < y < area.y1:
                out.append((y, t))
    return sorted(out)


def nearest(marks, y, tol):
    m = min(marks, key=lambda r: abs((r.y0 + r.y1) / 2 - y))
    d = abs((m.y0 + m.y1) / 2 - y)
    if d > tol:
        raise SystemExit("STOP: no mark beside a label (distance %.1f points)" % d)
    return m


def ratings(pdf, page_no):
    """Figures 1 and 2: list of dicts with item, mean, low, high, mode, on the 0 to 5 scale."""
    page = fitz.open(pdf)[page_no - 1]
    dr = page.get_drawings()
    area = plot_area(dr)
    centre = lambda r: 5 * ((r.x0 + r.x1) / 2 - area.x0) / area.width
    small = [d for d in dr if d["rect"].width < 12 and d["rect"].height < 12]
    mean = [d["rect"] for d in small if d["type"] == "fs" and close(d["fill"], BLUE)]
    ends = [d["rect"] for d in small if d["type"] == "fs" and close(d["fill"], (0, 0, 0))]
    mode = [d["rect"] for d in small if d["type"] == "f" and d["fill"] and 0.4 < d["fill"][0] < 0.6]
    rows, step = [], area.height / len(mean)
    for r in sorted(mean, key=lambda r: r.y0):
        y = (r.y0 + r.y1) / 2
        e = sorted(centre(q) for q in ends if abs((q.y0 + q.y1) / 2 - y) < step / 2)
        rows.append(dict(y=y, mean=centre(r), low=e[0] if e else None, high=e[-1] if len(e) > 1 else None,
                         mode=centre(nearest(mode, y, step / 2)) if mode else None))
    lab = labels(page, area)
    if len(lab) != len(rows):
        raise SystemExit("STOP: page %d has %d labels and %d means" % (page_no, len(lab), len(rows)))
    for (y, t), r in zip(lab, rows):
        r["item"], r["gap"] = t, abs(y - r["y"])
        if r["gap"] > step / 2:
            raise SystemExit("STOP: label and mark do not line up: " + t)
    return rows


def bars(pdf, page_no, lo, hi):
    """Figures A C.1 and A C.2: list of (name, value). One path holds all bars; the axis runs from lo to hi."""
    page = fitz.open(pdf)[page_no - 1]
    dr = page.get_drawings()
    area = plot_area(dr)
    paths = [d for d in dr if d["type"] == "f" and close(d["fill"], BLUE)]
    rects = []
    for d in paths:
        for it in d["items"]:
            if it[0] == "re":
                rects.append(it[1])
        if any(it[0] == "l" for it in d["items"]):
            ys = {}
            for it in d["items"]:
                if it[0] == "l":
                    a, b = it[1], it[2]
                    if abs(a.y - b.y) < 0.01 and abs(a.x - b.x) > 1:
                        ys[round(a.y, 2)] = max(a.x, b.x)
            k = sorted(ys)
            rects += [fitz.Rect(area.x0, k[i], ys[k[i]], k[i + 1]) for i in range(0, len(k) - 1, 2)]
    lab = labels(page, area)
    out = []
    for y, t in lab:
        r = nearest(rects, y, area.height / len(lab) / 2)
        out.append((t, lo + (hi - lo) * (r.x1 - area.x0) / area.width))
    return out, len(rects)
