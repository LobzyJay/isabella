# The journey: art direction and 2.5D plan

Plan only. Nothing here is built yet. It replaces the "every render in a row" prototype at `journey.html`.

Storyboard of the chosen frames (16:9 crops): [journey-storyboard.jpg](journey-storyboard.jpg)

---

## 1. The idea in one line

**One evening at Isabella: arrive at sunset, rise through the building, end at the top as the lights come on.** Nine shots, not fourteen. The full tower is shown **twice**: once to arrive, once to leave. Everything in between is closer: the entrance, the pool, the façade, a home, the sky terrace, the crown.

## 2. The rules (the art direction)

| Rule | What it means on screen |
|---|---|
| **The tower is the reward, not the wallpaper** | Full-tower frames only at the start (S1) and the end (S9). The middle is details and spaces. |
| **One light** | Sun on the horizon over the Atlantic, warm interiors on. Shots that are daytime or overcast get relit to that before use (S2, S4). |
| **One direction per chapter** | 01 descends and pushes in. 02 glides forward at street level. 03 rises. 04 pushes in, rises to the crown, pulls back. The camera never reverses. |
| **Curves carry the cut** | Isabella is all curves: balcony bands, the pool edge, the curved window, the ribbons. Each cut lines up one curve with the next, so the eye keeps moving. |
| **Calm where the words go** | Headlines sit lower centre. Each crop leaves that area quiet (sky, water, floor). |
| **Small, slow moves** | The 2.5D camera moves little (see 4.3). Big moves break the illusion. |
| **No glow** | The client rejected bloom. Lights read as warm, not as haze. |
| **Gold, cream, deep blue** | One grade across every shot: warm highlights, cream whites, deep blue shadows. |

## 3. The shot list

Pill stays: **01 Approach · 02 Arrival · 03 Façade · 04 Residences.** 

| Shot | Pill | Beat (label) | Picture | Fix before use | Camera move in 3D | Live touches | Cut out | Scroll |
|---|---|---|---|---|---|---|---|---|
| **S1** | 01 | The approach | `facade-02` sunset aerial, city and sea | Upscale | Descend and push toward the tower, sea parallaxes behind the city | Clouds drift, cruise ship slides, sun shimmer on sea | Push into the tower base → S2 | 240vh |
| **S2** | 02 | The arrival | `facade-12` entrance, medallion screens, canopy | **Relight to sunset**, upscale | Low glide forward under the canopy | Car lights pass, palms sway, warm interior glow | Canopy curve → match cut to the pool edge | 160vh |
| **S3** | 03 | The pool deck | `facade-10` podium pool, palms | Upscale | Crane up over the deck, slow orbit ~5° | **Water shader** on the pool, palm sway | Camera rises out of frame → S4 continues the rise | 150vh |
| **S4** | 03 | The façade | `facade-07` ribbons close-up | **Relight to sunset** (sky + warm windows), upscale | Rise up the bands (vertical crane), ribbons parallax over the glass | Windows light up one by one as you rise; level counter climbs | Settle on one lit window → light flash → S5 | 190vh |
| **S5** | 04 | The residences | `fc3f…` bedroom, curved window, the Isabella relief on the wall | Upscale | Slow push across the bed toward the window | Curtain sway, city lights twinkle outside | Window curve → match cut to the terrace columns | 200vh |
| **S6** | 04 | The sky terrace | `facade-08` sky pool lounge at sunset | Upscale; people kept as their own layer | Glide along the pool to the edge | **Water shader**, sun glint, ship on the horizon | Tilt up the columns/ribbons → S7 | 170vh |
| **S7** | 04 | The crown | `facade-06` crown, helipad, roof terrace | Upscale | Crane up and over the crown | **Helicopter** crosses, roof lights, faint dusk | Pull back and up → S9 | 170vh |
| **S9** | 04 | (finale) | `facade-00` full tower at dusk, ship on the sea | Upscale | Slow pull-out, ending still | Ship drift, clouds; **Reserve a unit** fades in | End | 200vh |

(S8 was the top-down helipad aerial; cut, the crown shot already says it. Numbering kept so the shots stay easy to name.)

