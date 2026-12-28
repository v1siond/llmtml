// Translates one file into the text of an instruction file.
import * as markdown from './markdown.ts'
import type { Line, Step } from './markdown.ts'
import { defined } from './names.ts'
import type { Names } from './names.ts'
import { anyCase, content, keyword, LlmtmlError, trim } from './nodes.ts'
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
const AND = new RegExp(` *, *(?:${anyCase('and')} +)?| +${anyCase('and')} +`)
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
    // An action can end in a condition of its own, and that one doesn't decide about the block.
    if (steps[steps.length - 1].isCondition) return [...steps, ...block]
    steps[steps.length - 1].steps.push(...block)
    return steps
  }

  /** The part of a line before its condition: a list that grows, loaded names, or an instruction in words. */
  #head(head: string, line: Entry, scope: Scope): Step[] {
    const { node } = line
    const isTag = node.type === 'tag'
    const add = isTag ? ADD_TO.exec(head) : null
    if (add) return [this.#addTo(add[1], add[2], node, scope)]
    const parts = withoutStop(head).split(AND)
    const meanings = parts.map((part) => scope.find(part))
    if (meanings.every((meaning) => meaning && meaning.is !== 'variable' && (isTag || !scope.isOwn(meaning)))) {
      checkNoList(line)
      return parts.map((part) => known(part, node, scope)).flatMap((meaning) => this.#carryOut(meaning, node, scope))
    }
    if (isTag && parts.every((part) => /^[\p{L}\p{N}_\-]+$/u.test(part))) {
      parts.forEach((part) => known(part, node, scope))
      throw new LlmtmlError(node, `${head} holds a variable, and a variable can't be carried out`)
    }
    const leading = isTag ? leadingNames(head, scope) : []
    if (leading.length) return leading.flatMap((one) => this.#withWords(one, node, scope))
    const notes: Line[] = []
    const text = this.#wording.phrase(head, node, scope, notes)
    const items = this.#wording.items(line, scope, notes).map((item) => ({ text: item, items: [] }))
    return [{ text, notes: [...items, ...notes], steps: [], asWritten: beginsWithValue(head, scope) }]
  }

  /** `<check_stock for the bar>` begins with a name, so the name is carried out and the words go with it. */
  #withWords({ meaning, name, words, ending }: Leading, node: Node, scope: Scope): Step[] {
    const notes: Line[] = []
    const text = this.#wording.phrase(words, node, scope, notes)
    const steps = this.#carryOut(meaning, node, scope)
    if (/^[ .,:;!?]*$/.test(words)) return steps
    if (meaning.is !== 'source') return [{ text: name.replaceAll('_', ' ') + text + ending, notes, steps }]
    const [step] = steps
    const opening = `carry out ${title(meaning)}`
    return [{ ...step, text: `${opening}${text}${step.text.slice(opening.length)}`, notes: [...notes, ...step.notes] }]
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
    const words = isSentence ? first.text.replace(/\.+$/, '') : action.name.replaceAll('_', ' ')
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
      return { text: `do this and keep the result as ${name}:`, notes, steps: this.#carryOut(meaning, node, scope) }
    }
    // An instruction that begins with a name carries it out, the same as a tag does.
    const leading = inBrackets && !meaning ? leadingNames(text, scope) : []
    if (leading.length) {
      const steps = leading.flatMap((one) => this.#withWords(one, node, scope))
      return { text: `do this and keep the result as ${name}:`, notes, steps }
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

/** The name that a text begins with, its meaning, the words after it and what ends the step. */
type Leading = { meaning: Source | Definition; name: string; words: string; ending: string }

/** `<reject and close_shop before noon>` has a name in front of each part. In `<reject and call the cook>` only the whole
 * line begins with one, so the step says which of its words the steps under it explain. */
function leadingNames(head: string, scope: Scope): Leading[] {
  const parts = head.split(AND)
  const each = parts.map((part) => leadingName(part, scope)).filter((one) => one !== undefined)
  if (each.length === parts.length) return each
  const first = leadingName(head, scope)
  return first ? [{ ...first, ending: `, where ${first.name.replaceAll('_', ' ')} means this:` }] : []
}

/** The longest name that a text begins with, when it is something to carry out. A name ends where its letters end. */
function leadingName(text: string, scope: Scope): Leading | undefined {
  const names = [...text.matchAll(NAME_END)].map((found) => text.slice(0, found.index)).reverse()
  const name = names.find((one) => scope.find(one)) ?? ''
  const meaning = scope.find(name)
  const isAction = meaning?.is === 'definition' && !isValue(meaning) && !isConcept(meaning)
  return meaning?.is === 'source' || isAction ? { meaning, name, words: text.slice(name.length), ending: ':' } : undefined
}
