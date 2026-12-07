/**
 * Isabella hero: the 3D tower inside the one-pager's own hero.
 *
 * The design's hero logic (hb in renderVals) still runs and still computes,
 * every frame, the tower's box, tilt, scan line and callouts. This module
 * reads that box from the DOM and frames a 3D camera so the GLB fills it
 * exactly. The design's flat tower images are not loaded at all: the pages
 * carry empty, marked slots (data-isa="tw-cut" / "tw-line") and the tower-free
 * sky plate as the backdrop. Layout, copy, callouts and timing stay the design's.
 *
 * Rules from the brief:
 *  - no 360 spin: the design's sway becomes a small orbit, clamped
 *  - the roof is never seen from above: the eye always stays below the crown
 *  - one building: only the 3D tower; the backdrop is the tower-free sky plate
 */
import * as THREE from 'three'
import { EffectComposer, RenderPass, EffectPass, BloomEffect, ToneMappingEffect, ToneMappingMode, Effect } from 'postprocessing'
import { loadTower, addLook, TOWER } from './tower'

export const HERO3D = {
  /** crown top above the ground, metres (measured from the model at load) */
  height: 210,
  /** a little narrower than the reference camera so the crown doesn't foreshorten away */
  fov: 40,
  /** distance from the axis to the tower's front face, metres (measured from the model at load) */
  frontRadius: 32,
  /** eye height as a fraction of the tower: handoff reference camera is 4.5 m up, level */
  eye: 0.0225,
  /** the eye never rises above this fraction of the tower (the roof is never seen from above) */
  eyeMax: 0.8,
  /** design rotateY (deg) → camera orbit (deg), clamped so it never spins */
  swayGain: 1.4,
  swayMax: 12,
  /** design rotateX (deg) → camera pitch (deg). 0: pitching makes the verticals converge (reads as a lean) */
  tiltGain: 0,
  /** ACES exposure (the material library's tuning value, src/hero3d/tower.ts) */
  exposure: TOWER.exposure,
  /** the client rejected glow: at most a very tight, low bloom on the hottest LED points */
  bloom: { intensity: 0.06, threshold: 2.2, smoothing: 0.1 },
  /** base sinks into the plate: alpha fade over the bottom metres */
  baseFade: 10,
  /**
   * When the model has its own ground (plaza, water, landscape), keep the whole base and
   * fade only the ground's far edge into the backdrop, so the tower stands on its floor.
   * The fade follows the ground's own outline (an ellipse measured from the model), as a
   * fraction of it: solid out to `from`, gone by `to`, so no rim or slab edge is ever seen.
   */
  groundFade: { from: 0.45, to: 0.9, below: 3 },
  /** scan band, design px: blueprint from the line up to bandPx, back to the render by featherPx */
  bandPx: 70,
  featherPx: 90,
  traceColor: '#F4B03E',
  /** storey height, metres (slab to slab in the model); the scan band's floor lines start at the lowest slab */
  floorHeight: 3.5,
}

const U = {
  uScanY: { value: 9999 },
  uScanOn: { value: 0 },
  uBand: { value: 10 },
  uFeather: { value: 10 },
  uLineW: { value: 0.4 },
  uFloorH: { value: HERO3D.floorHeight },
  uFloorO: { value: 0 },
  uTrace: { value: new THREE.Color(HERO3D.traceColor) },
  uBaseFade: { value: HERO3D.baseFade },
  uGround: { value: 0 },
  uGroundR0: { value: HERO3D.groundFade.from },
  uGroundR1: { value: HERO3D.groundFade.to },
  uGroundE: { value: new THREE.Vector2(80, 80) },
  uGroundBelow: { value: HERO3D.groundFade.below },
}

