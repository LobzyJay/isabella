# New Isabella tower: exterior 3D plan

Sources studied: `Facade design.pdf` (14 renders), `Isabella Brochure.pdf` (39 pages), `Isabella achitecture model.MP4` (22.5 s, 2160×3840, physical model turntable + city render + seal end card).

## What the new building is (the brief for the model)

| Part | What the references show |
|---|---|
| Tower | ~55 storeys, tall rounded slab, slightly fatter in the middle. Plan is a soft-cornered rectangle whose long faces are **scalloped** (3–4 lobes), so every floor reads as a wavy white balcony band over dark blue-grey glass. |
| Balcony bands | One white slab edge per floor, wavy in plan, deep shadow line under it. This repetition is 80% of the look. |
| Bronze ribbons | 3–5 thick bronze/gold tubes that sweep up and across the facade diagonally, crossing each other, meeting at the crown and wrapping round the sky terrace. Organic, like a loose cage. |
| Sky terrace | A glazed, warmly lit gap around the 40th floor (sky pool + bar) where the bronze ribbons form a ring. |
| Crown | Top steps in; a bronze cantilevered lip/"cap" on one corner; roof carries a **round helipad** (white H on dark disc, edge lights). |
| Podium | ~6 floors, flowing curved plan, white horizontal bands, warm screens with circular medallion motif, rooftop **free-form pool** with palms, ground floor of tall glass between white tree-like columns with a big curved canopy at the entrance. |
| Context | Victoria Island at dusk: mid-rise white blocks, palms, roads with cars, Atlantic and sunset behind, a helicopter in the sky. |

Old `isabella_v3.glb` is the previous design and does not match; the scene setup in `src/hero3d/mount.ts` (loader, Draco, lightmaps, camera, post) is reusable.

## Approach

**Model the tower procedurally in Blender (5.1, already installed, MCP add-on available), export GLB, keep the three.js hero.** No download exists of this building, and an AI image-to-3D mesh would get the floor rhythm and ribbons wrong. The design is very procedural, which makes it a good fit for code:

1. **Plan profile** – one 2D curve for the scalloped floor plate, plus a scale curve over height (belly in the middle, step in at the crown). Calibrate proportions from the front/side renders (facade p.2, p.5) by tracing against them as background images in Blender.
2. **Floors** – Geometry Nodes: instance the profile per floor (~3.3 m), extrude a thin white slab edge with a rounded nose, glass curtain wall set back behind it. One instanced floor = light file.
3. **Bronze ribbons** – 4–5 hand-placed Bezier curves following the renders, beveled to round tubes, snapped to the slab edge offset.
4. **Sky terrace, crown, helipad** – separate pieces modelled directly.
5. **Podium** – curved plan, banded floors, medallion screen as a texture/alpha (not geometry), rooftop pool, canopy + columns.
6. **Bake** – reuse the existing lightmap pipeline (slabs, glass, podium) so the web scene stays light; export Draco GLB, target < 6 MB desktop.
7. **Check** – render from the same camera angles as facade p.2 and p.5 and the video, and compare side by side before touching the website.

## Downloaded assets (to stay on brand without building from scratch)

Only free, commercial-OK licences; credits noted in the repo.

| Need | Source | Licence |
|---|---|---|
| Dusk sky / lighting HDRI | Poly Haven (e.g. a sunset sky HDRI) | CC0 |
| Palm trees (podium + streets) | Poly Haven / Quaternius nature packs | CC0 |
| Helicopter (in flight near the tower, as in facade p.1/p.5) + one parked on the helipad | Sketchfab "downloadable" filter, low-poly ~10–30k tris, CC-BY | CC-BY (credit) |
| Cars on the roads | Quaternius / Kenney car packs | CC0 |
| Surrounding mid-rise blocks | Simple procedural boxes with window textures (cheap, and keeps focus on the tower) | own |
| Water / pool, glass, brushed bronze, concrete materials | Poly Haven / ambientCG textures | CC0 |

All assets are re-materialled to the brochure palette: deep navy glass, warm white bands, bronze #B08A5A-ish ribbons, amber interior glow.

## Order of work (exterior first)

1. Trace and block out the tower massing + floor bands; send you 3 comparison stills. **Checkpoint.**
2. Ribbons, sky terrace, crown, helipad. **Checkpoint.**
3. Podium + pool + canopy.
4. Context: HDRI, palms, cars, blocks, helicopter.
5. Bake, export, swap into the hero (`HERO3D.model`), tune camera/lights to the dusk look.
6. Later: interior shots (lobby aquarium, sky pool, suite) as a separate phase.

## Open questions for you

- Is there any CAD/Revit/SketchUp file or floor plan from the architect? It would replace step 1's tracing and make it exact.
- Hero output: live interactive 3D on the site (as now), a rendered video, or both?
- Helicopter: flying past, parked on the pad, or both?
