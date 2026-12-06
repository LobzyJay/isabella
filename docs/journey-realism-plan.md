# Journey: faster autopilot, sharper pictures, birds, a better helicopter

Plan only. Nothing changes until you approve it. The shots, cameras and transitions stay the same.

## 1. Faster autopilot
At the moment the whole journey takes **150 s** on autopilot.
- I'd change it to **75 s**, which is twice as fast. Each shot gets about 12 s.
- It still eases in and out, and touching the scroll still stops it.
- A single number controls this, so it's easy to tune: 60 s feels brisk, 90 s feels calm.

## 2. Sharper, more realistic pictures
The source images are small:
- 900–1600 px on the long side (S1 is 1254 px)
- on a 4K or retina screen they're stretched 2–3×, which is why they look soft

| Option | What it is | Cost | Result |
|---|---|---|---|
| **A. Real-ESRGAN, locally** (recommended first) | Open-source AI upscaler (BSD), runs on your Mac. 4× scale gives about 5000 px | Free | Crisp edges and windows. Detail stays faithful; nothing gets invented |
| B. Generative upscaler (Clarity / SUPIR style, via fal) | Adds realistic micro-detail: glass reflections, texture, foliage | Paid, a few cents per image | More "photo-real", but it can change details of the building, so every shot has to be checked against the original |

How it would work:
- Upscale the 6 shots with A, then rebuild the depth maps at the new size so the parallax is sharper too.
- Serve each picture at about 3000 px (WebP) so the page stays fast.
- Before you approve anything, you'd see side-by-side crops of each shot: before vs after.
- If you want even more realism after A, we try B on S1 only, as a test.

## 3. Birds
- A small flock (5–9) of dark silhouettes with flapping wings, drifting in a loose V. They'd follow a flocking algorithm, so they move like real birds rather than in straight lines.
- **Which shots:**
  - S1 approach: over the sea, far away and tiny
  - S6 sky terrace: one pair passing close
  - S7 crown: a few circling below the helipad
- Small and slow, so they add life without becoming a feature. They're drawn on the same canvas as the helicopter, so no new libraries and almost no cost.

## 4. A better helicopter
At the moment it's a flat 2D drawing.
- **Upgrade:** a real 3D helicopter model, drawn by three.js in the existing scene:
  - free, open-licensed (CC0 or CC-BY), found on Poly Haven or Sketchfab
  - spinning rotor with motion blur
  - lit warm from the sunset side, so it matches each picture
  - red and white blinking lights kept
  - it banks into the turn as it flies past
- It stays small and the paths are unchanged (S1 and S7). If no free model looks good, the fallback is a detailed sprite cut out of a real photo-style render.

## Order and checks
1. Autopilot speed (minutes)
2. Upscale test: side-by-side crops for you to approve
3. Birds and helicopter: before/after screenshots of S1 and S7

## Decisions
1. Autopilot: 75 s?
2. Upscaler: A only, or A then a B test on S1?
3. Birds on S1, S6 and S7?
