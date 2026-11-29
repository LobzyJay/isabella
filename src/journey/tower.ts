/**
 * The live 3D part of the journey: the GLB tower and a camera that flies around it.
 *
 * Deliberately separate from src/hero3d/mount.ts (that one frames the tower inside the design's hero box).
 * Look values follow the v3 handoff: blue-hour reflections, baked lightmaps, quiet direct light, no glow.
 */
import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { DRACOLoader } from 'three/examples/jsm/loaders/DRACOLoader.js'
import { MODEL, type CamKey } from './shots'

const LOOK = {
  exposure: 0.62,
  envIntensity: 2.1,
  lightmapGain: 0.85,
  emissive: { LED_Amber: 3, Soffit_Amber: 2.2, Interior_Ceiling: 4, Interior_Wall: 1.1, PartyWall: 0.8, Lobby_Interior: 2.5 } as Record<string, number>,
  ledColor: [1, 0.55, 0.2] as [number, number, number],
  glass: { opacity: 0.58, railOpacity: 0.18, roughness: 0.05, color: '#8fb0f0' },
}

/** full-frame (36 × 24 mm) focal length → vertical field of view */
export const mmToFov = (mm: number) => (2 * Math.atan(12 / mm) * 180) / Math.PI

function blueHourEnv() {
  const c = document.createElement('canvas')
  c.width = 512
  c.height = 256
  const g = c.getContext('2d')!
  const grad = g.createLinearGradient(0, 0, 0, 256)
  grad.addColorStop(0, '#0d2a6b')
  grad.addColorStop(0.35, '#1f4a99')
  grad.addColorStop(0.49, '#6f8fca')
  grad.addColorStop(0.5, '#3a3d52')
  grad.addColorStop(1, '#0e0c10')
  g.fillStyle = grad
  g.fillRect(0, 0, 512, 256)
  const t = new THREE.CanvasTexture(c)
  t.mapping = THREE.EquirectangularReflectionMapping
  t.colorSpace = THREE.SRGBColorSpace
  return t
}

export type TowerView = {
  /** place the camera for beat `name` at progress t (0..1); falls back to the keys when the GLB has no such camera */
  setCamera(name: string | undefined, keys: CamKey[] | undefined, t: number): void
  render(): void
  resize(w: number, h: number): void
  /** camera heading in degrees (0 = looking north / −z) for the compass */
  heading(): number
  /** names of animated cameras found in the GLB */
  cameras: string[]
}

