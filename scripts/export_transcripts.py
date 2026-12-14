"""Export Claude Code session logs (.jsonl) as readable markdown.

Each output file has the user and assistant turns, each tool call summarised in
one line, and the user's answers to questions. Thinking blocks, raw tool output
and injected <system-reminder> blocks are left out. Existing files of the same
name are overwritten. Run scripts/scan_secrets.py on the output afterwards.

usage: python3 scripts/export_transcripts.py <sessions-dir> <out-dir>
  e.g. python3 scripts/export_transcripts.py \
         ~/.claude/projects/-home-yashg-harbor-rl-canary-Yash4616 ai_transcripts
"""

import json
import re
import sys
from pathlib import Path

REMINDER = re.compile(r"<system-reminder>.*?</system-reminder>", re.S)
PASTE_TAG = re.compile(r"</?pasted_content[^>]*>")


def one_line(text, limit=160):
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def summarise_tool(block):
    name, args = block.get("name", "?"), block.get("input") or {}
    if name == "Bash":
        command = one_line(args.get("command", ""), 100 if args.get("description") else 140)
        detail = f"{args['description']} — `{command}`" if args.get("description") else f"`{command}`"
    elif name in ("Read", "Write", "Edit"):
        detail = f"`{args.get('file_path', '')}`"
    elif name == "Agent":
        detail = args.get("description", "")
    else:
        detail = one_line(next((v for v in args.values() if isinstance(v, str)), ""), 140)
    return f"- tool: **{name}** {one_line(detail, 220)}"


def blocks_of(entry):
    content = entry["message"].get("content")
    return [{"type": "text", "text": content}] if isinstance(content, str) else content


def export(path):
    entries = [json.loads(line) for line in path.open() if line.strip()]
    messages = [
        entry
        for entry in entries
        if entry.get("type") in ("user", "assistant")
        and not entry.get("isMeta")
        and not entry.get("isSidechain")
    ]
    if not messages:
        return None, None
    stamps = [entry["timestamp"] for entry in messages if entry.get("timestamp")]
    question_ids, lines, last_role = set(), [], None

    def heading(role):
        nonlocal last_role
        if role != last_role:
            lines.append(f"\n## {role}\n")
            last_role = role

    for entry in messages:
        for block in blocks_of(entry):
            kind = block.get("type")
            if entry["type"] == "user":
                if kind == "text":
                    text = PASTE_TAG.sub("", REMINDER.sub("", block["text"])).strip()
                    if text:
                        heading("User")
                        lines.append(text + "\n")
                elif kind == "tool_result" and block.get("tool_use_id") in question_ids:
                    result = block.get("content")
                    if isinstance(result, list):
                        result = " ".join(part.get("text", "") for part in result)
                    heading("User")
                    lines.append(f"(answers to questions) {result}\n")
            elif kind == "text" and block["text"].strip():
                heading("Assistant")
                lines.append("\n" + block["text"].strip() + "\n")
            elif kind == "tool_use" and block.get("name") == "AskUserQuestion":
                question_ids.add(block.get("id"))
                heading("Assistant")
                for question in block["input"].get("questions", []):
                    options = " / ".join(option["label"] for option in question.get("options", []))
                    lines.append(f"- question: {question['question']} [{options}]")
                lines.append("")
            elif kind == "tool_use":
                heading("Assistant")
                lines.append(summarise_tool(block))

    header = (
        f"# Claude Code session {path.stem}\n\n"
        f"- Started: {stamps[0]}\n- Last message: {stamps[-1]}\n"
        f"- Source: `~/.claude/projects/<this repo>/{path.name}`\n"
        "- Thinking blocks, raw tool output and injected system reminders are left out; "
        "each tool call is one line.\n"
    )
    body = "\n".join(lines)
    while "\n\n\n" in body:
        body = body.replace("\n\n\n", "\n\n")
    name = f"claude-code_{stamps[0][:10]}_{path.stem[:8]}.md"
    return name, header + body + "\n"


def main(argv):
    if len(argv) != 2:
        sys.exit(__doc__)
    sessions_dir, out_dir = Path(argv[0]).expanduser(), Path(argv[1])
    out_dir.mkdir(parents=True, exist_ok=True)
    for path in sorted(sessions_dir.glob("*.jsonl")):
        name, text = export(path)
        if name:
            (out_dir / name).write_text(text)
            print(f"{out_dir / name}")


if __name__ == "__main__":
    main(sys.argv[1:])
