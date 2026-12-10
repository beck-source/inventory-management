#!/usr/bin/env node
// Collects structural metrics from Vue 3 SFCs so the analysis starts from facts, not guesses.
// Usage: node analyze.mjs <file-or-dir> [more paths...] [--json] [--root <dir with node_modules>]
// Parses with the project's own @vue/compiler-sfc, so no extra install is needed.

import fs from 'node:fs'
import path from 'node:path'
import crypto from 'node:crypto'
import { createRequire } from 'node:module'

const args = process.argv.slice(2)
const asJson = args.includes('--json')
const rootIdx = args.indexOf('--root')
const explicitRoot = rootIdx >= 0 ? args[rootIdx + 1] : null
const targets = args.filter((a, i) => !a.startsWith('--') && !(rootIdx >= 0 && i === rootIdx + 1))
if (!targets.length) {
  console.error('Usage: node analyze.mjs <file-or-dir> [...] [--json] [--root <dir>]')
  process.exit(1)
}

// ---------- locate @vue/compiler-sfc by walking up from the target ----------
function findCompiler(start) {
  let dir = path.resolve(start)
  if (fs.existsSync(dir) && fs.statSync(dir).isFile()) dir = path.dirname(dir)
  while (true) {
    for (const candidate of [dir, path.join(dir, 'client')]) {
      if (fs.existsSync(path.join(candidate, 'node_modules', '@vue', 'compiler-sfc'))) return candidate
    }
    const parent = path.dirname(dir)
    if (parent === dir) return null
    dir = parent
  }
}
const pkgRoot = explicitRoot || findCompiler(targets[0])
if (!pkgRoot) {
  console.error('Could not find node_modules/@vue/compiler-sfc. Run `npm install` in the client folder or pass --root.')
  process.exit(2)
}
const { parse } = createRequire(path.join(path.resolve(pkgRoot), 'package.json'))('@vue/compiler-sfc')

// ---------- collect files ----------
function collect(p, out) {
  const st = fs.statSync(p)
  if (st.isDirectory()) {
    for (const e of fs.readdirSync(p)) {
      if (e === 'node_modules' || e.startsWith('.')) continue
      collect(path.join(p, e), out)
    }
  } else if (p.endsWith('.vue')) out.push(p)
  return out
}
const files = targets.flatMap((t) => collect(t, []))
const cwd = process.cwd()
const rel = (f) => path.relative(cwd, f).split(path.sep).join('/')
const hash = (s) => crypto.createHash('sha1').update(s).digest('hex').slice(0, 12)

// Vue compiler-core node types
const ELEMENT = 1, INTERPOLATION = 5, ATTRIBUTE = 6, DIRECTIVE = 7

