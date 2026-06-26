"""Views for the Jobs module — Kanban board, Table view, Detail panel, New job modal."""

from __future__ import annotations

from datetime import datetime
import webbrowser
from typing import Any

from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, HorizontalScroll, ScrollableContainer, Vertical
from textual.message import Message
from textual.screen import ModalScreen
from textual.widget import Widget
from textual.widgets import (
    Button,
    ContentSwitcher,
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


def _parse_datetime(value: Any) -> datetime | None:
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    text = str(value).strip()
    if not text:
        return None
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return None


def _job_reference_time(job: dict[str, Any]) -> datetime | None:
    return (
        _parse_datetime(job.get("last_action_date"))
        or _parse_datetime(job.get("updated_at"))
        or _parse_datetime(job.get("created_at"))
    )


def _relative_time(value: Any) -> str:
    moment = _parse_datetime(value)
    if moment is None:
        return "No recent activity"
    delta = datetime.now() - moment
    days = delta.days
    if days <= 0:
        return "Updated today"
    if days == 1:
        return "Updated 1 day ago"
    if days < 7:
        return f"Updated {days} days ago"
    weeks = days // 7
    if weeks == 1:
        return "Updated 1 week ago"
    return f"Updated {weeks} weeks ago"


def _job_activity(job: dict[str, Any]) -> str:
    last_action = str(job.get("last_action", "") or "").strip()
    if last_action:
        return f"{last_action}  •  {_relative_time(_job_reference_time(job))}"
    return _relative_time(_job_reference_time(job))


def _is_stale(job: dict[str, Any], threshold_days: int = 10) -> bool:
    moment = _job_reference_time(job)
    if moment is None:
        return True
    return (datetime.now() - moment).days >= threshold_days


def _jobs_summary(jobs: list[dict[str, Any]]) -> dict[str, int]:
    counts = models.stage_counts(get_connection())
    return {
        "tracked": len(jobs),
        "interviews": counts["screen"] + counts["onsite"],
        "offers": counts["offer"],
        "stalled": sum(1 for job in jobs if _is_stale(job)),
    }


# ---------------------------------------------------------------------------
# Detail Panel
# ---------------------------------------------------------------------------


class DetailPanel(Widget):
    """Slides in from the right to show a job's full details."""

    DEFAULT_CSS = """
    DetailPanel {
        dock: right;
        width: 38;
        height: 100%;
        background: #0b1220;
        border-left: solid #2563eb;
        display: none;
        padding: 1 2;
        overflow-y: auto;
    }
    DetailPanel.visible {
        display: block;
    }
    DetailPanel #detail-kicker {
        color: #7dd3fc;
        text-style: bold;
        margin-bottom: 1;
    }
    DetailPanel #detail-title {
        text-style: bold;
        color: #f8fafc;
        margin-bottom: 1;
    }
    DetailPanel #detail-meta {
        color: #94a3b8;
        margin-bottom: 1;
    }
    DetailPanel .detail-field {
        background: #020617;
        border: solid #1e293b;
        padding: 1;
        color: #cbd5e1;
        margin-bottom: 1;
    }
    DetailPanel .edit-hint {
        color: #64748b;
        margin-top: 1;
    }
    """

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._job: dict[str, Any] | None = None
        self._edit_mode = False

    def compose(self) -> ComposeResult:
        yield Static("JOB DETAIL", id="detail-kicker")
        yield Static("", id="detail-title")
        yield Static("", id="detail-meta")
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
            f"{j.get('company', '')} — {j.get('role', '')}"
        )
        self.query_one("#detail-meta", Static).update(
            f"{_job_activity(j)}"
        )
        self.query_one("#detail-company", Static).update(
            f"[#64748b]Company[/#64748b]\n{j.get('company', '')}",
            )
        self.query_one("#detail-company", Static).set_class(True, "detail-field")
        self.query_one("#detail-role", Static).update(
            f"[#64748b]Role[/#64748b]\n{j.get('role', '')}"
        )
        self.query_one("#detail-role", Static).set_class(True, "detail-field")
        self.query_one("#detail-stage", Static).update(
            f"[#64748b]Stage[/#64748b]\n{j.get('stage', '').upper()}"
        )
        self.query_one("#detail-stage", Static).set_class(True, "detail-field")
        self.query_one("#detail-contact", Static).update(
            f"[#64748b]Contact[/#64748b]\n{j.get('contact', '') or '—'}"
        )
        self.query_one("#detail-contact", Static).set_class(True, "detail-field")
        self.query_one("#detail-url", Static).update(
            f"[#64748b]URL[/#64748b]\n{j.get('url', '') or '—'}"
        )
        self.query_one("#detail-url", Static).set_class(True, "detail-field")
        self.query_one("#detail-last-action", Static).update(
            f"[#64748b]Last action[/#64748b]\n{j.get('last_action', '') or '—'}"
        )
        self.query_one("#detail-last-action", Static).set_class(True, "detail-field")
        self.query_one("#detail-date", Static).update(
            f"[#64748b]Activity date[/#64748b]\n{j.get('last_action_date', '') or '—'}"
        )
        self.query_one("#detail-date", Static).set_class(True, "detail-field")
        self.query_one("#detail-notes", Static).update(
            f"[#64748b]Notes[/#64748b]\n{j.get('notes', '') or '—'}"
        )
        self.query_one("#detail-notes", Static).set_class(True, "detail-field")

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
        background: #020617 45%;
    }
    NewJobModal > Vertical {
        width: 60;
        height: auto;
        background: #0b1220;
        border: solid #2563eb;
        padding: 1 2;
    }
    NewJobModal .modal-title {
        text-style: bold;
        color: #f8fafc;
        margin-bottom: 1;
    }
    NewJobModal Label {
        color: #94a3b8;
        margin-top: 1;
    }
    NewJobModal Input {
        margin-bottom: 0;
        background: #020617;
        border: solid #1e293b;
    }
    NewJobModal Select {
        margin-bottom: 0;
        background: #020617;
        border: solid #1e293b;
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
        background: #020617 45%;
    }
    EditJobModal > Vertical {
        width: 60;
        height: auto;
        background: #0b1220;
        border: solid #0ea5e9;
        padding: 1 2;
    }
    EditJobModal .modal-title {
        text-style: bold;
        color: #f8fafc;
        margin-bottom: 1;
    }
    EditJobModal Label {
        color: #94a3b8;
        margin-top: 1;
    }
    EditJobModal Input {
        background: #020617;
        border: solid #1e293b;
    }
    EditJobModal Select {
        background: #020617;
        border: solid #1e293b;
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
        border: solid #1e293b;
        background: #020617;
        padding: 1;
        margin-bottom: 1;
        height: auto;
        color: #e2e8f0;
    }
    JobCard.stale {
        border: solid #9a3412;
    }
    JobCard.--highlight {
        border: solid #2563eb;
        background: #0f172a;
    }
    """

    def __init__(self, job: dict[str, Any], **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._job = job
        if _is_stale(job):
            self.add_class("stale")
        company = job.get("company", "")
        role = job.get("role", "")
        contact = job.get("contact", "") or "No contact yet"
        self.update(
            f"[b]{company}[/b]\n"
            f"{role}\n"
            f"[#64748b]{contact}[/#64748b]\n"
            f"[#94a3b8]{_job_activity(job)}[/#94a3b8]"
        )

    @property
    def job(self) -> dict[str, Any]:
        return self._job


class KanbanColumn(Vertical):
    """A single stage column in the Kanban board."""

    DEFAULT_CSS = """
    KanbanColumn {
        width: 34;
        min-width: 34;
        border: solid #1e293b;
        background: #0b1220;
        margin-right: 1;
        height: 100%;
        padding: 1;
    }
    KanbanColumn.--active {
        border: solid #2563eb;
    }
    KanbanColumn .column-header {
        background: #020617;
        padding: 1;
        text-style: bold;
        color: #7dd3fc;
        margin-bottom: 1;
    }
    KanbanColumn ScrollableContainer {
        height: 1fr;
    }
    KanbanColumn .column-empty {
        color: #475569;
        padding: 1;
    }
    """

    def __init__(self, stage: str, jobs: list[dict[str, Any]], **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._stage = stage
        self._jobs = jobs

    def compose(self) -> ComposeResult:
        count = len(self._jobs)
        yield Static(f"{self._stage.upper()}  •  {count}", classes="column-header")
        with ScrollableContainer():
            if self._jobs:
                for job in self._jobs:
                    yield JobCard(job, id=f"job-{job['id']}")
            else:
                yield Static("No jobs in this stage yet.", classes="column-empty")

    @property
    def stage(self) -> str:
        return self._stage

    def get_cards(self) -> list[JobCard]:
        return list(self.query(JobCard))

    def refresh_jobs(self, jobs: list[dict[str, Any]]) -> None:
        self._jobs = jobs
        container = self.query_one(ScrollableContainer)
        container.remove_children()
        if jobs:
            for job in jobs:
                container.mount(JobCard(job, id=f"job-{job['id']}"))
        else:
            container.mount(Static("No jobs in this stage yet.", classes="column-empty"))
        header = self.query_one(".column-header", Static)
        header.update(f"{self._stage.upper()}  •  {len(jobs)}")

    def set_active(self, active: bool) -> None:
        if active:
            self.add_class("--active")
        else:
            self.remove_class("--active")


class KanbanView(Widget):
    """Horizontal Kanban board showing jobs by stage."""

    DEFAULT_CSS = """
    KanbanView {
        height: 100%;
        width: 100%;
    }
    KanbanView > HorizontalScroll {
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
        with HorizontalScroll():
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

    def _scroll_to_current(self) -> None:
        column = self._current_column()
        if column is None:
            return
        column.scroll_visible()
        cards = column.get_cards()
        index = self._card_index.get(self._col_index, 0)
        if cards and 0 <= index < len(cards):
            cards[index].scroll_visible()

    def _highlight_current(self) -> None:
        for col_i, col in enumerate(self._columns()):
            cards = col.get_cards()
            col.set_active(col_i == self._col_index)
            if not cards:
                self._card_index[col_i] = 0
                continue
            card_i = min(self._card_index.get(col_i, 0), len(cards) - 1)
            self._card_index[col_i] = card_i
            for ci, card in enumerate(cards):
                if col_i == self._col_index and ci == card_i:
                    card.add_class("--highlight")
                else:
                    card.remove_class("--highlight")
        self._scroll_to_current()

    def _current_job(self) -> dict[str, Any] | None:
        col = self._current_column()
        if not col:
            return None
        cards = col.get_cards()
        idx = self._current_card_index()
        if cards and 0 <= idx < len(cards):
            return cards[idx].job
        return None

    def _reload_all(self) -> None:
        db = get_connection()
        for stage in STAGES:
            jobs = models.get_by_stage(db, stage)
            self.query_one(f"#col-{stage}", KanbanColumn).refresh_jobs(jobs)
        self._highlight_current()

    def _focus_job(self, stage: str, job_id: int) -> None:
        if stage not in STAGES:
            return
        self._col_index = STAGES.index(stage)
        column = self.query_one(f"#col-{stage}", KanbanColumn)
        for index, card in enumerate(column.get_cards()):
            if card.job["id"] == job_id:
                self._card_index[self._col_index] = index
                break
        self._highlight_current()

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
            self._focus_job(job["stage"], job["id"])
            self.post_message(JobsRefreshMessage())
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
            old_stage = job["stage"]
            models.update(db, job["id"], stage=new_stage)
            self._reload_stage(old_stage)
            self._reload_stage(new_stage)
            self._focus_job(new_stage, job["id"])
            self.post_message(JobsRefreshMessage())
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
                self.post_message(JobsRefreshMessage())

    def _reload_stage(self, stage: str) -> None:
        db = get_connection()
        jobs = models.get_by_stage(db, stage)
        col_id = f"col-{stage}"
        col = self.query_one(f"#{col_id}", KanbanColumn)
        col.refresh_jobs(jobs)
        self._highlight_current()

    def on_jobs_refresh_message(self, _: JobsRefreshMessage) -> None:
        self._reload_all()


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
        background: #020617 45%;
    }
    ConfirmDeleteModal > Vertical {
        width: 50;
        height: auto;
        background: #0b1220;
        border: solid #dc2626;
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
    TableView .table-toolbar {
        color: #64748b;
        margin-bottom: 1;
    }
    TableView DataTable {
        height: 1fr;
        background: #020617;
        border: solid #1e293b;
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
        yield Static(
            "TABLE MODE  •  press v to return to kanban  •  enter for details",
            classes="table-toolbar",
        )
        yield DataTable(id="jobs-table")
        self._detail_panel = DetailPanel(id="table-detail-panel")
        yield self._detail_panel

    def on_mount(self) -> None:
        table = self.query_one("#jobs-table", DataTable)
        table.cursor_type = "row"
        for col in self.COLUMNS:
            table.add_column(col, key=col.lower().replace(" ", "_"))
        self._reload()

    def _render_rows(self) -> None:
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

    def _reload(self) -> None:
        db = get_connection()
        self._jobs = models.get_all(db)
        self._render_rows()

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
            self.post_message(JobsRefreshMessage())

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
                self.post_message(JobsRefreshMessage())

    @on(DataTable.HeaderSelected)
    def on_header_selected(self, event: DataTable.HeaderSelected) -> None:
        col_key = event.column_key
        self._jobs.sort(key=lambda j: str(j.get(str(col_key), "") or ""))
        self._render_rows()

    def on_jobs_refresh_message(self, _: JobsRefreshMessage) -> None:
        self._reload()


class JobsWorkspaceMetric(Static):
    """Summary metric for the jobs workspace header."""

    DEFAULT_CSS = """
    JobsWorkspaceMetric {
        width: 1fr;
        min-width: 14;
        height: 4;
        background: #020617;
        border: solid #1e293b;
        color: #e2e8f0;
        padding: 0 1;
        margin-right: 1;
        content-align: center middle;
    }
    """

    def __init__(self, label: str, value: str, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.update(f"[b]{value}[/b]\n[#64748b]{label}[/#64748b]")


class JobsWorkspace(Widget):
    """Top-level jobs dashboard with summary and view switching."""

    DEFAULT_CSS = """
    JobsWorkspace {
        height: 100%;
        width: 100%;
    }
    JobsWorkspace .jobs-kicker {
        color: #7dd3fc;
        text-style: bold;
        margin-bottom: 1;
    }
    JobsWorkspace #jobs-title {
        color: #f8fafc;
        text-style: bold;
        margin-bottom: 1;
    }
    JobsWorkspace #jobs-copy {
        color: #94a3b8;
        margin-bottom: 1;
    }
    JobsWorkspace #jobs-metrics {
        height: auto;
        margin-bottom: 1;
    }
    JobsWorkspace #jobs-mode {
        color: #64748b;
        margin-bottom: 1;
    }
    JobsWorkspace ContentSwitcher {
        height: 1fr;
    }
    """

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._mode = "kanban"

    def compose(self) -> ComposeResult:
        yield Static("PIPELINE COMMAND CENTER", classes="jobs-kicker")
        yield Static("Run every application from one board.", id="jobs-title")
        yield Static(
            "Capture new leads quickly, inspect details without context switching, and move work across the pipeline with the keyboard.",
            id="jobs-copy",
        )
        yield Horizontal(id="jobs-metrics")
        yield Static("", id="jobs-mode")
        with ContentSwitcher(initial="jobs-kanban", id="jobs-switcher"):
            yield KanbanView(id="jobs-kanban")
            yield TableView(id="jobs-table")

    def on_mount(self) -> None:
        self._refresh_summary()
        self._update_mode_banner()

    def _refresh_summary(self) -> None:
        db = get_connection()
        jobs = models.get_all(db)
        summary = _jobs_summary(jobs)
        container = self.query_one("#jobs-metrics", Horizontal)
        container.remove_children()
        for label, value in (
            ("Tracked", summary["tracked"]),
            ("Interviews", summary["interviews"]),
            ("Offers", summary["offers"]),
            ("Stalled", summary["stalled"]),
        ):
            container.mount(JobsWorkspaceMetric(label, str(value)))

    def _update_mode_banner(self) -> None:
        if self._mode == "kanban":
            text = "KANBAN MODE  •  h/l columns  •  j/k cards  •  m advance  •  v table"
        else:
            text = "TABLE MODE  •  enter detail  •  d delete  •  v kanban"
        self.query_one("#jobs-mode", Static).update(text)

    def _set_mode(self, mode: str) -> None:
        self._mode = mode
        target = "jobs-kanban" if mode == "kanban" else "jobs-table"
        self.query_one("#jobs-switcher", ContentSwitcher).current = target
        self._update_mode_banner()
        self.query_one(f"#{target}", Widget).focus()

    def _active_view(self) -> KanbanView | TableView:
        if self._mode == "kanban":
            return self.query_one("#jobs-kanban", KanbanView)
        return self.query_one("#jobs-table", TableView)

    def open_new_job(self) -> None:
        self._active_view().action_new_job()

    def show_kanban(self) -> None:
        self._set_mode("kanban")

    def show_table(self) -> None:
        self._set_mode("table")

    def on_switch_to_table_view(self, _: SwitchToTableView) -> None:
        self.show_table()

    def on_switch_to_kanban_view(self, _: SwitchToKanbanView) -> None:
        self.show_kanban()

    def on_jobs_refresh_message(self, _: JobsRefreshMessage) -> None:
        self._refresh_summary()
