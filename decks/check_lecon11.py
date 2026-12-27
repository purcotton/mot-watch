#!/usr/bin/env python3
"""Validate a French deck (format fr-1) without touching the upstream repo.

Checks: JSON structure, unique ids, per-pos required fields, article/gender
consistency, example contains the keyword, zh-Hans completeness, text budgets
(upstream FORMAT.md), anim ids exist in the upstream registry, French glyphs
exist in the upstream Bricolage font, and prints the TTS lines that
make_audio would generate. Exit 1 on any error.
"""
import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from deckfmt_fr import strip, grammar_line, spoken_lines, ARTICLES

HERE = Path(__file__).parent
ROOT = HERE.parent
UP = ROOT / "knoedel-watch"
BUDGET = {"headword": 16, "gloss_zh": 8, "example_fr": 85, "translation_zh": 24, "tip_zh": 40}
FR_CHARS = "àâçêëîïôùûÿæœÀÂÇÊËÎÏÔÙÛŸÆŒéè"


def main(path=HERE / "lecon11.json"):
    deck = json.loads(Path(path).read_text(encoding="utf-8"))
    errors, warnings = [], []
    assert deck["format"] == "fr-1" and deck["locales"] == ["zh-Hans"]
    cards = deck["cards"]
    ids = [c["id"] for c in cards]
    if len(ids) != len(set(ids)):
        errors.append("duplicate card ids")
    registry = json.loads((UP / "registry" / f"{deck['character']}.json").read_text())
    for c in cards:
        cid = c["id"]
        for field in ("pos", "headword", "gloss", "example", "style", "anim"):
            if field not in c:
                errors.append(f"{cid}: missing {field}")
        if "zh-Hans" not in c["gloss"] or "zh-Hans" not in c["example"]["translations"]:
            errors.append(f"{cid}: zh-Hans incomplete")
        if c["pos"] == "noun":
            n = c.get("noun") or {}
            if n.get("article") not in ARTICLES or n.get("gender") not in ("m", "f"):
                errors.append(f"{cid}: bad noun article/gender {n}")
            if n.get("article") == "le" and n.get("gender") != "m":
                errors.append(f"{cid}: le but not masculine")
            if n.get("article") in ("la", "une") and n.get("gender") != "f":
                errors.append(f"{cid}: la/une but not feminine")
            if n.get("article") in ("un",) and n.get("gender") != "m":
                errors.append(f"{cid}: un but not masculine")
        if c["pos"] == "verb":
            v = c.get("verb") or {}
            persons = {"il"} if v.get("impersonal") else {"je", "tu", "il", "nous", "vous", "ils"}
            if set(v.get("present", {})) != persons:
                errors.append(f"{cid}: present persons {sorted(v.get('present', {}))}")
            pc = v.get("passe_compose") or {}
            if pc.get("aux") not in ("avoir", "être") or not pc.get("participle"):
                errors.append(f"{cid}: bad passe_compose {pc}")
        if c["pos"] == "adjective" and not (c.get("adjective") or {}).get("fem"):
            errors.append(f"{cid}: adjective without feminine form")
        ex = strip(c["example"]["fr"]).lower()
        kw = strip(c["headword"]).lower().split()[0]
        stem = kw[: max(4, len(kw) - 3)]
        forms = list((c.get("verb") or {}).get("present", {}).values())
        forms += [v for v in (c.get("adjective") or {}).values()]
        if stem not in ex and kw not in ex and not any(f.lower() in ex for f in forms):
            warnings.append(f"{cid}: headword stem {stem!r} not visible in example")
        for name, text, limit in (
            ("headword", strip(c["headword"]), BUDGET["headword"]),
            ("gloss", c["gloss"]["zh-Hans"], BUDGET["gloss_zh"]),
            ("example", strip(c["example"]["fr"]), BUDGET["example_fr"]),
            ("translation", c["example"]["translations"]["zh-Hans"], BUDGET["translation_zh"]),
            ("tip", (c.get("tip") or {}).get("zh-Hans", ""), BUDGET["tip_zh"]),
        ):
            if len(text) > limit:
                warnings.append(f"{cid}: {name} {len(text)} > {limit}")
        a = c["anim"]
        for kind, key in (("motion", "motion"), ("fx", "fx"), ("prop", "props")):
            for x in a.get(key, []):
                if x not in registry.get(kind, []):
                    errors.append(f"{cid}: anim {kind} {x!r} not in registry/{deck['character']}.json")
        if a.get("bubble") and a["bubble"] not in registry["bubble"]:
            errors.append(f"{cid}: bubble {a['bubble']!r} not in registry")
        for k in a.get("pose", {}):
            if k not in registry["pose"]:
                errors.append(f"{cid}: pose {k!r} not in registry")
    # French glyphs in the upstream font (the file the importer subsets)
    try:
        from fontTools.ttLib import TTFont
        cmap = TTFont(str(UP / "tools/fonts/BricolageGrotesque.ttf"), lazy=True).getBestCmap()
        missing = [ch for ch in FR_CHARS if ord(ch) not in cmap]
        if missing:
            errors.append(f"Bricolage missing glyphs: {missing}")
        else:
            print(f"font: BricolageGrotesque has all {len(FR_CHARS)} French letters checked")
    except ImportError:
        warnings.append("fontTools not installed, glyph check skipped")
    total_chars = 0
    for c in cards:
        lines = spoken_lines(c)
        total_chars += sum(len(t) for t in lines.values())
        print(f"{c['id']:<18} face2={grammar_line(c)}  tts={lines}")
    print(f"\n{len(cards)} cards, TTS lines total {sum(len(spoken_lines(c)) for c in cards)}, {total_chars} chars")
    for w in warnings:
        print("warn ", w)
    for e in errors:
        print("ERROR", e)
    print(f"{len(errors)} error(s), {len(warnings)} warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
