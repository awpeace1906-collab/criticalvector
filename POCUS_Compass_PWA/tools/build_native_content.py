"""Build the iOS app's native content from the guide's section HTML.

Pipeline (the Master Guide stays the single source of truth):

    POCUS_Master_Guide.html
        -> tools/extract_content.py   -> content/          (PWA, unchanged)
        -> tools/build_native_content.py                    (this script)
              -> ios/POCUSCompass/Resources/native/sNN.json  (typed blocks)
              -> ios/POCUSCompass/Resources/native/search_index.json
              -> ios/POCUSCompass/Assets.xcassets/GuideImages/<name>.imageset

This script reads content/ (what extract_content.py writes), so run that first
whenever the Master Guide changes. It is strict: any tag, class or inline style
it does not know fails the build instead of being dropped.

Usage:
    python3 tools/extract_content.py [path/to/POCUS_Master_Guide.html]
    python3 tools/build_native_content.py
    python3 tools/check_native_content.py
"""
import io, json, os, re, shutil, sys

from bs4 import BeautifulSoup, NavigableString, Tag, Comment
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, "content")
IOS = os.path.join(ROOT, "ios", "POCUSCompass")
OUT_JSON = os.path.join(IOS, "Resources", "native")
OUT_ASSETS = os.path.join(IOS, "Assets.xcassets", "GuideImages")

SCHEMA_VERSION = 1


class BuildError(Exception):
    pass


def where(el):
    text = el.get_text(" ", strip=True) if isinstance(el, Tag) else str(el).strip()
    return f"<{getattr(el, 'name', 'text')} class={el.get('class') if isinstance(el, Tag) else None}> {text[:70]!r}"


def classes(el):
    return el.get("class") or []


# Inline styles the guide uses, and what each one means natively. Anything
# else fails the build.
def parse_style(el, allowed):
    style = (el.get("style") or "").strip().rstrip(";")
    if not style:
        return {}
    props = {}
    for decl in style.split(";"):
        k, _, v = decl.partition(":")
        props[k.strip()] = v.strip()
    unknown = set(props) - set(allowed)
    if unknown:
        raise BuildError(f"unsupported inline style {sorted(unknown)} on {where(el)}")
    return props


# ---------------------------------------------------------------- inline text

CITE_RE = re.compile(r"^\s*\d+(\s*[,–-]\s*\d+)*\s*$")


def expand_refs(text):
    refs = []
    for part in text.split(","):
        part = part.strip()
        m = re.match(r"^(\d+)\s*[–-]\s*(\d+)$", part)
        if m:
            refs.extend(range(int(m.group(1)), int(m.group(2)) + 1))
        else:
            refs.append(int(part))
    return refs


def inlines(el):
    """Flatten an element's content into runs: text with b/i/sub/sup flags, or cites."""
    runs = []

    def add_text(s, fmt):
        if not s:
            return
        s = re.sub(r"\s+", " ", s)
        if runs and runs[-1]["t"] == "text" and all(runs[-1].get(k) == fmt.get(k) for k in ("b", "i", "sub", "sup")):
            runs[-1]["s"] += s
        else:
            run = {"t": "text", "s": s}
            run.update({k: True for k, v in fmt.items() if v})
            runs.append(run)

    def walk(node, fmt):
        for child in node.children:
            if isinstance(child, Comment):
                continue
            if isinstance(child, NavigableString):
                add_text(str(child), fmt)
                continue
            name = child.name
            if child.attrs:
                raise BuildError(f"unexpected attributes {dict(child.attrs)} on inline {where(child)}")
            if name in ("strong", "b"):
                walk(child, {**fmt, "b": True})
            elif name in ("em", "i"):
                walk(child, {**fmt, "i": True})
            elif name == "sub":
                walk(child, {**fmt, "sub": True})
            elif name == "sup":
                text = child.get_text()
                if not child.find(True) and CITE_RE.match(text):
                    runs.append({"t": "cite", "refs": expand_refs(text), "s": text.strip()})
                else:
                    walk(child, {**fmt, "sup": True})
            elif name == "br":
                add_text("\n", fmt)
            else:
                raise BuildError(f"unsupported inline tag <{name}> in {where(el)}")

    walk(el, {})
    # Trim outer whitespace, drop empty runs.
    if runs and runs[0]["t"] == "text":
        runs[0]["s"] = runs[0]["s"].lstrip()
    if runs and runs[-1]["t"] == "text":
        runs[-1]["s"] = runs[-1]["s"].rstrip()
    return [r for r in runs if r["t"] != "text" or r["s"]]


