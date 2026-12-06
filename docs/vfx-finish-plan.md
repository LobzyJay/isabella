# Finishing VFX pass: plan

Plan only. Nothing changes until approved. Shots, cameras and timing stay exactly as they are; this is a look pass on top.

All effects run in the existing shader (one pass, no extra libraries). Each one is a single number, so I can turn it up or down per your notes. A `?vfx=0` switch shows the page without the pass, for side-by-side comparison.

| # | Effect | What it does | Strength |
|---|---|---|---|
| 1 | **Progressive blur, top** | The picture softens gradually toward the top edge, behind the logo and the "Aerial / The approach" label. Sharp in the middle, about 6 px soft at the very top. | Band ≈ top 16% of the screen |
| 2 | **Progressive blur, bottom** | The same toward the bottom, behind the headline and the pill, so the text sits on a calm area without a dark gradient. | Band ≈ bottom 24% |
| 3 | **Highlight glow** | The gold lights, windows and sunset get a soft glow, like a real lens. No glow on midtones, so it doesn't go hazy. | Subtle |
| 4 | **Edge colour fringe** | A very slight red/blue split at the screen corners only: the lens feel of a real camera. Zero in the centre. | ≤ 1 px at corners |
| 5 | **Film grain** | Fine moving grain, so the upscaled pictures read as film rather than soft digital. | 2–3%, lighter than the Phase 1 grain you saw |
| 6 | **Shade layer** | The current dark gradients at the top and bottom get lighter, because the progressive blur now does that job. | Lighter |

Checks before you see it: screenshots of three shots (approach, pool deck, room) with and without the pass, at desktop and phone sizes.

Your room shot gets the same pass. If you'd rather it stays exactly as it is, I'll leave it out.

## Decision

Build 1–6 as written?
