# Low-poly helicopter, flying behind the tower

Plan only. Nothing changes until approved.

## Model
A free, low-poly helicopter (CC0 or CC-BY), from Poly Haven, Kenney, or Sketchfab — a simple blocky shape (a few hundred triangles), not realistic detail. That keeps it fast and matches "low poly" rather than trying to look like a real photo.

## Behind the tower
Right now the helicopter is drawn on a flat canvas on top of everything, so it always looks like it's in front. To have it duck behind the building as it passes:
- The helicopter becomes a real 3D object in the same three.js scene as the tower, not a 2D overlay.
- Its path is placed so it crosses *behind* the tower's depth, and three.js's normal depth test hides it there automatically — no special trick needed once it's a real object in the scene instead of a flat picture on top.
- It reappears as it clears the silhouette on the other side.

## Performance (so this doesn't add new lag)
- The model is tiny (a few hundred triangles, one small texture or just flat colors) — negligible GPU cost next to the tower images.
- Loaded once, reused for every shot.
- Keeps the same flight paths already tuned for S1 and S7.

## What stays
Rotor spin, blinking lights, the banked turn — same as now, just a real model instead of a flat drawing.

## Decision
Go ahead and find a suitable free low-poly model?
