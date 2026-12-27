// The files of the source folder. Every path in it is relative to that folder.
import { isUtf8 } from 'node:buffer'
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs'
import { join } from 'node:path'
import { byBytes, LlmtmlError } from './nodes.ts'
import type { Source } from './nodes.ts'
import { isLlmtml, read } from './reader.ts'

export class Folder {
  sources: Source[] = []
  leftOut: string[] = []
  errors: string[] = []
  root: string
  triggerPaths: Map<string, string>

  constructor(root: string, triggerPaths: Map<string, string>) {
    this.root = root
    this.triggerPaths = triggerPaths
    this.#files('').sort(byBytes).forEach((path) => this.#add(path))
  }

  /** A folder that is a link is not entered, because a link can lead back to a folder above it. */
  #files(inside: string): string[] {
    const visible = readdirSync(join(this.root, inside), { withFileTypes: true }).filter((item) => !item.name.startsWith('.'))
    return visible.flatMap((item) => {
      const path = inside ? `${inside}/${item.name}` : item.name
      if (item.isDirectory()) return this.#files(path)
      return /[^/]\.(llmtml|md)$/.test(path) && this.#stat(path)?.isFile() ? [path] : []
    })
  }

  #stat(path: string) {
    return statSync(join(this.root, path), { throwIfNoEntry: false })
  }

  #add(path: string): void {
    const text = decoded(readFileSync(join(this.root, path)))
    if (text === undefined) {
      this.errors.push(`${path}: the file is not UTF-8 text`)
      return
    }
    if (path.endsWith('.md') && !isLlmtml(text)) {
      this.leftOut.push(path)
      return
    }
    try {
      this.sources.push(read(path, text))
    } catch (error) {
      if (!(error instanceof LlmtmlError)) throw error
      this.errors.push(error.message)
    }
  }

  /** A page of documentation can be named in a load too, and it defines nothing. */
  source(path: string): Source {
    return this.sources.find((source) => source.path === path) ?? { is: 'source', path, nodes: [], definitions: [] }
  }

  isFolder(path: string): boolean {
    return this.#stat(path)?.isDirectory() ?? false
  }

  /** Finds what the path of a load names. The first part may be a name that the trigger gives. Its folder comes from
   * `--path`, and without one `<word>_folder_path` is the folder `<word>`. What isn't in that folder is looked up
   * from the source folder. */
  find(written: string): string | undefined {
    const path = clean(written)
    const [first, ...others] = path.split('/')
    const rest = others.join('/')
    const named = this.triggerPaths.get(first) ?? /^(.+)_folder_path$/s.exec(first)?.[1]
    const isGiven = named !== undefined && !this.#exists(first)
    const choices = isGiven ? [clean(`${named}/${rest}`), rest] : [path]
    return choices.find((choice) => choice !== '' && this.#exists(choice))
  }

  /** A path that leads out of the source folder names nothing in it. */
  #exists(path: string): boolean {
    return !path.startsWith('..') && existsSync(join(this.root, path))
  }
}

/** The path without empty parts, `.` and `..`. We do it ourselves, because each language cleans a path in its own way. */
function clean(path: string): string {
  const parts: string[] = []
  for (const part of path.split('/')) {
    const goesUp = part === '..' && parts.length > 0 && parts.at(-1) !== '..'
    if (goesUp) parts.pop()
    if (!goesUp && part !== '' && part !== '.') parts.push(part)
  }
  return parts.join('/')
}

/** The text of a file without its byte order mark, or nothing when it is not UTF-8. */
function decoded(bytes: Buffer): string | undefined {
  return isUtf8(bytes) ? new TextDecoder().decode(bytes) : undefined
}
