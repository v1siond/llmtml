#!/bin/sh
# Runs the tests of every compiler on the shared cases and prints one line for each language.
# Run: sh compiler/check.sh
cd "$(dirname "$0")" || exit 1
cases=$(find cases -name printed.txt | wc -l | tr -d ' ')
log=$(mktemp)
trap 'rm -f "$log"' EXIT
status=0

check() {
  language=$1
  shift
  if [ ! -d "$language" ]; then
    printf '%-11s not in this checkout\n' "$language"
    return
  fi
  if (cd "$language" && "$@") >"$log" 2>&1; then
    printf '%-11s passes all %s cases\n' "$language" "$cases"
    return
  fi
  status=1
  printf '%-11s fails, and this is what it printed:\n' "$language"
  cat "$log"
}

check elixir mix test
check python python3 -B -m unittest discover -s tests
check typescript node --test tests/cases.test.ts
check ruby ruby test/cases_test.rb
exit $status
