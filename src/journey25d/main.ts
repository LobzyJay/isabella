/**
 * The 2.5D journey: eight art-directed shots (docs/journey-art-direction.md), each a render + depth map,
 * scrubbed by page scroll inside the four-chapter pill. Shots overlap: the outgoing one keeps moving while
 * the next dissolves in by depth (far city first, near building last).
 */
import '../journey/journey.css'
import './test.css'
import * as THREE from 'three'
import { createShot, type ShotDef } from './parallax'

const clamp = (v: number, a = 0, b = 1) => Math.max(a, Math.min(b, v))
const ease = (t: number) => t * t * (3 - 2 * t)
const easeIO = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2)

type Heli = { from: [number, number]; to: [number, number]; size: number; window: [number, number] }
type Beat = {
  id: string; chapter: number; kicker: string; label: string; headline: string; sub?: string
  level: [number, number] | null; note: string; vh: number; heading: number; def: ShotDef; heli?: Heli; cta?: boolean
  /** shown as the scroll-scrubbed outro video instead of a 2.5D picture */
  video?: boolean
}

const CHAPTERS = ['Approach', 'Arrival', 'Façade', 'Residences']
const J = './journey/'
const shot = (name: string, o: Omit<ShotDef, 'image' | 'depth'>): ShotDef => ({ image: J + name + '.jpg', depth: J + name + '-depth.png', ...o })

/* Camera keys: shift = parallax (how far the eye moves), pan = where in the picture (−1..1, y +1 = top),
   zoom, dolly = push (near grows faster than far). Keep shift ≤ 0.04 and dolly ≤ 0.3. */
