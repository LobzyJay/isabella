/**
 * 2.5D shot: one render + its depth map, drawn on a full-screen quad with ray-marched parallax
 * (steep parallax: march from near to far until the ray meets the depth surface), so near things
 * slide over far things without the smearing a displaced mesh gives at edges.
 *
 * Live touches done in the shader: pool water (found by its turquoise colour) ripples and glints,
 * a warm grade, a vignette and a few drifting dust specks.
 */
import * as THREE from 'three'

export type CamState = {
  /** parallax shift of the camera (screen fraction); near things move by this much more than far ones */
  shift: [number, number]
  /** where the frame looks in the picture, −1..1 of the spare room (0 = centre) */
  pan: [number, number]
  /** overall zoom (1 = picture just covers the screen) */
  zoom: number
  /** perspective push: near things grow faster than far ones */
  dolly: number
}

export type ShotDef = {
  image: string
  depth: string
  /** how strong depth reads (0.1 subtle … 0.35 strong) */
  height: number
  /** depth (0 far … 1 near) that stays put while the camera moves */
  focus: number
  water?: number
  /** 0 = colours exactly as the render, 1 = full house grade */
  grade?: number
  /** 0..1 push a daytime render toward sunset */
  warm?: number
  /** ease: how the segment arriving at this key moves (io = ease in and out, the default; in; out; lin) */
  keys: { t: number; cam: CamState; ease?: 'io' | 'in' | 'out' | 'lin' }[]
  /** reveal this shot from a point on screen outward (match cuts), instead of the plain depth dissolve */
  maskFrom?: [number, number]
  /** on a narrow phone screen, pan toward this instead of the authored pan, so the building (not the
   * picture's own midpoint) stays centred; 0 = the picture's centre, found from where the building
   * actually sits in the frame */
  mobilePanX?: number
}

const VERT = /* glsl */ `
varying vec2 vUv;
void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }
`

