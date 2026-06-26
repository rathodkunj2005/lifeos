"""AI Panel — tabbed interface for Codex, Claude Code, and Hermes."""

from __future__ import annotations

from typing import Any

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.widget import Widget
from textual.widgets import Button, Input, RichLog, Static, TabbedContent, TabPane

from lifeos.ai.claude_code import stream_claude
from lifeos.ai.codex import CodexClient
from lifeos.ai.hermes import stream_hermes


class AIPanel(Widget):
    """Tabbed AI chat panel with Codex, Claude, and Hermes providers."""

    DEFAULT_CSS = """
    AIPanel {
        width: 42;
        min-width: 36;
        height: 100%;
        background: #0b1220;
        border: solid #1e293b;
        padding: 1;
        margin-left: 1;
        display: none;
    }
    AIPanel.visible {
        display: block;
    }
    AIPanel #ai-title {
        color: #f8fafc;
        text-style: bold;
        margin-bottom: 1;
    }
    AIPanel #ai-context {
        background: #020617;
        border: solid #1e293b;
        color: #94a3b8;
        padding: 1;
        margin-bottom: 1;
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
    }
    AIPanel .provider-copy {
        color: #64748b;
        margin-bottom: 1;
    }
    AIPanel RichLog {
        height: 1fr;
        background: #020617;
        border: solid #1e293b;
        color: #e2e8f0;
        margin-bottom: 1;
    }
    AIPanel .provider-status {
        color: #64748b;
        margin-bottom: 1;
    }
    AIPanel Input {
        width: 1fr;
        background: #020617;
        border: solid #1e293b;
    }
    AIPanel .codex-login {
        height: auto;
        margin-bottom: 1;
    }
    """

    BINDINGS = [
        Binding("escape", "close_panel", "Close AI Panel"),
        Binding("ctrl+1", "focus_codex", "Codex", show=False),
        Binding("ctrl+2", "focus_claude", "Claude", show=False),
        Binding("ctrl+3", "focus_hermes", "Hermes", show=False),
    ]

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._module_context: str = ""

    def compose(self) -> ComposeResult:
        yield Static("Assistant Console", id="ai-title")
        yield Static("", id="ai-context")
        with TabbedContent(initial="tab-codex", id="ai-tabs"):
            with TabPane("Codex", id="tab-codex"):
                with Vertical(classes="tab-body"):
                    yield Static(
                        "Workspace-aware OpenAI reasoning and coding assistance.",
                        classes="provider-copy",
                    )
                    yield RichLog(id="codex-log", wrap=True, markup=True)
                    yield Button("Authenticate Codex", id="codex-login", classes="codex-login")
                    yield Static("Press enter to send.", id="codex-status", classes="provider-status")
                    yield Input(placeholder="Ask Codex about the current module...", id="codex-input")

            with TabPane("Claude", id="tab-claude"):
                with Vertical(classes="tab-body"):
                    yield Static(
                        "Stream responses from Claude Code against the active context.",
                        classes="provider-copy",
                    )
                    yield RichLog(id="claude-log", wrap=True, markup=True)
                    yield Static("Press enter to send.", id="claude-status", classes="provider-status")
                    yield Input(placeholder="Ask Claude to inspect or reason...", id="claude-input")

            with TabPane("Hermes", id="tab-hermes"):
                with Vertical(classes="tab-body"):
                    yield Static(
                        "Fast secondary assistant channel for rough ideas and comparisons.",
                        classes="provider-copy",
                    )
                    yield RichLog(id="hermes-log", wrap=True, markup=True)
                    yield Static("Press enter to send.", id="hermes-status", classes="provider-status")
                    yield Input(placeholder="Ask Hermes for a second pass...", id="hermes-input")

    def on_mount(self) -> None:
        self._update_codex_login_visibility()
        self._render_context()
        self._seed_logs()

    def _seed_logs(self) -> None:
        self.query_one("#codex-log", RichLog).write("[#64748b]Codex ready when authenticated.[/#64748b]")
        self.query_one("#claude-log", RichLog).write("[#64748b]Claude stream console ready.[/#64748b]")
        self.query_one("#hermes-log", RichLog).write("[#64748b]Hermes stream console ready.[/#64748b]")

    def _update_codex_login_visibility(self) -> None:
        login_btn = self.query_one("#codex-login", Button)
        client = CodexClient()
        authenticated = client.is_authenticated()
        login_btn.display = not authenticated
        status = "Authenticated and ready." if authenticated else "Authenticate Codex to start."
        self.query_one("#codex-status", Static).update(status)

    def _render_context(self) -> None:
        if self._module_context.strip():
            lines = [line.strip() for line in self._module_context.splitlines() if line.strip()]
            summary = "  •  ".join(lines[:3])
            self.query_one("#ai-context", Static).update(f"[b]Context[/b]\n{summary}")
        else:
            self.query_one("#ai-context", Static).update(
                "[b]Context[/b]\nNo active module context has been published yet."
            )

    def _focus_active_input(self) -> None:
        tabs = self.query_one("#ai-tabs", TabbedContent)
        target = {
            "tab-codex": "#codex-input",
            "tab-claude": "#claude-input",
            "tab-hermes": "#hermes-input",
        }.get(tabs.active, "#codex-input")
        self.query_one(target, Input).focus()

    def set_module_context(self, context: str) -> None:
        self._module_context = context
        self._render_context()

    def show(self) -> None:
        self.add_class("visible")
        self._focus_active_input()

    def hide(self) -> None:
        self.remove_class("visible")

    def action_close_panel(self) -> None:
        self.hide()

    def action_focus_codex(self) -> None:
        tabs = self.query_one("#ai-tabs", TabbedContent)
        tabs.active = "tab-codex"
        self._focus_active_input()

    def action_focus_claude(self) -> None:
        tabs = self.query_one("#ai-tabs", TabbedContent)
        tabs.active = "tab-claude"
        self._focus_active_input()

    def action_focus_hermes(self) -> None:
        tabs = self.query_one("#ai-tabs", TabbedContent)
        tabs.active = "tab-hermes"
        self._focus_active_input()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "codex-login":
            self._do_codex_login()

    def _do_codex_login(self) -> None:
        def _login() -> None:
            client = CodexClient()
            client.authenticate()
            self.app.call_from_thread(self._update_codex_login_visibility)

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

    def _set_status(self, provider: str, text: str) -> None:
        self.query_one(f"#{provider}-status", Static).update(text)

    def _send_claude(self, query: str) -> None:
        log = self.query_one("#claude-log", RichLog)
        log.write(f"[bold cyan]You:[/bold cyan] {query}")
        self._set_status("claude", "Streaming response...")

        context = self._module_context

        async def _stream() -> None:
            log.write("[bold green]Claude:[/bold green] ", end="")
            async for chunk in stream_claude(query, context):
                log.write(chunk, end="")
            log.write("")
            self._set_status("claude", "Ready for the next prompt.")

        self.run_worker(_stream(), exclusive=False)

    def _send_hermes(self, query: str) -> None:
        log = self.query_one("#hermes-log", RichLog)
        log.write(f"[bold cyan]You:[/bold cyan] {query}")
        self._set_status("hermes", "Streaming response...")

        context = self._module_context

        async def _stream() -> None:
            log.write("[bold magenta]Hermes:[/bold magenta] ", end="")
            async for chunk in stream_hermes(query, context):
                log.write(chunk, end="")
            log.write("")
            self._set_status("hermes", "Ready for the next prompt.")

        self.run_worker(_stream(), exclusive=False)

    def _send_codex(self, query: str) -> None:
        log = self.query_one("#codex-log", RichLog)
        log.write(f"[bold cyan]You:[/bold cyan] {query}")
        self._set_status("codex", "Waiting for Codex...")

        context = self._module_context

        def _run() -> None:
            client = CodexClient()
            if not client.is_authenticated():
                self.app.call_from_thread(
                    log.write,
                    "[yellow]Codex is not authenticated. Use the button above first.[/yellow]",
                )
                self.app.call_from_thread(self._set_status, "codex", "Authenticate Codex to start.")
                return
            response = client.complete(query, context)
            self.app.call_from_thread(log.write, f"[bold yellow]Codex:[/bold yellow] {response}")
            self.app.call_from_thread(self._set_status, "codex", "Ready for the next prompt.")

        self.run_worker(_run, thread=True)