const BEATS: Beat[] = [
  {
    id: 'S1', chapter: 0, kicker: 'Aerial', label: 'The approach', headline: 'Where Lagos meets the Atlantic.', sub: 'A Sujimoto landmark · Lagos',
    level: null, note: 'Descending', vh: 300, heading: 20,
    def: shot('facade-02', { height: 0.2, focus: 0.35, grade: 0.25, keys: [
      { t: 0, cam: { shift: [-0.03, 0.02], pan: [0.1, 0.5], zoom: 1.02, dolly: 0 } },
      { t: 1, cam: { shift: [0.02, -0.01], pan: [-0.15, -0.1], zoom: 1.28, dolly: 0.24 } },
    ] }),
    heli: { from: [1.05, 0.22], to: [0.62, 0.3], size: 7, window: [0.15, 0.95] },
  },
  {
    id: 'S2', chapter: 1, kicker: 'Ground', label: 'The arrival', headline: 'Arrive to the city lights below.', sub: 'The entrance',
    level: [0, 0], note: 'Street', vh: 280, heading: 5,
    def: shot('facade-09', { height: 0.22, focus: 0.61, water: 0.8, grade: 0.25, keys: [
      { t: 0, cam: { shift: [0.03, 0.015], pan: [0.2, 0.8], zoom: 1.08, dolly: 0 } },
      { t: 1, cam: { shift: [-0.02, -0.01], pan: [-0.2, -0.6], zoom: 1.3, dolly: 0.24 } },
    ] }),
  },
  {
    id: 'S3', chapter: 2, kicker: 'Podium', label: 'The pool deck', headline: 'Water, palms, and the city going gold.', sub: 'The podium roof',
    level: [0, 7], note: 'Podium roof', vh: 280, heading: 300,
    def: shot('facade-10', { height: 0.22, focus: 0.57, water: 1, grade: 0.3, keys: [
      { t: 0, cam: { shift: [-0.035, -0.02], pan: [-0.3, -0.7], zoom: 1.12, dolly: 0 } },
      { t: 0.6, cam: { shift: [0.01, 0], pan: [0.05, 0.1], zoom: 1.2, dolly: 0.18 } },
      { t: 1, cam: { shift: [0.035, 0.025], pan: [0.25, 0.9], zoom: 1.26, dolly: 0.26 } },
    ] }),
  },
  {
    id: 'S4', chapter: 2, kicker: 'Aerial', label: 'The façade', headline: 'Fifty-five storeys, above the noise.', sub: 'The architecture',
    level: [7, 38], note: 'Rising', vh: 320, heading: 340,
    def: shot('facade-07', { height: 0.24, focus: 0.6, grade: 0.3, warm: 0.6, keys: [
      { t: 0, cam: { shift: [0.02, -0.03], pan: [0, -1], zoom: 1.04, dolly: 0.05 } },
      { t: 1, cam: { shift: [-0.02, 0.03], pan: [0, 0.75], zoom: 1.12, dolly: 0.2 } },
    ] }),
  },
  {
    id: 'S5', chapter: 3, kicker: 'Inside', label: 'The residences', headline: 'A key for every ambition.', sub: 'Your bedroom, the bay below',
    level: [38, 38], note: 'Residence', vh: 300, heading: 200,
    def: shot('s5-bedroom', { height: 0.18, focus: 0.45, grade: 0.25, keys: [
      { t: 0, cam: { shift: [-0.03, 0.01], pan: [-0.4, -0.2], zoom: 1.06, dolly: 0 } },
      { t: 1, cam: { shift: [0.02, 0], pan: [0.45, 0.05], zoom: 1.24, dolly: 0.22 } },
    ] }),
  },
  {
    id: 'S6', chapter: 3, kicker: 'Level 40', label: 'The sky terrace', headline: 'The sky residences.', sub: 'Sky pool and sky bar',
    level: [40, 40], note: 'Sky terrace', vh: 290, heading: 250,
    def: shot('facade-08', { height: 0.2, focus: 0.5, water: 1, grade: 0.25, keys: [
      { t: 0, cam: { shift: [-0.03, -0.01], pan: [-0.35, -0.3], zoom: 1.06, dolly: 0 } },
      { t: 1, cam: { shift: [0.025, 0.02], pan: [0.3, 0.55], zoom: 1.2, dolly: 0.2 } },
    ] }),
  },
  {
    id: 'S7', chapter: 3, kicker: 'Aerial', label: 'The crown', headline: 'Nigeria’s tallest & most luxurious hotel.', sub: 'The helipad · Level 55',
    level: [40, 55], note: 'Helipad', vh: 320, heading: 30,
    def: shot('facade-06', { height: 0.26, focus: 0.6, water: 0.8, grade: 0.3, keys: [
      { t: 0, cam: { shift: [0, -0.03], pan: [0, -1], zoom: 1.08, dolly: 0 } },
      { t: 0.55, cam: { shift: [0.02, 0], pan: [0.05, 0.45], zoom: 1.14, dolly: 0.15 } },
      { t: 1, cam: { shift: [-0.02, 0.03], pan: [0, 1], zoom: 1.24, dolly: 0.28 } },
    ] }),
    heli: { from: [1.08, 0.3], to: [-0.17, 0.18], size: 14, window: [0.25, 0.85] },
  },
  {
    id: 'S9', chapter: 3, kicker: 'The model', label: 'Isabella', headline: '', vh: 300, heading: 0,
    level: [55, 55], note: 'By Sujimoto', cta: true, video: true,
    def: shot('brochure/b-11', { height: 0, focus: 0.5, keys: [{ t: 0, cam: { shift: [0, 0], pan: [0, 1], zoom: 1, dolly: 0 } }] }),
  },
]

/** overlap between neighbouring shots, in screen heights: the next one dissolves in over this much scroll */
const OVERLAP = 110
const AUTO_SECONDS = 150

const $ = <T extends HTMLElement>(s: string) => document.querySelector<T>(s)!
const root = $('#journey')
const canvas = $<HTMLCanvasElement>('.jr-3d')
const heli = $<HTMLCanvasElement>('.t-heli')
/** debug: ?only=N draws just shot N (1-based) at full strength, for checking match cuts */
const ONLY = Number(new URLSearchParams(location.search).get('only') || 0)
const outro = $('.jr-outro'), outroVid = outro.querySelector('video')!
let outroT = -1

