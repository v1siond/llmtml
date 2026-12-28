// The data the compiler works on: lines, definitions, files and the meanings a name can have.

const CONTENT = new Map([
  ['hook_name', 'name'], ['process_name', 'name'], ['rule_name', 'name'],
  ['hook_description', 'description'], ['process_description', 'description'], ['rule_description', 'description'],
  ['process_rules', 'rules'], ['rule', 'rule'], ['exception', 'exception'], ['process', 'process'],
])

/** One line of a file, with the lines indented under it. `text` leaves out the brackets of a tag and the dash of a
 * line of text. A `set` line sets a value inside an action. */
export type Node = { path: string; line: number; type: 'tag' | 'dash' | 'plain' | 'set'; text: string; children: Node[] }

/** A line written under a tag, with its list and the block under it. */
export type Entry = { node: Node; text: string; items: string[]; children: Node[] }

/** What `<define name>` says. `entries` are the lines written under it. */
export type Definition = { is: 'definition'; name: string; node: Node; entries: Entry[]; kind?: Definition }

/** One file of the source folder, read into lines and definitions. */
export type Source = { is: 'source'; path: string; nodes: Node[]; definitions: Definition[] }

export type Variable = { is: 'variable'; name: string }

/** A name that two programs give different meanings, so a file they share can't pick one. */
export type Conflict = { is: 'conflict'; places: string[] }

export type Meaning = Definition | Source | Variable | Conflict
export type NameTable = Map<string, Meaning>

/** A fault in a program. It stops the file it is in, and the command prints it with the file and the line. */
export class LlmtmlError extends Error {
  constructor(node: Node, text: string) {
    super(`${node.path}:${node.line}: ${text}`)
  }
}

/** What a tag holds, when it is one of the tags that hold content. */
export const content = (node: Node): string | undefined =>
  node.type === 'tag' ? CONTENT.get(key(node.text)) : undefined

/** The first word of a tag. */
export const keyword = (node: Node): string | undefined =>
  node.type === 'tag' ? small(node.text.split(' ')[0]) : undefined

/** Names ignore case, and a space is the same as an underscore. */
export const key = (name: string): string => small(trim(name).replace(/[ _]+/g, '_'))

/** The text in small letters. We don't leave this to the language, because each one ignores case in its own way. For us
 * two letters are the same one only when each is the capital or the small letter of the other, so İ, ß and ς are the
 * same as no other letter. */
export const small = (text: string): string => [...text].map(smallLetter).join('')

/** A dot after a space, a slash or another dot belongs to a path, as in `../..` and `git add .`,
 * and so do two dots, as in `git diff main..`. */
export const FULL_STOP = String.raw`(?<=[^ /\\.])(?:\.(?!\.)|\.{3,})`
export const SENTENCE_END = `(?:${FULL_STOP}|[!?])`

const LAST_STOP = new RegExp(`${FULL_STOP}$`, 'u')
export const withoutFullStop = (words: string): string => words.replace(LAST_STOP, '')

/** True when the text ends in a path that ends in a slash or in dots. A full stop after it would make another path. */
export const hasPathAtEnd = (words: string): boolean => /[./\\]$/.test(words)

/** A pattern that finds the words in small letters and in capitals. */
export const anyCase = (words: string): string => [...words].map(bothCases).join('')

function bothCases(letter: string): string {
  const [one, other] = [smallLetter(letter), capital(letter)]
  return one === other ? one : `[${one}${other}]`
}

const smallLetter = (letter: string): string =>
  letter.toLowerCase().toUpperCase() === letter ? letter.toLowerCase() : letter

const capital = (letter: string): string =>
  letter.toUpperCase().toLowerCase() === letter ? letter.toUpperCase() : letter

export const walk = (nodes: Node[]): Node[] => nodes.flatMap((node) => [node, ...walk(node.children)])

export const outputPath = (path: string): string => path.replace(/\.[^./]*$/, '') + '.md'

/** Inside a line the only white space is the space. */
export const trim = (text: string): string => text.replace(/^ +| +$/g, '')

/** Orders texts by their bytes, the same in every language. */
export const byBytes = (one: string, other: string): number => Buffer.compare(Buffer.from(one), Buffer.from(other))
