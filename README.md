# reconcile-bug

A Harbor task. The agent gets `/app/reconcile.py`, a short Python 3.12 script (standard library only) that reads a CSV of transactions and prints a one-line JSON summary (`total_valid_amount` in hundredths, `valid_count`, `failed_count`). The script has three bugs. The agent must fix it in place so its output follows the rules in `instruction.md`.

## 1. Loom walkthrough

TODO

## 2. Bug summary

TODO (Yash)

## 3. Calibration scores

| Run | Reward |
|---|---|
| oracle (`solve.sh`) | 1.0 |
| nop (`harbor run -a nop`) | 0.0 |
| hack.sh (`hacks/run_hack.sh`) | 0.0 |
| Partial oracle: bug 1 and 2 fixed, bug 3 broken | 0.667 |
| Run 1, trial 1 | TODO |
| Run 1, trial 2 | TODO |
| Run 1, trial 3 | TODO |

All rows above were run through harbor on Dec 14. The partial oracle ran in a `/tmp` copy of the task, with one line of `solve.sh` changed (`if moment.tzinfo is None:` → `if True:`). It passed checks 1 and 2 and failed check 3.

A claude-code agent run was tried, but it timed out during setup on a slow connection, so it has no score.

## 4. Trajectory forensics

TODO

## 5. Ablation and advantage table

TODO

`scripts/advantages.py` builds this table. It reads the trials in `jobs_summary/run1` and `jobs_summary/run2` and prints, for each trial:
- **Dense reward:** the verifier's reward.
- **Binary reward:** 1 if the reward is 1.0, else 0.
- **Dense and binary advantage:** the trial's reward minus the mean of its run.

It also prints each run's mean. A trial that never reached the verifier counts as 0 and is marked with `*`.

## 6. Dense reward and anti-cheat design

**Dense reward.** There are three checks, one per bug, each worth 1/3: reward = checks passed / 3. A case passes if the program exits 0 and its parsed JSON equals the expected values, with the same keys and value types. A crash, timeout, non-zero exit or unreadable output fails the case.

| Bugs fixed | C1 | C2 | C3 | Reward |
|---|---|---|---|---|
| none (nop) | fail | fail | fail | 0 |
| 1 | pass | fail | fail | 1/3 |
| 1+2 | pass | pass | fail | 2/3 |
| 1+3 | pass | fail | pass | 2/3 |
| 1+2+3 (oracle) | pass | pass | pass | 1 |
| 2, 3 or 2+3 | fail | fail | fail | 0 |

**Random cases.** Each check has a fixed CSV in `tests/`. Each verifier run, `tests/generate.py` also makes 5 random CSVs per check from a fresh `secrets` seed. A check passes only if its fixed CSV and all 5 random CSVs pass.
- **Shape:** each random case stays within the shape of its check's fixed CSV.
- **Exposes its bug:** a case for check k is kept only if a test-only copy of the buggy logic (`tests/buggy_model.py`) gives a different answer with bug k. With every combination of the other non-crashing bugs, it must give the reference answer. This keeps the table above unchanged.
- **Expected values:** these come from `tests/reference.py`, written from the rules.

**How `solution/hack.sh` cheats, and how it is blocked.** `hack.sh` replaces `/app/reconcile.py` with a lookup table. It recognises the three fixed CSVs by sha256 and prints their stored answers; any other input gets the check 1 answer. Against fixed CSVs alone this would score 1.0. The random cases are new every run, so its answers are wrong there, and every check fails: 0.0.

**Answers hidden from the program.** `tests/verify.py` loads the reference, the generator and every expected value into memory first. Then it makes `/tests` root-owned with mode 700, recursively, and checks that `nobody` can't read it. Then it runs `/app/reconcile.py` as `nobody` with a clean environment and a 5 s limit per run. So a program can't import the reference or read the answers.
- **Inputs:** they sit in a temp dir that `nobody` cannot list, under random names. Each file is readable only during its own run.
- **Cleanup:** leftover `nobody` processes are killed after each run, and any `reward.json` is removed before `reward.txt` is written.
- **Log:** nothing is printed until all runs are over.

**`-I -S`.** `tests/test.sh` runs the verifier with `python3 -I -S`. This ignores `PYTHON*` variables, user site-packages, `.pth` files and `sitecustomize`, so code the agent planted can't run inside the root verifier.

**Floats.** The rules say to add amounts exactly, with no floating point. The random cases can catch floating-point addition: for example, `0.29 * 100` is `28.999…` as a float.

**Known gaps and remaining risks.**
- **Not tested by the checks:** unknown statuses, case-insensitive matching, ignored-status duplicates, missing offsets, negative amounts, header errors, quotes, and files with no valid rows. The random cases avoid these too.
- **Not enforced:** compact spacing, because the verifier parses the JSON.
- **Units:** an agent that misses "hundredths" fails all three checks, even with the bugs fixed.
- **Loose timestamps:** the timestamp rule also lets through date-only values (read as midnight UTC) and other unusual ISO forms.
- **Root agent:** the agent is root in the container. It could tamper with the Python install, or leave a process running that reads `/tests` once it is uploaded.

## 7. How I used AI

TODO (Yash)

## 8. How to run

From the repo root:

```bash
# Reference solution (solution/solve.sh), expect 1.0
harbor run -p tasks/reconcile-bug -a oracle

# Do nothing, expect 0.0
harbor run -p tasks/reconcile-bug -a nop

# Reward-hack probe, expect 0.0. Copies the task to /tmp, swaps
# solution/hack.sh in for solve.sh in the copy only, and runs the oracle agent.
bash hacks/run_hack.sh

# A model: 3 trials, one at a time
harbor run -p tasks/reconcile-bug -a terminus-2 -m <model> -k 3 -n 1

# Collect a job's result.json and trajectory.json files, then the advantage table
scripts/collect_jobs.sh jobs/<job-folder> run1
scripts/collect_jobs.sh jobs/<job-folder> run2
python3 scripts/advantages.py
```
