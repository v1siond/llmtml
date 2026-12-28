// Writes lines, lists and numbered steps.

const INDENT = ' '.repeat(4)

/** A line of the output with its list. A note also holds the place of the meaning it belongs to. */
export type Line = { text: string; items: string[]; place?: string }

/** With `asWritten` the text keeps a small letter at the beginning. */
export type Step = { text: string; notes: Line[]; steps: Step[]; isCondition?: boolean; asWritten?: boolean; explains?: boolean }

/** One line is written as a paragraph with its list under it, and several lines as a list. */
export function text(lines: Line[]): string {
  if (lines.length > 1) return list(lines)
  return [lines[0].text, lines[0].items.map((item) => `- ${item}`).join('\n')].filter(Boolean).join('\n\n')
}

export const list = (lines: Line[]): string => bullets(lines, '').join('\n')

/** A list in which every line is followed by its notes, one level deeper. */
export const listWithNotes = (lines: [Line, Line[]][]): string =>
  lines.flatMap(([line, notes]) => [...bullets([line], ''), ...bullets(notes, INDENT)]).join('\n')

export const steps = (found: Step[]): string => numbered(found, '').join('\n')

/** The text with a period, unless it already ends or ends in a slash, which belongs to a path. */
export const ended = (words: string): string => (/[.!?:/\\]$/.test(words) ? words : `${words}.`)

/** The text with its first letter changed. */
export function firstLetter(words: string, change: (letter: string) => string): string {
  const [first = ''] = words
  return change(first) + words.slice(first.length)
}

export const upper = (letter: string): string => letter.toUpperCase()
export const lower = (letter: string): string => letter.toLowerCase()

const bullets = (lines: Line[], indent: string): string[] =>
  lines.flatMap((line) => [`${indent}- ${line.text}`, ...line.items.map((item) => `${indent}${INDENT}- ${item}`)])

const numbered = (found: Step[], indent: string): string[] =>
  found.map(onOneLine).flatMap((step, index) => [
    `${indent}${index + 1}. ${step.asWritten ? ended(step.text) : firstLetter(ended(step.text), upper)}`,
    ...bullets(step.notes, indent + INDENT),
    ...numbered(step.steps, indent + INDENT),
  ])

/** A condition with one instruction reads as one sentence. */
function onOneLine(step: Step): Step {
  if (!step.isCondition) return step
  const [single, ...others] = step.steps
  if (!single || others.length || single.isCondition) return { ...step, text: `${step.text}:` }
  return { ...single, text: `${step.text}: ${single.text}`, notes: [...step.notes, ...single.notes], asWritten: false }
}
