// Isabella material library: every look value for the tower lives here, keyed by the Blender
// material names in blender/build_tower.py so a GLB's materials can be swapped by name.
// References (scratchpad extracts): f7 = aerial dusk render (brochure), f2 = street-level dusk
// render, top4 / base5 = physical model photos. Assets and licences: blender/CREDITS.md.
import * as THREE from 'three'

export type MaterialName =
  | 'slab_white_plain' | 'medallion' | 'edge_light' | 'glass_balustrade' | 'interior' | 'mullion' | 'roof_planters' | 'terrace_glass_lit'
  | 'slab_white' | 'glass_navy' | 'glass_lit' | 'bronze'
  | 'podium_screen' | 'lobby_glass' | 'pool' | 'ground' | 'dark_fin'
  | 'green_0' | 'green_1' | 'green_2' | 'green_3' | 'green_4' | 'green_5' | 'green_6'
  | 'lobby_band_lit' | 'terrace_downlight' | 'planting' | 'palm_trunk' | 'deck_light' | 'asphalt' | 'pavement' | 'terrace_soffit' | 'roof_deck' | 'helipad'

export const ASSET_BASE = './assets/3d/'   // relative: the built site also runs under a subpath
export const HDRI_URL = ASSET_BASE + 'hdri/kiara_9_dusk/kiara_9_dusk_1k.hdr'

function tex(loader: THREE.TextureLoader, url: string, repeat: number, srgb = false) {
  const t = loader.load(ASSET_BASE + url)
  t.wrapS = t.wrapT = THREE.RepeatWrapping
  t.repeat.set(repeat, repeat)
  t.anisotropy = 8
  if (srgb) t.colorSpace = THREE.SRGBColorSpace
  return t
}

/** Medallion motif for the podium screens: amber discs on a dark bronze field (emissive map). */
function medallionTexture(): THREE.CanvasTexture {
  const c = document.createElement('canvas'); c.width = c.height = 256
  const g = c.getContext('2d')!
  g.fillStyle = '#000'; g.fillRect(0, 0, 256, 256)
  // base5: one large medallion per bay, concentric rings, backlit through the bronze
  const x = 128, y = 128
  const r = g.createRadialGradient(x, y, 6, x, y, 110)
  r.addColorStop(0, '#fff'); r.addColorStop(0.5, '#d8955a'); r.addColorStop(0.9, '#4a2a12'); r.addColorStop(1, '#000')
  g.fillStyle = r; g.beginPath(); g.arc(x, y, 110, 0, Math.PI * 2); g.fill()
  g.strokeStyle = '#000'
  for (const [rad, w] of [[88, 6], [62, 4], [36, 4]]) { g.lineWidth = w; g.beginPath(); g.arc(x, y, rad, 0, Math.PI * 2); g.stroke() }
  for (let i = 0; i < 12; i++) { const a = i * Math.PI / 6; g.lineWidth = 3; g.beginPath(); g.moveTo(x + Math.cos(a) * 36, y + Math.sin(a) * 36); g.lineTo(x + Math.cos(a) * 88, y + Math.sin(a) * 88); g.stroke() }
  const t = new THREE.CanvasTexture(c)
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace
  return t
}

/** Shared time uniform for animated shader tweaks (pool caustics). Update each frame. */
export const lookTime = { value: 0 }
/** 0 = dusk (f2: navy glass, few rooms lit), 1 = night (f7: most units lit or dim-lit). */
export const lookNight = { value: 1 }

