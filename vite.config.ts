import { defineConfig, type Plugin } from 'vite'
import fs from 'node:fs'
import path from 'node:path'

// "/" is the one-pager exactly as exported from the design (public/index.html),
// served as a static file so Vite never rewrites it. The 3D hero
// (src/hero3d/mount.ts) is loaded by that page as a module.
// "/v2/" serves the same pages with the original picture hero instead of the 3D.
const onePagerAtRoot: Plugin = {
  name: 'one-pager-at-root',
  configureServer(server) {
    server.middlewares.use((req, _res, next) => {
      // /v2 is the same site with the original picture hero (no 3D): same files, path kept for the page to read
      if (req.url === '/v2' || req.url?.startsWith('/v2/') || req.url?.startsWith('/v2?')) req.url = '/' + req.url.slice(3).replace(/^\//, '')
      if (req.url === '/' || req.url?.startsWith('/?')) req.url = '/index.html' + (req.url.slice(1) || '')
      next()
    })
  },
}

const picture = process.env.VITE_HERO === 'picture'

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
      input: { hero3d: 'src/hero3d/mount.ts' },
      output: { entryFileNames: 'hero3d.js' },
    },
  },
  // 5183: the site with the 3D hero. 5184: Version 4, the design's picture hero.
  server: { port: picture ? 5184 : 5183, strictPort: true },
  cacheDir: picture ? 'node_modules/.vite-v4' : 'node_modules/.vite',
})
