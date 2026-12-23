import * as THREE from 'three'
import { EffectComposer } from '/vendor/postprocessing/EffectComposer.js'
import { RenderPass } from '/vendor/postprocessing/RenderPass.js'
import { UnrealBloomPass } from '/vendor/postprocessing/UnrealBloomPass.js'
import { ShaderPass } from '/vendor/postprocessing/ShaderPass.js'

const { gsap, ScrollTrigger } = window
gsap.registerPlugin(ScrollTrigger); gsap.ticker.lagSmoothing(0)
const $ = id => document.getElementById(id)
const LIGHT = '#ff9a4a', COOL = '#93a4c8', WHITE = '#f3f1ec', FONT = '"Host Grotesk", sans-serif'
const STORY = 114274, MATCH = 114192, SPREAD = 13
const X = { start: -17, window: -10.5, percept: -7.6, meaning: -4, happened: 2, when: 8, gap: 12, lens: 15, retina: 18.6, end: 30 } // places along the tube
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches
const V = (x, y, z) => new THREE.Vector3(x, y, z)

async function api(path, body) {
  const r = await fetch(path, body && { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
  const data = await r.json()
  if (!r.ok) throw new Error(data.error)
  return data
}

/* ---------- the object: a complaint made of layers ---------- */
const W = 3.6, H = 2.25
function plate(w, h, r, hole) {
  const path = (P, w, h, r) => { const p = new P(), x = -w / 2, y = -h / 2
    p.moveTo(x + r, y); p.lineTo(x + w - r, y); p.absarc(x + w - r, y + r, r, -Math.PI / 2, 0); p.lineTo(x + w, y + h - r); p.absarc(x + w - r, y + h - r, r, 0, Math.PI / 2)
    p.lineTo(x + r, y + h); p.absarc(x + r, y + h - r, r, Math.PI / 2, Math.PI); p.lineTo(x, y + r); p.absarc(x + r, y + r, r, Math.PI, Math.PI * 1.5); return p }
  plate.outline ??= (w, h, r) => path(THREE.Shape, w, h, r)
  const shape = path(THREE.Shape, w, h, r)
  if (hole) shape.holes.push(path(THREE.Path, w - hole, h - hole, r * .6))
  return new THREE.ExtrudeGeometry(shape, { depth: .1, bevelSize: .025, bevelOffset: -.025, bevelThickness: .03, bevelSegments: 5, curveSegments: 24 })
}
const solid = plate(W, H, .2), frame = plate(W, H, .2, .2)
const hot = (color, power) => new THREE.Color(color).multiplyScalar(power) // above 1 it glows

/* fine grain, so metal catches light unevenly like the real thing */
const grain = (() => { const c = document.createElement('canvas'); c.width = c.height = 512
  const g = c.getContext('2d'), d = g.createImageData(512, 512)
  for (let i = 0; i < d.data.length; i += 4) { const v = 150 + Math.random() * 105; d.data[i] = d.data[i + 1] = d.data[i + 2] = v; d.data[i + 3] = 255 }
  g.putImageData(d, 0, 0); const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(.9, .9); t.anisotropy = 8; return t })()
const metal = (color, roughness = .42) => new THREE.MeshPhysicalMaterial({ color, metalness: 1, roughness, roughnessMap: grain, bumpMap: grain, bumpScale: .25 })
const graphite = metal('#3b3c41'), titanium = metal('#d2cbc1', .46), steel = metal('#6d7078', .3)
const frosted = new THREE.MeshPhysicalMaterial({ color: '#dfe6f2', transmission: 1, roughness: .34, thickness: .5, ior: 1.45, attenuationColor: '#8fa3c4', attenuationDistance: 2.2, specularIntensity: 1 })

function lettering(text, color, small, back) {
  const c = document.createElement('canvas'); c.width = 1536; c.height = 960
  const g = c.getContext('2d'), pad = 112; if (back) { g.fillStyle = back; g.fillRect(0, 0, c.width, c.height) }
  g.fillStyle = color; g.textBaseline = 'top'
  let y = pad
  if (small) { g.globalAlpha = .8; g.font = `500 52px ${FONT}`; g.fillText(small, pad, y); g.globalAlpha = 1; y += 96 }
  let size = 128, lines
  do { // shrink until it fits
    size -= 6; g.font = `500 ${size}px ${FONT}`; g.letterSpacing = `${-size * .025}px`; lines = ['']
    for (const word of text.split(/\s+/)) { const next = `${lines.at(-1)} ${word}`.trim()
      if (g.measureText(next).width > c.width - pad * 2 && lines.at(-1)) lines.push(word); else lines[lines.length - 1] = next }
  } while (size > 50 && (lines.length * size * 1.08 > c.height - y - pad || lines.some(l => g.measureText(l).width > c.width - pad * 2)))
  lines.forEach((l, i) => g.fillText(l, pad, y + i * size * 1.08))
  const map = new THREE.CanvasTexture(c); map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 16; return map
}
function print(text, color, small) {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(W, H), new THREE.MeshBasicMaterial({ map: lettering(text, color, small), transparent: true, depthWrite: false }))
  m.position.z = .134; return m
}
/* a sheet of black glass set into the metal, with the words lit from behind */
const screens = []
const pane = (() => { const g = new THREE.ShapeGeometry(plate.outline(W - .1, H - .1, .16), 16), p = g.attributes.position, uv = g.attributes.uv
  for (let i = 0; i < p.count; i++) uv.setXY(i, p.getX(i) / W + .5, p.getY(i) / H + .5); return g })()
function screen(text) {
  const g = new THREE.Group(), glass = new THREE.Mesh(pane, new THREE.MeshPhysicalMaterial({ color: '#050506', roughness: .2, clearcoat: .6, clearcoatRoughness: .08, envMapIntensity: .2, emissive: '#ffffff', emissiveIntensity: .92, emissiveMap: lettering(text, WHITE, '', '#000') }))
  screens.push(glass.material); glass.position.z = .1325; g.add(new THREE.Mesh(solid, graphite), glass); return g
}
const halo = (() => { const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d'), r = g.createRadialGradient(128, 128, 0, 128, 128, 128)
  for (const [at, a] of [[0, 1], [.18, .5], [.42, .16], [.7, .035], [1, 0]]) r.addColorStop(at, `rgba(255,255,255,${a})`)
  g.fillStyle = r; g.fillRect(0, 0, 256, 256); return new THREE.CanvasTexture(c) })()

const STEP = .215
const seamShape = new THREE.ExtrudeGeometry(plate.outline(W - .03, H - .03, .19), { depth: .06, bevelEnabled: false, curveSegments: 16 })
function complaint(title, happened, when, gap) {
  const g = new THREE.Group(), core = new THREE.Group()
  const part = (geometry, material, text, ink, small) => { const l = new THREE.Group(); l.add(new THREE.Mesh(geometry, material), print(text, ink, small)); return l }
  // the hidden cause: a lamp in a steel housing
  const lamp = new THREE.MeshBasicMaterial(), ring = (r, w, m) => { const t = new THREE.Mesh(new THREE.TorusGeometry(r, w, 20, 96), m); t.position.z = .06; core.add(t) }
  ring(.92, .085, steel); ring(.74, .022, lamp); ring(.56, .022, lamp); ring(.38, .022, lamp)
  const heart = new THREE.Mesh(new THREE.SphereGeometry(.2, 40, 24), lamp); heart.position.z = .06
  const plateBack = new THREE.Mesh(new THREE.CylinderGeometry(.9, .9, .05, 80), graphite); plateBack.rotation.x = Math.PI / 2; plateBack.position.z = -.02
  const glow = new THREE.Sprite(new THREE.SpriteMaterial({ map: halo, color: LIGHT, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false }))
  const bulb = new THREE.PointLight(LIGHT, 0, 14, 1.6); bulb.position.z = .5
  core.add(heart, plateBack, glow, bulb)
  g.plates = [screen(title), part(solid, titanium, happened, '#0c0b0a', 'What happened'), part(solid, frosted, when, '#ffffff', 'Conditions'), part(frame, graphite, gap, '#c9ccd4', 'Not said'), core]
  // light escaping between the layers, brighter towards the cause
  const seams = [.35, .7, 1.2, 2].map((power, i) => { const m = new THREE.Mesh(seamShape, new THREE.MeshBasicMaterial()); m.position.z = -.075; m.userData.power = power; g.plates[i].add(m); return m })
  g.add(...g.plates); g.open = 0; g.seam = 1; g.lamp = .5; g.burst = 0; g.glow = glow
  g.pose = () => {
    g.plates.forEach((l, i) => { l.position.z = -i * STEP + g.open * (2 - i) * 1.12; l.position.y = -l.peel * 2.9; l.rotation.x = l.peel * .5 })
    seams.forEach(m => { const k = g.seam * m.userData.power * (1 + g.burst * 3); m.visible = k > .02; m.material.color.copy(hot(LIGHT, k * 2.6)) })
    lamp.color.copy(hot('#ffb87a', .12 + g.lamp * 5 + g.burst * 8)); bulb.intensity = g.lamp * 26 + g.burst * 40
    glow.material.opacity = Math.min(1, g.lamp * .55 + g.burst * .5); glow.scale.setScalar(5 + g.lamp * 3 + g.burst * 9)
  }
  g.plates.forEach(l => { l.peel = 0 }); g.pose()
  return g
}

/* ---------- start ---------- */
let renderer, showFound = () => {}
try { renderer = new THREE.WebGLRenderer({ canvas: $('scene'), antialias: false, powerPreference: 'high-performance' }) } catch { document.documentElement.classList.add('flat') }

const [map, story, overview] = await Promise.all([api('/map.json'), api('/api/search', { query: STORY }), api('/api/overview'),
  ...[400, 500].map(w => document.fonts.load(`${w} 40px "Host Grotesk"`).catch(() => {}))])
document.querySelectorAll('.older').forEach(e => { e.textContent = story.older.toLocaleString('en') })
proof(overview)
if (renderer) scene()
setUpSearch()

function scene() {
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05; renderer.transmissionResolutionScale = .75
  const world = new THREE.Scene(), camera = new THREE.PerspectiveCamera(32, 1, .1, 200); world.background = new THREE.Color('#000')

  /* a dark photo studio: a few long softboxes, nothing else */
  const studio = new THREE.Scene(), pm = new THREE.PMREMGenerator(renderer)
  for (const [w, h, x, y, z, color, power] of [[12, .9, 0, 7, 1, '#ffffff', 16], [.7, 9, -8, 1, 3, '#b9cdff', 13], [.45, 9, 8, 0, 1, '#ffffff', 15], [7, .5, 3, -6, 4, '#ffd9b5', 3], [9, 5, 0, 3, 10, '#c9d4ea', .22], [5, 2, -5, 5, -8, '#b9cdff', 5]]) {
    const box = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: hot(color, power), side: THREE.DoubleSide })); box.position.set(x, y, z); box.lookAt(0, 0, 0); studio.add(box) }
  const sheen = (() => { const c = document.createElement('canvas'); c.width = 256; c.height = 256; const g = c.getContext('2d'), r = g.createLinearGradient(0, 0, 200, 256)
    r.addColorStop(0, '#fff'); r.addColorStop(.35, '#777'); r.addColorStop(.75, '#0c0c0c'); r.addColorStop(1, '#000'); g.fillStyle = r; g.fillRect(0, 0, 256, 256); return new THREE.CanvasTexture(c) })()
  for (const [w, h, x, y, z, color, power] of [[9, 8, -8, 0, 8, '#cdd8f0', 2.4], [8, 7, 7, 1, 9, '#dfe4ee', 2.6], [9, 5, 0, 2, 11, '#d6deee', 3]]) {
    const box = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: sheen, color: hot(color, power), side: THREE.DoubleSide })); box.position.set(x, y, z); box.lookAt(0, 0, 0); studio.add(box) }
  world.environment = pm.fromScene(studio, .012).texture

  const at = new Map(map.numbers.map((n, i) => [n, V(...map.places.slice(i * 3, i * 3 + 3)).multiplyScalar(SPREAD)]))

  /* every complaint is one point: first queueing in the tube, at the end spread out by meaning */
  const count = map.numbers.length, start = new Float32Array(count * 3), end = new Float32Array(count * 3), old = new Float32Array(count)
  const between = (a, b) => a + Math.random() * (b - a)
  map.numbers.forEach((n, i) => { end.set(at.get(n).toArray(), i * 3); old[i] = n < STORY ? 1 : 0; start.set([between(X.window + .6, X.meaning - .5), between(-2, 2), between(-2, 2)], i * 3) })
  const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(end, 3)); geo.setAttribute('from', new THREE.BufferAttribute(start, 3)); geo.setAttribute('old', new THREE.BufferAttribute(old, 1))
  geo.setAttribute('shine', new THREE.BufferAttribute(Float32Array.from({ length: count }, () => Math.random() ** 4), 1))
  const dust = new THREE.ShaderMaterial({ transparent: true, blending: THREE.AdditiveBlending, depthWrite: false,
    uniforms: { gather: { value: 0 }, push: { value: 0 }, wall: { value: X.meaning }, fade: { value: 0 }, px: { value: 1 }, ink: { value: hot('#c4d0ea', 1) } },
    vertexShader: `attribute vec3 from; attribute float shine, old; uniform float gather, px, push, wall; varying float far, lit, keep;
      void main() { vec3 q = from; q.x += push * 7.; float hit = smoothstep(wall - .5, wall - .05, q.x); q.x = min(q.x, wall - .05);
        vec4 p = modelViewMatrix * vec4(mix(q, position, gather), 1.); far = mix(0., smoothstep(18., 58., -p.z), gather); lit = shine; keep = mix(old * (1. - hit), 1., gather);
        gl_Position = projectionMatrix * p; gl_PointSize = px * mix(.045, mix(.12, .2, shine), gather) / -p.z; }`,
    fragmentShader: `uniform vec3 ink; uniform float fade; varying float far, lit, keep;
      void main() { float d = length(gl_PointCoord - .5); float a = smoothstep(.5, .1, d); if (a < .01) discard; gl_FragColor = vec4(ink * mix(.5, 2.2, lit * lit), a * fade * keep * mix(1., .14, far));
        #include <colorspace_fragment>
      }` })
  const cloud = new THREE.Points(geo, dust); cloud.frustumCulled = false; world.add(cloud)

  /* lines from a complaint to its ten results */
  function web(from, numbers, color, power) {
    const g = new THREE.Group(), mat = new THREE.MeshBasicMaterial({ color: hot(color, power), transparent: true }), ball = new THREE.SphereGeometry(.15, 20, 14)
    const parts = numbers.map(n => { const to = at.get(n), mid = from.clone().lerp(to, .5); mid.add(mid.clone().sub(from).cross(V(0, 1, 0)).multiplyScalar(.18))
      const tube = new THREE.Mesh(new THREE.TubeGeometry(new THREE.QuadraticBezierCurve3(from, mid, to), 48, .018, 6), mat), dot = new THREE.Mesh(ball, mat); dot.position.copy(to); g.add(tube, dot); return { tube, dot } })
    g.userData = { grow: 0, fade: 1 }
    g.draw = () => { const { grow, fade } = g.userData; g.visible = grow > .001 && fade > .01; mat.opacity = fade
      parts.forEach(({ tube, dot }, i) => { const k = gsap.utils.clamp(0, 1, grow * 1.6 - i * .06), n = tube.geometry.index.count; tube.geometry.setDrawRange(0, Math.floor(k * n / 3) * 3); dot.scale.setScalar(Math.max(.001, gsap.utils.clamp(0, 1, k * 4 - 3))) }) }
    g.free = () => { world.remove(g); mat.dispose(); parts.forEach(p => p.tube.geometry.dispose()) }
    world.add(g); g.draw(); return g
  }

  /* ---------- the machine from the drawing ---------- */
  const tube = new THREE.Group(); world.add(tube)
  const SIDE = 4.7, half = SIDE / 2 - .12, bar = new THREE.CylinderGeometry(.035, .035, 1, 10)
  const rod = (a, b, material, thick = 1) => { const m = new THREE.Mesh(bar, material), d = b.clone().sub(a); m.scale.set(thick, d.length(), thick); m.position.copy(a).addScaledVector(d, .5); m.quaternion.setFromUnitVectors(V(0, 1, 0), d.normalize()); return m }
  for (const y of [-half, half]) for (const z of [-half, half]) tube.add(rod(V(X.window, y, z), V(X.lens, y, z), steel))
  // the window: an open box, as drawn
  const box = new THREE.Group(), e = 2.1; box.position.x = X.window
  for (const a of [-e, e]) for (const b of [-e, e]) box.add(rod(V(-e, a, b), V(e, a, b), titanium, 2.2), rod(V(a, -e, b), V(a, e, b), titanium, 2.2), rod(V(a, b, -e), V(a, b, e), titanium, 2.2))
  tube.add(box)
  const ringFrame = plate(SIDE, SIDE, .3, .5), rim = plate(SIDE - .44, SIDE - .44, .2, .16)
  function filter(x, built = true) {
    const g = new THREE.Group(), f = { glow: .25, group: g }, light = new THREE.MeshBasicMaterial(), glass = new THREE.MeshBasicMaterial({ color: hot(LIGHT, 1), transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide })
    const body = new THREE.Mesh(ringFrame, built ? titanium : graphite); body.scale.z = built ? 3 : .8; body.position.z = built ? -.15 : 0; g.add(body)
    if (built) { const line = new THREE.Mesh(rim, light); line.scale.z = 2.2; line.position.z = -.1; g.add(line, new THREE.Mesh(new THREE.PlaneGeometry(SIDE - .5, SIDE - .5), glass)) }
    g.rotation.y = Math.PI / 2; g.position.x = x; tube.add(g)
    f.draw = () => { light.color.copy(hot(LIGHT, .15 + f.glow * 1.1)); glass.opacity = f.glow * .05 }; f.draw(); return f
  }
  const F = { meaning: filter(X.meaning), happened: filter(X.happened), when: filter(X.when), gap: filter(X.gap, false) }
  // the lens
  const curve = Array.from({ length: 33 }, (_, i) => { const a = i / 32 * Math.PI - Math.PI / 2; return new THREE.Vector2(Math.max(0, Math.cos(a)) * 2.5, Math.sin(a) * .5) })
  const bulge = new THREE.LatheGeometry(curve, 96); bulge.rotateZ(Math.PI / 2)
  const hoop = new THREE.Mesh(new THREE.TorusGeometry(2.55, .1, 24, 128), steel); hoop.rotation.y = Math.PI / 2
  const lens = new THREE.Group(); lens.position.x = X.lens; 
  // real glass draws the whole scene twice, so it is used only close up; from afar a plain shine will do
  const glassLens = new THREE.Mesh(bulge, new THREE.MeshPhysicalMaterial({ color: '#ffffff', transmission: 1, roughness: 0, thickness: 1.5, ior: 1.32, dispersion: 4 }))
  const farLens = new THREE.Mesh(bulge, new THREE.MeshStandardMaterial({ color: '#8fa3c4', metalness: 1, roughness: .15, transparent: true, opacity: .25, depthWrite: false }))
  lens.add(hoop, glassLens, farLens); tube.add(lens)
  // the thinking retina: a chip
  const chip = new THREE.Group(), eye = new THREE.MeshBasicMaterial(), retina = { glow: .2 }
  const body = new THREE.Mesh(plate(3, 3, .2), graphite); body.scale.z = 2.4
  const die = new THREE.Mesh(plate(1.5, 1.5, .1), steel); die.position.z = .3
  const spark = new THREE.Mesh(plate(1.05, 1.05, .08), eye); spark.position.z = .36; chip.add(body, die, spark)
  const pins = new THREE.InstancedMesh(new THREE.BoxGeometry(.12, .42, .07), titanium, 32), m4 = new THREE.Object3D()
  for (let i = 0; i < 32; i++) { const s = i >> 3, k = (i % 8 - 3.5) * .33; m4.position.set(...(s < 2 ? [k, s ? 1.66 : -1.66, .1] : [s === 2 ? 1.66 : -1.66, k, .1])); m4.rotation.z = s < 2 ? 0 : Math.PI / 2; m4.updateMatrix(); pins.setMatrixAt(i, m4.matrix) }
  chip.add(pins); chip.position.x = X.retina + 1.6; chip.rotation.y = -Math.PI / 2 + .75; tube.add(chip)

  /* ---------- the complaints ---------- */
  const first = complaint(story.report.title.trim(), 'A different file opened', 'Lately, from the changed files', 'Which version? Which system?')
  const second = complaint(story.candidates[MATCH].title, 'The wrong file opened', 'Two changed files, Open File in the second', 'How long has it done this?')
  const twin = screen(story.candidates[MATCH].title); world.add(first, second, twin)
  first.position.set(X.start, 0, 0); twin.position.set(X.start + 4.6, 0, -.4); twin.scale.setScalar(.001); second.seam = 0; second.lamp = 0
  const tall = innerWidth < 768, SMALL = .4
  const wall = story.meaning.map((n, i) => { const col = i === 9 ? 0 : i % 3 - 1, row = Math.floor(i / 3)
    const g = n === MATCH ? second : screen(story.candidates[n].title); if (n !== MATCH) world.add(g)
    g.userData = { n, dx: col * 1.55, y: 1.52 - row * 1.01 }; g.position.set(X.meaning - .3, g.userData.y, 0); g.scale.setScalar(.001); return g })
  const finalist = story.judged ? story.judged.order.find(n => n !== MATCH && story.judged.scores[n].join() === story.judged.scores[MATCH].join()) : null
  world.traverse(o => { if (o.material?.emissiveMap) o.material.envMap = world.environment }) // its own copy, so the glass can reflect less than the metal
  screens.slice(2).forEach(m => { m.envMapIntensity = .75 })
  const shock = new THREE.Mesh(new THREE.RingGeometry(.96, 1, 128), new THREE.MeshBasicMaterial({ color: hot(LIGHT, 3), transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide })); world.add(shock)

  /* camera film: glow around bright things, soft dark corners, fine grain */
  const composer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, samples: 4 }))
  const bloom = new UnrealBloomPass(new THREE.Vector2(1, 1), .5, .7, 1), bloomSize = bloom.setSize.bind(bloom)
  bloom.setSize = (w, h) => bloomSize(w * .75, h * .75) // blur needs fewer pixels
  const film = new ShaderPass({ uniforms: { tDiffuse: { value: null }, time: { value: 0 } }, vertexShader: 'varying vec2 v; void main() { v = uv; gl_Position = vec4(position.xy, 0., 1.); }',
    fragmentShader: `uniform sampler2D tDiffuse; uniform float time; varying vec2 v;
      void main() { gl_FragColor = vec4(texture2D(tDiffuse, v).rgb, 1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
        vec3 c = gl_FragColor.rgb; float n = fract(sin(dot(gl_FragCoord.xy + time, vec2(12.9898, 78.233))) * 43758.5453) - .5;
        c *= 1. - .45 * smoothstep(.45, .95, length(v - .5) * 1.25); gl_FragColor = vec4(c + n * .028, 1.); }` })
  composer.addPass(new RenderPass(world, camera)); composer.addPass(bloom); composer.addPass(film)

  /* ---------- the scroll timeline ---------- */
  const h = V(X.end, 0, 0), wide = tall ? 1 : Math.max(1, 1.95 / (innerWidth / innerHeight))
  const C = { x: X.start - 4.2, y: 1.9, z: 7.4, tx: X.start - (tall ? 0 : .5), ty: -.25, tz: 0, side: 0, up: .09, far: tall ? 1.5 : 1 }
  const view = { live: 0, idle: 1, join: 0, spin: -.45, flash: 0, labels: 0, count: story.older }
  const tl = gsap.timeline({ defaults: { ease: 'power2.inOut' }, scrollTrigger: { trigger: '#story', start: 'top top', end: 'bottom bottom', scrub: calm ? true : .45 } })
  const say = (name, from, to) => { const e = `[data-say=${name}]`
    if (from) tl.fromTo(e, { autoAlpha: 0, y: 40 }, { autoAlpha: 1, y: 0, duration: .3, ease: 'power2.out' }, from)
    if (to) tl.to(e, { autoAlpha: 0, y: -40, duration: .25, ease: 'power2.in' }, to - .25) }
  const cam = (x, y, z, tx, ty, tz, when, duration, extra) => tl.to(C, { x, y, z, tx, ty, tz, duration, ...extra }, when)
  const beside = (x, when, duration = .9) => cam(x - 3.6, 2, 11.8, x + 2, .45, 0, when, duration, { side: 1, up: 0 })
  const go = (o, x, y, z, size, when, duration = .7) => tl.to(o.position, { x, y, z, duration }, when).to(o.scale, { x: size, y: size, z: size, duration }, when)

  // the problem
  say('hero', 0, .8); tl.to(view, { idle: 0, duration: .6 }, .2)
  cam(X.start + 2.3, .7, 14.5, X.start + 2.3, -.1, 0, .5, .8, { up: .12, far: tall ? 1.75 : 1 })
  go(twin, X.start + 4.6, 0, 0, 1, .7); say('problem', 1.1, 2.4)
  // the drawing becomes the machine
  tl.fromTo('#drawing', { autoAlpha: 0, scale: .94 }, { autoAlpha: 1, scale: 1, duration: .4, ease: 'power2.out' }, 2.4); say('sketch', 2.5, 3.9)
  go(twin, X.start + 4.6, -5, 0, .001, 2.4, .5)
  tl.to(dust.uniforms.fade, { value: 1, duration: .4 }, 3)
  cam(...(tall ? [-27, 9, 21, -1, -.5, 0] : [2.4, 1.5, 46, 2.4, 0, 0]), 2.5, .9, { up: .1, far: wide })
  tl.to('#drawing', { autoAlpha: 0, scale: 1.04, duration: .5 }, 3.75)
  tl.to(view, { labels: 1, duration: .3 }, 4.1).to(view, { labels: 0, duration: .25 }, 5.3); say('tube', 4.1, 5.5)
  cam(...(tall ? [-22, 6, 20, 0, -.5, 0] : [-6, 5, 45, 2.4, 0, 0]), 4.3, 1.1, { ease: 'none' })
  // the window, then what is under the words
  cam(X.window - 4.4, 2.2, 12.2, X.window + .6, .2, 0, 5.4, .9, { side: 1, up: 0, far: tall ? 1.45 : 1 })
  tl.to(dust.uniforms.fade, { value: .25, duration: .4 }, 5.5)
  go(first, X.window, 0, 0, .86, 5.6, .9); say('window', 6.2, 7.2)
  tl.to(box.position, { y: -14, duration: .8, ease: 'power2.in' }, 7.05).to(dust.uniforms.fade, { value: 0, duration: .3 }, 7.1)
  cam(X.window + 5.6, 2.3, 9.2, X.window, -.1, 0, 7.1, 1, { side: 1.05 })
  tl.to(first, { open: .8, seam: 0, lamp: .5, duration: .8 }, 7.3); say('percept', 7.6, 9)
  tl.to(first, { open: 0, seam: 1, duration: .5 }, 8.9).to(box.position, { y: 0, duration: .5 }, 8.9)
  // filter one
  beside(X.meaning, 9); go(first, X.meaning, 2.95, 0, SMALL, 9.1, .8)
  tl.to(dust.uniforms.fade, { value: 1, duration: .3 }, 9.2).to(F.meaning, { glow: 1.6, duration: .4 }, 9.7); say('meaning', 9.6, 11.2)
  tl.to(dust.uniforms.push, { value: 1, duration: 1, ease: 'power1.in' }, 9.8).to(view, { count: 10, duration: .9, ease: 'power1.in' }, 9.9)
  wall.forEach((g, i) => go(g, X.meaning + 2.75 + g.userData.dx, g.userData.y, 0, SMALL, 10.1 + i * .04, .6))
  tl.to(F.meaning, { glow: .3, duration: .4 }, 11)
  // filter two: eight of the ten stop here
  beside(X.happened, 11.2); go(first, X.happened, 2.95, 0, SMALL, 11.2, .8); tl.to(F.happened, { glow: 1.6, duration: .4 }, 11.7); say('happened', 11.8, 13.4)
  const pair = [MATCH, finalist].filter(Boolean)
  wall.forEach((g, i) => { const { n, dx, y } = g.userData, when = 12.15 + i * .04
    tl.to(g.position, { x: X.happened + 2.75 + dx, duration: .75 }, 11.15)
    if (!pair.includes(n)) tl.to(g.position, { y: y - 9, duration: .7, ease: 'power2.in' }, when).to(g.rotation, { z: (i % 2 ? .6 : -.6), x: -.5, duration: .7, ease: 'power1.in' }, when).to(g.scale, { x: .001, y: .001, z: .001, duration: .1 }, when + .62) })
  tl.to(view, { count: pair.length, duration: .6, ease: 'none' }, 12.3)
  pair.forEach((n, i) => go(wall.find(g => g.userData.n === n), X.happened + 2.6, i ? -.95 : .95, 0, .72, 12.8, .5))
  tl.to(F.happened, { glow: .3, duration: .4 }, 13.2)
  // filter three: both pass, with the same score
  beside(X.when, 13.4); go(first, X.when, 2.95, 0, SMALL, 13.4, .8); tl.to(F.when, { glow: 1.6, duration: .4 }, 13.9); say('when', 14, 15.4)
  pair.forEach((n, i) => tl.to(wall.find(g => g.userData.n === n).position, { x: X.when + 2.6, duration: .9 }, 14 + i * .1))
  tl.to(F.when, { glow: .3, duration: .4 }, 15.2)
  // lens and retina: one is chosen
  cam(X.lens - 1.4, 2, 14.6, X.lens + 2.3, .3, 0, 15.4, 1, { side: 1 }); tl.to(retina, { glow: 1.6, duration: .5 }, 16.3); say('retina', 16, 17.5)
  go(first, X.lens, 3.15, 0, SMALL, 15.4, .9)
  pair.forEach((n, i) => { const g = wall.find(w => w.userData.n === n)
    tl.to(g.position, { x: X.lens + 1.9, y: i ? -1.25 : 1.05, z: 1.4, duration: 1 }, 15.5 + i * .1)
    if (i) tl.to(g.position, { y: tall ? -1.6 : -9, duration: tall ? .3 : .7, ease: 'power2.in' }, 16.7).to(g.rotation, { z: .7, duration: .7, ease: 'power1.in' }, 16.7).to(g.scale, { x: .001, y: .001, z: .001, duration: .15 }, tall ? 16.75 : 17.3)
    else tl.to(g.position, { y: 0, duration: .5 }, 16.8) })
  tl.to(view, { count: 1, duration: .1, ease: 'none' }, 16.9).to(second, { seam: 1, lamp: .5, duration: .4 }, 16.8)
  // the two complaints lock together
  cam(h.x, h.y + 1.6, 13.5, h.x, h.y - .6, 0, 17.4, .9, { side: 0, up: 0, far: tall ? 1.55 : 1 })
  go(first, h.x - 2.6, .5, 0, 1, 17.3, .9); go(second, h.x + 2.6, .5, 0, 1, 17.3, .9)
  tl.to(first.rotation, { y: .5, duration: .6 }, 17.6).to(second.rotation, { y: -.5, duration: .6 }, 17.6).to([first, second], { open: .75, duration: .5 }, 17.8)
  tl.to(view, { join: 1, duration: .6, ease: 'power3.in' }, 18.35).to([first, second], { open: 0, duration: .3, ease: 'power4.in' }, 18.75)
  tl.to([first, second], { burst: 1, duration: .14, ease: 'power4.in' }, 18.95).to([first, second], { burst: .12, duration: 1, ease: 'power3.out' }, 19.1)
  tl.to(view, { flash: 1, duration: .14, ease: 'power4.in' }, 18.95).to(view, { flash: 0, duration: 1, ease: 'power3.out' }, 19.1)
  tl.fromTo(shock.scale, { x: .5, y: .5 }, { x: 16, y: 16, duration: 1.2, ease: 'power3.out' }, 19.02).fromTo(shock.material, { opacity: 0 }, { opacity: .9, duration: .06 }, 19).to(shock.material, { opacity: 0, duration: .9, ease: 'power2.out' }, 19.14)
  say('match', 19.05, 20.5); tl.to(view, { spin: Math.PI * 2 - .78, duration: .9, ease: 'power2.inOut' }, 19.05)
  // the map, now live
  tl.to([first.scale, second.scale], { x: .001, y: .001, z: .001, duration: .4 }, 20.4)
  tl.set(dust.uniforms.gather, { value: 1 }, 19.5).fromTo(dust.uniforms.fade, { value: 0 }, { value: 1, duration: .5, immediateRender: false }, 20.7).set(dust.uniforms.fade, { value: 0 }, 11.3)
  cam(0, 6, 46, 0, 0, 0, 20.45, .02, { side: 1, up: 0, far: tall ? 1.45 : 1 })
  tl.to(view, { live: 1, duration: .2 }, 21.1); say('live', 21); tl.to({}, { duration: .4 }, 21.4)

  /* the small map of the machine under the story */
  const parts = [...document.querySelectorAll('#parts button')], left = $('left'), LAST = 21.8
  parts.forEach(b => { b.onclick = () => { const s = $('story'); scrollTo({ top: b.dataset.t / LAST * (s.offsetHeight - innerHeight), behavior: calm ? 'auto' : 'smooth' }) } })
  const tags = [...document.querySelectorAll('#tags span')].map(e => ({ e, x: e.dataset.x === 'start' ? X.start : X[e.dataset.x] + (e.dataset.x === 'retina' ? 1.6 : 0), top: e.dataset.top !== undefined }))
  let shown = ''
  function follow() {
    const t = tl.time(), now = parts.findLastIndex(b => t >= b.dataset.from), text = Math.round(view.count).toLocaleString('en')
    if (shown !== now + text) { shown = now + text; parts.forEach((b, i) => { b.ariaCurrent = i === now ? 'step' : null; b.classList.toggle('done', i < now) }); left.textContent = text }
    $('bar').style.opacity = t > 5.2 && t < 18 ? 1 : 0; $('bar').inert = !(t > 5.2 && t < 18)
    $('tags').style.opacity = view.labels; if (view.labels > .01) tags.forEach(({ e, x, top }) => { probe.set(x, top ? 2.7 : -2.7, 0).project(camera); e.style.transform = `translate(-50%, ${top ? -100 : 0}%) translate(${(probe.x + 1) / 2 * innerWidth}px, ${(1 - probe.y) / 2 * innerHeight}px)` })
  }

  /* ---------- live search inside the map ---------- */
  let mine = null
  showFound = result => {
    mine?.free(); const spot = V(0, 0, 0); let sum = 0
    result.meaning.forEach((n, i) => { spot.addScaledVector(at.get(n), 1 / (i + 1)); sum += 1 / (i + 1) })
    mine = web(spot.divideScalar(sum), result.meaning, LIGHT, 3)
    gsap.to(mine.userData, { grow: 1, duration: calm ? 0 : 1.8, ease: 'power1.out' })
  }

  /* ---------- pointer: tilt, turn, read ---------- */
  const mouse = { x: 0, y: 0, sx: 0, sy: 0, px: -1, py: -1 }, turn = { yaw: 0, pitch: 0, from: null }
  addEventListener('pointermove', e => { mouse.x = e.clientX / innerWidth - .5; mouse.y = e.clientY / innerHeight - .5; mouse.px = e.clientX; mouse.py = e.clientY
    if (turn.from) { turn.yaw = turn.from.yaw - (e.clientX - turn.from.x) * .006; turn.pitch = gsap.utils.clamp(-1, 1, turn.from.pitch + (e.clientY - turn.from.y) * .004) } })
  addEventListener('pointerdown', e => { if (view.live > .5 && e.pointerType === 'mouse' && !e.target.closest('a,button,textarea,label,#found,#proof')) { turn.from = { x: e.clientX, y: e.clientY, yaw: turn.yaw, pitch: turn.pitch }; e.preventDefault() } })
  addEventListener('pointerup', () => { turn.from = null })
  const probe = V(0, 0, 0), tip = $('tip')
  function read() {
    let best = -1, near = 13
    const on = dust.uniforms.fade.value > .7 && view.live > .5 && !turn.from && mouse.px >= 0 && document.elementFromPoint(mouse.px, mouse.py)?.closest('#story') && !document.elementFromPoint(mouse.px, mouse.py)?.closest('form,#found,a')
    if (on) for (let i = 0; i < count; i++) { probe.fromArray(end, i * 3).project(camera); if (probe.z > 1) continue
      const d = Math.hypot((probe.x + 1) / 2 * innerWidth - mouse.px, (1 - probe.y) / 2 * innerHeight - mouse.py); if (d < near) { near = d; best = i } }
    tip.hidden = best < 0
    if (best >= 0) { tip.textContent = map.titles[best]; tip.style.transform = `translate(${Math.min(mouse.px + 16, innerWidth - 340)}px, ${Math.min(mouse.py + 16, innerHeight - 90)}px)` }
  }

  function size() { const ratio = Math.min(devicePixelRatio, 1.5) * quality; renderer.setPixelRatio(ratio); renderer.setSize(innerWidth, innerHeight, false); composer.setPixelRatio(ratio); composer.setSize(innerWidth, innerHeight); camera.aspect = innerWidth / innerHeight }
  addEventListener('resize', size)
  // sharpness is chosen before the start; later it only drops, and only while nobody is scrolling
  let quality = 1, slow = 0, last = 0, moved = 0
  addEventListener('scroll', () => { moved = performance.now() }, { passive: true })
  const pace = ms => { const gap = ms - last; last = ms; if (gap > 150 || document.hidden) return
    slow = Math.max(0, slow + (gap > 24 ? 1 : -.5)); if (slow > 45 && ms - moved > 500 && quality > .65) { quality -= .15; slow = 0; size() } }
  let tick = 0, drift = 0
  const look = V(0, 0, 0), arm = V(0, 0, 0), ball = new THREE.Spherical()
  const loop = ms => { requestAnimationFrame(loop); draw(ms) }
  function draw(ms) {
    if ($('proof').getBoundingClientRect().top <= 0) return // hidden behind the results
    pace(ms);
    renderer.transmissionResolutionScale = .6
    const clear = first.open > .02 || second.open > .02 ? 1 : 0; if (frosted.transmission !== clear) { frosted.transmission = clear; frosted.color.set(clear ? '#dfe6f2' : '#20242c'); frosted.needsUpdate = true } // glass is costly, so only when it shows
    const t = ms / 1000, narrow = innerWidth < 768
    mouse.sx += (mouse.x - mouse.sx) * .06; mouse.sy += (mouse.y - mouse.sy) * .06
    first.pose(); second.pose()
    if (view.join > 0) { // back to back around one centre, so a turn shows both complaints
      const nx = Math.sin(view.spin), nz = Math.cos(view.spin), gap = .99, k = view.join
      first.position.set(h.x + gsap.utils.interpolate(-2.6, nx * gap, k), h.y + .5, h.z + nz * gap * k); second.position.set(h.x + gsap.utils.interpolate(2.6, -nx * gap, k), h.y + .5, h.z - nz * gap * k)
      first.rotation.y = gsap.utils.interpolate(.5, view.spin, k); second.rotation.y = gsap.utils.interpolate(-.5, view.spin - Math.PI, k)
    }
    for (const f of Object.values(F)) f.draw(); eye.color.copy(hot(LIGHT, retina.glow * 2.6)); glassLens.visible = tl.time() > 15.5 && tl.time() < 18.4; farLens.visible = !glassLens.visible; tube.visible = tl.time() > 2.75 && view.join < .98;
    // skip whatever cannot be seen: shrunken cards, and parts of the machine far from the camera
    for (const g of [first, second, twin, ...wall]) g.visible = g.scale.x > .01
    const seen = x => Math.abs(x - C.tx) < 13 || tl.time() < 6.4
    for (const f of Object.values(F)) f.group.visible = seen(f.group.position.x)
    lens.visible = seen(X.lens); chip.visible = seen(X.retina); box.visible = seen(X.window) && box.position.y > -13; cloud.visible = dust.uniforms.fade.value > .001
    follow()
    mine?.draw(); if (mine) mine.visible = view.live > .5
    look.set(C.tx, C.ty, C.tz); arm.set(C.x, C.y, C.z).sub(look)
    arm.multiplyScalar(C.far) // step back so wide things fit a tall screen
    ball.setFromVector3(arm); const live = view.live, sway = calm ? 0 : 1
    drift = live < .01 ? 0 : drift + (live > .99 && !calm && !turn.from ? .0006 : 0)
    ball.theta += (-mouse.sx * .35 + Math.sin(t * .5) * .22 * view.idle) * sway + (turn.yaw + drift) * live
    ball.phi = gsap.utils.clamp(.15, 2.9, ball.phi - mouse.sy * .2 * sway - turn.pitch * live)
    camera.position.setFromSpherical(ball).add(look); camera.lookAt(look)
    const dx = narrow ? 0 : -C.side * innerWidth * .19, dy = narrow ? innerHeight * .16 : C.up * innerHeight
    camera.setViewOffset(innerWidth, innerHeight, dx, dy, innerWidth, innerHeight)
    dust.uniforms.px.value = innerHeight * renderer.getPixelRatio() / (2 * Math.tan(camera.fov * Math.PI / 360))
    camera.updateMatrixWorld(); if (tick++ % 6 === 0 && ms - moved > 120) read(); else if (ms - moved < 120) tip.hidden = true
    for (const o of screens) o.envMapRotation.copy(world.environmentRotation)
    world.environmentRotation.y = (mouse.sx * 1.1 + Math.sin(t * .35) * .35) * sway // softboxes glide along the metal
    shock.position.set(h.x, h.y + .5, h.z); shock.quaternion.copy(camera.quaternion)
    bloom.strength = .5 + view.flash * 1.3; film.uniforms.time.value = calm ? 0 : t % 7
    for (const c of [first, second]) { // keep the glow behind its object from every side
      c.updateMatrixWorld(); c.glow.parent.getWorldPosition(probe); arm.copy(probe).sub(camera.position).normalize(); probe.addScaledVector(arm, 3.2 * c.scale.x); c.glow.parent.worldToLocal(probe); c.glow.position.copy(probe) }
    composer.render()
  }
  size()
  const gl = renderer.getContext(), px = new Uint8Array(4)
  const shot = t => { const a = performance.now(); tl.time(t, true); draw(a); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); return performance.now() - a }
  // draw every kind of scene once now, so nothing has to be prepared mid-scroll
  const warm = () => { for (const t of [0, 1.5, 3.3, 4.6, 6.5, 8.2, 10, 10.9, 12.4, 14.6, 16.4, 17, 18.2, 19, 20, 21.6]) shot(t) }
  warm()
  const typical = [4.6, 8.2, 11, 14.6, 16.4].map(shot).sort((a, b) => a - b)[2]
  if (typical > 15) { quality = gsap.utils.clamp(.8, 1, Math.sqrt(15 / typical)); size(); warm() }
  tl.time(tl.scrollTrigger.progress * tl.duration(), true)
  if (location.hash === '#measure') { // steps through the whole story and times each frame, first pass includes any stutter
    window.measure = () => { const out = []; tl.scrollTrigger.disable(false)
      for (let t = 0; t <= 21.8; t += .1) out.push([+t.toFixed(1), +shot(t).toFixed(1)]); return out }
    return
  }
  requestAnimationFrame(loop)
}

