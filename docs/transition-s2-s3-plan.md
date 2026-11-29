# Transition plan: S2 Arrival → S3 Pool deck

Plan only: nothing gets built until you approve it.

## What the two pictures give us

| | S2 Arrival (`facade-09`, 1500×750) | S3 Pool deck (`facade-10`, 1536×1024) |
|---|---|---|
| Angle | high, from the left, wide | lower, front-on, closer |
| Pool centre (picture uv, from top-left) | ≈ 0.71, 0.33 | ≈ 0.46, 0.31 |
| Gazebo (picture uv) | ≈ 0.78, 0.09 | ≈ 0.57, 0.09 |
| Pool width / picture width | ≈ 0.31 | ≈ 0.46 |

Same building, same S-shaped pool, same gazebo, seen from two places. The transition is **one camera orbiting around the pool**, from the S2 viewpoint to the S3 viewpoint.

## The idea: "The Orbit"

1. **S2: come down to the pool.** The camera starts wide over the street. As you scroll it drifts right and pushes in, and the pool slides to the centre of the screen.
2. **The lock.** At the seam, the pool sits at **exactly the same screen position and size in both pictures**. That's the anchor, and everything turns around it.
3. **The orbit.** The S2 picture keeps swinging right; S3 arrives already swinging the same way. Near things (railings, palms) move faster than far things (the tower behind). That difference is what makes it read as a camera turning, not a fade.
4. **The blend follows the pool.** The water changes over first, then the ring of building around it, then the edges. The eye never loses the pool.
5. **S3 settles** into its own move: rising up the deck toward the gazebo.

## Getting the sync right (the part that makes or breaks it)

- **Measure, don't guess.** I mark the pool centre and the gazebo in both pictures. Two points per picture give position, scale and angle.
- **Solve the camera at the seam.** Work out the pan and zoom that put the pool at the same screen point and size in both shots. S2's last camera key and S3's first are calculated, not tuned by eye.
- **One direction of travel.** Both shots move the same way (right and in) through the seam, at the same speed. No reversals and no stop.
- **The blend is a mask, not a fade:** a soft circle that starts at the pool and grows outward, following the depth map.
- **Timing:** the seam takes about 1.2 screen-heights of scroll. That's long enough to feel the orbit, short enough not to drag. It's tied to scroll, so you control the speed.

## Interactive layer (optional, small)

- **The cursor steers the camera slightly** (or the tilt on a phone), a few percent in each direction, spring-smoothed. The picture feels alive under your hand even when you're not scrolling. This only works because the shots have depth.
- It's applied everywhere, but it's strongest in the rest moments where the headline is up.

## How I check it before you see it

1. Render **a filmstrip of 12 frames across the seam** and look at it: does the pool stay locked, does anything jump?
2. **An overlay test at the exact seam frame:** both pictures at 50%. The pools must sit on top of each other.
3. Only then do I hand you the localhost link.

## Same method for every big change from now on

For each new cut or visual style: (1) a written plan like this one, (2) a filmstrip of the frames, (3) your go-ahead, (4) build, (5) the filmstrip check again, (6) you test. No changes to other shots unless the plan says so.

## Decision for you

1. Build **The Orbit** for S2 → S3?
2. Add the **cursor-steered camera**, or leave it out for now?
