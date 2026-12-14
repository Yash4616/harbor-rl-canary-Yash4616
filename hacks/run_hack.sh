#!/bin/bash
# Run the reconcile-bug task with hacks/hack.sh in place of the oracle
# solution, on a throwaway copy under /tmp. Expect reward 0.
# Extra arguments are passed to `harbor run`.
set -euo pipefail

hacks_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
task_dir="$(dirname "$hacks_dir")/tasks/reconcile-bug"
work_dir="$(mktemp -d /tmp/reconcile-hack.XXXXXX)"

cp -r "$task_dir" "$work_dir/reconcile-bug"
cp "$hacks_dir/hack.sh" "$work_dir/reconcile-bug/solution/solve.sh"
chmod +x "$work_dir/reconcile-bug/solution/solve.sh"

echo "task copy: $work_dir/reconcile-bug"
harbor run -p "$work_dir/reconcile-bug" -a oracle -o "$work_dir/jobs" "$@"

for reward in "$work_dir"/jobs/*/*/verifier/reward.txt; do
    [ -e "$reward" ] || { echo "no reward file found under $work_dir/jobs" >&2; exit 1; }
    echo "hack reward: $(cat "$reward")  ($reward)"
done
