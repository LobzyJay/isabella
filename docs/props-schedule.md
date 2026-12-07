# Isabella exterior: props and material schedule

Sources counted: `Facade design.pdf` (14 renders; p.6 is the hero dusk aerial: helipad crown, sky terrace pools, podium pool, streets), p.7 (alternative crown with dining), p.9 (covered sky-terrace / pool lounge, eye level), p.10-12 (podium pool deck and entrance close-ups), p.13-14 (ground floor, canopy, drop-off). Current model checked: `Isabella_Lookdev_V5.glb` (446 nodes, 13 materials, no textures).

Counts are per zone. **(est.)** means the renders disagree or the object is too small to count exactly; the number is my best single figure, with the range in brackets. Where the renders differ between versions, the hero aerial (p.6) wins, as in the brief.

All local paths below are under `public/assets/3d/`. Licences: CC0 unless marked **CC-BY** (credit in `blender/CREDITS.md`).

## What the V5 GLB already has (do not duplicate)
| Zone | Existing nodes (material) |
|---|---|
| Crown roof | `Roof_deck_main` (Ivory), `PlanterShell_00-04` + `PlanterFill_00-04` (Ivory / Green), `CabanaRoof_0-1` + 8 `CabanaPost_*` (Ivory) |
| Helipad | `Helipad_surface` (DarkRoof), `H_left/H_right/H_bar`, `Helipad_cap`, `Helipad_drum_glazing`, `PadLight_00-17` (18 lights) |
| Sky terrace (L28-29) | `SkyPool_0-1` (Water), `Terrace_pier_28_00-07` (Ivory), `Tower_29_terrace_glass` |
| Podium roof | `Podium_pool_water` (Water), `Podium_pool_deck` (Ivory), `Lounger_00-06` (Deck; 7 box blockouts at y = -17, about 35 m from the pool, which sits at y 18-36: worth checking with the modeller) |
| Ground | `Lobby_pier` x34, `Double_height_lobby_glazing`, `Podium_ground_glazing`, `Podium_ground_plinth` |
| Missing entirely | palms, shrubs, umbrellas, fire pits, lounge sofas, crown pools, entrance canopy props, fountains, sculptures, bollards, street lamps, cars, roads |

---

## 1. Crown roof garden (L49 roof, around the helipad drum)
Reference: p.6 crown close-up (primary), p.7 (alternative dining version), p.1/p.5 silhouettes (palm tops above the parapet).

| Item | Count | Notes | Source asset | Local path |
|---|---|---|---|---|
| Palms, medium 5-7 m | 8 (est. 7-10) | Clusters: 4-5 along the east edge behind the helipad, 3-4 along the west edge | Quaternius Palm Trees, variants 1/2/4 | props/palms/quaternius_palm_trees/palm_trees_5var.glb |
| Palms, small 3-4 m | 3 (est.) | In the lawn islands | Quaternius Palm Trees, variants 3/5 | same |
| Cabana / pergola with daybed | 1 | White frame, flat slatted roof, daybed with cushions | Gap: no good CC0. Keep the GLB `CabanaRoof_0` blockout; add a daybed from Kenney `loungeSofaLong` + `loungeSofaOttoman` | props/furniture/kenney_lounge/ |
| Sail-canopy lounge | 1 | White tensile canopy over a lounge with 2 sofas and a table; the GLB's `CabanaRoof_1` covers its place | Model it (curved sail plane) | n/a |
| Lounge sofa sets | 3 (est. 3-4) | Under the sail, beside the lawn, inside the helipad drum lounge | Kenney `loungeSofa`, `loungeSofaCorner`, `loungeDesignSofa`, `tableCoffee` (re-material: ivory fabric, bronze frame) | props/furniture/kenney_lounge/ |
| Round sunken fire pit with ring seating | 1 | Lit amber bowl ringed by a curved banquette | Poly Haven `stone_fire_pit` + ring of `loungeDesignSofaCorner` | props/furniture/stone_fire_pit/ |
| Plunge pools | 2 | One free-form two-lobe pool by the drum, one round jacuzzi by the sail lounge (about 3 m) | Geometry (modeller). Material: Tiles132A + water | props/materials/Tiles132A/ |
| Lawn islands (free-form) | 3 | Bright green turf with a pink flower bed in the middle one | Material only (Green, slight noise) | n/a |
| Perimeter planters | 5 (as in GLB) plus a continuous planting strip on the west edge | Shrubs inside: 4-6 per planter | Quaternius `bush.glb`, `bushes_3var.glb`; Kenney `plant_bushDetailed` for far LOD | props/plants/ |
| Bollard / garden lights | 12 (est. 10-16) | Small warm points along paths | Emissive cylinders (no asset needed) | n/a |
| p.7 alternative only | 3 round banquette booths, 6 dining tables, 24 chairs, 4 palms in round planters | Use only if the dining crown version is chosen | Kenney `tableRound`, `chairRounded` | props/furniture/kenney_lounge/ |

