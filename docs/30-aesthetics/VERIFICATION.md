# Verification of the aesthetics and market work

Checked 2026-12-26 against BRIEF.md, HUMAN-CRAFT.md, hf-requirements.md, placement.md,
hardware/scripts/placement_spec.py and bom.csv. Web checks were run on 2026-12-26 through web search;
retailer pages such as headphonezone.in could not be opened directly from this session, so some
results come from search extracts. Verdict at the end.

## 1. Fact check (dated 2026-12-26)

| # | Claim in the files | Result | What was found | Fixed |
|---|---|---|---|---|
| 1 | FiiO CP13 ₹8,799 (MRP ₹8,999), launch ₹9,999 | verified | Headphone Zone ₹8,799 / MRP ₹8,999; FoneArena April 2024 launch ₹9,999 | - |
| 2 | Snowsky Echo Mini ₹5,999 at Headphone Zone | not verifiable | Only bundle prices seen (Echo Mini + Wind Pro ₹7,299); standalone page could not be opened | note added in market-research.md |
| 3 | HiBy R1 ₹7,999 (MRP ₹10,999, sold out) at The Audio Store | wrong source | ₹7,999 is a sold-out unboxed unit at Headphone Zone; The Audio Store lists from ₹9,499 (MRP ₹10,999) | yes |
| 4 | Snowsky DISC ₹8,999 India launch | verified | Launched through Headphone Zone around 15 June 2026 at ₹8,999 (FoneArena, Republic World) | date added |
| 5 | TE PO-33 K.O! ₹12,107 (Ubuy), ₹12,500 ex-tax (Salcon), ₹14,640 (Tanotis); US $99 | verified | Same three figures and MoMA store at $99 | - |
| 6 | M5Stack Cardputer Adv US $29.90 | verified, with a note | $29.90 list at launch (LinuxGizmos, Hackster, Switch Science); resellers now $32-36 | - |
| 7 | Playdate $229 from 25 Mar 2025, was $199 | verified | Engadget, Notebookcheck. ($179 was the refurbished price, not the earlier list price; file says "before that $179", which matches the original 2022 price, left as is) | - |
| 8 | Analogue Pocket $239.99 from Mar 2026 (was $219.99, launch $199.99) | verified | Preorders reopened 4 Mar 2026 at $239.99; $219.99 from Dec 2021 | - |
| 9 | Light Phone III $699, Light Flip $299 | verified, with a note | Flip announced July 2026, pre-order only, ships from April 2027 | note added |
| 10 | JLC3DP MJF PA12 $0.275/g "after its Dec 2025 price change" | date wrong | Rate is right; change took effect 13 Aug 2025 (the Dec 2025 date is a blog re-post) | yes |
| 11 | Walkman TPS-L2 on sale 1 July 1979, orange "hotline" key (was marked "not re-verified") | verified | Network World, MoMA, V&A records; the key faded the tape and opened a talk-over microphone | yes |
| 12 | "Nothing between $29.90 and $99 is a finished physical-key music player with a real headphone path" | wrong | The Echo Mini ($49.99) is exactly that. What is missing in the range is a full keypad plus open firmware plus synth | reworded in market-research.md and positioning.md |
| 13 | Sony NW-A306 India launch ₹25,990 | not re-checked | Not material to the decision | - |

Cost inputs checked for section 2: ESP32-WROOM-32E-N4 LCSC C701341 $3.11-3.75 at 1, $2.74 at 100;
PCM5102APWR $1.07-1.37 at 1, $0.69 at 100; TPA6132A2RTER $1.32 at 1, $0.96 at 100 (LCSC listings);
1.3" SH1106 module ₹265-340 incl. GST at Indian shops (Robocraze, Hubtronics, Controllerstech);
103450 1800 mAh protected Li-Po ₹287 + GST (Probots); JLCPCB PCBA setup $8.18 economic, $25.56 one side,
$51.12 two sides standard; extended-part feeder fee $1.5 since Dec 2025 (older pages say $3).
BQ24074, CH340C, connectors and tact switches were not priced: marked ASSUMPTION in FINAL-PLAN.md.

