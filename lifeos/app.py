"""LifeOS main application."""

from __future__ import annotations

from textual.app import App, ComposeResult
from textual.binding import Binding

from lifeos.registry import ModuleRegistry
from lifeos.ui.shell import Shell


class LifeOSApp(App):
    """A modular, keyboard-driven TUI operating system for personal productivity."""

    TITLE = "LifeOS"
    SUB_TITLE = "Operator Console"

    CSS = """
    Screen {
        background: #020617;
        color: #e2e8f0;
    }
    """

    BINDINGS = [
        Binding("ctrl+q", "quit", "Quit"),
        Binding("ctrl+a", "toggle_ai", "Toggle AI"),
        Binding("ctrl+p", "command_palette_lifeos", "Commands"),
        Binding("question_mark", "help", "Help"),
    ]

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self._module_registry = ModuleRegistry()
        self._shell: Shell | None = None

    def on_mount(self) -> None:
        self._module_registry.load_builtin_modules()
        self._module_registry.load_external_modules()
        self._module_registry.initialize_all()
        modules = self._module_registry.get_modules()
        shell = Shell(modules, id="shell")
        self._shell = shell
        self.mount(shell)

    def action_toggle_ai(self) -> None:
        if self._shell:
            self._shell.toggle_ai_panel()

    def action_command_palette_lifeos(self) -> None:
        from lifeos.modules.base import Command
        from lifeos.ui.command_bar import CommandBar

        commands: list[Command] = []
        if self._shell:
            for mod in self._shell._modules:
                commands.extend(mod.get_commands())
                commands.append(
                    Command(
                        f"switch.{mod.id}",
                        f"Switch to {mod.name}",
                        f"Go to {mod.name} module",
                        lambda m=mod, s=self._shell: s.switch_to_module(m.id),
                    )
                )
        commands.append(
            Command("quit", "Quit LifeOS", "Exit the application", self.action_quit)
        )
        commands.append(
            Command("toggle_ai", "Toggle AI Panel", "Show or hide the AI panel", self.action_toggle_ai)
        )
        self.push_screen(CommandBar(commands))

    def action_help(self) -> None:
        self.notify(
            "ctrl+q quit  ctrl+p commands  ctrl+a assistant  "
            "1-9 jump modules  [/] cycle modules  "
            "jobs: h/l columns  j/k cards  n new  v switch view  enter detail",
            title="LifeOS Keybindings",
            timeout=8,
        )

    def action_quit(self) -> None:
        self.exit()
