#!/usr/bin/env node
// Structural analysis of Vue single-file components. Read-only, no dependencies.
// Usage: node analyze.mjs [dir-or-file ...]   (default: client/src)
// Output: JSON with per-component metrics, per-component findings, and cross-component duplicates.
// Regex-based on purpose: it flags candidates for a human or model to confirm, it does not prove anything.

import { readdirSync, readFileSync, statSync } from 'node:fs'
import { join, relative } from 'node:path'

const roots = process.argv.slice(2)
if (roots.length === 0) roots.push('client/src')

function collect(path, out = []) {
  const st = statSync(path)
  if (st.isDirectory()) {
    for (const name of readdirSync(path)) {
      if (name === 'node_modules' || name.startsWith('.')) continue
      collect(join(path, name), out)
    }
  } else if (path.endsWith('.vue')) {
    out.push(path)
  }
  return out
}

function block(src, tag) {
  const m = src.match(new RegExp(`<${tag}\\b[^>]*>([\\s\\S]*?)</${tag}>`, tag === 'template' ? 'i' : 'i'))
  return m ? m[1] : ''
}

// The template block can contain nested <template>; take from first <template> to last </template>.
function templateBlock(src) {
  const start = src.indexOf('<template>')
  const end = src.lastIndexOf('</template>', src.indexOf('<script') > -1 ? src.indexOf('<script') : src.length)
  return start > -1 && end > start ? src.slice(start + 10, end) : ''
}

const lineCount = (s) => (s ? s.split('\n').length : 0)
const count = (s, re) => (s.match(re) || []).length

const files = roots.flatMap((r) => collect(r))
const components = []
const helperIndex = new Map() // function name -> [{file, body}]

