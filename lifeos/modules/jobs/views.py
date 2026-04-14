"""Views for the Jobs module — Kanban board, Table view, Detail panel, New job modal."""

from __future__ import annotations

import webbrowser
from typing import Any

from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, ScrollableContainer, Vertical
from textual.message import Message
from textual.screen import ModalScreen
from textual.widget import Widget
from textual.widgets import (
    Button,
    DataTable,
    Input,
    Label,
    ListItem,
    ListView,
    Select,
    Static,
)

from lifeos.db import get_connection
from lifeos.modules.jobs import models

STAGES = models.STAGES


# ---------------------------------------------------------------------------
# Detail Panel
# ---------------------------------------------------------------------------


class DetailPanel(Widget):
    """Slides in from the right to show a job's full details."""

    DEFAULT_CSS = """
    DetailPanel {
        dock: right;
        width: 35%;
        height: 100%;
        background: $surface;
        border-left: solid $primary;
        display: none;
        padding: 1 2;
        overflow-y: auto;
    }
    DetailPanel.visible {
        display: block;
    }
    DetailPanel .detail-field-label {
        color: $text-muted;
        text-style: bold;
    }
    DetailPanel .detail-field-value {
        margin-bottom: 1;
    }
    DetailPanel #detail-title {
        text-style: bold;
        color: $primary;
        margin-bottom: 1;
    }
    DetailPanel .edit-hint {
        color: $text-muted;
        margin-top: 1;
    }
    """

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._job: dict[str, Any] | None = None
        self._edit_mode = False

    def compose(self) -> ComposeResult:
        yield Static("", id="detail-title")
        yield Static("", id="detail-company")
        yield Static("", id="detail-role")
        yield Static("", id="detail-stage")
        yield Static("", id="detail-contact")
        yield Static("", id="detail-url")
        yield Static("", id="detail-last-action")
        yield Static("", id="detail-date")
        yield Static("", id="detail-notes")
        yield Static("[dim]e[/dim] edit  [dim]o[/dim] open URL  [dim]ESC[/dim] close", classes="edit-hint")

    def show_job(self, job: dict[str, Any]) -> None:
        self._job = job
        self._edit_mode = False
        self._refresh_display()
        self.add_class("visible")
        self.focus()

    def _refresh_display(self) -> None:
        if not self._job:
            return
        j = self._job
        self.query_one("#detail-title", Static).update(
            f"[bold]{j.get('company', '')}[/bold] — {j.get('role', '')}"
        )
        self.query_one("#detail-company", Static).update(
            f"[dim]Company:[/dim] {j.get('company', '')}"
        )
        self.query_one("#detail-role", Static).update(
            f"[dim]Role:[/dim] {j.get('role', '')}"
        )
        self.query_one("#detail-stage", Static).update(
            f"[dim]Stage:[/dim] {j.get('stage', '')}"
        )
        self.query_one("#detail-contact", Static).update(
            f"[dim]Contact:[/dim] {j.get('contact', '') or '—'}"
        )
        self.query_one("#detail-url", Static).update(
            f"[dim]URL:[/dim] {j.get('url', '') or '—'}"
        )
        self.query_one("#detail-last-action", Static).update(
            f"[dim]Last action:[/dim] {j.get('last_action', '') or '—'}"
        )
        self.query_one("#detail-date", Static).update(
            f"[dim]Date:[/dim] {j.get('last_action_date', '') or '—'}"
        )
        self.query_one("#detail-notes", Static).update(
            f"[dim]Notes:[/dim] {j.get('notes', '') or '—'}"
        )

    def on_key(self, event: Any) -> None:
        if event.key == "escape":
            self.close()
            event.stop()
        elif event.key == "e":
            self._open_edit()
            event.stop()
        elif event.key == "o":
            self._open_url()
            event.stop()

    def _open_url(self) -> None:
        if self._job and self._job.get("url"):
            webbrowser.open(self._job["url"])

    def _open_edit(self) -> None:
        if self._job:
            self.app.push_screen(
                EditJobModal(self._job),
                callback=self._on_edit_done,
            )

    def _on_edit_done(self, updated: dict[str, Any] | None) -> None:
        if updated:
            self._job = updated
            self._refresh_display()
            self.post_message(JobsRefreshMessage())

    def close(self) -> None:
        self.remove_class("visible")
        self._job = None


# ---------------------------------------------------------------------------
# Messages
# ---------------------------------------------------------------------------


class JobsRefreshMessage(Message):
    """Posted when the jobs list should be reloaded."""