**Materials, crown:** deck = warm stone (`patio_tiles`, tinted toward ivory) with timber (`wood_floor_deck`) under the cabana; pools = Tiles132A + Water; parapet and planters = Ivory render; glass balustrade = clear glass with a bronze top rail; cabana posts = Ivory; canopy = white fabric (sheen); lawn = Green; fire bowl = dark bronze + amber emissive.

## 2. Helipad (on the drum above the crown)
Reference: p.6, p.7.

| Item | Count | Notes | Source | Path |
|---|---|---|---|---|
| Edge lights | 18 (in GLB, matches p.6: 16-18) | Warm white emissive | GLB `PadLight_*` | n/a |
| Touchdown circle + H | 1 | Yellow-amber ring, white H (p.6); p.7 shows a warm ring | GLB `H_*`; ring as a decal or thin torus | n/a |
| Parked helicopter | 0 on the pad in p.6; 1 in flight in p.1/p.5/p.6 | Already shortlisted in CREDITS (Quaternius / Sketchfab CC-BY) | not downloaded | n/a |
| Drum glazing + louvres | 1 drum | Warm-lit lounge behind the glass | GLB | n/a |

**Materials, helipad:** pad = dark charcoal anti-skid (DarkRoof, roughness ~0.8); markings = white / amber paint; drum = WarmGlass + bronze louvres (`Drum_louver` x22 in GLB).

## 3. Sky terrace (L28-29, bronze ribbon ring)
Reference: p.6 sky-terrace close-up (primary), p.9 (eye-level pool lounge; the same scheme seen from inside), p.2/p.3/p.8 (glazed lit band).

| Item | Count | Notes | Source | Path |
|---|---|---|---|---|
| Pools | 2 (in GLB) | Free-form, turquoise, lit from within | GLB `SkyPool_0-1`; material Tiles132A + water | props/materials/Tiles132A/ |
| Palms, medium 4-6 m | 4 (est. 3-5) | 1 east end, 2 by the right pool, 1 west | Quaternius Palm Trees | props/palms/quaternius_palm_trees/ |
| Sun loungers | 8 (est. 6-10; p.9 shows a row of about 8 with sage cushions) | White frame, cream cushions | CC-BY chaise (re-material) | props/furniture/lounger_chaise/lounger_chaise.glb |
| Parasols | 2 (p.9) | White, round market type | CC-BY Zsky parasol (square; re-material white) | props/furniture/parasol_zsky/parasol.glb |
| Lounge sofa + round marble coffee table + pouf | 1 set (p.9 foreground), plus 1 round lounge in p.6 (west) | | Kenney `loungeDesignSofaCorner`, `tableCoffee`, `loungeSofaOttoman` | props/furniture/kenney_lounge/ |
| Potted large-leaf plant (bird of paradise) in a bronze pot | 2 (est.) | | Kenney `pottedPlant` (stand-in) or Quaternius bush in a bronze cylinder | props/furniture/kenney_lounge/pottedPlant.glb |
| Sculpted white columns | 8 (in GLB as `Terrace_pier_28_*`) | p.9 shows a spiral fluted relief: a normal map job, not a prop | n/a | n/a |