const ROOMS = `
  uniform float uNight;
  vec3 rooms(float minLevel) {
    vec3 N = normalize(vWNrm);
    vec3 V = normalize(cameraPosition - vWPos);
    vec3 T = normalize(vec3(-vWPos.z, 0.0, vWPos.x) + 1e-4);
    vec3 vt = vec3(dot(V, T), V.y, dot(V, N));
    const float K = 6.0, H = 3.5, D = 4.5;
    float W = max(length(vWPos.xz) / K, 1.5);
    float ang = atan(vWPos.z, vWPos.x);
    vec2 g = vec2(ang * K, vWPos.y / H);
    vec2 cell = floor(g), f = fract(g);
    vec3 ro = vec3(f.x * W, f.y * H, 0.0);
    vec3 rd = normalize(vec3(-vt.x, -vt.y, max(vt.z, 0.08)));
    rd.xy += sign(rd.xy + 1e-6) * 1e-4;
    float tx = ((rd.x > 0.0 ? W : 0.0) - ro.x) / rd.x;
    float ty = ((rd.y > 0.0 ? H : 0.0) - ro.y) / rd.y;
    float tz = D / rd.z;
    float t = min(min(tx, ty), tz);
    vec3 q = (ro + rd * t) / vec3(W, H, D);
    float r = h21(cell + 17.0), r2 = h21(cell + 5.3), r3 = h21(cell + 9.7);
    float offCut = mix(0.93, 0.2, uNight);                      // dusk (f2): ~7 % lit, the shaft reads as navy glass; f7 night: ~80 % lit
    float level = max(minLevel, r < offCut ? 0.0 : (r < 0.75 ? 0.16 + 0.12 * r2 : 0.8 + 0.5 * r3));
    level *= mix(0.45, 1.0, uNight);
    vec3 warm = mix(vec3(1.0, 0.42, 0.12), vec3(1.0, 0.8, 0.55), r2 * r2);
    float shade;
    if (t == ty && rd.y > 0.0) shade = 0.5 + 1.6 * exp(-4.0 * length(q.xz - vec2(0.5, 0.55)));   // ceiling + lamp
    else if (t == ty) shade = 0.22 + 0.2 * q.z;                                                // floor
    else if (t == tx) shade = 0.35 + 0.35 * q.y * (1.0 - 0.4 * q.z);                           // side walls
    else {                                                                                     // back wall
      shade = 0.45 + 0.35 * q.y;
      float sofa = step(q.y, 0.22 + 0.1 * r3) * step(0.15 + 0.3 * r2, q.x) * step(q.x, 0.55 + 0.35 * r2);
      float lampPost = step(abs(q.x - (0.1 + 0.8 * r3)), 0.03) * step(q.y, 0.55);
      shade *= 1.0 - 0.8 * max(sofa, lampPost);
    }
    shade *= mix(1.0, 0.65, q.z);
    vec3 col = warm * shade;
    float cw = r3 * 0.5;                                                  // curtains drawn from the sides
    float curtain = max(step(f.x, cw), step(1.0 - cw * 0.5, f.x));
    col = mix(col, warm * (0.45 + 0.1 * sin(f.x * 90.0)) * (0.6 + 0.4 * f.y), curtain * 0.85);
    col *= smoothstep(0.0, 0.03, f.x) * smoothstep(1.0, 0.97, f.x);      // mullion at the party wall
    return col * level;
  }
`

/** Adds world-space position/normal varyings and an extra emissive term to a built-in material. */
function addEmissive(m: THREE.Material, body: string, uniforms: Record<string, THREE.IUniform> = {}, defs = '') {
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, uniforms)
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vWPos;\nvarying vec3 vWNrm;\nvarying vec2 vUv0;')
      .replace('#include <worldpos_vertex>', `#include <worldpos_vertex>
        vec4 wp4 = vec4(transformed, 1.0); vec3 wn = objectNormal;
        #ifdef USE_INSTANCING
          wp4 = instanceMatrix * wp4; wn = mat3(instanceMatrix) * wn;
        #endif
        vWPos = (modelMatrix * wp4).xyz; vWNrm = normalize(mat3(modelMatrix) * wn); vUv0 = uv;`)
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vWPos;\nvarying vec3 vWNrm;\nvarying vec2 vUv0;\nuniform float uTime;\nfloat h21(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }')
      .replace('void main() {', defs + '\nvoid main() {')
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n' + body)
  }
  m.customProgramCacheKey = () => m.name + '_fx'
}

/** Scales the specular from punctual lights (keeps env reflections) and optionally caps the total. The key light's GGX peak on
 *  near-mirror glass blooms into sun-sized blobs that f2/f7 never show. Call after addEmissive. */
function dimDirectSpecular(m: THREE.Material, k: number, cap = 1e4) {
  const prev = m.onBeforeCompile
  m.onBeforeCompile = (sh, r) => {
    prev.call(m, sh, r)
    sh.fragmentShader = sh.fragmentShader
      .replace('vec3 totalSpecular = reflectedLight.directSpecular + reflectedLight.indirectSpecular;', `vec3 totalSpecular = min(reflectedLight.directSpecular * ${k.toFixed(3)} + reflectedLight.indirectSpecular, vec3(${cap.toFixed(2)}));`)
      .replace('( clearcoatSpecularDirect + clearcoatSpecularIndirect )', `min( clearcoatSpecularDirect * ${k.toFixed(3)} + clearcoatSpecularIndirect, vec3(${cap.toFixed(2)}) )`)
  }
}

