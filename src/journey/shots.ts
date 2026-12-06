/**
 * The camera journey: every beat of the flight, in order.
 *
 * The pill shows four chapters; each chapter holds one or more beats. Scroll length of a beat is `vh`
 * (screen heights). A beat is either:
 *  - live:   the GLB tower in three.js. The camera follows the GLB's own animated camera named `cam`
 *            when the model has one (Part B of docs/camera-journey-plan.md), otherwise the `keys` below.
 *  - frames: a scrubbed clip. `video` (encoded with a keyframe on every frame) when it exists,
 *            otherwise `stills` (brochure renders) as placeholders with a slow push between them.
 *
 * When the 3D session delivers, change only this file: model path, camera names, video paths.
 */

export type Vec3 = [number, number, number]
export type CamKey = { pos: Vec3; look: Vec3; mm: number }
export type Still = { src: string; from?: [number, number, number]; to?: [number, number, number] } // [scale, x, y] (x/y −1..1)

export type Beat = {
  id: string
  chapter: number
  kicker: string
  label: string
  /** big line in the middle of the screen; empty for none */
  headline?: string
  sub?: string
  vh: number
  /** level counter [from, to]; null shows "—" */
  level: [number, number] | null
  levelNote?: string
  kind: 'live' | 'frames'
  cam?: string
  keys?: CamKey[]
  video?: { src: string; mobile?: string }
  stills?: Still[]
  /** compass heading in degrees for frames beats (live beats use the camera) */
  heading?: number
  /** show the Reserve call to action at the end of this beat */
  cta?: boolean
}

export const CHAPTERS = ['Approach', 'Arrival', 'Façade', 'Residences']

export const MODEL = {
  /** swap to isabella_v4.glb when the new tower lands */
  desktop: './models/isabella_v3.glb',
  mobile: './models/isabella_v3.glb',
  lightmaps: './models/lightmaps/lightmaps.json',
  height: 196,
}

const A = './assets/'

/*
 * Placeholder camera paths for the v3 tower (axis at the origin, front faces +z, ground y = 0, top ≈ 196 m).
 * Consecutive live beats share their joining key so the flight never jumps.
 */
const K = {
  sea: { pos: [-120, 300, 1150], look: [0, 110, 0], mm: 35 },
  bay: { pos: [-40, 150, 620], look: [0, 100, 0], mm: 35 },
  near: { pos: [40, 60, 330], look: [0, 80, 0], mm: 35 },
  palms: { pos: [30, 10, 170], look: [0, 30, 0], mm: 35 },
  door: { pos: [0, 1.7, 78], look: [0, 12, 0], mm: 35 },
  doorUp: { pos: [0, 2.2, 70], look: [0, 60, 0], mm: 35 },
  podium: { pos: [18, 26, 92], look: [0, 22, 20], mm: 35 },
  band: { pos: [26, 80, 82], look: [0, 92, 0], mm: 50 },
  window: { pos: [6, 112, 50], look: [0, 112, 0], mm: 50 },
  terrace: { pos: [30, 130, 70], look: [0, 175, 0], mm: 35 },
  crown: { pos: [10, 236, 70], look: [0, 192, 0], mm: 35 },
  over: { pos: [-60, 260, 260], look: [0, 150, 0], mm: 35 },
  wide: { pos: [-30, 70, 760], look: [0, 98, 0], mm: 35 },
} satisfies Record<string, CamKey>

/*
 * For now every beat plays the new façade renders (Facade design.pdf, in public/journey/) as a scrubbed sequence:
 * slow pans across tall renders read as the camera rising, small scale changes as pushing in.
 * [scale, x, y]: y −1 shows the bottom of the picture, +1 the top. The `keys` are kept for when the new
 * tower GLB lands: switch a beat to kind 'live' and its camera path takes over.
 */
const F = (n: string) => `./journey/facade-${n}.jpg`

