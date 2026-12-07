/**
 * The live 3D part of the journey: the tower and a camera that flies around it.
 *
 * The model and its look come from the shared loader (src/hero3d/tower.ts), so the journey and the hero
 * show the same building; this module only adds the scroll-driven camera.
 */
import * as THREE from 'three'
import { type CamKey } from './shots'
import { loadTower, addLook, TOWER } from '../hero3d/tower'

/** full-frame (36 × 24 mm) focal length → vertical field of view */
export const mmToFov = (mm: number) => (2 * Math.atan(12 / mm) * 180) / Math.PI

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
  renderer.toneMapping = THREE.ACESFilmicToneMapping
  renderer.toneMappingExposure = TOWER.exposure

  const scene = new THREE.Scene()
  scene.fog = new THREE.Fog('#1b2440', 900, 2600)
  addLook(scene)

  const camera = new THREE.PerspectiveCamera(40, 1, 0.5, 6000)

  const tower = await loadTower(mobile)
  scene.add(tower.root)
  const gltf = { scene: tower.root, animations: [] as THREE.AnimationClip[], cameras: [] as THREE.Camera[] }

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