def plain(runs):
    return "".join(r["s"] for r in runs)


def only_text(el):
    """An element that must hold inline content only."""
    for child in el.find_all(True):
        if child.name not in ("strong", "b", "em", "i", "sub", "sup", "br"):
            raise BuildError(f"block tag <{child.name}> inside inline-only {where(el)}")
    return inlines(el)


def child_tags(el):
    out = []
    for c in el.children:
        if isinstance(c, Comment):
            continue
        if isinstance(c, NavigableString):
            if c.strip():
                raise BuildError(f"loose text {c.strip()[:60]!r} directly inside {where(el)}")
            continue
        out.append(c)
    return out


def child_with_class(el, cls, required=True):
    found = [c for c in child_tags(el) if cls in classes(c)]
    if len(found) > 1:
        raise BuildError(f"more than one .{cls} in {where(el)}")
    if not found:
        if required:
            raise BuildError(f"missing .{cls} in {where(el)}")
        return None
    return found[0]


# ---------------------------------------------------------------- blocks

TONES = {"a", "b", "g", "p", "r", "o"}
CALLOUTS = {"pearl", "warn", "crit", "tip", "peds", "ok"}
TONE_BY_COLOR = {"#5bafd6": "b"}
IMAGES = {}  # file name -> asset info, filled by image blocks


def tone_of(el, prefix_classes):
    tones = [c for c in classes(el) if c in TONES]
    extra = [c for c in classes(el) if c not in TONES and c not in prefix_classes]
    if extra:
        raise BuildError(f"unknown class {extra} on {where(el)}")
    return tones[0] if tones else None


def paragraph(el):
    style = parse_style(el, {"margin", "margin-top", "font-size", "color"})
    block = {"type": "paragraph", "inlines": only_text(el)}
    if "font-size" in style:
        block["style"] = "note"
    return block


def list_block(el):
    items = []
    for li in child_tags(el):
        if li.name != "li":
            raise BuildError(f"<{li.name}> inside list {where(el)}")
        items.append(only_text(li))
    return {"type": "list", "ordered": el.name == "ol", "items": items}


def table_block(wrap):
    if classes(wrap) != ["table-wrap"]:
        raise BuildError(f"unknown table wrapper {where(wrap)}")
    kids = child_tags(wrap)
    if len(kids) != 1 or kids[0].name != "table":
        raise BuildError(f"table-wrap must hold exactly one table: {where(wrap)}")
    table = kids[0]
    header, rows = [], []
    for part in child_tags(table):
        if part.name not in ("thead", "tbody"):
            raise BuildError(f"<{part.name}> inside table {where(table)}")
        for tr in child_tags(part):
            if tr.name != "tr":
                raise BuildError(f"<{tr.name}> inside {part.name}")
            cells = []
            for cell in child_tags(tr):
                if cell.name not in ("td", "th"):
                    raise BuildError(f"<{cell.name}> inside row")
                extra = [c for c in classes(cell) if c != "hl"]
                if extra or set(cell.attrs) - {"class"}:
                    raise BuildError(f"unsupported cell attributes on {where(cell)}")
                c = {"inlines": only_text(cell)}
                if "hl" in classes(cell):
                    c["hl"] = True
                cells.append(c)
            (header if part.name == "thead" else rows).append(cells)
    if len(header) > 1:
        raise BuildError(f"multi-row table header {where(table)}")
    return {"type": "table", "header": header[0] if header else [], "rows": rows}


def card_block(el):
    tone = tone_of(el, {"card"})
    title_el = child_with_class(el, "ct")
    body = [c for c in child_tags(el) if c is not title_el]
    return {"type": "card", "tone": tone, "title": only_text(title_el), "blocks": blocks_of(body, ctx="card")}