const FRAG = /* glsl */ `
precision highp float;
varying vec2 vUv;
uniform sampler2D tImg, tDepth;
uniform vec2 uScreen, uImg;           // pixel sizes
uniform vec2 uShift, uPan;
uniform float uZoom, uDolly, uHeight, uFocus, uTime, uWater, uAlpha, uMix, uGrade, uWarm;
uniform vec2 uMaskC;      // screen point the reveal grows from
uniform float uMaskOn;
uniform float uVfx;      // finishing pass: progressive blur, highlight glow, edge fringe, grain (0 = off)
uniform float uMobilePanX; // this shot's own recentring (the source picture isn't centred on the building)

float D(vec2 s) { return texture2D(tDepth, s).r; }

// screen uv → picture uv for a surface at depth h
vec2 project(vec2 p, float h) {
  float sa = uScreen.x / uScreen.y, ia = uImg.x / uImg.y;
  vec2 cover = sa > ia ? vec2(1.0, ia / sa) : vec2(sa / ia, 1.0);   // fraction of the picture visible
  float rel = h - uFocus;
  float z = uZoom * (1.0 + uDolly * rel);
  vec2 q = (p - 0.5 - uShift * rel * uHeight * 4.0) / z;            // centred, shifted, zoomed
  vec2 room = (1.0 - cover / uZoom) * 0.5;                          // spare picture around the frame
  // on a narrow phone screen there's much more spare picture than on desktop, and the authored pan
  // was tuned for a wide screen; fade it out for a per-shot mobile recentring instead, as the screen
  // narrows, so the building itself stays centred rather than the picture's own midpoint
  float mobileT = 1.0 - smoothstep(0.5, 1.0, sa);
  vec2 pan = mix(uPan, vec2(uMobilePanX, uPan.y), mobileT);
  return 0.5 + q * cover + pan * room;
}

vec2 march(vec2 p) {
  const int N = 48;
  vec2 s = project(p, 1.0);
  float prevH = 1.0, prevD = D(s) - 1.0;
  for (int i = 1; i <= N; i++) {
    float h = 1.0 - float(i) / float(N);
    vec2 si = project(p, h);
    float d = D(si) - h;
    if (d >= 0.0) {
      // refine between the last two steps
      float k = prevD / (prevD - d);
      return project(p, mix(prevH, h, clamp(k, 0.0, 1.0)));
    }
    prevH = h; prevD = d; s = si;
  }
  return s;
}

vec3 rgb2hsv(vec3 c) {
  vec4 K = vec4(0.0, -1.0/3.0, 2.0/3.0, -1.0);
  vec4 p = mix(vec4(c.bg, K.wz), vec4(c.gb, K.xy), step(c.b, c.g));
  vec4 q = mix(vec4(p.xyw, c.r), vec4(c.r, p.yzx), step(p.x, c.r));
  float d = q.x - min(q.w, q.y);
  return vec3(abs(q.z + (q.w - q.y) / (6.0 * d + 1e-10)), d / (q.x + 1e-10), q.x);
}
float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f);
  return mix(mix(hash(i), hash(i+vec2(1,0)), f.x), mix(hash(i+vec2(0,1)), hash(i+vec2(1,1)), f.x), f.y); }

vec2 gS;
vec3 shade(vec2 p) {
  vec2 s = march(p);
  gS = s;
  vec3 col = texture2D(tImg, s).rgb;
  if (uVfx > 0.0) {
    // edge colour fringe: red and blue split a touch toward the corners only
    vec2 v = p - 0.5;
    vec2 off = v * dot(v, v) * 2.2 / uImg * uImg.x / 900.0 * uVfx;
    col.r = texture2D(tImg, s + off).r;
    col.b = texture2D(tImg, s - off).b;
  }
  if (uWater > 0.0) {
    vec3 hsv = rgb2hsv(col);
    float m = smoothstep(0.06, 0.02, abs(hsv.x - 0.5)) * smoothstep(0.28, 0.45, hsv.y) * smoothstep(0.3, 0.5, hsv.z) * uWater;
    if (m > 0.001) {
      vec2 w = s * uImg / 18.0;
      vec2 off = vec2(noise(w + uTime * 0.35) - 0.5, noise(w * 1.3 - uTime * 0.3 + 7.0) - 0.5) * 0.004;
      vec3 rip = texture2D(tImg, s + off).rgb;
      float glint = pow(noise(s * uImg / 6.0 + vec2(uTime * 0.6, -uTime * 0.4)), 14.0) * 1.6;
      col = mix(col, rip + glint * vec3(1.0, 0.95, 0.85), m);
    }
  }
  return col;
}

void main() {
  vec3 col = shade(vUv);
  if (uVfx > 0.0) {
    float sa = uScreen.x / uScreen.y, ia = uImg.x / uImg.y;
    vec2 cover = sa > ia ? vec2(1.0, ia / sa) : vec2(sa / ia, 1.0);
    vec2 px = cover / (uZoom * uScreen);   // one screen pixel, in picture uv
    // progressive blur: sharp in the middle, softening toward the top and bottom edges
    float pb = (smoothstep(0.84, 1.0, vUv.y) * 5.0 + smoothstep(0.24, 0.0, vUv.y) * 5.0) * uVfx;
    if (pb > 0.4) {
      vec3 acc = col;
      for (int i = 0; i < 6; i++) {
        float a = float(i) * 1.0472 + 0.3;
        float rr = (i < 3 ? 0.5 : 1.0) * pb;
        acc += texture2D(tImg, gS + vec2(cos(a), sin(a)) * rr * px).rgb;
      }
      col = mix(col, acc / 7.0, smoothstep(0.4, 2.5, pb));
    }
    // highlight glow: only the bright lights bloom, midtones stay clean
    vec3 glow = vec3(0.0);
    for (int i = 0; i < 4; i++) {
      float a = float(i) * 1.5708;
      vec3 c = texture2D(tImg, gS + vec2(cos(a), sin(a)) * 9.0 * px).rgb;
      glow += max(c - 0.72, 0.0);
    }
    col += glow / 4.0 * 0.9 * uVfx;
  }
  // optional light grade (uGrade 0 = the render exactly as delivered)
  float l = dot(col, vec3(0.299, 0.587, 0.114));
  vec3 graded = mix(col * vec3(0.97, 0.99, 1.03), col * vec3(1.03, 1.0, 0.96), smoothstep(0.2, 0.8, l));
  col = mix(col, graded, uGrade);
  // "relight" toward sunset for daytime renders: warm the whole frame, deepen it a touch
  col = mix(col, col * vec3(1.1, 0.97, 0.8) * 0.94 + vec3(0.025, 0.01, 0.0), uWarm);
  // dust specks drifting up
  vec2 g = vUv * vec2(uScreen.x / uScreen.y, 1.0) * 7.0 + vec2(0.0, -uTime * 0.05);
  vec2 cell = floor(g); vec2 f = fract(g) - 0.5;
  float r = hash(cell);
  vec2 c = vec2(hash(cell + 3.1), hash(cell + 7.7)) - 0.5;
  float dust = r > 0.82 ? smoothstep(0.06, 0.0, length(f - c * 0.6)) * (0.25 + 0.25 * sin(uTime * 1.5 + r * 30.0)) : 0.0;
  col += dust * vec3(1.0, 0.85, 0.6) * 0.5;
  // film grain, fine and light
  col += (hash(floor(vUv * uScreen * 0.6) + fract(uTime * 11.3) * 91.0) - 0.5) * 0.028 * uVfx;
  // vignette
  vec2 v = vUv - 0.5;
  col *= 1.0 - dot(v, v) * 0.35;
  // depth dissolve into this shot: the far city arrives first, the near building last, with a soft noisy edge
  float a = uAlpha;
  if (uMix < 0.999) {
    if (uMaskOn > 0.5) {
      // grow outward from the anchor: the matched object changes first, the edges last
      float r = length((vUv - uMaskC) * vec2(uScreen.x / uScreen.y, 1.0)) / 1.05;
      r += (noise(vUv * 7.0) - 0.5) * 0.08 + (texture2D(tDepth, gS).r - 0.5) * 0.06;
      a *= smoothstep(0.0, 1.0, clamp((uMix * 1.3 - r) / 0.3, 0.0, 1.0));
    } else {
      float d = texture2D(tDepth, gS).r + (noise(vUv * 9.0) - 0.5) * 0.18;
      a *= smoothstep(0.0, 1.0, clamp((uMix * 1.5 - d * 0.5) / 0.5 + 0.0, 0.0, 1.0));
    }
  }
  gl_FragColor = vec4(col, a);
}
`

