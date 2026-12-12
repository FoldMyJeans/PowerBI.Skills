"""Build a theme family from one base theme and thin overlays, and check reports against it.

Power BI themes cannot inherit from each other, so each family member must ship as one full
theme JSON. This script keeps one source of truth for the shared look:

    references/theme-family-base.json                the shared look (fonts, neutrals, status)
    references/theme-family-<member>.overlay.json    only what differs for that audience
    references/theme-family-<member>.json            GENERATED, the file you import in Desktop

Usage:
    python build_theme_family.py build
        Writes every theme-family-<member>.json from base + overlay.

    python build_theme_family.py apply <member> <Report folder> [theme name]
        Copies the generated member into the report's RegisteredResources, points
        report.json at it and drops the custom theme it replaces. Close Desktop first.
        The optional name replaces the placeholder name shown in Desktop's theme list.

    python build_theme_family.py check <folder>
        Finds every *.Report folder under <folder> and reports which family member its custom
        theme matches, or DRIFT if it matches none. The theme name is ignored, so a report
        can carry its own name for the member. Also prints each report's base theme,
        because the same theme JSON draws differently on Fluent 2 and Classic bases.
        Exits 1 when the generated files are stale or any report drifts.

Merge rules (overlay onto base):
    objects merge key by key.
    arrays of objects (the visualStyles property arrays) merge item by item, matched on
    "$id", an item with no "$id" matching the base item with no "$id".
    anything else (strings, numbers, dataColors) is replaced by the overlay.
"""

import copy
import json
import sys
from pathlib import Path

REFS = Path(__file__).resolve().parent.parent / "references"
BASE = REFS / "theme-family-base.json"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def merge(base, over):
    if isinstance(base, dict) and isinstance(over, dict):
        out = copy.deepcopy(base)
        for key, value in over.items():
            out[key] = merge(out[key], value) if key in out else copy.deepcopy(value)
        return out
    if (
        isinstance(base, list)
        and isinstance(over, list)
        and all(isinstance(i, dict) for i in base + over)
    ):
        out = copy.deepcopy(base)
        for item in over:
            match = next((i for i, b in enumerate(out) if b.get("$id") == item.get("$id")), None)
            if match is None:
                out.append(copy.deepcopy(item))
            else:
                out[match] = merge(out[match], item)
        return out
    return copy.deepcopy(over)


def members():
    base = load(BASE)
    for overlay in sorted(REFS.glob("theme-family-*.overlay.json")):
        member = overlay.name[len("theme-family-") : -len(".overlay.json")]
        yield member, REFS / f"theme-family-{member}.json", merge(base, load(overlay))


def dump(theme):
    return json.dumps(theme, indent=2, ensure_ascii=False) + "\n"


def same(a, b):
    strip = lambda t: {k: v for k, v in (t or {}).items() if k != "name"}
    return a is not None and strip(a) == strip(b)


def apply(member, report, name=None):
    report = Path(report)
    theme = dict(load(REFS / f"theme-family-{member}.json"))
    if name:
        theme["name"] = name
    file_name = f"ThemeFamily_{member}.json"
    resources = report / "StaticResources" / "RegisteredResources"
    resources.mkdir(parents=True, exist_ok=True)
    (resources / file_name).write_text(dump(theme), encoding="utf-8", newline="\n")

    report_json = report / "definition" / "report.json"
    raw = report_json.read_bytes()
    d = json.loads(raw.decode("utf-8-sig"))
    themes = d["themeCollection"]
    old = themes.get("customTheme", {}).get("name")
    themes["customTheme"] = {
        "name": file_name,
        "reportVersionAtImport": themes["baseTheme"]["reportVersionAtImport"],
        "type": "RegisteredResources",
    }
    packages = d.setdefault("resourcePackages", [])
    package = next((p for p in packages if p["name"] == "RegisteredResources"), None)
    if package is None:
        package = {"name": "RegisteredResources", "type": "RegisteredResources", "items": []}
        packages.append(package)
    package["items"] = [i for i in package["items"] if i["name"] not in (old, file_name)]
    package["items"].append({"name": file_name, "path": file_name, "type": "CustomTheme"})
    if old and old != file_name and (resources / old).exists():
        (resources / old).unlink()
    encoding = "utf-8-sig" if raw.startswith(b"\xef\xbb\xbf") else "utf-8"
    report_json.write_text(json.dumps(d, indent=2) + "\n", encoding=encoding)
    print(f"applied {member} as {file_name}, replaced {old or 'no custom theme'}")


def build():
    for member, target, theme in members():
        target.write_text(dump(theme), encoding="utf-8", newline="\n")
        print(f"wrote {target.name}")


def check(folder):
    failed = False
    family = {}
    for member, target, theme in members():
        family[member] = theme
        if not target.exists() or not same(load(target), theme):
            print(f"STALE  {target.name} differs from base + overlay, run: build")
            failed = True

    reports = sorted(Path(folder).rglob("*.Report"))
    if not reports:
        print(f"no *.Report folders under {folder}")
    for report in reports:
        report_json = report / "definition" / "report.json"
        if not report_json.exists():
            continue
        themes = load(report_json).get("themeCollection", {})
        base_name = themes.get("baseTheme", {}).get("name", "?")
        custom = themes.get("customTheme")
        if not custom:
            status, failed = "DRIFT  no custom theme", True
        else:
            path = report / "StaticResources" / "RegisteredResources" / custom["name"]
            used = load(path) if path.exists() else None
            hit = next((m for m, t in family.items() if same(used, t)), None)
            if hit:
                status = f"ok     {hit}"
            else:
                label = used.get("name", "?") if used else "file missing"
                status, failed = f"DRIFT  custom theme '{label}' matches no member", True
        print(f"{status:<55} base {base_name:<18} {report.name}")
    return 1 if failed else 0


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "build":
        build()
    elif len(sys.argv) in (4, 5) and sys.argv[1] == "apply":
        apply(*sys.argv[2:])
    elif len(sys.argv) == 3 and sys.argv[1] == "check":
        sys.exit(check(sys.argv[2]))
    else:
        print(__doc__)
        sys.exit(2)
