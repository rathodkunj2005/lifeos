"""Base module interface for LifeOS modules."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Callable

from textual.widget import Widget


class Command:
    def __init__(self, id: str, name: str, description: str, callback: Callable):
        self.id = id
        self.name = name
        self.description = description
        self.callback = callback


class BaseModule(ABC):
    id: str
    name: str
    icon: str
    keybind: str
    description: str = ""

    @abstractmethod
    def get_view(self) -> Widget: ...

    def get_commands(self) -> list[Command]:
        return []

    def get_metrics(self) -> list[tuple[str, str]]:
        return []

    def get_shortcuts(self) -> list[tuple[str, str]]:
        return []

    def on_ai_query(self, query: str, provider: str) -> str | None:  # noqa: ARG002
        del query, provider  # intentionally unused in default implementation
        return None

    def initialize(self) -> None:
        """Called once on first load. Run DB migrations here."""
        pass
