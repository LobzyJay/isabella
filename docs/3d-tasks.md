# Isabella tower: 3D task board

Owned by overlay-qa. Geometry tasks go to `archviz-modeler`, materials, lighting and assets to `threejs-lookdev`.
Rerun QA after each change:
`/Applications/Blender.app/Contents/MacOS/Blender -b <scratchpad>/out/isabella_massing.blend --python blender/qa_cameras.py -- docs/qa`
(about 2.5 min; writes `docs/qa/*_ref|render|overlay|edges|mask.png` and `docs/qa/scores.json`).

Reference ranking: the physical model video (0 to 10 s) comes first. Where the model doesn't show a part (east face, south end, roof),
the Facade design PDF renders and the video render section (13 to 22.5 s) decide. Conflicts are noted in each task.

## Summary: round 1 (2026-12-06, .blend saved 00:38:31)

| Frame | Camera | Silhouette IoU | Known-point error | Ribbon offset | Notes |
|---|---|---|---|---|---|
| t000 (0 s, north end) | solved from 6 points, height prior | **0.841** | 35.1 px (max 82 px at the terrace slab, east edge) | 75.4 px | camera fixed: the earlier solve put it below ground (z −7 to −15 m) and the render came out blank; it now sits at z 32.7 m |
| t020 | interpolated + IoU search | 0.882 | n/a | 72.9 px | |
| t040 | interpolated + IoU search | 0.869 | n/a | 56.6 px | the gold "Isabella" title rule pollutes the mid band of the reference mask (ref width reads as 786 px) |
| t060 | interpolated + IoU search | **0.940** | n/a | 54.5 px | best frame |
| t080 | interpolated + IoU search | 0.875 | n/a | 67.8 px | camera unreliable (search stalled at s = 0.555, the same as t060), see T-014 |
| t095 (9.5 s, west face) | solved from 7 points | **0.852** | 17.3 px | 60.6 px | |
| base1 / base5 / base9 | crops (328, 2352, 1500×850) of the t = 1/5/9 s frames, matched at NCC 0.97 | overlays only | projected podium corners in scores.json | n/a | |
| elev p.6, east (ortho) | bbox-fitted | 0.845 | n/a | n/a | slightly better than the west fit (0.835): the drawing is read as the **east** face (crown high on the left, mirroring the video's west face) |
| facade f01/f02/f04/f05/f06 | orbit, azimuth set by eye | not scored | n/a | n/a | side-by-sides only: `docs/qa/facade_sheet.jpg` |

### Section scores (round 1): edge chamfer in reference px (lower is better), ribbon chamfer where bronze is in view

| Section | Frames: edge chamfer | Ribbon chamfer | Tasks |
|---|---|---|---|
| a crown, roof, crown loop | t000 15.6 · t060 8.0 · t095 9.4 | 37.3 · 29.2 · 44.1 | T-006 |
| b upper ribbons and crossings | t000 12.2 · t060 10.2 · t095 9.6 | 45.9 · 39.4 · 49.9 | T-004, T-005 |
| c sky terrace | t000 7.4 · t060 7.0 · t095 6.1 | 62.7 · 45.9 · 67.0 | T-001 |
| d typical bay (slab nose, balustrade, mullions) | t095 7.3 | n/a | T-007, T-010 |
| e podium roof and pool | base5 9.4 · base9 12.2 · t000 14.1 | n/a | T-002 |
| f podium screen floors | base5 9.7 · base9 13.7 | n/a | T-008, T-012 |
| g ground floor arches, piers, entrance | base5 14.2 · base9 14.7 | n/a | T-012 |
| h site: roads, islands, fountain | base1 31.9 · base5 19.9 · base9 20.8 | n/a | T-016 |

Crops are `docs/qa/sec_<section>_<frame>.png` (reference | render | edges, red = reference, cyan = render). Each crop is the section's world-space box projected through that frame's matched camera.
The edge chamfer counts texture edges too (planting, signage), so treat it as a per-section baseline to beat, not an absolute.
A detail-level target is ≤ 5 px.

Trend: the modeller's own round had t095 IoU 0.776 / 17.3 px and t000 IoU 0.744 / 40.2 px. That was a cruder mask with comb artefacts.
The new envelope mask treats reference and model the same way, so these numbers are the baseline from here on and are not a like-for-like gain.
Ribbon offsets are now measured against a bronze mask that drops horizontal runs (slab glow) and the terrace band. The modeller's old ~61 px figure counted terrace lights as ribbon.
Scale: about 10.4 px/m at the tower in t000/t095 (full-res reference pixels), and 5.4 px/m in the elevation.

## Camera status (round 2, 01:23 .blend): QA on hold for camera-dependent scores

`blender/qa_camsolve.py` solves 9 video frames (t = 0, 1, 2, 4, 5, 6, 8, 9, 9.5 s) with Levenberg-Marquardt over one shared focal length plus a 6-dof pose per frame.
It fits 5–6 traced points per frame (roof lip, tower base slab ends, podium deck edge, first podium band), matched to the model's silhouette tangent vertices. The overlays are `docs/qa/camera_fit_sheet.jpg` and `docs/qa/camfit/*.png` (green = traced, red = projected).
Result: shared focal 91 mm (36 mm equivalent). Mean / max error per frame: t0 44.7/162.9 (the max is the crown tip, which is checked but not fitted), t1 43.6, t2 50.4, t4 40.1, t5 48.1, t6 29.5, t8 36.2, t9 16.9, t9.5 22.7 px.
**Target (< 3 px mean, < 6 px max) not met.**
Fitting each frame alone with its own focal length leaves 8–23 px RMS, and the fitted lenses scatter from 77 to 129 mm. Hand tracing is reliable to about 5 px, so most of the residual is the model disagreeing with the reference, not camera error.
Any camera anchored on model points absorbs the geometry errors these tasks are meant to measure. Camera-dependent scores and verdicts (video IoU, ribbon offsets, sections, base crops) are therefore withheld until the cameras are solved independently of the model, see T-017.
The elevation scores below come from an orthographic, bbox-fitted view and do not depend on these cameras.

| Elevation p.6 (east) | Round 1 (00:38) | Round 2 (01:23) |
|---|---|---|
| IoU | 0.845 | **0.898** |
| Band 0 (top) left / right / width, px | −20.5 / +8.5 / +29.1 | −25.2 / −26.2 / −1.0 |
| Bands 1–3 left offsets, px | +15 to +21 | +4.7 to +10.2 |
| Bands 1–3 right offsets, px | +27 to +33 | −3.7 to −11.5 |
| Bands 1–3 width, px | +3 to +12 | −14 to −17.5 (≈ 3 m narrower than p.6) |
| Band 4 (podium) width, px | −7 | −16.5 |

At 5.4 px/m.

## Tasks (highest visual impact first)

### T-001 · fixed, awaiting QA (archviz-modeler) · sky terrace is a thin flat slot, not a deep double-height loggia
Frame: t000 (`docs/qa/terrace_t000_pair.jpg`, left = reference, right = render) and t095 (`docs/qa/terrace_t095_pair.jpg`).
Observed: the reference opening runs from soffit edge to planter top over ≈110 full-res px at y≈1200–1320 in t000. That is ≈3 floor pitches (pitch ≈37 px), ≈10.5 m.
The render shows one pale slot ≈80 px (≈7.7 m) with no depth reading, a flat white soffit, no columns and a flat green strip, and it sits ≈30 px (≈3 m) higher than the reference.
Reference reads as: a deep cut that wraps the north-west corner and continues along the west face (t095 left edge, y≈1430–1520); a warm-lit curved soffit ceiling with downlights; 3–4 slender white round columns set ≈⅓ of the way back; dense planting (palms and shrubs) along a curved white planter/balustrade lip that follows the two north lobes; lit glazing set back behind the columns (the depth reads as ≥6 m from slab edge to glass).
The bronze strap rises from the lower-left, sweeps up and over the opening, and drops past it on the right. It stands proud of the facade as a broad band (≈8–10 px wide ≈ 0.8–1 m), not a thin wire hooking round the slot.
Expected: an opening of 10–11 m (3 floors) at the reference height; a glass line ≥6 m behind the slab edge; a lit soffit; 3–4 columns of ≈0.8 m diameter; a curved planter lip with plant geometry; the strap passing in front of the opening.
Done when: on t000 the soffit and planter edges in `t000_edges.png` lie within 8 px of the reference edges; the opening height is 100–120 px; the terrace band rows match within 10 px on t095; and a terrace crop shows the columns, planting and set-back glass.

### T-002 · fixed, awaiting QA (archviz-modeler) · podium roof is a flat white plate; needs the pool deck
Section: e_podroof. Frames base5, base9, t000 (`docs/qa/sec_e_podroof_base5.png`, `sec_e_podroof_base9.png`; each is reference | render | edges). Edge chamfer: base5 9.4 px, base9 12.2 px, t000 14.1 px.
Observed: the reference podium roof has a free-form turquoise pool on the north-west S-corner, ≈40 % of the north-west roof length (base5 crop x≈100–560 of 1500), with a rounded white coping.
It also has palms in planters spaced ≈60–70 px (≈4–5 m) along the roof edge (≈12 along the west edge in base5), a warm-lit deck, and a glazed top floor with a white balustrade set back ≈1 bay (≈3–4 m) under the deck edge.
Below that are 3–4 curved white bands whose noses follow the S-curve.
The render has a flat white plate, a sliver of pool, no planting, no deck lighting and no setback, and the tower base sits on it as a dark band.
Expected: a free-form pool basin (coping 0.6 m, water inset 0.3 m below the deck) on the S-corner; placeholder palms (cone and sphere, about 6–8 m tall) in square planters every 4.5 m along the west and north edges.
Final palms come from threejs-lookdev's asset shortlist. Also: a warm emissive deck-light strip, and the top podium floor's glazing set back 3.5 m behind a white balustrade.
Done when: e_podroof edge chamfer ≤ 6 px on base5 and base9; the pool outline in base5 within 10 px of the reference coping; palm count and positions within ±1 and ±15 px; the setback line visible in `base9_edges.png` within 10 px.

### T-003 · fixed, awaiting QA (archviz-modeler) · north end must be two pronounced lobes with a deep central groove
Frame: t000 (`docs/qa/t000_edges.png`, `t000_ref.png` vs `t000_render.png`); also `model/top4.jpg`.
Observed: the reference north end is two rounded lobes, each ≈190 px (≈18 m) wide, separated by a deep vertical groove (shadowed recess ≈20 px wide) from the podium to the roof. In the render the slab edges only dip slightly in a "W" (≈1–2 m) and the face reads flat. The mid-band edge offsets on t000 are left −21 px and right +49 px: the model is wider on the west side of the north view by ≈5 m.
Expected: each slab outline is two convex lobes with a re-entrant notch about 4–5 m deep at the centreline; the north end is ≈0.58 of the long face (modeller's question answered: the reference reads narrower than the current 0.7).
Done when: t000 IoU ≥ 0.90; |mid width Δ| < 20 px; the groove edge in `t000_edges.png` is within 10 px of the reference groove line over 80 % of its height.

### T-004 · fixed, awaiting QA (archviz-modeler) · ribbon routing on the north and west faces
Frames: t000 (75 px), t020 (73 px), t060 (54 px), t095 (61 px); see `*_mask.png` (white = reference bronze, blue = model bronze).
Observed: on the north face the model runs two near-vertical straps symmetrically up both corners and arches one over the terrace. The reference has one strap coming from the crown at top right, crossing the north face diagonally down-left to the terrace at the groove, and a second strap rising from the lower left over the terrace and down the right (west) corner.
On t095 the lower west loop tip lands ≈40–60 px (4–6 m) left of and above the reference tip, and the upper loop's right lobe bulges ≈40 px past the reference.
Expected: the ribbon centrelines follow the white traces in the t000/t095 masks.
Done when: the ribbon offset is ≤ 20 px on t000, t060 and t095, and ≤ 30 px on t020/t040/t080.

### T-005 · fixed, awaiting QA (archviz-modeler) · east face is a mirror copy of the west face; rebuild it from elevation p.6 and the facade renders
Frames: `docs/qa/elev_east_mask.png` and `elev_east_overlay.png` (brochure p.6); facade f02 (east long face, crown high on the left) and f06 (aerial from the north-east, pool at the north podium end) in `docs/qa/facade_sheet.jpg`.
Observed: `elev_east_render.png` is an exact mirror of `elev_west_render.png`: ribbons Ea–Ed mirror Wa–Wd.
The reference east face (p.6) has a long strap from the crown's left peak down the left edge to the terrace band (band at ≈38 % of tower height from the top). From the terrace's right end, a second strap drops diagonally to the lower left, ending ≈55 % down at the left edge with a small hook. A third line runs from the top-right crown edge down the right side to the terrace.
Expected: an east-face ribbon set traced from p.6 (orthographic, so use it for centrelines in elevation) and checked against f02/f06 for depth and stand-off.
Conflict: in f02 the lower diagonal reaches the podium near the right corner, while in p.6 it ends mid-height on the left. Follow p.6 for the path, since it is the architect's drawing, and log the f02 difference.
Done when: the `elev_east` ribbon ink lies on the model ribbons (mean offset ≤ 8 px at 5.4 px/m ≈ 1.5 m) and elev_east IoU ≥ 0.90.

### T-006 · fixed, awaiting QA (archviz-modeler) · roof and crown profile
Frames: elev_east (band 0), t000/t095 (top), facade f06/f07 (roof).
Observed: in the elevation the roof line rises towards the left (south) and has a notch near the left corner. The model roof is flat, so the reference sits ≈30 px (≈6 m) above the model at the top left. The crown loop sticks out ≈29 px (≈5 m) beyond the reference outline on the right (band-0 width +29 px).
The video (physical model, which ranks first) shows the crown as a bronze hook/loop over the north-west corner, which the model has. The renders (f06, f07) also show a helipad drum and a planted roof terrace that the physical model does not show from these angles.
Expected: a sloped or stepped roof parapet as in p.6; the crown loop tucked in to within ≈1 m of the roof edge; a helipad drum plus a planted roof deck taken from f06/f07, since the video never shows the roof plan.
Done when: elev band-0 |width Δ| ≤ 8 px; the t095 top-band edges within 15 px; the roof elements visible in a facade-f06-azimuth render.

### T-007 · fixed, awaiting QA (archviz-modeler) · west profile too wide in t095 (ribbon stand-off and terrace planters)
Frame: t095 (`t095_mask.png`, `t095_edges.png`).
Observed: the model envelope is wider than the reference by +99 px (top), +127 px (mid) and +69 px (bottom), split about evenly left and right. That is ≈4–6 m on each side. Most of it is ribbons standing off the slab edge and the terrace planter/strap jutting west (green spur at the terrace rows y≈1430–1520).
The slab outline itself matches within ≈15 px.
Expected: ribbons sit ≤ 1.5 m off the slab lips; nothing at terrace level projects more than ≈1 m past the slab line.
Done when: on t095 |width Δ| ≤ 25 px in every band and IoU ≥ 0.90.

### T-008 · fixed, awaiting QA (archviz-modeler) · podium south end and podium proportion
Frames: base9 (`docs/qa/base9_edges.png`, red = reference, cyan = render), base5, elev_east.
Observed: on base9 the model podium's south end (right) runs ≈80 px (crop px; ≈6–8 m) beyond the reference corner, and the roof edge on the left sits ≈20 px high.
In the elevation the podium is ≈23 % of tower height in the reference and ≈15 % in the model.
Conflict: the physical model (base9, t095) shows a lower podium than p.6. The physical model ranks first, so keep its height and only fix the length and the S-curve.
Done when: the base9 podium corners (`scores.json` → model_pts_px roof_R/slab0_R) lie within 15 px of the reference corners, and the base5 S-corner apex is within 10 px.

### T-009 · reopened (round 2) · archviz-modeler · tower sits off-centre on the podium (elevation)
Round 2: moving the podium 3.5 m north was the right direction. The bands 1–3 offsets dropped from +15…+33 px to −11.5…+10.2 px.
They are not yet inside the ±8 px "done when": band 1 left +10.2 px, band 2 right −11.5 px, band 3 right −9.9 px.
The tower is now 14–17 px (≈3 m) narrower than p.6 along N–S, and the top band is 25 px (≈4.7 m) inset on both sides.
Close the remaining offset by widening the tower ≈1.5 m on its south side, not by shifting again.
Frame: elev_east (bands 1–3).
Observed: with the podium aligned, both tower edges sit 18–33 px right of the reference (≈3.5–6 m). The width is close (Δ 3–12 px).
Expected: shift the tower ≈4 m towards the north, or confirm the podium plan from p.13. Check that this doesn't break the t000/t095 fits.
Done when: elev band 1–3 left/right offsets are |≤ 8 px|.

### T-010 · fixed, awaiting QA · threejs-lookdev · slabs overpower the glass and glow amber
Frames: `scratchpad/eval/pass2_vs_f7_f2.jpg` (lookdev GLB vs f7/f2); `src/hero3d/materials.ts` `slab_white`.
Observed: in the lookdev the tower reads as a white stack with dark slits. In f2 the face reads as deep navy glass with thin white lips. `slab_white` has `emissive '#ffb36a'` at `emissiveIntensity 1.0`, so every slab glows amber, and the `glass_navy` envMap reflections are lost against it.
Expected: slab emissive ≤ 0.15 (or a soffit-only emissive strip); glass navy dominant, matching f2.
Done when: on an f2-matched view the mean luminance of the tower face is within 15 % of the f2 crop, and glass pixels make up ≥ 55 % of the face area.

### T-011 · fixed, awaiting QA · threejs-lookdev · lit windows read as polka dots; bronze too orange; frame rate
Frames: pass2_tower_f7.jpg vs ref f7.
Observed: the lit-unit pattern is round blobs on every floor. In f7, individual units are lit as horizontal strips, ≈25–35 % of units, warmer near the soffits. The bronze `#d8834c` is more saturated and orange than f7's champagne rose-gold. The test page shows 0–1 fps (counter in the screenshots).
Expected: per-floor strip emissive with random unit occupancy; bronze base colour nearer `#c9966b`, roughness 0.25–0.3; ≥ 30 fps on the test page at 1080p.
Done when: a side-by-side with f7 shows strip lighting, the bronze hue is within 8° of an f7 ribbon sample, and the fps counter reads ≥ 30.

Fix (threejs-lookdev, T-010 + T-011): `slab_white` glow cut to a faint soffit spill (0.12) and nose line (0.15), sheen removed; lit rooms now per-floor horizontal strips with ≈30 % unit occupancy, party-wall gaps and brighter toward the soffit; bronze `#c9966b`, roughness 0.27. Frame rate: the 0–1 fps counter was rAF throttling in a hidden browser pane, not render cost. GPU-synced bench (`await __bench(40,1920,1080,1)` on the look-dev page): 1920×1080 pr1 5.4 ms (≈186 fps), pr2 11.5 ms (≈87 fps), 1280×720 4.1 ms. Evidence: `scratchpad/eval/pass3_vs_f7_f2.jpg`. Not yet measured: the luminance and hue numbers in the Done-when criteria (QA to run).

### T-012 · fixed, awaiting QA (archviz-modeler) · lobby / ground floor and medallion screens (podium detail)
Frames: base5, base9; facade f12–f14 for the podium face.
Observed: the model's ground floor is plain glass with dark fins. The reference has white arches springing between columns and a recessed lit lobby (base9 edges: the arches are visible in red, with no cyan match). Podium floors 2–5 have curved white bands with bronze medallion screens (base5, f12, f13).
Done when: the base9 arch springing points are within 10 px of the reference, and there are 4 banded podium floors at the base5 heights (±8 px).

### T-013 · fixed, awaiting QA (archviz-modeler) · south end shape
Frames: facade f01 (from the south-west) and f05 (end-on view of the north end, for comparison).
Observed: the video never shows the south end. In f01 the south end is a single smooth round end with no lobes, and the crown edge rises at the south. The model's south end is the mirror of the north end.
Done when: a render at f01's azimuth (330°) shows a single-radius south end, and the overlay with f01 has no lobe notch.

### T-014 · open · overlay-qa · QA camera gaps
- t080: the IoU search stalls at s ≈ 0.555 (the same as t060), so this camera is wrong. Trace 5 points on t080 and solve it directly.
- t000–t040: the gold title rule and the wax seal pollute the reference masks. Mask them out with fixed rectangles.
- Facade pages: the azimuths were set by eye. Solve their cameras from podium and roof corners so they can be scored.
- base1/5/9: add traced reference corners so podium point error is scored, not only overlaid.

### T-016 · fixed, awaiting QA (archviz-modeler) · site: roads, islands, fountain
Section: h_site (base1 31.9 px, base5 19.9, base9 20.8; `sec_h_site_base5.png`).
Observed: the reference shows a road loop around the plot with kerbed islands, zebra crossings, a round fountain at the west entrance forecourt (base5 x≈1040, y≈535), and lawn beds with palms. The model ground is one flat plane.
Done when: the h_site edge chamfer is ≤ 10 px on base5/base9, and the fountain centre is within 10 px.

### T-017 · open · overlay-qa · model-independent camera solve (blocks all camera-dependent verification)
Plan: bundle-adjust fixed physical points that show in 3+ frames (kerb and zebra corners, fountain centre, lamp bases, pool coping corners, ribbon crossing points, terrace column feet), with one shared focal length and per-frame poses.
Then attach the reconstruction to the model frame with one 7-dof similarity (ground plane z = 0, tower axis, roof height).
Cameras then depend on the model only through those 7 global numbers. The < 3 px target applies to the bundle-adjustment reprojection.
What would settle it faster: any real dimension of the physical model or the building (plot size, podium length, floor-to-floor height) to fix the scale.

### T-015 · blocked (needs a plan or site drawing) · archviz-modeler · podium footprint on the east and south
Observed: the video and the renders show the east and south podium edges only obliquely (f06 aerial). The brochure p.13 site map is an illustrative 3D massing, not a plan.
Settles it: a ground-floor plan or a true site plan, or a top-down aerial.