export const BEATS: Beat[] = [
  {
    id: '01', chapter: 0, kicker: 'Aerial', label: 'The approach', vh: 260,
    headline: 'Where Lagos meets the Atlantic.', sub: 'A Sujimoto landmark · Lagos',
    level: null, levelNote: 'Descending',
    kind: 'frames', heading: 20, cam: 'CAM_01_approach', keys: [K.sea, K.bay, K.near],
    stills: [
      { src: F('02'), from: [1.0, 0, 0.3], to: [1.18, 0.05, 0.1] },
      { src: F('03'), from: [1.08, 0, 0.2], to: [1.22, 0, 0] },
      { src: F('04'), from: [1.0, 0, -0.1], to: [1.06, 0, 0.35] },
    ],
  },
  {
    id: '02', chapter: 1, kicker: 'Ground', label: 'The arrival', vh: 200,
    headline: 'You arrive to the sound of water.', sub: 'The water display entrance',
    level: [0, 0], levelNote: 'Street',
    kind: 'frames', heading: 10, cam: 'CAM_02_arrival', keys: [K.near, K.palms, K.door],
    stills: [
      { src: F('12'), from: [1.0, 0, 0.2], to: [1.16, 0, -0.3] },
      { src: F('13'), from: [1.0, 0, -0.6], to: [1.1, 0, -0.2] },
    ],
  },
  {
    id: '02b', chapter: 1, kicker: 'Ground', label: 'The address', vh: 110,
    headline: 'A name Lagos will never forget.',
    level: [0, 0], levelNote: 'Entrance',
    kind: 'frames', heading: 0, keys: [K.door, K.doorUp],
    stills: [{ src: F('01'), from: [1.0, 0, -1], to: [1.04, 0, 0.1] }],
  },
  {
    id: '03a', chapter: 2, kicker: 'Podium', label: 'The pool deck', vh: 170,
    headline: 'Water, palms, and the city going gold.',
    level: [0, 7], levelNote: 'Podium roof',
    kind: 'frames', heading: 300, cam: 'CAM_03_facade', keys: [K.doorUp, K.podium, K.band],
    stills: [
      { src: F('10'), from: [1.02, -0.4, 0], to: [1.16, 0.3, 0] },
      { src: F('11'), from: [1.04, 0.3, 0], to: [1.18, -0.2, 0] },
      { src: F('09'), from: [1.0, 0.6, 0], to: [1.12, -0.5, 0] },
    ],
  },
  {
    id: '03b', chapter: 2, kicker: 'Aerial', label: 'The façade', vh: 190,
    headline: 'Fifty-five storeys, above the noise.', sub: 'The architecture',
    level: [7, 38], levelNote: 'Rising',
    kind: 'frames', heading: 340, keys: [K.band, K.window],
    stills: [
      { src: F('07'), from: [1.0, 0, -1], to: [1.04, 0, 0.6] },
      { src: F('00'), from: [1.0, 0, -0.2], to: [1.08, 0, 0.5] },
    ],
  },
  {
    id: '04a', chapter: 3, kicker: 'Inside', label: 'The residences', vh: 260,
    headline: 'A key for every ambition.', sub: 'Living · bedroom · the view',
    level: [38, 38], levelNote: 'Residence',
    kind: 'frames', heading: 200,
    // video: { src: './journey/04a.webm', mobile: './journey/04a-m.webm' },
    stills: [
      { src: A + 'da8544351ad71af790c5542db3f9833b.webp', from: [1.04, 0, 0], to: [1.16, 0.06, 0] },
      { src: A + 'fc3f6f553e00971da086696a28c8334b.jpg', from: [1.04, -0.05, 0], to: [1.18, 0.05, -0.02] },
      { src: A + 'cf51d5ff04480e9467f96bc57be40ff8.webp', from: [1.05, 0, 0], to: [1.15, -0.04, 0] },
    ],
  },
  {
    id: '04b', chapter: 3, kicker: 'Level 40', label: 'The sky terrace', vh: 180,
    headline: 'The sky residences.', sub: 'Sky pool and sky bar',
    level: [40, 40], levelNote: 'Sky terrace',
    kind: 'frames', heading: 250,
    // video: { src: './journey/04b.webm', mobile: './journey/04b-m.webm' },
    stills: [
      { src: F('08'), from: [1.02, -0.2, 0], to: [1.18, 0.2, 0] },
      { src: A + 'e8e8c7c7391d2b9277ea23d42485a668.webp', from: [1.03, 0, 0.02], to: [1.18, 0.08, -0.04] },
    ],
  },
  {
    id: '04c', chapter: 3, kicker: 'Aerial', label: 'The crown', vh: 260,
    headline: 'Nigeria’s tallest & most luxurious hotel.', sub: 'Hotel · Residences · Victoria Island',
    level: [40, 55], levelNote: 'Helipad',
    kind: 'frames', heading: 30, cam: 'CAM_04c_helipad', keys: [K.terrace, K.crown, K.over, K.wide], cta: true,
    stills: [
      { src: F('06'), from: [1.0, 0, -0.6], to: [1.08, 0, 0.6] },
      { src: F('05'), from: [1.15, 0, 0.6], to: [1.0, 0, 0] },
      { src: F('00'), from: [1.12, 0, 0.2], to: [1.0, 0, 0.1] },
    ],
  },
]
