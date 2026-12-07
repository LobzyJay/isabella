// Standalone look-dev page (dev only: /lookdev.html). Sample shapes under the dusk HDRI with the
// same post chain as the hero, so the material library can be judged against the references.
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { RGBELoader } from 'three/examples/jsm/loaders/RGBELoader.js'
import { EffectComposer, RenderPass, EffectPass, BloomEffect, ToneMappingEffect, ToneMappingMode, Effect } from 'postprocessing'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js'
import { DRACOLoader } from 'three/examples/jsm/loaders/DRACOLoader.js'
import { buildCity } from './city'
import { createMaterials, applyMaterials, lookTime, lookNight, HDRI_URL, AO } from '../hero3d/materials'

const q = new URLSearchParams(location.search)
const renderer = new THREE.WebGLRenderer({ powerPreference: 'high-performance', antialias: false, stencil: false, depth: true })
renderer.setPixelRatio(Number(q.get('pr') ?? Math.min(devicePixelRatio, 2)))
renderer.setSize(innerWidth, innerHeight)
renderer.toneMapping = THREE.NoToneMapping // tone mapping done in the post chain
document.body.appendChild(renderer.domElement)

const scene = new THREE.Scene()
;(window as any).__lookScene = scene // dev page: inspection from the console
const camera = new THREE.PerspectiveCamera(35, innerWidth / innerHeight, 0.1, 500)
camera.position.set(22, 9, 26)
const controls = new OrbitControls(camera, renderer.domElement)
controls.enabled = !q.has("lock")   // ?lock: fixed camera for reference comparisons
controls.target.set(0, 5, 0); controls.update()
;(window as any).__lookCam = camera
// dev: name of the mesh under a pixel (CSS px), e.g. __pick(300, 310)
;(window as any).__pick = (x: number, y: number) => {
  const rc = new THREE.Raycaster(); rc.setFromCamera(new THREE.Vector2(x / innerWidth * 2 - 1, -(y / innerHeight) * 2 + 1), camera)
  return rc.intersectObjects(scene.children, true).filter(h => h.object !== sky).slice(0, 3).map(h => `${h.object.name}|${(h.object as THREE.Mesh).material && ((h.object as THREE.Mesh).material as THREE.Material).name}|${h.distance.toFixed(1)}`)
}

const M = createMaterials()
if (q.has('ao')) AO.intensity = Number(q.get('ao'))   // ?ao=0 to compare without the baked AO
if (q.has('night')) lookNight.value = Number(q.get('night'))

// f2/f7 plate: the HDRI only lights; the visible sky is this dome (deep slate clouds, orange horizon).
const sky = new THREE.Mesh(new THREE.SphereGeometry(400, 48, 24), new THREE.ShaderMaterial({
  side: THREE.BackSide, depthWrite: false, uniforms: { uTime: lookTime },
  vertexShader: 'varying vec3 vDir; void main(){ vDir = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); gl_Position.z = gl_Position.w; }',
  fragmentShader: `varying vec3 vDir; uniform float uTime;
    float h(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
    float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f);
      return mix(mix(h(i), h(i+vec2(1,0)), f.x), mix(h(i+vec2(0,1)), h(i+vec2(1,1)), f.x), f.y); }
    float fbm(vec2 p){ float a = 0.5, s = 0.0; for (int i = 0; i < 5; i++){ s += a*n(p); p *= 2.03; a *= 0.5; } return s; }
    void main(){
      float y = vDir.y;
      vec3 top = vec3(0.035, 0.045, 0.075), mid = vec3(0.09, 0.10, 0.15), hor = vec3(0.95, 0.38, 0.10);
      float sunSide = 0.5 + 0.5 * dot(normalize(vDir.xz + 1e-4), normalize(vec2(-0.8, 0.6)));
      vec3 col = mix(mid, top, smoothstep(0.05, 0.6, y));
      col = mix(col, hor * (0.35 + 0.9 * sunSide), exp(-max(y, 0.0) * 14.0));
      vec2 uv = vDir.xz / max(y + 0.12, 0.05) * 0.9 + vec2(uTime * 0.004, 0.0);
      float c = smoothstep(0.45, 0.8, fbm(uv));
      vec3 cloud = mix(vec3(0.05, 0.055, 0.08), hor * 0.55 * sunSide, exp(-max(y, 0.0) * 6.0));
      col = mix(col, cloud, c * smoothstep(0.0, 0.08, y) * 0.85);
      if (y < 0.0) col = mix(hor * 0.25 * sunSide, vec3(0.02, 0.025, 0.03), smoothstep(0.0, 0.08, -y));
      gl_FragColor = vec4(col * ${Number(q.get('bg') ?? 1).toFixed(2)}, 1.0);
    }`,
}))
sky.renderOrder = -1; sky.frustumCulled = false; scene.add(sky)

