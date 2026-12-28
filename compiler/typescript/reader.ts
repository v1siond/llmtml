// Reads the text of a file into lines with their blocks, and into the names it defines.
//
// A line ends with a line feed, a carriage return or both. A tab goes to the next fourth column, so inside a line
// the only white space is the space.
import { anyCase, content, FULL_STOP, key, keyword, LlmtmlError, trim, walk } from './nodes.ts'
import type { Definition, Entry, Node, Source } from './nodes.ts'

// In every pattern with a wildcard the flag s makes it match the line separators of Unicode, as in the other languages.
const RESERVED = new RegExp(
  `^(?:${anyCase('add to|define|else|if|load|start|for each|repeat|return|takes')})(?![\\p{L}\\p{N}_\\-])`, 'u')
const OPENING = new RegExp(`^<(?:${anyCase('define|load')}) [^<>]+>`)
const LOAD = new RegExp(`^${anyCase('load')} +(.+) +${anyCase('from')} +(.+)$`, 's')
const AS = new RegExp(`^(.*?) +${anyCase('as')} +(.*)$`, 's')
const IF = new RegExp(`(?<![\\p{L}\\p{N}_\\-])${anyCase('if')}(?![\\p{L}\\p{N}_\\-])`, 'u')

export function read(path: string, text: string): Source {
  const nodes = tree(lines(text).flatMap((line, index) => nodeOf(path, index + 1, line)))
  nodes.forEach(findValues)
  nodes.forEach(checkContent)
  return { is: 'source', path, nodes, definitions: definitions(nodes) }
}

function checkContent(node: Node): void {
  if (content(node) === 'process' && !node.children.length) {
    throw new LlmtmlError(node, `<${node.text}> has nothing written under it`)
  }
  if (content(node) && content(node) !== 'process') contentLines(node)
}

/** A Markdown file belongs to llmtml when its first line, comments aside, is a definition or a load. */
export function isLlmtml(text: string): boolean {
  const first = lines(text).map(trim).find((line) => line && !line.startsWith('#')) ?? ''
  return OPENING.test(first)
}

const lines = (text: string): string[] => text.split(/\r\n|\r|\n/).map(expandTabs)

function expandTabs(line: string): string {
  const parts = line.split('\t')
  const last = parts.pop() ?? ''
  return parts.map((part) => part + ' '.repeat(4 - ([...part].length % 4))).join('') + last
}

