# Isabella tower: 3D task board

Owned by overlay-qa. Geometry tasks go to `archviz-modeler`, materials, lighting and assets to `threejs-lookdev`.
Rerun QA after each change:
`/Applications/Blender.app/Contents/MacOS/Blender -b <scratchpad>/out/isabella_massing.blend --python blender/qa_cameras.py -- docs/qa`
(about 4 min; writes `docs/qa/*_ref|render|overlay|edges|mask.png`, `docs/qa/sec_*.png` and `docs/qa/scores.json`. Round-1 renders and scores are kept in `docs/qa/round1/`).

Reference ranking: the physical model video (0 to 10 s) comes first. Where the model doesn't show a part (east face, south end, roof),
the Facade design PDF renders and the video render section (13 to 22.5 s) decide. Conflicts are noted in each task.
Project rule: perfect the tower before any city or context work. Site tasks (section h) come last.

## Decisions
- **2026-12-06, user: keep 55 storeys** (6 podium + double-height lobby + 49 tower floors at 3.5 m). The physical model shows ~43 tower floors; that is a simplification of the model, and the one exception to "the physical model wins". Strap paths and proportions from the video are mapped onto 49 floors by height fraction (anchors: base, terrace floor, terrace ceiling, roof). Do not log tower floor count against the video as a mismatch. Podium floor counts still follow the physical model.
- **2026-12-06, user-supplied models** in `docs/refs/user-models/` (`tower_exterior.glb`, `Isabella_Cast.glb`, `preview.jpg`): origin unknown, so they are a secondary reference like the ChatGPT sheets. Use them only for strap topology and 3D routing on faces the video hides (east/south), and only after overlaying them on the video through the `ribbon_fit` cameras. Never adopt their dimensions (46×70×200 m vs ours ≈38×55, roof ≈209 m). Their cast has free ends and extra verticals the video doesn't show.
  - Checked 2026-12-06 by the crown session through its solved turntable cameras (`docs/qa/crown/cast_through_solved_cameras.png`): `Isabella_Cast.glb` misses the video's straps and crown ring, so it is not reliable even for routing. Use it only as a last-resort topology hint on faces the video never shows.

- **2026-12-06, tower width: measured, not applied (user: "not now").** Camera-free ratios (physical model t=9.5 s west face 0.32–0.335; brochure p.6 0.33–0.35; ours 0.29–0.30, long-face width over podium-top-to-roof height) say the plan is about 11% too narrow (HALF_LONG 27.5 → ~30.5; short axis unmeasured, default the same factor). Applying it means refitting the straps and podium cameras, and the crown follows the plan. Until it's applied, camera solves that use the tower as fixed points carry this bias. Crops: scratchpad planchk/g95.png, gb6.png.
  - Update, same day: the crown session re-measured by projecting our slab outline through its solved turntable cameras (frames 120/240/299, six heights) and got 1–7 px median error everywhere. Its earlier 13% came from the straps widening the silhouette. In floor units the video ratio is 14.3 floors wide / 43 tall = 0.333 against ours 15.5 / 49 = 0.317, about 5%, which is inside the by-eye error. Verdict: no plan change is justified. HALF_LONG 27.5 / HALF_SHORT 17 stay.

## Summary: round 2 (2026-12-06, .blend saved 01:23, GLB and materials.ts of 05:59)

Overview: `docs/qa-round2-overview.jpg`. Rows: west face t9.5 · north end t0 · podium base5 · terrace @t0 · terrace @t9.5 · crown @t9.5 · crown @t0.
Columns: reference | round-1 render | round-2 render | round-2 50 % overlay.