export type Shot = {
  mesh: THREE.Mesh
  set(t: number, time: number, mix: number, extraPan?: number): void
  ready: Promise<void>
}

const lerp = (a: number, b: number, t: number) => a + (b - a) * t
const ease = (t: number) => t * t * (3 - 2 * t)

/** camera state at t, eased between keys */
export function camAt(def: ShotDef, t: number): CamState {
  const k = def.keys
  if (t <= k[0].t) return k[0].cam
  for (let i = 0; i < k.length - 1; i++) {
    const a = k[i], b = k[i + 1]
    if (t <= b.t) {
      const x = (t - a.t) / (b.t - a.t), m = b.ease ?? 'io'
      const u = m === 'lin' ? x : m === 'in' ? x * x : m === 'out' ? 1 - (1 - x) * (1 - x) : ease(x)
      return {
        shift: [lerp(a.cam.shift[0], b.cam.shift[0], u), lerp(a.cam.shift[1], b.cam.shift[1], u)],
        pan: [lerp(a.cam.pan[0], b.cam.pan[0], u), lerp(a.cam.pan[1], b.cam.pan[1], u)],
        zoom: lerp(a.cam.zoom, b.cam.zoom, u),
        dolly: lerp(a.cam.dolly, b.cam.dolly, u),
      }
    }
  }
  return k[k.length - 1].cam
}

export function createShot(def: ShotDef, screen: THREE.Vector2): Shot {
  const tl = new THREE.TextureLoader()
  const uniforms = {
    tImg: { value: null as THREE.Texture | null },
    tDepth: { value: null as THREE.Texture | null },
    uScreen: { value: screen },
    uImg: { value: new THREE.Vector2(1, 1) },
    uShift: { value: new THREE.Vector2() },
    uPan: { value: new THREE.Vector2() },
    uZoom: { value: 1 },
    uDolly: { value: 0 },
    uHeight: { value: def.height },
    uFocus: { value: def.focus },
    uTime: { value: 0 },
    uWater: { value: def.water ?? 0 },
    uAlpha: { value: 1 },
    uMix: { value: 1 },
    uGrade: { value: def.grade ?? 0.35 },
    uWarm: { value: def.warm ?? 0 },
    uMaskC: { value: new THREE.Vector2(0.5, 0.5) },
    uMaskOn: { value: 0 },
    uVfx: { value: new URLSearchParams(location.search).get('vfx') === '0' ? 0 : 1 },
    uMobilePanX: { value: def.mobilePanX ?? 0 },
  }
  // a failed load retries with backoff instead of leaving the shot permanently blank: a transient
  // network hiccup shouldn't cost a chapter its picture for the rest of the session
  const loadOnce = (url: string) =>
    new Promise<THREE.Texture>((res, rej) =>
      tl.load(url, (t) => {
        t.colorSpace = THREE.NoColorSpace // raw values in, raw values out: colours match the render
        t.minFilter = THREE.LinearFilter
        t.generateMipmaps = false
        t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping
        res(t)
      }, undefined, rej),
    )
  const load = async (url: string, attempt = 0): Promise<THREE.Texture> => {
    try {
      return await loadOnce(url)
    } catch (err) {
      if (attempt >= 5) throw err
      await new Promise((r) => setTimeout(r, 500 * (attempt + 1)))
      return load(url, attempt + 1)
    }
  }
  const apply = ([img, dep]: THREE.Texture[]) => {
    uniforms.tImg.value = img
    uniforms.tDepth.value = dep
    const im = img.image as HTMLImageElement
    uniforms.uImg.value.set(im.naturalWidth || im.width, im.naturalHeight || im.height)
  }
  const ready = Promise.all([load(def.image), load(def.depth)]).then(apply)
  const mat = new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: FRAG, uniforms, transparent: true, depthTest: false, depthWrite: false })
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat)
  mesh.frustumCulled = false
  return {
    mesh,
    ready,
    set(t, time, mix, extraPan = 0) {
      const c = camAt(def, t)
      uniforms.uShift.value.set(c.shift[0], c.shift[1])
      uniforms.uPan.value.set(c.pan[0], Math.max(-1, Math.min(1, c.pan[1] + extraPan)))
      uniforms.uZoom.value = c.zoom
      uniforms.uDolly.value = c.dolly
      uniforms.uTime.value = time
      uniforms.uAlpha.value = 1
      uniforms.uMix.value = mix
      if (def.maskFrom) { uniforms.uMaskOn.value = 1; uniforms.uMaskC.value.set(def.maskFrom[0], def.maskFrom[1]) }
      mesh.visible = mix > 0.001
    },
  }
}