def callout_block(el):
    kinds = [c for c in classes(el) if c != "call"]
    if len(kinds) != 1 or kinds[0] not in CALLOUTS:
        raise BuildError(f"unknown callout kind {kinds} on {where(el)}")
    lbl = child_with_class(el, "call-lbl")
    body = [c for c in child_tags(el) if c is not lbl]
    return {"type": "callout", "kind": kinds[0], "label": plain(only_text(lbl)), "blocks": blocks_of(body, ctx="callout")}


def algorithm_block(el):
    steps = []
    for c in child_tags(el):
        cls = classes(c)
        if cls == ["algo-step"]:
            n = child_with_class(c, "algo-n")
            t = child_with_class(c, "algo-t")
            if len(child_tags(c)) != 2:
                raise BuildError(f"unexpected content in {where(c)}")
            steps.append({"n": plain(only_text(n)), "inlines": only_text(t), "outcomes": []})
        elif cls == ["algo-arrow"]:
            if not steps:
                raise BuildError(f"algorithm arrow before any step: {where(c)}")
            runs = only_text(c)
            if runs and runs[0]["t"] == "text":
                runs[0]["s"] = re.sub(r"^→\s*", "", runs[0]["s"])
                if not runs[0]["s"]:
                    runs = runs[1:]
            steps[-1]["outcomes"].append(runs)
        else:
            raise BuildError(f"unknown algorithm part {where(c)}")
    return {"type": "algorithm", "steps": steps}


def finding_block(el):
    if classes(el) != ["finding"] or len(child_tags(el)) != 2:
        raise BuildError(f"unexpected finding shape {where(el)}")
    return {"type": "finding", "name": only_text(child_with_class(el, "fn")), "detail": only_text(child_with_class(el, "fd"))}


def stats_block(el):
    items = []
    for s in child_tags(el):
        if classes(s) != ["stat"] or len(child_tags(s)) != 2:
            raise BuildError(f"unexpected stat shape {where(s)}")
        items.append({"value": only_text(child_with_class(s, "sv")), "label": only_text(child_with_class(s, "sl"))})
    return {"type": "stats", "items": items}


def view_block(el):
    style = parse_style(el, {"border-left-color"})
    tone = tone_of(el, {"view"})
    if "border-left-color" in style:
        color = style["border-left-color"].lower()
        if color not in TONE_BY_COLOR:
            raise BuildError(f"unmapped view color {color} on {where(el)}")
        tone = TONE_BY_COLOR[color]
    if len(child_tags(el)) != 2:
        raise BuildError(f"unexpected view shape {where(el)}")
    return {"type": "view", "tone": tone or "a",
            "name": only_text(child_with_class(el, "view-name")),
            "detail": only_text(child_with_class(el, "view-detail"))}


def image_block(el):
    style = parse_style(el, {"max-width"})
    lbl = child_with_class(el, "lbl", required=False)
    imgs = [c for c in child_tags(el) if c.name == "img" and c is not lbl]
    cap = child_with_class(el, "imgcap", required=False)
    if len(imgs) != 1 or len(child_tags(el)) != 1 + bool(cap) + bool(lbl):
        raise BuildError(f"unexpected image block shape {where(el)}")
    img = imgs[0]
    src = img.get("src", "")
    m = re.match(r"^\.\./images/([\w.-]+)$", src)
    if not m:
        raise BuildError(f"image src {src!r} is not a bundled guide image")
    fname = m.group(1)
    path = os.path.join(CONTENT, "images", fname)
    if not os.path.exists(path):
        raise BuildError(f"missing image file {fname}")
    with Image.open(path) as im:
        w, h = im.size
    asset = os.path.splitext(fname)[0]
    IMAGES[fname] = asset
    block = {"type": "image", "asset": asset, "alt": (img.get("alt") or "").strip(),
             "caption": only_text(cap) if cap else [], "width": w, "height": h}
    if lbl:
        lname = os.path.basename(lbl["src"])
        with Image.open(os.path.join(CONTENT, "images", lname)) as im:
            if im.size != (w, h):
                raise BuildError(f"label layer {lname} is not the size of {fname}")
        block["labels"] = IMAGES[lname] = os.path.splitext(lname)[0]
    if "max-width" in style:
        block["maxWidth"] = int(re.match(r"(\d+)px", style["max-width"]).group(1))
    return block


GRID_COLUMNS = {"grid2": 2, "grid3": 3, "grid4": 4, "igrid": 2, "igrid3": 3, "fgrid": 2}