export function createMaterials(): Record<MaterialName, THREE.Material> {
  const L = new THREE.TextureLoader()

  // f7 balcony bands: warm white, satin, picking up amber from the soffit lights and a cool sky rim.
  // T-010 (round 3): the nose stays warm white, but the deck tops (seen from above in f7) and the
  // soffits (seen from the street in f2) carry most of the slab area, so they are darkened in the
  // shader below; albedo down a step and rougher so the tops stop mirroring the bright sky.
  const slab_white = new THREE.MeshPhysicalMaterial({
    color: '#b9aa90', roughness: 0.72, emissive: '#ffb36a', emissiveIntensity: 1.0, metalness: 0, envMapIntensity: 0.7,
    roughnessMap: tex(L, 'textures/white_plaster/white_plaster_02_rough_512.jpg', 0.5),
    normalMap: tex(L, 'textures/white_plaster/white_plaster_02_nor_gl_512.jpg', 0.5),
    normalScale: new THREE.Vector2(0.15, 0.15),
  })

  // f2 / top4 glazing: deep navy, mirror-like (sky reflections), faint warm interior glow.
  const glass_navy = new THREE.MeshPhysicalMaterial({
    color: '#0a1a3e', roughness: 0.04, metalness: 0.1,   // round 4: f2 / video 5 s glass is deep navy; '#0b1f52' read royal blue, '#08142e' read charcoal
    // T-010: env 3.0 -> 1.6 and clearcoat 1 -> 0.5: at street level the glass mirrored the bright
    // horizon band and read pale blue-grey; f2 glass is deep navy with soft cloud reflections.
    ior: 1.75, specularIntensity: 1, specularColor: new THREE.Color('#8197d8'), envMapIntensity: 1.5,   // round 4: less saturated tint (f2 reflections are slate-grey cloud)   // blue-tinted reflections: the dusk HDRI's pink sky read purple
    clearcoat: 0.5, clearcoatRoughness: 0.03,
    emissive: '#ffffff', emissiveIntensity: 1.0,
  })

  // f7 lit apartments: amber interiors strong enough to cross the bloom threshold.
  const glass_lit = new THREE.MeshStandardMaterial({
    color: '#1a120a', roughness: 0.2, emissive: '#ffffff', emissiveIntensity: 1.0,
  })

  // f7 ribbons and crown: brushed rose-gold bronze with long anisotropic highlights.
  const bronze = new THREE.MeshPhysicalMaterial({
    // T-021: '#c9966b' read pale grey-pink in f2 (a full metal mirrors the cool slate sky, ACES
    // desaturates it). More saturated base and less env so the strap keeps the f7 hue (24.9 deg).
    color: '#d08e58', metalness: 1, roughness: 0.28,   // round 4: f7 / video 9.5 s straps are bright rose-gold; '#c8854f' read chocolate from above
    roughnessMap: tex(L, 'textures/brushed_bronze/Metal009_Roughness_512.jpg', 2),
    normalMap: tex(L, 'textures/brushed_bronze/Metal009_NormalGL_512.jpg', 2),
    normalScale: new THREE.Vector2(0.35, 0.35),
    // anisotropy off: the ribbons export without UVs, and the fallback projection gives degenerate
    // tangents on them; anisotropic GGX then fires inf/NaN-level highlights that bloom into white
    // blobs (f2/f7 look-dev, round 3). The brushed read comes from the Metal009 roughness map.
    anisotropy: 0, anisotropyRotation: 0,
    envMapIntensity: 1.25,   // round 4 (was 0.9: f7 straps too dark). 0.65 left the f7 ribbons chocolate-brown; the f2 glare is handled by the cap below
  })

  // base5 / f2 podium screens: bronze field, circular medallions backlit amber.
  const med = medallionTexture(); med.repeat.set(1, 1)   // modeller UVs: one panel per unit U, V 0..1
  const podium_screen = new THREE.MeshStandardMaterial({
    color: '#8a5a34', metalness: 0.7, roughness: 0.45,
    emissive: '#ffa050', emissiveMap: med, emissiveIntensity: 0.9,
  })
  // base5: the screen reads as fine vertical bronze slats with amber light glowing through.
  addEmissive(podium_screen, `{
    float slat = smoothstep(0.35, 0.5, abs(fract(vUv0.x * 16.0) - 0.5) * 2.0);
    totalEmissiveRadiance = totalEmissiveRadiance * 0.6 + vec3(1.0, 0.55, 0.2) * slat * 0.35;
  }`)

  // f2 lobby: tall glazing glowing warm from inside.
  const lobby_glass = new THREE.MeshPhysicalMaterial({
    color: '#120d08', roughness: 0.08, clearcoat: 1,
    emissive: '#ffa452', emissiveIntensity: 2.0,   // round 4: video 5 s ground floor reads hot amber (was #ffb46a @ 1.4, pale)
  })

  // round 4, video 5 s / 9.5 s and f2: the podium ground floor and top podium floor glow amber
  // through the glazing. lobby_band_lit is the modeller's lit lobby band behind the slats.
  const lobby_band_lit = new THREE.MeshStandardMaterial({ color: '#140c06', roughness: 0.3, emissive: '#ffa24e', emissiveIntensity: 2.2 })
  // f7 / video: terrace downlights are small hot points under the sky-terrace soffit.
  const terrace_downlight = new THREE.MeshBasicMaterial({ color: new THREE.Color('#ffb870').multiplyScalar(5) })

  // f7 pools: turquoise, lit from within, glossy ripples.
  const pool = new THREE.MeshPhysicalMaterial({
    color: '#036a74', roughness: 0.04, metalness: 0, specularIntensity: 0.35, envMapIntensity: 0.35,
    normalMap: tex(L, 'textures/water_normal/waternormals.jpg', 3),
    normalScale: new THREE.Vector2(0.25, 0.25),
    emissive: '#0aa6b4', emissiveIntensity: 0.75,   // round 4: f7 pool is deep turquoise with lit edges; 1.0 read pale cyan
  })

  // base9 / f2 ground-floor fins: dark bronze-grey mullions, low sheen.
  const dark_fin = new THREE.MeshStandardMaterial({ color: '#2a2420', metalness: 0.6, roughness: 0.5 })

  // f7 planting: seven greens from deep shadow to warm uplit fronds (uplights tint them gold).
  const greens = ['#1d2e17', '#25391b', '#2e4420', '#3a4f22', '#475a26', '#56642a', '#6a6e2e'].map((c, i) =>
    new THREE.MeshStandardMaterial({ color: c, roughness: 0.8, emissive: '#ffb050', emissiveIntensity: 0.02 + i * 0.01 }))

  // f7 roof garden and podium palms: deep green, gold-tinted by uplights.
  const planting = new THREE.MeshStandardMaterial({ color: '#2b3d1c', roughness: 0.8, emissive: '#ffa040', emissiveIntensity: 0.04 })
  const palm_trunk = new THREE.MeshStandardMaterial({ color: '#6b5440', roughness: 0.85, emissive: '#ff9a40', emissiveIntensity: 0.08 })
  // f7 deck edge / planter LED lines: small, hot, bloom-friendly.
  const deck_light = new THREE.MeshBasicMaterial({ color: new THREE.Color('#ffb060').multiplyScalar(4) })
  // f7 roof deck: warm travertine-like paving lit from the planters and bollards.
  // round 3: '#b9a58a' read as a pale disc from the f7 camera; f7's deck is mid-dark warm stone.
  // round 4: '#7a6652' still read pale pink on the podium deck and roof in f7.
  const roof_deck = new THREE.MeshStandardMaterial({ color: '#4e4034', roughness: 0.75, emissive: '#ffa860', emissiveIntensity: 1 })
  // paving in 1.2 m slabs, round planter beds (green) each ringed by a warm LED lip, bollard glow
  addEmissive(roof_deck, `{
    vec2 p = vWPos.xz;
    vec2 cell = floor(p / 9.0), f = fract(p / 9.0) - 0.5;
    float bed = 0.0;   // planters are real geometry now (roof_planters)
    float rr = length(f) * 9.0;
    float inBed = bed * (1.0 - smoothstep(2.6, 2.8, rr));
    float lip = bed * (1.0 - smoothstep(0.0, 0.18, abs(rr - 2.85)));
    vec2 tile = abs(fract(p / 1.2) - 0.5);
    float joint = smoothstep(0.47, 0.5, max(tile.x, tile.y));
    diffuseColor.rgb = mix(diffuseColor.rgb * (1.0 - 0.25 * joint), vec3(0.06, 0.1, 0.04), inBed);
    totalEmissiveRadiance *= 0.05 * (1.0 - inBed) + lip * 2.5 + inBed * 0.03;
  }`)
  // f7 terrace soffits: lit plaster, amber.
  const terrace_soffit = new THREE.MeshStandardMaterial({ color: '#e0cdb0', roughness: 0.7, emissive: '#ffa860', emissiveIntensity: 0.45 })
  // f7 streets: dark asphalt, warm pavement.
  const asphalt = new THREE.MeshStandardMaterial({ color: '#16171a', roughness: 0.75 })
  const pavement = new THREE.MeshStandardMaterial({ color: '#3a322b', roughness: 0.85, emissive: '#ff9a50', emissiveIntensity: 0.03 })   // round 4: site_plot read pale pink in f7; f7 plaza is dark warm stone
  // f7 crown-loop landing disc: dark deck, painted ring + H glow, ring of edge-light points.
  // uCenter/uRadius are set per mesh by applyMaterials (object-name override 'helipad_disc').
  const helipad = new THREE.MeshStandardMaterial({ color: '#2a2724', roughness: 0.6, metalness: 0.2, emissive: '#ffb060', emissiveIntensity: 1 })
  const heliU = { uCenter: { value: new THREE.Vector3() }, uRadius: { value: 10 } }
  ;(helipad as any).userData.heli = heliU
  addEmissive(helipad, `{
    vec2 d = vWPos.xz - uCenter.xz;
    float rr = length(d) / uRadius, a = atan(d.y, d.x);
    float top = smoothstep(0.6, 0.9, normalize(vWNrm).y);
    float dots = 0.0;   // edge LEDs are real geometry now (edge_light)
    float ring = (1.0 - smoothstep(0.0, 0.015, abs(rr - 0.55))) * 0.8;
    float side = (1.0 - top) * (0.15 + 0.6 * step(0.5, fract(vWPos.y * 2.0)));
    totalEmissiveRadiance *= top * (dots + ring) + side * 0.3;
  }`, heliU, 'uniform vec3 uCenter; uniform float uRadius;')

  // base5 / f12-f13: medallion discs on the podium screens, rose-gold with a warm halo.
  // round 4: the modeller's podium_slats also use this slot; in f2 they read pale white. Video 9.5 s:
  // slats are warm bronze lit amber from behind, so darker, more saturated base and stronger warm emission.
  const medallion = new THREE.MeshStandardMaterial({ color: '#9a5f32', metalness: 0.85, roughness: 0.35, envMapIntensity: 0.6, emissive: '#ff8a3a', emissiveIntensity: 0.55 })
  // f7 helipad / roof edge LEDs: hot points for bloom.
  const edge_light = new THREE.MeshBasicMaterial({ color: new THREE.Color('#ffc080').multiplyScalar(6) })
  // f2 balcony glass: faint, cool, mostly reflection.
  // T-010: was #9fb4c8 at 0.22 opacity, env 1.5: a grey veil over the lower metre of every floor's glass.
  const glass_balustrade = new THREE.MeshPhysicalMaterial({ color: '#2a3d5c', roughness: 0.05, metalness: 0, transparent: true, opacity: 0.12, envMapIntensity: 0.8, depthWrite: false })
  // f2 / f7 window mullions: dark anodised.
  const mullion = new THREE.MeshStandardMaterial({ color: '#1d1f24', metalness: 0.8, roughness: 0.35 })
  // f7 ceilings of the apartments: glow when the room is lit (same cell hash as the glass rooms).
  const interior = new THREE.MeshStandardMaterial({ color: '#d9c7a8', roughness: 0.8, emissive: '#ffb066', emissiveIntensity: 1 })
  addEmissive(interior, `{
    float ang = atan(vWPos.z, vWPos.x);
    vec2 cell = floor(vec2(ang * 6.0, vWPos.y / 3.5));
    float r = h21(cell + 17.0);
    float offCut = mix(0.93, 0.2, uNight);   // keep in step with ROOMS
    totalEmissiveRadiance *= step(offCut, r) * mix(0.35, 1.4, step(0.7, r)) * mix(0.45, 1.0, uNight);
  }`, { uNight: lookNight }, 'uniform float uNight;')
  // f7 roof planters: cream boxes, green tops, warm LED under the lip.
  const roof_planters = new THREE.MeshStandardMaterial({ color: '#d8c9b0', roughness: 0.6, emissive: '#ffb060', emissiveIntensity: 1 })
  addEmissive(roof_planters, `{
    float ny = normalize(vWNrm).y;
    float top = smoothstep(0.6, 0.9, ny);
    diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.05, 0.09, 0.03), top);
    totalEmissiveRadiance *= (1.0 - top) * 0.08 + smoothstep(-0.3, -0.8, ny) * 0.8;
  }`)

  // f7 site: dark landscaped ground so the tower and lights carry the frame.
  const ground = new THREE.MeshStandardMaterial({ color: '#141a12', roughness: 0.95 })

  // f7 bands: warm LED line on every slab nose, amber spill on the soffit, faint warm wash on top.
  // Other white parts (podium bands, arches, parapets, canopy) share the Blender material but not the
  // slab UV layout, so they get the same surface without the nose-line shader.
  const slab_white_plain = slab_white.clone(); slab_white_plain.emissiveIntensity = 0.02
  addEmissive(slab_white, `{
    // Modeller's slab UVs: U = metres along the edge, V = 0..1 across the nose profile
    // (0.375-0.5 drip-groove underside, 0.5-0.625 outer nose). f7: a thin warm LED line tucked
    // under the nose lip, faint amber spill on the soffit; no glow on top or on the nose face.
    float v = vUv0.y;
    float line = 1.0 - smoothstep(0.0, 0.025, abs(v - 0.47));
    float soffit = step(0.0, v) * (1.0 - step(0.375, v)) * smoothstep(-0.4, -0.9, normalize(vWNrm).y);
    // f7 from above: balcony decks read as shadowed warm stone between bright noses (f7 white-slab
    // fraction 13 %); f2 from below: soffits read dark, so the glass carries the face (f2 glass 57 %).
    float ny = normalize(vWNrm).y;
    float top = smoothstep(0.6, 0.9, ny);
    float under = smoothstep(-0.5, -0.9, ny);
    diffuseColor.rgb *= mix(1.0, 0.34, top) * mix(vec3(1.0), vec3(1.0, 0.88, 0.74), top);
    diffuseColor.rgb *= mix(1.0, 0.42, under);
    totalEmissiveRadiance *= line * 1.6 + soffit * 0.1;
  }`)
  // f7 / f2 lit apartments: fake-depth rooms (interior mapping) behind the glazing. Each unit is a
  // box W x 3.5 x 4.5 m traced along the view ray: ceiling-lamp glow, dim floor, lit side walls,
  // back wall with furniture silhouettes, random curtains; per-unit colour temperature; units are
  // bright (~25 %), dim (~45 %) or off (~30 %). Room grid wraps round the tower axis (world x=z=0).
  addEmissive(glass_navy, 'totalEmissiveRadiance = rooms(0.0) * mix(0.9, 2.4, uNight);'   /* round 4: f7 units glow stronger amber (was 1.8) */, { uNight: lookNight }, ROOMS)
  addEmissive(glass_lit, 'totalEmissiveRadiance = rooms(0.55) * 1.8;', { uNight: lookNight }, ROOMS)
  dimDirectSpecular(glass_navy, 0.06, 0.6);   // cap: the HDRI sun glinted as a blooming streak down the f2 face dimDirectSpecular(glass_lit, 0.06)
  dimDirectSpecular(bronze, 0.4, 1.5)   // f2: warm highlights, but the key's peak and the HDRI sun flared ribbon_Wd into a glare streak
  // f7 pools: lit from within with moving caustic lines.
  addEmissive(pool, `{
    vec2 p = vWPos.xz * 0.9;
    float c = 0.0;
    for (int i = 0; i < 3; i++) {
      float fi = float(i);
      p += vec2(sin(p.y * 1.3 + uTime * 0.7 + fi), cos(p.x * 1.1 - uTime * 0.6 + fi * 1.7)) * 0.45;
      c += pow(1.0 - abs(sin(p.x + p.y * 0.5 + uTime * 0.3)), 6.0);
    }
    totalEmissiveRadiance *= 0.55 + c * 0.9;   // f7: darker water between caustics
  }`, { uTime: lookTime })

  const lib = { lobby_band_lit, terrace_downlight, slab_white_plain, medallion, edge_light, glass_balustrade, mullion, interior, roof_planters, terrace_glass_lit: glass_lit, planting, palm_trunk, deck_light, roof_deck, terrace_soffit, asphalt, pavement, helipad, slab_white, glass_navy, glass_lit, bronze, podium_screen, lobby_glass, pool, ground, dark_fin,
    green_0: greens[0], green_1: greens[1], green_2: greens[2], green_3: greens[3], green_4: greens[4], green_5: greens[5], green_6: greens[6] }
  for (const [k, m] of Object.entries(lib)) m.name = k
  return lib
}

