# Isabella 3D: asset credits

All files live under `public/assets/3d/`. Licence checked on the source page at download (2026-12-06).

## Downloaded (in the repo)
| Asset | File(s) | Bytes | Source | Author | Licence |
|---|---|---|---|---|---|
| Kiara 9 Dusk HDRI (1k) | hdri/kiara_9_dusk/kiara_9_dusk_1k.hdr | 1,508,114 | https://polyhaven.com/a/kiara_9_dusk | Greg Zaal | CC0 |
| Metal009 brushed metal (normal GL, roughness; resized 1k to 512 JPG) | textures/brushed_bronze/Metal009_*_512.jpg | 85,463 | https://ambientcg.com/view?id=Metal009 | ambientCG (Lennart Demes) | CC0 |
| White Plaster 02 (normal GL, roughness; 1k to 512) | textures/white_plaster/white_plaster_02_*_512.jpg | 114,373 | https://polyhaven.com/a/white_plaster_02 | Poly Haven | CC0 |
| Water normals (512) | textures/water_normal/waternormals.jpg | 91,366 | https://github.com/mrdoob/three.js/blob/r170/examples/textures/waternormals.jpg | three.js authors | MIT (keep three.js licence notice) |

Total added: ~1.80 MB. Colour (albedo) maps are not used: colours come from `src/hero3d/materials.ts`.

## Shortlisted, not downloaded (verify licence and tri count on download)
| Kind | Candidate | URL | Licence | Notes |
|---|---|---|---|---|
| Helicopter | Quaternius, "Helicopter" (Ultimate Spaceships/Vehicles packs, via Poly Pizza) | https://poly.pizza/u/Quaternius (search "helicopter") | CC0 | low-poly, typically 1-3k tris, <200 KB GLB |
| Helicopter (alt) | Kenney "Car Kit"/"Space Kit" has no heli; fallback: Sketchfab downloadable filter, CC-BY | https://sketchfab.com/search?features=downloadable&licenses=7c23a1ba438d4306920229c12afcb5f9&q=helicopter | CC-BY 4.0 | credit author per model |
| Palm trees | Quaternius "Ultimate Nature Pack" (palm variants) | https://quaternius.com/packs/ultimatenature.html | CC0 | ~300-800 tris per palm; instance them |
| Cars | Kenney "Car Kit" | https://kenney.nl/assets/car-kit | CC0 | ~500-1.5k tris per car, whole kit a few MB; ship 2-3 models |
| Cars (alt) | Quaternius "Cars Pack" | https://quaternius.com/packs/cars.html | CC0 | ~1-2k tris each |

Tri counts above are estimates from the pack pages; measure with `blender/inspect_glb.py` or gltf-transform inspect before shipping.

## Models (in the repo)
| Asset | File | Bytes | Source | Author | Licence |
|---|---|---|---|---|---|
| Palm Tree (podium roof planting) | models/palm_quaternius/palm.glb | 25,200 (from 115,980) | https://poly.pizza/m/DsrrAYmucG | Quaternius | CC0 |

Palm: 3,208 triangles, 1 mesh, 1 atlas material. Optimised with gltf-transform (`optimize --compress meshopt --texture-compress webp --texture-size 256`); loading it needs `GLTFLoader.setMeshoptDecoder(MeshoptDecoder)` from `three/examples/jsm/libs/meshopt_decoder.module.js`. Instance it (InstancedMesh) for many palms.

## Props and deck materials (in the repo, `public/assets/3d/props/`), added 2026-12-06
Licence checked on each source page at download. Poly Pizza model pages state the licence per model (Quaternius = CC0; Poly-era uploads by named authors = CC-BY 3.0). Bytes are as shipped (after optimisation where noted).

