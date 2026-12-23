"""Check the native JSON against the section HTML it was built from.

For every section, compares counts of each repeating part (tables, rows,
callouts by kind, cards, algorithm steps, findings, stats, views, images,
citations, subsections) and the full visible text. Exits non-zero on any
mismatch, so content can't be dropped silently.

Usage: python3 tools/check_native_content.py
"""
import collections, json, os, re, sys

from bs4 import BeautifulSoup

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, "content")
NATIVE = os.path.join(ROOT, "ios", "POCUSCompass", "Resources", "native")
ASSETS = os.path.join(ROOT, "ios", "POCUSCompass", "Assets.xcassets", "GuideImages")


def html_counts(soup):
    c = collections.Counter()
    sel = lambda q: len(soup.select(q))
    c["table"] = sel("div.table-wrap")
    c["table rows"] = sel("div.table-wrap tr")
    c["card"] = sel("div.card")
    for el in soup.select("div.call"):
        c["callout " + [k for k in el["class"] if k != "call"][0]] += 1
    c["algorithm"] = sel("div.algo")
    c["algorithm step"] = sel("div.algo-step")
    c["algorithm outcome"] = sel("div.algo-arrow")
    c["finding"] = sel("div.finding")
    c["stat group"] = sel("div.stats")
    c["stat"] = sel("div.stat")
    c["view"] = sel("div.view")
    c["image"] = sel("div.imgblock")
    c["sweeps"] = sel("div.sweeps")
    c["subsection"] = sel("div.sub-title")
    c["h4"] = sel("h4")
    c["list item"] = sel("li")
    c["citation"] = sum(1 for s in soup.select("sup") if re.fullmatch(r"\s*\d+(\s*[,–-]\s*\d+)*\s*", s.get_text()))
    return c


def walk(blocks):
    for b in blocks:
        yield b
        for key in ("blocks", "items"):
            if key in b and b["type"] != "list" and b["type"] != "stats":
                yield from walk(b[key])


def runs_of(b):
    """Every inline run list in a block (not nested blocks)."""
    t = b["type"]
    if t in ("paragraph", "heading", "reference"):
        yield b["inlines"]
    elif t == "list":
        yield from b["items"]
    elif t == "table":
        for row in [b["header"]] + b["rows"]:
            for cell in row:
                yield cell["inlines"]
    elif t == "card":
        yield b["title"]
    elif t == "callout":
        yield [{"t": "text", "s": b["label"]}]
    elif t == "algorithm":
        for s in b["steps"]:
            yield [{"t": "text", "s": s["n"]}]
            yield s["inlines"]
            yield from s["outcomes"]
    elif t in ("finding", "view"):
        yield b["name"]
        yield b["detail"]
    elif t == "stats":
        for s in b["items"]:
            yield s["value"]
            yield s["label"]
    elif t == "image":
        yield b["caption"]


def json_counts(section):
    c = collections.Counter()
    for b in walk(section["blocks"]):
        t = b["type"]
        if t == "table":
            c["table"] += 1
            c["table rows"] += len(b["rows"]) + (1 if b["header"] else 0)
        elif t == "callout":
            c["callout " + b["kind"]] += 1
        elif t == "algorithm":
            c["algorithm"] += 1
            c["algorithm step"] += len(b["steps"])
            c["algorithm outcome"] += sum(len(s["outcomes"]) for s in b["steps"])
        elif t == "stats":
            c["stat group"] += 1
            c["stat"] += len(b["items"])
        elif t == "heading":
            c["subsection" if b["level"] == 2 else "h4"] += 1
        elif t == "list":
            c["list item"] += len(b["items"])
        elif t in ("card", "finding", "view", "image", "sweeps"):
            c[t] += 1
        for runs in runs_of(b):
            c["citation"] += sum(1 for r in runs if r["t"] == "cite")
    return c


def norm(s):
    s = s.replace("→", "")
    return re.sub(r"\s+", "", s)


def json_text(section):
    parts = []
    for b in walk(section["blocks"]):
        if b["type"] == "reference":
            parts.append(f"{b['n']}. ")
        for runs in runs_of(b):
            parts.append("".join(r["s"] for r in runs))
    return norm("".join(parts))


def main():
    with open(os.path.join(CONTENT, "sections_meta.json")) as f:
        metas = json.load(f)
    failures, totals = [], collections.Counter()
    ref_numbers, cited = set(), set()
    for meta in metas:
        sid = meta["id"]
        with open(os.path.join(CONTENT, "sections", f"{sid}.html"), encoding="utf-8") as f:
            soup = BeautifulSoup(f.read(), "html5lib")
        path = os.path.join(NATIVE, f"{sid}.json")
        if not os.path.exists(path):
            failures.append(f"{sid}: missing {sid}.json")
            continue
        with open(path, encoding="utf-8") as f:
            section = json.load(f)

        hc, jc = html_counts(soup), json_counts(section)
        totals.update(hc)
        for key in sorted(set(hc) | set(jc)):
            if hc[key] != jc[key]:
                failures.append(f"{sid}: {key}: html {hc[key]} vs json {jc[key]}")

        # Visible text must survive intact (image alt text is not visible, so skip it).
        htext = norm(soup.body.get_text())
        jtext = json_text(section)
        if htext != jtext:
            i = next((k for k in range(min(len(htext), len(jtext))) if htext[k] != jtext[k]), min(len(htext), len(jtext)))
            failures.append(f"{sid}: text differs at {i}: html …{htext[max(0, i-30):i+40]!r} vs json …{jtext[max(0, i-30):i+40]!r}")

        for b in walk(section["blocks"]):
            if b["type"] == "reference":
                ref_numbers.add(b["n"])
            for runs in runs_of(b):
                cited.update(n for r in runs if r["t"] == "cite" for n in r["refs"])
            if b["type"] == "image" and not os.path.isdir(os.path.join(ASSETS, f"{b['asset']}.imageset")):
                failures.append(f"{sid}: image asset {b['asset']} missing from the asset catalog")

    for n in sorted(cited - ref_numbers):
        failures.append(f"citation {n} has no matching reference in the reference list")

    if failures:
        print("native content check FAILED:", *failures, sep="\n  ", file=sys.stderr)
        sys.exit(1)
    summary = ", ".join(f"{k} {v}" for k, v in sorted(totals.items()) if v)
    print(f"native content check passed for {len(metas)} sections: {summary}")


if __name__ == "__main__":
    main()