const PARS = /* glsl */ `
varying vec3 vIsaW;
varying vec3 vIsaN;
uniform float uScanY, uScanOn, uBand, uFeather, uLineW, uFloorH, uFloorO, uBaseFade, uGround, uGroundR0, uGroundR1, uGroundBelow;
uniform vec3 uTrace;
uniform vec2 uGroundE;
float isaGrid(float v){ float w = fwidth(v); return 1.0 - smoothstep(0.0, 1.5 * w, abs(fract(v - 0.5) - 0.5)); }
`

const POST = /* glsl */ `
{
  float y = vIsaW.y;
  float on = uScanOn;
  float band = smoothstep(uScanY, uScanY + uLineW * 2.0, y) * (1.0 - smoothstep(uScanY + uBand, uScanY + uBand + uFeather, y)) * on;
  if (band > 0.001) {
    // thin gold line work over the real render: floor lines and mullions only, no tint
    float floors = isaGrid((y - uFloorO) / uFloorH);
    float a1 = atan(vIsaW.z, vIsaW.x) / 6.2831853 * 72.0;
    float a2 = atan(-vIsaW.z, -vIsaW.x) / 6.2831853 * 72.0;
    float mull = fwidth(a1) < 36.0 ? isaGrid(a1) : isaGrid(a2);
    float lines = max(floors, mull * 0.45);
    gl_FragColor.rgb = mix(gl_FragColor.rgb * mix(1.0, 0.85, band), uTrace * 1.6, lines * band * 0.65);
  }
  // the gold scan line itself is the design's own HTML line, drawn over the canvas
  // the base sinks into the plate (premultiplied for the transparent canvas)
  // no ground in the model: the base sinks into the backdrop (bottom metres fade out)
  float aTower = smoothstep(0.0, uBaseFade, y);
  // model with its own ground: keep the base whole, melt only the ground's far edge
  float edge = 1.0 - smoothstep(uGroundR0, uGroundR1, length(vIsaW.xz / uGroundE));
  // everything low (plaza, curb, planters) follows the edge fade fully; the podium and tower
  // above it are kept whole, blending in over the next few metres
  float aGround = max(edge, smoothstep(uGroundBelow, uGroundBelow * 2.0, y));
  float a = mix(aTower, aGround, uGround);
  gl_FragColor *= a;
}
`

/** Adds the scan band and the base / ground fade on top of the material library's own shader hooks. */
const patched = new WeakSet<THREE.Material>()
function patch(m: THREE.Material) {
  if (patched.has(m)) return
  patched.add(m)
  const prev = m.onBeforeCompile
  const prevKey = m.customProgramCacheKey
  m.onBeforeCompile = (sh, r) => {
    prev.call(m, sh, r)
    Object.assign(sh.uniforms, U)
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vIsaW;\nvarying vec3 vIsaN;')
      .replace(
        '#include <project_vertex>',
        `#include <project_vertex>
        { vec4 p = vec4(transformed, 1.0);
          vec3 nn = objectNormal;
          #ifdef USE_INSTANCING
            p = instanceMatrix * p; nn = mat3(instanceMatrix) * nn;
          #endif
          vIsaW = (modelMatrix * p).xyz;
          vIsaN = normalize(mat3(modelMatrix) * nn); }`,
      )
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\n' + PARS)
      .replace('#include <opaque_fragment>', '#include <opaque_fragment>\n' + POST)
  }
  m.customProgramCacheKey = () => 'isa3d-' + prevKey.call(m)
  m.needsUpdate = true
}

