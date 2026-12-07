/**
 * The one Isabella tower for the site: loads the optimised export (blender/export_web.py: Draco,
 * instanced roof garden, baked AO), puts the tower axis at the origin with the ground at y = 0 and the
 * hero face toward +z, swaps in the material library (materials.ts) and sets the dusk look.
 * Used by the hero (mount.ts) and the journey (src/journey/tower.ts).
 */
import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { DRACOLoader } from 'three/examples/jsm/loaders/DRACOLoader.js'
import { RGBELoader } from 'three/examples/jsm/loaders/RGBELoader.js'
import { createMaterials, applyMaterials, lookNight, HDRI_URL } from './materials'

export const TOWER = {
  desktop: './assets/3d/web/tower_desktop.glb',
  mobile: './assets/3d/web/tower_mobile.glb',
  /** which side faces the viewer: the f2 street-level dusk render's azimuth in the export (deg, 0 = +z) */
  frontAz: 230,
  /** f2 (street-level dusk): navy glass with some rooms lit; 1 = night */
  night: 0,
  /** dusk HDRI: reflections and soft fill only; the warm key and cool rim do the shaping */
  env: { intensity: 0.4, rotation: 2.2 },
  key: { color: '#ffa860', intensity: 2.4, dir: [-20, 6, 14] as const },
  rim: { color: '#7f9cff', intensity: 0.6, dir: [15, 20, -20] as const },
  /** ACES exposure the material library was tuned at (lookdev f2) */
  exposure: 0.92,
}

export type Tower = {
  root: THREE.Group
  /** crown top above the ground, metres */
  height: number
  /** distance from the axis to the tower's front face (+z), metres */
  frontRadius: number
  /** height of the lowest floor slab, metres (floor lines are measured from it) */
  floorBase: number
  /** the site's ground extent around the axis (x, z half sizes), metres */
  groundHalf: THREE.Vector2
}

export async function loadTower(mobile: boolean): Promise<Tower> {
  const draco = new DRACOLoader().setDecoderPath('./draco/')
  const gltf = await new GLTFLoader().setDRACOLoader(draco).loadAsync(mobile ? TOWER.mobile : TOWER.desktop)
  const model = gltf.scene
  model.updateMatrixWorld(true)
  // the tower axis is the centre of the slab stack, not of the site
  const slabs = model.getObjectByName('slab_00') ?? model
  const axis = new THREE.Box3().setFromObject(slabs).getCenter(new THREE.Vector3())
  const all = new THREE.Box3().setFromObject(model)
  model.position.set(-axis.x, -all.min.y, -axis.z)
  const root = new THREE.Group()
  root.name = 'isabella'
  root.rotation.y = (-TOWER.frontAz * Math.PI) / 180
  root.add(model)
  root.updateMatrixWorld(true)
  applyMaterials(root, createMaterials()) // after placing: some shaders take world-space positions
  lookNight.value = TOWER.night

  const box = new THREE.Box3().setFromObject(root)
  const body = new THREE.Box3()
  for (const n of ['slab_00', 'web_bronze', 'web_glass_navy']) {
    const o = root.getObjectByName(n)
    if (o) body.union(new THREE.Box3().setFromObject(o))
  }
  const ground = new THREE.Box3()
  root.traverse((o) => {
    if (/^web_(asphalt|pavement)/.test(o.name)) ground.union(new THREE.Box3().setFromObject(o))
  })
  return {
    root,
    height: box.max.y,
    floorBase: slabs === model ? 0 : new THREE.Box3().setFromObject(root.getObjectByName('slab_00')!).min.y,
    frontRadius: body.isEmpty() ? 30 : body.max.z,
    groundHalf: ground.isEmpty()
      ? new THREE.Vector2(80, 80)
      : new THREE.Vector2(Math.max(-ground.min.x, ground.max.x), Math.max(-ground.min.z, ground.max.z)),
  }
}

/** Dusk light rig + HDRI reflections, turned with the tower so the light stays where it was tuned. */
export function addLook(scene: THREE.Scene, onReady?: () => void) {
  const turn = (-TOWER.frontAz * Math.PI) / 180
  const dir = (d: readonly number[]) => new THREE.Vector3(d[0], d[1], d[2]).applyAxisAngle(new THREE.Vector3(0, 1, 0), turn).multiplyScalar(20)
  const key = new THREE.DirectionalLight(TOWER.key.color, TOWER.key.intensity)
  key.position.copy(dir(TOWER.key.dir))
  const rim = new THREE.DirectionalLight(TOWER.rim.color, TOWER.rim.intensity)
  rim.position.copy(dir(TOWER.rim.dir))
  scene.add(key, rim)
  new RGBELoader().load(HDRI_URL, (hdr) => {
    hdr.mapping = THREE.EquirectangularReflectionMapping
    scene.environment = hdr
    scene.environmentIntensity = TOWER.env.intensity
    scene.environmentRotation.y = TOWER.env.rotation + turn
    onReady?.()
  })
  return { key, rim }
}
