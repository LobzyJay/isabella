# Bronze cast: plan to finish it

Scope: only the bronze strap "cast" on the tower. Tower, podium, crown massing stay as they are.
Sources: hero dusk render, `Facade design.pdf` renders (f01–f08 in `docs/qa/`), ChatGPT strap sheets (shapes and topology only, never their numbers), `Isabella_Lookdev_V5.glb`, `full.blend`.

## What I found

Current state renders: `docs/cast/v5_glb_current.jpg` (V5 GLB, 4 sides) and `docs/cast/fullblend_current.jpg` (full.blend, its 5 cameras).

| | V5 GLB (Downloads, 22:49) | full.blend (22:45) |
|---|---|---|
| Strap topology | 15 named members: E01–E05, W01–W05, N/S terrace returns, crown loop, crown-to-E/W. Leaf/eye loops on each long face, like the hero render. **Closest to the reference.** | One mesh `ribbon_suit`, fewer and longer strands, more random paths. |
| Section | Thin round cords | Thin strips |
| Joins | 15 separate tubes overlapping at the joins; nothing fused | One object, but joins are overlaps |
| Cost | 1.37 M of the file's 2.19 M triangles are bronze (40 k per strap, 158 k crown loop, 28.8 k per drum louver) | 16 k faces |
| Export | trimesh export, Z-up data (lies on its side in Blender/three.js without a fix), no UVs | n/a |

Why it doesn't read as the reference:
1. **Too thin and round.** The renders show a flat polished band about 1.0–1.2 m wide and ~0.35 m deep, with softly rounded edges. It catches light as a bright face line. Round cords read as cables.
2. **Not one cast.** The reference straps flow into each other with smooth Y-joins and widen slightly at each join, like one bronze casting. Ours are separate pieces pushed into each other.
3. **Paths wobble.** There are small kinks and S-bends, and they run inside the slab noses in places (T-021: `ribbon_Eb`, `Wa`, `Wb` were 0.3–1.25 m inside). The reference curves are long, calm arcs.
4. **Too heavy for the web.** 1.37 M triangles for bronze alone.

## Plan

**0. Pick the master (your call, see questions).** My pick: take the V5 GLB strap paths (topology) into `full.blend` (scene, materials, cameras), replacing `ribbon_suit`.

**1. Graph first.** Pull each V5 tube's centreline (ring centroids). Snap every end to a junction node (another strap, crown loop, terrace ring, podium roof). Write `blender/cast_graph.json` (nodes, edges, which face). Check: zero free ends. Checked against the hero render and f01/f02/f05/f06 so every leaf, crossing and crown landing is present and counted.

**2. Fair the curves.** Resample each edge, smooth it to curvature-continuous arcs (no kinks), hold it at a constant 0.5 m stand-off outside the slab-nose envelope (never inside), with tangent continuity through each join.

**3. Section.** Flat band 1.1 m × 0.35 m, rounded edges (superellipse). The flat face is oriented to the facade normal, not a Frenet frame, so it never twists. It widens ~20 % over the last 3 m into each join.

**4. Fuse into one cast.** Sweep each member, boolean-union them into one mesh, then remesh only a ~3 m sphere around each join and smooth it, so each Y-join gets a cast fillet. The long runs keep clean swept topology. One object, one material, UVs with U along the length (for bronze anisotropy).

**5. Crown and terrace.** The crown loop becomes the lip that wraps the helipad drum, with straps landing into it the way the hero shows. The terrace returns wrap the sky terrace. Drum louvers become one instanced/merged mesh at a fraction of the triangles.

**6. Material.** Polished champagne bronze from the facade renders (base ≈ `#c9966b`, metal 1, roughness 0.22–0.28, light anisotropy along U). Slightly brighter edge highlight comes free from the rounded edges.

**7. Budget and export.** Whole cast ≤ 120 k triangles (from 1.37 M). Export Y-up, with names and UVs kept, Draco. Drop-in for the look-dev page.

**8. Check before you see it.** Filmstrip: render from the f01/f02/f05/f06 angles and the hero aerial, side by side with each reference. Numbers: free ends = 0, minimum clearance ≥ 0.3 m, max twist, curvature spikes, triangle count. Then your go-ahead before anything goes into the site.

