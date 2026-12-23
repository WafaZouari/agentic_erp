"""One JSON line per question in logs/traces.jsonl."""

import json
import time
from datetime import datetime, timezone
from pathlib import Path

from ai.graph import ask

LOG_FILE = Path(__file__).resolve().parents[1] / "logs" / "traces.jsonl"


def write(entry: dict) -> None:
    LOG_FILE.parent.mkdir(exist_ok=True)
    entry = {"time": datetime.now(timezone.utc).isoformat(), **entry}
    with LOG_FILE.open("a", encoding="utf-8") as file:
        file.write(json.dumps(entry, ensure_ascii=False) + "\n")


async def traced_ask(graph, question: str, history: list) -> dict:
    start = time.perf_counter()
    try:
        state = await ask(graph, question, history)
    except Exception as error:
        write({"question": question, "error": repr(error)})
        raise
    write({"question": question, "route": state["route"],
           "tools": state["trace"], "answer": state["answer"],
           "seconds": round(time.perf_counter() - start, 2)})
    return state