| Asset | File(s) | Bytes | Source | Author | Licence |
|---|---|---|---|---|---|
| Palm Trees (5 variants, one GLB) | props/palms/quaternius_palm_trees/palm_trees_5var.glb | 73,396 (from 1,120,784) | https://poly.pizza/m/VYslw9DEi6 | Quaternius | CC0 |
| Kenney Nature Kit palms (tall, detailed tall/short, bend, short) | props/palms/kenney_palms/tree_palm*.glb | 102,424 | https://kenney.nl/assets/nature-kit | Kenney | CC0 |
| Bush (large) | props/plants/quaternius_bush/bush.glb | 21,688 (from 131,172) | https://poly.pizza/m/ooG6CkLyE8 | Quaternius | CC0 |
| Bushes (3 variants) | props/plants/quaternius_bushes/bushes_3var.glb | 95,164 (from 472,900) | https://poly.pizza/m/J2h3HrO356 | Quaternius | CC0 |
| Bush with Flowers | props/plants/quaternius_bush_flowers/bush_flowers.glb | 111,148 (from 809,728) | https://poly.pizza/m/U1ymDy8tbY | Quaternius | CC0 |
| Hedge | props/plants/quaternius_hedge/hedge.glb | 30,524 (from 160,192) | https://poly.pizza/m/df8uCl1YpK | Quaternius | CC0 |
| Kenney Nature Kit bushes + large pot | props/plants/kenney_plants/*.glb | 33,864 | https://kenney.nl/assets/nature-kit | Kenney | CC0 |
| Kenney Furniture Kit lounge sofas, tables, chairs, potted plant | props/furniture/kenney_lounge/*.glb | 132,156 | https://kenney.nl/assets/furniture-kit | Kenney | CC0 |
| Stone Fire Pit (1k glTF, textures resized to 512) | props/furniture/stone_fire_pit/ | 362,417 | https://polyhaven.com/a/stone_fire_pit | Poly Haven | CC0 |
| Teal Chaise Lounge Chair (sun lounger) | props/furniture/lounger_chaise/lounger_chaise.glb | 23,172 (from 135,708) | https://poly.pizza/m/7DzApo8dST5 | S. Paul Michael | **CC-BY 3.0: credit required** |
| Parasol | props/furniture/parasol_zsky/parasol.glb | 4,388 (from 8,692) | https://poly.pizza/m/FLEbO2jluO | Zsky | **CC-BY 3.0: credit required** |
| Patio Tiles (pool deck stone; diff, nor_gl, arm 1k) | props/materials/patio_tiles/ | 431,152 | https://polyhaven.com/a/patio_tiles | Poly Haven | CC0 |
| Wood Floor Deck (timber deck; diff, nor_gl, arm 1k) | props/materials/wood_floor_deck/ | 787,330 | https://polyhaven.com/a/wood_floor_deck | Poly Haven | CC0 |
| Tiles 132 A (turquoise pool mosaic; colour, normalGL, rough, AO 1k) | props/materials/Tiles132A/ | 805,397 | https://ambientcg.com/view?id=Tiles132A | ambientCG | CC0 |
| Travertine 009 (pool coping / deck edge; colour, normalGL, rough, AO 1k) | props/materials/Travertine009/ | 359,497 | https://ambientcg.com/view?id=Travertine009 | ambientCG | CC0 |

Total added: 3,375,553 bytes (~3.38 MB). All JPGs re-saved at quality 72 (sips); fire-pit textures resized to 512.

Required on-site credit line (CC-BY 3.0):
> "Teal Chaise Lounge Chair" by S. Paul Michael and "Parasol" by Zsky, via Poly Pizza, licensed CC-BY 3.0 (https://creativecommons.org/licenses/by/3.0/).

Optimisation: poly.pizza GLBs run through `gltf-transform optimize --compress meshopt --texture-compress webp --texture-size 512 --join false --simplify false --instance false` (lounger with join on). Loading needs `GLTFLoader.setMeshoptDecoder(MeshoptDecoder)`. Kenney GLBs are untouched and use `KHR_materials_unlit`: replace their materials with MeshStandardMaterial on load (or they render flat, unlit).

## Shortlisted, not downloaded (props)
| Kind | Candidate | URL | Licence | Notes |
|---|---|---|---|---|
| Street light | Quaternius "Street Light" | https://poly.pizza/m/nFwrlcLvM5 | CC0 | 324 tris, 11 KB |
| Street light (alt) | Quaternius "Streetlight" | https://poly.pizza/m/Bq1Qj4DAre | CC0 | 526 tris, 19 KB |
| Car (hatch) | Quaternius "Car" | https://poly.pizza/m/unqqkULtRU | CC0 | 3,124 tris, 174 KB raw |
| Car (SUV) | Quaternius "SUV" | https://poly.pizza/m/xsMtZhBkxL | CC0 | 3,294 tris, 182 KB raw |
| Cabana | Poly by Google "Cabana and curtains" | https://poly.pizza/m/egIoNswl-1t | CC-BY 3.0 | Dark-wood pergola, wrong style for the white render cabanas; better to model (see docs/props-schedule.md) |
| Realistic tall palms | Poly by Google "Royal palm tree" / "Queen Palm Tree" | https://poly.pizza/m/8jBgu5ydkS_ , https://poly.pizza/m/ficLBIjGliK | CC-BY 3.0 | 3.1k / 3.9k tris, ~2.7 MB each raw (big textures); use only if the CC0 palms read too stylised |