## Update: master = full.blend, roof must match the hero render

Working copy: `blender/work/full_cast.blend` (your original in `00 Company/…/full.blend` is untouched).
Hero camera solved from the helipad ellipse and the tower outline: **4 px mean error** (`blender/work/herocam.json`, camera `cam_hero` in the working copy).
Evidence: `docs/cast/hero_match_v0.jpg` (hero | full.blend from the same camera), `docs/cast/roof_match_v0.jpg` (roof close-up), `docs/cast/hero_overlay_v0.jpg`.

Note: the hero is an AI render, so it isn't geometrically exact (for example, its helipad ellipse implies a flatter view than its tower). "Pixel for pixel" here means: same camera, edges within a few px where the image is self-consistent, and the same counts of every element.

### Roof: hero vs full.blend, what has to change
| # | Hero | full.blend now |
|---|---|---|
| R1 | Helipad on a **raised glazed drum** (~1 storey above the garden) at the far/left end, flush with the tower edge | Pad almost at roof level, near the middle |
| R2 | Dark pad deck, **one small yellow touchdown ring + H**, warm edge-light ring, outer bronze lip, **2 red beacons** on the rim | Pale deck, large white ring, ring of white dot lights, no beacons |
| R3 | Roof garden one level below the pad, following the scalloped plan; the right lobe steps down a floor (notch) | Flat white roof with a glass rail |
| R4 | ~14 palms (≈8 along the back edge, ≈6 front/middle), 3 pergola cabanas with daybeds, 1 large white umbrella canopy over a lounge, 1 oval pool + 1 round hot tub, 1 round fire pit with ring seating, curved lit planting beds, 1 flower bed, low edge planting all round | 4 palms, 2 banquettes, 1 table |
| R5 | Warm stone deck, everything lit warm at dusk | White/grey, unlit |
| R6 | One **wide bronze band** rises from the left face, wraps round the pad drum as its outer lip, and drops down the front face | Thin black cords knotted over the pad |

### Strap evidence from the video (3–10 s), `docs/cast/video_straps_close.jpg`
The physical model shows **flat polished bands** (about 1.2–1.5 m wide at scale, thin in depth), standing just off the slab edges. They rise **above the roof in arches** and converge on the bronze helipad. Every strap ends in another strap, the terrace ring or the crown: there are no free ends.

### Conflict to settle
The strap **paths** in the hero and in the physical model are different drawings (the hero has big eye/leaf loops; the video has long diagonals and arches over the roof). The full.blend `ribbon_suit` paths match neither closely from the hero camera.

## Parallel: props schedule
A separate agent is writing `docs/props-schedule.md` (furniture counts per zone; which surfaces are water, metal, gold/bronze, glass, deck, planting) and downloading CC0 palms, bushes, pool-deck flooring and loungers into `public/assets/3d/props/`. It does not touch the cast.

## Status, 2026-12-06 late
- **Roof = your touch-up crown.** `blender/work/full_cast.blend` = full.blend with the touch-up's `massing_crown`, `detail_crown` and `massing_ribbons` transplanted in (`blender/work/b_transplant.py`). Straps are identical to full.blend below 200 m; only the crown landing changed, which removed a strap that poked through the helipad. Dining pieces are left out. Evidence: `docs/cast/crown_touchup_in_full_v1.jpg`, `docs/cast/hero_match_v1.jpg`.
- **Cast fusion, first try, rejected:** a voxel remesh plus smoothing at the joins (`blender/suit_cast.py`, off by default, `CAST=1` to run) fused everything into one casting but left the bands lumpy. Next try: rebuild the join regions only, as a smooth distance-field blend, and keep the clean swept bands everywhere else.
- **Still open vs the hero:** strap weight and colour (they read thin and dark), the roof garden (palms along the edge, planting beds, pool/hot tub), and warm dusk lighting.

