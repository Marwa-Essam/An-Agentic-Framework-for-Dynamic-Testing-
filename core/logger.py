"""Append-only JSONL trace: every agent action is recorded, so every number in the
thesis can be traced back to a log line."""
import json, time
from pathlib import Path


class TraceLogger:
    def __init__(self, run_dir: Path):
        self.run_dir = Path(run_dir)
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.path = self.run_dir / "trace.jsonl"

    def event(self, agent: str, action: str, **data):
        rec = {"t": round(time.time(), 3), "agent": agent, "action": action, **data}
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, default=str) + "\n")
        print(f"  [{agent}] {action} " + " ".join(f"{k}={v}" for k, v in data.items()
                                                  if not isinstance(v, (list, dict))))

    def save_json(self, name: str, obj):
        (self.run_dir / name).write_text(json.dumps(obj, indent=2, default=str), encoding="utf-8")
