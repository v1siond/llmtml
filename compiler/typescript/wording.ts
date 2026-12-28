// Puts the meaning of a name in place of the name, inside a sentence or a condition.
//
// Every function gets the notes of the line so far and adds to them. A note is what a meaning says beyond the
// sentence that fits in the line.
import { firstLetter, lower, upper } from './markdown.ts'
import type { Line } from './markdown.ts'
import { anyCase, hasPathAtEnd, LlmtmlError, outputPath, SENTENCE_END, small, trim, withoutFullStop } from './nodes.ts'
import type { Definition, Entry, Meaning, NameTable, Node } from './nodes.ts'
import { hasStatements, isPlaceholder, isValue, linesOfText, listItems, maskQuoted, title } from './reader.ts'
import { isSame, place } from './scope.ts'
import type { Scope } from './scope.ts'

const DETERMINERS = anyCase(
  'a|an|the|every|each|any|no|this|that|these|those|another|some|my|your|his|her|its|our|their')
const WORD = '\\p{L}\\p{N}_'
const ARTICLE = new RegExp(`^(?:${anyCase('an?|the')}) +`)
const A_THING = new RegExp(`^${anyCase('an?')} +`)
const TRUTH = new RegExp(`^${anyCase('true (?:when|if)')} +`)
const AND_OR = new RegExp(`(?<![${WORD}\\-])(?:${anyCase('and|or')})(?![${WORD}\\-])`, 'u')
const OPERATOR = new RegExp(`( *, *(?:(?:${anyCase('and|or')}) +)?| +(?:${anyCase('and|or')}) +)`)
const NOT = anyCase('not')
const SINGLE_WORD = new RegExp(`^(?:${NOT} +)?(\\p{L}[${WORD}\\-]*)$`, 'u')
const THIS_IS_A = new RegExp(`^ *${anyCase('this is')} +(${NOT} +)?${anyCase('an?')} +(\\p{L}[${WORD} \\-]*)$`, 'u')
const WHOLE_SIDE = new RegExp(`^ *(${NOT} +)?<?(\\p{L}[${WORD} \\-]*?)>? *$`, 'u')
const VOWEL = new RegExp(`^(?:${anyCase('a|e|i|o|u')})`)
const VALUE_PATTERN = /<(?<brackets>\p{L}[^<>]*)>/gu
const UNDERSCORED = `(?<underscored>(?<![${WORD}\\/.\\-])\\p{L}[${WORD}\\-]*_[${WORD}\\-]*(?![${WORD}\\/\\-]|\\.[${WORD}]))`
// One word that follows `if` and is no name. The page on names writes `if exist`.
const PLAIN_CONDITIONS = ['exist', 'exists']

/** A name found in a text, with the text before and after it. */
type Match = { whole: string; determiner?: string; brackets?: string; written?: string; before: string; after: string }
/** Without `ends` something follows the text, so a long meaning is cut to its first sentence. With `value` only a name
 * in brackets is a name, because the text is a command or a path. */
type Options = { ends?: boolean; value?: boolean }

export class Wording {
  #ownOf: (path: string) => NameTable

  /** `ownOf` gives the names of a file, for the definitions written in it. */
  constructor(ownOf: (path: string) => NameTable) {
    this.#ownOf = ownOf
  }

  /** The text with every name replaced. */
  phrase(text: string, node: Node, scope: Scope, notes: Line[], { ends = true, value = false }: Options = {}): string {
    const pattern = value ? new RegExp(VALUE_PATTERN) : namePattern(scope)
    let done = ''
    let position = 0
    for (let found = pattern.exec(text); found; found = pattern.exec(text)) {
      const match = matchOf(found, text)
      done += text.slice(position, found.index)
      const words = this.#replacement(match, node, scope, notes, ends)
      position = found.index + match.whole.length + repeatedNoun(words, match) + extraStop(words, match.after)
      done += words === match.whole ? words : fittedIn(words, match, scope)
      pattern.lastIndex = position
    }
    return done + text.slice(position)
  }