for (const file of files) {
  const src = readFileSync(file, 'utf8')
  const template = templateBlock(src)
  const script = block(src, 'script')
  const style = block(src, 'style')
  const findings = []
  const add = (rule, severity, detail) => findings.push({ rule, severity, detail })

  const metrics = {
    lines: lineCount(src),
    templateLines: lineCount(template),
    scriptLines: lineCount(script),
    styleLines: lineCount(style),
    refs: count(script, /\bref\(/g),
    computeds: count(script, /\bcomputed\(/g),
    watchers: count(script, /\bwatch(Effect)?\(/g),
    vFor: count(template, /\bv-for=/g),
    apiCalls: count(script, /\bapi\.\w+\(/g),
  }

  // --- Code reuse -------------------------------------------------------
  if (metrics.templateLines > 100) add('large-template', 'medium', `Template is ${metrics.templateLines} lines (project guideline: extract above 100).`)
  if (metrics.scriptLines > 150) add('large-script', 'medium', `Script is ${metrics.scriptLines} lines (project guideline: extract above 150).`)

  const hasLoading = /\bloading\b/.test(script)
  const hasError = /\berror\b/.test(script)
  if (metrics.apiCalls > 0 && (!hasLoading || !hasError)) {
    add('missing-load-state', 'medium', `Calls the API but ${!hasLoading ? 'has no loading state' : 'has no error state'}.`)
  }

  const loadStatePattern = count(script, /const loading = ref\(/g) + count(script, /const error = ref\(/g)
  if (loadStatePattern >= 2 && metrics.apiCalls > 0) {
    add('repeated-load-pattern', 'low', 'Hand-written loading/error/try-catch-finally block; candidate for a shared useAsyncData composable if several views repeat it.')
  }

  // Locally defined helpers, indexed for cross-file duplicate detection
  const fnRe = /const (\w+) = \(([^)]*)\) =>\s*(\{[\s\S]*?\n\s{4}\}|[^\n]+)/g
  let m
  while ((m = fnRe.exec(script)) !== null) {
    const [, name, , body] = m
    if (!/^(format|get|to|parse|translate)/.test(name)) continue
    const normalized = body.replace(/\s+/g, ' ').trim()
    if (!helperIndex.has(name)) helperIndex.set(name, [])
    helperIndex.get(name).push({ file, normalized })
  }

  // --- Performance ------------------------------------------------------
  // v-for key problems
  const forTags = template.match(/<[^>]*\bv-for=[^>]*>/g) || []
  for (const tag of forTags) {
    const keyMatch = tag.match(/:key="([^"]+)"/)
    const forMatch = tag.match(/v-for="\(?\s*\w+\s*,\s*(\w+)\s*\)?\s+in/)
    if (!keyMatch) {
      if (!/<template\b/.test(tag)) add('v-for-missing-key', 'high', `v-for without :key: ${tag.slice(0, 90)}`)
    } else if (forMatch && keyMatch[1].trim() === forMatch[1]) {
      add('v-for-index-key', 'medium', `Index used as :key (${keyMatch[1]}): ${tag.slice(0, 90)}`)
    }
  }

  // v-if and v-for on the same element
  for (const tag of forTags) {
    if (/\bv-if=/.test(tag)) add('v-if-with-v-for', 'medium', `v-if on the same element as v-for: ${tag.slice(0, 90)}`)
  }

  // Function calls inside {{ }} or bindings run on every render; flag calls to locally defined non-trivial helpers.
  const methodNames = [...script.matchAll(/const (\w+) = (?:async )?\(/g)].map((x) => x[1])
  const computedNames = new Set([...script.matchAll(/const (\w+) = computed\(/g)].map((x) => x[1]))
  const callsInLoops = []
  for (const tag of forTags) void tag
  const loopBodies = template.match(/v-for=[\s\S]*?(?=\n\s*<\/\w+>\s*\n\s*<\/)/g) || []
  for (const name of methodNames) {
    if (computedNames.has(name)) continue
    // Only flag methods whose body scans a collection; cheap lookups and formatters are fine per row.
    const bodyMatch = script.match(new RegExp(`const ${name} = [\\s\\S]*?(?=\\n    const |\\n    return \\{|$)`))
    const scansList = bodyMatch && /\.(filter|reduce|find|map|sort|some|every)\(/.test(bodyMatch[0])
    if (!scansList) continue
    const used = loopBodies.some((b) => new RegExp(`\\b${name}\\(`).test(b))
    if (used) callsInLoops.push(name)
  }
  for (const name of callsInLoops) {
    add('method-called-in-loop', 'medium', `${name}() is called inside a v-for body; it re-runs on every render. Precompute with computed() if it scans a list.`)
  }

  // Array work inside methods that are called from the template per row
  const nestedLoops = count(script, /\.(filter|map|find|reduce)\([^)]*=>[^)]*\.(filter|find|includes|indexOf)\(/g)
  if (nestedLoops > 0) add('nested-array-scan', 'medium', `${nestedLoops} array call(s) scan another array inside the callback (O(n*m)); consider a Map/Set lookup.`)

  // Heavy objects that do not need deep reactivity
  if (/\bref\(\[\]\)/.test(script) && metrics.apiCalls > 0 && metrics.lines > 400) {
    add('shallow-ref-candidate', 'low', 'Large component holding API arrays in ref(); shallowRef() avoids deep proxying if rows are never mutated in place.')
  }

  // watch without cleanup/debounce on frequently changing sources
  if (/watch\(\s*\[[^\]]*\]/.test(script) && metrics.apiCalls > 0) {
    add('watch-triggers-fetch', 'low', 'A watcher on multiple sources triggers a fetch; changes in quick succession fire several requests. Consider debouncing or cancelling stale requests.')
  }

  // Debug leftovers
  const logs = count(script, /\bconsole\.log\(/g)
  if (logs > 0) add('console-log', logs > 5 ? 'medium' : 'low', `${logs} console.log call(s).`)

  // Unused returned bindings (returned from setup but absent from the template)
  // setup()'s own return is the last `return {` at 4-space indent; inner returns (nested objects) are deeper.
  const rets = [...script.matchAll(/\n {4}return \{([\s\S]*?)\n {4}\}/g)]
  const ret = rets.length ? rets[rets.length - 1] : null
  if (ret) {
    const names = ret[1].split(/[,\n]/).map((s) => s.trim().split(':')[0].trim()).filter((s) => /^\w+$/.test(s))
    const unused = names.filter((n) => !new RegExp(`\\b${n}\\b`).test(template) && !['t'].includes(n))
    if (unused.length) add('unused-return', 'low', `Returned from setup() but not referenced in the template: ${unused.join(', ')}.`)
  }

  // Unused scoped CSS classes (simple class-selector check)
  // App.vue holds global styles shared by every view, and *-enter/leave-* are Vue <transition> classes.
  if (style && !file.endsWith('App.vue')) {
    const classes = [...new Set([...style.matchAll(/\.([a-zA-Z][\w-]*)\s*[{,:\s.>+~[]/g)].map((x) => x[1]))]
      .filter((c) => !/-(enter|leave)(-active|-from|-to)?$/.test(c))
    const unusedCss = classes.filter((c) => !new RegExp(`\\b${c}\\b`).test(template) && !new RegExp(`['"\`]${c}['"\`]|\\b${c}\\b`).test(script))
    if (unusedCss.length) add('unused-css', 'low', `Class selectors not found in template or script: ${unusedCss.slice(0, 12).join(', ')}${unusedCss.length > 12 ? ', ...' : ''}.`)
  }

  components.push({ file: relative(process.cwd(), file), metrics, findings })
}

// --- Cross-component duplicates ---------------------------------------
const duplicates = []
for (const [name, defs] of helperIndex) {
  if (defs.length < 2) continue
  const groups = new Map()
  for (const d of defs) {
    if (!groups.has(d.normalized)) groups.set(d.normalized, [])
    groups.get(d.normalized).push(relative(process.cwd(), d.file))
  }
  for (const [body, where] of groups) {
    if (where.length >= 2) duplicates.push({ helper: name, identical: true, files: where, body: body.slice(0, 140) })
  }
  const identicalFiles = new Set([...groups.values()].filter((w) => w.length >= 2).flat())
  const others = defs.filter((d) => !identicalFiles.has(relative(process.cwd(), d.file)))
  if (others.length >= 2 || (others.length >= 1 && identicalFiles.size >= 1)) {
    duplicates.push({ helper: name, identical: false, files: defs.map((d) => relative(process.cwd(), d.file)), body: 'Same name, different implementations; likely drifted copies.' })
  }
}

const severityRank = { high: 0, medium: 1, low: 2 }
const summary = {
  componentsScanned: components.length,
  findingsBySeverity: { high: 0, medium: 0, low: 0 },
  duplicateHelpers: duplicates.length,
}
for (const c of components) {
  c.findings.sort((a, b) => severityRank[a.severity] - severityRank[b.severity])
  for (const f of c.findings) summary.findingsBySeverity[f.severity]++
}
components.sort((a, b) => b.findings.length - a.findings.length || b.metrics.lines - a.metrics.lines)

console.log(JSON.stringify({ summary, duplicates, components }, null, 2))