/* ---------- timeline ---------- */
const total = BEATS.reduce((s, b) => s + b.vh, 0)
root.style.height = `calc(${total}vh + 100vh)`
const spans = (() => {
  let at = 0
  return BEATS.map((b) => { const s = { b, from: at / total, to: (at + b.vh) / total }; at += b.vh; return s })
})()
const ov = OVERLAP / total / 2
/** each shot is on screen from half an overlap before its slot to half an overlap after; its camera runs across all of it */
const visible = spans.map((s, i) => ({ from: i === 0 ? s.from : s.from - ov, to: i === spans.length - 1 ? s.to : s.to + ov }))
const chapterStart = CHAPTERS.map((_, i) => spans.find((s) => s.b.chapter === i)!.from)

const progress = () => {
  const r = root.getBoundingClientRect()
  return clamp(-r.top / Math.max(1, r.height - innerHeight))
}
const scrollFor = (p: number) => root.offsetTop + p * (root.offsetHeight - innerHeight)

/* ---------- renderer ---------- */
const mobile = matchMedia('(max-width: 760px), (pointer: coarse)').matches
const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false })
renderer.setPixelRatio(Math.min(mobile ? 1.5 : 2, devicePixelRatio))
renderer.setClearColor('#120a08')
const scene = new THREE.Scene()
const cam = new THREE.Camera()
const screen = new THREE.Vector2(1, 1)
const shots = BEATS.map((b) => createShot(b.def, screen))
shots.forEach((s, i) => { s.mesh.renderOrder = i; scene.add(s.mesh) })

/* ---------- The Orbit (S2 → S3, docs/transition-s2-s3-plan.md) ----------
   Both pictures show the same pool. At the seam the pool sits at the same screen point and size in both,
   and the camera swings right around it: the pool stays put (it's the focus depth), everything else turns. */