**Materials, sky terrace:** deck = polished beige stone (`patio_tiles` / `Travertine009`, low roughness ~0.3, warm reflections in p.9); pool = Tiles132A mosaic + Water; soffit = timber slats (`wood_floor_deck`, p.9) with linear LED; columns = Ivory with a fluted normal; balustrade = glass with a bronze cap; ribbons = Bronze (owned by the other session).

## 4. Podium roof pool deck (about L6, about 27 m)
Reference: p.6 podium close-up (primary count), p.10, p.11, p.12 (close-ups; these show a richer deck than p.6).

| Item | Count | Notes | Source | Path |
|---|---|---|---|---|
| Sun loungers | 8 (p.6: 8 in a row on the tower side; p.11/12 add 4 at the far end; est. 8-12) | White frame, white cushion | CC-BY chaise | props/furniture/lounger_chaise/lounger_chaise.glb |
| Parasols | 3 (p.10: 2, p.12: 3) | White | CC-BY Zsky parasol | props/furniture/parasol_zsky/parasol.glb |
| Cabana with curtains + daybed | 1 (p.12) | White frame, sheer curtains | Gap: model 4 posts + roof + curtain planes, reusing the crown cabana build | n/a |
| Round pavilion bar | 1 (p.10/11/12) | Bronze slatted cylinder with a flat disc roof, warm-lit, bar inside | Geometry (modeller). Material: Bronze slats + WarmGlass | n/a |
| Lounge sofa set + coffee table | 1 | | Kenney `loungeSofa` + `tableCoffee` | props/furniture/kenney_lounge/ |
| Round sunken fire-pit lounge | 1 (p.11/12) | Circular sofa around a fire bowl | `stone_fire_pit` + `loungeDesignSofaCorner` x2 | props/furniture/stone_fire_pit/ |
| Dining tables + chairs | 4 tables, 16 chairs (est., p.12) | Near the pavilion | Kenney `tableRound`, `chairRounded` | props/furniture/kenney_lounge/ |
| Palms in pool islands | 4 (2 islands x 2; p.11/12) | Round island planters in the water | Quaternius Palm Trees, 4-6 m | props/palms/quaternius_palm_trees/ |
| Palms at the deck edge / corners | 4 (est. 3-5) | | same | same |
| Edge flower planters | continuous along the outer balustrade (about 6 runs) | Pink/red flowering shrubs | Quaternius `bush_flowers.glb`, `bushes_3var.glb` | props/plants/ |
| Potted palms / bronze pots | 3 (p.10) | | Kenney `pot_large` + small palm variant | props/plants/kenney_plants/pot_large.glb |
| Bronze ribbon sculpture on a round plinth | 1 (p.10) | Same language as the straps | Model it (sweep); Bronze | n/a |
| Lanterns / bollards | 10 (est. 8-12) | Warm points | Emissive primitives | n/a |

**Materials, podium deck:** deck = warm beige stone pavers (`patio_tiles`) with travertine coping around the pool (`Travertine009`); pool = Tiles132A + Water (bright turquoise, emissive underwater lights); balustrade = clear glass + bronze cap rail; podium bands = Ivory; screens = PodiumScreen (bronze, medallion, amber backlight; already in GLB); pavilion = Bronze slats.

## 5. Ground floor, entrance and forecourt
Reference: p.10-14, p.1/p.3 (fountain at the corner).

