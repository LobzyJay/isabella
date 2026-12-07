# Isabella: the camera journey (plan + 3D brief)

One continuous flight, driven by page scroll, from the Atlantic to the helipad, inside the **same four chapters as the reference**:
**01 Approach → 02 Arrival → 03 Façade** (past the podium pool, up the gold ribbons) **→ 04 Residences** (residence interior → sky terrace → helipad finale).

Design source: the architecture model film (`~/Downloads/Isabella achitecture model.MP4`): gold ribbons wrapping the tower, the **pool on the podium roof**, a gold **sky terrace ring** about halfway up, and a cantilevered pad at the crown.

This file has two halves:
- **Part A** is the plan for the site (this repo).
- **Part B** is the brief for the 3D session. Paste Part B in there as is.

Reference for the look of the UI: https://isabellademediciiupdated.netlify.app/ (the autopilot pill, chapter label top left, level counter, coordinates and compass top right). That site fakes the flight with stills on a canvas plus light-streak wipes. We keep its UI and replace the stills with a real camera.

---

## Part A: the plan for the site

### A1. The journey, chapter by chapter

The pill stays exactly as on the reference: **Autopilot · 01 Approach · 02 Arrival · 03 Façade · 04 Residences**. The new places (residence interior, sky pool, helipad) live *inside* chapter 04 as beats, so the UI doesn't change; only what the camera shows does. The chapter label top left changes per beat (as the reference already does: "The sky pool" sits under 04).

| # | Pill | Beats (top-left label) | Where the camera is | Headline (current copy) | How it's made |
|---|---|---|---|---|---|
| 01 | Approach | The approach | High over the Atlantic, descending toward Victoria Island, tower centred | Where Lagos meets the Atlantic. | **Live 3D** (GLB) |
| 02 | Arrival | The arrival · The address | Glides down through the palms to the water display; ends at eye height facing the glass entrance, the lit lobby (aquarium glow) visible through the glass | You arrive to the sound of water. / A name Lagos will never forget. | **Live 3D** (GLB) |
| 03 | Façade | The sky pool · The façade | From the entrance, cranes up over the podium and skims low across the **podium pool deck** at dusk, then rises along the gold ribbons; level counter climbs to the residence floor, slows at one lit window | The sky pool. / Fifty-five storeys, above the noise. | **Live 3D** (GLB; the pool is in the model) |
| 04 | Residences | The residences → The sky terrace → The crown | **a)** pushes through that window into the residence: living room → bedroom with the panoramic window. **b)** out through the doors onto the gold **sky terrace** ring, Lagos below. **c)** cranes up the ribbons to the crown and helipad, pulls out to the full tower, ends on **Reserve a Unit** | A key for every ambition. / The sky residences. / Nigeria's tallest & most luxurious hotel. | **a, b: video** (AI, first + last frame). **c: live 3D** |

If you'd rather show five, the helipad beat (04c) can become **05 Crown** without touching anything else. The lobby aquarium isn't flown into; it's glimpsed through the glass at the end of 02 and stays in the amenities overlay.

Why this works: the camera stays outside for 01–03 (all live 3D, one unbroken shot) and only goes inside once, in 04. Each switch between live 3D and video is covered by something physical:

| Seam | What hides it |
|---|---|
| 03 → 04a (3D → video) | The window glass: camera pushes through a reflection; the video's first frame is rendered from the same GLB camera, so it matches |
| 04a → 04b (video → video) | The terrace doors / curtains opening onto bright dusk sky |
| 04b → 04c (video → 3D) | The clip ends on a frame rendered from the GLB on the sky terrace; the camera tilts up the ribbons into open sky |

### A2. How it's built (ranked, and what we pick)

Research summary (December 2026). Nothing today turns one brochure render into a room you can walk far through. So:

