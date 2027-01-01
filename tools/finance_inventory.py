"""Read-only inventory for portability review. Python 3.10+, no dependencies."""
import argparse
import hashlib
import json
import re
from pathlib import Path

RULES = {
    "tool_search": r"\bToolSearch\b",
    "claude_path": r"\.claude[/\\]|CLAUDE\.md|CLAUDE_\w+",
    "mcp": r"\bmcp\b|mcp__",
    "subagent": r"서브\s*에이전트|\bsubagent\b",
    "excel_native": r"pywin32|win32com|Excel\.Application|xlwings",
    "host_hook": r"UserPromptSubmit|PreToolUse|PostToolUse",
}


def inventory(root):
    rows = []
    for entry in sorted((root / "skills").glob("*/SKILL.md")):
        hits = {}
        requirements = []
        for path in sorted(entry.parent.rglob("*")):
            if path.suffix.lower() not in {".md", ".py", ".js", ".mjs", ".txt"}:
                continue
            if not path.is_file() or not path.resolve().is_relative_to(entry.parent.resolve()):
                continue
            if not path.resolve().is_relative_to(root.resolve()):
                raise ValueError("Outside repository")
            source = path.read_text(encoding="utf-8-sig", errors="replace")
            relative = path.relative_to(root).as_posix()
            if path.name == "requirements.txt":
                requirements.append(relative)
            for key, pattern in RULES.items():
                match = re.search(pattern, source, re.I)
                if match:
                    hits.setdefault(key, []).append([relative, source.count("\n", 0, match.start()) + 1])
        rows.append(dict(skill=entry.parent.name,
                         entry_sha256=hashlib.sha256(entry.read_bytes()).hexdigest(),
                         requirements=requirements, review=hits))
    return rows


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    cli.add_argument("--expect", type=int, help="Optional count check for a pinned baseline")
    args = cli.parse_args()
    rows = inventory(args.root)
    if not rows or (args.expect is not None and len(rows) != args.expect):
        cli.error(f"Found {len(rows)} skill entries, expected {args.expect or 'one or more'}")
    print(json.dumps(rows, ensure_ascii=False, indent=2))
