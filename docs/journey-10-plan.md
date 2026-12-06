# The journey: from 7/10 to 10/10

Plan for `journey-25d.html`. Concept test, so non-commercial models are fine.
Storyboard: `docs/journey-storyboard-v2.jpg`. The chosen brochure images are copied to `public/journey/brochure/`.

## 1. Where it stands (7/10)

**Working:** the story order, the pool water, the helicopter, the depth dissolve, the HUD and pill, true colours.

**Holding it back:**

| # | Problem | Why it costs points |
|---|---|---|
| 1 | **Wrong interiors.** The façade renders only show the outside; the medallion entrance close-up doesn't add anything | The brochure has the real arrival, lobby and suites |
| 2 | **Soft pictures.** Sources 900–1900 px wide, shown on a ~2900 px canvas at 1.3× zoom | Reads as "image", not "film" |
| 3 | **Muddy light.** Daytime renders tinted toward sunset look brown | Breaks the light story |
| 4 | **It's still a photo.** Shallow parallax, nothing revealed as the camera moves | The ceiling of single-image 2.5D |
| 5 | **Stop-start camera.** Every shot eases to rest at its edges | The opposite of one continuous flight |
| 6 | **One transition for everything.** Every cut is the same dissolve | Feels like a slideshow |
| 7 | **Type on busy picture**, an orphaned "gold." | Legibility and polish |
| 8 | **No sound, little life.** | The two biggest premium signals |
| 9 | **Crown cropped**, everything loads at once | Composition, first impression |

## 2. What 10/10 means

1. Paused on any frame, it looks like a film still, sharp at full screen.
2. The light moves one way: afternoon → golden hour → sunset → dusk.
3. The camera never stops between shots. It slows under each headline, then carries on.
4. Moving the camera reveals things: near objects pass in front of far ones, water and reflections move.
5. Every cut has a reason, and no two cuts in a row are the same.
6. Words land when the camera slows, on calm parts of the picture.
7. With sound on, you hear the evening change.
8. 60 fps on a recent iPhone. First shot on screen in under 2 s.
9. **One thing nobody has seen on a property site before** (section 4).

## 3. The new shot list: 9 shots, 4 chapters

Brochure images for the inside, façade renders only where the brochure has nothing better. Removed: the medallion entrance, the map, the car close-up, the second aquarium.

| Shot | Image | Light | Camera | Live touch | Cut out |
|---|---|---|---|---|---|
| **01 Approach** | | | | | |
| S1 Over Victoria Island | brochure 03 (aerial, bridge, helicopter) | afternoon | slow descent toward the tower, city sliding under | traffic flowing on the avenue, boats on the lagoon, helicopter | **push-through** into the tower's base |
| **02 Arrival** | | | | | |
| S2 The arrival | brochure 14 (podium, palms, guests) | late afternoon | low glide toward the glass doors | palms sway, warm light spills from the lobby | **through the doors**: glass reflection slides off, step inside |
| S3 The aquarium and the lifts | brochure 18 | inside | lateral track past the aquarium to the lifts | real fish, caustic light on the marble, bubbles | **lift doors close** (see 4B) |
| **03 The Rise** | | | | | |
| S4 The podium pool | brochure 15 | golden hour | rising crane shot over the pool | rippling water, glints, palms | **continued rise** |
| S5 The sky pool, level 40 | brochure 30 | golden hour | push out between the columns to the ocean | infinity edge moving, the yacht drifts | **match cut** on the gold strut to the ribbon |
| S6 Up the gold ribbons | façade 04 (top) | storm light | climbing the ribbons to the crown | clouds moving, helicopter circling | **through glass** into the suite |
| **04 Residences** | | | | | |
| S7 The suite at sunset | brochure 24 | sunset | slow walk toward the window past the bed | curtains breathing, sun flare on the glass | **step out and up** onto the roof |
| S8 The helipad | brochure 12 | dusk | top-down drift, rotating slowly | helicopter lands, pad lights blink | **pull back** |
| S9 Finale | brochure 11 | dusk | the long pull-back, crown always in frame | cruise ship, city lights coming on, helicopter | the call to action |

All brochure images need upscaling (most are 1250–1700 px wide). Façade 04 is the largest source (1884×3340).

## 4. The signature: what makes this one unique

Three ideas, all built in three.js, all tied to Isabella itself (the gold ribbons, the Medici seal, the water) rather than generic effects.