const ORBIT = {
  a: { aspect: 1500 / 750, pool: [0.689, 0.303] as [number, number], w: 0.213 },   // facade-09 (pool centre from top-left, width)
  b: { aspect: 1536 / 1024, pool: [0.468, 0.307] as [number, number], w: 0.329 },  // facade-10
  swing: 0.06,  // how far the pool travels across the screen through the seam
  shift: 0.022, // parallax swing: near things pass the pool, far things lag
}
type Pic = typeof ORBIT.a
const coverOf = (ia: number, sa: number): [number, number] => (sa > ia ? [1, ia / sa] : [sa / ia, 1])
/** camera that puts the pool at screen point (px, py) with screen width ws */
function solve(pic: Pic, sa: number, ws: number, px: number, py: number) {
  const c = coverOf(pic.aspect, sa)
  const zoom = Math.max(ws * c[0] / pic.w, c[0] + 1e-3, c[1] + 1e-3)
  const room = [(1 - c[0] / zoom) / 2, (1 - c[1] / zoom) / 2]
  const ay = 1 - pic.pool[1]
  const pan: [number, number] = [
    (pic.pool[0] - 0.5 - ((px - 0.5) / zoom) * c[0]) / room[0],
    (ay - 0.5 - ((py - 0.5) / zoom) * c[1]) / room[1],
  ]
  return { zoom, pan, ok: Math.abs(pan[0]) <= 1 && Math.abs(pan[1]) <= 1 }
}
function buildOrbit() {
  const sa = innerWidth / innerHeight
  // smallest pool size (widest view) where both pictures can hold the pool at the same spot all through the swing
  let best: { ws: number; py: number } | null = null
  for (let ws = 0.3; ws <= 0.95 && !best; ws += 0.01) {
    for (let k = 0; k <= 40 && !best; k++) {
      const py = 0.55 + (k % 2 ? 1 : -1) * Math.ceil(k / 2) * 0.01
      const all = [ORBIT.a, ORBIT.b].every((pic) =>
        [[1 + ORBIT.swing, 0.5 + ORBIT.swing], [1, 0.5], [1 - ORBIT.swing, 0.5 - ORBIT.swing]].every(([wk, px]) => solve(pic, sa, ws * wk, px, py).ok))
      if (all) best = { ws, py }
    }
  }
  const { ws, py } = best ?? { ws: 0.6, py: 0.55 }
  const cam = (pic: Pic, wk: number, px: number, sx: number) => {
    const r = solve(pic, sa, ws * wk, px, py)
    return { shift: [sx, 0] as [number, number], pan: r.pan, zoom: r.zoom, dolly: 0.08 }
  }
  // the pool drifts right → left across the screen and grows a touch: the camera turns right and in
  const A = (pic: Pic) => cam(pic, 1 - ORBIT.swing * 0.6, 0.5 + ORBIT.swing, ORBIT.shift)
  const M = (pic: Pic) => cam(pic, 1, 0.5, 0)
  const B = (pic: Pic) => cam(pic, 1 + ORBIT.swing * 0.6, 0.5 - ORBIT.swing, -ORBIT.shift)
  const i2 = BEATS.findIndex((b) => b.def.image.includes('facade-09')), i3 = i2 + 1
  const l2 = visible[i2].to - visible[i2].from, l3 = visible[i3].to - visible[i3].from
  const t2a = 1 - (2 * ov) / l2, t2s = 1 - ov / l2, t3s = ov / l3, t3b = (2 * ov) / l3
  BEATS[i2].def.keys = [
    { t: 0, cam: { shift: [0.03, 0.015], pan: [-0.6, -0.5], zoom: 1.06, dolly: 0 } },
    { t: t2a, cam: A(ORBIT.a), ease: 'in' },
    { t: t2s, cam: M(ORBIT.a), ease: 'lin' },
    { t: 1, cam: B(ORBIT.a), ease: 'lin' },
  ]
  BEATS[i3].def.keys = [
    { t: 0, cam: A(ORBIT.b) },
    { t: t3s, cam: M(ORBIT.b), ease: 'lin' },
    { t: t3b, cam: B(ORBIT.b), ease: 'lin' },
    { t: 1, cam: { shift: [-0.035, 0.02], pan: [0.35, 1], zoom: 1.32, dolly: 0.2 }, ease: 'out' },
  ]
  BEATS[i3].def.maskFrom = [0.5, py]
}

const resize = () => {
  buildOrbit()
  renderer.setSize(innerWidth, innerHeight, false)
  renderer.getDrawingBufferSize(screen)
  const d = Math.min(2, devicePixelRatio)
  heli.width = innerWidth * d
  heli.height = innerHeight * d
}
addEventListener('resize', resize)
resize()

/* ---------- HUD + pill ---------- */
const label = $('.jr-label'), kicker = $('.jr-kicker span'), head = $('.jr-head'), headK = $('.jr-head small'), headL = $('.jr-head h2')
const lvl = $('.jr-level b'), note = $('.jr-level em'), mark = $('.jr-ruler i'), needle = $('.jr-compass i')
const cta = $('.jr-cta'), hint = $('.jr-hint'), bar = $('.jr-pill .jr-bar i')
const chips = CHAPTERS.map((name, i) => {
  const b = document.createElement('button')
  b.type = 'button'
  b.className = 'jr-chip'
  b.innerHTML = `<span>0${i + 1}</span><b>${name}</b>`
  b.setAttribute('aria-label', `Chapter ${i + 1}: ${name}`)
  b.addEventListener('click', () => { stopAuto(); glideTo(chapterStart[i] + 0.0005) })
  $('.jr-chips').appendChild(b)
  return b
})
let shown = ''
const show = (b: Beat) => {
  if (shown === b.id) return
  shown = b.id
  for (const el of [kicker, label, headK, headL]) el.classList.remove('in')
  requestAnimationFrame(() => {
    kicker.textContent = b.kicker; label.textContent = b.label; headK.textContent = b.sub ?? ''; headL.textContent = b.headline; note.textContent = b.note
    for (const el of [kicker, label, headK, headL]) el.classList.add('in')
  })
  chips.forEach((c, i) => { c.classList.toggle('on', i === b.chapter); if (i === b.chapter) c.setAttribute('aria-current', 'step'); else c.removeAttribute('aria-current') })
}