**Cut from the 14 renders, and why:** `facade-01`, `03`, `04` (more full-tower shots: S1 and S9 cover it), `05` (top-down helipad, same beat as S7), `09`, `11` (same pool as S3), `13` (same podium as S2). From the brochure: the dark living room (`da85…`, cold, doesn't match), the bathroom, the old-design sunset deck (`e8e8…`). They stay available for the amenities and residences sections lower on the page.

## 4. Turning the pictures into 3D (2.5D in three.js)

Each picture becomes a small 3D set: a few layers at real depths, a real camera, and a few things that move. Done well it reads as filmed, not as a slideshow.

### 4.1 Preparing each picture (one-off, per shot)

| Step | Tool (all on fal, connected here) | Output |
|---|---|---|
| 1. Relight where needed (S2, S4) | An image-edit model: "same image, sunset, sun on the horizon, warm interior lights on". Architecture must not change: compare side by side | Relit master |
| 2. Upscale to 3840 px long edge | `fal-ai/seedvr/upscale/image` or `topaz/upscale/image/precision` | Sharp master |
| 3. Depth map | `fal-ai/image-preprocessors/depth-anything/v2`, or `fal-ai/imageutils/marigold-depth` for sharper building edges | 16-bit depth PNG |
| 4. Cut into layers | `fal-ai/sam-3/image` with text prompts: "sky", "tower", "palm trees", "pool water", "people", "foreground" | Masks |
| 5. Clean plates | Image edit / inpaint: fill what sits behind each foreground layer | So moving layers never show a hole |
| 6. Pack | WebP layers (RGBA) at 2560 desktop / 1440 phone, depth at half size | ~1.5–2.5 MB per shot |

### 4.2 The set in three.js

- **Sky:** one shared sky for the whole journey (gradient, sun on the horizon, a drifting cloud layer taken from S1). The same sky behind every exterior shot ties them together.
- **Layers:** background, middle, foreground as meshes. Buildings use a finely divided plane pushed out by the depth map (real relief). Palms, people and railings are flat cut-outs placed at their depth.
- **Camera:** a real perspective camera, moved by scroll.
- **Live touches:**
  - water shader on pools, masked: ripples and glints
  - palm sway on the palm layer
  - windows lighting up in S4
  - helicopter and ship as small animated layers
  - a few floating dust specks, like the reference site
- **One grade pass:** a colour lookup over everything, so the relit and original shots match. No bloom.

### 4.3 How far the camera can move

Beyond these limits the layers start to show their edges:

- **Dolly** (forward/back): up to about 15% of the distance to the subject.
- **Orbit:** up to about ±6°.
- **Crane/pan:** free along the picture, as long as it stays inside the image.

Tall renders are perfect for rising shots (S4, S7).

### 4.4 Cuts between shots

| Kind | Used for |
|---|---|
| **Push-through** | Camera flies into a layer and the next shot grows out of it (S1 → S2) |
| **Match cut on a curve** | S2 → S3, S5 → S6 |
| **Continued rise** | The vertical move carries straight into the next picture (S3 → S4, S6 → S7) |
| **Light flash through glass** | Only once: entering the home (S4 → S5) |

## 5. Phone

Most renders are tall, so phones get the better crop. Every shot gets its own portrait framing and focal point in the shot file, plus lighter layers (1440 px).

Phones also get fewer live touches: the water stays, the dust goes. Very weak devices get each shot as a short pre-rendered clip of the same 3D set.

## 6. When the new 3D tower lands

S1, S4 and S9 can switch to the live model, using the same camera direction and the same sky. Interiors stay 2.5D. The shot file decides this per shot, so nothing else changes.

## 7. Order of work

1. **You approve this curation and the rules** (or change shots).
2. **Test two shots end to end:** S3 (pool, water shader) and S7 (crown, helicopter), plus the cut between them. Prep, layers, three.js set. You judge the feel.
3. **Prep the other seven** (relight S2/S4, upscale all, depth, layers).
4. **Cuts and live touches.**
5. **One grade, phone framings, reduced motion** (stills with crossfades).
6. **Fold into the homepage** once the other session's hero work has landed.

Rough cost on fal: under $10 for all prep, including retries.

## 8. Decisions for you

1. **Nine shots as listed?** Swap any you'd rather see.
2. **Relighting S2 and S4** (daytime/overcast to sunset): OK, or keep them as they are?
3. **People in S6:** keep the couple (they're on their own layer, so they hold still in depth), or remove them?
4. **A second home shot** (living room): there isn't one that matches the bedroom's warmth. Generate one in the same style, or keep S5 alone?
