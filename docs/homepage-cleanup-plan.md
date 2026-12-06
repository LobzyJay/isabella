# Homepage cleanup: strip the AI slop, make it on brand

Plan only. Nothing changes until approved. Page: `public/index.html` (the one-pager exported from the design), about 23,000 px tall, 15 sections.

**On brand means:** the Medici/Sujimoto world the brand already owns (the gold wax seal, the parchment map, the bust relief, dark umber, cream, gold, Marcellus), the real renders, and calm, specific copy. Not template moves.

## What reads as AI slop now (worst first)

| # | Pattern | Where | Fix |
|---|---|---|---|
| 1 | **One gold blackletter word in every headline** ("One *Address*", "to *Lagos*", "a *Story*", "she *Stands*", "*Moving*", "*Questions*"…) | All 10 section headings | The single biggest tell. Remove the blackletter accent everywhere; headings in Marcellus only, one colour. Keep blackletter only where it's earned: the "To the First Fifty" letter. |
| 2 | **Random capitals** ("Africa's Tallest", "has a Story", "she Stands", "already Moving") | Headings | Sentence case throughout. |
| 3 | **The hero tower doesn't match the building.** The 3D hero is a plain striped tower with no gold ribbons, while every render shows the ribbons | Hero + "Fifty-five storeys" | Use the render-based 2.5D approach shot (the shot you love) as the hero instead. |
| 4 | **A tracked-caps label above every heading** ("THE BUILDING", "THE COLLECTION", "BEFORE YOU ASK"…) | Every section | Keep it on 3 sections at most, where it adds information (e.g. "Floor 7 · Hotel lobby"); drop the rest. |
| 5 | **Filler stat tiles** ("1 Developer", "Few units available") and dashboard-style KPI cards (25% / 50 / 300%) | Building, Invitation | Keep only real, specific numbers (55 storeys, 2030 completion, from US$150,000). "300% ROI" is a claim that needs the legal small print; flag it for the client rather than headline it. |
| 6 | **Stock lines** ("Ready to rewrite history again?", "Every room has a story", "Built through difficult times", "Before you ask", "The ground is already moving") | Section headings | Rewrite plainly, about the building: e.g. "Fifty suites, owned first by fifty people." / "What's inside." / "Questions". |
| 7 | **The story is told twice**: Isabella de' Medici's history in "From Florence to Lagos" and again in the letter | Heritage + letter | Keep the letter (it has a real voice and the founder's signature); cut the history paragraph down to two lines. |
| 8 | **Empty theatre sections**: a full screen with just the seal, a scrolling marquee ("BY SUJIMOTO · ISABELLA DE' MEDICI · …"), 50 identical seal dots | House of Sujimoto, Fifty seals | The seal appears once, at the reservation. Marquee and the dot grid go. |
| 9 | **AI-looking construction photo** (hard hats around a plan) | "The ground is moving" | Replace with a real still from the site film, or cut the section. |
| 10 | **Broken template code**: 25 console errors from SVG lines with unfilled `{{hb.l0.pts}}` placeholders | Hero floor diagram | Fix or remove the broken lines. |

## What stays (it's on brand and works)

The parchment map, the bust relief, the wax-seal envelope, the residence cards with real prices, the floor-plate reservation picker, the founder's letter, the FAQ, and the colour palette.

## Order

1. Fix #10 (broken code) and #1–2 (headline type and case): fast, biggest visible change.
2. #4–#8 (labels, stats, copy, duplicates, empty sections).
3. #3 and #9 (hero and photo swap), which need your pick of image.

Each step: screenshots of every changed section before and after, then you test.

## Decisions for you

1. Approve the list?
2. Hero: use the 2.5D approach shot from the journey? (recommended)
3. "300% ROI": keep it, soften it to "projected" with small print, or remove it?