## Strap joins: cast fillets (done for the 6 facade joins)
- `blender/suit_joins.py` (plain python) rebuilds every strap run as an exact distance field of the build's own band: the 1.5 × 0.6 m rounded section, the same sections, taper and buried branch tips. At each junction it blends the runs with a smooth minimum (fillet radius `JOIN_K` = 1.6 m), so each fork swells into one cast fillet. Buried branch tips fade out inside the parent so there is no step. Only the region the blend changes is meshed.
- `blender/suit_joins_stitch.py` (Blender) cuts the suit across every arm, drops the old crease region and drops in the patch. Each patch runs 0.5 m past its cut, 1 cm inside the band, so there is no open seam. Debug: `JOIN_DEBUG=1` paints the patches red.
- Joins done: J_vee, TIP, J_arch, J_mid, SE, NE1. Suit is 16.6k → 88.7k faces. Evidence: `docs/cast/joins_before_after_v1.jpg` (top before, bottom after), `docs/cast/joins_patches_debug.jpg`.
- Not done: the crown landings (CR1, CR2, RW above 199 m) where straps meet your touch-up crown loop. Those need the same treatment against the loop mesh.
- Pre-join file kept as `blender/work/full_cast_prejoins.blend`.

## Crown landings: what is actually there (before changing anything)
Plan and side views: `docs/cast/crown_tails_now.jpg` (loop red, straps gold); close-ups: `docs/cast/crown_landings_before.jpg`.
The touch-up loop is a flat, tilted teardrop: it wraps the pad at the south and comes to a point at the north end. The straps mostly **don't land on it**:
1. **RW (west, y ≈ −3):** the roof-perimeter strap's two ends meet each other 1.6 m beside the loop without touching it.
2. **South V tip:** the west arch strap and the vee strap meet at a point **below** the loop (z ≈ 206–208), off the south end. It is a free point, not on the loop.
3. **Arch crossing:** the west arch rises **through** the loop plane and out the other side, on both the west and east views.
4. **Stub under the pad (east):** a short strap piece ends free under the pad.

### Proposed fix (one cast, no free ends)
- 1 → blend the two ends and the loop into one fused node (cast fillet).
- 2 → carry the V tip up ~6 m and merge it tangentially into the loop where it wraps the pad (south-west), as one fillet.
- 3 → where the arch meets the loop, make a fused X-join (filleted both sides) instead of a pass-through.
- 4 → extend the stub into the loop's east side and fuse it, or remove it if you'd rather.

## Crown landings — status (2026-12-07)

- `blender/suit_crown.py` builds one SDF patch for the crown (loop + nw_edge head + new vee tail + upper_east_top halves). Run with `CROWN_K=0.5` (k 1.6 webbed parallel members into flat membranes and was rejected).
- Stitched into `blender/work/full_cast.blend` (backup: `full_cast_precrown.blend`). The stitch now also drops loose crumbs under 400 faces above z 190 (`MIN_PART`, `CRUMB_Z`); this removed the leftover vee-stub sliver.
- Fixed: arch fuses into the loop as a Y; old vee stub gone; V tail rises into the loop; RW ends fused.
- Still open: crease and a dark slot where nw_edge runs alongside the loop and merges into it (west/south-west views); small notch at the loop's north tip.
- Evidence: `docs/cast/crown_landings_after_v1.jpg`, `docs/cast/crown_tails_after_v1.jpg`.

### Crease fix (v2)
- nw_edge overlapped the loop by half its width for ~25 m (pts 26–50, centrelines 1.4–2.1 m apart) → slot + crease.
- Now `NW_CUT=54 LOOP_NW=152`: the strap leaves the loop where they separate and merges tangentially at ring 152. Loop region forced to cover every ring the old stretch lay along; dead samples marked keep for the patch (they were discarding loop faces → ragged tears).
- Applied to `full_cast.blend`. Evidence: `docs/cast/crown_landings_after_v2.jpg`.
- Next: user-marked east roof edge where `upper_east_top` dives down the facade at y≈+8 (`docs/cast/crown_east_edge_now.jpg`).

