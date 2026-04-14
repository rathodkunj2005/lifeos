"""Shell — the main layout widget for LifeOS."""

from __future__ import annotations

from typing import Any

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, ScrollableContainer, Vertical
from textual.widget import Widget
from textual.widgets import Label, ListItem, ListView, Static

from lifeos.modules.base import BaseModule
from lifeos.ui.ai_panel import AIPanel


class ModuleSidebarItem(ListItem):
    """A single module entry in the sidebar."""

    DEFAULT_CSS = """
    ModuleSidebarItem {
        height: 3;
        padding: 0 1;
    }
    ModuleSidebarItem.--highlight {
        background: $primary 20%;
    }
    """

    def __init__(self, module: BaseModule, index: int, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._module = module
        self._index = index

    def compose(self) -> ComposeResult:
        key = self._module.keybind.upper()
        yield Label(f"[{key}] {self._module.icon} {self._module.name}")

    @property
    def module(self) -> BaseModule:
        return self._module

    @property
    def index(self) -> int:
        return self._index


class Sidebar(Widget):
    """Scrollable sidebar showing all registered modules."""

    DEFAULT_CSS = """
    Sidebar {
        width: 20%;
        height: 100%;
        background: $surface-darken-1;
        border-right: solid $surface-lighten-1;
        padding: 0;
    }
    Sidebar .sidebar-title {
        background: $primary;
        color: $background;
        text-style: bold;
        padding: 0 1;
        height: 3;
        content-align: left middle;
    }
    Sidebar ListView {
        background: transparent;
        height: 1fr;
    }
    """

    def __init__(self, modules: list[BaseModule], **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._modules = modules

    def compose(self) -> ComposeResult:
        yield Static("⚡ LifeOS", classes="sidebar-title")
        lv = ListView(id="module-list")
        for i, mod in enumerate(self._modules):
            lv._nodes.append(ModuleSidebarItem(mod, i))
        yield lv

    def highlight_module(self, module_id: str) -> None:
        lv = self.query_one("#module-list", ListView)
        for item in lv.query(ModuleSidebarItem):
            if item.module.id == module_id:
                lv.index = item.index
                break


class MainPanel(Widget):
    """The main content area — swaps module views."""

    DEFAULT_CSS = """
    MainPanel {
        width: 1fr;
        height: 100%;
        background: $background;
    }
    """

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._current_module_id: str | None = None

    def compose(self) -> ComposeResult:
        yield Static("Loading...", id="main-placeholder")

    def load_module(self, module: BaseModule) -> None:
        if self._current_module_id == module.id:
            return
        self._current_module_id = module.id
        self.remove_children()
        view = module.get_view()
        self.mount(view)


class Shell(Widget):
    """Top-level shell: sidebar + main panel + AI panel."""

    DEFAULT_CSS = """
    Shell {
        width: 100%;
        height: 100%;
        layout: horizontal;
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
        yield Sidebar(self._modules, id="sidebar")
        yield MainPanel(id="main-panel")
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

    def _activate_module(self, idx: int) -> None:
        if not self._modules:
            return
        idx = idx % len(self._modules)
        self._current_idx = idx
        module = self._modules[idx]
        main = self.query_one("#main-panel", MainPanel)
        main.load_module(module)
        sidebar = self.query_one("#sidebar", Sidebar)
        sidebar.highlight_module(module.id)
        if self._ai_panel and self._ai_panel.has_class("visible"):
            context = module.on_ai_query("", "")
            if context:
                self._ai_panel.set_module_context(context)

    def toggle_ai_panel(self) -> None:
        if self._ai_panel:
            if self._ai_panel.has_class("visible"):
                self._ai_panel.hide()
            else:
                if self._modules and self._current_idx < len(self._modules):
                    module = self._modules[self._current_idx]
                    context = module.on_ai_query("", "")
                    if context:
                        self._ai_panel.set_module_context(context)
                self._ai_panel.show()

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