def grid_block(el):
    cls = classes(el)
    if len(cls) != 1 or cls[0] not in GRID_COLUMNS:
        raise BuildError(f"unknown grid {where(el)}")
    return {"type": "grid", "columns": GRID_COLUMNS[cls[0]], "items": blocks_of(child_tags(el), ctx="grid")}


def heading_block(el, level):
    block = {"type": "heading", "level": level, "inlines": only_text(el)}
    if level == 2:
        extra = [c for c in classes(el) if c not in ("sub-title",)]
        if extra and extra != ["blue"]:
            raise BuildError(f"unknown sub-title colour {extra}")
        if extra:
            block["tone"] = "b"
        if not el.get("id"):
            raise BuildError(f"sub-title without id {where(el)}")
        block["anchor"] = el["id"]
    return block


def blocks_of(nodes, ctx):
    out = []
    for el in nodes:
        name, cls = el.name, classes(el)
        if name == "p":
            out.append(paragraph(el))
        elif name in ("ul", "ol"):
            out.append(list_block(el))
        elif name == "h4":
            out.append(heading_block(el, 3))
        elif name == "hr":
            parse_style(el, {"border-color", "margin"})
            out.append({"type": "divider"})
        elif name != "div":
            raise BuildError(f"unsupported tag <{name}> in {ctx}: {where(el)}")
        elif "sub" in cls and cls == ["sub"]:
            # A subsection: its title becomes an anchored heading, its body is flattened.
            kids = child_tags(el)
            out.extend(blocks_of(kids, ctx="sub"))
        elif "sub-title" in cls:
            out.append(heading_block(el, 2))
        elif cls == []:
            # Plain wrapper (the reference list in Section 18); only styling, no meaning.
            parse_style(el, {"font-size", "line-height", "color"})
            out.extend(blocks_of(child_tags(el), ctx))
        elif "table-wrap" in cls:
            out.append(table_block(el))
        elif "card" in cls:
            out.append(card_block(el))
        elif "call" in cls:
            out.append(callout_block(el))
        elif cls == ["algo"]:
            out.append(algorithm_block(el))
        elif cls == ["finding"]:
            out.append(finding_block(el))
        elif cls == ["stats"]:
            out.append(stats_block(el))
        elif "view" in cls:
            out.append(view_block(el))
        elif cls == ["sweeps"]:
            out.append({"type": "sweeps"})      # data: native/sweeps.json, written by tools/sweeps/build.py
        elif cls == ["imgblock"]:
            out.append(image_block(el))
        elif len(cls) == 1 and cls[0] in GRID_COLUMNS:
            out.append(grid_block(el))
        else:
            raise BuildError(f"unknown block {where(el)} in {ctx}")
    return out


REF_RE = re.compile(r"^(\d+)\.\s+")


def mark_references(blocks):
    """Section 18: numbered paragraphs become reference blocks citations can jump to."""
    out = []
    for b in blocks:
        if b["type"] == "paragraph" and b["inlines"] and b["inlines"][0]["t"] == "text":
            m = REF_RE.match(b["inlines"][0]["s"])
            if m:
                runs = [dict(r) for r in b["inlines"]]
                runs[0]["s"] = runs[0]["s"][m.end():]
                out.append({"type": "reference", "n": int(m.group(1)), "inlines": [r for r in runs if r["t"] != "text" or r["s"]]})
                continue
        out.append(b)
    return out


# ---------------------------------------------------------------- search index

def block_texts(block):
    t = block["type"]
    if t in ("paragraph", "heading", "reference"):
        yield plain(block["inlines"])
    elif t == "sweeps":
        with open(os.path.join(CONTENT, "sweeps.json"), encoding="utf-8") as f:
            for clip in json.load(f).values():
                yield f"{clip['title']}: " + ", ".join(s["name"] for s in clip["stops"])
    elif t == "list":
        for item in block["items"]:
            yield plain(item)
    elif t == "table":
        for row in [block["header"]] + block["rows"]:
            yield " · ".join(plain(c["inlines"]) for c in row)
    elif t in ("card", "callout"):
        yield plain(block["title"]) if t == "card" else block["label"]
        for b in block["blocks"]:
            yield from block_texts(b)
    elif t == "grid":
        for b in block["items"]:
            yield from block_texts(b)
    elif t == "algorithm":
        for s in block["steps"]:
            yield plain(s["inlines"])
            for o in s["outcomes"]:
                yield plain(o)
    elif t in ("finding", "view"):
        yield f"{plain(block['name'])}: {plain(block['detail'])}"
    elif t == "stats":
        for s in block["items"]:
            yield f"{plain(s['value'])} {plain(s['label'])}"
    elif t == "image":
        yield plain(block["caption"]) or block["alt"]


