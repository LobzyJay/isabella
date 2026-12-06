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

type Heli = { from: [number, number]; to: [number, number]; size: number; window: [number, number]; behind?: [number, number] }
type Beat = {
  id: string; chapter: number; kicker: string; label: string; headline: string; sub?: string
  level: [number, number] | null; note: string; vh: number; heading: number; def: ShotDef; heli?: Heli; birds?: Heli & { n: number }; cta?: boolean
}

const CHAPTERS = ['Approach', 'Arrival', 'Façade', 'Residences']
const J = './journey/'
// phones get a smaller (1000px) jpg so the first reveal doesn't wait on six full-res desktop images
// over a slow mobile connection; depth maps are already small enough to leave as-is
const mobile = matchMedia('(max-width: 760px), (pointer: coarse)').matches
const shot = (name: string, o: Omit<ShotDef, 'image' | 'depth'>): ShotDef => ({
  image: J + name + (mobile ? '-mobile.jpg' : '.jpg'),
  depth: J + name + '-depth.png',
  ...o,
})

/* Camera keys: shift = parallax (how far the eye moves), pan = where in the picture (−1..1, y +1 = top),
   zoom, dolly = push (near grows faster than far). Keep shift ≤ 0.04 and dolly ≤ 0.3. */
const BEATS: Beat[] = [
  {
    id: 'S1', chapter: 0, kicker: 'Aerial', label: 'The approach', headline: 'Where Lagos meets the Atlantic.', sub: 'A Sujimoto landmark · Lagos',
    level: null, note: 'Descending', vh: 300, heading: 20,
    def: shot('facade-02', { height: 0.2, focus: 0.35, grade: 0.25, mobilePanX: -0.2, keys: [
      // the crown never touches the top: framed from the top of the picture, so there is always sky above it
      { t: 0, cam: { shift: [-0.03, 0], pan: [0.1, 1], zoom: 1.0, dolly: 0 } },
      { t: 1, cam: { shift: [0.02, 0], pan: [-0.1, 1], zoom: 1.16, dolly: 0.08 } },
    ] }),
    heli: { from: [1.05, 0.22], to: [0.62, 0.3], size: 7, window: [0.15, 0.95], behind: [0.42, 0.62] },
    birds: { from: [-0.05, 0.5], to: [0.45, 0.42], size: 3, n: 7, window: [0, 0.9] },
  },
  {
    id: 'S2', chapter: 1, kicker: 'Podium', label: 'The arrival', headline: 'Water, palms, and the city going gold.', sub: 'The entrance and the podium pool',
    level: [0, 7], note: 'Podium', vh: 300, heading: 300,
    def: shot('facade-10', { height: 0.22, focus: 0.55, water: 1, grade: 0.3, keys: [
      { t: 0, cam: { shift: [-0.03, -0.02], pan: [0.35, -0.9], zoom: 1.16, dolly: 0 } },
      { t: 1, cam: { shift: [0.03, 0.02], pan: [0.05, 0.2], zoom: 1.26, dolly: 0.22 } },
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
    birds: { from: [1.05, 0.2], to: [0.55, 0.32], size: 9, n: 2, window: [0.2, 0.8] },
  },
  {
    id: 'S7', chapter: 3, kicker: 'Aerial', label: 'The crown', headline: 'Nigeria’s tallest & most luxurious hotel.', sub: 'The helipad · Level 55',
    level: [40, 55], note: 'Helipad', vh: 340, heading: 30, cta: true,
    def: shot('facade-06', { height: 0.26, focus: 0.6, water: 0.8, grade: 0.3, mobilePanX: -0.15, keys: [
      { t: 0, cam: { shift: [0, -0.03], pan: [0, -1], zoom: 1.08, dolly: 0 } },
      { t: 0.55, cam: { shift: [0.02, 0], pan: [0.05, 0.45], zoom: 1.14, dolly: 0.15 } },
      { t: 1, cam: { shift: [-0.02, 0.03], pan: [0, 1], zoom: 1.24, dolly: 0.28 } },
    ] }),
    heli: { from: [1.08, 0.3], to: [-0.17, 0.18], size: 14, window: [0.25, 0.85], behind: [0.48, 0.66] },
  },
]

/** overlap between neighbouring shots, in screen heights: the next one dissolves in over this much scroll */
const OVERLAP = 110
const AUTO_SECONDS = 75

const $ = <T extends HTMLElement>(s: string) => document.querySelector<T>(s)!
const root = $('#journey')
const canvas = $<HTMLCanvasElement>('.jr-3d')
const heli = $<HTMLCanvasElement>('.t-heli')
/** debug: ?only=N draws just shot N (1-based) at full strength, for checking match cuts */
const ONLY = Number(new URLSearchParams(location.search).get('only') || 0)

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
const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false })
renderer.setPixelRatio(Math.min(mobile ? 1.5 : 1.6, devicePixelRatio))
renderer.setClearColor('#120a08')
const scene = new THREE.Scene()
const cam = new THREE.Camera()
const screen = new THREE.Vector2(1, 1)
const shots = BEATS.map((b) => createShot(b.def, screen))
shots.forEach((s, i) => { s.mesh.renderOrder = i; scene.add(s.mesh) })

const resize = () => {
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
let auto: number | null = null
function startAuto() {
  if (progress() >= 0.999) scrollTo(0, scrollFor(0))
  let y = scrollY, last = performance.now()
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
}
startAuto()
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
    // ducks behind the building silhouette for a brief stretch of the flight
    let behind = 1
    if (h.behind) {
      const [b0, b1] = h.behind, mid = (b0 + b1) / 2, half = (b1 - b0) / 2
      const edge = 0.12
      const d = Math.abs(u - mid)
      behind = d < half - edge ? 0 : d < half + edge ? (d - (half - edge)) / (2 * edge) : 1
    }
    hctx.save()
    hctx.translate(x, y)
    if (h.to[0] > h.from[0]) hctx.scale(-1, 1)
    hctx.globalAlpha = a * behind * Math.min(1, u * 8, (1 - u) * 8)
    // tapered tail boom, drawn first so the rounded body overlaps its root
    hctx.fillStyle = 'rgba(16,14,18,.9)'
    hctx.beginPath()
    hctx.moveTo(s * 0.9, -s * 0.16)
    hctx.quadraticCurveTo(s * 2.6, -s * 0.1, s * 3.6, -s * 0.03)
    hctx.quadraticCurveTo(s * 2.6, s * 0.1, s * 0.9, s * 0.14)
    hctx.closePath(); hctx.fill()
    hctx.fillRect(s * 3.3, -s * 0.62, s * 0.16, s * 0.72) // tail fin
    // rounded cockpit + body, one smooth silhouette (no boxy corners)
    hctx.fillStyle = 'rgba(18,16,20,.94)'
    hctx.beginPath()
    hctx.ellipse(-s * 0.1, 0, s * 1.3, s * 0.68, 0, 0, Math.PI * 2)
    hctx.fill()
    // canopy highlight, soft not flat
    const cg = hctx.createRadialGradient(-s * 0.4, -s * 0.2, 0, -s * 0.4, -s * 0.2, s * 1.1)
    cg.addColorStop(0, 'rgba(255,245,215,.3)'); cg.addColorStop(1, 'rgba(255,245,215,0)')
    hctx.fillStyle = cg
    hctx.beginPath(); hctx.ellipse(-s * 0.4, -s * 0.1, s * 0.75, s * 0.42, 0, 0, Math.PI * 2); hctx.fill()
    // skids
    hctx.strokeStyle = 'rgba(14,12,16,.85)'; hctx.lineWidth = s * 0.08
    hctx.beginPath(); hctx.moveTo(-s * 0.7, s * 0.55); hctx.lineTo(s * 0.4, s * 0.55); hctx.stroke()
    hctx.beginPath(); hctx.moveTo(-s * 0.55, s * 0.4); hctx.lineTo(-s * 0.55, s * 0.6); hctx.stroke()
    hctx.beginPath(); hctx.moveTo(s * 0.2, s * 0.4); hctx.lineTo(s * 0.2, s * 0.6); hctx.stroke()
    // rotor blur, a soft thin disc
    hctx.strokeStyle = 'rgba(30,28,34,.4)'; hctx.lineWidth = s * 0.1
    hctx.beginPath(); hctx.ellipse(0, -s * 0.78, s * 3.0, s * 0.22, 0, 0, Math.PI * 2); hctx.stroke()
    const blink = (on: boolean, cx: number, cy: number, c: string) => {
      if (!on) return
      const g = hctx.createRadialGradient(cx, cy, 0, cx, cy, s * 1.4)
      g.addColorStop(0, c); g.addColorStop(1, 'rgba(0,0,0,0)')
      hctx.fillStyle = g; hctx.beginPath(); hctx.arc(cx, cy, s * 1.4, 0, Math.PI * 2); hctx.fill()
    }
    blink(Math.sin(time * 6) > 0.6, s * 0.1, s * 0.6, 'rgba(255,60,50,.95)')
    blink(Math.sin(time * 4 + 1) > 0.85, s * 3.3, -s * 0.6, 'rgba(255,255,255,.95)')
    hctx.restore()
  }
}

