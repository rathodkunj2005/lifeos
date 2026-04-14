# Contributing to LifeOS

## The BaseModule Interface

Every module in LifeOS subclasses `lifeos.modules.base.BaseModule`. The interface is:

```python
from abc import ABC, abstractmethod
from textual.widget import Widget
from lifeos.modules.base import BaseModule, Command

class MyModule(BaseModule):
    id = "mymodule"       # unique slug, used in config and URLs
    name = "My Module"    # display name in sidebar
    icon = "🔧"           # single emoji shown in sidebar
    keybind = "m"         # global key that jumps to this module

    def initialize(self) -> None:
        # Run DB migrations here. Called once on first load.
        # If this raises, the module is skipped — app won't crash.
        db = get_connection()
        db.execute("CREATE TABLE IF NOT EXISTS ...")

    def get_view(self) -> Widget:
        # Return the main Textual widget for this module.
        return MyMainView()

    def get_commands(self) -> list[Command]:
        # Expose commands to the command palette (ctrl+p).
        return [
            Command("mymodule.action", "Do Thing", "Description", self._do_thing),
        ]

    def on_ai_query(self, query: str, provider: str) -> str | None:
        # Return context string injected before the user's AI query.
        # Return None to inject nothing.
        return "[MyModule context]\nRelevant data here"
```

### Required attributes

| Attribute | Type | Description |
|-----------|------|-------------|
| `id` | `str` | Unique module identifier. Must be a valid Python identifier. |
| `name` | `str` | Human-readable name shown in the sidebar. |
| `icon` | `str` | Single emoji or ASCII character for the sidebar entry. |
| `keybind` | `str` | Single key that globally activates this module. |

### Required methods

- `get_view() -> Widget`: Returns the Textual widget rendered in the main panel. Called each time the user switches to this module.

### Optional methods

- `initialize() -> None`: Called once when the module is first loaded. Use this for DB migrations via `lifeos.db.get_connection()`. Errors here skip the module instead of crashing LifeOS.
- `get_commands() -> list[Command]`: Commands surfaced in the command palette (`ctrl+p`). Each `Command` has `id`, `name`, `description`, and `callback`.
- `on_ai_query(query, provider) -> str | None`: Inject module-specific context before an AI query. The returned string is prepended to the user's query.

## Adding a module locally

1. Create a package under `lifeos/modules/yourmodule/`.
2. Implement `BaseModule` in `module.py`.
3. Export the class from `__init__.py`.
4. Import and register it in `lifeos/registry.py` inside `load_builtin_modules()`.

That's it — the registry instantiates your class and calls `initialize()` on mount.

## Publishing a third-party module to PyPI

LifeOS uses Python's entry points system for plugin discovery. Any PyPI package can register a LifeOS module without modifying the core.

In your package's `pyproject.toml`:

```toml
[project.entry-points."lifeos.modules"]
yourmodule = "yourpackage.module:YourModuleClass"
```

The key (`yourmodule`) becomes the module's discoverable name. The value is the dotted import path to your `BaseModule` subclass.

When LifeOS starts, `registry.load_external_modules()` calls:

```python
importlib.metadata.entry_points(group="lifeos.modules")
```

and loads every registered module automatically. Users install your module with:

```bash
pip install lifeos-yourmodule
```

No LifeOS config changes needed — it auto-discovers on next launch.

### Example `pyproject.toml` for a third-party module

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "lifeos-habits"
version = "0.1.0"
dependencies = ["lifeos>=0.1.0"]

[project.entry-points."lifeos.modules"]
habits = "lifeos_habits.module:HabitsModule"
```

### Packaging checklist

- [ ] `BaseModule` subclass with all required attributes set
- [ ] `initialize()` creates tables idempotently (`CREATE TABLE IF NOT EXISTS`)
- [ ] `get_view()` returns a valid Textual `Widget`
- [ ] Entry point registered under `lifeos.modules` group
- [ ] Module tested standalone: `from yourpackage.module import YourModule; m = YourModule(); m.initialize()`

## Code style

- Line length: 100 characters
- Formatter: `ruff format`
- Linter: `ruff check`
- No commented-out code
- No blocking calls in Textual event handlers — use `self.run_worker(fn, thread=True)` for slow DB queries
