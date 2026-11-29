# Isabella by Sujimoto

The one-pager for Isabella de' Medici, with the 3D tower in the hero.

## Run it

```bash
npm install
npm run dev
```

Open http://localhost:5183. Phones (and narrow windows) are sent to the phone layout automatically.

## Build it

```bash
npm run build
```

The finished site is in `dist/`: plain static files that work at a domain root or under a subpath (e.g. GitHub Pages). Upload the whole folder.

Opening `public/index.html` straight from disk or from GitHub won't show the 3D: the tower is compiled from `src/hero3d/` by the dev server or the build.

## Where things are

- `public/index.html`, `public/mobile.html`: the design export (desktop and phone), served as is
- `public/site.js`, `site.css`, `mobile.js`, `ready.js`, `fit.js`: behaviour and fixes on top of the design
- `src/hero3d/mount.ts`: the 3D hero (three.js); look settings at the top in `HERO3D`
- `public/models/`: the tower (`isabella_v3.glb`) and its baked lightmaps