1. **Pick: hybrid.** Live three.js for everything outside (01, 02, 03 and the helipad finale 04c: the GLB we already have). AI video only for the residence interior and the step out onto the sky terrace (04a, 04b), made from **first frame + last frame** so each clip starts and ends on a known picture. Frames are drawn to a canvas in step with scroll.
2. **Upgrade later: Gaussian splats** for one or two hero spaces (the residence, the pool deck): World Labs Marble makes a splat room from one image; we render it in three.js with **Spark** (sparkjs.dev, MIT, needs three r180+, we're on r187). Real 3D, but soft once the camera moves far from the original view. Needs Marble's Pro plan for commercial use.
3. **Fallback for exact brochure fidelity: Blender camera projection.** fSpy matches a camera to the brochure render, the render is projected onto rough boxes, and the camera moves ±15°. Most faithful, smallest moves, most hand work. The Blender MCP is connected in this environment.

Not used: Apple SHARP (research-only weights), Lyra (data-centre GPUs), VGGT/MASt3R (need many photos of the same room), TRELLIS/Hunyuan3D (objects, not rooms).

### A3. Tools for the video shots

| Job | Tool | Notes |
|---|---|---|
| First + last frame video | **Veo 3.1 first-last-frame** (`fal-ai/veo3.1/first-last-frame-to-video`), **Seedance 2.5** (`bytedance/seedance-2.5/us/image-to-video`, optional end frame, up to 30 s), **Kling O1 Pro** (`fal-ai/kling-video/o1/image-to-video`) | All on fal.ai (the fal MCP is connected here, so test clips can be made from this repo's session). Veo documents the widest camera vocabulary. Make 3–4 takes per shot and pick |
| Smoother motion | **Practical-RIFE** (MIT) | 24 → 48/60 fps so slow scrolling doesn't stutter |
| Sharper frames | **SeedVR2** (Apache 2.0) for video, **Real-ESRGAN** for single stills | AI video comes out at 720p/1080p |
| Offline render of the 3D path (phones) | **HyperFrames** or **Remotion** | Records the live three.js path to MP4 so weak phones can play a video instead of running WebGL |
| UI polish | **Impeccable** skill | Final pass on the HUD and pill |

Known risk: in an independent test no model reliably followed "crane up" or "pedestal". That's why the crane up to the helipad (04c) is live 3D, not AI.

From the 15-repo list you sent, only Three.js, Blender MCP, Real-ESRGAN, HyperFrames/Remotion and Impeccable matter here. huashu-motion, onetake, Lemo-Opuscar, Manim, Motion Canvas, mg-styles, anything2explainer and Excalidraw are for explainer/launch films, not this. (I couldn't open the X post itself; I went by the list you pasted.)

### A4. Playing it on the web

- **One timeline.** Page scroll maps to 0–1 across the whole journey; each chapter owns a slice. The pill's autopilot plays the same timeline on a clock; clicking a chapter tweens to its start.
- **Live segments:** the GLB camera follows the named camera animations from the 3D session (Part B), sampled by scroll progress (`AnimationMixer.setTime`).
- **Video segments:** decode frames with **WebCodecs** onto the same canvas (repo examples: `diffusionstudio/webcodecs-scroll-sync`, `plutotcool/fsv`). Fallback: a `<video>` encoded with a keyframe on every frame:
  - `ffmpeg -i in.mov -vf scale=1920:-2 -r 30 -c:v libvpx-vp9 -crf 32 -b:v 0 -g 1 -pix_fmt yuv420p -an -row-mt 1 out.webm`
  - Safari: `-c:v libx264 -crf 23 -g 1 -pix_fmt yuv420p -movflags faststart`
- **Budgets:** about 8 MB per video chapter on desktop (1920 wide), 4 MB on phones (1080×1920, vertical). Load the next chapter while the current one plays.
- **Phones:** vertical versions of every shot (Part B asks for both). Weak devices get the whole journey as video.
- **Pill:** unchanged from the reference (4 chapters + autopilot). The progress line under it runs across all beats; 04 just takes a longer slice of scroll.
- **Reduced motion:** one still per chapter with crossfades.
- **HUD:** chapter label, level counter (0 at the street, climbing through 03 to the unit's floor, 55 at the pool and crown), coordinates, compass that turns with the camera heading.

### A5. Order of work

1. **Spike (1–2 days):** one seam end to end: 03 → 04a (GLB façade → through the window → AI clip → residence living room), scrubbed by scroll on desktop and phone. This proves the method before anything else is made.
2. **3D session delivers Part B** (cameras, handoff frames, roof and pool geometry).
3. **Generate the video beats** (04a, 04b): takes, pick, RIFE, upscale, encode.
4. **Wire the timeline** into the existing 4-chapter pill, autopilot and HUD (beat labels inside 04).
5. **Phones and reduced motion.**
6. **Polish** (Impeccable pass, timing, sound optional).

### A6. Decisions needed from you

1. **Seeing the roof.** The current brief says "the roof is never seen from above" (`HERO3D.eyeMax` in `src/hero3d/mount.ts`). The helipad finale (04c) needs to look down on the crown. Is the client OK with that now?
2. **Time of day.** The GLB is lit for blue hour (dusk). The netlify reference uses a warm sunset. Pick one for the whole journey; I'd keep **dusk** since the lightmaps are already baked for it.
3. **Helipad.** It isn't in the current amenity copy. Confirm it's in the brochure / design before we build the finale on it.
5. **4 or 5 chapters.** Plan is 4 (as the reference). Say if the helipad should be its own **05 Crown**.
4. **Splats or video only** for the residence and pool (splats cost a Marble Pro plan and more phone tuning).

---

## Part B: brief for the 3D session (paste this in)

> **Context.** The Isabella site will scroll one continuous camera from the Atlantic to the helipad, in four chapters: **01 Approach** (aerial) → **02 Arrival** (down to the entrance and water display) → **03 Façade** (crane up over the podium pool deck, then up the gold ribbons to one residence window) → **04 Residences** (through the window into the residence, out onto the gold sky terrace ring, crane up to the helipad, pull out to the full tower). Exterior shots run live in three.js from your GLB. Interior shots will be AI video made from **a first frame and a last frame that you render**, so your renders are the anchors that keep everything matching. Please deliver the items below.

### B1. Look rules (apply to every shot)

- **One time of day: blue hour / dusk**, same as the current v3 lightmaps (unless told otherwise). Sun just below the horizon over the Atlantic, warm amber LEDs on the bands, interiors warmer than the sky.
- **Same grade everywhere:** AgX or Neutral tone mapping at about −1.3 EV like the v3 handoff. No bloom, no glow (the client rejected it).
- **No 360 spins.** Moves are slow and level: dolly, glide, crane. Verticals stay vertical.
- **Lenses:** 35 mm for exterior wides, 50 mm for façade details, 24 mm for interiors (never wider than 20 mm).
- **Scale:** metres, tower top ≈ 196 m, Y up, same origin as `isabella_v3.glb`.
- **No people** in the hero frames (AI adds them badly and they drift).

### B2. What to build or add to the model

| Need | Why | Detail |
|---|---|---|
| **Entrance**: canopy, glass doors, water display, drop-off | Chapter 02 ends here | Doors must be see-through glass with a warm lit lobby behind (a simple lit box with the aquarium's blue glow is enough) |
| **One typical residence unit** behind a real façade bay, with its panoramic window lit | 03 → 04 seam | Pick a floor around 30–40. The window must line up with a façade bay so the camera can push straight in |
| **Podium pool deck** (infinity edge, loungers, palms, lit water) | 03 (live) | The camera skims ~3 m over the water, so it needs real detail and a good water material |
| **Sky terrace ring** (the gold band halfway up) with glass balustrade, reachable from the residence floor | 04b → 04c | Put the residence unit on or next to this level so the camera can walk out onto it |
| **Crown + helipad** (H marking, lights, edge railing) | 04c | Will be seen from above |
| Simple **surroundings**: shoreline, roads, low blocks, palms | Approach and arrival | Low-poly is fine; it sits behind the tower |

Interiors can be rough: they only need to be right in the handoff frames. If you can model them properly, even better: then we can fly through them live instead of using video.

### B3. Cameras to animate (export inside the GLB)

Name them exactly like this. Each is one animation clip, 30 fps, frame 0 to the end frame listed. The site scrubs them by scroll, so motion should be **even speed** (linear-ish, eased only at the very start of 01 and the end of 04c).

| Camera | From | To | Length | Lens | Notes |
|---|---|---|---|---|---|
| `CAM_01_approach` | 600 m out over the sea, 250 m up, tower centred | 150 m from the tower, 40 m up | 8 s | 35 mm | Slight descent, no rotation past ±12° |
| `CAM_02_arrival` | End of 01 | 6 m in front of the entrance, 1.6 m eye height, facing the glass doors | 6 s | 35 mm | Glides low past palms and the water display |
| `CAM_03_facade` | End of 02 | Cranes up over the podium, glides low across the pool deck, then rises along the gold ribbons, settling 3 m from the residence window, looking in | 10 s | 35 → 50 mm | Ends on exactly `HO_03_end` |
| `CAM_04c_helipad` | On the sky terrace, looking up the ribbons | Cranes up and over the helipad, then pulls out to the full tower, ending on the same framing as the site's hero | 8 s | 35 mm | Ends level, tower centred, room above for the Reserve button |

Also add named **empties** (nulls) at: `ANCHOR_entrance_door`, `ANCHOR_water_display`, `ANCHOR_pool_deck`, `ANCHOR_unit_window`, `ANCHOR_sky_terrace`, `ANCHOR_pool_edge`, `ANCHOR_helipad`. The site uses them for HUD labels and the level counter.

### B4. Handoff frames (the most important deliverable)

These are stills rendered from exact camera positions. They become the first/last frames of the AI video, so they must match the live GLB pixel for pixel in framing.

For each one deliver: **PNG, 2560×1440 (16:9) and 1440×2560 (9:16)**, plus the camera itself as a named camera in the GLB (`HO_xx_...`) so the site can cut to it exactly.

| Frame | Exact shot | Paired with brochure render (in this repo, `public/assets/`) |
|---|---|---|
| `HO_03_end` | Last frame of `CAM_03_facade`: 3 m outside the lit residence window, looking in | First frame of clip 04a |
| `HO_04_living` | Inside: residence living room, 24 mm, eye height | `da8544351ad71af790c5542db3f9833b.webp` (living, marble) |
| `HO_04_bedroom` | Bedroom with the panoramic window, Lagos at dusk outside | `fc3f6f553e00971da086696a28c8334b.jpg` (bedroom, curved window) |
| `HO_04_terrace` | Doors open onto the terrace, bright dusk sky | Last frame of clip 04a |
| `HO_04_skyterrace` | On the sky terrace ring, eye height, looking up the ribbons toward the crown | Last frame of clip 04b = first frame of `CAM_04c_helipad` |

Other brochure renders if you want an extra beat in 04a: `cf51d5ff04480e9467f96bc57be40ff8.webp` (bathroom), `2cd0212cd485b7326be3d1f3d5e3b71c.webp` (bedroom), plus for the look of the podium pool in 3D: `e8e8c7c7391d2b9277ea23d42485a668.webp` (sunset pool deck) and `52d77b4da5917bf40f0b216c8fc0682b.jpg` (infinity pool, day). If your session has better interior or pool references from the brochure, use those and tell me the file names.

**The trick:** if the brochure render and your 3D room don't match exactly, render your handoff frame to match the brochure's composition (fSpy the brochure image to get its camera). The AI clip then morphs from your frame to the brochure frame, and the viewer sees the brochure room come alive.

### B5. AI clips to make from those frames

Made after B4 arrives (in this repo's session or yours, via fal). Each clip: 5–8 s, 1080p, then RIFE to 60 fps, SeedVR2 upscale, encoded as in A4. Prompt pattern:

> *"Smooth slow cinematic [dolly forward / glide / lateral track], steady gimbal, no cuts, constant speed, architectural interior, warm dusk light, photoreal, no people, no text. Start: [describe first frame]. End: [describe last frame]."*

| Clip | First frame | Last frame | Move |
|---|---|---|---|
| 04a-1 | `HO_03_end` | `HO_04_living` | Dolly forward through the window glass into the living room |
| 04a-2 | `HO_04_living` | `HO_04_bedroom` | Glide through the living room into the bedroom |
| 04a-3 | `HO_04_bedroom` | `HO_04_terrace` | Slow push to the window, doors drift open onto the terrace |
| 04b | `HO_04_terrace` | `HO_04_skyterrace` | Step out through the doors onto the terrace ring, slow tilt up the gold ribbons |

### B6. Export checklist

- `isabella_v4.glb`: Draco, KTX2 textures, ≤ 8 MB, with the 4 animated cameras (`CAM_01`, `CAM_02`, `CAM_03`, `CAM_04c`), the `HO_` cameras and the `ANCHOR_` empties. Lightmaps baked for the new roof, pool deck and entrance (same `LM_*.webp` + `lightmaps.json` format as v3).
- A phone version `isabella_v4_mobile.glb` ≤ 4 MB (fewer interior details, 1K lightmaps).
- `handoff/` folder: all `HO_` PNGs at both sizes.
- Optional: the four camera animations rendered as MP4 (1920×1080 and 1080×1920, 30 fps), used as the phone fallback.
- A short note: units, origin, the floor number of the residence unit, and anything that differs from this brief.
