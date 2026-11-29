/**
 * The journey: one pinned stage, page scroll drives a single 0..1 timeline across every beat.
 * Live beats draw the GLB tower, frames beats scrub a clip; the HUD and the four-chapter pill follow along.
 */
import './journey.css'
import { BEATS, CHAPTERS, type Beat } from './shots'
import { createTower, type TowerView } from './tower'
import { createFrames } from './frames'

const $ = <T extends HTMLElement>(s: string) => document.querySelector<T>(s)!
const clamp = (v: number, a = 0, b = 1) => Math.max(a, Math.min(b, v))
const mobile = matchMedia('(max-width: 760px), (pointer: coarse)').matches
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches

const root = $('#journey')
const stage = $('.jr-stage')
const c3d = $<HTMLCanvasElement>('.jr-3d')
const c2d = $<HTMLCanvasElement>('.jr-frames')
const flash = $('.jr-flash')

/* ---------- timeline ---------- */
const total = BEATS.reduce((s, b) => s + b.vh, 0)
const spans = (() => {
  let at = 0
  return BEATS.map((b) => {
    const s = { beat: b, from: at / total, to: (at + b.vh) / total }
    at += b.vh
    return s
  })
})()
const chapterStart = CHAPTERS.map((_, i) => spans.find((s) => s.beat.chapter === i)!.from)
/** progress values where the picture switches between live 3D and a clip: a glass flash hides the cut */
const seams = spans.slice(1).filter((s, i) => s.beat.kind !== spans[i].beat.kind).map((s) => s.from)

root.style.height = `calc(${total}vh + 100vh)`
root.style.setProperty('--jr-total', String(total))

const progress = () => {
  const r = root.getBoundingClientRect()
  return clamp(-r.top / Math.max(1, r.height - innerHeight))
}
const at = (p: number) => {
  const s = spans.find((x) => p < x.to) ?? spans[spans.length - 1]
  return { ...s, t: clamp((p - s.from) / (s.to - s.from)) }
}
const scrollToProgress = (p: number) => root.offsetTop + p * (root.offsetHeight - innerHeight)

/* ---------- HUD + pill ---------- */
const kicker = $('.jr-kicker span')
const label = $('.jr-label')
const lvlNum = $('.jr-level b')
const lvlNote = $('.jr-level em')
const lvlMark = $('.jr-ruler i')
const needle = $('.jr-compass i')
const head = $('.jr-head')
const headKicker = $('.jr-head small')
const headLine = $('.jr-head h2')
const cta = $('.jr-cta')
const hint = $('.jr-hint')
const pill = $('.jr-pill')
const bar = $('.jr-pill .jr-bar i')
const chips = CHAPTERS.map((name, i) => {
  const b = document.createElement('button')
  b.type = 'button'
  b.className = 'jr-chip'
  b.innerHTML = `<span>0${i + 1}</span><b>${name}</b>`
  b.setAttribute('aria-label', `Chapter ${i + 1}: ${name}`)
  b.addEventListener('click', () => { stopAuto(); glideTo(chapterStart[i] + 0.0005) })
  pill.querySelector('.jr-chips')!.appendChild(b)
  return b
})

let shownBeat = ''
const showBeat = (b: Beat) => {
  if (shownBeat === b.id) return
  shownBeat = b.id
  for (const el of [kicker, label, headKicker, headLine]) el.classList.remove('in')
  requestAnimationFrame(() => {
    kicker.textContent = b.kicker
    label.textContent = b.label
    headKicker.textContent = b.sub ?? ''
    headLine.textContent = b.headline ?? ''
    lvlNote.textContent = b.levelNote ?? ''
    for (const el of [kicker, label, headKicker, headLine]) el.classList.add('in')
  })
  chips.forEach((c, i) => c.classList.toggle('on', i === b.chapter))
  chips[b.chapter].setAttribute('aria-current', 'step')
  chips.forEach((c, i) => i !== b.chapter && c.removeAttribute('aria-current'))
}

/* ---------- glide + autopilot ---------- */
let glide: number | null = null
function glideTo(p: number) {
  const y0 = scrollY
  const y1 = scrollToProgress(p)
  if (reduced) return scrollTo(0, y1)
  const dur = Math.min(2400, 700 + Math.abs(y1 - y0) * 0.12)
  const t0 = performance.now()
  if (glide) cancelAnimationFrame(glide)
  const step = (now: number) => {
    const k = clamp((now - t0) / dur)
    const e = k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2
    scrollTo(0, y0 + (y1 - y0) * e)
    glide = k < 1 ? requestAnimationFrame(step) : null
  }
  glide = requestAnimationFrame(step)
}