**A. The gold thread (the one big idea).**
One gold line runs through the whole journey. It's the ribbon from the façade:
- On load, the line draws the tower's outline in gold (the line-art tower from the brochure). Then the photograph fills in through it. That's the preloader.
- In every shot, the thread lies along a real curve in the picture: the avenue in S1, the canopy in S2, the aquarium's rim in S3, the pool edge in S4, the gold strut in S5, the ribbon itself in S6.
- At each cut, the thread is what stays in place while the picture changes around it. So every cut becomes a match cut on the thread.
- At the end it draws the seal, and the seal becomes the "Reserve" button.
- Built as a real 3D tube with a gold material, light catching it as it turns. Each shot's curve is traced once by hand.

**B. The lift ride (the one big transition).**
- In S3, real brushed-gold lift doors (3D, reflective) slide shut over the aquarium.
- The level counter in the HUD runs 0 → 40 while light bands sweep across the doors.
- The doors open onto S4–S5 outside: you've risen through the building.
- It's the only time the journey "cheats" a cut on purpose, and that's why it lands.

**C. Real water everywhere there is water.**
- The aquarium gets real fish (a small swimming flock), moving caustic light on the floor, and bubbles. Kept inside a mask so they sit behind the glass.
- The pools get the current ripple, plus reflections that slide as the camera moves.
- The sky pool's infinity edge moves.

## 5. How the picture gets to film quality

1. **Upscale** every chosen image 2–4×. Locally with Real-ESRGAN or Upscayl; on fal (SeedVR2) if credits are topped up.
2. **Layers instead of one flat picture.** Cut each shot into sky / building / middle / foreground (SAM 2), and fill what sits behind each layer (LaMa). The camera can then move about twice as far, and near things pass in front of far things without smearing.
3. **Better depth.** A sharper depth model, with edges grown outward so there are no halos.
4. **Shared sky.** One drifting sky layer for the outside shots, getting warmer shot by shot. This is what carries the light story.
5. **Hero moves (optional, paid).** For S1, S4, S6 and S9, render a real camera move from the still (Wan 2.2 + Uni3C on a rented GPU, about $10–40 total) and scrub it by scroll. It's the only way to get true revealed geometry. The Mac-only option is Apple SHARP splats, but the quality is less certain.

## 6. Motion and craft

- **One continuous camera:** speed carries across cuts, with no ease to rest at the edges. Each shot has a "rest zone" under its headline.
- **Smooth scroll:** Lenis, plus spring-damped camera values.
- **Motion blur** scaled by scroll speed. **Rack focus** using depth as each shot settles.
- **Type:** lines reveal behind a mask as the camera rests, placed on a named calm area per shot, with balanced line breaks.
- **Sound** (off until tapped): city and sea, lobby water, wind rising, interior hush, rotor blades. Volume follows scroll speed.
- **Film finish:** fine animated grain and a gentle vignette. Letterbox opens on the first scroll.
- **HUD that reacts:** the compass turns, levels tick, chapter cards lift in.
- **Loading:** shot 1 first, the rest stream behind; only three shots in memory at once.
- **Phones:** tall crops per shot (most sources are tall), textures capped at 2048 px, adaptive quality, reduced motion respected.

## 7. Order of work

| Phase | What | Gets us to | Cost |
|---|---|---|---|
| **1. New shots + feel** | Swap in the 9 shots, continuous camera, rest zones, Lenis, type, film finish | ~8 | Free |
| **2. Picture** | Upscale, layers, clean plates, better depth, shared sky | ~9 | Free (local) |
| **3. Signature** | Gold thread, lift ride, aquarium fish and caustics, all cuts | ~9.5 | Free |
| **4. Sound + life + loading** | Sound bed, live touches, preloader drawn by the thread | ~9.7 | Free |
| **5. Hero moves** | Real camera moves for S1, S4, S6, S9 | 10 | ~$10–40 GPU |
| **6. Phones** | Crops, performance, a pass on a real iPhone | Ship-ready | Free |

You review each phase on localhost before the next one starts.

## 8. Decisions for you

1. **Shot list:** the 9 above. S3 uses the aquarium-with-lifts image (needed for the lift ride), not the wide lobby.
2. **Signature:** gold thread + lift ride + live aquarium. All three, or start with one?
3. **Sound:** in or out?
4. **Rented GPU for Phase 5** (about $10–40), or stay on the Mac?
5. **fal credits:** top up for better upscaling, or stay fully local?
