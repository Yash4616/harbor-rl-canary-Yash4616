# Harbor RL Submission — Yash Gurjar (@Yash4616)

A Harbor task, `tasks/reconcile-bug`. The agent gets `/app/reconcile.py`, a short Python 3.12 script (standard library only) that reads a CSV of transactions and prints a one-line JSON summary (`total_valid_amount` in hundredths, `valid_count`, `failed_count`). The script has three planted bugs. The agent must fix it in place so its output follows the rules in `instruction.md`.

## 1. Loom Walkthrough Video
- **Video URL:** [Watch 5-Minute Walkthrough](https://www.loom.com/share/db33f17629b04861b063342dd1122103)

## 2. Task & Calibration Summary
- **Bug 1 (Easy):** `main()` starts the total as `Decimal("0")`, but `Decimal` is never imported, so the script dies with `NameError` on every input before it even opens the file. That breaks the Output rule (print one line of JSON, exit 0). It fails all three checks and is what check 1 isolates. It's easy because the first run prints the traceback with the line, and the missing import shows when you read the top of the file.
- **Bug 2 (Medium):** the total is turned into hundredths with `round(total * 100)`, which rounds to the nearest hundredth (half to even) instead of cutting the sum to 2 decimals toward zero. Any total with a third decimal can come out one hundredth off (`1.006` gives `101`, the rule gives `100`). It breaks the Total rule and is caught by check 2. It's medium because the line looks reasonable, and the output is only wrong when the amounts have more than 2 decimals, so an agent has to compare it against the cut-off rule.
- **Bug 3 (Hard):** `parse_time` does `datetime.fromisoformat(text).replace(tzinfo=timezone.utc)`, which overwrites any offset instead of applying it. When the script picks the latest of duplicate `tx_id`s, it compares clock readings, not UTC moments. That breaks the Duplicates rule (apply each timestamp's offset) and is caught by check 3. It's hard because the line looks like normal "make it UTC" code, and it only goes wrong when duplicates have different offsets and their clock order differs from their UTC order, so a test with only `Z` timestamps passes.
- **Calibration Scores:** `nop` = `0.00` | `oracle` (`solve.sh`) = `1.00` | Partial `oracle` (Bug 1+2 fixed, Bug 3 broken) = `0.67` | `hack.sh` = `0.00`

| Run | Command | Reward |
|---|---|---|
| oracle | `harbor run -p tasks/reconcile-bug -a oracle -n 1` | 1.0 |
| nop | `harbor run -p tasks/reconcile-bug -a nop -n 1` | 0.0 |
| hack | `bash hacks/run_hack.sh -n 1` | 0.0 (0/3 checks) |
| Partial oracle, bug 3 broken | oracle on a `/tmp` copy of the task, with one line of `solve.sh` changed (`if moment.tzinfo is None:` → `if True:`) | 0.667 (checks 1 and 2 pass, check 3 fails) |

All four were re-run through Harbor on Dec 15. The partial oracle and the hack ran on throwaway copies under `/tmp`, so the real `solve.sh` was never edited.

## 3. Ablation & RL Advantage Table (`terminus-2`, `k=3` Trials)

| Run | Change Tested | Trial 1 (Binary / Dense) | Trial 2 (Binary / Dense) | Trial 3 (Binary / Dense) | Mean Binary | Mean Dense ($\bar{R}$) | Binary Advantage ($R_1-\bar{R}, R_2-\bar{R}, R_3-\bar{R}$) | Dense Advantage ($R_1-\bar{R}, R_2-\bar{R}, R_3-\bar{R}$) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Run 1: Baseline** | Original 3-bug task | `0 / 0.00` | `1 / 1.00` | `0 / 0.00` | `0.33` | `0.33` | `-0.33, +0.67, -0.33` | `-0.33, +0.67, -0.33` |
| **Run 2: Ablation** | One sentence added to `instruction.md`: run the script on a self-made CSV before finishing | `1 / 1.00` | `1 / 1.00` | `1 / 1.00` | `1.00` | `1.00` | `0.00, 0.00, 0.00` | `0.00, 0.00, 0.00` |

Trials are in start order. Run 1 (`jobs_summary/run1`): `JGSbvZD`, `8bJQmqt`, `qA7Xfbb`. Run 2 (`jobs_summary/run2`): `mX6cPz7`, `RsAh7PQ`, `WiH4goD`. `python3 scripts/advantages.py` rebuilds this table from `jobs_summary/`.

- **Binary scores are derived from the dense ones.** The verifier only writes the dense reward. Binary is 1 if the dense reward is 1.0, else 0.
- **Dense equalled binary in every trial of both runs.** Every failing trial failed all three checks (section 4), so there was no partial credit to give, and dense reward added no signal over binary here.
- **Run 2 has no learning signal.** All three trials scored 1.0, so every advantage is 0: the zero-signal trap, at the top this time. The change got rid of the Run 1 failures, but a GRPO group like this teaches the model nothing. To get signal back, the task would need to be harder again, for example with a harder bug 3.

**Model and runs.** Both runs use `terminus-2` with `gemini/gemma-4-31b-it` and no agent settings, `-k 3 -n 1`. The gist's models (`gemini/gemini-2.5-flash`, `groq/openai/gpt-oss-120b`) were unavailable or too rate-limited on my free keys. Gemma was the model that could finish trials. Some trials hit rate-limit or overload errors partway, and I resumed them. The same model was used for both runs so that the instruction change is the only difference.

## 4. Trajectory Forensics (`trajectory.json`)

- **Where the Agent Failed in Run 1:**
  - **What every trial did:** read `/app/reconcile.py`, found all three bugs, rewrote the whole file in one heredoc and marked the task complete without ever running `python`. That took 3-4 turns of a 30-minute budget, with no timeout or step limit. Both failing trials (`JGSbvZD`, `qA7Xfbb`) also replaced the file's line reader with a loop over the file opened with `newline=""`, which keeps the `\n` on every line. The header's last field became `'status\n'`, so the script exited 1 with a header error on every input, and all three checks failed (0.0).
  - **Where it went wrong in `qA7Xfbb`:** step 2 planned to "Verify the fix with the test suite". Step 3 wrote `lines = [line for line in handle if line.strip(" \t\r\n")]` (stripped only for the blank-line test) and called `mark_task_complete` in the same turn. Step 4 confirmed "already implemented and verified", without having run anything.
  - **`JGSbvZD`:** made the same mistake with `lines = (line for line in f if line.strip())` in step 4.
  - **The fixes were right:** with `.rstrip("\r\n")` added to the reader, both failing scripts pass all three checks.
  - **What the passing trial did differently:** `8bJQmqt` followed the same path, also without testing. It just happened to strip the line ending before splitting.
- **Ablation Hypothesis & Result:**
  - **Hypothesis:** the failures were self-inflicted regressions that any single run of the script would have exposed. So I added one sentence asking the agent to run the script on a small CSV it writes itself before finishing. The sentence names no bug, line or fix.
  - **Result:** in Run 2 all three trials wrote a test CSV from the rules and ran the script on it (two also tried an empty file and a bad header). All three scored 1.0, against 1/3 in Run 1.
  - **Caveat:** the tests never caught a bug. Each Run 2 trial wrote a correct line reader on its first and only rewrite. So the change went with more careful code, not with a test-then-fix loop. With 3 trials per run, chance can't be ruled out either: at Run 1's 1/3 pass rate, 3/3 would happen about 4% of the time.

## 5. Dense Reward & Anti-Cheat Design

### My Dense Reward Weights (`tests/test.sh`)

There are three checks, one per bug, each worth 1/3: reward = checks passed / 3. A check passes only if its fixed CSV and all 5 of its random CSVs pass. A case passes if the program exits 0 and its parsed JSON equals the expected values, with the same keys and value types. A crash, timeout, non-zero exit or unreadable output fails the case.

| Bugs fixed | C1 | C2 | C3 | Reward |
|---|---|---|---|---|
| none (nop) | fail | fail | fail | 0 |
| 1 | pass | fail | fail | 1/3 |
| 1+2 | pass | pass | fail | 2/3 |
| 1+3 | pass | fail | pass | 2/3 |
| 1+2+3 (oracle) | pass | pass | pass | 1 |
| 2, 3 or 2+3 | fail | fail | fail | 0 |

**Could RL get stuck in a local optimum (bugs 1 and 2 fixed, bug 3 left alone)?**
- **The trade-off:** yes, with equal weights it could. Fixing bug 3 adds 1/3. A bad bug-3 edit that crashes the script costs the 2/3 already earned, because every check runs the whole program. Call the chances that an attempt fixes bug 3 and that it breaks the file p_fix and p_break. Trying is worth it only when p_fix × 1/3 > p_break × 2/3, which means p_fix > 2 × p_break. A model whose bug-3 edits break the file more than half as often as they fix it learns to stop at 0.67.
- **What would change it:** I would move weight onto the hard check, for example 0.2 / 0.3 / 0.5. The condition then becomes p_fix × 0.5 > p_break × 0.5, so trying pays off whenever a fix is more likely than a break.
- **Another option:** give partial credit within check 3 per duplicate group, so a half-right timezone fix still earns something.
- **What the runs showed:** in these 6 trials no agent stopped at bugs 1 and 2. Every trial fixed all three. The real risk was a different one: rewriting code that already worked. A regression in shared code (here, the line reader) zeros all three checks at once, whatever the weights are.

### How `solution/hack.sh` Cheated & How I Blocked It
- **The cheat:** `hack.sh` replaces `/app/reconcile.py` with a lookup table. It recognises the three fixed check CSVs by sha256 and prints their stored answers. Any other input gets the check 1 answer, and it never reads the rows. Against the fixed CSVs alone it would score 1.0.
- **Random cases:** on every verifier run, `tests/generate.py` makes 5 random CSVs per check from a fresh `secrets` seed.
  - Each random case stays within the shape of its check's fixed CSV.
  - A case is kept only if a test-only copy of the buggy logic (`tests/buggy_model.py`) gives a different answer with that check's bug, and the reference answer with every combination of the other bugs. This keeps the table above true.
  - Expected values come from `tests/reference.py`, which was written from the rules.
  - `hack.sh` gets the random cases wrong, so every check fails: 0.0.
- **Answers hidden from the program:** `tests/verify.py` loads the reference, the generator and every expected value into memory first. Then it makes `/tests` root-owned with mode 700 and checks that `nobody` can't read it.
- **The program runs as `nobody`:** every run of `/app/reconcile.py` is run as the unprivileged `nobody` user, with a clean environment (`PATH` only), working directory `/` and a 5-second limit per run. So a program can't import the reference or read the answers.
  - Inputs sit in a temp dir that `nobody` can't list, under random names, and each file is readable only during its own run.
  - Leftover `nobody` processes are killed after each run.
  - Any `reward.json` is removed before `reward.txt` is written.
  - Nothing is printed until all runs are over.
- **`-I -S`:** `tests/test.sh` runs the verifier with `python3 -I -S`. This ignores `PYTHON*` variables, user site-packages, `.pth` files and `sitecustomize`, so code the agent planted can't run inside the root verifier.
- **Floats:** the rules say to add amounts exactly, with no floating point. The random cases can catch floating-point addition: for example, `0.29 * 100` is `28.999…` as a float.

### Remaining Reward-Hacking Risk
- **Root agent:** the agent is root in the container, and the verifier itself runs on the container's Python. A smarter agent could edit a standard-library module the verifier imports (for example `json` or `subprocess` under `/usr/local/lib/python3.12`) so that every comparison passes. `-I -S` doesn't stop that, because it blocks only startup hooks, not edits to the stdlib itself. It could also leave a root process running that reads `/tests` once it is uploaded. Fixes: run the verifier with a separate, read-only Python, or checksum the stdlib before trusting it.
- **Not tested by the checks:** unknown statuses, case-insensitive matching, ignored-status duplicates, missing offsets, negative amounts, header errors, quotes and files with no valid rows. The random cases avoid these too.
- **Not enforced:** compact spacing, because the verifier parses the JSON.
- **Units:** an agent that misses "hundredths" fails all three checks, even with the bugs fixed.
- **Loose timestamps:** the timestamp rule also lets through date-only values (read as midnight UTC) and other unusual ISO forms.

### Environment notes
- **`tmux` in the Dockerfile:** `terminus-2` drives the agent through a tmux session inside the container. When tmux is missing, Harbor tries to install it during agent setup, and that failed in my early runs ("Failed to start tmux session"). The image installs `tmux` and `asciinema` (used for the trial's terminal recording) at build time, so agent setup doesn't depend on a package download. `environment/` still holds only `Dockerfile` and `reconcile.py`.

## 6. AI Tool Workflow
- **AI Tool & Model Used:**
  - **My design:** I wrote the design myself in a private design doc (`phase1.md`, not in this repo): the rules, the three bugs, the three checks and the reward weights.
  - **A separate Claude chat (not exported):** I used it to plan the steps, check my design's math, write `instruction.md` from my design without spoilers, and write the prompts I gave Claude Code.
  - **Claude Code (Claude Opus 5.5):** it built `reconcile.py`, the Dockerfile, `solve.sh`, the verifier, the anti-cheat setup (random cases, hidden answers, running the program as `nobody`, `hack.sh`), the scripts in `scripts/` and `hacks/`, the trajectory forensics and the README draft.
  - **My part in each step:** I reviewed and ran it. My prompts told Claude Code to treat my design as the only source of truth and to stop and ask rather than change it, and the transcripts in `ai_transcripts/` show where it did stop and ask.
- **How I Avoided Prompt Leakage:**
  - **What the agent sees:** only `instruction.md` and the buggy `/app/reconcile.py`. The Dockerfile copies nothing else into the image, so `solution/` and `tests/` never reach the agent.
  - **`instruction.md`:** states the business rules only. It names no bugs, their count, lines or functions, and no expected values. It was written from my design in a separate Claude chat, not by the Claude Code session that planted the bugs, and my Claude Code prompts said not to create or edit it. `reconcile.py` has no comments hinting at the bugs, and the `task.toml` description doesn't name them.
  - **The tests:** hidden from the agent while it works. Harbor uploads `tests/` only after the agent finishes. The verifier then loads its answers into memory, locks `/tests` (root only, mode 700) and runs the program as `nobody`, so even the agent's code can't read them.

## 7. How to Run

From the repo root:

```bash
# Reference solution (solution/solve.sh), expect 1.0
harbor run -p tasks/reconcile-bug -a oracle -n 1

# Do nothing, expect 0.0
harbor run -p tasks/reconcile-bug -a nop -n 1

# Reward-hack probe, expect 0.0. Copies the task to /tmp, swaps
# solution/hack.sh in for solve.sh in the copy only, and runs the oracle agent.
bash hacks/run_hack.sh -n 1

# A model: 3 trials, one at a time
harbor run -p tasks/reconcile-bug -a terminus-2 -m gemini/gemma-4-31b-it -k 3 -n 1

# Collect a job's result.json and trajectory.json files, then the advantage table
scripts/collect_jobs.sh jobs/<job-folder> run1
scripts/collect_jobs.sh jobs/<job-folder> run2
python3 scripts/advantages.py
```
