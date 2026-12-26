# Positioning

Based on `market-research.md`. Everything in this file is `JUDGEMENT` unless a source
is given; the facts it leans on are cited in market-research.md.

## The job

When I am out with my in-ear monitors and want music without pulling out the phone (or want the phone in the
bag), I want something I can work by feel in a pocket: play, pause, skip, volume, lock. Sometimes I want to
noodle a tune on it.

That job comes straight from what the device already does (SD playback, BT receive, 16 keys) and from the HF
work (eyes-free keys, dot on 5, lock, hearing-safe volume: HF-12, HF-36, HF-40, HF-30..35).

## What it should not try to be

- A hi-res audiophile DAP (spec war it loses: 16-bit PCM5102A-class path, SBC).
- A streaming device or a phone replacement (no Wi-Fi apps, no touchscreen).
- A serious instrument (monophonic synth, buzzer-free DAC output; a toy and a hook, not a groovebox).
- A dev board in a box (the Cardputer does that for $29.90).

## Three candidate positions

| | A. Pocket player for IEM people | B. Open music deck (maker object) | C. Numbered design object |
|---|---|---|---|
| One line | A keyed music player that lives in a pocket next to your IEMs | A finished, open-source music player and toy synth you can read, repair and reflash | A small numbered run of a designer's player, sold on the look and story |
| Buyer | IEM owners who want listening off the phone | Students, makers, synth-curious people | Design and gadget collectors |
| Competes with | Echo Mini (₹5,999), HiBy R1 (~₹8,000), BT receivers | Cardputer ($29.90), Pocket Operator ($99 / ₹12-14.6k in India), Flipper | Pocket Operator, Playdate ($229), CP13 transparent |
| Strength | Clear daily use; keys + eyes-free is a real advantage over touch DAPs | Exposed FR4 makes sense here: you are meant to see the board; open firmware and docs already exist | Fits the owner's cassette-futurism and label graphics; portfolio value |
| Weakness | Buyers compare DAC specs; FR4 Deck loses | Small audience; needs good docs and a stable firmware | No ongoing use story; price must be high for a small run |
| What it asks of design | Robust, closed, pocket-safe; hidden board | Visible board, visible screws, labelled internals, easy opening | Maximum finish: aluminium, packaging, numbered plate |

## Recommendation (`JUDGEMENT`)

**B as the identity, A as the daily use.** "An open pocket music deck": a one-job player you work by feel, with
its circuit board as its face, firmware you can change, and a synth mode as the playful extra.

Why:
1. It is the only position where "exposed FR4 chassis" (the owner's own label line) is a feature, not a risk.
2. It uses what is unique (16 keys, eyes-free, synth, open docs) and avoids what loses (audio specs).
3. It avoids the 1.4-1.7x import premium TE products carry in India. (The first draft claimed an open gap at
   ₹3,000-8,000; the cost check in FINAL-PLAN.md does not support that price, see below.)
4. It suits a student-designer project: honesty about how it is made is the story, and the documentation this
   team is writing is part of the product.

Borrow from C only where it is cheap: the owner's label graphic, a serial number, considered packaging.

Price band if it were ever sold: first draft said ₹4,000-7,000 before any cost was known. Checked against
the BOM and case cost (FINAL-PLAN.md section 5), a 100-unit run costs about ₹3,700 a unit before GST,
warranty and margin, so the band is revised to ₹7,500-9,000 incl. GST for an assembled unit. This is a
guide for design decisions, not a business plan.

## What this means for design (handed to styling and casing)

- The board is shown, but the face must feel finished: one clear plate, aligned graphics, no loose wires, no
  module-on-perfboard look.
- Pocket-safe: nothing to snag, power slide guarded (HF-07), front plate protects the board face.
- Openable with one tool (a few M3 screws, standard driver); show the screws as part of the look.
- Graphics are functional and industrial (labels, rulers, model block), never slogans.
- Warm, calm colour: one accent at most.