/* ---------- glide + autopilot ---------- */
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches
let glide: number | null = null
function glideTo(p: number) {
  const y0 = scrollY, y1 = scrollFor(p)
  if (reduced) return scrollTo(0, y1)
  const dur = Math.min(3200, 900 + Math.abs(y1 - y0) * 0.12)
  const t0 = performance.now()
  if (glide) cancelAnimationFrame(glide)
  const step = (now: number) => {
    const k = clamp((now - t0) / dur)
    scrollTo(0, y0 + (y1 - y0) * easeIO(k))
    glide = k < 1 ? requestAnimationFrame(step) : null
  }
  glide = requestAnimationFrame(step)
}
const autoBtn = $<HTMLButtonElement>('.jr-auto')
let auto: number | null = null
function startAuto() {
  if (progress() >= 0.999) scrollTo(0, scrollFor(0))
  let y = scrollY, last = performance.now()
  autoBtn.classList.add('on'); autoBtn.setAttribute('aria-pressed', 'true')
  const speed = (root.offsetHeight - innerHeight) / AUTO_SECONDS
  const step = (now: number) => {
    y += speed * Math.min(0.05, (now - last) / 1000); last = now
    scrollTo(0, y)
    if (y >= scrollFor(1)) return stopAuto()
    auto = requestAnimationFrame(step)
  }
  auto = requestAnimationFrame(step)
}
function stopAuto() {
  if (auto) cancelAnimationFrame(auto)
  auto = null
  autoBtn.classList.remove('on'); autoBtn.setAttribute('aria-pressed', 'false')
}
autoBtn.addEventListener('click', () => (auto ? stopAuto() : startAuto()))
for (const ev of ['wheel', 'touchstart', 'keydown'] as const) addEventListener(ev, () => { if (auto) stopAuto(); if (glide) { cancelAnimationFrame(glide); glide = null } }, { passive: true })

/* ---------- smoothing: the picture eases toward the scroll position, so wheel steps glide ---------- */
let sp = progress()