### East roof edge (user's red mark, option A)
- `upper_east_top` used to start its dive at the NE corner (y ≈ +12.7), so from above it read as a free end along the east edge.
- `blender/suit_eastedge.py`: new span between run points 262 and 334 holds z ≈ 198.4 at x ≈ 18.9 down to y ≈ +1, then dives (x follows the old facade-hugging x(y)) and rejoins at y ≈ −11.5, z 173. Tunable: `EE_LO EE_HI EE_Z EE_X EE_Y`.
- Classifier needs the crown loop + all nearby runs as outside samples, else the 30 m delete radius eats the loop (first attempt did).
- Applied to `full_cast.blend` (backup `full_cast_preeast.blend`). Evidence: `docs/cast/east_edge_before_after.jpg` (top = before), `docs/cast/crown_tails_after_v3.jpg`.

## Strap weight and colour — plan (2026-12-07, approved "Yes, both")

Filmstrip: `docs/cast/strap_weight_colour_options.jpg` (REF | A now | B colour | C colour + 2.7 m wide preview).

**What is measured now**
- Facade straps: section 1.5 m wide × 0.6 m deep (`suit_graph.json` → `section`). From the hero angle the strap reads ≈ 0.3 of a floor pitch wide.
- Video frames: ≈ 0.5 of a floor pitch. Hero render: ≈ 0.65. So ours is about half the video weight.
- The touch-up crown loop (the roof we kept) is ≈ 3.1 m × 1.05 m in section, so the facade straps are half the width of the loop they land on.
- Colour: `bronze.001` base (0.55, 0.36, 0.20), metallic 1, roughness 0.28. The world is a flat grey at strength 0.35, so a fully metallic strap has nothing bright to reflect and renders almost black (A). The web build already uses the `kiara_9_dusk` HDRI.

**Proposal**
1. Colour (cheap, reversible): champagne bronze base (0.80, 0.55, 0.32), roughness 0.22, and put the site's `kiara_9_dusk` HDRI in the Blender world so lookdev renders match what the browser will reflect. Remap the duplicated `bronze.001` back to one `bronze` material. (B)
2. Weight (real rebuild, not the preview hack): section 2.7 m × 0.8 m, corner radius 0.3 m. Rebuild the sweep, then re-run the facade joins, crown landings and east-edge patches on the new section. Spacing check: no two facade runs come closer than 3.6 m centre-to-centre away from their junctions, so 2.7 m bands keep at least 0.5 m clear. (C)
   - C in the filmstrip is a displacement preview only; the step on the right strap is a seam of that preview, not something the rebuild would have.
3. Check: same filmstrip from the hero, close and crown views; free ends = 0, min clearance ≥ 0.5 m, triangle count reported.

Not in this step: warm dusk lighting, roof garden.

### Strap weight and colour — done (2026-12-07)
- Section is now 2.7 × 0.8 m, r 0.3 (`suit_graph.json` section, `build_tower.py` SUIT_W/D/R). The pre-join sweep was re-formed in place (every vertex mapped from the old rounded rectangle to the new one in its run's frame) → `blender/work/full_cast_prejoins_w27.blend`. Then the facade joins, crown landings (`suit_crown_w27rk.npy`) and east edge (`suit_eastedge_w27o.npy`) were rebuilt on the new section.
- Colour: one `bronze` material (was `bronze.001`), base (0.80, 0.55, 0.32), metallic 1, roughness 0.22; Blender world = `kiara_9_dusk` HDRI (absolute path), same as the site.
- Fixes found on the way: patch faces were wound inside-out (stitch reversed marching-cubes winding) — now outward, which matters for back-face culling on the web. Crown loop's polygon section now gets 0.12 m rounded edges in the patch (`LOOP_ROUND`) so marching cubes stop saw-toothing them.
- Result: `docs/cast/strap_weight_colour_after.jpg`, `docs/cast/strap_weight_colour_after_close.jpg`. `ribbon_suit` = 301.6 k triangles (patches are dense; decimation is part of the web-budget step).
- Known leftovers: EEVEE shows the join patches slightly mottled/darker at very close range (Cycles renders them seamless — screen-space reflection artefact); a few small teeth remain on the loop's lower edge; the touch-up's thin perimeter rail around the NE roof is unchanged.
- 1.5 m state kept: `blender/work/full_cast_w15.blend` and `blender/work/w15/` (npys + old graph).
