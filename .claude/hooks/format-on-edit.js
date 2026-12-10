// PostToolUse hook: runs prettier on the file Claude just edited or wrote.
// Claude Code passes hook input as JSON on stdin; the path is in tool_input.file_path.
const { execFileSync } = require('child_process')
const path = require('path')

let raw = ''
process.stdin.on('data', (chunk) => (raw += chunk))
process.stdin.on('end', () => {
  let file = ''
  try {
    file = JSON.parse(raw).tool_input?.file_path || ''
  } catch {
    process.exit(0)
  }
  // Only format frontend sources; leave Python, markdown, configs alone
  if (!/\.(js|mjs|vue|css)$/.test(file)) process.exit(0)
  // Only files inside client/, where .prettierrc.json defines the project style
  const clientDir = path.join(process.env.CLAUDE_PROJECT_DIR || process.cwd(), 'client')
  if (!path.resolve(file).startsWith(clientDir)) process.exit(0)
  try {
    execFileSync('npx', ['--yes', 'prettier', '--write', file], { cwd: clientDir, stdio: 'ignore', shell: true })
  } catch (e) {
    // Never block Claude on a formatter failure, but leave a trace for debugging
    console.error(`prettier failed for ${file}: ${e.message}`)
  }
  process.exit(0)
})