# ---------------------------------------------------------------------------
# New Job Modal
# ---------------------------------------------------------------------------


class NewJobModal(ModalScreen[dict[str, Any] | None]):
    """Modal form to create a new job application."""

    DEFAULT_CSS = """
    NewJobModal {
        align: center middle;
    }
    NewJobModal > Vertical {
        width: 60;
        height: auto;
        background: $surface;
        border: solid $primary;
        padding: 1 2;
    }
    NewJobModal .modal-title {
        text-style: bold;
        color: $primary;
        margin-bottom: 1;
    }
    NewJobModal Label {
        color: $text-muted;
        margin-top: 1;
    }
    NewJobModal Input {
        margin-bottom: 0;
    }
    NewJobModal Select {
        margin-bottom: 0;
    }
    NewJobModal .button-row {
        margin-top: 1;
    }
    """

    BINDINGS = [
        Binding("escape", "cancel", "Cancel"),
    ]

    def compose(self) -> ComposeResult:
        with Vertical():
            yield Static("New Job Application", classes="modal-title")
            yield Label("Company *")
            yield Input(placeholder="e.g. Anthropic", id="company")
            yield Label("Role *")
            yield Input(placeholder="e.g. Software Engineer", id="role")
            yield Label("Stage")
            yield Select(
                [(s.capitalize(), s) for s in STAGES],
                value="outreach",
                allow_blank=False,
                id="stage",
            )
            yield Label("Contact")
            yield Input(placeholder="e.g. recruiter@company.com", id="contact")
            yield Label("URL")
            yield Input(placeholder="https://...", id="url")
            yield Label("Notes")
            yield Input(placeholder="Any notes", id="notes")
            with Horizontal(classes="button-row"):
                yield Button("Create", variant="primary", id="submit")
                yield Button("Cancel", variant="default", id="cancel")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "submit":
            self._submit()
        else:
            self.dismiss(None)

    def action_cancel(self) -> None:
        self.dismiss(None)

    def on_key(self, event: Any) -> None:
        if event.key == "enter":
            self._submit()
            event.stop()

    def _submit(self) -> None:
        company = self.query_one("#company", Input).value.strip()
        role = self.query_one("#role", Input).value.strip()
        if not company or not role:
            self.notify("Company and Role are required.", severity="error")
            return
        stage_widget = self.query_one("#stage", Select)
        stage = stage_widget.value if stage_widget.value != Select.NULL else "outreach"
        contact = self.query_one("#contact", Input).value.strip()
        url = self.query_one("#url", Input).value.strip()
        notes = self.query_one("#notes", Input).value.strip()

        db = get_connection()
        job = models.create(
            db,
            company=company,
            role=role,
            stage=str(stage),
            contact=contact,
            url=url,
            notes=notes,
        )
        self.dismiss(job)


# ---------------------------------------------------------------------------
# Edit Job Modal
# ---------------------------------------------------------------------------