| Item | Count | Notes | Source | Path |
|---|---|---|---|---|
| Entrance canopy | 1 | Free-form white shell with a bronze edge and warm underside LED (p.12/13) | Geometry (modeller) | n/a |
| White tree-like columns | 6 visible (p.14; the GLB has 34 `Lobby_pier`) | Geometry, not a prop | n/a | n/a |
| Bronze ribbon sculptures on round fountain plinths | 2 (p.10: one by the bus stop, one at the entrance corner) | Pool with a lit rim | Model; Bronze + Water | n/a |
| Forecourt fountain with jets | 1 (p.1/p.3, corner plaza) | Round basin, central jets | Model; Water + emissive jets | props/materials/Travertine009/ (basin rim) |
| Large planters with small trees along the glazing | 10 (est. 7-12; p.13 shows 7, p.10 about 10) | Bronze/gold cylinders | Kenney `pot_large` (re-material bronze) + Quaternius `bush.glb` / small palm | props/plants/ |
| Flower beds by the entrance | 2 (p.12/13) | Pink bougainvillea | Quaternius `bush_flowers.glb` | props/plants/quaternius_bush_flowers/ |
| Low hedges along the frontage | 4 runs (est.) | | Quaternius `hedge.glb` | props/plants/quaternius_hedge/hedge.glb |
| Bollard lights | 14 (est. 10-16; p.12) | Along the kerb and the drop-off | Emissive primitives | n/a |
| Cars at the drop-off | 3 (p.13: 2 black sedans + 1 white; p.14: 3) | | Quaternius Car / SUV (shortlisted) | not downloaded |

**Materials, ground:** paving = polished dark grey granite with reflections (wet look, p.13): not downloaded yet (Poly Haven `granite_tile_02` or `large_floor_tiles_02` are good candidates); glazing = WarmGlass with bronze mullions; canopy = Ivory with a bronze edge; planters = Bronze; fountain = Water + Travertine rim.

## 6. Streets and site
Reference: p.6 (aerial, primary), p.1, p.2, p.5.

| Item | Count | Notes | Source | Path |
|---|---|---|---|---|
| Street palms, tall 8-12 m | 24 (est. 20-30 within the hero frame) | Both sides of the two roads around the block, about 15 m apart, plus the median | Quaternius Palm Trees (scale up) or Kenney `tree_palmTall` / `tree_palmDetailedTall` for far LOD | props/palms/ |
| Broadleaf trees / shrubs in the green | many (background) | Pink-flowering trees in p.6 | Quaternius `bush_flowers.glb` scaled up for far LOD | props/plants/ |
| Median hedges / shrub strips | 2 medians | | Quaternius `hedge.glb`, Kenney `plant_bushLarge` | props/plants/ |
| Street lamps | 30 (est. 25-40 in frame; about 25 m spacing on both sides) | Warm sodium-like point | Quaternius Street Light (shortlisted, CC0) | not downloaded |
| Cars | 25 (est. 20-30 in p.6) + 2 buses | Motion-blurred in p.1; static in p.6 | Quaternius Car / SUV (shortlisted, CC0) | not downloaded |
| Context blocks | 8-10 mid-rise white blocks | Out of scope here (another task) | n/a | n/a |

**Materials, streets:** asphalt = dark, slightly wet (roughness ~0.5) with white/yellow lane paint; kerbs = light concrete; pavements = grey pavers; grass = Green.

---