/* ---------- birds: loose V, each with its own flap and drift ---------- */
function drawBirds(list: { b: Heli & { n: number }; t: number; a: number }[], time: number) {
  const W = heli.width, H = heli.height, k = W / 1440
  for (const { b, t, a } of list) {
    const u = clamp((t - b.window[0]) / (b.window[1] - b.window[0]))
    if (u <= 0 || u >= 1 || a <= 0.01) continue
    const dir = Math.sign(b.to[0] - b.from[0])
    const cx = W * (b.from[0] + (b.to[0] - b.from[0]) * u), cy = H * (b.from[1] + (b.to[1] - b.from[1]) * u)
    hctx.globalAlpha = a * Math.min(1, u * 6, (1 - u) * 6)
    hctx.strokeStyle = 'rgba(16,14,18,.85)'; hctx.lineCap = 'round'
    for (let i = 0; i < b.n; i++) {
      const side = i % 2 ? 1 : -1, rank = Math.ceil(i / 2)
      const s = b.size * k * (1 - rank * 0.04)
      const x = cx - dir * rank * s * 5 + Math.sin(time * 0.6 + i * 1.7) * s * 1.2
      const y = cy + side * rank * s * 3 + Math.cos(time * 0.5 + i * 2.3) * s
      const f = Math.sin(time * (7 + i * 0.6) + i * 2)
      hctx.lineWidth = Math.max(1, s * 0.28)
      hctx.beginPath(); hctx.moveTo(x - s * 2, y - f * s * 1.2); hctx.quadraticCurveTo(x - s * 0.8, y - s * 0.3, x, y)
      hctx.quadraticCurveTo(x + s * 0.8, y - s * 0.3, x + s * 2, y - f * s * 1.2); hctx.stroke()
    }
  }
  hctx.globalAlpha = 1
}