// real tower: GLB exported from the massing .blend, materials swapped by Blender name
const samples = new THREE.Group(); scene.add(samples)
if (q.has('tower')) {
  // ?web[=desktop|mobile]: the optimised export (blender/export_web.py: Draco, instanced garden, baked AO)
  const url = q.has('web') ? '/assets/3d/web/tower_' + (q.get('web') || 'desktop') + '.glb' : '/assets/3d/lookdev/' + (q.get('glb') ?? 'tower') + '.glb'
  new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).setDRACOLoader(new DRACOLoader().setDecoderPath('/draco/')).load(url, g => {
    const box = new THREE.Box3().setFromObject(g.scene), size = box.getSize(new THREE.Vector3()), c = box.getCenter(new THREE.Vector3())
    g.scene.position.sub(new THREE.Vector3(c.x, box.min.y, c.z)); g.scene.updateMatrixWorld(true)
    applyMaterials(g.scene, M)   // after recentring: some shaders take world-space uniforms
    scene.add(g.scene); samples.visible = false
    if (q.has('city')) {   // context scene parked until the building is signed off
      g.scene.getObjectByName('ground')!.visible = false; buildCity(scene) }
    const v = q.get('tower')
    const H = size.y
    if (v === 'base5') { camera.fov = 35; camera.position.set(Number(q.get('cx') ?? -95), Number(q.get('cy') ?? 85), Number(q.get('cz') ?? 120)); controls.target.set(Number(q.get('tx') ?? 0), 14, Number(q.get('tz') ?? 0)); exposureU.value = Number(q.get('exp') ?? 1.2) }
    else if (v === 'roof') { camera.fov = 40; camera.position.set(H * 0.12, H * 1.12, H * 0.18); controls.target.set(0, H * 0.96, 0) }
    else if (v === 'f2') { lookNight.value = Number(q.get('night') ?? 0); exposureU.value = Number(q.get('exp') ?? VIEW_EXPOSURE.f2); camera.fov = 50; camera.position.set(H * 0.35, H * 0.02, H * 0.55); controls.target.set(0, H * 0.35, 0) }
    else { exposureU.value = Number(q.get('exp') ?? VIEW_EXPOSURE.f7); camera.fov = 30; camera.position.set(H * 0.55, H * 1.35, H * 0.75); controls.target.set(0, H * 0.72, 0) }
    // ?cam=az,el,dist,ty,fov (deg, deg, ×H, ×H, deg): orbit about the tower axis; az 0 = +z (helipad end), 90 = +x (east ribbons)
    // Reference framings (round 3, matched by eye + a pinhole solve on the f2 plate: horizon at y 0.77,
    // roof at y 0.05, podium foot at 0.92 -> eye 36 m, 649 m out, 20.5 deg vfov, 5.5 deg pitch up).
    // Compare at the reference aspect: f2 1484x2475 (0.6), f7 1713x2144 (0.8), e.g. 540x900 / 720x900.
    const REF_CAMS: Record<string, string> = { f2: '230,-5.5,3.05,0.46,20.5', f7: '270,55,1.2,0.71,30' }
    const cam = (q.get('cam') ?? REF_CAMS[v ?? ''])?.split(',').map(Number)
    if (cam) { const [az, el, d, ty, fov] = cam, a = az * Math.PI / 180, e = el * Math.PI / 180
      camera.fov = fov; controls.target.set(0, H * ty, 0)
      camera.position.set(Math.sin(a) * Math.cos(e) * d * H, H * ty + Math.sin(e) * d * H, Math.cos(a) * Math.cos(e) * d * H) }
    camera.near = H * 0.005; camera.far = H * 20; camera.updateProjectionMatrix(); controls.update()
    sky.scale.setScalar(H / 40); ground.visible = false
    ;(window as any).__towerSize = size.toArray();
  })
}
// Exposure is applied in the post chain (postprocessing's ToneMappingEffect ignores
// renderer.toneMappingExposure). Per-view defaults are tuned to the reference luminance of a
// tower-face crop (f7 115, f2 66 on 0-255); ?exp= overrides.
const VIEW_EXPOSURE = { f7: 0.95, f2: 0.92 }
const exposureU = new THREE.Uniform(Number(q.get('exp') ?? 1.0))

