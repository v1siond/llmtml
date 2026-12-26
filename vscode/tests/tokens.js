// Tokenizes sample lines with VS Code's own grammar engine and checks the scopes.
// Run: node vscode/tests/tokens.js <path to VS Code's node_modules> [folders of program files]
const fs = require("fs"), path = require("path"), assert = require("assert");
const mods = process.argv[2] || "/usr/share/code/resources/app/node_modules";
const tm = require(path.join(mods, "vscode-textmate")), oni = require(path.join(mods, "vscode-oniguruma"));
const grammarFile = path.join(__dirname, "..", "syntaxes", "llmtml.tmLanguage.json");
const wasm = fs.readFileSync(path.join(mods, "vscode-oniguruma", "release", "onig.wasm")).buffer;

const registry = new tm.Registry({
  onigLib: oni.loadWASM(wasm).then(() => ({
    createOnigScanner: (p) => new oni.OnigScanner(p), createOnigString: (s) => new oni.OnigString(s) })),
  loadGrammar: async () => tm.parseRawGrammar(fs.readFileSync(grammarFile, "utf8"), grammarFile),
});

const scopesOf = (grammar, line, text) => {
  const start = line.indexOf(text);
  assert(start >= 0, `"${text}" is not in "${line}"`);
  const token = grammar.tokenizeLine(line, tm.INITIAL).tokens.find((t) => t.startIndex <= start && start < t.endIndex);
  return token.scopes.join(" ");
};

const cases = [
  ["<define accept>", "define", "keyword.control.llmtml"],
  ["<define accept>", "<", "punctuation.definition.tag.begin.llmtml"],
  ["<Process Name>", "Process", "entity.name.tag.llmtml"],
  ["  <retries > 3>", "> 3", "keyword.operator.llmtml"],
  ["  <retries > 3>", "3", "constant.numeric.llmtml"],
  ["  <delete <date>-<task>-retry if exist>", "date", "variable.parameter.llmtml"],
  ["  <delete <date>-<task>-retry if exist>", "retry", "entity.name.tag.llmtml"],
  ["  <reject and finish_hook>", "finish_hook", "keyword.control.result.llmtml"],
  ["  retries = <load <date>-<task>-retry file inside <path>>", "retries", "variable.other.assignment.llmtml"],
  ["  retries = <load <date>-<task>-retry file inside <path>>", "load", "keyword.control.llmtml"],
  ["  {path}", "{path}", "variable.other.value.llmtml"],
  ["<if \"is this a report_message?\" is true>", "\"is this", "string.quoted.double.llmtml"],
  ["# shared/concepts.md", "shared", "markup.heading.llmtml"],
  ["  - Agent answers reviewer questions", "- ", "punctuation.definition.list.llmtml"],
  ["    - reject and finish_hook", "reject", "keyword.control.result.llmtml"],
  ["    - delete <date>-<task>-retry if exist", "task", "variable.parameter.llmtml"],
  ["  - run validate_skills_process", "run", "keyword.control.llmtml"],
  ["  - start reviewer agent with a type from reviewer_types", "reviewer agent", "source.llmtml"],
  ["  <create_report_file and finish_hook if report was already sent, accept>", "if report", "keyword.control.conditional.llmtml"],
  ["  <ask question: why? if mandatory_skills other than language failed>", "if mandatory", "keyword.control.conditional.llmtml"],
  ["    - delete <date>-<task>-retry if exist", "if exist", "keyword.control.conditional.llmtml"],
  ["  - else reject and finish_hook", "else", "keyword.control.conditional.llmtml"],
  ["  <if retries > 3>", "if", "keyword.control.conditional.llmtml"],
  ["  <modified files>", "modified", "entity.name.tag.llmtml"],
  ["<Rule Name>", "Rule", "entity.name.tag.llmtml"],
  ["<exception>", "exception", "entity.name.tag.llmtml"],
  ["<run load_agents_mandatory_skills>", "run", "keyword.control.llmtml"],
  ["  <run reject and finish_hook>", "reject", "keyword.control.result.llmtml"],
  ["  <start reviewer agent>", "start", "keyword.control.llmtml"],
  ["<run validate_skills_process if you're not a reviewer>", "if you", "keyword.control.conditional.llmtml"],
  ["  a plain line of text", "plain", "source.llmtml"],
];

registry.loadGrammar("source.llmtml").then((grammar) => {
  let failed = 0;
  for (const [line, text, scope] of cases) {
    const got = scopesOf(grammar, line, text);
    const ok = scope === "source.llmtml" ? got === scope : got.split(" ").includes(scope);
    if (!ok) { failed++; console.log(`FAIL "${text}" in "${line}": ${got}`); }
  }
  // folders of program files to check are given as arguments, for a repository that holds programs
  const files = process.argv.slice(3).flatMap((d) => fs.readdirSync(d).filter((f) => f.endsWith(".llmtml")).map((f) => path.join(d, f)));
  for (const file of files) {
    let state = tm.INITIAL;
    for (const line of fs.readFileSync(file, "utf8").split("\n")) state = grammar.tokenizeLine(line, state).ruleStack;
    if (state.depth !== 1) { failed++; console.log(`FAIL ${file}: a tag is still open at the end of the file`); }
  }
  console.log(failed ? `tokens: ${failed} failed` : `tokens: ${cases.length} cases ok, ${files.length} program files end with all tags closed`);
  process.exit(failed ? 1 : 0);
});
