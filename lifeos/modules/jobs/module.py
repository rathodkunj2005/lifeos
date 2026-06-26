"""Jobs module — track job applications."""

from __future__ import annotations

from lifeos.db import get_connection
from lifeos.modules.base import BaseModule, Command
from lifeos.modules.jobs import models
from lifeos.modules.jobs.views import JobsWorkspace


class JobsModule(BaseModule):
    id = "jobs"
    name = "Job Tracker"
    icon = "💼"
    keybind = "j"
    description = "Run your application pipeline from first outreach to final offer."

    def __init__(self) -> None:
        self._view: JobsWorkspace | None = None

    def initialize(self) -> None:
        db = get_connection()
        models.run_migrations(db)

    def get_view(self) -> JobsWorkspace:
        view = JobsWorkspace()
        self._view = view
        return view

    def get_metrics(self) -> list[tuple[str, str]]:
        db = get_connection()
        counts = models.stage_counts(db)
        total = sum(counts.values())
        active = total - counts["rejected"] - counts["ghosted"]
        interviewing = counts["screen"] + counts["onsite"]
        return [
            ("Active", str(active)),
            ("Interviews", str(interviewing)),
            ("Offers", str(counts["offer"])),
            ("Tracked", str(total)),
        ]

    def get_shortcuts(self) -> list[tuple[str, str]]:
        return [
            ("n", "new job"),
            ("v", "toggle view"),
            ("enter", "detail"),
            ("m", "advance"),
            ("d", "delete"),
        ]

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
        if self._view:
            self._view.open_new_job()

    def _kanban(self) -> None:
        if self._view:
            self._view.show_kanban()

    def _table(self) -> None:
        if self._view:
            self._view.show_table()