const autoBtn = $<HTMLButtonElement>('.jr-auto')
const AUTO_SECONDS = 75 // the whole flight
let auto: number | null = null
let autoY = 0
function startAuto() {
  if (progress() >= 0.999) scrollTo(0, scrollToProgress(0))
  autoY = scrollY
  let last = performance.now()
  autoBtn.classList.add('on')
  autoBtn.setAttribute('aria-pressed', 'true')
  const speed = (root.offsetHeight - innerHeight) / AUTO_SECONDS
  const step = (now: number) => {
    autoY += speed * Math.min(0.05, (now - last) / 1000)
    last = now
    scrollTo(0, autoY)
    if (autoY >= scrollToProgress(1)) return stopAuto()
    auto = requestAnimationFrame(step)
  }
  auto = requestAnimationFrame(step)
}
function stopAuto() {
  if (auto) cancelAnimationFrame(auto)
  auto = null
  autoBtn.classList.remove('on')
  autoBtn.setAttribute('aria-pressed', 'false')
}
autoBtn.addEventListener('click', () => (auto ? stopAuto() : startAuto()))
for (const ev of ['wheel', 'touchstart', 'keydown'] as const) addEventListener(ev, () => { if (auto) stopAuto(); if (glide) { cancelAnimationFrame(glide); glide = null } }, { passive: true })

/* ---------- rendering ---------- */
let tower: TowerView | null = null
const frames = createFrames(c2d, mobile)
let W = 0
let H = 0
const resize = () => {
  W = stage.clientWidth
  H = stage.clientHeight
  tower?.resize(W, H)
  frames.resize(W, H)
  dirty = true
}
let dirty = true
let lastP = -1
addEventListener('resize', resize)

// the 3D tower loads only when a beat uses it (none until the new tower GLB lands)
;(BEATS.some((b) => b.kind === 'live') ? createTower(c3d, mobile) : Promise.resolve(null))
  .then((t) => {
    document.documentElement.classList.add('jr-ready')
    if (!t) return
    tower = t
    resize()
    ;(window as any).__journey = { tower: t, BEATS, spans, glideTo, cameras: t.cameras }
    if (t.cameras.length) console.info('[journey] animated cameras in the GLB:', t.cameras.join(', '))
  })
  .catch((e) => {
    console.error('[journey] 3D failed', e)
    document.documentElement.classList.add('jr-ready', 'jr-no3d')
  })

function frame() {
  requestAnimationFrame(frame)
  const p = progress()
  if (p === lastP && !dirty) return
  lastP = p
  dirty = false
  const cur = at(p)
  const b = cur.beat
  showBeat(b)

  // picture
  const live = b.kind === 'live'
  c3d.style.opacity = live ? '1' : '0'
  c2d.style.opacity = live ? '0' : '1'
  if (live && tower) {
    tower.setCamera(b.cam, b.keys, cur.t)
    tower.render()
    needle.style.transform = `rotate(${-tower.heading()}deg)`
  } else if (!live) {
    // the first 8% of a beat dissolves in from the end of the previous one
    const i = spans.indexOf(cur)
    const prev = spans[i - 1]?.beat
    const mix = cur.t < 0.08 && prev?.kind === 'frames' ? cur.t / 0.08 : 1
    frames.draw(b, cur.t, mix < 1 ? prev : undefined, mix)
    needle.style.transform = `rotate(${-(b.heading ?? 0)}deg)`
  }
  // warm up the next beat's media
  const next = spans[spans.indexOf(cur) + 1]
  if (next) frames.preload(next.beat)

  // glass flash over the cut between live and clip
  const w = 0.012
  const f = seams.reduce((m, s) => Math.max(m, 1 - Math.abs(p - s) / w), 0)
  flash.style.opacity = String(clamp(f) ** 1.6 * 0.92)

  // HUD
  if (b.level) {
    const lv = Math.round(b.level[0] + (b.level[1] - b.level[0]) * cur.t)
    lvlNum.textContent = String(lv)
    lvlMark.style.transform = `translateY(${(1 - lv / 55) * 100}%)`
  } else {
    lvlNum.textContent = '—'
    lvlMark.style.transform = 'translateY(100%)'
  }
  const first = b === BEATS[0]
  const inT = first ? -1 : 0.1
  const vis = cur.t > inT && cur.t < (b.cta ? 0.62 : 0.86) && !!b.headline
  head.classList.toggle('on', vis)
  cta.classList.toggle('on', !!b.cta && cur.t > 0.8)
  hint.classList.toggle('on', p < 0.02)
  bar.style.transform = `scaleX(${p})`
  root.style.setProperty('--jr-p', p.toFixed(4))
}
resize()
requestAnimationFrame(frame)