  #replacement(match: Match, node: Node, scope: Scope, notes: Line[], ends: boolean): string {
    if (!match.written || (!match.brackets && inPath(match, scope))) return match.whole
    const meaning = known(match.written, node, scope)
    if (!match.brackets && isPlainWord(meaning, match.written, scope)) return match.whole
    if (meaning.is === 'variable') return afterDeterminer(match.determiner, apart(match, `the value of ${meaning.name}`), false)
    const isLast = ends && /^[ .!?]*$/.test(match.after)
    const words = this.meaning(meaning, node, scope, notes, isLast)
    const isAValue = meaning.is === 'definition' && isValue(meaning)
    const cut = !isAValue && (match.after || !isLast) ? withoutFullStop(words) : words
    return afterDeterminer(match.determiner, cut, isAValue)
  }

  /** The meaning as part of a sentence. What doesn't fit in the sentence goes to the notes. */
  meaning(meaning: Meaning, node: Node, scope: Scope, notes: Line[], ends: boolean): string {
    if (meaning.is === 'source') return `the process ${title(meaning)} (${outputPath(meaning.path)})`
    if (meaning.is !== 'definition') return place(meaning)
    if (isValue(meaning)) return this.value(meaning, node, scope, notes).join(', ')
    checkUsable(meaning, node, scope)
    const inner = scope.enter(meaning, this.#ownOf(meaning.node.path))
    const [first, ...others] = linesOfText(meaning.entries)
    if (ends && !others.length && !first.items.length) {
      const whole = this.phrase(first.text, first.node, inner, notes)
      this.noteKind(meaning, withoutFullStop(whole), scope, notes)
      return whole
    }
    const [sentence, rest] = firstSentence(first.text)
    // The list goes to a note, so the colon that opened it goes too.
    const opening = first.items.length ? sentence.replace(/:+$/, '') : sentence
    const words = this.phrase(opening, first.node, inner, notes, { ends: false })
    if (!isNoted(notes, meaning)) this.#noteRest(meaning, [{ ...first, text: rest }, ...others], inner, notes)
    this.noteKind(meaning, withoutFullStop(words), scope, notes)
    return words
  }

  /** What a value holds when it is a concept. */
  concept(one: Definition, node: Node, scope: Scope, notes: Line[]): string {
    const words = firstLetter(withoutFullStop(this.meaning(one, node, scope, notes, false)), lower)
    return TRUTH.test(words) ? `${words}, and to false when it isn't` : words
  }

  /** What a value holds: its items, or its text as the only one. Everything else written with it goes to the notes. */
  value(one: Definition, node: Node, scope: Scope, notes: Line[]): string[] {
    checkUsable(one, node, scope)
    const inner = scope.enter(one, this.#ownOf(one.node.path))
    const [first, ...others] = linesOfText(one.entries)
    const items = listItems(one)
    const parts = items.length
      ? items.map((item) => this.phrase(item, first.node, inner, notes, { ends: false }))
      : [this.phrase(first.text, first.node, inner, notes, { value: true })]
    // What the first line has besides the value: the text over a list, or the list under a placeholder.
    const over = items.length && first.items.length ? first.text.replace(/:+$/, '') : ''
    const beside = { ...first, text: over, items: items.length ? [] : first.items }
    if (!isNoted(notes, one)) this.#noteRest(one, [beside, ...others], inner, notes)
    this.noteKind(one, parts.join(', '), scope, notes)
    return parts
  }

  #noteRest(meaning: Definition, lines: Entry[], scope: Scope, notes: Line[]): void {
    const inner = scope.asCondition(false)
    for (const line of lines.filter(({ text, items }) => text || items.length)) {
      const words = this.phrase(line.text, line.node, inner, notes)
      const items = this.items(line, inner, notes)
      notes.push({ text: `Note: ${words || 'this list goes with it:'}`, items, place: place(meaning) })
    }
  }

  /** Adds what the kind of a definition says about it. One line says it once for each thing. */
  noteKind(one: Definition, words: string, scope: Scope, notes: Line[]): void {
    const { kind } = one
    if (!kind) return
    const both = `${place(one)} is ${place(kind)}`
    if (notes.some((note) => note.place === both)) return
    const inner = scope.enter(kind, this.#ownOf(kind.node.path)).asCondition(false)
    const lines = linesOfText(kind.entries)
    const whole = lines.map((line) => this.phrase(line.text, line.node, inner, notes)).join(' ')
    const items = lines.flatMap((line) => this.items(line, inner, notes))
    notes.push({ text: `Note: ${words} is ${whole}`, items, place: both })
  }

  /** The items of the list under a line, with their names replaced. */
  items(entry: Entry, scope: Scope, notes: Line[]): string[] {
    return entry.items.map((item) => this.phrase(item, entry.node, scope, notes))
  }

  /** The words of a condition. A name that is a whole condition, or a whole side of `and` and `or`, becomes a
   * statement, such as "this is an order that arrived after closing time". */
  condition(text: string, node: Node, outside: Scope, notes: Line[]): string {
    const scope = outside.asCondition(true)
    const word = SINGLE_WORD.exec(text)?.[1]
    if (word && !PLAIN_CONDITIONS.includes(small(word))) known(word, node, scope)
    let position = 0
    let afterName = false
    return maskQuoted(text).split(OPERATOR).map((masked, index, sides) => {
      const part = text.slice(position, position + masked.length)
      position += masked.length
      if (index % 2) return part
      // "you're a cook or waiter": the side after `or` leans on the words before it, so it is a statement only when its
      // meaning is one that can be true.
      const stated = this.#stated(part, afterName, index < sides.length - 1, node, scope, notes)
      afterName = stated === undefined ? endsWithName(part, scope) : afterName
      return stated ?? this.phrase(part, node, scope, notes, { ends: false })
    }).join('')
  }

  #stated(
    part: string, leans: boolean, goesOn: boolean, node: Node, scope: Scope, notes: Line[],
  ): string | undefined {
    const truth = THIS_IS_A.exec(part)
    const found = truth ?? WHOLE_SIDE.exec(part)
    const meaning = found ? scope.find(found[2]) : undefined
    const no = found?.[1] ? 'not ' : ''
    if (meaning?.is === 'variable' && !truth && !leans) return `${meaning.name} is ${no}true`
    if (meaning?.is !== 'definition' || scope.isOwn(meaning) || isValue(meaning)) return undefined
    if ((truth || leans) && !TRUTH.test(meaning.entries[0].text)) return undefined
    const words = withoutFullStop(this.meaning(meaning, node, scope, notes, false))
    if (!no || !TRUTH.test(words)) return statement(words, no, scope)
    // What comes after "it is not true that" belongs to it, so another side of the condition stays outside.
    const denied = `it is not true that ${statement(words, '', scope)}`
    return goesOn ? `(${denied})` : denied
  }
}

