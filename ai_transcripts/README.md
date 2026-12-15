# AI transcripts

- `claude-code_<date>_<session>.md`: my Claude Code sessions for this repo, exported from `~/.claude/projects/` as markdown. Each file has the user and assistant turns, with each tool call summarised in one line. Thinking blocks, raw tool output and injected system reminders are left out.
- Before adding these files, I scanned them for API keys and tokens (Groq `gsk_`, Google `AIza`, Anthropic `sk-ant-`, GitHub `ghp_` / `github_pat_`, and other long random-looking keys), replacing any match with `[REDACTED]`. None were found.
- My claude.ai chats are not exported automatically; I add them to this folder by hand.

- Raw .jsonl session files are not included. They hold raw tool output, including the full text of my private design notes, which stay out of this repo. The markdown exports leave raw tool output out.