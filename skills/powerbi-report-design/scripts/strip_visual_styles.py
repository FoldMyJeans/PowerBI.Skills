"""Remove per-visual style overrides so a report's theme takes over.

A theme only reaches what a visual.json does not set itself. This script deletes the literal
style settings (fonts, sizes, colors, borders, backgrounds, padding) from every visual.json under
a *.Report folder and keeps everything that carries meaning:

    kept     textboxes, images, shapes and buttons as they are, title and subtitle text and show, slicer header text, chart series colors
             (dataPoint), axis and legend show and position, alignment, column widths,
             anything bound to a measure (conditional color), anything scoped to one series
             or column by a selector, textboxes' own text runs, and a card's value font size,
             which is sized to its box (a 40 point hero, a 9 point caption card) and so is
             layout, not style.
    removed  container border, background, padding, drop shadow, and the font, size,
             color and bold settings on titles, cards, tables, slicers and chart text.

Usage:
    python strip_visual_styles.py <Report folder>            dry run, lists what would go
    python strip_visual_styles.py <Report folder> --write    writes the files
    add --keep-sizes   to keep every font size, row padding and container padding, so only
                       colors, font families, borders and backgrounds go. Use it on a report
                       whose text is sized to small boxes, so readability cannot drop.
    add --keep-types listSlicer,card   to leave those visual types untouched, for a report
                                       whose small slicers or label cards are tuned to their box

Close Desktop first. Run it, apply the theme, then open the report and compare every page.
Positions and sizes are never touched.
"""

import json
import sys
from pathlib import Path

DROP_CONTAINER = {"border", "background", "padding", "dropShadow"}
STYLE_KEYS = {
    "fontColor", "fontSize", "fontFamily", "bold", "italic", "underline", "textSize",
    "background", "backColor", "backColorSecondary", "labelColor", "titleFontColor",
    "titleFontSize", "titleFontFamily", "titleBold", "outlineColor", "outlineWeight",
    "outlineStyle", "gridHorizontalColor", "gridVerticalColor", "gridHorizontalWeight",
    "gridVerticalWeight", "rowPadding", "titleWrap",
}
DROP_OBJECTS = {"outline"}           # card outline, the theme draws the card frame
KEEP_OBJECTS = {"dataPoint", "general", "data", "selection", "paragraphs"}
SKIP_VISUALS = {"textbox", "image", "shape", "basicShape", "actionButton"}
KEEP_KEYS = {("cardVisual", "value"): {"fontSize"}}
SIZE_KEYS = {"fontSize", "textSize", "titleFontSize", "rowPadding", "titleWrap"}
KEEP_SIZES = False                   # set by --keep-sizes


def is_bound(value):
    """True when the value comes from a measure or a rule, not a literal."""
    text = json.dumps(value)
    return '"Measure"' in text or '"Conditional"' in text or '"FillRule"' in text


def strip_entries(entries, removed, where, keep=frozenset()):
    kept = []
    for entry in entries:
        selector = entry.get("selector", {})
        if selector and set(selector) - {"id"}:
            kept.append(entry)        # scoped to one series, column or data point
            continue
        props = entry.get("properties", {})
        for key in list(props):
            if KEEP_SIZES and key in SIZE_KEYS:
                continue
            if key in STYLE_KEYS and key not in keep and not is_bound(props[key]):
                removed.append(f"{where}.{key}")
                del props[key]
        if props:
            kept.append(entry)
        else:
            removed.append(f"{where} (now empty)")
    return kept


def strip_visual(visual, removed):
    if visual.get("visualType") in SKIP_VISUALS:
        return                        # a framed textbox or shape is drawn on purpose
    container = visual.get("visualContainerObjects", {})
    for key in list(container):
        if key in DROP_CONTAINER and not (KEEP_SIZES and key == "padding"):
            removed.append(f"container.{key}")
            del container[key]
        else:
            container[key] = strip_entries(container[key], removed, f"container.{key}")
            if not container[key]:
                del container[key]
    objects = visual.get("objects", {})
    for key in list(objects):
        if key in KEEP_OBJECTS:
            continue
        if key in DROP_OBJECTS:
            removed.append(f"objects.{key}")
            del objects[key]
            continue
        keep = KEEP_KEYS.get((visual.get("visualType"), key), frozenset())
        objects[key] = strip_entries(objects[key], removed, f"objects.{key}", keep)
        if not objects[key]:
            del objects[key]


def main(report, write, keep_types=frozenset()):
    files = sorted(Path(report).glob("definition/pages/*/visuals/*/visual.json"))
    if not files:
        sys.exit(f"no visual.json files under {report}")
    total = 0
    for f in files:
        raw = f.read_bytes()
        d = json.loads(raw.decode("utf-8-sig"))
        removed = []
        if "visual" in d and d["visual"].get("visualType") not in keep_types:
            strip_visual(d["visual"], removed)
        if removed:
            total += len(removed)
            print(f"{d.get('name', f.parent.name)}: {', '.join(removed)}")
            if write:
                encoding = "utf-8-sig" if raw.startswith(b"\xef\xbb\xbf") else "utf-8"
                f.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding=encoding)
    print(f"{total} settings {'removed' if write else 'would be removed (dry run)'}")


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--keep-sizes" in args:
        args.remove("--keep-sizes")
        KEEP_SIZES = True
    keep_types = set()
    if "--keep-types" in args:
        i = args.index("--keep-types")
        if i + 1 >= len(args):
            sys.exit("--keep-types needs a comma separated list of visual types")
        keep_types = {t.strip() for t in args[i + 1].split(",") if t.strip()}
        del args[i:i + 2]
    if len(args) not in (1, 2) or (len(args) == 2 and args[1] != "--write"):
        print(__doc__)
        sys.exit(2)
    main(args[0], len(args) == 2, frozenset(keep_types))
