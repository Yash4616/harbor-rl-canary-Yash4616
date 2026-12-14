#!/bin/bash
# Copy the result.json and trajectory.json files of one harbor job folder into
# jobs_summary/<run-name>/, keeping their paths (and so the trial folder names).
#
# usage: scripts/collect_jobs.sh <jobs-dir> <run-name>
#   e.g. scripts/collect_jobs.sh jobs/2026-12-14__18-09-25 run1
set -euo pipefail

die() { echo "collect_jobs.sh: $*" >&2; exit 1; }

[ $# -eq 2 ] || die "usage: $0 <jobs-dir> <run-name>"
src="${1%/}"
run="$2"
[ -d "$src" ] || die "not a directory: $src"
case "$run" in
    "" | . | .. | */*) die "run-name must be a plain folder name: '$run'" ;;
esac

repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
dest="$repo/jobs_summary/$run"
[ -e "$dest" ] && die "$dest already exists; remove it first"

count=0
while IFS= read -r -d '' file; do
    mkdir -p "$dest/$(dirname "$file")"
    cp "$src/$file" "$dest/$file"
    count=$((count + 1))
done < <(cd "$src" && find . -type f \( -name result.json -o -name trajectory.json \) -print0 | sort -z)

[ "$count" -gt 0 ] || { rmdir "$dest" 2>/dev/null || true; die "no result.json or trajectory.json under $src"; }
echo "copied $count files into jobs_summary/$run"
(cd "$dest" && find . -type f | sort)