function setUpSearch() {
  $('ask').onsubmit = async e => {
    e.preventDefault(); const b = e.target.querySelector('button'); b.disabled = true; $('found').replaceChildren(); $('status').textContent = 'Searching…'
    try {
      const r = await api('/api/search', { text: $('text').value }); $('status').textContent = 'Closest in meaning:'
      $('found').append(...r.meaning.slice(0, 6).map(n => { const li = document.createElement('li'), a = document.createElement('a'); a.href = `https://github.com/microsoft/vscode/issues/${n}`; a.target = '_blank'; a.rel = 'noopener'; a.textContent = r.candidates[n].title; li.append(a); return li }))
      showFound(r)
    } catch (x) { $('status').textContent = x instanceof TypeError ? 'Samecause has stopped. Start it again, then reload this page.' : x.message }
    b.disabled = false
  }
}

function proof(o) {
  const all = o.table[0]
  for (const [key, label, name] of [['words', 'By words', 'w'], ['meaning', 'By meaning', 'm']]) {
    const box = document.createElement('div'), n = document.createElement('strong'), p = document.createElement('p'), field = document.createElement('div'), hits = Math.round(all[key] * all.count)
    box.className = name; n.textContent = label; p.textContent = `Found ${hits} of ${all.count}`; field.className = 'field'; field.setAttribute('aria-hidden', true)
    for (let i = 0; i < all.count; i++) { const d = document.createElement('i'); if (i < hits) d.className = 'hit'; field.append(d) }
    box.append(n, p, field); $('tests').append(box)
  }
  const pct = v => `${Math.round(v * 100)}%`
  $('lensResult').textContent = o.first ? `Filters two and three: matches in first place: ${pct(o.first.B)} by meaning, ${pct(o.first.D)} with an AI judge, ${pct(o.first.E)} with an AI judge using the two lenses. Those differences are too small to count. In a later version the AI read each complaint alone first: with short summaries it reached 56%, with all six lenses 50%. So reading first helped, and the lenses have not been shown to add to it. These are practice cases; the final test is still locked.` : 'The full test of filters two and three is still running, so we cannot say yet whether they help.'
}
