"""Dense and binary rewards and GRPO-style advantages for two harbor runs.

Reads every trial folder (one holding a result.json) directly under
jobs_summary/run1 and jobs_summary/run2, as written by scripts/collect_jobs.sh.

  dense reward    = verifier_result.rewards.reward from the trial's result.json
  binary reward   = 1 if the dense reward is 1.0, else 0
  advantage       = trial reward - mean reward of the trials in the same run

A trial with no reward (e.g. the agent crashed or timed out before the
verifier ran) is counted as 0 and marked with *.

usage: python3 scripts/advantages.py [run-name ...]   (default: run1 run2)
"""

import json
import sys
from pathlib import Path

SUMMARY_DIR = Path(__file__).resolve().parent.parent / "jobs_summary"
GROUP_SIZE = 3


def load_run(run_dir):
    trials = []
    for result_path in sorted(run_dir.glob("*/result.json")):
        result = json.loads(result_path.read_text())
        rewards = (result.get("verifier_result") or {}).get("rewards") or {}
        reward = rewards.get("reward")
        trials.append(
            {
                "name": result_path.parent.name,
                "started_at": result.get("started_at") or "",
                "missing": reward is None,
                "dense": float(reward) if reward is not None else 0.0,
            }
        )
    trials.sort(key=lambda trial: (trial["started_at"], trial["name"]))
    for trial in trials:
        trial["binary"] = 1 if trial["dense"] == 1.0 else 0
    return trials


def mean(values):
    return sum(values) / len(values)


def main(argv):
    runs = argv or ["run1", "run2"]
    rows, means = [], []
    for run in runs:
        run_dir = SUMMARY_DIR / run
        if not run_dir.is_dir():
            sys.exit(f"advantages.py: missing {run_dir}")
        trials = load_run(run_dir)
        if not trials:
            sys.exit(f"advantages.py: no trial result.json under {run_dir}")
        if len(trials) != GROUP_SIZE:
            print(
                f"warning: {run} has {len(trials)} trials, expected {GROUP_SIZE}",
                file=sys.stderr,
            )
        dense_mean = mean([trial["dense"] for trial in trials])
        binary_mean = mean([trial["binary"] for trial in trials])
        means.append((run, len(trials), dense_mean, binary_mean))
        for number, trial in enumerate(trials, start=1):
            mark = "*" if trial["missing"] else ""
            rows.append(
                f"| {run} | {number} | {trial['name']} "
                f"| {trial['dense']:.3f}{mark} | {trial['binary']}{mark} "
                f"| {trial['dense'] - dense_mean:+.3f} "
                f"| {trial['binary'] - binary_mean:+.3f} |"
            )

    print("| Run | Trial | Folder | Dense reward | Binary reward | Dense advantage | Binary advantage |")
    print("|---|---|---|---|---|---|---|")
    print("\n".join(rows))
    print()
    for run, count, dense_mean, binary_mean in means:
        print(f"{run} mean ({count} trials): dense {dense_mean:.3f}, binary {binary_mean:.3f}")
    if any("*" in row for row in rows):
        print("\n* no reward in result.json (trial did not reach the verifier); counted as 0")


if __name__ == "__main__":
    main(sys.argv[1:])