/** Says whether a definition is a concept that a value can hold: a thing, or something that is true or false. */
export function isConcept(one: Definition): boolean {
  const { text } = one.entries[0]
  return !hasStatements(one) && (A_THING.test(text) || TRUTH.test(text))
}

function namePattern(scope: Scope): RegExp {
  const words = scope.plainNames().map((name) => name.split('_').map(escape).map(anyCase).join('[ _]+')).join('|')
  const name = words ? `(?<name>(?<![${WORD}\\-])(?:${words})(?![${WORD}\\-]|\\.[${WORD}]))|` : ''
  return new RegExp(
    `(?<code>\`[^\`]*\`)|(?:(?<![${WORD}\\-])(?<determiner>${DETERMINERS}) +)?` +
    `(?:<(?<brackets>\\p{L}[^<>]*)>|${name}${UNDERSCORED})`, 'gu')
}

const escape = (word: string): string => word.replace(/[\\^$.*+?()[\]{}|]/g, (mark) => `\\${mark}`)

function matchOf(found: RegExpExecArray, text: string): Match {
  const { determiner, brackets, name, underscored } = found.groups ?? {}
  const [whole] = found
  const written = brackets ?? name ?? underscored
  return { whole, determiner, brackets, written, before: text.slice(0, found.index), after: text.slice(found.index + whole.length) }
}

/** The meaning of a name, or an error when it has none or more than one. */
export function known(name: string, node: Node, scope: Scope): Meaning {
  const meaning = scope.find(name)
  if (!meaning) throw new LlmtmlError(node, `${name} was never loaded or defined above this line`)
  if (meaning.is !== 'conflict') return meaning
  throw new LlmtmlError(node, `${name} has more than one meaning here, load it in this file: ${meaning.places.join(', ')}`)
}

/** Says whether a line opens with a value, which can be a command or a path and keeps its small letter. */
export function beginsWithValue(text: string, scope: Scope): boolean {
  const found = namePattern(scope).exec(text)
  if (!found || found.index > 0) return false
  const match = matchOf(found, text)
  const meaning = match.written && !match.determiner ? scope.find(match.written) : undefined
  if (!match.written || meaning?.is !== 'definition' || !isValue(meaning)) return false
  return match.brackets !== undefined || !(inPath(match, scope) || isPlainWord(meaning, match.written, scope))
}

/** The meaning with the letter and the brackets it needs in its place. A value keeps its first letter. */
function fittedIn(words: string, match: Match, scope: Scope): string {
  const meaning = scope.find(match.written ?? '')
  const isAValue = !match.determiner && meaning?.is === 'definition' && isValue(meaning)
  const fitted = isAValue ? words : sentenceCase(words, match.before)
  // In "no guest who eats and pays" the brackets begin after `no`. An article is a part of the meaning.
  const word = match.determiner ?? 'a'
  const begins = ['a', 'an'].includes(small(word)) ? 0 : word.length + 1
  return fitted.slice(0, begins) + inBrackets(fitted.slice(begins), scope)
}

