"""Command palette modal for LifeOS."""

from __future__ import annotations

from typing import Any

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Input, Label, ListItem, ListView, Static

from lifeos.modules.base import Command


class CommandItem(ListItem):
    """A single command entry in the palette."""

    def __init__(self, command: Command, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._command = command

    def compose(self) -> ComposeResult:
        yield Static(
            f"[bold]{self._command.name}[/bold]  [dim]{self._command.description}[/dim]"
        )

    @property
    def command(self) -> Command:
        return self._command


class CommandBar(ModalScreen[None]):
    """Fuzzy-search command palette."""

    DEFAULT_CSS = """
    CommandBar {
        align: center top;
    }
    CommandBar > Vertical {
        margin-top: 3;
        width: 70;
        height: auto;
        max-height: 30;
        background: $surface;
        border: solid $primary;
        padding: 1;
    }
    CommandBar .palette-title {
        color: $primary;
        text-style: bold;
        margin-bottom: 1;
    }
    CommandBar Input {
        margin-bottom: 1;
    }
    CommandBar ListView {
        height: auto;
        max-height: 20;
    }
    """

    BINDINGS = [
        Binding("escape", "close", "Close"),
        Binding("up", "cursor_up", "Up"),
        Binding("down", "cursor_down", "Down"),
        Binding("enter", "execute", "Execute"),
    ]

    def __init__(self, commands: list[Command], **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._all_commands = commands
        self._filtered: list[Command] = list(commands)

    def compose(self) -> ComposeResult:
        with Vertical():
            yield Static("Command Palette", classes="palette-title")
            yield Input(placeholder="Type to search...", id="search-input")
            yield ListView(id="results-list")

    def on_mount(self) -> None:
        self._populate(self._all_commands)
        self.query_one("#search-input", Input).focus()

    def _populate(self, commands: list[Command]) -> None:
        lv = self.query_one("#results-list", ListView)
        lv.clear()
        for cmd in commands:
            lv.append(CommandItem(cmd))

    def on_input_changed(self, event: Input.Changed) -> None:
        query = event.value.strip().lower()
        if not query:
            self._filtered = list(self._all_commands)
        else:
            self._filtered = [
                c for c in self._all_commands
                if query in c.name.lower() or query in c.description.lower()
            ]
        self._populate(self._filtered)

    def action_close(self) -> None:
        self.dismiss(None)

    def action_execute(self) -> None:
        lv = self.query_one("#results-list", ListView)
        highlighted = lv.highlighted_child
        if highlighted and isinstance(highlighted, CommandItem):
            cmd = highlighted.command
            self.dismiss(None)
            cmd.callback()

    def action_cursor_up(self) -> None:
        self.query_one("#results-list", ListView).action_cursor_up()

    def action_cursor_down(self) -> None:
        self.query_one("#results-list", ListView).action_cursor_down()

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        if isinstance(event.item, CommandItem):
            cmd = event.item.command
            self.dismiss(None)
            cmd.callback()
