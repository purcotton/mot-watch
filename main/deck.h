#pragma once
// Card decks, read from the pack that tools/import_decks.py builds from
// content/<deck-id>/deck.json (see FORMAT.md). One deck pack holds French plus
// one locale; a content pack carries two of them.

#include <stddef.h>
#include <stdint.h>

#include "character.h"

struct Clip {
    uint32_t offset;
    uint32_t size;  // 0: this card has no such clip
};

enum GrammarKind : uint8_t { GRAMMAR_NONE, GRAMMAR_VERB, GRAMMAR_NOUN, GRAMMAR_PATTERN, GRAMMAR_ADJECTIVE };
// The preposition a pattern governs, shown as a chip ("+ à"). Values are the
// pack format: tools/import_decks.py maps pattern.prep onto them.
enum Prep : uint8_t { PREP_NONE, PREP_A, PREP_DE, PREP_EN, PREP_CHEZ };

// Fixed grammar colours (theme.fr.json, "dark" set), RGB888.
struct Theme {
    uint32_t gender[3];  // le (masculine), la (feminine), les (plural)
    uint32_t prep, refl; // preposition marker; reflexive se
    uint32_t aux[2];     // avoir, être
    uint32_t prep_chip[3];  // à, de, en (chez uses prep)
};

struct DeckInfo {
    const char *id, *title, *title_local, *level;
    int cards;
    int episode;
    int character;  // character::find() of the deck's character
};

// Strings are UTF-8 with {{markup}} (FORMAT.md, "Inline markup"); a missing
// field is an empty string. The importer adds the roles le/la/les (article,
// by the noun's gender: l' takes its gender's role) and avoir/être
// (auxiliary) to the two that authors write, prep and refl.
struct Card {
    const char *id;
    const char *lead, *headword, *gloss;       // face 1
    const char *grammar, *example, *translation;  // face 2
    const char *pattern3, *tip;                // face 3
    GrammarKind grammar_kind;
    Prep prep2, prep3;                        // preposition chip of the pattern on face 2 / face 3
    uint32_t color, background;
    character::Anim anim;
    Clip clips[4];  // headword, face-2 grammar line, example, face-3 pattern

    bool has_face3() const { return tip[0] != 0 || pattern3[0] != 0; }
};

bool deck_init(const uint8_t *pack, size_t size);
const char *deck_locale();
const Theme &deck_theme();
int deck_count();
DeckInfo deck_info(int deck);
Card deck_card(int deck, int index);
const char *deck_card_id(int deck, int index);  // without resolving the rest of the card