## Material map (all zones)
| Class | Surfaces | Material / texture | Status |
|---|---|---|---|
| Water | Podium pool, 2 sky pools, 2 crown pools, fountains | Water (GLB) + `textures/water_normal/waternormals.jpg` (MIT, already in repo); pool floor = Tiles132A; underwater emissive lights | Normal map: no CC0 alternative found on Poly Haven / ambientCG; keep the three.js one or generate one procedurally |
| Pool tile | Pool floors and walls | `props/materials/Tiles132A/` (turquoise mosaic) | Downloaded |
| Pool coping / stone edge | Pool rims, fountain rims, sky-terrace floor | `props/materials/Travertine009/` | Downloaded |
| Stone deck | Podium deck, crown deck, sky terrace | `props/materials/patio_tiles/` (warm beige pavers) | Downloaded |
| Timber | Cabana floors, sky-terrace soffit (p.9) | `props/materials/wood_floor_deck/` | Downloaded |
| Gold / bronze | Ribbons (other session), crown lip, canopy edge trims, balustrade cap rails, planters, pavilion slats, sculptures, drum louvres, podium screens | Bronze (GLB) + `textures/brushed_bronze/` | Existing |
| Metallic (non-bronze) | Lounger frames (white powder-coat), parasol poles, lamp posts | Ivory-white metal, roughness ~0.4 | Use the material library |
| Glass | Tower glazing (navy), podium and lobby glazing (WarmGlass), balustrades (clear), drum | Glass / WarmGlass (GLB) | Existing |
| White render / concrete | Balcony bands, podium bands, parapets, planters, columns, canopy | Ivory (GLB) + `textures/white_plaster/` | Existing |
| Fabric | Cushions, cabana curtains, sail canopy, parasols | Cream/ivory with sheen ~0.3 | Use the material library |
| Planting | Palms, shrubs, hedges, lawns | Asset textures (webp) + Green | Downloaded |
| Emissive | Pad lights, bollards, lanterns, fire bowls, underwater lights, LED strips | EdgeLight (GLB), warm amber | Existing |

## Totals to place (hero-frame figures)
| Item | Crown | Helipad | Sky terrace | Podium deck | Ground | Streets | Total |
|---|---|---|---|---|---|---|---|
| Palms | 11 | 0 | 4 | 8 | 3 (potted) | 24 | **50** |
| Sun loungers | 0 | 0 | 8 | 8 | 0 | 0 | **16** |
| Parasols | 0 | 0 | 2 | 3 | 0 | 0 | **5** |
| Cabanas / sail lounges | 2 | 0 | 0 | 1 | 0 | 0 | **3** |
| Round pavilion bar | 0 | 0 | 0 | 1 | 0 | 0 | **1** |
| Lounge sofa sets | 3 | 0 | 2 | 1 | 0 | 0 | **6** |
| Fire pits | 1 | 0 | 0 | 1 | 0 | 0 | **2** |
| Dining tables / chairs | 0 / 0 | 0 | 0 | 4 / 16 | 0 | 0 | **4 / 16** |
| Planters (large) | 5 | 0 | 2 | 3 | 10 | 0 | **20** |
| Shrub / flower runs | 6 | 0 | 0 | 6 | 6 | 2 medians | about 20 runs |
| Pools / fountains | 2 | 0 | 2 | 1 | 3 (fountain + 2 plinths) | 0 | **8** |
| Sculptures | 0 | 0 | 0 | 1 | 2 | 0 | **3** |
| Bollards / lanterns | 12 | 18 pad lights | 0 | 10 | 14 | 0 | about 54 |
| Street lamps | 0 | 0 | 0 | 0 | 0 | 30 | **30** |
| Cars / buses | 0 | 0 | 0 | 0 | 3 | 25 / 2 | **28 / 2** |

## Implementation notes
- Instance everything repeated (palms, loungers, bushes, bollards, lamps) with `InstancedMesh`; at 50 palms x about 400 tris the palms cost about 20k tris in total.
- Quaternius palms GLB: 5 variants as separate nodes, but each sits at x ≈ 100-123 (their pack layout). Zero each node's x/z position on load. Leaves use alpha BLEND: switch to `alphaTest: 0.5` and `transparent: false` to avoid sorting problems.
- Kenney GLBs use `KHR_materials_unlit`; swap in library MeshStandardMaterials on load (ivory fabric, bronze frame).
- Lounger (CC-BY) is teal/grey in the source: re-material to a white frame and cream cushion. Its native length is about 0.78 units; scale it to about 2.0 m.
- Parasol is about 4.9 x 3.8 units; scale it to about 2.8 m across.
