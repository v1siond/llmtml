// Translates one file into the text of an instruction file.
import * as markdown from './markdown.ts'
import type { Line, Step } from './markdown.ts'
import { defined } from './names.ts'
import type { Names } from './names.ts'
import { anyCase, content, hasPathAtEnd, keyword, LlmtmlError, SENTENCE_END, trim, withoutFullStop } from './nodes.ts'
import type { Definition, Entry, Meaning, Node, Source } from './nodes.ts'
import {
  assignment, checkName, contentLines, contentOf, hasStatements, isProcess, isValue, linesOfText, listItems, onlyDefines, splitCondition,
  statements, title, withoutStop,
} from './reader.ts'
import { Scope } from './scope.ts'
import { beginsWithValue, isConcept, known, Wording } from './wording.ts'

const NAME_END = /(?<=[\p{L}\p{N}_\-])(?![\p{L}\p{N}_\/\-]|\.[\p{L}\p{N}_])/gu
const STEPS_OPENING = 'Carry out these steps in order. Read the condition of a step first: when it is false, skip the ' +
  "step and everything under it. When you can't carry out a step, stop there and report the step and the reason to " +
  'whoever gave you these instructions.'
const EXCEPTIONS_OPENING = 'These are the only cases in which a rule above is not mandatory.'
const ELSE = new RegExp(`^${anyCase('else')}(?![\\p{L}\\p{N}_\\-]) *(.*)$`, 'su')
const ADD_TO = new RegExp(`^${anyCase('add to')} +(\\p{L}[\\p{L}\\p{N}_ \\-]*?) *: *(.+)$`, 'su')
const AND = new RegExp(` *, *(?:${anyCase('and')} +)?| +${anyCase('and')} +`, 'g')
const PROPOSED = new RegExp(`^(?:${anyCase('for each|repeat|return|takes')})(?![\\p{L}\\p{N}_\\-])`, 'u')

export class Translator {
  #names: Names
  #wording: Wording

  constructor(names: Names) {
    this.#names = names
    this.#wording = new Wording((path) => names.ownOf(path))
  }

  translate(source: Source): string {
    const blocks = onlyDefines(source) ? this.#definitions(source) : this.#program(source)
    return [`# ${title(source)}`, ...blocks].join('\n\n') + '\n'
  }

  // a file of definitions

