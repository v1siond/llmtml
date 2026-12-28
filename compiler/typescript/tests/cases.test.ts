// Runs the command on every case in compiler/cases and compares what it writes and prints, byte for byte.
// The README of that folder says what a case holds.
// Run: node --test compiler/typescript/tests/cases.test.ts
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { existsSync, mkdtempSync, readdirSync, readFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { test } from 'node:test'

const COMMAND = join(import.meta.dirname, '..', 'compile.ts')
const CASES = join(import.meta.dirname, '..', '..', 'cases')

function files(folder: string): Record<string, string> {
  if (!existsSync(folder)) return {}
  const found = readdirSync(folder, { recursive: true, withFileTypes: true }).filter((item) => item.isFile())
  const paths = found.map((item) => join(item.parentPath, item.name)).sort()
  return Object.fromEntries(paths.map((path) => [path.slice(folder.length), readFileSync(path, 'latin1')]))
}

for (const item of readdirSync(CASES, { withFileTypes: true }).filter((found) => found.isDirectory())) {
  test(item.name, (context) => {
    const folder = join(CASES, item.name)
    const scratch = mkdtempSync(join(tmpdir(), 'llmtml-'))
    context.after(() => rmSync(scratch, { recursive: true }))
    const output = join(scratch, 'output')
    const written = join(folder, 'arguments.txt')
    const text = existsSync(written) ? readFileSync(written, 'utf8') : 'source\n{output}\n'
    const args = text.replace('{output}', output).split('\n').filter(Boolean)
    const expected = {
      printed: readFileSync(join(folder, 'printed.txt'), 'utf8'),
      files: files(join(folder, 'expected')),
      status: existsSync(join(folder, 'expected')) ? 0 : 1,
    }
    // The second run writes over the first one and must change nothing.
    for (let run = 0; run < 2; run++) {
      const done = spawnSync(process.execPath, [COMMAND, ...args], { cwd: folder, encoding: 'utf8' })
      assert.deepEqual({ printed: done.stdout + done.stderr, files: files(output), status: done.status }, expected)
    }
  })
}