new RGBELoader().load(HDRI_URL, hdr => {
  hdr.mapping = THREE.EquirectangularReflectionMapping
  scene.environment = hdr
  scene.environmentIntensity = Number(q.get('env') ?? 0.4)
  scene.environmentRotation.y = scene.backgroundRotation.y = Number(q.get('rot') ?? 2.2)
})

// warm key from the low sun / city glow, cool fill from the sky (f7: amber against blue)
const key = new THREE.DirectionalLight('#ffa860', 2.4); key.position.set(-20, 6, 14); scene.add(key)
const rim = new THREE.DirectionalLight('#7f9cff', 0.6); rim.position.set(15, 20, -20); scene.add(rim)

// --- wavy slab stack with glass core (tower body sample) ---
function wavyShape(r: number, amp: number, lobes: number, phase: number) {
  const s = new THREE.Shape()
  for (let i = 0; i <= 96; i++) {
    const t = (i / 96) * Math.PI * 2
    const rr = r + amp * Math.sin(lobes * t + phase)
    const p = [Math.cos(t) * rr * 1.3, Math.sin(t) * rr]
    i ? s.lineTo(p[0], p[1]) : s.moveTo(p[0], p[1])
  }
  return s
}
const tower = new THREE.Group()
for (let i = 0; i < 18; i++) {
  const y = i * 0.75
  const slab = new THREE.Mesh(new THREE.ExtrudeGeometry(wavyShape(3.2, 0.35, 5, i * 0.12), { depth: 0.18, bevelEnabled: true, bevelSize: 0.06, bevelThickness: 0.05, bevelSegments: 2, curveSegments: 96 }), M.slab_white)
  slab.rotation.x = -Math.PI / 2; slab.position.y = y; tower.add(slab)
  const core = new THREE.Mesh(new THREE.CylinderGeometry(2.7, 2.7, 0.57, 64, 1, true), (i * 7) % 5 === 0 ? M.glass_lit : M.glass_navy)
  core.scale.x = 1.3; core.position.y = y + 0.18 + 0.285; tower.add(core)
}
tower.position.set(-4, 0, 0); samples.add(tower)

// --- flat bronze strap sweeping round the stack ---
const strapCurve = new THREE.CatmullRomCurve3([
  new THREE.Vector3(-9, 0.5, 4), new THREE.Vector3(-4, 4, 5.4), new THREE.Vector3(1, 8, 3.2), new THREE.Vector3(1.6, 12, -1), new THREE.Vector3(-2, 14.5, -4),
])
const strapShape = new THREE.Shape(); strapShape.moveTo(-0.08, -0.45); strapShape.lineTo(0.08, -0.45); strapShape.lineTo(0.08, 0.45); strapShape.lineTo(-0.08, 0.45)
samples.add(new THREE.Mesh(new THREE.ExtrudeGeometry(strapShape, { steps: 200, bevelEnabled: false, extrudePath: strapCurve }), M.bronze))

