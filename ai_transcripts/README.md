# AI transcripts

- `claude-code_<date>_<session>.md`: my Claude Code (CLI) sessions for this repo, exported from `~/.claude/projects/` as markdown. Each file has the user and assistant turns, with each tool call summarised in one line. Thinking blocks, raw tool output and injected system reminders are left out.
- Before adding these files, I scanned them for API keys and tokens (Groq `gsk_`, Google `AIza`, Anthropic `sk-ant-`, GitHub `ghp_` / `github_pat_`, and other long random-looking keys). None were found.
- 6 lines are replaced with `[REDACTED]` (1 in `claude-code_2026-12-14_71399d65.md`, 4 in `claude-code_2026-12-14_869a388e.md`, 1 in `claude-code_2026-12-15_e5809f29.md`). They held expected check values or values from my private design notes, which stay out of this repo.
- Raw .jsonl session files are not included. They hold raw tool output, including the full text of my private design notes.
- My planning chats were in a separate Claude chat and are not exported here.
