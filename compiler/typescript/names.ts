// Resolves every load statement of the folder before anything is translated.
import { dirname } from 'node:path'
import type { Folder } from './folder.ts'
import { byBytes, content, key, keyword, LlmtmlError, walk } from './nodes.ts'
import type { Meaning, NameTable, Node, Source } from './nodes.ts'
import { assignment, checkName, fileName, isProcess, loadParts, onlyDefines, title } from './reader.ts'
import { isSame, merge, place } from './scope.ts'

/** `own` holds every name a file defines or loads, by file. */
export class Names {
  folder: Folder
  own = new Map<string, NameTable>()
  errors: string[] = []
  // The names each load line introduces, by file and line.
  #loads = new Map<string, NameTable>()

  constructor(folder: Folder) {
    this.folder = folder
    folder.sources.forEach((source) => this.#resolve(source))
  }

  #resolve(source: Source): void {
    const own = defined(source)
    this.own.set(source.path, own)
    try {
      walk(source.nodes).forEach((node) => this.#resolveLine(node, own))
    } catch (error) {
      if (!(error instanceof LlmtmlError)) throw error
      this.errors.push(error.message)
    }
  }

  #resolveLine(node: Node, own: NameTable): void {
    const parts = loadParts(node)
    if (!parts || !this.#isPath(parts.path)) return
    if (node.children.length) throw new LlmtmlError(node.children[0], 'nothing can be written under a load statement')
    const target = this.folder.find(parts.path)
    if (target === undefined) throw new LlmtmlError(node, `${parts.path} is not in the source folder`)
    const loaded: NameTable = new Map()
    for (const [name, newName] of parts.items) {
      const meaning = this.#meaning(node, target, name, own)
      const knownAs = newName ?? (meaning.is === 'definition' ? meaning.name : name)
      checkName(knownAs, node)
      const newKey = key(knownAs)
      const known = own.get(newKey)
      if (known && !isSame(known, meaning)) {
        throw new LlmtmlError(node, `${newKey} already has a meaning in this file, from ${place(known)}`)
      }
      loaded.set(newKey, meaning)
      own.set(newKey, meaning)
    }
    this.#loads.set(`${node.path}:${node.line}`, loaded)
  }

  /** Anything else after `from` is a name of the program or plain words, so the line is an instruction. */
  #isPath(path: string): boolean {
    const looksLikeOne = !path.includes(' ') && (path.includes('/') || /\.(md|llmtml)$/.test(path))
    return looksLikeOne || this.folder.find(path) !== undefined
  }

  #meaning(node: Node, target: string, name: string, own: NameTable): Meaning {
    if (this.folder.isFolder(target)) return this.#process(node, target, name)
    const definitions = defined(this.folder.source(target))
    const whole = definitions.get(key(name))
    if (whole) return whole
    const [kindName, ...others] = name.split(' ')
    const thing = definitions.get(key(others.join(' ')))
    if (thing?.is !== 'definition') throw new LlmtmlError(node, `${target} does not define ${name}`)
    const kind = own.get(key(kindName))
    if (kind?.is !== 'definition') {
      throw new LlmtmlError(node, `${kindName} was never loaded or defined above this line`)
    }
    return { ...thing, kind }
  }

  /** The file with that name wins, then the file whose Process Name is that name. */
  #process(node: Node, target: string, name: string): Source {
    const inside = this.folder.sources.filter((source) => dirname(source.path) === target && isProcess(source))
    const found = inside.find((source) => key(fileName(source)) === key(name)) ??
      inside.find((source) => key(title(source)) === key(name))
    if (!found) throw new LlmtmlError(node, `${target} has no process named ${name}`)
    return found
  }

  /** The names a load line introduces, with the names its processes bring. Nothing when it loads nothing here. */
  loadedAt(node: Node): { loaded: NameTable; brought: NameTable } | undefined {
    const loaded = this.#loads.get(`${node.path}:${node.line}`)
    return loaded && { loaded, brought: this.#brought(loaded) }
  }

  #brought(loaded: NameTable): NameTable {
    const sorted = [...loaded].sort(([one], [other]) => byBytes(one, other)).map(([, meaning]) => meaning)
    const processes = sorted.filter((meaning) => meaning.is === 'source')
    return processes.reduce((names, process) => merge(names, this.ownOf(process.path)), new Map())
  }

  ownOf(path: string): NameTable {
    return this.own.get(path) ?? new Map()
  }

  /** The names a process has from the programs that load it. A process is carried out inside such a program, so it
   * knows what the program knows. */
  inherited(source: Source, seen: string[] = []): NameTable {
    if (seen.includes(source.path)) return new Map()
    const programs = this.folder.sources.filter((program) =>
      [...this.ownOf(program.path).values()].some((meaning) => meaning.is === 'source' && meaning.path === source.path))
    return programs.reduce((names: NameTable, program) => {
      const own = this.ownOf(program.path)
      const around = this.inherited(program, [source.path, ...seen])
      return merge(names, new Map([...around, ...this.#brought(own), ...this.#variables(program, source), ...own]))
    }, new Map())
  }

  /** What a program sets, itself or in the files it loads from. We can't know the order from here, so a process knows
   * all of it. */
  #variables(program: Source, process: Source): NameTable {
    const reached = new Set([process.path])
    const following = [program.path]
    for (const path of following) {
      if (reached.has(path)) continue
      reached.add(path)
      following.push(...[...this.ownOf(path).values()].flatMap(writtenIn))
    }
    const others = [...reached].filter((path) => path !== process.path && path !== program.path).sort(byBytes)
    const sources = [...others.map((path) => this.folder.source(path)), program]
    return assignedIn(sources)
  }

  /** Every value of the folder and every definition of the files that only define names, for a text that names what its
   * program loads or sets. */
  all(): NameTable {
    const defines = this.folder.sources.filter(onlyDefines)
    const definitions = defines.reduce((names: NameTable, source) => merge(names, defined(source)), new Map())
    return new Map([...assignedIn(this.folder.sources), ...definitions])
  }
}

/** The names a file defines itself. They hold in the whole file. */
export const defined = (source: Source): NameTable => new Map(source.definitions.map((one) => [key(one.name), one]))

function writtenIn(meaning: Meaning): string[] {
  if (meaning.is === 'source') return [meaning.path]
  return meaning.is === 'definition' ? [meaning.node.path] : []
}

const assignedIn = (sources: Source[]): NameTable => new Map(sources.flatMap((source) => [...assigned(source.nodes)]))

function assigned(nodes: Node[]): NameTable {
  const names = nodes.flatMap(carriedOut).flatMap((line) => assignment(line)?.[0] ?? [])
  return new Map(names.map((name) => [key(name), { is: 'variable', name }]))
}

/** The plain lines that can set a value. A plain line under a dash or a definition is text, so it sets nothing. */
function carriedOut(node: Node): Node[] {
  if (['plain', 'set'].includes(node.type)) return [node]
  if (![undefined, 'process'].includes(content(node))) return []
  const isBlock = node.type === 'tag' && keyword(node) !== 'define'
  return node.children.filter((child) => isBlock || child.type !== 'plain').flatMap(carriedOut)
}
