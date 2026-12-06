import { defineConfig, type Plugin } from 'vite'
import fs from 'node:fs'
import path from 'node:path'

// "/" is the one-pager exactly as exported from the design (public/index.html),
// served as a static file so Vite never rewrites it. The 3D hero
// (src/hero3d/mount.ts) is loaded by that page as a module.
const onePagerAtRoot: Plugin = {
  name: 'one-pager-at-root',
  configureServer(server) {
    server.middlewares.use((req, _res, next) => {
      if (req.url === '/' || req.url?.startsWith('/?')) req.url = '/index.html' + (req.url.slice(1) || '')
      next()
    })
  },
}

// Production: the pages in public/ are copied as they are, so the 3D hero (TypeScript, compiled by the
// dev server on the fly) is bundled into hero3d.js and the pages' script tag is pointed at it.
const HERO_SRC = '/src/hero3d/mount.ts'
const heroForBuild: Plugin = {
  name: 'hero3d-for-build',
  apply: 'build',
  writeBundle(opts) {
    const out = opts.dir || 'dist'
    for (const page of ['index.html', 'mobile.html']) {
      const f = path.join(out, page)
      if (!fs.existsSync(f)) continue
      const html = fs.readFileSync(f, 'utf8')
      if (!html.includes(HERO_SRC)) throw new Error(`${page}: 3D hero script tag not found`)
      fs.writeFileSync(f, html.split(HERO_SRC).join('./hero3d.js'))
    }
  },
}

export default defineConfig({
  plugins: [onePagerAtRoot, heroForBuild],
  appType: 'mpa',
  // relative URLs: the built site works at a domain root or under a subpath (GitHub Pages)
  base: './',
  build: {
    assetsDir: 'build',
    rollupOptions: {
      input: { hero3d: 'src/hero3d/mount.ts', journey: 'journey.html', journey25d: 'journey-25d.html', newHero: 'new-hero.html' },
      // the hero keeps a fixed name (the design pages point at it); the journey page gets hashed files
      output: { entryFileNames: (c) => (c.name === 'hero3d' ? 'hero3d.js' : 'build/[name]-[hash].js') },
    },
  },
  server: { port: 5183, strictPort: true },
})