/** The line with its indentation, or nothing for an empty line and a comment. */
function nodeOf(path: string, line: number, raw: string): [number, Node][] {
  const written = raw.replace(/ +$/, '').replace(/( {2,}|(?<=>) +)# .*$/s, '')
  const text = trim(written)
  if (!text || text.startsWith('#')) return []
  const indent = written.length - written.replace(/^ +/, '').length
  if (text.startsWith('- ')) return [[indent, { path, line, type: 'dash', text: trim(text.slice(2)), children: [] }]]
  if (!text.startsWith('<')) return [[indent, { path, line, type: 'plain', text, children: [] }]]
  const node: Node = { path, line, type: 'tag', text: trim(text.slice(1, -1)), children: [] }
  checkBrackets(text, node)
  return [[indent, node]]
}

function checkBrackets(text: string, node: Node): void {
  if (text.startsWith('</')) throw new LlmtmlError(node, 'a tag has no closing tag, its block ends with its indentation')
  // With a space on both sides `<` and `>` are comparisons, the same rule as the syntax highlight in vscode/.
  const marks = [...text.replace(/(?<= )[<>]=?(?= )/g, '.')]
  const change: Record<string, number> = { '<': 1, '>': -1 }
  let depth = 0
  const closedAt = marks.findIndex((mark) => (depth += change[mark] ?? 0) === 0)
  if (closedAt === -1) throw new LlmtmlError(node, 'a tag is not closed on its line')
  if (closedAt === marks.length - 1) return
  throw new LlmtmlError(node, 'there is text after the tag, write the instruction as a line that begins with a dash')
}

function tree(indented: [number, Node][]): Node[] {
  const roots: Node[] = []
  const blocks: [number, Node[]][] = [[-1, roots]]
  for (const [indent, node] of indented) {
    while (blocks[blocks.length - 1][0] >= indent) blocks.pop()
    blocks[blocks.length - 1][1].push(node)
    blocks.push([indent, node.children])
  }
  return withLists(roots)
}

/** A list can also begin right under its line, without going further in. */
function withLists(nodes: Node[]): Node[] {
  const found: Node[] = []
  let position = 0
  while (position < nodes.length) {
    const node = nodes[position]
    position += 1
    const children = withLists(node.children)
    while (node.type === 'dash' && listLength(nodes, position)) {
      children.push(...nodes.slice(position, position + listLength(nodes, position)))
      position += listLength(nodes, position)
    }
    found.push({ ...node, children })
  }
  return found
}

/** How many lines a list takes from its [ to its ], or 0 when none begins here. */
function listLength(nodes: Node[], start: number): number {
  if (nodes[start]?.type !== 'plain' || nodes[start].text !== '[') return 0
  const end = nodes.findIndex((node, index) => index > start && (node.type !== 'plain' || node.text === ']'))
  return nodes[end]?.type === 'plain' ? end - start + 1 : 0
}

/** Finds the lines that set a value inside an action. An action is a definition with a dash or a tag, and in any other
 * definition such a line is text. */
function findValues(node: Node): void {
  if (![undefined, 'process'].includes(content(node))) return
  if (node.type === 'dash') checkValues(node)
  const isAction = keyword(node) === 'define' && !node.children.every(isPlain)
  for (const child of node.children) {
    if (isAction && assignment(child)) child.type = 'set'
    findValues(child)
  }
}

function checkValues(node: Node): void {
  let inList = false
  for (const line of withPlainLines(node).slice(1)) {
    if (line.text === '[' || line.text === ']') inList = line.text === '['
    if (inList || !/^\p{L}[\p{L}\p{N}_\-]* *=(?!=)/u.test(line.text)) continue
    throw new LlmtmlError(line, 'name = value sets nothing under a line with a dash, write it in the column of that dash')
  }
}

function definitions(nodes: Node[]): Definition[] {
  const found = walk(nodes).filter((node) => keyword(node) === 'define').map(definition)
  const seen = new Map<string, Definition>()
  for (const one of found) {
    const first = seen.get(key(one.name))
    if (first) throw new LlmtmlError(one.node, `${one.name} is already defined at line ${first.node.line}`)
    seen.set(key(one.name), one)
  }
  return found
}

function definition(node: Node): Definition {
  const name = trim(node.text.slice('define'.length))
  checkName(name, node)
  return { is: 'definition', name, node, entries: entries(node) }
}

/** Stops at a name that the language doesn't allow, wherever a line introduces it. */
export function checkName(name: string, node: Node): void {
  if (!/^\p{L}[\p{L}\p{N}_ \-]*$/u.test(name)) {
    throw new LlmtmlError(
      node, `'${name}' can't be a name, a name begins with a letter and holds letters, digits, _ and -`)
  }
  if (RESERVED.test(name)) {
    throw new LlmtmlError(node, `'${name}' begins with a keyword of the language, so it can't be a name`)
  }
}

const NOT_CONTINUED: Record<string, string> = {
  set: 'nothing can be written under a line that sets a value',
  tag: 'an instruction written out as text begins with a dash, and a line that continues it goes further in',
}

/** The lines written under a tag. A line with no dash continues the line above it, and [ ] holds a list. */
export function entries(node: Node): Entry[] {
  const found: Entry[] = []
  let inList = false
  for (const child of node.children.flatMap(withPlainLines)) {
    if (child.type !== 'plain') {
      found.push(entry(child))
      continue
    }
    const reason = NOT_CONTINUED[found.at(-1)?.node.type ?? '']
    if (reason) throw new LlmtmlError(child, reason)
    const block = child.children.find((one) => !isPlain(one))
    if (block && (found.length || child.text === '[')) {
      throw new LlmtmlError(block, 'only plain lines can be written in a list or under a line that continues another one')
    }
    if (!found.length) found.push({ ...entry(child), text: '' })
    if (child.text === '[' || child.text === ']') {
      inList = child.text === '['
      continue
    }
    const last = found[found.length - 1]
    if (inList) {
      last.items.push(trim(child.text.replace(/,+$/, '')))
      continue
    }
    last.text = trim(`${last.text} ${child.text}`)
  }
  if (!found.length || (!found[0].text && !found[0].items.length)) {
    throw new LlmtmlError(node, `<${node.text}> has nothing written under it`)
  }
  return found
}

const isPlain = (node: Node): boolean => node.type === 'plain'

const withPlainLines = (node: Node): Node[] =>
  node.type === 'tag' ? [node] : [node, ...node.children.filter(isPlain).flatMap(withPlainLines)]

const entry = (node: Node): Entry => ({
  node, text: node.text, items: [], children: node.children.filter((child) => node.type === 'tag' || !isPlain(child)),
})

/** The entries of a text that is read, where a line under another line is one more line of the text. */
export const linesOfText = (found: Entry[]): Entry[] =>
  found.flatMap((one) => [{ ...one, children: [] }, ...linesOfText(statements(one.children))])

/** The lines under a tag that holds text, such as a description or a rule. Each one begins with a dash. */
export function contentLines(node: Node): Entry[] {
  const found = linesOfText(entries(node))
  const other = found.find((line) => line.node.type !== 'dash')
  if (other) throw new LlmtmlError(other.node, `<${node.text}> holds text, and every line of it begins with a dash`)
  return found
}

/** The lines of a block that is carried out. */
export const statements = (nodes: Node[]): Entry[] =>
  nodes.map((node) => (node.type === 'dash' ? entries({ ...node, children: [node] })[0] : entry(node)))

/** What comes before `if`, and the condition, which runs to the end of the line. An `if` inside quotes or backticks
 * begins no condition. */
export function splitCondition(text: string): [string, string] {
  const found = IF.exec(maskQuoted(text))
  if (!found) return [trim(text), '']
  return [
    trim(text.slice(0, found.index)).replace(/[ ,]+$/, ''),
    withoutStop(trim(text.slice(found.index + 2)).replace(/[ ?:]+$/, '')),
  ]
}

/** The text without the mark that ends a sentence. The dots of a path stay. */
export const withoutStop = (text: string): string => text.replace(new RegExp(`(?:${FULL_STOP}|!)+$`, 'u'), '')

/** The text with everything in quotes or backticks covered, at the same positions. */
export const maskQuoted = (text: string): string =>
  text.replace(/"[^"]*"|`[^`]*`/g, (quoted) => '.'.repeat(quoted.length))

/** The names and the path of a load tag, or nothing when the tag holds none. */
export function loadParts(node: Node): { items: [string, string | undefined][]; path: string } | undefined {
  const parts = keyword(node) === 'load' ? LOAD.exec(node.text) : null
  return parts ? { items: parts[1].split(',').map(loadItem), path: parts[2] } : undefined
}

function loadItem(text: string): [string, string | undefined] {
  const parts = AS.exec(trim(text))
  return parts ? [parts[1], parts[2]] : [trim(text), undefined]
}

/** The name and the value of `name = value`. */
export function assignment(node: Node): [string, string] | undefined {
  const parts = ['plain', 'set'].includes(node.type) ? /^(\p{L}[\p{L}\p{N}_ \-]*?) *=(?!=) *(.*)$/su.exec(node.text) : null
  return parts ? [parts[1], parts[2]] : undefined
}

// definitions

/** A value is written without a dash. A placeholder is a value however it is written. */
export const isValue = (one: Definition): boolean => one.entries[0].node.type === 'plain' || isPlaceholder(one)

export const isPlaceholder = (one: Definition): boolean => /^\{[^{}]*\}$/.test(one.entries[0].text)

/** The items of a value that is a list. A list of one line is written in square brackets or with a space after each
 * comma, so the commas of a command make no list. A placeholder is never a list. */
export function listItems(one: Definition): string[] {
  const first = one.entries[0]
  if (!isValue(one) || isPlaceholder(one)) return []
  if (first.items.length) return first.items
  const inside = /^\[(.*)\]$/s.exec(first.text)?.[1]
  const isList = !first.text.includes('`') && (inside !== undefined || /^[^,]+(?:, [^,]*)+,?$/.test(first.text))
  return (inside ?? first.text).split(',').map(trim).filter((item) => isList && item)
}

/** Says whether it holds statements of its own: a tag, a value, or a condition with a block under it, also when they are
 * under one of its lines. They don't fit inside a sentence, so such a definition is only carried out. */
export const hasStatements = (one: Definition): boolean => one.entries.some(isStatement)

function isStatement(line: Entry): boolean {
  if (['tag', 'set'].includes(line.node.type)) return true
  return line.children.length > 0 && (splitCondition(line.text)[1] !== '' || statements(line.children).some(isStatement))
}

// files

export const contentOf = (source: Source, kind: string): Node[] => source.nodes.filter((node) => content(node) === kind)

export const isProcess = (source: Source): boolean => contentOf(source, 'process').length > 0

/** The name the file gives itself, or its file name. */
export const title = (source: Source): string =>
  trim(contentOf(source, 'name').flatMap(entries).flatMap((line) => [line.text, ...line.items]).join(' ')) || fileName(source)

export const fileName = (source: Source): string => source.path.replace(/^.*\//s, '').replace(/\.[^.]*$/, '')

/** Says whether the file only defines names for other files. */
export const onlyDefines = (source: Source): boolean =>
  source.nodes.every((node) => ['define', 'load'].includes(keyword(node) ?? ''))