// ---------- template analysis ----------
function analyzeTemplate(ast, file, acc) {
  const subtrees = [] // structural signatures for duplicate detection

  function dir(node, name) {
    return node.props.find((p) => p.type === DIRECTIVE && p.name === name)
  }
  function keyOf(node) {
    const d = node.props.find((p) => p.type === DIRECTIVE && p.name === 'bind' && p.arg?.content === 'key')
    if (d) return d.exp?.content?.trim() ?? ''
    const a = node.props.find((p) => p.type === ATTRIBUTE && p.name === 'key')
    return a ? `"${a.value?.content}"` : null
  }
  function exprsOf(node) {
    const out = []
    for (const p of node.props || []) if (p.type === DIRECTIVE && p.exp?.content) out.push({ kind: p.name, arg: p.arg?.content, code: p.exp.content, line: p.loc.start.line })
    return out
  }

  // Returns { sig, size } for the subtree; size = element count
  function walk(node, inFor) {
    if (node.type === INTERPOLATION) {
      checkExpr({ kind: 'interp', code: node.content.content, line: node.loc.start.line }, inFor)
      return { sig: '{}', size: 0 }
    }
    if (node.type !== ELEMENT) return { sig: node.type === 2 ? 't' : '', size: 0 }

    const vfor = dir(node, 'for')
    let forHere = inFor
    if (vfor) {
      forHere = true
      const src = vfor.exp?.content || ''
      const m = src.match(/^\s*\(?\s*([^,)]+?)\s*(?:,\s*([^,)]+?)\s*)?(?:,\s*([^,)]+?)\s*)?\)?\s+(?:in|of)\s+(.+)$/)
      const indexAlias = m?.[2]
      let key = keyOf(node)
      // <template v-for> puts the key on its child
      if (key == null && node.tag === 'template') {
        const child = node.children.find((c) => c.type === ELEMENT)
        if (child) key = keyOf(child)
      }
      const issue = key == null ? 'missing-key' : indexAlias && key === indexAlias.trim() ? 'index-key' : null
      acc.vFor.push({ line: node.loc.start.line, expr: src, key, issue })
      if (dir(node, 'if')) acc.vIfWithVFor.push({ line: node.loc.start.line, expr: src })
      // Iterating a method call or inline filter/sort recomputes on every render
      if (m && /\w\s*\(|\.(filter|sort|map|slice|reverse)\(/.test(m[4])) acc.computedInLoopSource.push({ line: node.loc.start.line, expr: src })
    }
    for (const e of exprsOf(node)) if (e.kind !== 'for') checkExpr(e, forHere)
    const style = node.props.find((p) => p.type === DIRECTIVE && p.name === 'bind' && p.arg?.content === 'style')
    if (style) acc.inlineStyleBindings.push({ line: style.loc.start.line, code: style.exp?.content })
    if (/^[A-Z]/.test(node.tag) || node.tag.includes('-')) acc.componentsUsed.add(node.tag)

    let sig = node.tag
    const cls = node.props.find((p) => p.type === ATTRIBUTE && p.name === 'class')
    if (cls) sig += '.' + cls.value?.content.trim().split(/\s+/).sort().join('.')
    let size = 1
    const kids = []
    for (const c of node.children || []) {
      const r = walk(c, forHere)
      if (r.sig) kids.push(r.sig)
      size += r.size
    }
    sig += '(' + kids.join(',') + ')'
    if (size >= 6) subtrees.push({ file, line: node.loc.start.line, endLine: node.loc.end.line, size, h: hash(sig), tag: node.tag, cls: cls?.value?.content })
    return { sig, size }
  }

  function checkExpr(e, inFor) {
    const code = e.code.trim()
    // Function calls in render expressions (excluding $t/t i18n helpers and event handlers)
    if (e.kind !== 'on') {
      const calls = [...code.matchAll(/(?<![.\w$])([a-zA-Z_$][\w$]*)\s*\(/g)].map((x) => x[1]).filter((n) => !['t', '$t', 'String', 'Number', 'Math', 'Boolean'].includes(n))
      const chained = /\.(toLocaleString|toFixed|filter|map|reduce|sort|find|toLocaleDateString)\(/.test(code)
      if (calls.length || chained) acc.callsInRender.push({ line: e.line, inFor, code: code.length > 100 ? code.slice(0, 97) + '...' : code, calls })
    }
    if (code.length > 80) acc.longExpressions.push({ line: e.line, length: code.length, code: code.slice(0, 80) + '...' })
  }

  for (const c of ast.children) walk(c, false)
  return subtrees
}

// ---------- script analysis ----------
function analyzeScript(src, startLine, file, acc, fnIndex) {
  const count = (re) => (src.match(re) || []).length
  acc.reactivity = {
    ref: count(/\bref\s*\(/g),
    reactive: count(/\breactive\s*\(/g),
    shallowRef: count(/\bshallowRef\s*\(/g),
    computed: count(/\bcomputed\s*\(/g),
    watch: count(/\bwatch\s*\(/g),
    watchEffect: count(/\bwatchEffect\s*\(/g),
    deepWatch: count(/deep\s*:\s*true/g),
  }
  acc.imports = [...src.matchAll(/import\s+(?:[\s\S]*?)\s+from\s+['"]([^'"]+)['"]/g)].map((m) => m[1])

  // Named functions: `function foo(` and `const foo = (...) =>` / `const foo = async (...) =>`
  const re = /(?:^|\n)[ \t]*(?:async\s+)?function\s+([\w$]+)\s*\([^)]*\)\s*\{|(?:^|\n)[ \t]*const\s+([\w$]+)\s*=\s*(?:async\s*)?(?:\([^)]*\)|[\w$]+)\s*=>\s*\{/g
  let m
  while ((m = re.exec(src))) {
    const name = m[1] || m[2]
    const open = re.lastIndex - 1
    let depth = 0, i = open
    for (; i < src.length; i++) {
      if (src[i] === '{') depth++
      else if (src[i] === '}' && --depth === 0) break
    }
    const body = src.slice(open, i + 1)
    const line = startLine + src.slice(0, m.index).split('\n').length - (m[0].startsWith('\n') ? 0 : 1)
    const bodyLines = body.split('\n').length
    const norm = body.replace(/\/\/.*$/gm, '').replace(/\s+/g, ' ').trim()
    fnIndex.push({ file, name, line, bodyLines, h: hash(norm), trivial: norm.length < 40 })
  }

  // computed() bodies that chain several array passes
  const cre = /const\s+([\w$]+)\s*=\s*computed\s*\(\s*\(\)\s*=>\s*\{/g
  while ((m = cre.exec(src))) {
    let depth = 0, i = cre.lastIndex - 1
    for (; i < src.length; i++) {
      if (src[i] === '{') depth++
      else if (src[i] === '}' && --depth === 0) break
    }
    const body = src.slice(cre.lastIndex, i)
    const passes = (body.match(/\.(filter|map|reduce|sort|forEach|find)\(/g) || []).length
    const lines = body.split('\n').length
    if (passes >= 3 || lines >= 30) acc.heavyComputed.push({ name: m[1], line: startLine + src.slice(0, m.index).split('\n').length - 1, arrayPasses: passes, lines })
  }
}

// ---------- style analysis ----------
function analyzeStyle(css, file, ruleIndex) {
  css = css.replace(/\/\*[\s\S]*?\*\//g, '')
  // Flatten one level of @media nesting; good enough for duplicate detection
  const re = /([^{}@]+)\{([^{}]*)\}/g
  let m, rules = 0
  while ((m = re.exec(css))) {
    rules++
    const decls = m[2].split(';').map((d) => d.trim().replace(/\s+/g, ' ')).filter(Boolean).sort()
    if (decls.length < 3) continue
    ruleIndex.push({ file, selector: m[1].trim().replace(/\s+/g, ' '), decls: decls.length, h: hash(decls.join(';')) })
  }
  return rules
}

// ---------- run ----------
const report = { files: [], duplicates: {} }
const allSubtrees = [], fnIndex = [], ruleIndex = []

for (const f of files) {
  const src = fs.readFileSync(f, 'utf8')
  const { descriptor, errors } = parse(src, { filename: f })
  const r = {
    file: rel(f),
    lines: src.split('\n').length,
    blocks: {},
    api: descriptor.scriptSetup ? 'script-setup' : /\bsetup\s*\(/.test(descriptor.script?.content || '') ? 'setup()' : descriptor.script ? 'options' : 'none',
    styleScoped: descriptor.styles.some((s) => s.scoped),
    vFor: [], vIfWithVFor: [], computedInLoopSource: [], callsInRender: [], longExpressions: [], inlineStyleBindings: [], heavyComputed: [],
    componentsUsed: new Set(),
    parseErrors: errors.map((e) => String(e.message || e)),
  }
  const blockLines = (b) => (b ? b.loc.end.line - b.loc.start.line + 1 : 0)
  r.blocks.template = blockLines(descriptor.template)
  r.blocks.script = blockLines(descriptor.scriptSetup || descriptor.script)
  r.blocks.style = descriptor.styles.reduce((n, s) => n + blockLines(s), 0)

  if (descriptor.template?.ast) allSubtrees.push(...analyzeTemplate(descriptor.template.ast, r.file, r))
  const script = descriptor.scriptSetup || descriptor.script
  if (script) analyzeScript(script.content, script.loc.start.line, r.file, r, fnIndex)
  r.cssRules = descriptor.styles.reduce((n, s) => n + analyzeStyle(s.content, r.file, ruleIndex), 0)
  r.componentsUsed = [...r.componentsUsed]
  report.files.push(r)
}

// Duplicate template subtrees: keep the largest, drop ones nested inside an already-reported group
const byHash = {}
for (const s of allSubtrees) (byHash[s.h] ||= []).push(s)
const groups = Object.values(byHash).filter((g) => g.length >= 2).sort((a, b) => b[0].size - a[0].size)
const covered = []
const isCovered = (s) => covered.some((c) => c.file === s.file && s.line >= c.line && s.endLine <= c.endLine)
report.duplicates.templateBlocks = []
for (const g of groups) {
  const fresh = g.filter((s) => !isCovered(s))
  if (fresh.length < 2) continue
  covered.push(...fresh)
  report.duplicates.templateBlocks.push({ elements: g[0].size, root: g[0].tag + (g[0].cls ? '.' + g[0].cls.trim().split(/\s+/).join('.') : ''), at: fresh.map((s) => `${s.file}:${s.line}`) })
}

// Identical CSS declaration blocks across 2+ files
const cssBy = {}
for (const r of ruleIndex) (cssBy[r.h] ||= []).push(r)
report.duplicates.cssRules = Object.values(cssBy)
  .filter((g) => new Set(g.map((r) => r.file)).size >= 2)
  .map((g) => ({ decls: g[0].decls, selectors: [...new Set(g.map((r) => r.selector))], files: [...new Set(g.map((r) => r.file))] }))
  .sort((a, b) => b.files.length * b.decls - a.files.length * a.decls)

// Identical function bodies, and same-named functions across files (likely shared helpers)
const fnBy = {}
for (const fn of fnIndex) if (!fn.trivial) (fnBy[fn.h] ||= []).push(fn)
report.duplicates.identicalFunctions = Object.values(fnBy)
  .filter((g) => g.length >= 2)
  .map((g) => ({ names: [...new Set(g.map((f) => f.name))], lines: g[0].bodyLines, at: g.map((f) => `${f.file}:${f.line}`) }))
const nameBy = {}
for (const fn of fnIndex) (nameBy[fn.name] ||= []).push(fn)
report.duplicates.sameNameFunctions = Object.entries(nameBy)
  .filter(([, g]) => new Set(g.map((f) => f.file)).size >= 2)
  .map(([name, g]) => ({ name, distinctBodies: new Set(g.map((f) => f.h)).size, at: g.map((f) => `${f.file}:${f.line}`) }))
  .sort((a, b) => b.at.length - a.at.length)

if (asJson) {
  console.log(JSON.stringify(report, null, 2))
  process.exit(0)
}

// ---------- markdown output ----------
const out = []
const p = (s = '') => out.push(s)
p(`# Vue component metrics (${files.length} file${files.length === 1 ? '' : 's'})`)
p()
p('| File | Lines | Tpl | Script | Style | API | ref | computed | watch | v-for | calls in render |')
p('|---|---|---|---|---|---|---|---|---|---|---|')
for (const r of [...report.files].sort((a, b) => b.lines - a.lines)) {
  const rx = r.reactivity || {}
  p(`| ${r.file} | ${r.lines} | ${r.blocks.template} | ${r.blocks.script} | ${r.blocks.style} | ${r.api} | ${rx.ref ?? 0} | ${rx.computed ?? 0} | ${(rx.watch ?? 0) + (rx.watchEffect ?? 0)}${rx.deepWatch ? ` (${rx.deepWatch} deep)` : ''} | ${r.vFor.length} | ${r.callsInRender.length} |`)
}
p()
p('## Per-file signals')
for (const r of report.files) {
  const items = []
  for (const v of r.vFor) if (v.issue) items.push(`- L${v.line} v-for \`${v.expr}\`: ${v.issue === 'missing-key' ? 'no :key' : `keyed by index \`${v.key}\``}`)
  for (const v of r.vIfWithVFor) items.push(`- L${v.line} v-if on the same element as v-for \`${v.expr}\``)
  for (const v of r.computedInLoopSource) items.push(`- L${v.line} v-for source is computed inline: \`${v.expr}\``)
  for (const c of r.callsInRender.filter((c) => c.inFor)) items.push(`- L${c.line} call inside v-for (runs per item per render): \`${c.code}\``)
  const outside = r.callsInRender.filter((c) => !c.inFor)
  if (outside.length) items.push(`- ${outside.length} call(s) in render expressions outside loops, lines ${outside.map((c) => c.line).join(', ')}`)
  for (const h of r.heavyComputed) items.push(`- L${h.line} computed \`${h.name}\`: ${h.lines} lines, ${h.arrayPasses} array passes`)
  if (r.longExpressions.length) items.push(`- ${r.longExpressions.length} template expression(s) over 80 chars, lines ${r.longExpressions.map((e) => e.line).join(', ')}`)
  if (r.inlineStyleBindings.length) items.push(`- ${r.inlineStyleBindings.length} :style binding(s), lines ${r.inlineStyleBindings.map((e) => e.line).join(', ')}`)
  if (r.parseErrors.length) items.push(`- parse errors: ${r.parseErrors.join('; ')}`)
  if (!items.length) continue
  p()
  p(`### ${r.file}`)
  items.forEach((i) => p(i))
}
if (files.length > 1) {
  p()
  p('## Cross-file duplication')
  const d = report.duplicates
  p()
  p(`### Repeated template structures (${d.templateBlocks.length})`)
  for (const t of d.templateBlocks.slice(0, 15)) p(`- <${t.root}> (${t.elements} elements) x${t.at.length}: ${t.at.join(', ')}`)
  p()
  p(`### Identical CSS declaration blocks across files (${d.cssRules.length})`)
  for (const c of d.cssRules.slice(0, 20)) p(`- ${c.decls} decls, selectors \`${c.selectors.join('`, `')}\` in ${c.files.length} files: ${c.files.join(', ')}`)
  p()
  p(`### Identical function bodies (${d.identicalFunctions.length})`)
  for (const f of d.identicalFunctions) p(`- \`${f.names.join('` / `')}\` (${f.lines} lines): ${f.at.join(', ')}`)
  p()
  p(`### Same function name in several files (${d.sameNameFunctions.length})`)
  for (const f of d.sameNameFunctions.slice(0, 20)) p(`- \`${f.name}\` in ${f.at.length} places, ${f.distinctBodies} distinct bod${f.distinctBodies === 1 ? 'y' : 'ies'}: ${f.at.join(', ')}`)
}
console.log(out.join('\n'))
