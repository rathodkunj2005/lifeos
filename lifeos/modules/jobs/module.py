"""Jobs module — track job applications."""

from __future__ import annotations

from lifeos.db import get_connection
from lifeos.modules.base import BaseModule, Command
from lifeos.modules.jobs import models
from lifeos.modules.jobs.views import KanbanView


class JobsModule(BaseModule):
    id = "jobs"
    name = "Job Tracker"
    icon = "💼"
    keybind = "j"

    def initialize(self) -> None:
        db = get_connection()
        models.run_migrations(db)

    def get_view(self) -> KanbanView:
        return KanbanView()

    def on_ai_query(self, query: str, provider: str) -> str | None:
        db = get_connection()
        counts = models.stage_counts(db)
        lines = ["[LifeOS Jobs Context]"]
        lines.append(f"Active applications: {sum(counts.values())}")
        stage_str = " ".join(f"{s}({n})" for s, n in counts.items())
        lines.append(f"Stages: {stage_str}")
        return "\n".join(lines)

    def get_commands(self) -> list[Command]:
        return [
            Command("jobs.new", "New Job", "Add a new job application", self._new_job),
            Command("jobs.kanban", "Kanban View", "Switch to kanban view", self._kanban),
            Command("jobs.table", "Table View", "Switch to table view", self._table),
        ]

    def _new_job(self) -> None:
        pass

    def _kanban(self) -> None:
        pass

    def _table(self) -> None:
        pass
