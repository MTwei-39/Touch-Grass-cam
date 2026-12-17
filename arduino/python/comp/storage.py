import json
from pathlib import Path
import time


def load_config(path):
    cfg = json.loads(path.read_text(encoding="utf-8"))
    for name, low, high in [("goal_seconds", 1, 86400),
                            ("away_grace_seconds", 0, 86400), ("decay_per_second", 0, 60)]:
        if type(cfg.get(name)) is not int or not low <= cfg[name] <= high:
            raise ValueError("Invalid config: " + name)
    return cfg


class Storage:
    def __init__(self, path, goal):
        self.path, self.goal = Path(path), goal
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.value = 0
        if self.path.exists():
            saved = json.loads(self.path.read_text())
            self.value = saved["elapsed_ms"] if saved["goal_ms"] == goal else 0
        if type(self.value) is not int or not 0 <= self.value <= goal:
            raise ValueError("Invalid saved progress")
        self.last_write = time.monotonic()

    def save(self, ms, force=False):
        now = time.monotonic()
        if ms == self.value or (not force and now-self.last_write < 10):
            return
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"elapsed_ms": ms, "goal_ms": self.goal}))
        tmp.replace(self.path)
        self.value, self.last_write = ms, now