// --- podium screen panel + lobby glass ---
const panel = new THREE.Mesh(new THREE.BoxGeometry(6, 3, 0.15), M.podium_screen); panel.position.set(7, 1.5, 4); panel.rotation.y = -0.5; samples.add(panel)
const lobby = new THREE.Mesh(new THREE.BoxGeometry(4, 2.4, 0.1), M.lobby_glass); lobby.position.set(9.5, 1.2, -1.5); lobby.rotation.y = -0.9; samples.add(lobby)

// --- pool ---
const pool = new THREE.Mesh(new THREE.CircleGeometry(3, 64), M.pool); pool.scale.y = 0.6; pool.rotation.x = -Math.PI / 2; pool.position.set(5, 0.02, 9); samples.add(pool)
const ground = new THREE.Mesh(new THREE.PlaneGeometry(120, 120), M.ground); ground.rotation.x = -Math.PI / 2; scene.add(ground)

// --- post: bloom + AgX/ACES tone mapping ---
const composer = new EffectComposer(renderer, { frameBufferType: THREE.HalfFloatType, multisampling: 4 })
composer.addPass(new RenderPass(scene, camera))
const bloom = new BloomEffect({ mipmapBlur: true, intensity: 0.9, luminanceThreshold: 0.85, luminanceSmoothing: 0.2 })
const tm = new ToneMappingEffect({ mode: q.get('tm') !== 'agx' ? ToneMappingMode.ACES_FILMIC : ToneMappingMode.AGX })
const exposureFx = new Effect('Exposure',
  'uniform float exposure;\nvoid mainImage(const in vec4 inputColor, const in vec2 uv, out vec4 outputColor) { outputColor = vec4(inputColor.rgb * exposure, inputColor.a); }',
  { uniforms: new Map([['exposure', exposureU]]) })
composer.addPass(new EffectPass(camera, exposureFx, bloom, tm))

addEventListener('resize', () => { camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); renderer.setSize(innerWidth, innerHeight); composer.setSize(innerWidth, innerHeight) })

const fpsEl = document.getElementById('fps')!
let frames = 0, last = performance.now()
;(window as any).__fps = 0
renderer.setAnimationLoop(() => {
  const t = performance.now()
  lookTime.value = t / 1000
  ;(M.pool as THREE.MeshPhysicalMaterial).normalMap!.offset.set(t * 0.00002, t * 0.000013)
  composer.render()
  frames++
  if (t - last > 1000) { (window as any).__fps = Math.round(frames * 1000 / (t - last)); fpsEl.textContent = (window as any).__fps + ' fps'; frames = 0; last = t }
})

// Frame-cost benchmark independent of rAF throttling (a hidden pane throttles rAF to ~1 fps):
// await __bench(60, 1920, 1080, 1) -> ms per frame, measured with a GPU sync (readPixels) per frame.
;(window as any).__bench = async (n = 60, w = innerWidth, h = innerHeight, pr = renderer.getPixelRatio()) => {
  renderer.setPixelRatio(pr); renderer.setSize(w, h, false); composer.setSize(w, h)
  camera.aspect = w / h; camera.updateProjectionMatrix()
  const gl = renderer.getContext(), px = new Uint8Array(4)
  for (let i = 0; i < 5; i++) composer.render()
  gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px)
  const t0 = performance.now()
  for (let i = 0; i < n; i++) { composer.render(); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px) }
  const ms = (performance.now() - t0) / n
  return { w, h, pr, msPerFrame: +ms.toFixed(2), fps: Math.round(1000 / ms), calls: renderer.info.render.calls, tris: renderer.info.render.triangles }
}
