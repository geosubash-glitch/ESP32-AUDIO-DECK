# Team roster (use these ids as the `to` in SendMessage)

| Role | Agent id | Owns |
|---|---|---|
| lead (main session) | main | plan, phases, commits |
| pcb-electrical | a7a8e9c1fcf8fabc4 | schematic, parts, pin map, ERC |
| pcb-layout | ae063222620b94ad0 | outline, placement, routing, DRC, fab outputs, mechanical interface |
| hf-research | afa16aeb18f8caeef | human factors research, HF requirements |
| ixd-implementation | a7bb93d5681e11a9e | interaction spec, state machine, firmware v2 |
| aesthetics-market | aa882db010126e3fe | market, positioning, styling, CMF, casing brief (done) |
| casing-designer | a3e74dde893d04dfd | casing CAD, STEP/STL/GLB, drawings |
| casing-render | a9a31c37d9af01f61 | Blender PCB + product renders, videos, .blend files |
| ixd-verifier | a243d7f9cf9909643 | verifies interaction + HF, FINAL-PLAN |
| aesthetics-verifier | a66852c14aedcc336 | verifies aesthetics/market, FINAL-PLAN |

hf-research has finished (its files stay in docs/20-interaction). Later phases (ids added when they start): pcb-verifier, ixd-verifier, aesthetics-verifier, casing-designer, casing-verifier, integrator.

Python CAD libs (cadquery, build123d, kiutils) are installed now.