class EditJobModal(ModalScreen[dict[str, Any] | None]):
    """Modal form to edit an existing job."""

    DEFAULT_CSS = """
    EditJobModal {
        align: center middle;
    }
    EditJobModal > Vertical {
        width: 60;
        height: auto;
        background: $surface;
        border: solid $accent;
        padding: 1 2;
    }
    EditJobModal .modal-title {
        text-style: bold;
        color: $accent;
        margin-bottom: 1;
    }
    EditJobModal Label {
        color: $text-muted;
        margin-top: 1;
    }
    EditJobModal .button-row {
        margin-top: 1;
    }
    """

    BINDINGS = [
        Binding("escape", "cancel", "Cancel"),
    ]

    def __init__(self, job: dict[str, Any], **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._job = job

    def compose(self) -> ComposeResult:
        j = self._job
        with Vertical():
            yield Static("Edit Job", classes="modal-title")
            yield Label("Company *")
            yield Input(value=j.get("company", ""), id="company")
            yield Label("Role *")
            yield Input(value=j.get("role", ""), id="role")
            yield Label("Stage")
            current_stage = j.get("stage", "outreach")
            yield Select(
                [(s.capitalize(), s) for s in STAGES],
                value=current_stage,
                allow_blank=False,
                id="stage",
            )
            yield Label("Contact")
            yield Input(value=j.get("contact", ""), id="contact")
            yield Label("URL")
            yield Input(value=j.get("url", ""), id="url")
            yield Label("Last Action")
            yield Input(value=j.get("last_action", ""), id="last_action")
            yield Label("Notes")
            yield Input(value=j.get("notes", ""), id="notes")
            with Horizontal(classes="button-row"):
                yield Button("Save", variant="primary", id="submit")
                yield Button("Cancel", variant="default", id="cancel")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "submit":
            self._submit()
        else:
            self.dismiss(None)

    def action_cancel(self) -> None:
        self.dismiss(None)

    def _submit(self) -> None:
        company = self.query_one("#company", Input).value.strip()
        role = self.query_one("#role", Input).value.strip()
        if not company or not role:
            self.notify("Company and Role are required.", severity="error")
            return
        stage_widget = self.query_one("#stage", Select)
        stage = stage_widget.value if stage_widget.value != Select.NULL else self._job.get("stage", "outreach")
        db = get_connection()
        updated = models.update(
            db,
            self._job["id"],
            company=company,
            role=role,
            stage=str(stage),
            contact=self.query_one("#contact", Input).value.strip(),
            url=self.query_one("#url", Input).value.strip(),
            last_action=self.query_one("#last_action", Input).value.strip(),
            notes=self.query_one("#notes", Input).value.strip(),
        )
        self.dismiss(updated)


# ---------------------------------------------------------------------------
# Kanban View
# ---------------------------------------------------------------------------


class JobCard(Static):
    """A single job card in a Kanban column."""

    DEFAULT_CSS = """
    JobCard {
        border: solid $surface-lighten-2;
        padding: 0 1;
        margin-bottom: 1;
        height: auto;
    }
    JobCard.--highlight {
        border: solid $primary;
        background: $surface-lighten-1;
    }
    """

    def __init__(self, job: dict[str, Any], **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._job = job
        company = job.get("company", "")
        role = job.get("role", "")
        date = job.get("last_action_date", "") or ""
        self.update(f"[bold]{company}[/bold]\n{role}\n[dim]{date}[/dim]")

    @property
    def job(self) -> dict[str, Any]:
        return self._job


class KanbanColumn(Vertical):
    """A single stage column in the Kanban board."""

    DEFAULT_CSS = """
    KanbanColumn {
        width: 1fr;
        border: solid $surface-lighten-1;
        margin: 0 1;
        height: 100%;
    }
    KanbanColumn .column-header {
        background: $surface-darken-1;
        padding: 0 1;
        text-style: bold;
        color: $primary;
    }
    KanbanColumn ScrollableContainer {
        height: 1fr;
    }
    """

    def __init__(self, stage: str, jobs: list[dict[str, Any]], **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._stage = stage
        self._jobs = jobs

    def compose(self) -> ComposeResult:
        count = len(self._jobs)
        yield Static(f"{self._stage.upper()} ({count})", classes="column-header")
        with ScrollableContainer():
            for job in self._jobs:
                yield JobCard(job, id=f"job-{job['id']}")

    @property
    def stage(self) -> str:
        return self._stage

    def get_cards(self) -> list[JobCard]:
        return list(self.query(JobCard))

    def refresh_jobs(self, jobs: list[dict[str, Any]]) -> None:
        self._jobs = jobs
        container = self.query_one(ScrollableContainer)
        container.remove_children()
        for job in jobs:
            container.mount(JobCard(job, id=f"job-{job['id']}"))
        header = self.query_one(".column-header", Static)
        header.update(f"{self._stage.upper()} ({len(jobs)})")


class KanbanView(Widget):
    """Horizontal Kanban board showing jobs by stage."""

    DEFAULT_CSS = """
    KanbanView {
        height: 100%;
        width: 100%;
    }
    KanbanView > Horizontal {
        height: 100%;
    }
    """

    BINDINGS = [
        Binding("n", "new_job", "New Job"),
        Binding("v", "table_view", "Table View"),
        Binding("left,h", "prev_column", "Prev Column"),
        Binding("right,l", "next_column", "Next Column"),
        Binding("up,k", "prev_card", "Prev Card"),
        Binding("down,j", "next_card", "Next Card"),
        Binding("enter", "open_detail", "Detail"),
        Binding("m", "move_next_stage", "Move to Next Stage"),
        Binding("d", "delete_job", "Delete"),
    ]

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._col_index = 0
        self._card_index: dict[int, int] = {}
        self._detail_panel: DetailPanel | None = None

    def compose(self) -> ComposeResult:
        db = get_connection()
        with Horizontal():
            for stage in STAGES:
                jobs = models.get_by_stage(db, stage)
                yield KanbanColumn(stage, jobs, id=f"col-{stage}")
        self._detail_panel = DetailPanel(id="detail-panel")
        yield self._detail_panel

    def on_mount(self) -> None:
        self._highlight_current()

    def _columns(self) -> list[KanbanColumn]:
        return list(self.query(KanbanColumn))

    def _current_column(self) -> KanbanColumn | None:
        cols = self._columns()
        if cols and 0 <= self._col_index < len(cols):
            return cols[self._col_index]
        return None

    def _current_card_index(self) -> int:
        return self._card_index.get(self._col_index, 0)

    def _set_card_index(self, idx: int) -> None:
        self._card_index[self._col_index] = idx

    def _highlight_current(self) -> None:
        for col_i, col in enumerate(self._columns()):
            cards = col.get_cards()
            card_i = self._card_index.get(col_i, 0)
            for ci, card in enumerate(cards):
                if col_i == self._col_index and ci == card_i:
                    card.add_class("--highlight")
                else:
                    card.remove_class("--highlight")

    def _current_job(self) -> dict[str, Any] | None:
        col = self._current_column()
        if not col:
            return None
        cards = col.get_cards()
        idx = self._current_card_index()
        if cards and 0 <= idx < len(cards):
            return cards[idx].job
        return None

    def action_prev_column(self) -> None:
        cols = self._columns()
        if cols:
            self._col_index = (self._col_index - 1) % len(cols)
            self._highlight_current()

    def action_next_column(self) -> None:
        cols = self._columns()
        if cols:
            self._col_index = (self._col_index + 1) % len(cols)
            self._highlight_current()

    def action_prev_card(self) -> None:
        col = self._current_column()
        if not col:
            return
        cards = col.get_cards()
        if cards:
            idx = max(0, self._current_card_index() - 1)
            self._set_card_index(idx)
            self._highlight_current()

    def action_next_card(self) -> None:
        col = self._current_column()
        if not col:
            return
        cards = col.get_cards()
        if cards:
            idx = min(len(cards) - 1, self._current_card_index() + 1)
            self._set_card_index(idx)
            self._highlight_current()

    def action_open_detail(self) -> None:
        job = self._current_job()
        if job and self._detail_panel:
            self._detail_panel.show_job(job)

    def action_new_job(self) -> None:
        self.app.push_screen(NewJobModal(), callback=self._on_new_job)

    def _on_new_job(self, job: dict[str, Any] | None) -> None:
        if job:
            self._reload_stage(job["stage"])
            self.notify(f"Added {job['company']} — {job['role']}")

    def action_table_view(self) -> None:
        self.post_message(SwitchToTableView())

    def action_move_next_stage(self) -> None:
        job = self._current_job()
        if not job:
            return
        stages = list(STAGES)
        current_idx = stages.index(job["stage"]) if job["stage"] in stages else 0
        if current_idx < len(stages) - 1:
            new_stage = stages[current_idx + 1]
            db = get_connection()
            models.update(db, job["id"], stage=new_stage)
            self._reload_stage(job["stage"])
            self._reload_stage(new_stage)
            self.notify(f"Moved to {new_stage}")

    def action_delete_job(self) -> None:
        job = self._current_job()
        if not job:
            return
        self.app.push_screen(
            ConfirmDeleteModal(job),
            callback=self._on_delete_confirmed,
        )

    def _on_delete_confirmed(self, confirmed: bool) -> None:
        if confirmed:
            job = self._current_job()
            if job:
                stage = job["stage"]
                db = get_connection()
                models.delete(db, job["id"])
                self._set_card_index(max(0, self._current_card_index() - 1))
                self._reload_stage(stage)

    def _reload_stage(self, stage: str) -> None:
        db = get_connection()
        jobs = models.get_by_stage(db, stage)
        col_id = f"col-{stage}"
        col = self.query_one(f"#{col_id}", KanbanColumn)
        col.refresh_jobs(jobs)
        self._highlight_current()

    def on_jobs_refresh_message(self, _: JobsRefreshMessage) -> None:
        db = get_connection()
        for stage in STAGES:
            jobs = models.get_by_stage(db, stage)
            col = self.query_one(f"#col-{stage}", KanbanColumn)
            col.refresh_jobs(jobs)
        self._highlight_current()


class SwitchToTableView(Message):
    """Posted to request switch to table view."""


class SwitchToKanbanView(Message):
    """Posted to request switch to kanban view."""


# ---------------------------------------------------------------------------
# Confirm Delete Modal
# ---------------------------------------------------------------------------


class ConfirmDeleteModal(ModalScreen[bool]):
    """Confirm deletion of a job."""

    DEFAULT_CSS = """
    ConfirmDeleteModal {
        align: center middle;
    }
    ConfirmDeleteModal > Vertical {
        width: 50;
        height: auto;
        background: $surface;
        border: solid $error;
        padding: 1 2;
    }
    ConfirmDeleteModal .button-row {
        margin-top: 1;
    }
    """

    BINDINGS = [
        Binding("escape", "cancel", "Cancel"),
        Binding("y", "confirm", "Confirm"),
    ]

    def __init__(self, job: dict[str, Any], **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._job = job

    def compose(self) -> ComposeResult:
        j = self._job
        with Vertical():
            yield Static(
                f"Delete [bold]{j.get('company')}[/bold] — {j.get('role')}?\n\n"
                f"Press [bold]y[/bold] to confirm or [bold]ESC[/bold] to cancel.",
            )
            with Horizontal(classes="button-row"):
                yield Button("Delete", variant="error", id="confirm")
                yield Button("Cancel", variant="default", id="cancel")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.dismiss(event.button.id == "confirm")

    def action_cancel(self) -> None:
        self.dismiss(False)

    def action_confirm(self) -> None:
        self.dismiss(True)


# ---------------------------------------------------------------------------
# Table View
# ---------------------------------------------------------------------------


class TableView(Widget):
    """DataTable view showing all jobs."""

    DEFAULT_CSS = """
    TableView {
        height: 100%;
        width: 100%;
    }
    """

    BINDINGS = [
        Binding("n", "new_job", "New Job"),
        Binding("v", "kanban_view", "Kanban View"),
        Binding("d", "delete_job", "Delete"),
        Binding("enter", "open_detail", "Detail"),
    ]

    COLUMNS = ("Company", "Role", "Stage", "Contact", "Last Action", "Date")

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._jobs: list[dict[str, Any]] = []
        self._detail_panel: DetailPanel | None = None

    def compose(self) -> ComposeResult:
        yield DataTable(id="jobs-table")
        self._detail_panel = DetailPanel(id="table-detail-panel")
        yield self._detail_panel

    def on_mount(self) -> None:
        table = self.query_one("#jobs-table", DataTable)
        table.cursor_type = "row"
        for col in self.COLUMNS:
            table.add_column(col, key=col.lower().replace(" ", "_"))
        self._reload()

    def _reload(self) -> None:
        db = get_connection()
        self._jobs = models.get_all(db)
        table = self.query_one("#jobs-table", DataTable)
        table.clear()
        for job in self._jobs:
            table.add_row(
                job.get("company", ""),
                job.get("role", ""),
                job.get("stage", ""),
                job.get("contact", "") or "",
                job.get("last_action", "") or "",
                str(job.get("last_action_date", "") or ""),
                key=str(job["id"]),
            )

    def _selected_job(self) -> dict[str, Any] | None:
        table = self.query_one("#jobs-table", DataTable)
        if table.cursor_row < len(self._jobs):
            return self._jobs[table.cursor_row]
        return None

    def action_open_detail(self) -> None:
        job = self._selected_job()
        if job and self._detail_panel:
            self._detail_panel.show_job(job)

    def action_new_job(self) -> None:
        self.app.push_screen(NewJobModal(), callback=self._on_new_job)

    def _on_new_job(self, job: dict[str, Any] | None) -> None:
        if job:
            self._reload()

    def action_kanban_view(self) -> None:
        self.post_message(SwitchToKanbanView())

    def action_delete_job(self) -> None:
        job = self._selected_job()
        if not job:
            return
        self.app.push_screen(
            ConfirmDeleteModal(job),
            callback=self._on_delete,
        )

    def _on_delete(self, confirmed: bool) -> None:
        if confirmed:
            job = self._selected_job()
            if job:
                db = get_connection()
                models.delete(db, job["id"])
                self._reload()

    @on(DataTable.HeaderSelected)
    def on_header_selected(self, event: DataTable.HeaderSelected) -> None:
        col_key = event.column_key
        self._jobs.sort(key=lambda j: str(j.get(str(col_key), "") or ""))
        table = self.query_one("#jobs-table", DataTable)
        table.clear()
        for job in self._jobs:
            table.add_row(
                job.get("company", ""),
                job.get("role", ""),
                job.get("stage", ""),
                job.get("contact", "") or "",
                job.get("last_action", "") or "",
                str(job.get("last_action_date", "") or ""),
                key=str(job["id"]),
            )
