"""Simple multi-step ProgressTracker for Openzess agent executions."""

from typing import Dict


class ProgressTracker:
    def __init__(self, total_steps: int) -> None:
        self.total_steps = max(1, total_steps)
        self.completed = 0
        self.label = ""

    def advance(self, count: int = 1, label: str = "") -> Dict[str, object]:
        self.completed = min(self.total_steps, self.completed + max(0, count))
        if label:
            self.label = label
        return self.snapshot()

    def snapshot(self) -> Dict[str, object]:
        return {
            "completed": self.completed,
            "total": self.total_steps,
            "percent": round((self.completed / self.total_steps) * 100.0, 1),
            "label": self.label,
        }