/* ---------- helicopter: dark body, rotor blur, blinking red and white lights ---------- */
const hctx = heli.getContext('2d')!
function drawHelis(list: { h: Heli; t: number; a: number }[], time: number) {
  const W = heli.width, H = heli.height
  hctx.clearRect(0, 0, W, H)
  for (const { h, t, a } of list) {
    const u = clamp((t - h.window[0]) / (h.window[1] - h.window[0]))
    if (u <= 0 || u >= 1 || a <= 0.01) continue
    const k = W / 1440
    const x = W * (h.from[0] + (h.to[0] - h.from[0]) * u)
    const y = H * (h.from[1] + (h.to[1] - h.from[1]) * u + Math.sin(time * 0.7) * 0.004)
    const s = h.size * k
    hctx.save()
    hctx.translate(x, y)
    if (h.to[0] > h.from[0]) hctx.scale(-1, 1)
    hctx.globalAlpha = a * Math.min(1, u * 8, (1 - u) * 8)
    hctx.fillStyle = 'rgba(14,12,16,.92)'
    hctx.beginPath(); hctx.ellipse(0, 0, s * 1.6, s * 0.62, 0, 0, Math.PI * 2); hctx.fill()
    hctx.fillRect(s * 1.2, -s * 0.18, s * 2.4, s * 0.3)
    hctx.fillRect(s * 3.4, -s * 0.7, s * 0.2, s * 0.9)
    hctx.strokeStyle = 'rgba(30,28,34,.5)'; hctx.lineWidth = s * 0.12
    hctx.beginPath(); hctx.ellipse(0, -s * 0.8, s * 3.2, s * 0.25, 0, 0, Math.PI * 2); hctx.stroke()
    hctx.fillStyle = 'rgba(255,240,200,.35)'; hctx.fillRect(-s * 1.1, -s * 0.25, s * 0.9, s * 0.35)
    const blink = (on: boolean, cx: number, cy: number, c: string) => {
      if (!on) return
      const g = hctx.createRadialGradient(cx, cy, 0, cx, cy, s * 1.4)
      g.addColorStop(0, c); g.addColorStop(1, 'rgba(0,0,0,0)')
      hctx.fillStyle = g; hctx.beginPath(); hctx.arc(cx, cy, s * 1.4, 0, Math.PI * 2); hctx.fill()
    }
    blink(Math.sin(time * 6) > 0.6, s * 0.2, s * 0.65, 'rgba(255,60,50,.95)')
    blink(Math.sin(time * 4 + 1) > 0.85, s * 3.5, -s * 0.7, 'rgba(255,255,255,.95)')
    hctx.restore()
  }
}

Promise.all(shots.map((s) => s.ready)).then(() => document.documentElement.classList.add('jr-ready'))

const t0 = performance.now()
function frame() {
  requestAnimationFrame(frame)
  const time = (performance.now() - t0) / 1000
  const target = progress()
  sp += (target - sp) * (reduced ? 1 : 0.085)
  if (Math.abs(target - sp) < 1e-5) sp = target
  const p = sp

  const helis: { h: Heli; t: number; a: number }[] = []
  let current = 0
  shots.forEach((s, i) => {
    const v = visible[i]
    if (ONLY && i !== ONLY - 1) { s.mesh.visible = false; return }
    if (p < v.from || p > v.to) { s.mesh.visible = false; if (BEATS[i].video) outro.style.opacity = '0'; return }
    const t = clamp((p - v.from) / (v.to - v.from))
    // dissolve in across the overlap with the previous shot
    const mix = i === 0 ? 1 : easeIO(clamp((p - v.from) / (2 * ov)))
    if (p >= spans[i].from) current = i
    if (BEATS[i].video) {
      // the outro video fades in over the last picture, and scroll turns the model
      s.mesh.visible = false
      outro.style.opacity = String(mix)
      const d = outroVid.duration
      if (d && Math.abs(t - outroT) > 0.002) { outroVid.currentTime = Math.min(d - 0.05, t * d); outroT = t }
      return
    }
    s.set(t, time, ONLY ? 1 : mix)
    if (BEATS[i].heli) helis.push({ h: BEATS[i].heli!, t, a: mix })
    if (p >= spans[i].from) current = i
  })
  renderer.render(scene, cam)
  drawHelis(helis, time)

  const b = BEATS[current]
  const sp_ = spans[current]
  const t = clamp((p - sp_.from) / (sp_.to - sp_.from))
  show(b)
  if (b.level) {
    const lv = Math.round(b.level[0] + (b.level[1] - b.level[0]) * t)
    lvl.textContent = String(lv)
    mark.style.transform = `translateY(${(1 - lv / 55) * 100}%)`
  } else { lvl.textContent = '—'; mark.style.transform = 'translateY(100%)' }
  needle.style.transform = `rotate(${-b.heading}deg)`
  head.classList.toggle('on', !!b.headline && (current === 0 ? t < 0.7 : t > 0.18 && t < 0.78))
  cta.classList.toggle('on', !!b.cta && t > 0.45)
  hint.classList.toggle('on', p < 0.02)
  bar.style.transform = `scaleX(${p})`
}
requestAnimationFrame(frame)
