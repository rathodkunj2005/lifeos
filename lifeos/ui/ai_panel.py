"""AI Panel — tabbed interface for Codex, Claude Code, and Hermes."""

from __future__ import annotations

import asyncio
from typing import Any

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.widget import Widget
from textual.widgets import Button, Input, RichLog, TabbedContent, TabPane

from lifeos.ai.claude_code import stream_claude
from lifeos.ai.codex import CodexClient
from lifeos.ai.hermes import stream_hermes


class AIPanel(Widget):
    """Tabbed AI chat panel with Codex, Claude, and Hermes providers."""

    DEFAULT_CSS = """
    AIPanel {
        dock: right;
        width: 30%;
        height: 100%;
        background: $surface-darken-1;
        border-left: solid $primary;
        display: none;
        padding: 0;
    }
    AIPanel.visible {
        display: block;
    }
    AIPanel TabbedContent {
        height: 1fr;
    }
    AIPanel TabPane {
        height: 100%;
        padding: 0;
    }
    AIPanel .tab-body {
        height: 1fr;
        padding: 0 1;
    }
    AIPanel RichLog {
        height: 1fr;
        border: solid $surface-lighten-1;
        margin-bottom: 1;
    }
    AIPanel .input-row {
        height: auto;
        margin-bottom: 1;
    }
    AIPanel Input {
        width: 1fr;
    }
    AIPanel .send-btn {
        width: auto;
    }
    AIPanel .codex-login {
        height: auto;
        margin: 1;
    }
    """

    BINDINGS = [
        Binding("escape", "close_panel", "Close AI Panel"),
    ]

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._module_context: str = ""

    def compose(self) -> ComposeResult:
        with TabbedContent(id="ai-tabs"):
            with TabPane("Codex", id="tab-codex"):
                with Vertical(classes="tab-body"):
                    yield RichLog(id="codex-log", wrap=True, markup=True)
                    yield Button("Login to Codex", id="codex-login", classes="codex-login")
                    with Vertical(classes="input-row"):
                        yield Input(placeholder="Ask Codex...", id="codex-input")

            with TabPane("Claude", id="tab-claude"):
                with Vertical(classes="tab-body"):
                    yield RichLog(id="claude-log", wrap=True, markup=True)
                    with Vertical(classes="input-row"):
                        yield Input(placeholder="Ask Claude Code...", id="claude-input")

            with TabPane("Hermes", id="tab-hermes"):
                with Vertical(classes="tab-body"):
                    yield RichLog(id="hermes-log", wrap=True, markup=True)
                    with Vertical(classes="input-row"):
                        yield Input(placeholder="Ask Hermes...", id="hermes-input")

    def on_mount(self) -> None:
        self._update_codex_login_visibility()

    def _update_codex_login_visibility(self) -> None:
        login_btn = self.query_one("#codex-login", Button)
        client = CodexClient()
        if client.is_authenticated():
            login_btn.display = False
        else:
            login_btn.display = True

    def set_module_context(self, context: str) -> None:
        self._module_context = context

    def show(self) -> None:
        self.add_class("visible")
        self.focus()

    def hide(self) -> None:
        self.remove_class("visible")

    def action_close_panel(self) -> None:
        self.hide()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "codex-login":
            self._do_codex_login()

    def _do_codex_login(self) -> None:
        def _login() -> None:
            client = CodexClient()
            client.authenticate()

        self.run_worker(_login, thread=True)
        self.notify("Opening Codex authentication in browser...")

    def on_input_submitted(self, event: Input.Submitted) -> None:
        input_id = event.input.id
        query = event.value.strip()
        if not query:
            return
        event.input.clear()

        if input_id == "codex-input":
            self._send_codex(query)
        elif input_id == "claude-input":
            self._send_claude(query)
        elif input_id == "hermes-input":
            self._send_hermes(query)

    def _send_claude(self, query: str) -> None:
        log = self.query_one("#claude-log", RichLog)
        log.write(f"[bold cyan]You:[/bold cyan] {query}")

        context = self._module_context

        async def _stream() -> None:
            log.write("[bold green]Claude:[/bold green] ", end="")
            async for chunk in stream_claude(query, context):
                log.write(chunk, end="")
            log.write("")

        self.run_worker(_stream(), exclusive=False)

    def _send_hermes(self, query: str) -> None:
        log = self.query_one("#hermes-log", RichLog)
        log.write(f"[bold cyan]You:[/bold cyan] {query}")

        context = self._module_context

        async def _stream() -> None:
            log.write("[bold magenta]Hermes:[/bold magenta] ", end="")
            async for chunk in stream_hermes(query, context):
                log.write(chunk, end="")
            log.write("")

        self.run_worker(_stream(), exclusive=False)

    def _send_codex(self, query: str) -> None:
        log = self.query_one("#codex-log", RichLog)
        log.write(f"[bold cyan]You:[/bold cyan] {query}")

        context = self._module_context

        def _run() -> None:
            client = CodexClient()
            if not client.is_authenticated():
                self.app.call_from_thread(
                    log.write,
                    "[yellow]Codex not authenticated. Click 'Login to Codex' above.[/yellow]",
                )
                return
            response = client.complete(query, context)
            self.app.call_from_thread(log.write, f"[bold yellow]Codex:[/bold yellow] {response}")

        self.run_worker(_run, thread=True)