def search_entries(section):
    entries, sub, heading = [], None, None
    for b in section["blocks"]:
        if b["type"] == "heading" and b.get("anchor"):
            sub, heading = b["anchor"], plain(b["inlines"])
        for text in block_texts(b):
            text = text.strip()
            if text:
                entries.append({"section": section["id"], "subsection": sub, "heading": heading, "text": text})
    return entries


# ---------------------------------------------------------------- images

def export_images():
    if os.path.isdir(OUT_ASSETS):
        shutil.rmtree(OUT_ASSETS)
    os.makedirs(OUT_ASSETS)
    with open(os.path.join(OUT_ASSETS, "Contents.json"), "w") as f:
        json.dump({"info": {"author": "xcode", "version": 1}}, f, indent=2)
    for fname, asset in sorted(IMAGES.items()):
        src = os.path.join(CONTENT, "images", fname)
        ext = os.path.splitext(fname)[1].lower()
        setdir = os.path.join(OUT_ASSETS, f"{asset}.imageset")
        os.makedirs(setdir)
        if ext in (".png", ".jpg", ".jpeg"):
            out_name = fname
            shutil.copyfile(src, os.path.join(setdir, out_name))
        else:
            # Asset catalogs don't take WebP: re-encode, JPEG unless there's alpha.
            with Image.open(src) as im:
                if im.mode in ("RGBA", "LA", "P"):
                    out_name = f"{asset}.png"
                    im.convert("RGBA").save(os.path.join(setdir, out_name), "PNG", optimize=True)
                else:
                    out_name = f"{asset}.jpg"
                    im.convert("RGB").save(os.path.join(setdir, out_name), "JPEG", quality=90, optimize=True)
        with open(os.path.join(setdir, "Contents.json"), "w") as f:
            json.dump({"images": [{"filename": out_name, "idiom": "universal"}],
                       "info": {"author": "xcode", "version": 1}}, f, indent=2)


# ---------------------------------------------------------------- main

def build():
    with open(os.path.join(CONTENT, "sections_meta.json")) as f:
        metas = json.load(f)
    if os.path.isdir(OUT_JSON):
        shutil.rmtree(OUT_JSON)
    os.makedirs(OUT_JSON)
    shutil.copytree(os.path.join(CONTENT, "sweeps"), os.path.join(OUT_JSON, "sweeps"))
    shutil.copy(os.path.join(CONTENT, "sweeps.json"), OUT_JSON)

    errors, index = [], []
    for meta in metas:
        sid = meta["id"]
        with open(os.path.join(CONTENT, "sections", f"{sid}.html"), encoding="utf-8") as f:
            soup = BeautifulSoup(f.read(), "html5lib")
        try:
            blocks = blocks_of(child_tags(soup.body), ctx=sid)
        except BuildError as e:
            errors.append(f"{sid}: {e}")
            continue
        if sid == "s18":
            blocks = mark_references(blocks)
        section = {"schema": SCHEMA_VERSION, "id": sid, "num": meta["num"], "title": meta["title"],
                   "desc": meta["desc"], "blocks": blocks}
        with open(os.path.join(OUT_JSON, f"{sid}.json"), "w", encoding="utf-8") as f:
            json.dump(section, f, ensure_ascii=False, separators=(",", ":"))
        index.extend(search_entries(section))

    if errors:
        print("build failed:", *errors, sep="\n  ", file=sys.stderr)
        sys.exit(1)

    with open(os.path.join(OUT_JSON, "search_index.json"), "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, separators=(",", ":"))
    export_images()
    print(f"sections: {len(metas)}  images: {len(IMAGES)}  search entries: {len(index)}")


if __name__ == "__main__":
    build()
