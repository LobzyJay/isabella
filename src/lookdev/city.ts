// Look-dev only: a cheap lit city around the tower for the f7 / f2 views (f7: dense warm-lit blocks,
// palm-lined avenues, streetlight dots, warm ground glow). Everything is procedural except the
// CC0 Quaternius palm (25 KB), so it adds ~25 KB to the download.
import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js'

const BLOCK = 120          // street grid pitch, m
const ROAD = 22            // road width, m
const EXTENT = 1300        // half size of the city square, m
const CLEAR = 150          // keep the tower site free within this radius, m
const PALM_R = 480         // palms only near the tower (3.2k tris each; far ones would need a LOD)

function rand(seed: number) { return () => ((seed = (seed * 16807) % 2147483647) / 2147483647) }

/** Window grid for block facades: dark glass with ~35 % warm windows, some dim. */
function windowTexture() {
  const c = document.createElement('canvas'); c.width = 128; c.height = 256
  const g = c.getContext('2d')!, r = rand(7)
  g.fillStyle = '#000'; g.fillRect(0, 0, 128, 256)
  for (let y = 4; y < 256; y += 8) for (let x = 3; x < 128; x += 8) {
    const v = r()
    if (v < 0.65) continue
    const k = v > 0.9 ? 1 : 0.35 + r() * 0.3
    g.fillStyle = `rgba(255, ${150 + Math.round(r() * 70)}, ${70 + Math.round(r() * 60)}, ${k})`
    g.fillRect(x, y, 5, 5)
  }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace
  t.wrapS = t.wrapT = THREE.RepeatWrapping
  return t
}

/** Ground: dark lots, asphalt roads, warm streetlight dots and a soft warm glow along the kerbs. */
function groundTextures() {
  const N = 2048, px = N / (2 * EXTENT)
  const col = document.createElement('canvas'); col.width = col.height = N
  const em = document.createElement('canvas'); em.width = em.height = N
  const a = col.getContext('2d')!, e = em.getContext('2d')!
  a.fillStyle = '#141a10'; a.fillRect(0, 0, N, N)            // landscaped lots
  e.fillStyle = '#000'; e.fillRect(0, 0, N, N)
  for (let k = -EXTENT; k <= EXTENT; k += BLOCK) {
    const p = (k + EXTENT) * px, w = ROAD * px
    a.fillStyle = '#121316'; a.fillRect(p - w / 2, 0, w, N); a.fillRect(0, p - w / 2, N, w)
    e.fillStyle = 'rgba(255,150,70,0.10)'                      // kerb glow
    e.fillRect(p - w / 2 - 3, 0, w + 6, N); e.fillRect(0, p - w / 2 - 3, N, w + 6)
    e.fillStyle = '#ffc070'                                    // streetlight dots, both kerbs
    for (let s = 0; s < N; s += 18 * px) for (const o of [-w / 2, w / 2]) {
      e.fillRect(p + o - 0.6, s, 1.2, 1.2); e.fillRect(s, p + o - 0.6, 1.2, 1.2)
    }
  }
  const t1 = new THREE.CanvasTexture(col), t2 = new THREE.CanvasTexture(em)
  for (const t of [t1, t2]) { t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8 }
  return { map: t1, emissiveMap: t2 }
}

export function buildCity(scene: THREE.Scene) {
  const group = new THREE.Group(); group.name = 'lookdev_city'; scene.add(group)
  const r = rand(42)

  const gt = groundTextures()
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(EXTENT * 2, EXTENT * 2),
    new THREE.MeshStandardMaterial({ map: gt.map, emissiveMap: gt.emissiveMap, emissive: '#ffffff', emissiveIntensity: 1.6, roughness: 0.9 }))
  ground.rotation.x = -Math.PI / 2; ground.position.y = -0.05; group.add(ground)

  // blocks: 1-3 slabs per lot, 15-110 m tall, warm-lit windows
  const wt = windowTexture()
  const blockMat = new THREE.MeshStandardMaterial({ color: '#6e665a', roughness: 0.85, emissiveMap: wt, emissive: '#ffffff', emissiveIntensity: 1.1 })
  const lots: THREE.Matrix4[] = []
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), p = new THREE.Vector3()
  for (let x = -EXTENT + BLOCK / 2; x < EXTENT; x += BLOCK) for (let z = -EXTENT + BLOCK / 2; z < EXTENT; z += BLOCK) {
    if (Math.hypot(x, z) < CLEAR + BLOCK / 2) continue
    const n = 1 + Math.floor(r() * 3)
    for (let i = 0; i < n; i++) {
      const w = 22 + r() * 30, d = 18 + r() * 26, h = 15 + Math.pow(r(), 2) * 95
      p.set(x + (r() - 0.5) * (BLOCK - ROAD - w), h / 2, z + (r() - 0.5) * (BLOCK - ROAD - d))
      lots.push(m.compose(p, q.setFromAxisAngle(THREE.Object3D.DEFAULT_UP, r() < 0.5 ? 0 : Math.PI / 2), s.set(w, h, d)).clone())
    }
  }
  const boxGeo = new THREE.BoxGeometry(1, 1, 1)
  const blocks = new THREE.InstancedMesh(boxGeo, blockMat, lots.length)
  lots.forEach((mm, i) => blocks.setMatrixAt(i, mm))
  group.add(blocks)

  // palms along the avenues near the tower, both kerbs, every 30 m
  const loader = new GLTFLoader(); loader.setMeshoptDecoder(MeshoptDecoder)
  loader.load('/assets/3d/models/palm_quaternius/palm.glb', g => {
    let src: THREE.Mesh | undefined
    g.scene.traverse(o => { if ((o as THREE.Mesh).isMesh && !src) src = o as THREE.Mesh })
    if (!src) return
    const geo = src.geometry.clone(); geo.computeBoundingBox()
    const h = geo.boundingBox!.max.y - geo.boundingBox!.min.y
    const mat = (src.material as THREE.MeshStandardMaterial).clone()
    mat.emissive = new THREE.Color('#ffb060'); mat.emissiveIntensity = 0.12   // uplights (f7)
    const spots: THREE.Matrix4[] = []
    for (let k = -EXTENT + BLOCK; k < EXTENT; k += BLOCK) for (let t = -PALM_R; t < PALM_R; t += 30) for (const o of [-ROAD / 2 - 3, ROAD / 2 + 3]) {
      for (const [x, z] of [[k + o, t], [t, k + o]]) {
        const dd = Math.hypot(x, z); if (dd < CLEAR || dd > PALM_R) continue
        const sc = (10 + r() * 5) / h
        spots.push(m.compose(p.set(x, 0, z), q.setFromAxisAngle(THREE.Object3D.DEFAULT_UP, r() * 6.28), s.set(sc, sc, sc)).clone())
      }
    }
    const palms = new THREE.InstancedMesh(geo, mat, spots.length)
    spots.forEach((mm, i) => palms.setMatrixAt(i, mm))
    group.add(palms)
    ;(window as any).__cityStats = { blocks: lots.length, palms: spots.length, palmTris: (geo.index ? geo.index.count : geo.attributes.position.count) / 3 }
  })
  return group
}
