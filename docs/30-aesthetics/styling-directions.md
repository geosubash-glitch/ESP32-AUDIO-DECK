# Styling directions

Owner's stated intent (BRIEF.md): "cassette-futurism" look; the label
(`docs/00-brief/label.png`) is industrial, monospace, with ESD and WEEE marks and the line "WARNING: EXPOSED
FR4 CHASSIS. DO NOT SHORT PINS." Positioning (`positioning.md`): open pocket music deck, board as the face.
Directions and rules are `JUDGEMENT` unless cited. No other brand's assets are copied here; references are
described and linked.

## 1. Reference languages

| Language | What it is (sourced) | What we take | What we leave |
|---|---|---|---|
| Cassette futurism | Retro-futurism that imagines the future through 1970s-80s hardware: chunky tech, monochrome screens, physical buttons, "celebrates the visible mechanism" ([CARI Institute](https://cari.institute/aesthetics/cassette-futurism), [TV Tropes](https://tvtropes.org/pmwiki/pmwiki.php/Main/CassetteFuturism); informal sources, consistent with each other) | Monochrome OLED as the only screen, physical keys, visible mechanism, technical labelling | Fake greebles, beige plastic, sci-fi decoration |
| Compact cassette itself | Clear or smoked shell that shows the reels; shell about 100.4 x 63.8 x 12 mm ([Wikipedia, Cassette tape](https://en.wikipedia.org/wiki/Cassette_tape), not re-verified this session) | Clear window over working parts; proportion 1:1.57 (our board 76 x 120 = 1:1.58, nearly the same) | Literal reels, tape graphics |
| 1979 Sony Walkman TPS-L2 | First Walkman, on sale 1 July 1979, adapted from the Pressman recorder; held by MoMA and the V&A ([Smithsonian](https://si.edu/object/nmah_714276), [MoMA](https://www.moma.org/collection/works/185344), [V&A](https://collections.vam.ac.uk/item/O58358/stowaway-tps-l2-personal-stereo-sony)) | A personal music object for headphones, metal-and-plastic two-tone, one bright accent key (the orange "hotline" button that faded the music and switched on a talk-over microphone; checked 2026-12-26, [Network World](https://www.networkworld.com/article/784038)), printed function labels | Size, mechanism |
| Braun / Dieter Rams | Ten principles incl. honest, unobtrusive, "as little design as possible"; T3 pocket radio 1958 ([Vitsoe](https://vitsoe.com/us/about/good-design), [Design Museum](https://designmuseum.org/designers/dieter-rams)) | Grid discipline, one accent colour, every graphic aligned to the key grid, quiet surfaces | Perforated grilles as decoration |
| Teenage Engineering Pocket Operator | Bare PCB as the product, a cost decision that became identity ([desirability lab](https://desirabilitylab.com/backfill/backfill-2024-04-teenage-engineering-pocket-operator), [TE PO page](https://teenage.engineering/products/po)) | Board face with white silkscreen graphics, part labels as decoration | Fully naked board with no protection (we have a pocket use) |
| Nothing (transparent) | Transparency as signature; internal parts and screws treated as graphic features; TE co-founder was creative lead at the start ([Dezeen](https://www.dezeen.com/2022/08/19/nothing-phone-1-design/), [Creative Bloq](https://www.creativebloq.com/design/product-design/why-nothing-designs-its-phones-like-logos), [GSMArena](https://www.gsmarena.com/nothing_announces_partnership_with_teenage_engineering-news-47921.php)). Design director Adam Bates: transparency "significantly increases the design workload" ([Dezeen 2024](https://www.dezeen.com/2024/02/20/nothing-tech-smartphone-design-adam-bates-interview/)) | Clear cover over a composed interior; screws shown | Glyph lights, dot-matrix pastiche |
| Industrial labelling | The owner's label: monospace caps, rule lines, nomenclature block, barcode, ESD and WEEE symbols | Product and function text in one monospace, rule lines, model block, regulatory marks on the back | Fake warnings or fake certifications (only marks that are true) |

FiiO's CP13 transparent cassette player and Snowsky Echo Mini (market-research.md) show the market already
accepts clear shells and cassette cues at the budget end.

## 2. Three directions

### A. "Open Deck" (raw board)
Mood: a lab instrument someone carries. The PCB front is the outer face with nothing over it; keys stand
straight on the board; a printed tray holds the back and battery. Pocket Operator lineage.
- PCB: 100% visible on the front.
- Keys: caps on bare switches, no web between them.
- Display: module visible with header pins.
- Pros: cheapest, most literal "exposed FR4 chassis", easiest to build.
- Cons: fails HF-11 (no web so keys can't be felt individually), board face scratches in a pocket, fingers
  touch solder joints and the OLED header, reads as a dev kit, not a product.

### B. "Clear Cassette" (recommended)
Mood: a cassette shell for a circuit board. The black PCB is the face, seen through one flat clear plate that
carries the key holes and the display window, like the window of a tape. A warm grey printed tray behind.
White silkscreen graphics on the board do all labelling. Gold (or silver) ring pads around the screws show
through the plate.
- PCB: front fully visible through the plate; back hidden.
- Keys: caps rise 1.0-1.5 mm through the plate; the plate is the web between keys (HF-11).
- Display: aperture in the plate framing the OLED glass.
- Pros: keeps the exposed-FR4 identity and the label's honesty; protects the face; plate gives HF web and
  key feel; cheap to prototype (laser-cut acrylic + printed tray); matches cassette (clear window) and
  Nothing (composed interior) references without copying either.
- Cons: everything on the board face is now on show, so silkscreen and placement must be clean (pcb-layout has
  agreed, BOARD.md); clear plate scratches over time; acrylic can crack at screw holes.

### C. "Instrument" (closed)
Mood: a Braun / TP-7 style object. An opaque faceplate (anodised aluminium or painted print) with engraved
labels; the PCB shows only as a thin edge line between faceplate and tray.
- PCB: only the 1.6 mm edge.
- Pros: most refined and durable; reads premium.
- Cons: loses the FR4 story; aluminium cannot cover the antenna corner (top-left notch, Espressif keep-out,
  layout-rules.md section 4), so the face needs a plastic insert there; aluminium faceplate is the costliest
  part in a small run.

**Recommendation: B, "Clear Cassette".** It is the only one that satisfies the owner's intent, the HF key-web
requirement and pocket use at the same time. C is the later "premium edition" path if it is ever wanted.

## 3. Form language rules for direction B

### Proportion and outline
- Outline follows the board: about 80 x 124 mm plan (board 76 x 120 + walls, HF-01 <= 80 mm wide). Ratio
  1:1.55, cassette-like. No bulges or grip blobs.
- Thickness target 18-20 mm, never over 22 mm (HF-02). Constant thickness: a slab, not a wedge.
- Side view reads as three layers: clear plate / thin black PCB line / grey tray. This is the "sandwich" of v1
  (two perfboards on standoffs, turntable photos) made clean.

### Radii and edges
- Plan-view corners: R4 mm on the outline (HF-04 asks >= 3). Same R4 on plate and tray so they line up.
- All hand-contact edges: 1.0 mm chamfer or R1 (HF-04). Chamfer preferred: crisper, prints cleaner.
- No soft "pebble" radii. Faces are flat; edges are small and consistent.
- PCB edge sits 0.5 mm inside the tray and plate outline so the bare FR4 edge is seen but not touched.

### How much PCB shows
- Front: all of it, through the plate, except under the key caps and OLED module.
- Back: none (tray). Back carries the owner's label (printed sticker or laser-marked tray) and regulatory marks.
- Sides: the 1.6 mm board edge as a dark line all round.

### Keys
- Square caps 12.0 x 12.0 mm (HF-09), corner radius 0.5 mm, top dished 0.3-0.5 mm (HF-11).
- Rise 1.0-1.5 mm above the plate (HF-11). Plate hole = cap + 0.3 mm per side clearance (ASSUMPTION, check
  on print).
- Colour coding by group, matching the grid logic: 12 number keys light (off-white), A-D column dark
  (graphite) so the function column is visible and also differs by touch (HF-12: lower or different profile;
  suggestion: A-D caps 0.5 mm lower and flat-topped, number keys dished).
- Dot on key 5 (HF-12): 0.6 mm high, 1.5 mm dia, moulded/printed in the cap.
- Legends on the cap: one large character centred, 4.5-5 mm cap height (`JUDGEMENT`), IBM Plex Mono, the same
  monospace as the board (owner decision 2026-12-26: no portfolio styling on the device).

### Display framing
- Aperture in the plate, sized to the OLED glass outline (not the active area), corners R0.5. Glass sits up to
  1.0 mm below the plate surface (HF-15: flush or recessed <= 1 mm, no tint). No extra cover layer (avoids
  extra reflections; HF-15 no contrast-reducing tint).
- A white silkscreen hairline box 1 mm outside the aperture on the PCB ties the display to the grid.
- Display centre on the key-grid centre line (already so: x = 38 on both, placement.md).

### Graphics (silkscreen on the board, read through the plate)
- One typeface: IBM Plex Mono (OFL), all caps. Sizes: 1.2 mm (function labels), 2.5 mm (product name),
  1.0 mm minimum anywhere (pcb-layout's silk minimum, layout-rules.md).
- Function labels under their keys, centred in the 4 mm gap (final words from ixd-implementation, matching
  the screen): 4 PREV, 5 PLAY, 6 NEXT, A VOL+, B VOL-, C VIEW, D SOURCE, 0 MUTE, * MENU, plus "HOLD LOCK"
  (1.0 mm) under MENU. Keys 1, 2, 3, 7, 8, 9, # carry no label; no synth note names (two layouts exist).
- Product block in the reserved strip below row 4 (pcb-layout box x 3-73, y 101-112): "FR4 DECK", model
  "DAP-ESP32-M16", "REV 2.0", design credit; left-aligned to key column 1's left cap edge (x = 7).
- Edge rulers: 1 mm ticks along left and right edges between y 40 and 100 (the key zone), 5 mm ticks longer.
  Functional reference, cassette/instrument cue.
- "CHG" next to the charge LED.
- Everything aligns to the key grid columns (x = 7, 13, 29, 45, 63, 69) and rows. No angled text, no logos of
  other brands, no taglines.

### Colour
- PCB: black solder mask, white silk. Ring pads: gold (ENIG) if the fab offers it, else silver (HASL).
- Plate: clear, untinted.
- Tray: warm grey near RAL 7044 silk grey, light enough that the side view reads as three separate layers
  against the black board; final pick from a physical swatch.
- Keys: off-white near RAL 9002 grey white (a matte grey-white shows finger marks less than pure white and
  matches the paper of the owner's label) and graphite near RAL 7024 for A-D. No portfolio colours (owner
  decision).
- One accent: signal orange on the power slide knob only (nods to the v1 orange toggle in the turntable photos
  and the Walkman's orange key). Charge LED colour per pcb-electrical.

## 4. Mood board

`moodboard.html` / `moodboard.png` in this folder: our own drawing of direction B (front, side section,
palette, type), drawn from placement.md numbers. No third-party images; references are the links above.
