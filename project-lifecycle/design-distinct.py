#!/usr/bin/env python3
"""Check that phase 3.5 drafts differ from each other and from what already shipped.

Usage: design-distinct.py drafts.json [--portfolio FILE]
drafts.json: [{"name": "A", "ground": "#rrggbb", "accent": "#rrggbb", "display": "Font",
               "body": "Font", "nav": "bottom-tabs|top-tabs|sidebar|header-links|cards-home|single-screen|other",
               "pinned": "optional: the brand or brief words that fix this look"}]
Exit 0 = clean, 2 = findings, 1 = bad input.
"""
import colorsys, json, os, sys

NAVS = {"bottom-tabs", "top-tabs", "sidebar", "header-links", "cards-home", "single-screen", "other"}
# the training-data defaults listed in impeccable's reference/new-work.md, plus Inter and Gloock-era repeats
DEFAULT_FONTS = {f.lower() for f in (
    "Fraunces", "Playfair Display", "Cormorant", "Lora", "Crimson", "Newsreader", "Syne", "Space Grotesk",
    "Space Mono", "IBM Plex", "Inter", "DM Sans", "DM Serif", "Outfit", "Plus Jakarta Sans", "Instrument Sans")}
AXES = ("ground", "accent", "display", "nav")


def hls(value):
    h = value.lstrip("#")
    if len(h) != 6:
        raise ValueError(f"colour '{value}' is not #rrggbb")
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    hue, light, _ = colorsys.rgb_to_hls(*rgb)
    return hue * 360, light, max(rgb) - min(rgb)


def ground_family(value):
    hue, light, chroma = hls(value)
    if light >= 0.88:
        if chroma >= 0.03 and 20 <= hue <= 65:
            return "cream"
        return "white" if chroma < 0.03 else "light-tint"
    if light < 0.22:
        return "dark"
    return "light-tint" if light >= 0.75 and chroma < 0.25 else "saturated"


def accent_family(value):
    hue, _, chroma = hls(value)
    if chroma < 0.1:
        return "neutral"
    for limit, name in ((45, "red-orange"), (70, "yellow"), (170, "green"), (230, "cyan-blue"),
                        (300, "violet"), (345, "pink")):
        if hue < limit:
            return name
    return "red-orange"


def axes(d):
    if d["nav"] not in NAVS:
        raise ValueError(f"nav '{d['nav']}' not in {sorted(NAVS)}")
    return {"ground": ground_family(d["ground"]), "accent": accent_family(d["accent"]),
            "display": d["display"].strip().lower(), "nav": d["nav"]}


def check(drafts, shipped):
    findings = []
    if len(drafts) < 3:
        findings.append(f"only {len(drafts)} draft(s): at least 3")
    seen = [(d, axes(d)) for d in drafts]
    past = [(p, axes(p)) for p in shipped]
    for i, (d, a) in enumerate(seen):
        for other, b in seen[i + 1:]:
            same = [k for k in AXES if a[k] == b[k]]
            if len(same) >= 2:
                findings.append(f"{d['name']} and {other['name']} share {', '.join(same)}: not two directions")
        if d.get("pinned"):
            continue
        if a["ground"] == "cream":
            findings.append(f"{d['name']}: cream/paper ground {d['ground']} is spent")
        for role in ("display", "body"):
            font = d.get(role, "").strip()
            if font.lower() in DEFAULT_FONTS:
                findings.append(f"{d['name']}: {role} face '{font}' is a model default")
        used = {p["display"].lower() for p in shipped}
        if a["display"] in used and a["display"] not in DEFAULT_FONTS:
            findings.append(f"{d['name']}: display face '{d['display']}' already shipped")
        for p, b in past:
            same = [k for k in AXES if a[k] == b[k]]
            if len(same) >= 3:
                findings.append(f"{d['name']}: repeats the {p['date']} app ({', '.join(same)})")
    if seen and not any(a["ground"] in ("dark", "saturated") for _, a in seen):
        findings.append("no draft has a dark or saturated ground: all of them are light")
    if len(seen) > 1 and sum(a["nav"] == "bottom-tabs" for _, a in seen) > 1:
        findings.append("more than one draft uses bottom tabs: vary the navigation model")
    return findings


def main(argv):
    here = os.path.dirname(os.path.realpath(__file__))
    portfolio = os.path.join(here, "design-portfolio.json")
    if "--portfolio" in argv:
        i = argv.index("--portfolio")
        portfolio = argv[i + 1] if i + 1 < len(argv) else ""
        argv = argv[:i] + argv[i + 2:]
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 1
    try:
        with open(argv[0], encoding="utf-8") as f:
            drafts = json.load(f)
        with open(portfolio, encoding="utf-8") as f:
            shipped = json.load(f)["shipped"]
        findings = check(drafts, shipped)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        print(f"bad input: {e!r}", file=sys.stderr)
        return 1
    for f in findings:
        print("FIND", f)
    print(f"{len(drafts)} drafts, {len(shipped)} shipped, {len(findings)} findings")
    return 2 if findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