function applyFraming(cam: THREE.PerspectiveCamera, o: { top: number; bot: number; sx: number; az: number; tilt: number }, frameW: number, frameH: number) {
  const H = HERO3D.height
  const span = Math.max(0.05, o.bot - o.top)
  const K = 2 * Math.tan((HERO3D.fov * Math.PI) / 360)
  // Frame on the tower's FRONT face, not its centre line: looking up from street level, the
  // nearer crown edge projects higher, so centre-line framing pushed the crown into the header.
  const dFront = H / (span * K)
  const d = dFront + HERO3D.frontRadius
  const eyeY = Math.min(HERO3D.eyeMax, HERO3D.eye) * H
  const az = (o.az * Math.PI) / 180
  cam.fov = HERO3D.fov
  cam.aspect = frameW / frameH
  cam.position.set(Math.sin(az) * d, eyeY, Math.cos(az) * d)
  cam.lookAt(0, eyeY, 0)
  if (o.tilt) cam.rotateX((o.tilt * Math.PI) / 180)
  cam.near = Math.max(0.5, dFront * 0.05)
  cam.far = d * 4
  cam.updateProjectionMatrix()
  // lens shift keeps the verticals straight (architectural framing)
  const e = cam.projectionMatrix.elements
  e[8] = 1 - 2 * o.sx
  e[9] = 2 * (o.top - 0.5 + (H - eyeY) / (dFront * K))
  cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert()
  cam.updateMatrixWorld()
}

type Read = { x: number; y: number; w: number; h: number; ry: number; rx: number; scanY: number; scanO: number; opacity: string }
type Els = { container: HTMLElement; before: HTMLElement; alive: () => boolean; read: () => Read | null }
type Layout = { name: string; frameW: number; frameH: number; bandPx: number; featherPx: number; maxDpr: number; flatCss: string; find: () => Els | null }

// the design's tower slots, kept empty in the pages (no flat tower picture is ever requested)
const CUT = '[data-isa="tw-cut"]'
const LINE = '[data-isa="tw-line"]'

/** Desktop board (1440 x 900): the design writes the tower box into inline styles every frame. */
const DESKTOP: Layout = {
  name: 'desktop',
  frameW: 1440,
  frameH: 900,
  bandPx: HERO3D.bandPx,
  featherPx: HERO3D.featherPx,
  maxDpr: 2,
  flatCss: `#hero img${CUT},#hero img${LINE}{visibility:hidden!important}`,
  find() {
    const cut = document.querySelector<HTMLImageElement>(`#hero img${CUT}`)
    if (!cut) return null
    const tw = cut.parentElement as HTMLElement
    const layer = tw.parentElement as HTMLElement
    const scan = [...layer.children].find((c) => (c as HTMLElement).style.boxShadow?.includes('18px')) as HTMLElement | undefined
    return {
      container: layer,
      before: tw,
      alive: () => tw.isConnected,
      read() {
        const st = tw.style
        const tf = st.transform || ''
        return {
          x: parseFloat(st.left),
          y: parseFloat(st.top),
          w: parseFloat(st.width),
          h: parseFloat(st.height),
          ry: parseFloat(/rotateY\(([-\d.]+)deg\)/.exec(tf)?.[1] || '0'),
          rx: parseFloat(/rotateX\(([-\d.]+)deg\)/.exec(tf)?.[1] || '0'),
          scanY: scan ? parseFloat(scan.style.top) : NaN,
          scanO: scan ? parseFloat(scan.style.opacity || '0') : 0,
          opacity: st.opacity || '1',
        }
      },
    }
  },
}

