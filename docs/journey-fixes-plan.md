# Journey fixes plan (round after The Orbit)

Plan only. Nothing changes until approved. Untouched: S1 approach, S5 room (approved as perfect), S4, S6, S7.

## 1. Shot 2 → 3: one image instead of two

The two podium pictures are too alike for a clean cut; that's why every transition between them feels off.
- **Keep the pool deck (`facade-10`) as the only Arrival shot. Remove the dusk podium (`facade-09`) and The Orbit code.**
- The pool deck already shows arrival (the canopy, the entrance, the street) and the pool in one frame.
- The cut from S1 back to the normal depth dissolve, which you had no problem with.

## 2. Pool deck camera: stop in the middle

- Today it climbs all the way to the gazebo at the top.
- New move: start low on the entrance canopy, rise slowly, and **end around the middle of the deck with the top cut off**: the pool and palms fill the frame, the gazebo is never fully shown. Pan y ends near +0.2 instead of +1.
- Same easing as the room shot (the one you like).

## 3. The outro (rotating model): fill the sides

The video is portrait (9:16); the screen is wide. Two ways to fill it:

| Option | What you see | Problem |
|---|---|---|
| A. Scale to fill the width | Model huge, top and base cut off | Loses the building, the thing we're selling |
| **B. The room continues (recommended)** | Model full height in the centre. The sides are the same warm wall, so the room simply carries on to the screen edges | None visible: the wall in the video is plain, so it extends cleanly |

**How B works:** a second copy of the video sits behind, scaled to cover the full screen and heavily blurred. Only its plain wall colour shows at the sides. The sharp video sits on top with soft edges that melt into it. Both are scrubbed together. No dark vignette, no bars.

**Verdict:** I'm confident B fixes the sides, so the outro stays in the journey. If it still doesn't feel right after you see it, it comes out and goes to the experiment track below.

## 4. Experiment track: the model as real 3D (separate from the journey)

Free and open-source tools only. Inputs I'd prepare from the model video:

| Kit | What I export | Tools to drop it into |
|---|---|---|
| **Turntable frames** | ~60 frames across the clean rotation, background removed (rembg/BiRefNet, open source) | **Brush** (Gaussian splats, runs on Mac, Apache-2.0) or **Nerfstudio Splatfacto** (Apache-2.0), using COLMAP (BSD) for camera poses → a real 3D model you can orbit in three.js |
| **Hero stills** | 4 clean views (front, ¾ left, ¾ right, top), background removed, 2048 px | **TRELLIS** (Microsoft, MIT): image → 3D mesh. **Hunyuan3D-2** (open weights): image → textured mesh |
| **Reference sheet** | One page: the 4 views + crown, ribbons, podium close-ups | For any image-to-3D or video tool you want to try |

Output folder: `experiments/model-3d/` (frames, stills, sheet, a short README of which tool takes which).

## Order

1. Fix 1 + 2 (shots) → filmstrip check → you test.
2. Fix 3 (outro sides) → screenshot at 16:10 and 16:9 → you test.
3. Experiment kit (export only, no journey changes).

## Decision

Approve 1–4 as written?