export async function createTower(canvas: HTMLCanvasElement, mobile: boolean): Promise<TowerView> {
  const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true, powerPreference: 'high-performance' })
  renderer.setClearColor(0x000000, 0)
  renderer.setPixelRatio(Math.min(mobile ? 1.5 : 2, devicePixelRatio))
  renderer.toneMapping = THREE.NeutralToneMapping
  renderer.toneMappingExposure = LOOK.exposure

  const scene = new THREE.Scene()
  const pmrem = new THREE.PMREMGenerator(renderer)
  scene.environment = pmrem.fromEquirectangular(blueHourEnv()).texture
  scene.environmentIntensity = LOOK.envIntensity
  scene.fog = new THREE.Fog('#1b2440', 900, 2600)
  const key = new THREE.DirectionalLight('#ffd6a8', 1.2)
  key.position.set(-220, 180, 300)
  const fill = new THREE.HemisphereLight('#7d8fc4', '#2a1d14', 0.35)
  scene.add(key, fill)

  const camera = new THREE.PerspectiveCamera(40, 1, 0.5, 6000)

  const draco = new DRACOLoader().setDecoderPath('./draco/')
  const [gltf, lm] = await Promise.all([
    new GLTFLoader().setDRACOLoader(draco).loadAsync(mobile ? MODEL.mobile : MODEL.desktop),
    fetch(MODEL.lightmaps).then((r) => (r.ok ? r.json() : null)).catch(() => null),
  ])

  // baked lighting: LM_* parts get their lightmap on the second UV set
  if (lm) {
    const tl = new THREE.TextureLoader()
    const tex = new Map<string, THREE.Texture>()
    const done = new Set<THREE.Material>()
    gltf.scene.traverse((o) => {
      const m = o as THREE.Mesh
      if (!m.isMesh || !m.geometry.attributes.uv1) return
      const k = Object.keys(lm).find((n) => m.name === n || m.parent?.name === n)
      if (!k) return
      const e = lm[k] as { file: string; lightMapIntensity: number }
      if (!tex.has(e.file)) {
        const t = tl.load('./models/' + e.file)
        t.flipY = false
        t.colorSpace = THREE.SRGBColorSpace
        t.channel = 1
        tex.set(e.file, t)
      }
      const mats = (Array.isArray(m.material) ? m.material : [m.material]).map((mat) => {
        const c = mat.clone() as THREE.MeshStandardMaterial
        c.name = mat.name
        c.lightMap = tex.get(e.file)!
        c.lightMapIntensity = e.lightMapIntensity * LOOK.lightmapGain
        if (c.name.startsWith('Fascia')) c.emissiveIntensity = 0
        done.add(c)
        return c
      })
      m.material = Array.isArray(m.material) ? mats : mats[0]
    })
    if (done.size) {
      key.intensity = 0.25
      fill.intensity = 0.1
    }
  }

  gltf.scene.traverse((o) => {
    const m = o as THREE.Mesh
    if (!m.isMesh) return
    for (const mat of (Array.isArray(m.material) ? m.material : [m.material]) as THREE.MeshPhysicalMaterial[]) {
      const name = mat.name || ''
      const k = Object.entries(LOOK.emissive).find(([n]) => name.startsWith(n))?.[1]
      if (k !== undefined && 'emissiveIntensity' in mat) mat.emissiveIntensity = k
      if (/^LED/.test(name) && mat.emissive) mat.emissive.setRGB(...LOOK.ledColor)
      if (/^(Glass|RailGlass)/.test(name)) {
        mat.transmission = 0
        mat.transparent = true
        mat.opacity = name.startsWith('Rail') ? LOOK.glass.railOpacity : LOOK.glass.opacity
        mat.depthWrite = false
        mat.roughness = LOOK.glass.roughness
        mat.metalness = 0
        if (name === 'Glass') mat.color.set(LOOK.glass.color)
      }
      if (/^Interior_/.test(name) && m.geometry.attributes.color) {
        // vertex colour drives the room light, not the diffuse
        mat.vertexColors = false
        if (mat.emissive && mat.emissive.getHex() === 0) mat.emissive.setRGB(1, 0.75, 0.45)
      }
    }
  })
  scene.add(gltf.scene)

  // animated cameras from the 3D session (CAM_01_approach …), sampled by scroll
  const mixer = new THREE.AnimationMixer(gltf.scene)
  const clips = new Map<string, { action: THREE.AnimationAction; dur: number; node: THREE.Object3D }>()
  for (const clip of gltf.animations) {
    const node = gltf.scene.getObjectByName(clip.name) ?? gltf.cameras.find((c) => clip.tracks.some((tr) => tr.name.startsWith(c.name + '.')))
    if (!node) continue
    const action = mixer.clipAction(clip)
    action.play()
    action.paused = true
    clips.set(clip.name, { action, dur: clip.duration, node })
  }

  const p = new THREE.Vector3()
  const l = new THREE.Vector3()
  const curves = new Map<CamKey[], { pos: THREE.CatmullRomCurve3; look: THREE.CatmullRomCurve3 }>()
  const curveFor = (keys: CamKey[]) => {
    let c = curves.get(keys)
    if (!c) {
      const v = (a: number[]) => new THREE.Vector3(a[0], a[1], a[2])
      c = {
        pos: new THREE.CatmullRomCurve3(keys.map((k) => v(k.pos)), false, 'centripetal'),
        look: new THREE.CatmullRomCurve3(keys.map((k) => v(k.look)), false, 'centripetal'),
      }
      curves.set(keys, c)
    }
    return c
  }

  return {
    cameras: [...clips.keys()],
    setCamera(name, keys, t) {
      const clip = name ? clips.get(name) : undefined
      if (clip) {
        clip.action.time = t * clip.dur
        mixer.update(0)
        clip.node.updateWorldMatrix(true, false)
        clip.node.matrixWorld.decompose(camera.position, camera.quaternion, p)
        // glTF cameras look down their −z, like three's
        const src = (clip.node as THREE.PerspectiveCamera).isPerspectiveCamera ? (clip.node as THREE.PerspectiveCamera) : (clip.node.children.find((c) => (c as THREE.PerspectiveCamera).isPerspectiveCamera) as THREE.PerspectiveCamera | undefined)
        if (src) camera.fov = src.fov
      } else if (keys && keys.length) {
        if (keys.length === 1) {
          p.fromArray(keys[0].pos)
          l.fromArray(keys[0].look)
        } else {
          const c = curveFor(keys)
          c.pos.getPoint(t, p)
          c.look.getPoint(t, l)
        }
        camera.position.copy(p)
        camera.lookAt(l)
        // focal length eases across the keys
        const f = t * (keys.length - 1)
        const i = Math.min(keys.length - 2, Math.floor(f))
        const mm = keys.length === 1 ? keys[0].mm : THREE.MathUtils.lerp(keys[i].mm, keys[i + 1].mm, f - i)
        camera.fov = mmToFov(mm)
      }
      camera.updateProjectionMatrix()
    },
    render() {
      renderer.render(scene, camera)
    },
    resize(w, h) {
      renderer.setSize(w, h, false)
      camera.aspect = w / h
      camera.updateProjectionMatrix()
    },
    heading() {
      const d = new THREE.Vector3()
      camera.getWorldDirection(d)
      return (Math.atan2(d.x, -d.z) * 180) / Math.PI
    },
  }
}
