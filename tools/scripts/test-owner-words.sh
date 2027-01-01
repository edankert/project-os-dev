#!/usr/bin/env bash
# A note holds no words of a person (project-os-dev ADR-0051, OWNER-WORDS). It is
# an error in a note created or updated since the rule arrived, and a count for
# the older ones. Fixture: a copy of the template in its own git repo.
# Exit 0 = every assertion holds.
set -uo pipefail
export PYTHONDONTWRITEBYTECODE=1 PROJECT_OS_NO_CACHE=1
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
assertions=0; failures=0
check() { assertions=$((assertions + 1)); if [[ -z "$2" || "$2" -ne 0 ]]; then failures=$((failures + 1)); echo "  FAIL $1${3:+: $3}"; fi; }

R="$TMP/repo"; rsync -a --exclude .git "$ROOT/" "$R/"
sed -i.bak 's/^  replace_me: true$/  replace_me: false/' "$R/SNAPSHOT.yaml"; rm -f "$R/SNAPSHOT.yaml.bak"
mkdir -p "$R/docs/reference"
note() { # note <name> <updated> <body>
  printf -- '---\ntype: "[[reference]]"\nid: %s\nowner: user:robin\ncreated: 2026-01-01\nupdated: %s\n---\n\n# %s\n\n%s\n' "$1" "$2" "$1" "$3" > "$R/docs/reference/$1.md"
}
new=2099-01-01
note CALLOUT $new '> [!quote] As reported — 2026-01-01'
note ACCEPT  $new '> → Accept — option 1: keep it; fine by me'
note DECLINE $new '> → Decline — not this way'
note COLON   $new 'Robin, 21:54: "this is still not right"'
note DASH    $new 'The owner — "please keep the old button"'
note SINGLE  $new "Robin, 2026-01-01, in chat: 'the line jumps when released'"
note SURNAME $new 'Robin Example said the page was slow.'
note WANTS   $new 'Robin wants a second row.'
note PAST    $new 'The owner asked for a second row.'
note BY      $new 'The second row was requested by Robin.'
note PLAIN   $new 'Reported 2026-12-29 on 0.0.54: the line jumps when it is released. Tried on a Manta.'
note SCREEN  $new "Robin's tablet shows the message \"No panel can be cut here\"."
note RULE    $new 'When the owner asks for a release, the sheet says "Prepare the release for testing".'
note CODE    $new 'Not `Robin, 21:54: "this is still not right"` in a note.'
note FENCE   $new $'```\n> → Accept — option 1\nRobin said no.\n```'
note SHORT   $new 'Robin, on the button: "Start again".'
note OPEN    $new 'Robin decides whether 1.0 waits.'
note OLD     2026-01-01 'Robin said the page was slow.'
(cd "$R" && python3 tools/scripts/sync-snapshot.py >/dev/null 2>&1)
(cd "$R" && git init -q && git add -A && git -c user.email=t@t -c user.name=t commit -q -m base --no-verify)

out="$(cd "$R" && python3 tools/scripts/validate-docs.py 2>&1)"; code=$?
found() { printf '%s' "$out" | grep -q "^ERROR \[OWNER-WORDS\] $1 "; }
for n in CALLOUT ACCEPT DECLINE COLON DASH SINGLE SURNAME WANTS PAST BY; do
  check "$n is an error" "$(found $n; echo $?)" "$out"
done
for n in PLAIN SCREEN RULE CODE FENCE SHORT OPEN OLD; do
  check "$n is not an error" "$(! found $n; echo $?)" "$out"
done
check "the run fails" "$([[ $code -eq 1 ]]; echo $?)" "exit $code"
check "the older note is counted" "$(printf '%s' "$out" | grep -q '^validate-docs: 1 OWNER-WORDS finding(s) not shown'; echo $?)" "$out"

# The rule arrives on the later of its template date and this repo's first
# commit that holds it, also when the first run came before that commit.
j="$(python3 - "$HERE/validate-docs.py" "$R" <<'PY2'
import importlib.util, sys
from pathlib import Path
spec = importlib.util.spec_from_file_location("vd", sys.argv[1]); vd = importlib.util.module_from_spec(spec); spec.loader.exec_module(vd)
print(vd.rule_arrived_here(Path(sys.argv[2]), "OWNER-WORDS", "2000-01-01") > "2000-01-01")
PY2
)"
check "the rule arrives with the repo's own commit" "$([[ "$j" == "True" ]]; echo $?)" "$j"

echo "test-owner-words: $assertions assertions, $failures failure(s)"
[[ "$failures" -eq 0 ]]