/** Mobile board (390 x 844): the tower box is animated by CSS scroll timelines, so read its live position. */
const MOBILE: Layout = {
  name: 'mobile',
  frameW: 390,
  frameH: 844,
  bandPx: 40,
  featherPx: 50,
  maxDpr: 1.5,
  flatCss: '.hb .twr,.hb .twl{visibility:hidden!important}',
  find() {
    const stage = document.querySelector<HTMLElement>('.hb .stage')
    const tw = stage?.querySelector<HTMLElement>('.tw')
    if (!stage || !tw) return null
    const scan = stage.querySelector<HTMLElement>('.scan')
    return {
      container: stage,
      // after the tower box: on mobile the backdrop plate lives inside it and must stay behind the 3D
      before: (tw.nextElementSibling as HTMLElement) ?? tw,
      alive: () => tw.isConnected,
      read() {
        // measured against the 3D canvas itself (390 x 844 design px), so it stays exact when the
        // pinned frame is scaled to the screen height and its content shifted to the centre
        const frame = stage.querySelector<HTMLElement>('canvas.isa-3d') ?? stage
        const sr = frame.getBoundingClientRect()
        if (!sr.width) return null
        const k = sr.width / 390 // design px per screen px, whatever the zoom
        const r = tw.getBoundingClientRect()
        const scanR = scan?.getBoundingClientRect()
        return {
          x: (r.left - sr.left) / k,
          y: (r.top - sr.top) / k,
          w: r.width / k,
          h: r.height / k,
          ry: 0,
          rx: 0,
          scanY: scanR ? (scanR.top - sr.top) / k : NaN,
          scanO: scan ? parseFloat(getComputedStyle(scan).opacity) : 0,
          opacity: '1',
        }
      },
    }
  },
}