/** Object-name overrides for meshes whose Blender material is a stand-in (ask the modeller to
 *  give these their own material names; until then they are matched here). */
const OBJECT_MATERIALS: Record<string, MaterialName> = { helipad_disc: 'helipad', roof_deck_planting: 'roof_deck', podium_deck_light: 'roof_deck',
  // round 4: the pavilion's domed roof (slab_white in Blender) read as a white sphere from f7; f7's crown top is dark warm deck.
  roof_pavilion_roof: 'roof_deck' }

/** Swap materials on a loaded glTF scene by Blender material name. */
export function applyMaterials(root: THREE.Object3D, lib = createMaterials()) {
  root.traverse(o => {
    const mesh = o as THREE.Mesh
    if (!mesh.isMesh) return
    // normal maps and anisotropy need UVs; script-built Blender meshes often export without them
    // (missing UVs give NaNs that bloom smears over the whole frame). Cheap cylindrical-ish projection.
    const geo = mesh.geometry
    if (!geo.attributes.uv) {
      const pos = geo.attributes.position, uv = new Float32Array(pos.count * 2)
      for (let i = 0; i < pos.count; i++) { uv[i * 2] = (pos.getX(i) + pos.getZ(i)) * 0.25; uv[i * 2 + 1] = pos.getY(i) * 0.25 }
      geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2))
    }
    const byObject = OBJECT_MATERIALS[mesh.name.replace(/_\d+$/, '')] ?? OBJECT_MATERIALS[mesh.name]
    if (byObject && (lib as Record<string, THREE.Material>)[byObject]) {
      const m = (lib as Record<string, THREE.Material>)[byObject]
      const heli = (m.userData as any).heli
      if (heli) {
        geo.computeBoundingBox(); mesh.updateWorldMatrix(true, false)
        const bb = geo.boundingBox!.clone().applyMatrix4(mesh.matrixWorld)
        bb.getCenter(heli.uCenter.value); heli.uRadius.value = Math.max(bb.max.x - bb.min.x, bb.max.z - bb.min.z) / 2
      }
      mesh.material = m
      return
    }
    const isSlab = /^slab_\d+/.test(mesh.name)
    const swap0 = (m: THREE.Material) => (lib as Record<string, THREE.Material>)[m.name.replace(/\.\d+$/, '')] ?? m
    const swap = (m: THREE.Material) => { const r = swap0(m); return r.name === 'slab_white' && !isSlab ? (lib as any).slab_white_plain : r }
    // baked AO (blender/export_web.py): the GLB material carries the per-mesh occlusion map on uv1.
    // The library material is shared, so a baked mesh gets its own copy that keeps the shader hooks.
    const withAo = (orig: THREE.Material) => {
      const r = swap(orig)
      const ao = (orig as THREE.MeshStandardMaterial).aoMap
      if (!ao || r === orig || !('aoMap' in r)) return r
      const c = r.clone() as THREE.MeshStandardMaterial
      c.name = r.name; c.onBeforeCompile = r.onBeforeCompile; c.customProgramCacheKey = r.customProgramCacheKey
      c.aoMap = ao; c.aoMapIntensity = AO.intensity
      return c
    }
    mesh.material = Array.isArray(mesh.material) ? mesh.material.map(withAo) : withAo(mesh.material)
  })
  return lib
}

/** Strength of the baked ambient occlusion (it only darkens ambient / environment light). */
export const AO = { intensity: 1.0 }
