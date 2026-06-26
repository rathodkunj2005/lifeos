"""Shell — the main layout widget for LifeOS."""

from __future__ import annotations

from typing import Any

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.widget import Widget
from textual.widgets import ListItem, ListView, Static

from lifeos.modules.base import BaseModule
from lifeos.ui.ai_panel import AIPanel


class MetricChip(Static):
    """Compact metric used in the workspace hero."""

    DEFAULT_CSS = """
    MetricChip {
        width: 1fr;
        min-width: 14;
        height: 4;
        background: #0f172a;
        border: solid #1e293b;
        padding: 0 1;
        margin-right: 1;
        color: #e2e8f0;
        content-align: center middle;
    }
    """

    def __init__(self, label: str, value: str, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.set_metric(label, value)

    def set_metric(self, label: str, value: str) -> None:
        self.update(f"[b]{value}[/b]\n[#94a3b8]{label}[/#94a3b8]")


class ModuleSidebarItem(ListItem):
    """A single module entry in the sidebar."""

    DEFAULT_CSS = """
    ModuleSidebarItem {
        padding: 1;
        margin-bottom: 1;
        background: transparent;
        border: solid transparent;
    }
    ModuleSidebarItem.--highlight {
        background: #0f172a;
        border: solid #2563eb;
    }
    ModuleSidebarItem .module-row {
        height: auto;
    }
    ModuleSidebarItem .module-slot {
        width: 4;
        height: 3;
        background: #111827;
        border: solid #1f2937;
        color: #93c5fd;
        content-align: center middle;
        text-style: bold;
        margin-right: 1;
    }
    ModuleSidebarItem .module-copy {
        width: 1fr;
    }
    ModuleSidebarItem .module-title {
        color: #f8fafc;
        text-style: bold;
    }
    ModuleSidebarItem .module-description {
        color: #94a3b8;
    }
    """

    def __init__(self, module: BaseModule, index: int, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._module = module
        self._index = index

    def compose(self) -> ComposeResult:
        with Horizontal(classes="module-row"):
            yield Static(str(self._index + 1), classes="module-slot")
            with Vertical(classes="module-copy"):
                yield Static(f"{self._module.icon} {self._module.name}", classes="module-title")
                subtitle = self._module.description or f"Press {self._module.keybind.upper()} to jump here."
                yield Static(subtitle, classes="module-description")

    @property
    def module(self) -> BaseModule:
        return self._module

    @property
    def index(self) -> int:
        return self._index


class TopBar(Widget):
    """Global shell header."""

    DEFAULT_CSS = """
    TopBar {
        height: 3;
        layout: horizontal;
        background: #0b1220;
        border: solid #1e293b;
        padding: 0 1;
        margin-bottom: 1;
        color: #cbd5e1;
    }
    TopBar #top-brand {
        width: 18;
        color: #7dd3fc;
        text-style: bold;
        content-align: left middle;
    }
    TopBar #top-module {
        width: 1fr;
        color: #e2e8f0;
        content-align: center middle;
    }
    TopBar #top-hints {
        width: auto;
        color: #94a3b8;
        content-align: right middle;
    }
    """

    def compose(self) -> ComposeResult:
        yield Static("LIFEOS", id="top-brand")
        yield Static("", id="top-module")
        yield Static("", id="top-hints")

    def set_state(self, module: BaseModule, index: int, total: int, ai_visible: bool) -> None:
        self.query_one("#top-module", Static).update(
            f"[b]{module.icon} {module.name}[/b]  [#64748b]module {index + 1}/{total}[/#64748b]"
        )
        ai_state = "AI open" if ai_visible else "AI closed"
        self.query_one("#top-hints", Static).update(
            f"ctrl+p commands  ctrl+a {ai_state}  ? help"
        )


class Sidebar(Widget):
    """Sidebar showing modules and shell-level hints."""

    DEFAULT_CSS = """
    Sidebar {
        width: 32;
        height: 100%;
        background: #0b1220;
        border: solid #1e293b;
        padding: 1;
        margin-right: 1;
    }
    Sidebar .sidebar-kicker {
        color: #7dd3fc;
        text-style: bold;
        margin-bottom: 1;
    }
    Sidebar .sidebar-copy {
        color: #94a3b8;
        margin-bottom: 1;
    }
    Sidebar #sidebar-active {
        background: #0f172a;
        border: solid #1e293b;
        color: #cbd5e1;
        padding: 1;
        margin-bottom: 1;
    }
    Sidebar ListView {
        background: transparent;
        border: none;
        height: 1fr;
    }
    Sidebar .sidebar-hints {
        height: auto;
        color: #64748b;
        margin-top: 1;
    }
    """

    def __init__(self, modules: list[BaseModule], **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._modules = modules

    def compose(self) -> ComposeResult:
        yield Static("WORKSPACE", classes="sidebar-kicker")
        yield Static(
            "A focused operating surface for modules, commands, and assistant context.",
            classes="sidebar-copy",
        )
        yield Static("", id="sidebar-active")
        yield ListView(
            *[ModuleSidebarItem(mod, i) for i, mod in enumerate(self._modules)],
            id="module-list",
        )
        yield Static(
            "1-9 jump modules\n[ / ] cycle modules\nctrl+q quit session",
            classes="sidebar-hints",
        )

    def set_active_module(self, module: BaseModule, index: int, total: int) -> None:
        self.query_one("#sidebar-active", Static).update(
            f"[b]Now active[/b]  [#64748b]{index + 1}/{total}[/#64748b]\n"
            f"{module.icon} {module.name}\n"
            f"[#94a3b8]{module.description or 'No module description available.'}[/#94a3b8]"
        )

    def highlight_module(self, module_id: str) -> None:
        lv = self.query_one("#module-list", ListView)
        for item in lv.query(ModuleSidebarItem):
            if item.module.id == module_id:
                lv.index = item.index
                break


class WorkspaceHero(Widget):
    """Current module overview above the main panel."""

    DEFAULT_CSS = """
    WorkspaceHero {
        height: auto;
        background: #0b1220;
        border: solid #1e293b;
        padding: 1 2;
        margin-bottom: 1;
    }
    WorkspaceHero #hero-kicker {
        color: #7dd3fc;
        text-style: bold;
        margin-bottom: 1;
    }
    WorkspaceHero #hero-title {
        color: #f8fafc;
        text-style: bold;
        margin-bottom: 1;
    }
    WorkspaceHero #hero-subtitle {
        color: #94a3b8;
        margin-bottom: 1;
    }
    WorkspaceHero #hero-metrics {
        height: auto;
        margin-bottom: 1;
    }
    WorkspaceHero #hero-commands {
        color: #64748b;
    }
    """

    def compose(self) -> ComposeResult:
        yield Static("", id="hero-kicker")
        yield Static("", id="hero-title")
        yield Static("", id="hero-subtitle")
        yield Horizontal(id="hero-metrics")
        yield Static("", id="hero-commands")

    def set_module(self, module: BaseModule, index: int, total: int) -> None:
        self.query_one("#hero-kicker", Static).update(
            f"ACTIVE MODULE  •  {index + 1}/{total}  •  press {module.keybind.upper()} anytime"
        )
        self.query_one("#hero-title", Static).update(f"{module.icon} {module.name}")
        self.query_one("#hero-subtitle", Static).update(
            module.description or "Keyboard-first workspace surface."
        )

        metrics = module.get_metrics()
        container = self.query_one("#hero-metrics", Horizontal)
        container.remove_children()
        if metrics:
            for label, value in metrics:
                container.mount(MetricChip(label, value))
        else:
            container.mount(MetricChip("Status", "Ready"))

        commands = [command.name for command in module.get_commands()[:4]]
        command_line = "  •  ".join(commands) if commands else "No module commands registered."
        self.query_one("#hero-commands", Static).update(f"Command palette: {command_line}")


class MainPanel(Widget):
    """The main content area — swaps module views."""

    DEFAULT_CSS = """
    MainPanel {
        width: 1fr;
        height: 1fr;
        background: #020617;
        border: solid #1e293b;
        padding: 1;
    }
    """

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._current_module_id: str | None = None

    def compose(self) -> ComposeResult:
        yield Static("Loading workspace...", id="main-placeholder")

    def load_module(self, module: BaseModule) -> None:
        if self._current_module_id == module.id:
            return
        self._current_module_id = module.id
        self.remove_children()
        view = module.get_view()
        self.mount(view)
        view.focus()


class StatusBar(Widget):
    """Bottom status line with global and local shortcuts."""

    DEFAULT_CSS = """
    StatusBar {
        height: 3;
        background: #0b1220;
        border: solid #1e293b;
        color: #94a3b8;
        padding: 0 1;
        margin-top: 1;
    }
    StatusBar #status-line {
        width: 100%;
        height: 100%;
        content-align: left middle;
    }
    """

    def compose(self) -> ComposeResult:
        yield Static("", id="status-line")

    def set_module(self, module: BaseModule, ai_visible: bool) -> None:
        global_keys = "ctrl+p commands  •  ctrl+a ai  •  ? help  •  ctrl+q quit"
        ai_state = "assistant visible" if ai_visible else "assistant hidden"
        shortcuts = module.get_shortcuts()
        local_keys = "  •  ".join(f"{key} {label}" for key, label in shortcuts)
        parts = [global_keys, ai_state]
        if local_keys:
            parts.append(local_keys)
        self.query_one("#status-line", Static).update("  •  ".join(parts))


class Shell(Widget):
    """Top-level shell: header + sidebar + main panel + AI panel."""

    DEFAULT_CSS = """
    Shell {
        width: 100%;
        height: 100%;
        background: #020617;
        color: #e2e8f0;
    }
    Shell > Vertical {
        width: 100%;
        height: 100%;
        padding: 1;
    }
    Shell #shell-body {
        height: 1fr;
    }
    Shell #workspace {
        width: 1fr;
        height: 100%;
    }
    """

    BINDINGS = [
        Binding("1", "jump_module_1", "Module 1", show=False),
        Binding("2", "jump_module_2", "Module 2", show=False),
        Binding("3", "jump_module_3", "Module 3", show=False),
        Binding("4", "jump_module_4", "Module 4", show=False),
        Binding("5", "jump_module_5", "Module 5", show=False),
        Binding("6", "jump_module_6", "Module 6", show=False),
        Binding("7", "jump_module_7", "Module 7", show=False),
        Binding("8", "jump_module_8", "Module 8", show=False),
        Binding("9", "jump_module_9", "Module 9", show=False),
        Binding("[", "prev_module", "Prev Module", show=False),
        Binding("]", "next_module", "Next Module", show=False),
    ]

    def __init__(self, modules: list[BaseModule], **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._modules = modules
        self._current_idx = 0
        self._ai_panel: AIPanel | None = None

    def compose(self) -> ComposeResult:
        with Vertical():
            yield TopBar(id="top-bar")
            with Horizontal(id="shell-body"):
                yield Sidebar(self._modules, id="sidebar")
                with Vertical(id="workspace"):
                    yield WorkspaceHero(id="workspace-hero")
                    yield MainPanel(id="main-panel")
                    yield StatusBar(id="status-bar")
                ai = AIPanel(id="ai-panel")
                self._ai_panel = ai
                yield ai

    def on_mount(self) -> None:
        if self._modules:
            self._activate_module(0)
        self._register_module_keybinds()

    def _register_module_keybinds(self) -> None:
        for mod in self._modules:
            self.app.bind(mod.keybind, f"switch_to_module_{mod.id}", description=mod.name, show=False)

    def _current_module(self) -> BaseModule | None:
        if not self._modules:
            return None
        return self._modules[self._current_idx]

    def _update_chrome(self) -> None:
        module = self._current_module()
        if module is None:
            return
        ai_visible = bool(self._ai_panel and self._ai_panel.has_class("visible"))
        total = len(self._modules)
        self.query_one("#top-bar", TopBar).set_state(module, self._current_idx, total, ai_visible)
        self.query_one("#sidebar", Sidebar).set_active_module(module, self._current_idx, total)
        self.query_one("#workspace-hero", WorkspaceHero).set_module(module, self._current_idx, total)
        self.query_one("#status-bar", StatusBar).set_module(module, ai_visible)
        if self._ai_panel:
            self._ai_panel.set_module_context(module.on_ai_query("", "") or "")

    def _activate_module(self, idx: int) -> None:
        if not self._modules:
            return
        idx = idx % len(self._modules)
        self._current_idx = idx
        module = self._modules[idx]
        self.query_one("#main-panel", MainPanel).load_module(module)
        self.query_one("#sidebar", Sidebar).highlight_module(module.id)
        self._update_chrome()

    def toggle_ai_panel(self) -> None:
        if not self._ai_panel:
            return
        if self._ai_panel.has_class("visible"):
            self._ai_panel.hide()
        else:
            self._ai_panel.show()
        self._update_chrome()

    def get_ai_panel(self) -> AIPanel | None:
        return self._ai_panel

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        if isinstance(event.item, ModuleSidebarItem):
            self._activate_module(event.item.index)

    def action_prev_module(self) -> None:
        self._activate_module(self._current_idx - 1)

    def action_next_module(self) -> None:
        self._activate_module(self._current_idx + 1)

    def _jump_to_index(self, idx: int) -> None:
        if idx < len(self._modules):
            self._activate_module(idx)

    def action_jump_module_1(self) -> None:
        self._jump_to_index(0)

    def action_jump_module_2(self) -> None:
        self._jump_to_index(1)

    def action_jump_module_3(self) -> None:
        self._jump_to_index(2)

    def action_jump_module_4(self) -> None:
        self._jump_to_index(3)

    def action_jump_module_5(self) -> None:
        self._jump_to_index(4)

    def action_jump_module_6(self) -> None:
        self._jump_to_index(5)

    def action_jump_module_7(self) -> None:
        self._jump_to_index(6)

    def action_jump_module_8(self) -> None:
        self._jump_to_index(7)

    def action_jump_module_9(self) -> None:
        self._jump_to_index(8)

    def switch_to_module(self, module_id: str) -> None:
        for i, mod in enumerate(self._modules):
            if mod.id == module_id:
                self._activate_module(i)
                return
