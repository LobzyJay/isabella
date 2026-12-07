# Tower for web: prep plan (2026-12-07)

Source: `blender/work/full_cast.blend` (2.7 m straps, garden v2, dusk lookdev).

## Where it stands
- Live hero (`src/hero3d/mount.ts`) loads `public/models/isabella_v3.glb`: the old v3 handoff model, Draco, with baked lightmaps and its own material names (Glass, LED_Amber, Fascia…). It has none of the new straps, crown or garden.
- Lookdev page (`/lookdev.html?tower`) loads `public/assets/3d/lookdev/tower.glb` (meshopt) and swaps materials by Blender name through `src/hero3d/materials.ts`. That export is from 2026-12-06, before today's straps, garden and lookdev.
- So the web path already exists: export from Blender → swap materials by name in three.js. The job is to get the new scene into it at a web budget, then move the hero onto it.

## What the scene costs now (visible, render-enabled meshes)
| Part | Triangles | Objects |
|---|---|---|
| ribbon_suit (bronze cast) | 301.6 k | 1 |
| tower (49 slabs × 4.8 k, glass) | 259.4 k | 52 |
| detail_slabs | 107.5 k | 141 |
| roof_garden | 97.1 k | 250 |
| podium | 96.1 k | 62 |
| interior | 41.2 k | 47 |
| mullions | 29.1 k | 49 |
| rest (crown, terrace, site, roof) | 35.0 k | 142 |
| **Total** | **967 k** | **744 objects, 45 materials** |

## Budget
- Desktop: ≤ 350 k triangles, ≤ 80 draw calls, GLB ≤ 6 MB (meshopt), textures ≤ 2 MB.
- Mobile: ≤ 180 k triangles (second, lighter GLB), same materials.
- The hero never sees the roof from above (eye stays below the crown), so the garden can be cut hard for the hero and kept fuller for any later roof shot.

## Steps
1. **Straps, 302 k → ~90 k.** Decimate `ribbon_suit` with planar + collapse, keeping the edges sharp, and check the joins and the crown loop close up against today's render. Mobile ~45 k.
2. **Slabs, 237 k → ~50 k.** The 49 floor slabs carry 4.8 k triangles each for rounded edges you can't see from 100 m. Lower the edge segments and merge them into one mesh (they already share one material).
3. **Garden, 97 k → ~25 k.** Shrubs, palms and bushes become instanced meshes (`EXT_mesh_gpu_instancing`; today 46 + 28 + 28 + 26 copies of the same mesh). Drop the fill shrubs on mobile.
4. **Podium, interior and mullions.** Merge by material. Slats and medallions get instanced or decimated.
5. **Materials.** Fold the 45 Blender materials into the `materials.ts` library by name. Add the new ones (rg_*, bronze at 2.7 m, roof_deck warm stone, lights). Lights stay real-time: a few points/spots only, emissive for the rest. The garden's 32 Blender lights don't transfer.
6. **Export** one script, `blender/export_web.py`: apply modifiers, apply the cuts above to a copy, export `tower.glb` + `tower_mobile.glb`, then `gltfpack` (meshopt + quantise). Rerunnable from `full_cast.blend`.
7. **Check in the lookdev page.** Same camera as the reference shots, side by side with today's Blender dusk render, plus triangle, draw-call and frame-time numbers. You test on localhost.
8. **Move the hero** from `isabella_v3.glb` to the new GLB (material swap by name, and the lightmaps question: rebake or go live-lit). This is a separate step after you sign off the lookdev view.

## Decisions for you
- Lightmaps: the v3 hero bakes diffuse light into textures (looks richer, +1–2 MB, rebake on every model change). I'd go live-lit first and bake once the model is final.
- Garden on mobile: keep only palms + beds, or match desktop?

## Done (2026-12-07)
Decisions: live-lit + baked AO (no full lightmap bake), quality kept up; one tower for the whole site.

- `blender/export_web.py` (rerunnable): `Blender -b blender/work/full_cast.blend --python blender/export_web.py -- desktop|mobile`.
  Copies visible meshes, cuts, instances the garden, merges by material, bakes AO (Cycles, 4 m) into UV1 → glTF occlusion, exports Draco + WebP.
- Output `public/assets/3d/web/`:

| | Triangles drawn | File | Meshes | Garden instances |
|---|---|---|---|---|
| tower_desktop.glb | 591 k (498 k merged + 93 k instanced) | 4.9 MB | 39 | 137 |
| tower_mobile.glb | 276 k (225 k + 50 k) | 3.1 MB | 39 | 61 (no fill shrubs) |

- Cuts: straps 302 k → 100 k (desktop) / 51 k (mobile); slabs 237 k → 118 k with the nose-profile UVs kept (0.03 % of loops off their level, so the LED line shader still lines up); rails halved. Mobile also thins the other big meshes to 35 %. Close-ups at 8 m (`docs/cast/web_export_vs_blend.jpg`) match the Blender cast.
- AO: slabs, straps, podium, roof deck, ground, garden. Not on glass, interiors, light strips, mullions or screens (they bake near black and are dark or lit anyway). Applied as `aoMap` (darkens ambient/HDRI light only), strength `AO.intensity` in `materials.ts`.
- Site: `src/hero3d/tower.ts` is the one loader for the hero and the journey (axis at origin, ground y = 0, the f2 street-level face toward +z, dusk HDRI + warm key / cool rim, ACES at 0.92). The old `public/models/` (isabella v1–v3 + lightmaps) is removed.
- Dev check page: `/lookdev.html?tower&web` (or `&web=mobile`), `&ao=0` to compare without AO.

Not verified in a browser here (you test on localhost): hero framing with the new model's proportions, the f2 face as the hero face (`TOWER.frontAz`), exposure over the sky plate, journey camera paths (placeholders made for v3).