## 2. Logic check

- Positioning follows from the evidence on the main points: every DAP in the table beats a
  PCM5102A/SBC path, so not competing on specs is right; exposed boards and clear shells are accepted
  in this category (Pocket Operator, CP13 transparent, Nothing). The price argument did not follow: it
  was set before any cost was known and claimed a gap that the Echo Mini already fills. Fixed.
- Target user was a list of four groups. Narrowed in FINAL-PLAN.md to one person: an Indian design or
  engineering student, 18-25, who already owns IEMs and has built something with an Arduino or ESP32.
  Evidence for this person is indirect (IEM catalogue on Headphone Zone, maker devices selling, the
  owner being one). It is a hypothesis to test with five people, not a researched segment.
- Rejected directions have stated reasons: A fails HF-11 (no key web) and pocket wear; C loses the FR4
  story, needs a plastic insert over the antenna and has the costliest part. Rejected positions A
  (spec war) and C (no daily use, high price) also have reasons. OK.
- Price band against cost: the draft band ₹4,000-7,000 is below or at cost. At 100 units the estimate is
  about ₹3,700 a unit before GST (18%), packaging, warranty, test failures and margin. Revised band
  ₹7,500-9,000 incl. GST. Details in FINAL-PLAN.md section 5.

## 3. Human-craft check

| File | Found | Done |
|---|---|---|
| all five .md files | "Owner: aesthetics-market" / "From aesthetics-market" (agent credit) | removed |
| styling-directions.md, cmf.md | colours tied to the portfolio (#f2f0ea, #1d1c1a), against the owner's decision | replaced with RAL references and a reason for each |
| moodboard.html / .png | portfolio hex values for caps, silk and ink | recoloured (caps RAL 9002, A-D RAL 7024, tray RAL 7044), PNG re-rendered |
| casing-design-brief.md | open point asking the owner to confirm decisions already made | updated |
| all files | em dashes, en dashes | none found |
| all files | marketing words, taglines, "not X but Y" | none found; headings name things |
| styling rules | each rule has a reason or HF source | yes; colour rules now have reasons too |
| references | real and linked | yes; none copied |

Not changed, flagged: the owner's own label (label.png) contains the line "LOGIC: CLAUDE / GEMINI". It is
the owner's graphic, so it stays as is, but it sits on the back of the device and the owner may want to
look at it again given the no-AI rule.

## 4. Consistency with HF, PCB and owner decisions

| Item | Brief said | Board / HF says | Done |
|---|---|---|---|
| Antenna notch (M14) | 6.5 x 20 mm | 6.5 x 21.5 mm (placement_spec.py NOTCH_H) | fixed, sent to casing-designer |
| Charge LED (M8) | (38, 113.5) | placement_spec.py (38.0, 113.5); placement.md table still says (50, 113) | brief is right; placement.md is stale, posted to pcb-layout |
| Key switch (M17) | "from pcb-electrical" | 12 x 12 x 7.3 mm THT, C318938 | filled in |
| Battery (M18) | "from pcb-electrical" | casing decides; protected 1S Li-Po, JST-PH | filled in with a working size |
| Keys, pitch, display, edges, holes, SD | M1-M16 | match HF-01..15 and placement.md | OK |
| Thickness (M2, HF-02 <= 22 mm) | target 18-20 | rough stack with a 7.3 mm switch and a 10 mm cell comes to about 26 mm | open risk, sent to casing-designer and posted |
| Typeface, tray colour, direction B | owner decisions | | brief matches |

ixd FINAL-PLAN.md (docs/20-interaction) did not exist at the time of this check. Silk labels in the
brief and moodboard match the key words on BOARD.md (PREV PLAY NEXT VOL+ VOL- VIEW SOURCE MUTE MENU,
HOLD LOCK).

## Verdict

Pass with corrections. Direction B, the styling rules and the CMF hold up. The price band and the
"open gap" claim were wrong and are revised. One real risk came out of the check: device thickness
with the chosen switch and a 10 mm cell.
