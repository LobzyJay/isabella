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
- `src/hero3d/mount.ts`: the 3D hero (three.js); framing settings at the top in `HERO3D`
- `src/hero3d/tower.ts`: loads the one tower model for the hero and the journey (placement, light rig, exposure)
- `src/hero3d/materials.ts`: the material library, swapped onto the model by Blender material name
- `public/assets/3d/web/`: the tower (`tower_desktop.glb`, `tower_mobile.glb`: Draco, instanced roof garden, baked AO), made by `blender/export_web.py`
- `public/assets/3d/`: HDRI, textures and props the materials use
