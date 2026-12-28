// The names a line can use.
import { byBytes, key } from './nodes.ts'
import type { Conflict, Meaning, NameTable } from './nodes.ts'

/** `names` holds what the file defines and loads, `brought` what a loaded process brings, and `variables` what has
 * been set so far. `inside` lists the definitions and processes the text is written in, the closest one first. In a
 * scope with `onlyAsWritten`, a name is found only in brackets or with an underscore. `inCondition` says that the text
 * is part of a condition. */
export class Scope {
  names: NameTable
  outer?: Scope
  inside: Meaning[]
  brought: NameTable = new Map()
  variables: NameTable = new Map()
  onlyAsWritten = false
  inCondition = false

  constructor(names: NameTable, outer?: Scope, inside: Meaning[] = []) {
    this.names = names
    this.outer = outer
    this.inside = inside
  }

  /** The scope of a text that is written in another place and used here. The values set so far hold in it too. */
  enter(meaning: Meaning, names: NameTable): Scope {
    const inner = new Scope(new Map(names), this, [meaning, ...this.inside])
    inner.variables = new Map(this.variables)
    inner.inCondition = this.inCondition
    return inner
  }

  /** The same names, for a text that is part of a condition or for one that isn't. */
  asCondition(inCondition: boolean): Scope {
    const same = new Scope(this.names, this.outer, this.inside)
    return Object.assign(same, { ...this, inCondition })
  }

  /** Back from a text that was carried out. Its variables hold for as long as the program is used, so they stay. */
  leave(inner: Scope): void {
    inner.variables.forEach((one, name) => this.variables.set(name, one))
  }

  /** The names of a load statement hold from its line on, also when the name had a value before. */
  load(names: NameTable, brought: NameTable): void {
    for (const name of [...names.keys(), ...brought.keys()]) this.variables.delete(name)
    names.forEach((meaning, name) => this.names.set(name, meaning))
    merge(this.brought, brought).forEach((meaning, name) => this.brought.set(name, meaning))
  }

  set(name: string): void {
    this.variables.set(key(name), { is: 'variable', name })
  }

  find(name: string): Meaning | undefined {
    const written = key(name)
    return this.variables.get(written) ?? this.names.get(written) ?? this.brought.get(written) ?? this.outer?.find(name)
  }

  /** The names that count wherever they are written, the longest first. */
  plainNames(): string[] {
    return [...new Set(this.#allNames())].sort((one, other) => [...other].length - [...one].length || byBytes(one, other))
  }

  #allNames(): string[] {
    if (this.onlyAsWritten) return []
    return [...this.names.keys(), ...this.brought.keys(), ...this.variables.keys(), ...(this.outer ? this.outer.#allNames() : [])]
  }

  /** Says whether a text uses the name it is the meaning of, which is then an ordinary word. */
  isOwn(meaning: Meaning | undefined): boolean {
    return meaning !== undefined && this.inside.slice(0, 1).some((one) => isSame(one, meaning))
  }

  isInside(meaning: Meaning): boolean {
    return this.inside.some((one) => isSame(one, meaning))
  }
}

/** Both sets of names. A name with a different meaning in each one becomes a conflict. */
export function merge(names: NameTable, more: NameTable): NameTable {
  const merged = new Map(names)
  for (const [name, meaning] of more) {
    const known = names.get(name)
    merged.set(name, known && !isSame(known, meaning) ? conflict(known, meaning) : meaning)
  }
  return merged
}

function conflict(one: Meaning, other: Meaning): Conflict {
  const places = one.is === 'conflict' ? one.places : [place(one)]
  return { is: 'conflict', places: [...new Set([...places, place(other)])] }
}

export const isSame = (one: Meaning, other: Meaning): boolean => place(one) === place(other)

/** Where a meaning is written, which is also what makes two meanings the same one. */
export function place(meaning: Meaning): string {
  if (meaning.is === 'definition') return `${meaning.node.path}:${meaning.node.line}`
  if (meaning.is === 'source') return meaning.path
  return meaning.is === 'variable' ? `the variable ${key(meaning.name)}` : meaning.places.join(', ')
}
