"""French counterpart of knoedel-watch/tools/deckfmt.py.

Grammar line (face 2) by part of speech:
  verb      -> present (il form) · passé composé: "rentre · est rentré"
  noun      -> plural with les: "les hivers" (None if plural is null)
  adjective -> feminine form: "froide" (the form learners get wrong)
  other     -> pattern text
Auxiliary 3sg: avoir -> a, être -> est. Spoken headword joins l' without a
space ("l'hiver"), other articles with a space ("la date", "les vacances").
"""
import json, re
from pathlib import Path

MARK = re.compile(r"\{\{([^}|]*)(\|[a-z]+)?\}\}")
AUX_3SG = {"avoir": "a", "être": "est"}
ARTICLES = {"le", "la", "l'", "les", "un", "une", "des"}


def strip(text):
    return MARK.sub(r"\1", text)


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def grammar_line(card):
    if card.get("verb"):
        v = card["verb"]
        il = v["present"].get("il", "")
        pc = v["passe_compose"]
        return "verb", f"{strip(il)} · {AUX_3SG[pc['aux']]} {strip(pc['participle'])}"
    if card.get("noun"):
        plural = card["noun"].get("plural")
        return ("noun", f"les {strip(plural)}") if plural else None
    if card.get("adjective"):
        return "adjective", card["adjective"]["fem"]
    if card.get("pattern"):
        return "pattern", card["pattern"]["text"]
    return None


def face3_pattern(card):
    if (card.get("verb") or card.get("noun") or card.get("adjective")) and card.get("pattern"):
        return card["pattern"]["text"]
    return None


def spoken_head(card):
    head = strip(card["headword"])
    if card.get("noun"):
        art = card["noun"]["article"]
        head = f"{art}{head}" if art.endswith("'") else f"{art} {head}"
    if card.get("lead"):
        head = f"{head} {card['lead']}" if card["pos"] == "verb" else f"{card['lead']} {head}"
    return head


def spoken_lines(card):
    """{index: text} for <card-id>_<index>.mp3, same numbering as upstream."""
    head = spoken_head(card)
    lines = {0: head if head[-1:] in ".!?" else head + "."}
    g = grammar_line(card)
    if g:
        kind, text = g
        text = text.replace(" · ", ". ") if kind == "verb" else text
        lines[1] = text if text[-1:] in ".!?" else text + "."
    lines[2] = strip(card["example"]["fr"]).replace("\n", " ")
    p3 = face3_pattern(card)
    if p3:
        lines[3] = p3 if p3[-1:] in ".!?" else p3 + "."
    return lines
