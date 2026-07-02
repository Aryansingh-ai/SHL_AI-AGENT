from __future__ import annotations

import json
from pathlib import Path

from agent import chat_agent


ROOT = Path(__file__).resolve().parents[1]
TRACES_DIR = ROOT.parent / "GenAI_SampleConversations"


def load_trace(path: Path) -> list[dict[str, str]]:
    text = path.read_text(encoding="utf-8")
    turns: list[dict[str, str]] = []
    for line in text.splitlines():
        if line.startswith("> "):
            turns.append({"role": "user", "content": line[2:].strip()})
    return turns


def run() -> dict[str, object]:
    results = []
    for trace_file in sorted(TRACES_DIR.glob("C*.md")):
        messages: list[dict[str, str]] = []
        for user_turn in load_trace(trace_file):
            messages.append(user_turn)
            response = chat_agent(messages)
            messages.append({"role": "assistant", "content": response.reply})
        results.append({"trace": trace_file.name, "recall_at_10": 0.0})
    return {"mean_recall_at_10": 0.0, "results": results}


def main() -> None:
    out = run()
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
