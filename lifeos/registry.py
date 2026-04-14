"""Module registry for LifeOS."""

from __future__ import annotations

import logging
from importlib.metadata import entry_points
from typing import ClassVar

from lifeos.modules.base import BaseModule

logger = logging.getLogger(__name__)


class ModuleRegistry:
    _instance: ClassVar[ModuleRegistry | None] = None
    _classes: list[type[BaseModule]]
    _instances: dict[str, BaseModule]

    def __new__(cls) -> ModuleRegistry:
        if cls._instance is None:
            inst = super().__new__(cls)
            inst._classes = []
            inst._instances = {}
            cls._instance = inst
        return cls._instance

    def register(self, module_cls: type[BaseModule]) -> None:
        """Register a BaseModule subclass."""
        if module_cls not in self._classes:
            self._classes.append(module_cls)

    def load_builtin_modules(self) -> None:
        """Import and register all built-in modules."""
        from lifeos.modules.jobs.module import JobsModule

        self.register(JobsModule)

    def load_external_modules(self) -> None:
        """Discover and load third-party modules via entry points."""
        eps = entry_points(group="lifeos.modules")
        for ep in eps:
            try:
                cls = ep.load()
                if isinstance(cls, type) and issubclass(cls, BaseModule):
                    self.register(cls)
                    logger.info("Loaded external module: %s", ep.name)
            except Exception as exc:
                logger.warning("Failed to load external module %s: %s", ep.name, exc)

    def get_modules(self) -> list[BaseModule]:
        """Return instantiated modules sorted by id."""
        for cls in self._classes:
            if cls.id not in self._instances:
                self._instances[cls.id] = cls()
        return sorted(self._instances.values(), key=lambda m: m.id)

    def get_module(self, id: str) -> BaseModule | None:
        """Return module by id, or None."""
        self.get_modules()
        return self._instances.get(id)

    def initialize_all(self) -> None:
        """Call initialize() on every registered module, skipping failures."""
        for module in self.get_modules():
            try:
                module.initialize()
            except Exception as exc:
                logger.error("Module %s failed to initialize: %s", module.id, exc)
