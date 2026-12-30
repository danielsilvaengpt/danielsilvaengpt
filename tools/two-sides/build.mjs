// Draws assets/two-sides/*.svg from the portfolio's own drawings and screenshots.
// Every panel shows the result on the left and what is behind it on the right, and a line of light goes across.
//
//   node tools/two-sides/build.mjs <path to the portfolio, after npm ci>
//
// PYTHON can say which python to use for outline.py.
import { execFileSync } from 'node:child_process'
import { createRequire } from 'node:module'
import { readdirSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const here = dirname(fileURLToPath(import.meta.url))
const out = join(here, '../../assets/two-sides')
const site = resolve(process.argv[2] ?? join(here, '../../../portfolio'))
const need = createRequire(join(site, 'package.json'))
const { createServer } = await import(pathToFileURL(join(site, 'node_modules/vite/dist/node/index.js')))
const { createElement: h } = need('react')
const { renderToStaticMarkup } = need('react-dom/server')

const data = (file, type) => `data:${type};base64,${readFileSync(file).toString('base64')}`
const work = (name) => data(join(site, `public/assets/work/${name}.webp`), 'image/webp')
const pins = (side) => data(join(here, `pins-${side}.webp`), 'image/webp')

const W = 1200
const STYLE = `.drawing .l{fill:none;stroke:#5670c8;stroke-width:1.2}.drawing .l2{fill:none;stroke:#a9bcff;stroke-width:1.8}
.drawing .fill{fill:#0b1f5e}.drawing .faint{opacity:.55}.drawing .solid{fill:#fff}
.drawing .bar{fill:none;stroke:#5670c8;stroke-width:7}
.pixels{image-rendering:pixelated}
.flow{fill:none;stroke:#8df0ff;stroke-width:3.4;stroke-linecap:round;stroke-dasharray:12 148;stroke-dashoffset:160;animation:flow 1.7s linear infinite}
@keyframes flow{to{stroke-dashoffset:0}}`

/** One picture, two sides. path: where the line is, in parts of the width, along the loop. rest: where it stays if motion is off */
function panel(name, { height, front, behind, label, path, rest, seconds = 14, paper = '#fff', defs = '' }) {
  const frames = (sign) => path.map(([at, x]) => `${at}%{transform:translateX(${sign * Math.round(x * W)}px)}`).join('')
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${height}" width="${W}" height="${height}" role="img" aria-label="${label}">
<style>${STYLE}
.go{transform:translateX(${rest * W}px);animation:go ${seconds}s cubic-bezier(.65,0,.2,1) infinite}
.back{transform:translateX(${-rest * W}px);animation:back ${seconds}s cubic-bezier(.65,0,.2,1) infinite}
@keyframes go{${frames(1)}}@keyframes back{${frames(-1)}}
@media (prefers-reduced-motion:reduce){.go,.back{animation:none}.flow{display:none}}</style>
<defs><clipPath id="card"><rect width="${W}" height="${height}" rx="14"/></clipPath>
<linearGradient id="beam"><stop stop-color="#56cdff" stop-opacity=".42"/><stop offset=".35" stop-color="#468cff" stop-opacity=".15"/><stop offset="1" stop-color="#468cff" stop-opacity="0"/></linearGradient>
<linearGradient id="halo"><stop stop-color="#5ce1ff" stop-opacity="0"/><stop offset="1" stop-color="#5ce1ff" stop-opacity=".5"/></linearGradient>${defs}</defs>
<g clip-path="url(#card)"><rect width="${W}" height="${height}" fill="${paper}"/>${front}
<g class="go"><svg width="${W * 2}" height="${height}" overflow="hidden"><g class="back"><rect width="${W}" height="${height}" fill="#0b1f5e"/>${behind}</g><rect width="300" height="${height}" fill="url(#beam)"/></svg>
<rect x="-16" width="16" height="${height}" fill="url(#halo)"/><rect x="-1.5" width="3" height="${height}" fill="#a5f3ff"/></g></g>
<rect x=".75" y=".75" width="${W - 1.5}" height="${height - 1.5}" rx="13.5" fill="none" stroke="#5670c8" stroke-opacity=".45" stroke-width="1.5"/></svg>`
  writeFileSync(join(out, `${name}.svg`), svg)
}

// The drawings expect a browser
globalThis.matchMedia ??= () => ({ matches: false })
globalThis.document ??= { documentElement: { toggleAttribute() {} } }
const vite = await createServer({ root: site, configFile: false, server: { middlewareMode: true }, appType: 'custom', logLevel: 'error', oxc: { jsx: { runtime: 'automatic' } } })
const load = (file) => vite.ssrLoadModule(`/src/figures/${file}.tsx`)
const draw = async (file, name) => renderToStaticMarkup(h((await load(file))[name], { pt: false }))
  .replace('<svg ', `<svg width="${W}" height="684" `)
  .replace(/\.\/assets\/work\/([\w-]+)\.webp/g, (_, f) => work(f))
const picture = (src) => `<image href="${src}" width="${W}" height="684" preserveAspectRatio="none"/>`

// Alternate, so that two panels on screen do not move as one
const LEFT = [[0, 0.8], [14, 0.8], [46, 0.1], [62, 0.1], [94, 0.8], [100, 0.8]]
const RIGHT = [[0, 0.12], [14, 0.12], [46, 0.88], [60, 0.88], [94, 0.12], [100, 0.12]]
const project = (name, front, behind, label, path) => panel(name, { height: 684, front, behind, label, path, rest: 0.5 })

project('mise', picture(work('mise')), await draw('Mise', 'MiseBehind'), 'The Mise page and, behind it, the agent that writes each part of the recipe', LEFT)
project('dermoscan', picture(work('derm')), await draw('Derm', 'DermBehind'), 'DermoScan AI and, behind it, what the network sees in the same picture', RIGHT)
project('port', picture(work('port')), await draw('Port', 'PortBehind'), 'A port dashboard and, behind it, the tables that feed each panel', LEFT)
const labels = (await draw('PinBed', 'PinsBehind')).match(/<svg[\s\S]*<\/svg>/)[0]
project('pins', picture(pins('front')), picture(pins('behind')) + labels, 'The surface formed by the pins and, behind it, the height worked out for each one', RIGHT)
project('optima', picture(work('optima')), await draw('Optima', 'OptimaBehind'), 'The Optima application and, behind it, the process in BPMN', LEFT)

// The name, with the points and curves it is drawn with
const name = JSON.parse(readFileSync(join(site, 'src/figures/name.json')))
{
  const [first, last] = name.words
  const size = (W - 120) / (first.stems.at(-1) + 215 + Math.max(...last.on.map((p) => p[0])) - 72)
  const place = [[60 - 72 * size, name.words[0]], [60 - 72 * size + (name.words[0].stems.at(-1) + 215) * size, name.words[1]]]
  const base = 250
  const at = (x, inner) => `<g transform="translate(${x} ${base}) scale(${size})">${inner}</g>`
  const text = (color, quiet) => `<g fill="${color}" font-weight="500" letter-spacing="-.2"><text x="60" y="372" font-size="33">Junior computer engineer, working on AI, RAG and agents.</text><text x="60" y="418" font-size="26" fill="${quiet}" font-weight="400">Based in Aveiro, Portugal. Available for work.</text></g>`
  const solid = place.map(([x, w]) => at(x, `<path d="${w.d}" fill="#0b1f5e"/>`)).join('')
  const u = 1 / size
  const guides = `<path d="${[0, -name.x, -name.cap].map((y) => `M0 ${base + y * size}H${W}`).join('')}" stroke="#3a53a8" fill="none"/>`
  const lines = place.map(([x, w]) => at(x, `<g fill="none">
<path d="${w.stems.map((s) => `M${s} ${-name.cap - 130}V140`).join('')}" stroke="#3a53a8" stroke-width="${u}"/>
<path d="${w.d}" stroke="#fff" stroke-width="${2 * u}"/><path d="${w.arms.map((a) => `M${a[0]} ${a[1]}L${a[2]} ${a[3]}L${a[4]} ${a[5]}`).join('')}" stroke="#a9bcff" stroke-width="${u}"/>
<g fill="#0b1f5e" stroke="#a9bcff" stroke-width="${u}">${w.off.map((p) => `<circle cx="${p[0]}" cy="${p[1]}" r="${2.5 * u}"/>`).join('')}</g>
<g fill="#fff">${w.on.map((p) => `<rect x="${p[0] - 2.6 * u}" y="${p[1] - 2.6 * u}" width="${5.2 * u}" height="${5.2 * u}"/>`).join('')}</g></g>`)).join('')
  panel('banner', { height: 480, paper: '#e7edfc', front: solid + text('#0b1f5e', '#42538f'), behind: guides + lines + text('#fff', '#c3cff8'), rest: 0.605, seconds: 16,
    path: [[0, 0.605], [20, 0.605], [44, 0.02], [54, 0.02], [82, 0.97], [86, 0.97], [100, 0.605]],
    label: 'Daniel Silva. Junior computer engineer, working on AI, RAG and agents. Based in Aveiro, Portugal. Available for work.' })
}

// The site ends all in blue, and so does this
const small = (file, w, height, body, label) => {
  writeFileSync(join(out, `${file}.svg`), `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${height}" width="${w}" height="${height}" role="img" aria-label="${label}"><style>${STYLE}
.glow{animation:glow 9s ease-in-out infinite alternate}@keyframes glow{from{transform:translateX(0)}to{transform:translateX(760px)}}@media (prefers-reduced-motion:reduce){.glow{animation:none}}</style>${body}</svg>`)
}
small('talk', W, 300, `<defs><clipPath id="c"><rect width="${W}" height="300" rx="14"/></clipPath><linearGradient id="b"><stop stop-color="#56cdff" stop-opacity="0"/><stop offset=".5" stop-color="#56cdff" stop-opacity=".3"/><stop offset="1" stop-color="#56cdff" stop-opacity="0"/></linearGradient></defs>
<g clip-path="url(#c)"><rect width="${W}" height="300" fill="#0b1f5e"/><rect class="glow" width="440" height="300" fill="url(#b)"/><text x="58" y="158" fill="#fff" font-size="112" font-weight="640" letter-spacing="-4.4">Let’s talk.</text><text x="60" y="236" fill="#fff" font-size="33" font-weight="500">danielsilva.eng.pt@gmail.com</text></g>
<rect x=".75" y=".75" width="${W - 1.5}" height="298.5" rx="13.5" fill="none" stroke="#5670c8" stroke-opacity=".45" stroke-width="1.5"/>`, "Let's talk. danielsilva.eng.pt@gmail.com")
const button = (file, label, w, first) => small(file, w, 48, `<rect x="1" y="1" width="${w - 2}" height="46" rx="6" fill="${first ? '#0b1f5e' : '#e7edfc'}" stroke="${first ? '#5670c8' : '#c3cff8'}" stroke-width="1.5"/><text x="${w / 2}" y="30.5" text-anchor="middle" fill="${first ? '#fff' : '#0b1f5e'}" font-size="18" font-weight="600">${label}</text>`, label)
button('btn-portfolio', 'See the portfolio', 178, true)
button('btn-linkedin', 'LinkedIn', 104)
button('btn-email', 'Email', 82)
await vite.close()

const files = readdirSync(out).map((f) => join(out, f))
execFileSync(process.env.PYTHON ?? 'python3', [join(here, 'outline.py'), join(site, 'node_modules/@fontsource-variable/schibsted-grotesk/files/schibsted-grotesk-latin-wght-normal.woff2'), ...files], { stdio: 'inherit' })