async function start() {
  // whichever board this page renders
  let L: Layout | null = null
  while (!L) {
    if (document.querySelector('.hb .stage .tw')) L = MOBILE
    else if (document.querySelector(`#hero img${CUT}`)) L = DESKTOP
    else await new Promise((r) => setTimeout(r, 100))
  }
  const layout = L

  const canvas = document.createElement('canvas')
  canvas.setAttribute('aria-hidden', 'true')
  canvas.className = 'isa-3d'
  Object.assign(canvas.style, { position: 'absolute', left: '0', top: '0', width: layout.frameW + 'px', height: layout.frameH + 'px', pointerEvents: 'none', opacity: '0', transition: 'opacity .8s ease' })

  // The design runtime may render more than once and discard the first set of
  // elements, so (re)bind whenever the elements we hold are gone.
  let els: Els | null = null
  let ready = false
  const bind = () => {
    if (els && els.alive() && canvas.isConnected) return true
    const f = layout.find()
    if (!f) return false
    els = f
    f.container.insertBefore(canvas, f.before)
    last = ''
    if (ready) hideFlat()
    return true
  }
  // a stylesheet rule survives the runtime re-creating the images
  const flatCss = document.createElement('style')
  flatCss.textContent = layout.flatCss
  document.head.appendChild(flatCss)
  const hideFlat = () => document.documentElement.classList.add('isa-3d-on')
  let last = ''
  while (!bind()) await new Promise((r) => setTimeout(r, 100))

  const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: false, premultipliedAlpha: true, powerPreference: 'high-performance' })
  renderer.setClearColor(0x000000, 0)
  renderer.setPixelRatio(Math.min(layout.maxDpr, devicePixelRatio * (parseFloat(document.documentElement.style.zoom) || 1)))
  renderer.setSize(layout.frameW, layout.frameH, false)

  const scene = new THREE.Scene()
  // dusk HDRI reflections + warm key / cool rim, as the material library was tuned (redraw once it lands)
  addLook(scene, () => { last = '' })

  const camera = new THREE.PerspectiveCamera(HERO3D.fov, layout.frameW / layout.frameH, 1, 5000)

  // 4x anti-aliasing so thin LED lines and mullions stay crisp (2x on phones)
  const composer = new EffectComposer(renderer, { frameBufferType: THREE.HalfFloatType, alpha: true, multisampling: layout.name === 'mobile' ? 2 : 4 } as any)
  composer.addPass(new RenderPass(scene, camera))
  const bloom = new BloomEffect({ mipmapBlur: true, intensity: HERO3D.bloom.intensity, luminanceThreshold: HERO3D.bloom.threshold, luminanceSmoothing: HERO3D.bloom.smoothing })
  // exposure is applied in the chain (postprocessing's tone mapping ignores renderer.toneMappingExposure)
  const exposure = new THREE.Uniform(HERO3D.exposure)
  const exposureFx = new Effect('Exposure',
    'uniform float exposure;\nvoid mainImage(const in vec4 inputColor, const in vec2 uv, out vec4 outputColor) { outputColor = vec4(inputColor.rgb * exposure, inputColor.a); }',
    { uniforms: new Map([['exposure', exposure]]) })
  composer.addPass(new EffectPass(camera, exposureFx, bloom, new ToneMappingEffect({ mode: ToneMappingMode.ACES_FILMIC })))

  const t = await loadTower(layout.name === 'mobile')
  const tower = t.root
  HERO3D.height = t.height
  HERO3D.frontRadius = t.frontRadius
  U.uFloorO.value = t.floorBase
  tower.traverse((o) => {
    const m = o as THREE.Mesh
    if (m.isMesh) for (const mat of Array.isArray(m.material) ? m.material : [m.material]) patch(mat)
  })
  scene.add(tower)
  // the model brings its own site: keep the base whole, fade the ground's far edge into the backdrop
  U.uGround.value = 1
  U.uGroundE.value.copy(t.groundHalf)
  ;(window as any).__isa3d = {
    scene, renderer, camera, composer, HERO3D, layout: layout.name, U,
    /** look-dev: change the exposure live */
    setExposure(e: number) { exposure.value = e; last = '' },
    render: () => { last = '' },
    /** look-dev: render from the handoff's reference camera (4.5 m up, 212 m back, level) and return a PNG */
    refShot() {
      // same canvas size as live; the tower is framed in the centre and the page crops it
      const keep = { fov: HERO3D.fov, eye: HERO3D.eye, scan: U.uScanOn.value }
      const H = HERO3D.height
      const top = 0.055, bot = 0.985
      HERO3D.fov = (2 * Math.atan(H / (bot - top) / 2 / 212) * 180) / Math.PI
      HERO3D.eye = 4.5 / H
      U.uScanOn.value = 0
      applyFraming(camera, { top, bot, sx: 0.5, az: 0, tilt: 0 }, layout.frameW, layout.frameH)
      composer.render()
      const url = renderer.domElement.toDataURL('image/png')
      Object.assign(HERO3D, { fov: keep.fov, eye: keep.eye })
      U.uScanOn.value = keep.scan
      last = ''
      return url
    },
  }

  // the 3D tower takes over the hero
  ready = true
  bind()
  hideFlat()
  canvas.style.opacity = '1'

  const tick = () => {
    requestAnimationFrame(tick)
    if (!bind() || !els) return
    hideFlat()
    const b = els.read()
    if (!b || !isFinite(b.h) || b.h <= 0) return
    const state = [b.x, b.y, b.w, b.h, b.ry, b.rx, b.scanY, b.scanO, b.opacity].map((v) => (typeof v === 'number' ? v.toFixed(2) : v)).join()
    if (state === last) return // nothing moved: no redraw, nothing jitters
    last = state
    canvas.style.opacity = b.opacity

    const az = Math.max(-HERO3D.swayMax, Math.min(HERO3D.swayMax, -b.ry * HERO3D.swayGain))
    applyFraming(
      camera,
      { top: b.y / layout.frameH, bot: (b.y + b.h) / layout.frameH, sx: (b.x + b.w / 2) / layout.frameW, az, tilt: b.rx * HERO3D.tiltGain },
      layout.frameW,
      layout.frameH,
    )

    const H = HERO3D.height
    const pxToM = H / b.h
    const scanning = isFinite(b.scanY) && b.scanO > 0.001
    U.uScanOn.value = scanning ? b.scanO : 0
    U.uScanY.value = scanning ? (b.y + b.h - b.scanY) * pxToM : 9999
    U.uBand.value = layout.bandPx * pxToM
    U.uFeather.value = layout.featherPx * pxToM
    U.uLineW.value = 0.8 * pxToM
    composer.render()
  }
  tick()
}

start().catch((e) => console.error('[isabella] 3D hero failed', e))