/** A condition reads another way when a meaning brings its own `and` or `or`, so that meaning stays together. */
function inBrackets(words: string, scope: Scope): string {
  const isOpen = scope.inCondition && AND_OR.test(maskQuoted(words).replace(/\([^()]*\)/g, ''))
  return isOpen ? `(${words})` : words
}

/** A variable keeps its name, a placeholder is used in brackets or with its underscore, and a definition or a process
 * may use its own name as an ordinary word. */
function isPlainWord(meaning: Meaning, written: string, scope: Scope): boolean {
  if (meaning.is === 'variable') return true
  return scope.isOwn(meaning) || (meaning.is === 'definition' && isPlaceholder(meaning) && !written.includes('_'))
}

/** A word of a path is left alone. `accept/reject` is no path, because each side is a name. */
function inPath(match: Match, scope: Scope): boolean {
  const first = (match.before + match.whole).split(' ').at(-1) ?? ''
  const word = (first + match.after.split(' ')[0]).replace(/^[.,:;?!"'()]+|[.,:;?!"'()]+$/g, '')
  return word.includes('/') && !word.split('/').every((part) => scope.find(part))
}

/** Keeps a value apart from the letters it is written against, as in <attempts>-file. */
function apart(match: Match, words: string): string {
  const isJoinedBefore = !match.determiner && /[\p{L}\p{N}_\/\-]$/u.test(match.before)
  return isJoinedBefore || /^[\p{L}\p{N}_\/\-]/u.test(match.after) ? `(${words})` : words
}

function checkUsable(one: Definition, node: Node, scope: Scope): void {
  if (scope.isInside(one)) throw new LlmtmlError(node, `the definition of ${one.name} uses itself`)
  if (!hasStatements(one)) return
  throw new LlmtmlError(node, `${one.name} holds statements, so it is used only in a tag that begins with its name`)
}

const isNoted = (notes: Line[], meaning: Definition): boolean => notes.some((note) => note.place === place(meaning))

/** A path that ends in dots or a slash needs no full stop after it, because one more dot would make another path. */
const extraStop = (words: string, rest: string): number =>
  hasPathAtEnd(words) && /^\.(?![\p{L}\p{N}_.])/u.test(rest) ? 1 : 0

function statement(words: string, no: string, scope: Scope): string {
  if (TRUTH.test(words)) return inBrackets(words.replace(TRUTH, ''), scope)
  return ARTICLE.test(words) ? `this is ${no}${inBrackets(firstLetter(words, lower), scope)}` : no + inBrackets(words, scope)
}

function endsWithName(part: string, scope: Scope): boolean {
  const words = trim(part).split(' ')
  return [1, 2, 3].some((count) => scope.find(words.slice(-count).join(' '))?.is === 'definition')
}

function afterDeterminer(determiner: string | undefined, words: string, value: boolean): string {
  if (!determiner) return words
  if (value) return `${determiner} ${words}`
  if (!['a', 'an'].includes(small(determiner))) return `${determiner} ${words.replace(ARTICLE, '')}`
  const fitting = VOWEL.test(words) ? 'an' : 'a'
  const opened = ARTICLE.test(words) || TRUTH.test(words) ? words : `${fitting} ${words}`
  return firstLetter(opened, determiner.startsWith('A') ? upper : lower)
}

/** A sentence opens with a capital. An article that opened a definition loses its own in the middle of one. */
function sentenceCase(words: string, written: string): string {
  const before = trim(written)
  if (!before) return words
  if (new RegExp(`${SENTENCE_END}$`, 'u').test(before)) return firstLetter(words, upper)
  return ARTICLE.test(words) ? firstLetter(words, lower) : words
}

/** `cook helper`, with cook as "a helper that ...", says helper once. */
function repeatedNoun(words: string, match: Match): number {
  const noun = /^[\p{L}\p{N}_]+ +([\p{L}\p{N}_]+) +that(?![\p{L}\p{N}_])/u.exec(words)?.[1]
  if (!noun || words === match.whole) return 0
  return new RegExp(`^ +${anyCase(noun)}(?![${WORD}\\-])`, 'u').exec(match.after)?.[0].length ?? 0
}

/** A sentence ends before a capital letter, and a title such as "Mr." ends none. */
function firstSentence(text: string): [string, string] {
  for (const end of text.matchAll(new RegExp(`${SENTENCE_END}( +)`, 'gu'))) {
    const following = text.slice(end.index + end[0].length)
    const sentence = text.slice(0, end.index + end[0].length - end[1].length)
    const [first = ''] = following
    const isTitle = /(?<!\p{L})(?:Mr|Mrs|Ms|Dr|St)\.$/u.test(sentence)
    if (first.toLowerCase() !== first && !isTitle) return [sentence, following]
  }
  return [text, '']
}
