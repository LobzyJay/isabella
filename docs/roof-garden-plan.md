# Roof garden plan (2026-12-07, approved "Yes, build it")

Scope: the crown roof deck only (touch-up roof, L49, deck z ≈ 203.4–208.5, sloped). No dining set (p.7). Straps, helipad and drum are not touched.

Sketch: `docs/cast/roof_garden_layout_v0.jpg` (reference crown | proposed layout on our top view).

## Counted in the hero (p.6 crown close-up)
| Element | Hero | On our roof now | Plan |
|---|---|---|---|
| Palms | 11–12 (row of 6 along the east edge, 4–5 by the west strap, 1 by the drum) | 5 simple palms in round planters | 11: keep the 5 planter spots, add 6 (3 east row, 2 west strip, 1 by the jacuzzi) |
| Pergola with daybed | 1 (front) | – | Pergola A, 5 × 4 m, white frame, slatted roof, daybed |
| Pergola with loungers | 1 (by the drum, beside the pool) | – | Pergola B, 4 × 5 m, 3 loungers |
| Sail canopy lounge | 1 | – | 6 × 5 m white sail over 2 sofas + coffee table |
| Pool, free-form two-lobe | 1 | – | 9 × 5 m, turquoise tile, lit coping |
| Round jacuzzi | 1 | – | 3.5 m, raised stone rim |
| Fire pit with ring seating | 1 | – | 5 m ring, amber fire bowl |
| Flower lawn island | 1 (pink flowers) | – | 6 × 3.5 m lawn, pink bed in the middle |
| Planting beds | continuous along the strap and the front edge | 15 shrub blobs in the planters | low hedge + shrub beds along the west strip and the north tip |
| Garden lights | many warm points | – | 14 warm path lights |

## How it fits our roof
Our crown loop runs down the middle of the deck as a V from the helipad to the north tip, so the roof splits into three zones: the wedge inside the V (main garden: pool, jacuzzi, fire pit, lawn, both pergolas), the east strip (palm row + sail lounge, like the hero's right side) and the narrow west strip (planting bed + 2 palms, like the hero's strap-side garden).

## Build
- Script `blender/roof_garden.py` (rerunnable, puts everything in a `roof_garden` collection, so it can be removed in one go). Every piece is dropped onto the sloped deck by raycast.
- Assets already downloaded (CC0 / CC-BY, see `blender/CREDITS.md`): Quaternius palms (5 variants), Kenney lounge furniture, chaise lounger, Poly Haven fire pit, Tiles132A / Travertine / patio tiles / timber deck. Pergolas, sail, pools and lawn are modelled.
- The 5 existing simple palms are swapped for the same Quaternius palms so all 11 match (positions and planters kept).
- Check: hero-camera crop side by side with the reference crown, plus the top view; counts table above re-checked; triangle count reported (target ≤ 60 k for the whole garden).

## Not in this step
Warm dusk lighting (the garden will look flat until then), the helicopter parked on the pad (in the touch-up file; the hero has none — left as is unless you say so).

## Built (v1, 2026-12-07)
- `blender/roof_garden.py` applied to `blender/work/full_cast.blend` (backup `full_cast_pregarden.blend`). Collection `roof_garden` (160 objects, 53 k triangles) + hidden `roof_garden_lib` (shared prop meshes).
- Counts: 11 palms (5 touch-up planter spots re-planted with the Quaternius palms, originals hidden; 6 new), 2-lobe pool 9 × 5 m on a level stone plinth, 3.5 m jacuzzi, fire pit with a 300° ring bench, flower lawn with 5 flowering shrubs, pergola A (daybed + 3 pillows), pergola B (3 loungers), sail lounge (3 masts, 2 sofas, coffee table), ground-cover beds hugging the inside of both loop arms + 2 east-edge beds, 35 shrubs, 14 path lights.
- The roof deck is sloped (z 203.4–208.5), so pools/beds/benches sit on plinths levelled to their highest corner; props are dropped onto the deck by raycast.
- Layout change vs the sketch: our roof has no room west of the loop (deck edge ≈ 1 m outside the arm), so the "west strip" planting runs along the inside of the west arm instead.
- Meshopt-compressed props (palms, lounger, hedge, bushes) are decoded copies in `blender/props/` (`node blender/props/demeshopt.mjs in.glb out.glb`); Blender 5.1 can't import EXT_meshopt_compression.
- Evidence: `docs/cast/roof_garden_v1.jpg`, `docs/cast/roof_garden_v1_top.png`.
- Still reads sparser and colder than the hero: the deck is the touch-up's pale grey (hero: warm stone), and the hero's warmth is mostly lighting (lit beds, glowing pergolas, fire, pool light). Next: warm dusk lighting + deck material.

## v2: denser planting (2026-12-07)
- Beds: 12 ground-cover beds (east_s, east_n, pool_n, pool_s, jacuzzi ring, fire-pit ring, lawn, drum west, pergola A, plus the two loop-arm strips). 35 placed shrubs + 76 fill shrubs (seeded, ≈1 per 1.8 m², 0.9 m spacing). Totals: 250 objects, 97 k triangles.
- Evidence: `docs/cast/roof_garden_v2_top.png`, `docs/cast/roof_garden_v2_nw.png`.

## Lighting + final material pass (2026-12-07)
- Script `blender/lookdev_dusk.py` (rerunnable). Merges duplicate `.001` materials; warm stone deck, warm white slabs, lighter balustrade glass, low glass/interior glow, plant materials matte.
- Dusk light: world 0.55, low warm sun; `lookdev_lights` collection (32): palm uplights, pool + jacuzzi area lights, fire, canopy and path lights, drum wash. AgX Medium High Contrast, exposure 0.35.
- Evidence: `docs/cast/lookdev_dusk_v1.jpg` (reference | start of day | now), `docs/cast/roof_garden_v2_dusk_nw.png`.

## Open items
- Web budget: ribbon_suit 302 k + garden 97 k triangles. Needs instancing/decimation before GLB export.
- EEVEE shows light mottling on the strap join patches up close (Cycles is clean).
- Small teeth left on the crown loop's lower edge; thin touch-up perimeter rail; windows glow uniformly (no per-floor variation).
- Helicopter on the pad left as is.
