"""Shared rules of the French deck format (fr-1). Used by check_deck.py,
make_audio.py, the firmware importer and the web preview, so markup, grammar
lines and spoken text are defined once.

Grammar line (face 2) by part of speech:
  verb      -> present (il form) · passé composé: "rentre · est rentré"
  noun      -> plural with les: "les hivers" (None if plural is null)
  adjective -> feminine form: "froide" (the form learners get wrong)
  other     -> pattern text
Auxiliary 3sg: avoir -> a, être -> est (with accents in the data). Spoken
headword joins l' without a space ("l'hiver"), other articles with a space
("la date", "les vacances"). A verb's lead is spoken after the headword
("passer un examen"); for other parts of speech it comes first.
"""
import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Markup roles may hold French letters: {{est|être}}.
MARK = re.compile(r"\{\{([^}|]*)(?:\|([a-zàâçêëîïôùûÿæœ]+))?\}\}")
AUX_3SG = {"avoir": "a", "être": "est"}
ARTICLES = {"le", "la", "l'", "les", "un", "une", "des"}


def strip(text):
    """Remove {{markup}} and keep the visible text."""
    return MARK.sub(r"\1", text)


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def grammar_line(card):
    """The grammar line on face 2: ("verb" | "noun" | "adjective" | "pattern",
    plain text) or None."""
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
    """Pattern shown on face 3: for verbs, nouns and adjectives, whose face 2
    shows their forms."""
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
    """{index: text} for the audio files <card-id>_<index>.mp3.
    _0 headword, _1 the face-2 grammar line, _2 example, _3 the face-3 pattern."""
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


def card_character(card, deck):
    """The character that draws this card: anim.character, else the deck's."""
    return card.get("anim", {}).get("character") or deck["character"]


def load_registry(character):
    path = ROOT / "registry" / f"{character}.json"
    return load_json(path) if path.exists() else None


def missing_ids(card, registry):
    """Ids/params this card uses that the registry does not list: [(kind, id)]."""
    a = card.get("anim", {})
    out = [("pose", k) for k in a.get("pose", {}) if k not in registry["pose"]]
    out += [("motion", m) for m in a.get("motion", []) if m not in registry["motion"]]
    out += [("fx", f) for f in a.get("fx", []) if f not in registry["fx"]]
    out += [("prop", x) for x in a.get("props", []) if x not in registry.get("prop", [])]
    if a.get("bubble") and a["bubble"] not in registry["bubble"]:
        out.append(("bubble", a["bubble"]))
    return out