// wait for every shot to be ready before the first reveal, so nothing is ever missing mid-scroll;
// the loader screen (below) covers this wait instead of leaving a blank page.
// each shot's wait is caught so one failed/slow load can't strand the page forever, and a hard
// timeout guarantees the reveal fires regardless.
const allShotsReady = Promise.all(shots.map((s) => s.ready.catch(() => {})))
const revealTimeout = new Promise<void>((resolve) => setTimeout(resolve, 8000))
Promise.race([allShotsReady, revealTimeout]).then(() => document.documentElement.classList.add('jr-ready'))

const t0 = performance.now()
function frame() {
  requestAnimationFrame(frame)
  const time = (performance.now() - t0) / 1000
  const target = progress()
  sp += (target - sp) * (reduced ? 1 : 0.085)
  if (Math.abs(target - sp) < 1e-5) sp = target
  const p = sp

  const helis: { h: Heli; t: number; a: number }[] = []
  const flocks: { b: Heli & { n: number }; t: number; a: number }[] = []
  let current = 0
  shots.forEach((s, i) => {
    const v = visible[i]
    if (ONLY && i !== ONLY - 1) { s.mesh.visible = false; return }
    if (p < v.from || p > v.to) { s.mesh.visible = false; return }
    const t = clamp((p - v.from) / (v.to - v.from))
    // dissolve in across the overlap with the previous shot
    const mix = i === 0 ? 1 : easeIO(clamp((p - v.from) / (2 * ov)))
    if (p >= spans[i].from) current = i
    s.set(t, time, ONLY ? 1 : mix)
    if (BEATS[i].heli) helis.push({ h: BEATS[i].heli!, t, a: mix })
    if (BEATS[i].birds) flocks.push({ b: BEATS[i].birds!, t, a: mix })
    if (p >= spans[i].from) current = i
  })
  renderer.render(scene, cam)
  drawHelis(helis, time)
  drawBirds(flocks, time)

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
