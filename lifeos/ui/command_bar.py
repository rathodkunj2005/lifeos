"""Command palette modal for LifeOS."""

from __future__ import annotations

from typing import Any

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Input, ListItem, ListView, Static

from lifeos.modules.base import Command


def _is_subsequence(query: str, text: str) -> bool:
    position = 0
    for char in query:
        position = text.find(char, position)
        if position == -1:
            return False
        position += 1
    return True


def _score_command(command: Command, query: str) -> int:
    if not query:
        return 1

    name = command.name.lower()
    description = command.description.lower()
    command_id = command.id.lower()
    tokens = [token for token in query.lower().split() if token]
    if not tokens:
        return 1

    score = 0
    for token in tokens:
        matched = False
        if token == name or token == command_id:
            score += 120
            matched = True
        if name.startswith(token):
            score += 80
            matched = True
        elif command_id.startswith(token):
            score += 70
            matched = True
        elif token in name:
            score += 55
            matched = True
        elif token in command_id:
            score += 45
            matched = True
        elif token in description:
            score += 25
            matched = True
        elif _is_subsequence(token, name):
            score += 18
            matched = True
        elif _is_subsequence(token, command_id):
            score += 12
            matched = True
        if not matched:
            return -1
    return score


class CommandItem(ListItem):
    """A single command entry in the palette."""

    def __init__(self, command: Command, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._command = command

    def compose(self) -> ComposeResult:
        yield Static(
            f"[b]{self._command.name}[/b]  [#64748b]{self._command.id}[/#64748b]\n"
            f"[#94a3b8]{self._command.description}[/#94a3b8]"
        )

    @property
    def command(self) -> Command:
        return self._command


class CommandBar(ModalScreen[None]):
    """Fuzzy-search command palette."""

    DEFAULT_CSS = """
    CommandBar {
        align: center top;
        background: #020617 45%;
    }
    CommandBar > Vertical {
        margin-top: 2;
        width: 84;
        height: auto;
        max-height: 33;
        background: #0b1220;
        border: solid #2563eb;
        padding: 1 2;
    }
    CommandBar .palette-title {
        color: #f8fafc;
        text-style: bold;
    }
    CommandBar .palette-meta {
        color: #64748b;
        margin-bottom: 1;
    }
    CommandBar Input {
        margin-bottom: 1;
        background: #020617;
        border: solid #1e293b;
    }
    CommandBar ListView {
        height: auto;
        max-height: 18;
        background: transparent;
        border: none;
        margin-bottom: 1;
    }
    CommandBar ListItem {
        padding: 1;
        border: solid transparent;
        background: transparent;
    }
    CommandBar ListItem.--highlight {
        background: #0f172a;
        border: solid #2563eb;
    }
    CommandBar #command-preview {
        height: 4;
        background: #020617;
        border: solid #1e293b;
        color: #94a3b8;
        padding: 1;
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
            yield Static("", id="palette-meta", classes="palette-meta")
            yield Input(placeholder="Search modules, commands, or actions...", id="search-input")
            yield ListView(id="results-list")
            yield Static("", id="command-preview")

    def on_mount(self) -> None:
        self._apply_query("")
        self.query_one("#search-input", Input).focus()

    def _apply_query(self, query: str) -> None:
        if not query:
            self._filtered = list(self._all_commands)
        else:
            ranked = [
                (command, _score_command(command, query))
                for command in self._all_commands
            ]
            self._filtered = [
                command
                for command, score in sorted(
                    ranked,
                    key=lambda item: (-item[1], item[0].name.lower()),
                )
                if score >= 0
            ]
        self._populate(self._filtered)
        self._update_meta(query)
        self._update_preview()

    def _populate(self, commands: list[Command]) -> None:
        lv = self.query_one("#results-list", ListView)
        lv.clear()
        if not commands:
            lv.append(ListItem(Static("[#64748b]No commands match this query.[/#64748b]")))
            return
        for cmd in commands:
            lv.append(CommandItem(cmd))
        lv.index = 0

    def _update_meta(self, query: str) -> None:
        count = len(self._filtered)
        suffix = f" for '{query}'" if query else ""
        self.query_one("#palette-meta", Static).update(
            f"{count} command{'s' if count != 1 else ''}{suffix}  •  enter run  •  esc close"
        )

    def _update_preview(self) -> None:
        lv = self.query_one("#results-list", ListView)
        highlighted = lv.highlighted_child
        preview = self.query_one("#command-preview", Static)
        if isinstance(highlighted, CommandItem):
            command = highlighted.command
            preview.update(
                f"[b]{command.name}[/b]\n"
                f"{command.description}\n"
                f"[#64748b]{command.id}[/#64748b]"
            )
        else:
            preview.update("Pick a command to see its intent and identifier.")

    def on_input_changed(self, event: Input.Changed) -> None:
        self._apply_query(event.value.strip())

    def on_list_view_highlighted(self, _: ListView.Highlighted) -> None:
        self._update_preview()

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
