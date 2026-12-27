// Translates a folder of llmtml into a folder of instruction files.
// Run: node compiler/typescript/compile.ts <source folder> <output folder> [--path name=folder]
import { existsSync, mkdirSync, statSync, writeFileSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { Folder } from './folder.ts'
import { Names } from './names.ts'
import { byBytes, LlmtmlError, outputPath } from './nodes.ts'
import { Translator } from './translator.ts'

const USAGE = 'Usage: <source folder> <output folder> [--path name=folder]'

/** What went wrong, one message a line. */
class Stop extends Error {}

/** Runs the command and gives the text to print. */
function run(args: string[]): string {
  const { source, output, triggerPaths } = readArguments(args)
  checkFolders(source, output)
  const folder = new Folder(source, triggerPaths)
  stopOn(folder.errors)
  stopOn(sameTargets(folder))
  const names = new Names(folder)
  stopOn(names.errors)
  const files = translate(folder, names)
  files.forEach(([path, text]) => write(output, path, text))
  return printed(files.length, folder.leftOut)
}

function write(output: string, path: string, text: string): void {
  const target = join(output, path)
  try {
    mkdirSync(dirname(target), { recursive: true })
    writeFileSync(target, text)
  } catch {
    throw new Stop(`${path} can't be written in ${output}`)
  }
}

function readArguments(args: string[]): { source: string; output: string; triggerPaths: Map<string, string> } {
  const folders: string[] = []
  const triggerPaths = new Map<string, string>()
  const rest = args.values()
  for (const argument of rest) {
    if (!argument.startsWith('--')) {
      folders.push(argument)
      continue
    }
    const given = argument === '--path' ? /^([^=]+)=(.+)$/s.exec(rest.next().value ?? '') : null
    if (!given) throw new Stop(USAGE)
    triggerPaths.set(given[1], given[2].replace(/^\/+|\/+$/g, ''))
  }
  const [source, output] = folders
  if (folders.length !== 2) throw new Stop(USAGE)
  return { source, output, triggerPaths }
}

function checkFolders(source: string, output: string): void {
  if (!statSync(source, { throwIfNoEntry: false })?.isDirectory()) throw new Stop(`${source} is not a folder`)
  const [inside, outside] = [source, output].map((folder) => join(resolve(folder), '/'))
  if (inside.startsWith(outside) || outside.startsWith(inside)) {
    throw new Stop("the output folder can't hold the source folder or be inside it")
  }
  if (statSync(existing(resolve(output))).isDirectory()) return
  throw new Stop(`${output} can't be a folder, because there is a file in its place`)
}

const existing = (path: string): string => (existsSync(path) ? path : existing(dirname(path)))

function sameTargets(folder: Folder): string[] {
  const first = new Map<string, string>()
  const clashes: [string, string][] = []
  for (const { path } of folder.sources) {
    const target = outputPath(path)
    if (first.has(target)) clashes.push([target, path])
    if (!first.has(target)) first.set(target, path)
  }
  return clashes.sort(([one], [other]) => byBytes(one, other))
    .map(([target, path]) => `${path}: ${first.get(target)} is also written to ${target}, rename one of them`)
}

function translate(folder: Folder, names: Names): [string, string][] {
  const translator = new Translator(names)
  const files: [string, string][] = []
  const errors: string[] = []
  for (const source of folder.sources) {
    try {
      files.push([outputPath(source.path), translator.translate(source)])
    } catch (error) {
      if (!(error instanceof LlmtmlError)) throw error
      errors.push(error.message)
    }
  }
  stopOn(errors)
  return files
}

function stopOn(errors: string[]): void {
  if (errors.length) throw new Stop([...new Set(errors)].join('\n'))
}

function printed(count: number, leftOut: string[]): string {
  const files = count === 1 ? '1 file written\n' : `${count} files written\n`
  const names = leftOut.map((path) => `  ${path}\n`).join('')
  return leftOut.length ? `${files}Left out, because they hold no llmtml:\n${names}` : files
}

try {
  process.stdout.write(run(process.argv.slice(2)))
} catch (error) {
  if (!(error instanceof Stop)) throw error
  process.stderr.write(`${error.message}\n`)
  process.exitCode = 1
}