  /** The text of a definition may name what its program loads, so a name the file lacks is looked up in the others. */
  #definitions(source: Source): string[] {
    const others = new Scope(this.#names.all())
    others.onlyAsWritten = true
    return source.definitions.flatMap((one) => {
      const scope = others.enter(one, this.#names.ownOf(source.path))
      const text = hasStatements(one)
        ? markdown.steps(this.#steps(one.entries, scope))
        : markdown.text(this.#definitionLines(one, scope))
      return [`## ${one.name}`, text]
    })
  }

  /** A value of one line can be a command or a path, so only a name in brackets counts in it. */
  #definitionLines(one: Definition, scope: Scope): Line[] {
    const [first, ...others] = linesOfText(one.entries)
    const isText = isValue(one) && !listItems(one).length
    return [...this.#textLines([first], scope, isText), ...this.#textLines(others, scope)]
  }

  /** Each line with its names replaced, followed by its notes. */
  #textLines(lines: Entry[], scope: Scope, value = false): Line[] {
    return lines.map((line) => this.#textLine(line, scope, value)).flatMap(([line, notes]) => [line, ...notes])
  }

  #textLine(line: Entry, scope: Scope, value = false): [Line, Line[]] {
    const notes: Line[] = []
    const text = this.#wording.phrase(line.text, line.node, scope, notes, { value })
    return [{ text, items: this.#wording.items(line, scope, notes) }, notes]
  }

  // a program

  #program(source: Source): string[] {
    const scope = new Scope(defined(source), new Scope(this.#names.inherited(source)), [source])
    return sections(source.nodes).flatMap((nodes) => this.#section(nodes, source, scope))
  }

  #section(nodes: Node[], source: Source, scope: Scope): string[] {
    const kind = content(nodes[0])
    if (kind === 'process') return this.#stepsSection(nodes[0].children, scope)
    if (['rule', 'exception'].includes(kind ?? '') && isProcess(source)) {
      throw new LlmtmlError(nodes[0], `<${nodes[0].text}> belongs to a rule, and a process writes its rules under <Process Rules>`)
    }
    if (kind === 'exception' && !contentOf(source, 'rule').length) {
      throw new LlmtmlError(nodes[0], `<${nodes[0].text}> belongs to a rule, and this file has no <rule>`)
    }
    if (kind) return this.#content(kind, nodes[0], scope)
    checkOutsideProcess(source, nodes)
    return this.#stepsSection(nodes, scope)
  }

  #content(kind: string, node: Node, scope: Scope): string[] {
    const lines = contentLines(node)
    if (kind === 'name') return []
    if (kind === 'description') return [markdown.text(this.#textLines(lines, scope))]
    const openings: Record<string, () => string[]> = {
      rules: () => ['## Rules'],
      exception: () => ['## Exceptions', EXCEPTIONS_OPENING],
      rule: () => ['## Rules', ...this.#ruleOpening(node, scope)],
    }
    return [...openings[kind](), markdown.listWithNotes(lines.map((line) => this.#textLine(line, scope)))]
  }

  #ruleOpening(node: Node, scope: Scope): string[] {
    if (!scope.find('rule')) return ['Follow every rule below at all times.']
    const notes: Line[] = []
    const text = this.#wording.phrase('Each of these is <rule>', node, scope, notes)
    return notes.length ? [markdown.ended(text), markdown.list(notes)] : [markdown.ended(text)]
  }

  #stepsSection(nodes: Node[], scope: Scope): string[] {
    const steps = this.#steps(statements(nodes), scope)
    return steps.length ? ['## Steps', STEPS_OPENING, markdown.steps(steps)] : []
  }

  // statements

  /** The steps of a block. A line can add names to the scope for the lines after it. */
  #steps(lines: Entry[], scope: Scope): Step[] {
    const steps: Step[] = []
    let afterIf = false
    for (const line of lines) {
      if (keyword(line.node) === 'define') continue
      const names = keyword(line.node) === 'load' ? this.#names.loadedAt(line.node) : undefined
      if (names) {
        scope.load(names.loaded, names.brought)
        continue
      }
      const other = ['plain', 'set'].includes(line.node.type) ? null : ELSE.exec(line.text)
      if (other && !afterIf) throw new LlmtmlError(line.node, 'else has no if above it')
      const found = this.#statement(line, other?.[1], scope)
      afterIf = !['plain', 'set'].includes(line.node.type) && splitCondition(other?.[1] ?? line.text)[1] !== ''
      steps.push(...found)
    }
    return steps
  }

  #statement(line: Entry, otherwise: string | undefined, scope: Scope): Step[] {
    const { node } = line
    if (['plain', 'set'].includes(node.type)) return [this.#assignment(node, scope)]
    checkStatement(node)
    const [head, condition] = splitCondition(otherwise ?? line.text)
    if (!head) checkNoList(line)
    const notes: Line[] = []
    const words = condition ? [`if ${this.#wording.condition(condition, node, scope, notes)}`] : []
    const opening = [...(otherwise === undefined ? [] : ['otherwise']), ...words].join(', ')
    const steps = head ? this.#head(head, line, scope) : []
    const block = this.#steps(statements(line.children), scope)
    if (!steps.length && !(block.length && opening)) {
      throw new LlmtmlError(node, 'nothing is carried out here, write the instruction before if or under the tag')
    }
    if (opening) return [{ text: opening, notes, steps: [...steps, ...block], isCondition: true }]
    // An action can end in a condition of its own, and that one doesn't decide about the block. A step that explains its
    // names has their meaning under it, so the block comes after it.
    const last = steps[steps.length - 1]
    if (last.isCondition || last.explains) return [...steps, ...block]
    last.steps.push(...block)
    return steps
  }

  /** The part of a line before its condition: a list that grows, loaded names, or an instruction in words. */
  #head(head: string, line: Entry, scope: Scope): Step[] {
    const { node } = line
    const isTag = node.type === 'tag'
    const add = isTag ? ADD_TO.exec(head) : null
    if (add) return [this.#addTo(add[1], add[2], node, scope)]
    const said = withoutStop(head)
    const parts = said.split(AND)
    const meanings = parts.map((part) => scope.find(part))
    if (meanings.every((meaning) => meaning && meaning.is !== 'variable' && (isTag || !scope.isOwn(meaning)))) {
      checkNoList(line)
      return parts.map((part) => known(part, node, scope)).flatMap((meaning) => this.#carryOut(meaning, node, scope))
    }
    if (isTag && parts.every((part) => /^[\p{L}\p{N}_\-]+$/u.test(part))) {
      parts.forEach((part) => known(part, node, scope))
      throw new LlmtmlError(node, `${head} holds a variable, and a variable can't be carried out`)
    }
    const leading = isTag ? leadingNames(said, scope) : []
    if (leading.length) return this.#runEach(leading, node, scope) ?? [this.#sentence('', leading, said, node, scope)]
    const notes: Line[] = []
    const text = this.#wording.phrase(head, node, scope, notes)
    const items = this.#wording.items(line, scope, notes).map((item) => ({ text: item, items: [] }))
    return [{ text, notes: [...items, ...notes], steps: [], asWritten: beginsWithValue(head, scope) }]
  }

  /** The steps of names that are carried out one by one: processes with their words, as in `<check_stock for the bar>`, and
   * names with nothing but a stop after them. There are none for any other tag. */
  #runEach(leading: Leading[], node: Node, scope: Scope): Step[] | undefined {
    if (!leading.every(({ meaning }) => meaning.is === 'source') && !leading.every(({ words }) => isBare(words))) return undefined
    return leading.flatMap(({ meaning, words }) => {
      const notes: Line[] = []
      const text = isBare(words) ? '' : this.#wording.phrase(words, node, scope, notes, { ends: false })
      const steps = this.#carryOut(meaning, node, scope)
      if (meaning.is !== 'source') return steps
      return [withWords(steps[0], `carry out ${title(meaning)}`, text, notes)]
    })
  }

  /** `<reject the late order>` keeps its sentence, and what its names mean comes after it. Nothing in the words says if a
   * name is an action or a thing, and this way it reads right for both. */
  #sentence(opening: string, leading: Leading[], head: string, node: Node, scope: Scope): Step {
    const joints = leading.length > 1 ? head.match(AND) ?? [] : []
    const notes: Line[] = []
    const meanings = new Set<Meaning>()
    const clauses: Step[] = []
    let text = opening
    leading.forEach(({ meaning, name, words }, index) => {
      const spaced = name.replaceAll('_', ' ')
      text += spaced + this.#wording.phrase(words, node, scope, notes, { ends: false }) + (joints[index] ?? '')
      if (meanings.has(meaning)) return
      meanings.add(meaning)
      clauses.push(clause(spaced, this.#carryOut(meaning, node, scope)))
    })
    text = withoutStop(text.replace(/[ ,:;]+$/, ''))
    if (clauses.length === 1) {
      const [{ text: words, notes: more, steps }] = clauses
      return { text: `${text}, where ${words}`, notes: [...notes, ...more], steps, explains: true }
    }
    if (clauses.some((one) => one.steps.length || new RegExp(`${SENTENCE_END} `, 'u').test(one.text))) {
      return { text: `${text}, where:`, notes, steps: clauses, explains: true }
    }
    const words = clauses.map((one) => withoutFullStop(one.text))
    const last = words.pop()
    notes.push(...clauses.flatMap((one) => one.notes))
    return { text: `${text}, where ${words.join(', ')}, and ${last}`, notes, steps: [], explains: true }
  }

  #addTo(name: string, item: string, node: Node, scope: Scope): Step {
    const notes: Line[] = []
    const target = known(name, node, scope)
    if (target.is !== 'variable') {
      throw new LlmtmlError(
        node, `${name} is a definition and can't grow, copy it into a list of the program first: my_list = ${name}`)
    }
    const words = this.#wording.phrase(item, node, scope, notes, { ends: false })
    return { text: `add ${words} to ${target.name}`, notes, steps: [] }
  }

  /** What a name says when a line carries it out. */
  #carryOut(meaning: Meaning, node: Node, scope: Scope): Step[] {
    if (scope.isInside(meaning)) throw new LlmtmlError(node, `${node.text} carries itself out without end`)
    if (meaning.is === 'source') return [this.#processStep(meaning, scope)]
    if (meaning.is === 'definition' && !isValue(meaning)) {
      const inner = scope.enter(meaning, this.#names.ownOf(meaning.node.path))
      const steps = this.#steps(meaning.entries, inner)
      this.#noteKind(meaning, steps, scope)
      scope.leave(inner)
      return steps
    }
    const notes: Line[] = []
    return [{ text: this.#wording.meaning(meaning, node, scope, notes, true), notes, steps: [], asWritten: true }]
  }

  /** The kind of an action goes under its first step. An action of one sentence is named by its text. */
  #noteKind(action: Definition, steps: Step[], scope: Scope): void {
    if (!steps.length) return
    const [first] = steps
    const isSentence = steps.length === 1 && !first.steps.length && !/\. |:$/.test(first.text)
    const words = isSentence ? withoutFullStop(first.text) : action.name.replaceAll('_', ' ')
    this.#wording.noteKind(action, words, scope, first.notes)
  }

  /** One step that holds the description, the rules and the steps of the process. */
  #processStep(process: Source, scope: Scope): Step {
    const inner = scope.enter(process, defined(process))
    const step: Step = { text: `carry out ${title(process)}`, notes: [], steps: [] }
    process.nodes.forEach((node) => this.#addPart(content(node), node, process, step, inner))
    scope.leave(inner)
    return step
  }

  #addPart(kind: string | undefined, node: Node, process: Source, step: Step, scope: Scope): void {
    if (!kind) {
      checkOutsideProcess(process, [node])
      this.#steps(statements([node]), scope)
    }
    if (kind === 'process') step.steps.push(...this.#steps(statements(node.children), scope))
    if (kind !== 'description' && kind !== 'rules') return
    for (const [line, notes] of contentLines(node).map((written) => this.#textLine(written, scope))) {
      if (kind === 'rules') {
        step.notes.push({ ...line, text: `Rule: ${line.text}` }, ...notes)
        continue
      }
      step.text = `${markdown.ended(step.text)} ${markdown.ended(line.text)}`
      step.notes.push(...line.items.map((item) => ({ text: item, items: [] })), ...notes)
    }
  }

  // values

  #assignment(node: Node, scope: Scope): Step {
    const [name, value] = assignment(node) ?? ['', '']
    if (!name) throw new LlmtmlError(node, 'an instruction written out as text begins with a dash, and a line that continues it goes further in')
    if (value) checkName(name, node)
    if (!value) throw new LlmtmlError(node, 'a map is only proposed in the language, so it has no translation yet')
    if (node.children.length) {
      throw new LlmtmlError(node.children[0], 'nothing can be written under a line that sets a value')
    }
    const step = this.#value(name, value, node, scope)
    scope.set(name)
    return step
  }

  #value(name: string, value: string, node: Node, scope: Scope): Step {
    const notes: Line[] = []
    const inBrackets = /^<(.*)>$/s.exec(value)
    const text = trim(inBrackets?.[1] ?? value)
    const found = scope.find(text)
    const meaning = inBrackets || !scope.isOwn(found) ? found : undefined
    const written = /^\[(.*)\]$/s.exec(value)?.[1].split(',').map(trim).filter(Boolean)
    // A copied list is read with the names of its own file.
    const items = meaning?.is === 'definition' && listItems(meaning).length
      ? this.#wording.value(meaning, node, scope, notes)
      : written?.map((item) => this.#wording.phrase(item, node, scope, notes, { ends: false }))
    if (items?.length) return { text: `make a list named ${name} with: ${items.join(', ')}`, notes, steps: [] }
    if (items) return { text: `make an empty list named ${name}`, notes, steps: [] }
    if (meaning?.is === 'definition' && !isValue(meaning) && isConcept(meaning)) {
      return { text: `set ${name} to ${this.#wording.concept(meaning, node, scope, notes)}`, notes, steps: [] }
    }
    if (meaning?.is === 'source' || (meaning?.is === 'definition' && !isValue(meaning))) {
      return { text: `set ${name} to the result of this:`, notes, steps: this.#carryOut(meaning, node, scope) }
    }
    // An instruction that begins with a name is read the same as a tag.
    const said = withoutStop(text)
    const leading = inBrackets && !meaning ? leadingNames(said, scope) : []
    if (leading.length) {
      const steps = this.#runEach(leading, node, scope)
      return steps
        ? { text: `set ${name} to the result of this:`, notes, steps }
        : this.#sentence(`set ${name} to the result of this: `, leading, said, node, scope)
    }
    const opening = inBrackets && !meaning ? `set ${name} to the result of this: ` : `set ${name} to `
    const words = this.#wording.phrase(inBrackets && meaning ? `<${text}>` : text, node, scope, notes)
    return { text: opening + words, notes, steps: [] }
  }
}

/** Each tag with content on its own, and the lines between two of them together. */
function sections(nodes: Node[]): Node[][] {
  const found: Node[][] = []
  let previous: Node | undefined
  for (const node of nodes) {
    const continues = previous && !content(previous) && !content(node)
    if (continues) found[found.length - 1].push(node)
    if (!continues) found.push([node])
    previous = node
  }
  return found
}

function checkOutsideProcess(source: Source, nodes: Node[]): void {
  const outside = nodes.find((node) => isProcess(source) && !['define', 'load'].includes(keyword(node) ?? ''))
  if (outside) throw new LlmtmlError(outside, 'in a process file every statement is written under <process>')
}

/** Names that are carried out and a condition have no place for a list, so it would be lost. */
function checkNoList(line: Entry): void {
  if (line.items.length) throw new LlmtmlError(line.node, 'a list goes with an instruction in words, and this line has none')
}

function checkStatement(node: Node): void {
  if (content(node)) throw new LlmtmlError(node, `<${node.text}> holds content and can't be written among statements`)
  const proposed = PROPOSED.exec(node.type === 'tag' ? node.text : '')
  if (!proposed) return
  throw new LlmtmlError(node, `'${proposed[0]}' is only proposed in the language, so it has no translation yet`)
}

/** The step of a process with the words of its tag after its name, and its description after that. After a path that ends
 * in dots or a slash the description is a note, because one more dot would make another path. */
function withWords(step: Step, opening: string, words: string, notes: Line[]): Step {
  const description = step.text.slice(opening.length)
  if (description && hasPathAtEnd(words)) {
    const note = { text: `Note: ${description.slice(2)}`, items: [] }
    return { ...step, text: opening + words, notes: [...notes, note, ...step.notes] }
  }
  return { ...step, text: opening + words + description, notes: [...notes, ...step.notes] }
}

const isBare = (words: string): boolean => /^\.*[ ,:;!?]*$/.test(words)

/** What a name means goes in the same line when it is one instruction, and under the line when it has more. */
function clause(name: string, steps: Step[]): Step {
  const [only] = steps
  const isLong = steps.length > 1 || only.isCondition || only.steps.length || only.text.endsWith(':')
  return isLong
    ? { text: `${name} means this:`, notes: [], steps }
    : { text: `${name} means: ${only.text}`, notes: only.notes, steps: [] }
}

/** The name that a text begins with, its meaning and the words after it. */
type Leading = { meaning: Source | Definition; name: string; words: string }

/** `<reject and close_shop before noon>` has a name in front of each part. In `<reject and call the cook>` only the whole
 * line begins with one. */
function leadingNames(head: string, scope: Scope): Leading[] {
  const parts = head.split(AND)
  const each = parts.map((part) => leadingName(part, scope)).filter((one) => one !== undefined)
  if (each.length === parts.length) return each
  const first = leadingName(head, scope)
  return first ? [first] : []
}

/** The longest name that a text begins with, when it is something to carry out. A name ends where its letters end. */
function leadingName(text: string, scope: Scope): Leading | undefined {
  const names = [...text.matchAll(NAME_END)].map((found) => text.slice(0, found.index)).reverse()
  const name = names.find((one) => scope.find(one)) ?? ''
  const meaning = scope.find(name)
  const isAction = meaning?.is === 'definition' && !isValue(meaning) && !isConcept(meaning)
  return meaning?.is === 'source' || isAction ? { meaning, name, words: text.slice(name.length) } : undefined
}
