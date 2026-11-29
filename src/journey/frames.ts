/**
 * Scrub player for the "frames" beats: draws one picture per scroll position onto a 2D canvas.
 *
 * Two sources:
 *  - video: a clip encoded with a keyframe on every frame (ffmpeg -g 1), seeked to the scroll position.
 *    Seeks are coalesced: only the latest wanted time is requested, the canvas keeps the last good frame.
 *  - stills: brochure renders standing in until the clip exists, with a slow push and a crossfade.
 */
import type { Beat, Still } from './shots'

type Source =
  | { kind: 'video'; el: HTMLVideoElement; ready: boolean; seeking: boolean; want: number; have: number }
  | { kind: 'stills'; imgs: { img: HTMLImageElement; s: Still }[] }

export type FramesPlayer = {
  /** draw beat at progress t (0..1); with `under`, dissolve from the end of that beat at opacity `mix` */
  draw(beat: Beat, t: number, under?: Beat, mix?: number): void
  /** start loading a beat's media ahead of time */
  preload(beat: Beat): void
  resize(w: number, h: number): void
}

export function createFrames(canvas: HTMLCanvasElement, mobile: boolean): FramesPlayer {
  const ctx = canvas.getContext('2d', { alpha: false })!
  const sources = new Map<string, Source>()
  let W = 1
  let H = 1
  let lastKey = ''

  const load = (beat: Beat): Source => {
    let s = sources.get(beat.id)
    if (s) return s
    if (beat.video) {
      const el = document.createElement('video')
      el.muted = true
      el.playsInline = true
      el.preload = 'auto'
      el.crossOrigin = 'anonymous'
      el.src = mobile && beat.video.mobile ? beat.video.mobile : beat.video.src
      const v: Source = { kind: 'video', el, ready: false, seeking: false, want: 0, have: -1 }
      el.addEventListener('loadeddata', () => { v.ready = true; lastKey = ''; seek(v) })
      el.addEventListener('seeked', () => {
        v.seeking = false
        v.have = el.currentTime
        lastKey = ''
        if (Math.abs(v.want - v.have) > 0.02) seek(v)
      })
      s = v
    } else {
      s = {
        kind: 'stills',
        imgs: (beat.stills ?? []).map((st) => {
          const img = new Image()
          img.decoding = 'async'
          img.src = st.src
          img.onload = () => { lastKey = '' }
          return { img, s: st }
        }),
      }
    }
    sources.set(beat.id, s)
    return s
  }

  const seek = (v: Extract<Source, { kind: 'video' }>) => {
    if (!v.ready || v.seeking) return
    v.seeking = true
    v.el.currentTime = v.want
  }

  /** draw an image covering the canvas, scaled by k and panned by (x, y) in −1..1 of the spare room */
  const cover = (img: CanvasImageSource, iw: number, ih: number, k = 1, x = 0, y = 0, alpha = 1) => {
    if (!iw || !ih) return
    const base = Math.max(W / iw, H / ih) * k
    const dw = iw * base
    const dh = ih * base
    const dx = (W - dw) / 2 + (x * (dw - W)) / 2
    const dy = (H - dh) / 2 + (y * (dh - H)) / 2
    ctx.globalAlpha = alpha
    ctx.drawImage(img, dx, dy, dw, dh)
    ctx.globalAlpha = 1
  }

  const lerp3 = (a: [number, number, number], b: [number, number, number], t: number) => a.map((v, i) => v + (b[i] - v) * t) as [number, number, number]
  const ease = (t: number) => t * t * (3 - 2 * t)

  const paint = (beat: Beat, t: number, alpha: number) => {
    const src = load(beat)
    if (src.kind === 'video') {
      if (src.ready) cover(src.el, src.el.videoWidth, src.el.videoHeight, 1, 0, 0, alpha)
      return
    }
    const n = src.imgs.length
    if (!n) return
    // each still owns 1/n of the beat; the last 22% of its span crossfades into the next
    const f = Math.min(t * n, n - 1e-6)
    const i = Math.floor(f)
    const local = f - i
    const one = (j: number, lt: number, a: number) => {
      const { img, s } = src.imgs[j]
      if (!img.complete || !img.naturalWidth) return
      const [k, x, y] = lerp3(s.from ?? [1.04, 0, 0], s.to ?? [1.14, 0, 0], ease(Math.max(0, Math.min(1, lt))))
      cover(img, img.naturalWidth, img.naturalHeight, k, x, y, a)
    }
    one(i, local, alpha)
    const fade = 0.22
    if (i < n - 1 && local > 1 - fade) one(i + 1, 0, alpha * ease((local - (1 - fade)) / fade))
  }

  return {
    preload: load,
    resize(w, h) {
      const dpr = Math.min(mobile ? 1.5 : 2, devicePixelRatio)
      canvas.width = Math.round(w * dpr)
      canvas.height = Math.round(h * dpr)
      W = canvas.width
      H = canvas.height
      lastKey = ''
    },
    draw(beat, t, under, mix = 1) {
      const key = beat.id + ':' + t.toFixed(4) + ':' + W + ':' + (under ? under.id + mix.toFixed(3) : '')
      const src = load(beat)
      if (src.kind === 'video') {
        const d = src.el.duration
        if (isFinite(d) && d > 0) {
          src.want = Math.min(d - 0.001, t * d)
          if (Math.abs(src.want - src.have) > 0.02) seek(src)
        }
      }
      if (key === lastKey) return
      lastKey = key
      ctx.fillStyle = '#120a08'
      ctx.fillRect(0, 0, W, H)
      if (under) paint(under, 1, 1)
      paint(beat, t, under ? ease(mix) : 1)
    },
  }
}