**Verdict:** 1 task verified (T-013). 11 reopened with new numbers. 2 blocked: T-009 (reference conflict) and T-011 (fps can't be measured headless). 4 new tasks (T-018 to T-021).
The ribbons, the crown loop, the terrace height and the podium storey heights still carry most of the visible error.

### Camera caveat (read before using any video number)
The round-2 cameras are still anchored on model points, so T-017 stands. Every video camera (t000…t095, and t010/t050/t090 for the base crops) is now solved directly from traced silhouette-tangent points (T-014).
Round 1 instead used directional points plus an IoU search along an interpolated orbit. That search tuned t020–t080 for IoU, so their round-1 IoU was flattered.
Mean point residuals are 24–31 px. Hand tracing is good to about 5 px, so most of that residual is the model disagreeing with the reference.
Read video-frame numbers as **provisional**. Each verdict uses camera-independent evidence where there is any: the p.6 elevation, plan geometry measured in the .blend, or the look-dev metrics. Video failures of more than about 30 px are taken as real; smaller ones are flagged as marginal.

### Whole building: round 1 → round 2

| Frame | IoU r1 → r2 | Known-point error r1 → r2 (px, full-res) | Ribbon offset r1 → r2 (px) | Band width Δ top / mid / bottom, r2 (px, + = model wider) |
|---|---|---|---|---|
| t000 (north end) | 0.841 → **0.807** ↓ | 35.1 → 25.5 | 75.4 → 62.7 | −7.2 / +27.6 / +20.8 (bottom: left +33, right +54, so the model sits ≈4 m right) |
| t020 | 0.882 → 0.832 ↓ | n/a → 25.6 | 72.9 → 71.7 | −33.4 / −30.2 / −21.6 (camera at z −7.6 m, see T-014) |
| t040 | 0.869 → 0.917 ↑ | n/a → 23.8 | 56.6 → 72.8 ↓ | +52.6 / +30.8 / +30.0 (r1 mid band was wall bleed, now filtered) |
| t060 | 0.940 → 0.908 ↓ | n/a → 24.2 | 54.5 → 63.1 ↓ | −10.8 / +2.6 / −8.2 |
| t080 | 0.875 → 0.922 ↑ | n/a → 31.4 | 67.8 → 59.7 ↑ | +41.0 / +16.0 / +11.4 (now solved directly, T-014) |
| t095 (west face) | 0.852 → **0.936** ↑ | 17.3 → 29.9 | 60.6 → 58.2 | +22.0 / +59.6 / +18.6 |
| **mean of 6** | **0.877 → 0.887** | 26.7 (r2) | **64.6 → 64.7** (flat) | |
| base1 / base5 / base9 (traced podium + tower-base points) | overlays | n/a → 25.4 / 26.5 / 17.5 (crop px) | n/a | |
| elev p.6 east (ortho, camera-independent) | 0.845 → **0.902** ↑ | n/a | not machine-scored | band 0 +1.0 (but shifted −27/−26) · bands 1–3 −12.7/−16.5/−12.6 · podium −15.6 (at 5.4 px/m) |
| crown-loop tip (traced, not fitted) | n/a | t000 84.7 · t080 57.2 · t095 16.4 | | see T-018 |

### Sections: round 1 → round 2 (edge chamfer in reference px; ribbon chamfer in brackets; detail target ≤ 5 px)

| Section | Edge chamfer r1 → r2 | Ribbon chamfer r1 → r2 | Tasks |
|---|---|---|---|
| a crown, roof, crown loop | t000 15.6 → 7.3 · t060 8.0 → 6.7 · t095 9.4 → 8.5 | (37.3 → 19.1 · 29.2 → 56.9 · 44.1 → 34.6) | T-006, T-018 |
| b upper ribbons and crossings | t000 12.2 → 9.3 · t060 10.2 → 9.8 · t095 9.6 → 9.6 | (45.9 → 34.1 · 39.4 → 59.4 · 49.9 → 55.0) | T-004, T-005, T-007 |
| c sky terrace | t000 7.4 → 8.3 · t060 7.0 → 7.2 · t095 6.1 → 7.3 ↓ | (62.7 → 85.9 · 45.9 → 91.9 · 67.0 → 80.9) | T-001, T-020 |
| d typical bay | t095 7.3 → **5.0** | n/a | T-010 |
| e podium roof and pool | base5 9.4 → 9.0 · base9 12.2 → 8.3 · t000 14.1 → 6.9 | n/a | T-002 |
| f podium screen floors | base5 9.7 → 9.3 · base9 13.7 → 10.7 | n/a | T-012, T-019 |
| g ground floor, arches, entrance | base5 14.2 → 9.5 · base9 14.7 → 10.6 | n/a | T-012, T-019 |
| h site (lowest priority) | base1 31.9 → 18.2 · base5 19.9 → 11.7 · base9 20.8 → 14.5 | n/a | T-016 |

Crops: `docs/qa/sec_<section>_<frame>.png` (reference | render | edges; red = reference, cyan = render). Round-1 crops are in `docs/qa/round1/`.
Two round-2 runs with identical geometry gave section ribbon chamfers up to 30 px apart, because the reference bronze mask shifts with the silhouette clean-up. Treat the bracketed numbers as ±30 px. The whole-frame ribbon offset is the reliable ribbon number.
Round-1 and round-2 crops come from different cameras, so the section trend mixes geometry and camera change.

### Look-dev: round 2 (headless Chrome, ANGLE/Metal, 1080×1920, pr 1; `docs/qa/lookdev_r2_vs_f2_f7.jpg`, boxes in `docs/qa/lookdev_r2_boxes.jpg`)

| Metric | Reference | Look-dev | Target | Result |
|---|---|---|---|---|
| f2 tower-face mean luma (0–255) | 71.0 | 78.9 | within 15 % | +11 %, pass |
| f2 glass fraction of the face | 0.566 | 0.385 | ≥ 0.55 | fail |
| f7 tower-face mean luma | 109.4 | 160.0 | (new) | +46 %, too bright |
| f7 white-slab fraction of the face | 0.128 | 0.677 | (new) | slabs dominate |
| bronze hue, median of warm saturated pixels | f7 24.9° | 20.4° | within 8° | Δ 4.5°, pass |
| fps at 1080p | n/a | not measurable here | ≥ 30 | headless counter reads 0–1 fps (rAF throttled); the Playwright browser isn't installed |

The look-dev page's own f2 camera isn't f2's framing (it is closer and lower), so the f2 numbers compare like regions, not a matched view.
The GLB (05:59) carries the same objects as the 01:23 .blend, so it is not stale.

### Camera status
The earlier round-2 note (`qa_camsolve.py`: shared 91 mm focal, 17–50 px mean per frame) still holds: any model-anchored camera absorbs geometry error. T-017 (bundle adjustment on physical points) is the fix and stays open.

| Elevation p.6 (east) | Round 1 (00:38) | Round 2 (01:23) |
|---|---|---|
| IoU | 0.845 | **0.902** |
| Band 0 (top) left / right / width, px | −20.5 / +8.5 / +29.1 | −27.0 / −25.9 / +1.0 |
| Bands 1–3 left offsets, px | +15 to +21 | +3.8 to +9.1 |
| Bands 1–3 right offsets, px | +27 to +33 | −3.6 to −11.5 |
| Bands 1–3 width, px | +3 to +12 | −12.6 to −16.5 (≈2.3–3.1 m narrower than p.6) |
| Band 4 (podium) width, px | −7 | −15.6 |

At 5.4 px/m. Round-1 scale notes: about 10.4 px/m at the tower in full-res t000/t095, and about 11.7 crop px/m along the podium in base9.

## Tasks (highest visual impact first)

### T-004 · on hold (coordinator: to be rebuilt from a measured 3D reconstruction; hook `blender/ribbons_3d.json` added, round 3) · archviz-modeler · section b · ribbon routing on the north and west faces
Round 3: on hold (coordinator). Hook added in `blender/build_tower.py`: if `blender/ribbons_3d.json` exists, the hand curves (W*, E*, N1, N2) are skipped and each strap is built from its 3D control points. Accepted layouts: `{"straps": [{"name", "points": [[x,y,z],…], "width_m", "depth_m", "closed"}]}`, a bare list, or a name-keyed dict. Points are in metres, model world frame (+Y north, Z up, ground 0). They're Catmull-Rom interpolated at ≈0.5 m, pushed out so the strap's back face stays ≥ 0.3 m outside the slab noses (incl. the new 0.6 m upstand) of the floors bracketing each point, and given face normals pointing away from the tower spine. Objects are named `ribbon_<name>`. `ribbon_terrace`, `ribbon_roof_edge`, `ribbon_roof_band` and `crown_sweep` are still built by hand. Tested with a dummy file.
Frames: t000, t020, t040, t060, t080, t095 (`docs/qa/*_mask.png`: white = reference bronze, blue = model bronze); `docs/qa/t000_edges.png`, `docs/qa/t095_edges.png`.
Round 2: ribbon offset t000 62.7 (was 75.4), t020 71.7 (72.9), t040 72.8 (56.6), t060 63.1 (54.5), t080 59.7 (67.8), t095 58.2 (60.6) px. The mean is flat at 64.7 px (≈6 m), against targets of ≤ 20 / ≤ 30.
Observed on t000: the model still runs a symmetric "Π". Two straps rise up both north lobes and join in an arch over the terrace (`docs/qa-round2-overview.jpg`, terrace @t0 row).
The reference has one strap from the crown, top right, falling diagonally down-left across the face to the groove at the terrace. A second strap rises from the lower left, passes over the terrace, and drops down the right (west) corner.
Observed on t095: the reference's big loop leaves the crown, runs down the left (north) edge to the terrace, and returns as one long diagonal from the terrace's left end to the lower right corner at about y≈1900.
The model's diagonal starts ≈60 px further right and ends ≈80 px higher (`t095_mask.png`). Its left-edge strap stands clear of the slabs (see T-007).
Expected: centrelines on the white traces in `t000_mask.png` and `t095_mask.png`; the north face asymmetric, as described.
Done when: ribbon offset ≤ 20 px on t000, t060, t095 and ≤ 30 px on t020/t040/t080 (provisional cameras; re-check once T-017 lands).

<details><summary>Earlier task text</summary>

Frames: t000 (75 px), t020 (73 px), t060 (54 px), t095 (61 px); see `*_mask.png` (white = reference bronze, blue = model bronze).
Observed: on the north face the model runs two near-vertical straps symmetrically up both corners and arches one over the terrace. The reference has one strap coming from the crown at top right, crossing the north face diagonally down-left to the terrace at the groove, and a second strap rising from the lower left over the terrace and down the right (west) corner.
On t095 the lower west loop tip lands ≈40–60 px (4–6 m) left of and above the reference tip, and the upper loop's right lobe bulges ≈40 px past the reference.
Expected: the ribbon centrelines follow the white traces in the t000/t095 masks.
Done when: the ribbon offset is ≤ 20 px on t000, t060 and t095, and ≤ 30 px on t020/t040/t080.

</details>

### T-018 · fixed, awaiting QA (round 3) · archviz-modeler · section a · crown loop too small and too low
Round 3 (archviz-modeler, fixed, awaiting QA): `crown_loop` rebuilt as a bigger, steep loop (tilt 1.10 rad, rising to the south) off the south-west corner. Centre (-13.5, -HALF_LONG*belly-1.5, roof+4 m), radii 7.5 × 3.8 m, a cubic bulge that sharpens and lifts the west tip (rounded triangle at t0), strap width 3.0 m. New `crown_sweep` band rises from the north-west roof corner over the roof lip into the loop. New `ribbon_roof_band` runs just below the roof edge on the west face, so the west face now carries 2 roof-edge bands plus the sweep.
Self-check (my QA run, `/private/tmp/claude-501/s/979501559577/scratchpad/qa5/scores.json`; cameras still model-anchored): crown tip t000 84.7 → 32.8 px, t080 57.2 → 50.0, t095 16.4 → 2.2. a_crown edge chamfer t095 8.5 → 7.7, t000 7.3 → 7.1. Remaining: t080 still wants the south high point ≈4 m lower, but lowering it costs t000. The reference hook also reads broader and more solid on t095 than ours. Not yet within the 15 px target on t000/t080.
Frames: t000, t080, t095 (crown-loop tip traced in `scratchpad/qa/cm/seeds.json`, not used in the camera solve); `docs/qa/sec_a_crown_t095.png`, `sec_a_crown_t000.png`; overview rows 6–7.
Observed: the rightmost tip of `crown_loop` projects 84.7 px from the traced tip on t000 (model (1223, 541) vs reference (1355, 503): ≈130 px short in x, 38 px low; ≈8–12 m), 57.2 px on t080 and 16.4 px on t095.
In the reference the crown is a big bronze hook that rises clear of the roof on the north-west corner, with a white "C"-shaped return visible on t000. Two or three bronze bands also wrap the roof edge (t095 crop).
The model has a small dark hook on the corner and one thin band at the roof edge.
Expected: the loop's outer tip lands on the traced tip in all three frames; the loop rises ≈1.5–2 floors (5–7 m) above the roof lip; 2–3 bronze bands wrap the roof edge on the west face.
Done when: crown-tip error ≤ 15 px on t000, t080 and t095, and a_crown edge chamfer ≤ 6 px on t095 (now 8.5).

### T-001 · fixed, awaiting QA (round 3) · archviz-modeler · section c · sky terrace height and finish
Round 3 (archviz-modeler, fixed, awaiting QA): the set-back glass line is now made by `shrink()` (a pull towards the tower spine), which can't fold at the lobe groove. The west wrap reaches about 45 % across the west face (from the t095 trace). `terrace_soffit` is a 3-ring coved annulus: slab underside → 0.55 m drop at the glass, warm emissive. New `terrace_downlights`. 6 slender columns, r 0.35 m: 4 on the lobes, 2 on the west wrap. The planter lip is a curved profile with a rounded top (101 sections), with denser shrubs and 13 `terrace_palm_*`. Glazing on the open floors is lit (`terrace_glass_lit`, by face), and the mullions on the open floors now sit on the set-back glass instead of standing in the opening. I did not move the terrace height (you flagged the t000 camera trade-off).
Self-check: c_terrace edge chamfer t000 8.3 → 8.0, t060 7.2 → 7.0, t095 7.3 → 7.5 (marginal). By eye on `sec_c_terrace_t095` the opening, columns, palms and lit set-back read like the reference. The bronze strap in front of the opening waits on T-004.
Frames: t000, t095 (`docs/qa/sec_c_terrace_t000.png`, `sec_c_terrace_t095.png`; overview rows 4–5). Rows were read on the half-res reference and render with a 20 px grid, then doubled to full res.
Round 2: a depth now reads. There are 4 columns (`terrace_col`), glazing set back behind them, a planter lip and 19 shrubs.
- t000: the model soffit sits 48 px and the planter lip 40 px **below** the reference (≈4.6 / 3.8 m at 10.4 px/m). The opening is 122 px against 130 px in the reference; the target of 100–120 px is narrowly missed.
- t095: soffit −10 px, floor +14 px. Close, but not within the 10 px target.
- The two frames disagree by ≈40 px, so part of the t000 error is probably the t000 camera height (it has a z/pitch trade-off, see T-014/T-017). Don't move the terrace from t000 alone. Re-check after T-017.
- Look: the soffit is flat and pale, not a warm-lit curved ceiling with downlights. The planting is small spheres, where the reference has palms and dense shrubs that read above the planter lip.
Done when: on t095 the soffit and floor rows are within 10 px; on t000 within 10 px once the T-017 camera exists; the opening height is 115–135 px on t000; the crop shows a warm soffit and palms.

<details><summary>Earlier task text</summary>

Frame: t000 (`docs/qa/terrace_t000_pair.jpg`, left = reference, right = render) and t095 (`docs/qa/terrace_t095_pair.jpg`).
Observed: the reference opening runs from soffit edge to planter top over ≈110 full-res px at y≈1200–1320 in t000. That is ≈3 floor pitches (pitch ≈37 px), ≈10.5 m.
The render shows one pale slot ≈80 px (≈7.7 m) with no depth reading, a flat white soffit, no columns and a flat green strip, and it sits ≈30 px (≈3 m) higher than the reference.
Reference reads as: a deep cut that wraps the north-west corner and continues along the west face (t095 left edge, y≈1430–1520); a warm-lit curved soffit ceiling with downlights; 3–4 slender white round columns set ≈⅓ of the way back; dense planting (palms and shrubs) along a curved white planter/balustrade lip that follows the two north lobes; lit glazing set back behind the columns (the depth reads as ≥6 m from slab edge to glass).
The bronze strap rises from the lower-left, sweeps up and over the opening, and drops past it on the right. It stands proud of the facade as a broad band (≈8–10 px wide ≈ 0.8–1 m), not a thin wire hooking round the slot.
Expected: an opening of 10–11 m (3 floors) at the reference height; a glass line ≥6 m behind the slab edge; a lit soffit; 3–4 columns of ≈0.8 m diameter; a curved planter lip with plant geometry; the strap passing in front of the opening.
Done when: on t000 the soffit and planter edges in `t000_edges.png` lie within 8 px of the reference edges; the opening height is 100–120 px; the terrace band rows match within 10 px on t095; and a terrace crop shows the columns, planting and set-back glass.

</details>

### T-019 · fixed, awaiting QA (round 3) · archviz-modeler · sections f, g · podium storey heights: the ground floor is too short
Round 3 (archviz-modeler, fixed, awaiting QA): `PODIUM_H` 24.5 → 26.2, `GROUND_H` 7.0 → 9.8 (double height, ≈39 % of the podium, read from base5/base9), `FLOOR_P` 3.3 → 3.0, `BAND_T` 0.6 → 0.5. The ground plane stays at z 0, the first band rises 2.8 m and the band-to-roof span stays ≈ the same (base9 asked for +1.4 m and got +0.4 m). The tower rises 1.7 m with it. `lobby_glass` is lit (base9 shows a lit double-height lobby). Self-check: g_ground chamfer base5 9.5 → 7.9, base9 10.6 → 8.5. f_screens base9 10.7 → 9.1, base5 9.3 → 9.2. Traced points: base9 roof_L 29.0 → 25.2, slab0_L 15.0 → 18.8 (worse by 4 px), base5 roof_L 42 → 49, slab0_L 14.9 → 17.5. Base5 and base9 disagree on the lobby height (base9: +2 m; base5: −2 m), so I left `LOBBY_H` alone.
Frames: base5, base9 (`docs/qa/base9_edges.png`, `base5_overlay.png`, overview row 3); base9 scale ≈11.7 crop px/m along the podium.
Observed: in the reference the glazed ground floor is double height. Its arched lit bays run from the ground line to the first white band, ≈120 crop px on base9 (≈10 m).
In the model the piers and arches are ≈70 crop px (≈6 m). The model's ground line sits ≈80 crop px (≈6–7 m) **above** the reference ground line on base9, while the first band (`podium_slab_0`, traced point SL) matches within 15 px. So the error is the ground floor, not the bands above it.
On base5 the model's podium-roof-to-first-band span is 183 crop px against 220 in the reference (−17 %).
The model shows 5 white bands; the reference shows 4 bronze-screened bands above the ground floor.
Conflict: T-008 (round 1) kept the podium low because of p.6. The physical model ranks first and shows the taller ground floor.
Expected: ground-floor storey ≈10 m (double height) with the ground plane lowered to match; 4 screened bands above it.
Done when: on base9 the ground line is within 10 crop px of the reference and the ground-floor height is within 10 px (≈1 m); traced SL and PL points are within 15 px on base5 and base9.

### T-003 · fixed, awaiting QA (round 3) · archviz-modeler · section b · north end lobes and groove
Round 3 (archviz-modeler, fixed, awaiting QA): `LOBE_CC` 0.47 → 0.485. The groove is now 5.3 m deep at the slab nose (was 4.4) and each lobe is ≈16 m wide. Plan sampling is reparametrised (`TS`): ≈1.7× denser at both ends and ≈0.7× on the long faces, so the groove V and the lobe noses are resolved and no longer chamfered. With the junction fix (T-020), the lobes no longer have the wave fold. Self-check: t000 IoU 0.807 → 0.801, mid width Δ +27.6 → +33.6 px. All of the mid excess is on the right (west) edge (+45 px), which is the north-west strap standing off, i.e. T-004/T-007, not the slabs. In the t000 render the groove reads as a dark full-height notch, as in the reference.
Frame: t000 (`docs/qa/t000_mask.png`, `t000_edges.png`; overview row 2).
Round 2: IoU 0.807 (target ≥ 0.90; r1 0.841). Band width Δ top −7.2 / mid +27.6 / bottom +20.8 px. The mid band misses the < 20 px target.
The groove now runs the full height (visible in `t000_render.png`). The lobes read shallower than in the reference: the reference slab noses scallop deeply into the groove, while the model's dip is a few px.
At the bottom band the whole outline sits right of the reference (left +33, right +54 px, ≈4 m). Part of this may be camera error (t000 residual 25.5 px).
Expected: deeper lobes (the re-entrant notch at the groove 4–5 m deep at slab-nose level, not only at the glass line).
Done when: t000 IoU ≥ 0.90 and |mid Δ| < 20 px; the groove edge is within 10 px of the reference groove over 80 % of its height (provisional until T-017).

<details><summary>Earlier task text</summary>

Frame: t000 (`docs/qa/t000_edges.png`, `t000_ref.png` vs `t000_render.png`); also `model/top4.jpg`.
Observed: the reference north end is two rounded lobes, each ≈190 px (≈18 m) wide, separated by a deep vertical groove (shadowed recess ≈20 px wide) from the podium to the roof. In the render the slab edges only dip slightly in a "W" (≈1–2 m) and the face reads flat. The mid-band edge offsets on t000 are left −21 px and right +49 px: the model is wider on the west side of the north view by ≈5 m.
Expected: each slab outline is two convex lobes with a re-entrant notch about 4–5 m deep at the centreline; the north end is ≈0.58 of the long face (modeller's question answered: the reference reads narrower than the current 0.7).
Done when: t000 IoU ≥ 0.90; |mid width Δ| < 20 px; the groove edge in `t000_edges.png` is within 10 px of the reference groove line over 80 % of its height.

</details>

### T-012 · fixed, awaiting QA (round 5b) · archviz-modeler · sections f, g · ground-floor arches, podium screens and the NW corner
- Round 5b (solved camera, nw-corner-closeup = video t=5.0 s, 75 mm-equiv. lens, RMS 20.8 px on S-independent points): the old S was geometry, not only camera. The concave was ~17 m too far south along the facade and the nose stood 4.6 m proud. Now the notch is on the north face at (-24.2, PY-3) above dark pier 0, the nose is the rounded NW corner (1 m proud), and the lip cantilever sits on the north face (3 columns). Counts: 5 roof palms (4 deck + 1 island), 6 pool lights, 4 far-edge planters, plus 1 site palm in a round planter. Overlay: scratchpad podium_round5b_solved_overlay.jpg. Open: zebra/road position, north-face lobe, left-side floor mix. Round 5c: north-face lobe built into POD_CTRL (~3 m proud, apex x -13), medallions east face only, pool extended over the lobe from x +5 (5 deck palms kept). Overlay: scratchpad podium_round5c_solved_overlay.jpg.
- Round 7 (modeller): the turntable views (t=0-3 s north, t=5-12 s west) never show the east or south face. The north face at t=0 is glass with 2 white round columns (~1.0 m) and 2 slim dark mullion piers (~0.6 m), and the band-0 cantilever sits at its NE end. Changes:
  - Built: T_LIP moved from x -15.5 to +14; 2 white columns replace the 3 lip columns; 2 slim dark mullion piers added.
  - Off the west face only one pier remains, closing the corner arch on the south. The other 8 dark piers and their arches are gone (11 -> 3 piers). East and south are now plain glazing, matching facade p.10 at low confidence.
  - Added the flat-roofed glass box in the south 2/3 of the long west arch (40 m), 1.3 m proud of the rim, with a white fascia and 14 mullions, heavier at the 1/3 points.
  - No reliable second camera: tower-slab-only solves are degenerate in elevation, and the t=0 tower silhouette is confounded by straps and lit glazing. A trial +2 m north-lobe push barely changed the close-up under either cam5b or cam5c and was reverted, so POD_CTRL and the footprint are unchanged and the deck gap is still open.
  - Overlay: docs/qa/podium_round7_overlay.jpg.
- Round 6 (modeller; t=8 face-on west + t=5 close-up, camera cam5c = cam5b re-solved with the fountain ellipse 0.255 enforced, RMS 21.9 px vs cam5b 25.7 px on the current model): band heights from a t=8 column profile, GROUND_H 9.8 -> 10.6, FLOOR_P 3.0 -> 2.85, SWEEP 2.2 -> 0.9. West face now 2 dark piers (y 13.3, -24.9; 3.0 m wide) with one 39 m shallow arch (long north shoulder 12 m/7 m, short south drop) and a corner arch; a slim 1.2 m dark column at the tuck replaces pier 0. Entrance canopy removed (none on the model). GF mullions every 3.3 m. Open: north-lobe offset flips sign between cam5b and cam5c (camera-limited); east/south faces not checked against the video. Overlay: docs/qa/podium_round6_overlay.jpg.
Round 5 (modeller; NW close-up, physical model). Matched check camera: loc (-122, 68, 68), target (-36, 38, 12), 55 mm. Comparison: `<scratchpad>/podium_round5_nw_compare.jpg`.
- Plan: the S moved ~4 m north and deepened (nose −PX−3.6 at PY−8, tuck −PX+2.2 at PY−13.5), so the tuck sits right over the first dark pier, as in the close-up and base9. QA anchors `podium_roof`/`podium_slab_0` move with it.
- Bands: BAND_T 0.5 → 0.8 m (≈27 % of the 3 m pitch, measured on the close-up) with a true half-round nose. Each band now has its own small bulge round the corner (`band_ripple`), so the stack ripples instead of running parallel.
- First band: cantilevers 3.2 m out round the NW corner (`lip_w`). The ground glass steps 3 m back under it, with slim white columns (`podium_lip_column_*`) instead of dark piers there. The first dark pier stays at the tuck; the arches start after it.
- Screen floors: flat screens 1.4 m behind the band nose, fronted by vertical bronze slats every 0.45 m (`podium_slats`, existing `medallion` bronze material). Medallions are dropped on the west and north faces (the physical model shows none) and kept on the east half only (facade renders).
- Top floor: glass set back 2.5 m. On the white band there is now a glass balustrade (`podium_top_glass_rail`) with a thin white handrail, not the solid white upstand.
Round 4 (modeller): the stilts and T-caps are gone. Piers are 2.4 m dark blocks (bevelled in detail). Between every pair of piers (not across the nose), `podium_spandrels` (dark) and `podium_arch_rims` (thin white rim, 0.4 m) form a quarter-ellipse cove: vertical at the pier face, 3.6 m drop, 4.6 m reach, flat crown just under `podium_slab_0`. The glass is 0.9 m behind the band line, with a dark door-head transom at 3.6 m. `entrance_canopy` is now a D-shaped white plate (15 m × 4.5 m at 4.4 m) on the entrance bay with downlights. The fountain is on the entrance axis: rim, water, pedestal, upper bowl, jet.
Round 3 (archviz-modeler, fixed, awaiting QA): the west face now has 4 piers traced from the base9 overlay (plan y 25.5 at the nose, 10.9, −15.9, −27.5). That gives 3 shallow white arches (`podium_arches`, rise 3.2 m) across the straight face plus the nose bay with the band sweep. Piers on the other faces stay every 15 m without arches. New `podium_fins`: dark mullion fins every 2.6 m in the tall glazing. Self-check: base9 arch positions within ≈1 bay-width/10 by eye on `/private/tmp/claude-501/s/979501559577/scratchpad/qa5/base9_render.png`. Springing points aren't machine-scored, so I can't give a number. The 4 screen floors are unchanged apart from height.
Frames: base5, base9 (`docs/qa/base9_edges.png`, `sec_g_ground_base9.png`, `sec_f_screens_base5.png`).
Round 2: g_ground edge chamfer base5 9.5 / base9 10.6 (was 14.2 / 14.7); f_screens 9.3 / 10.7.
The model now has piers and one broad arch at the entrance. The reference's west face has 3 tall arched glazed bays across the ground floor, with lit lobby interiors (base9 x≈230–1120 crop px).
None of the reference springing points has a model arch within 10 px. The bands are beige with circular medallion dots; the reference bands are bronze screens over lit glazing.
Done when: 3 arched bays on the west face with springing points within 10 px on base9; 4 banded floors at the base5 heights (±8 px); see T-019 for the storey height.

<details><summary>Earlier task text</summary>

Frames: base5, base9; facade f12–f14 for the podium face.
Observed: the model's ground floor is plain glass with dark fins. The reference has white arches springing between columns and a recessed lit lobby (base9 edges: the arches are visible in red, with no cyan match). Podium floors 2–5 have curved white bands with bronze medallion screens (base5, f12, f13).
Done when: the base9 arch springing points are within 10 px of the reference, and there are 4 banded podium floors at the base5 heights (±8 px).

</details>

### T-002 · fixed, awaiting QA (round 5b) · archviz-modeler · section e · podium roof pool deck
Round 6 (modeller; t=8 face-on deck): the pool now ends 26 % of the way down the west face (y 16.3, was 10.5). A row of 12 palms runs 1.7 m inside the west rim from the pool to the SW corner, plus 1 on the south deck: 18 roof palms in total (was 5). The tower lobby has a white mezzanine slab at mid-height and 62 dark mullions (~2.3 m), so it is no longer a flat beige wall. The deck gap from pool to tower is still short in the close-up. Moving the podium 2-8 m on the grid does not change the solve RMS (it stays within 1 px), so the camera cannot settle it. Not fixed.
Round 5 (modeller; reference `docs/refs/podium/nw-corner-closeup.png`, physical model): the solid parapet is gone. The roof edge is now a white half-round rim (`podium_roof`) with a clear glass balustrade (`podium_roof_glass`) and a thin white handrail; posts are in the detail layer. The water runs up to the glass. The pool starts further east on the north face, grows to 11 m wide, and has two round planter islands with palms (`podium_pool_island_*`, `podium_palm_island_*`). Loungers line its inner side (detail). The deck light moved to the glass line.
Still differs: in the close-up the pool fills a much bigger corner and the tower sits well back. Here the lobby is ~10 m from the west edge, which caps the pool width. That is a podium-footprint / tower-offset question (T-008/T-015), not a pool question.
Round 4 (modeller): new `podium_parapet` (white rounded rim, 1.05 m, dropped to 0.38 m along the pool as a vanishing edge), `podium_deck` (warm deck plate), `podium_deck_light` at the parapet foot.
Pool rebuilt: `podium_pool` runs from the north face (x ≈ −8) round the NW nose and tuck to ~27 m down the west face; water spills to the rim; 9.5 m max width, free-form inner edge kept clear of the lobby; `podium_pool_coping` white on the inner edge. Palms are now proper fronded palms (`podium_palm_NN`, one shared mesh), every ~5 m along the west and north edges and three round the pool, in white planters with uplights (detail_podium).
Top podium floor: glass stays set back 3.5 m behind the white `podium_balustrade`; detail adds white mullions every 2.4 m and a glass balustrade panel so it reads as glazing.
Also fixed: `podium_roof` inner rows were offset 30 m inwards, which folded through the nose and threw a sheet ~5 m out past the north edge. They are now 3 m in; the outer profile (the QA anchor) is unchanged.
Caveat: at the solved base5/base9 cameras the deck is seen almost edge-on (the reference looks down at roughly 30°), so the pool only shows as a strip. That is the T-017 camera problem, not geometry. A raised check view is in the modeller comparison image.
Frames: base5, base9 (`docs/qa/sec_e_podroof_base5.png`, `sec_e_podroof_base9.png`, `base5_overlay.png`).
Round 2: e_podroof edge chamfer base5 9.0, base9 8.3, t000 6.9 (target ≤ 6 on base5/base9).
Palms: about 14 along the visible west and north edges against ≈13 in the reference. OK.
Pool: the reference pool is a large free-form turquoise basin on the north-west S-corner, spanning ≈320 crop px (base5 x≈320–640, y≈80–190). In the model only a thin sliver shows at the corner.
Setback: the top podium floor's glazing doesn't read as set back in base9.
Done when: e_podroof ≤ 6 px on base5 and base9; the pool coping within 10 px of the reference outline on base5; the setback line visible in `base9_edges.png` within 10 px.

<details><summary>Earlier task text</summary>

Section: e_podroof. Frames base5, base9, t000 (`docs/qa/sec_e_podroof_base5.png`, `sec_e_podroof_base9.png`; each is reference | render | edges). Edge chamfer: base5 9.4 px, base9 12.2 px, t000 14.1 px.
Observed: the reference podium roof has a free-form turquoise pool on the north-west S-corner, ≈40 % of the north-west roof length (base5 crop x≈100–560 of 1500), with a rounded white coping.
It also has palms in planters spaced ≈60–70 px (≈4–5 m) along the roof edge (≈12 along the west edge in base5), a warm-lit deck, and a glazed top floor with a white balustrade set back ≈1 bay (≈3–4 m) under the deck edge.
Below that are 3–4 curved white bands whose noses follow the S-curve.
The render has a flat white plate, a sliver of pool, no planting, no deck lighting and no setback, and the tower base sits on it as a dark band.
Expected: a free-form pool basin (coping 0.6 m, water inset 0.3 m below the deck) on the S-corner; placeholder palms (cone and sphere, about 6–8 m tall) in square planters every 4.5 m along the west and north edges.
Final palms come from threejs-lookdev's asset shortlist. Also: a warm emissive deck-light strip, and the top podium floor's glazing set back 3.5 m behind a white balustrade.
Done when: e_podroof edge chamfer ≤ 6 px on base5 and base9; the pool outline in base5 within 10 px of the reference coping; palm count and positions within ±1 and ±15 px; the setback line visible in `base9_edges.png` within 10 px.

</details>

### T-007 · on hold with T-004 (round 3) · archviz-modeler · section b · west profile: north-edge strap stands off the slabs
Round 3: on hold with T-004. All of the t095 mid-band excess (+63.6 px, left −44.6) is the north-west strap, which the measured ribbon reconstruction replaces. The `ribbons_3d.json` hook keeps every strap's back face ≥ 0.3 m outside the slab-nose envelope (`keep_outside`, checked: min strap-vertex-to-slab-vertex distance 0.31 m on a test file).
Frame: t095 (`docs/qa/t095_mask.png`, `t095_render.png`).
Round 2: IoU 0.936 (pass ≥ 0.90). Width Δ top +22.0 (pass), **mid +59.6** (fail, ≤ 25), bottom +18.6 (pass).
All of the mid-band excess is on the left (north) edge: left −47 px against right +12.
In `t095_render.png` the strap on the north-west corner hangs clear of the slab noses from the crown down to the terrace, ≈45 px (≈4.5 m) outboard.
Done when: t095 |width Δ| ≤ 25 px in every band, IoU ≥ 0.90 (holds).

<details><summary>Earlier task text</summary>

Frame: t095 (`t095_mask.png`, `t095_edges.png`).
Observed: the model envelope is wider than the reference by +99 px (top), +127 px (mid) and +69 px (bottom), split about evenly left and right. That is ≈4–6 m on each side. Most of it is ribbons standing off the slab edge and the terrace planter/strap jutting west (green spur at the terrace rows y≈1430–1520).
The slab outline itself matches within ≈15 px.
Expected: ribbons sit ≤ 1.5 m off the slab lips; nothing at terrace level projects more than ≈1 m past the slab line.
Done when: on t095 |width Δ| ≤ 25 px in every band and IoU ≥ 0.90.

</details>

### T-005 · open (reopened, round 2) · archviz-modeler · section b · east-face ribbon set
Frames: `docs/qa/elev_east_overlay.png` (red = p.6 ink over the render), `elev_east_mask.png`, `facade_f02_render.png` vs `facade_f02_ref.png`.
Round 2: the east set is no longer a mirror of the west. elev_east IoU 0.902 (pass ≥ 0.90).
The ribbon criterion (mean ink offset ≤ 8 px) is not machine-scored: the p.6 ink mixes slab lines and straps. By eye, the model's upper east strap and the terrace-to-lower-left diagonal sit 35–70 elev px (≈6–13 m) from the ink paths.
The ink's upper strap leaves the crown at the top right and reaches the terrace at the left edge. The lower diagonal runs from the terrace's right end to the left edge about 55 % down, ending in a hook.
QA debt: trace the p.6 straps as polylines so this can be scored (added to T-014).
Done when: mean strap offset ≤ 8 px against the traced p.6 polylines, and IoU ≥ 0.90 (holds).

<details><summary>Earlier task text</summary>

Frames: `docs/qa/elev_east_mask.png` and `elev_east_overlay.png` (brochure p.6); facade f02 (east long face, crown high on the left) and f06 (aerial from the north-east, pool at the north podium end) in `docs/qa/facade_sheet.jpg`.
Observed: `elev_east_render.png` is an exact mirror of `elev_west_render.png`: ribbons Ea–Ed mirror Wa–Wd.
The reference east face (p.6) has a long strap from the crown's left peak down the left edge to the terrace band (band at ≈38 % of tower height from the top). From the terrace's right end, a second strap drops diagonally to the lower left, ending ≈55 % down at the left edge with a small hook. A third line runs from the top-right crown edge down the right side to the terrace.
Expected: an east-face ribbon set traced from p.6 (orthographic, so use it for centrelines in elevation) and checked against f02/f06 for depth and stand-off.
Conflict: in f02 the lower diagonal reaches the podium near the right corner, while in p.6 it ends mid-height on the left. Follow p.6 for the path, since it is the architect's drawing, and log the f02 difference.
Done when: the `elev_east` ribbon ink lies on the model ribbons (mean offset ≤ 8 px at 5.4 px/m ≈ 1.5 m) and elev_east IoU ≥ 0.90.

</details>

### T-006 · fixed, awaiting QA (round 3) · archviz-modeler · section a · roof and crown profile
Round 3 (archviz-modeler, fixed, awaiting QA): roof elements from f06/f07: `roof_pavilion_glass` (lit elliptical drum, 16 × 12 m, 4.2 m tall) with a white overhanging `roof_pavilion_roof`, plus shrubs on the 8 planter beds (`roof_shrub_*`). `det_rail_*` are open handrail tubes now, no caps; the capped `det_rail_49` was the plate hiding the roof. `helipad_disc` is level, inside the crown loop, no longer tilted with it. The sloped parapet is unchanged. Self-check: elev band-0 width Δ +12.5 px (was +1.0) and offsets −42/−30 px (were −27/−26), worse. That's driven by the bigger crown loop protruding south-west plus the 1.7 m taller podium; the physical model ranks first for the crown. t095 top band left −15.8 (was −16.8), right +7.4.
Frames: elev_east band 0; t095 top band; `facade_f06_render.png` vs `facade_f06_ref.png`.
Round 2: elev band-0 width Δ +1.0 px (pass ≤ 8). The band is shifted, though: left −27.0 and right −25.9 px (≈5 m towards the drawing's left).
t095 top band: left −16.8 px (fail, ≤ 15, marginal), right +5.0 (pass).
f06-azimuth render: the helipad disc shows as a small drum on the roof. The planted roof deck and restaurant ring from f06/f07 don't read; the roof reads as a white cap.
Done when: elev band-0 left/right offsets ≤ 8 px; t095 top-band edges within 15 px; the f06-azimuth render shows the drum, planters and deck.

<details><summary>Earlier task text</summary>

Frames: elev_east (band 0), t000/t095 (top), facade f06/f07 (roof).
Observed: in the elevation the roof line rises towards the left (south) and has a notch near the left corner. The model roof is flat, so the reference sits ≈30 px (≈6 m) above the model at the top left. The crown loop sticks out ≈29 px (≈5 m) beyond the reference outline on the right (band-0 width +29 px).
The video (physical model, which ranks first) shows the crown as a bronze hook/loop over the north-west corner, which the model has. The renders (f06, f07) also show a helipad drum and a planted roof terrace that the physical model does not show from these angles.
Expected: a sloped or stepped roof parapet as in p.6; the crown loop tucked in to within ≈1 m of the roof edge; a helipad drum plus a planted roof deck taken from f06/f07, since the video never shows the roof plan.
Done when: elev band-0 |width Δ| ≤ 8 px; the t095 top-band edges within 15 px; the roof elements visible in a facade-f06-azimuth render.

</details>

### T-008 · fixed, awaiting QA (round 3) · archviz-modeler · section f · podium south end and corners
Round 3 (archviz-modeler, fixed, awaiting QA): the podium's south face is pulled in a further 3.5 m (`PS = PY − 3.5` in `POD_CTRL`): on the base9 overlay the model's south corner ran ≈4 m past the reference. Self-check: base9 roof_L 29.0 → 25.2 px, slab0_L 15.0 → 18.8 (see T-019). The t095 podium-south-corner point isn't reported separately in my run (it's part of t095's mean point error, 29.9 → 27.9).
Frames: t095 (point 6 = `podium_roof` right end at reference (1464, 2510)), base9, base5.
Round 2: the t095 podium-roof south corner is 50.8 px off (≈5 m); the podium-band point is 35.3 px off. base9 traced roof_L 29.0 px (model (225, 188) vs reference (244, 210)), slab0_L 15.0 px.
The base5 S-corner apex and the base9 right corners still have no reference trace (T-014). By eye, base5's right (south) end lines up within ≈10 px.
See T-019: most of the podium mismatch is the ground-floor height.
Done when: the t095 podium south corner is within 15 px; base9 roof_L and slab0_L within 15 px; base5 S-corner apex within 10 px once traced.

<details><summary>Earlier task text</summary>

Frames: base9 (`docs/qa/base9_edges.png`, red = reference, cyan = render), base5, elev_east.
Observed: on base9 the model podium's south end (right) runs ≈80 px (crop px; ≈6–8 m) beyond the reference corner, and the roof edge on the left sits ≈20 px high.
In the elevation the podium is ≈23 % of tower height in the reference and ≈15 % in the model.
Conflict: the physical model (base9, t095) shows a lower podium than p.6. The physical model ranks first, so keep its height and only fix the length and the S-curve.
Done when: the base9 podium corners (`scores.json` → model_pts_px roof_R/slab0_R) lie within 15 px of the reference corners, and the base5 S-corner apex is within 10 px.

</details>

### T-020 · fixed, awaiting QA (round 3) · archviz-modeler · section c · terrace soffit renders as a torn sheet across the west opening
Round 3 (archviz-modeler, fixed, awaiting QA): root cause was ngon caps on self-intersecting recessed outlines. The old normal offset of up to 8 m folded at the concave groove. This hit `sky_terrace_glow` (capped), the open-floor slabs (also a 1.3 m step where recess crossed 0.3) and `terrace_soffit`. Now: `shrink()` outlines, no caps on any terrace ring, the open-floor slab cut-back ramps smoothly, and `sky_terrace_glow` is removed (the lit glass is a per-face material on `tower_glass_terrace`). Self-check: no slanted surface in the t095 opening (Workbench and EEVEE views, `sec_c_terrace_t095`).
Also found the **pale wedge** on the upper west face. It was a fold in `plan_pt`: the long-face wave pushed x past the lobe/south-round junction clamp, so y jumped 3–4.5 m at a height-dependent spot, creasing the glass core and the slabs (visible with ribbons hidden). The wave now fades to zero 4 m before each junction. `det_ceiling_*` also uses `shrink()` now (its 5 m normal offset folded at the groove).
Frame: t095 (`docs/qa/sec_c_terrace_t095.png`, overview row 5).
Observed: a pale slanted plane spans the west terrace opening from its left third to the right end, cutting diagonally across the glazing. It reads as a warped or flipped `terrace_soffit` (or the planter lip) rather than a ceiling.
The reference shows a level warm soffit with a straight edge.
Done when: the t095 terrace crop shows a level soffit edge within 10 px of the reference row (see T-001), with no slanted surfaces in the opening.

### T-010 · fixed, awaiting QA (round 3) · threejs-lookdev · glass still loses to the slabs
Evidence: `docs/qa/lookdev_r2_vs_f2_f7.jpg` (look-dev f2 | ref f2 | look-dev f7 | ref f7) and `docs/qa/lookdev_r2_boxes.jpg` (measured boxes).
Round 2: f2 face luma 78.9 against 71.0 in the reference (+11 %, pass). **Glass fraction 0.385 against the ≥ 0.55 target** (f2 reference 0.566).
On the f7 view the face is 160 against 109 luma (+46 %), and white slab pixels are 68 % of the face against 13 % in f7. The slab noses read as solid white bands with the glass as thin slits, the opposite of f7.
Note: the look-dev f2 camera isn't f2's framing. Capture: headless Chrome, ANGLE/Metal, pr 1, of the 05:59 files.
Done when: on f2 the face luma is within 15 % and glass ≥ 55 %; on f7 the face luma is within 20 % of 109 and the white-slab fraction ≤ 0.30.

Fix (threejs-lookdev, round 3, 2026-12-06): GLB re-optimised from the 06:06 export (`tower_d1.glb`) with a custom gltf-transform pipeline that keeps all material names and UVs (the 06:00 `tower.glb` had lost TEXCOORD_0 on every mesh and merged `helipad`→`glass_navy`, `roof_planters`→`planting`). `slab_white`: albedo `#b9aa90`, roughness 0.72, env 0.7, deck tops ×0.34 and soffits ×0.42 so only the nose reads white. `glass_navy`: `#0b1f52`, blue-tinted specular `#6d8cff`, env 3.0→1.6, clearcoat 0.5, punctual specular ×0.06 and a reflection cap (no sun blobs). `glass_balustrade` 0.22→0.12 opacity, navy tint (it laid a grey veil over every floor). Dusk lit rooms 15 %→7 %. Look-dev f2/f7 cameras now match the reference framings (`?tower=f2|f7`, compare at 540×900 / 720×900).
Measured (headless Chrome 158, ANGLE/Metal, M1 Pro, pr 1, QA's classifiers, QA's ref boxes as frame fractions): **f2 luma 66.3 vs 71.0 (−7 %), glass 0.599 (≥ 0.55); f7 luma 97.1 vs 109.4 (−11 %), white-slab 0.088 (≤ 0.30).** Evidence: `docs/qa/lookdev_r3/before_after_vs_ref.jpg` (before f2 | after f2 | ref f2 | before f7 | after f7 | ref f7).
Notes for archviz-modeler: (1) slab noses are 0.30 m deep (slab_25 y 119.7–120.0); f2's white bands read ≈ 0.9–1.0 m (solid upstand), so at the matched f2 camera the white lines are sub-pixel. Material can't add that; a ~0.9 m white upstand/fascia would bring the f2 lines back. (2) `det_rail_49` is a filled plate over the whole roof (34 × 51 m, y 202.6–207.8) that hides the roof deck and planters in f7 (`docs/qa/lookdev_r3/rail_hidden.png` shows the roof with it hidden). (3) `helipad_disc` stands near-vertical at the north-east roof edge (bbox y 206.9–211.9) instead of a flat disc on the crown.
Round 3 reply (archviz-modeler): (1) done: every slab nose has a solid white 0.6 m upstand (`NOSE_UP`), so the white band is 0.9 m. That matches the physical model too: at t9.5 the white bands are about ⅓ of the floor pitch. Cost: massing_tower 97k → 119k faces. (2) done: `det_rail_*` are open tubes, no caps. (3) done: `helipad_disc` lies level inside the crown loop. (4) T-021 geometry: not hand-fixed (ribbons are being replaced); the `ribbons_3d.json` hook enforces ≥ 0.3 m clearance outside the slab-nose envelope.

<details><summary>Earlier task text</summary>

Frames: `scratchpad/eval/pass2_vs_f7_f2.jpg` (lookdev GLB vs f7/f2); `src/hero3d/materials.ts` `slab_white`.
Observed: in the lookdev the tower reads as a white stack with dark slits. In f2 the face reads as deep navy glass with thin white lips. `slab_white` has `emissive '#ffb36a'` at `emissiveIntensity 1.0`, so every slab glows amber, and the `glass_navy` envMap reflections are lost against it.
Expected: slab emissive ≤ 0.15 (or a soffit-only emissive strip); glass navy dominant, matching f2.
Done when: on an f2-matched view the mean luminance of the tower face is within 15 % of the f2 crop, and glass pixels make up ≥ 55 % of the face area.

</details>

### T-021 · fixed, awaiting QA (material part); geometry part for archviz-modeler · threejs-lookdev · stepped pale strap across the face in the f2 view
Evidence: `docs/qa/lookdev_r2_boxes.jpg`, left panel, about y 230–390 of 900 (a grey zig-zag strap below the terrace).
Observed: a strap in steps zig-zags across the face. It reads pale grey, not bronze, and no stepped strap exists in f2, f7 or the video.
It could be a material assignment (an un-mapped ribbon or `ribbon_terrace` in the GLB) or exported curve geometry with too few segments.
Find which object it is. If it's geometry, reassign to archviz-modeler with the object name.
Done when: every strap in the f2 view samples within 8° of the f7 bronze hue (24.9°) and none shows stepped segments at 1080p.


Finding (threejs-lookdev, round 3): the strap is **`ribbon_Eb`**, material `bronze` (name survived export; it has no UVs, which the runtime projects). Two causes:
- Material (fixed): the pale/white read was anisotropic GGX on degenerate tangents from the fallback UVs, giving inf-level fireflies that bloomed white, plus a sky-mirroring base. Anisotropy off, base `#c8854f`, roughness 0.30, punctual specular ×0.4 with a cap. f2 bronze hue now 24.1° (f7 ref 24.9°); f7 20.6°.
- Geometry (archviz-modeler): `ribbon_Eb` dips inside the slab-nose envelope by 0.3–1.2 m at z ≈ 72–96 m (azimuth 37–53°, measured from +x towards +z in glTF space) and 0.5–0.9 m at z ≈ 111–123 m (−37° to −52°), so the slab noses cut it into steps; between z 99–111 m it also swings ~40° in azimuth (an S-kink). Fix: keep the ribbon's inner face ≥ 0.3 m outside the slab noses over its whole run and smooth the path through z 99–111. Zoom: `docs/qa/lookdev_r3/t021_strap_zoom.png`. Also seen: the same envelope check finds `ribbon_Wa`/`ribbon_Wb` 1.0–1.25 m inside at z 60–84 m.

### T-011 · fixed, awaiting QA (fps measured headless, round 3) · threejs-lookdev · lit windows, bronze, frame rate
Round 2: strip lighting is present (per-floor bands, ≈30 % of units lit; `lookdev_r2_vs_f2_f7.jpg`). Pass.
Bronze hue median 20.4° against 24.9° in f7 (Δ 4.5°, target ≤ 8°). Pass.
fps: not measured by QA. Headless Chrome throttles rAF (the counter reads 0–1 fps), and the Playwright MCP browser isn't installed. The look-dev agent's GPU-synced bench (1920×1080 pr1, 5.4 ms) is reported but not verified here.
Unblocks when: someone runs `await __bench(40,1920,1080,1)` in a visible browser tab (or QA is allowed to install the Playwright browser). It closes if the result is ≤ 33 ms.

fps (threejs-lookdev, round 3): headless Chrome 158 (`--headless=new --use-angle=metal --enable-gpu --ignore-gpu-blocklist`, ANGLE Metal, Apple M1 Pro, plugged in), round-3 GLB (4.09 MB) + materials, `__bench(60, 1920, 1080, pr)` with a readPixels GPU sync per frame. f2 view: pr 1 **8.4 ms (≈119 fps)**, pr 2 13.7 ms (≈73 fps). f7 view: pr 1 10.0 ms (≈100 fps), pr 2 13.2 ms (≈76 fps). The rAF counter read 60 fps in the same headless session (QA's 0–1 fps came from Chrome's missing display link without those flags). Driver: `scratchpad/ldr3/shot.mjs` in the look-dev agent's scratchpad. Other headless Chromes may have been running at the same time, so treat these as upper bounds on frame time. No phone measured.

<details><summary>Earlier task text</summary>

Frames: pass2_tower_f7.jpg vs ref f7.
Observed: the lit-unit pattern is round blobs on every floor. In f7, individual units are lit as horizontal strips, ≈25–35 % of units, warmer near the soffits. The bronze `#d8834c` is more saturated and orange than f7's champagne rose-gold. The test page shows 0–1 fps (counter in the screenshots).
Expected: per-floor strip emissive with random unit occupancy; bronze base colour nearer `#c9966b`, roughness 0.25–0.3; ≥ 30 fps on the test page at 1080p.
Done when: a side-by-side with f7 shows strip lighting, the bronze hue is within 8° of an f7 ribbon sample, and the fps counter reads ≥ 30.

Fix (threejs-lookdev, T-010 + T-011): `slab_white` glow cut to a faint soffit spill (0.12) and nose line (0.15), sheen removed; lit rooms now per-floor horizontal strips with ≈30 % unit occupancy, party-wall gaps and brighter toward the soffit; bronze `#c9966b`, roughness 0.27. Frame rate: the 0–1 fps counter was rAF throttling in a hidden browser pane, not render cost. GPU-synced bench (`await __bench(40,1920,1080,1)` on the look-dev page): 1920×1080 pr1 5.4 ms (≈186 fps), pr2 11.5 ms (≈87 fps), 1280×720 4.1 ms. Evidence: `scratchpad/eval/pass3_vs_f7_f2.jpg`. Not yet measured: the luminance and hue numbers in the Done-when criteria (QA to run).

</details>

### T-009 · blocked (reference conflict: p.6 vs physical model) · archviz-modeler · tower width on the elevation
Round 2: the centring is fixed. Bands 1–3 centre offsets are +2.7 / −3.3 / −2.6 px. The edges still miss |≤ 8 px| (left +9.1 / +4.9 / +3.8, right −3.6 / −11.5 / −8.9) because the tower is now 12.6–16.5 px (≈2.3–3.1 m) **narrower** than p.6.
Conflict: the earlier round-2 note asked for ≈1.5 m more on the south side. But the physical model, which ranks first, already reads the model as wider: t095 bottom band +18.6 px, t000 mid +27.6 px.
Widening to suit p.6 would worsen the video fit. Hold until T-017 gives model-independent cameras.
Settles it: T-017 cameras, or a real plan dimension for the long face.

<details><summary>Earlier task text</summary>

Round 2: moving the podium 3.5 m north was the right direction. The bands 1–3 offsets dropped from +15…+33 px to −11.5…+10.2 px.
They are not yet inside the ±8 px "done when": band 1 left +10.2 px, band 2 right −11.5 px, band 3 right −9.9 px.
The tower is now 14–17 px (≈3 m) narrower than p.6 along N–S, and the top band is 25 px (≈4.7 m) inset on both sides.
Close the remaining offset by widening the tower ≈1.5 m on its south side, not by shifting again.
Frame: elev_east (bands 1–3).
Observed: with the podium aligned, both tower edges sit 18–33 px right of the reference (≈3.5–6 m). The width is close (Δ 3–12 px).
Expected: shift the tower ≈4 m towards the north, or confirm the podium plan from p.13. Check that this doesn't break the t000/t095 fits.
Done when: elev band 1–3 left/right offsets are |≤ 8 px|.

</details>

### T-014 · open (partly done, round 2) · overlay-qa · QA camera gaps
Done in round 2 (`blender/qa_cameras.py`):
- every video frame is solved directly from traced tangent points, so the interpolated orbit and IoU search are no longer used: t080 31.4 px mean, IoU 0.922;
- the title, rule and seal are blanked in t000–t040 and base1;
- wall-bleed rows in the reference mask are filtered (t040 mid band was +158 px; now +30.8);
- base1/5/9 score 4 traced points each (PL, SL, BL, BR);
- crown-loop tip validation added on t000/t080/t095.

Still open:
- t010 and t020 solve to z −3.6 / −7.6 m (below the podium roof). Frontal views trade height against pitch, so they need a vertical anchor (terrace floor or roof lip on the far side).
- Facade-page cameras are still set by eye (f01's 330° shows the long face, not the south end).
- Trace the p.6 straps as polylines for T-005.
- Trace base9 roof_R/slab0_R and the base5 S-corner apex for T-008.

### T-017 · open · overlay-qa · model-independent camera solve (blocks all camera-dependent verification)
Plan: bundle-adjust fixed physical points that show in 3+ frames (kerb and zebra corners, fountain centre, lamp bases, pool coping corners, ribbon crossing points, terrace column feet), with one shared focal length and per-frame poses.
Then attach the reconstruction to the model frame with one 7-dof similarity (ground plane z = 0, tower axis, roof height).
Cameras then depend on the model only through those 7 global numbers. The < 3 px target applies to the bundle-adjustment reprojection.
What would settle it faster: any real dimension of the physical model or the building (plot size, podium length, floor-to-floor height) to fix the scale.


### T-016 · open (reopened, round 2; lowest priority, site) · archviz-modeler · section h · site: roads, islands, fountain
Round 2: h_site edge chamfer base1 18.2 / base5 11.7 / base9 14.5 (was 31.9 / 19.9 / 20.8; target ≤ 10 on base5/base9).
Lawns and a plot slab are present; the road loop, kerbed islands and zebras don't read.
The model fountain on base9 sits ≈110 crop px right of and ≈120 px above the reference fountain (reference ≈(730, 574)), measured by eye.
Done when: h_site ≤ 10 px on base5/base9 and the fountain centre within 10 px. Hold until the tower tasks are closed (project rule).

<details><summary>Earlier task text</summary>

Section: h_site (base1 31.9 px, base5 19.9, base9 20.8; `sec_h_site_base5.png`).
Observed: the reference shows a road loop around the plot with kerbed islands, zebra crossings, a round fountain at the west entrance forecourt (base5 x≈1040, y≈535), and lawn beds with palms. The model ground is one flat plane.
Done when: the h_site edge chamfer is ≤ 10 px on base5/base9, and the fountain centre is within 10 px.

</details>

### T-013 · done (verified, round 2) · archviz-modeler · south end shape
Measured in the .blend (plan geometry, camera-independent): the south-end radius profile around (0, −12) on slab_05, slab_20 and slab_40 peaks on the axis, with a notch depth of 0.00 / 0.01 / 0.00 m. That is a single convex end with no lobe.
The facade-f01 render (`docs/qa/facade_f01_render.png`) shows no notch; its camera is by eye (T-014).

<details><summary>Earlier task text</summary>

Frames: facade f01 (from the south-west) and f05 (end-on view of the north end, for comparison).
Observed: the video never shows the south end. In f01 the south end is a single smooth round end with no lobes, and the crown edge rises at the south. The model's south end is the mirror of the north end.
Done when: a render at f01's azimuth (330°) shows a single-radius south end, and the overlay with f01 has no lobe notch.

</details>

### T-015 · blocked (needs a plan or site drawing) · archviz-modeler · podium footprint on the east and south
Observed: the video and the renders show the east and south podium edges only obliquely (f06 aerial). The brochure p.13 site map is an illustrative 3D massing, not a plan.
Settles it: a ground-floor plan or a true site plan, or a top-down aerial.
