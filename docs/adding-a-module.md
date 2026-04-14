# Adding a Module to LifeOS

A module is a self-contained feature panel — a database schema, a view widget, and optionally a set of AI context hooks and command palette entries. The Jobs module (`lifeos/modules/jobs/`) is the reference implementation.

---

## 1. Subclass BaseModule

Every module must subclass `lifeos.modules.base.BaseModule` and implement the abstract method `get_view()`.

```python
from textual.widget import Widget
from lifeos.modules.base import BaseModule, Command

class HabitsModule(BaseModule):
    id = "habits"
    name = "Habit Tracker"
    icon = "🔁"
    keybind = "h"
```

### Required attributes

| Attribute | Type | Purpose |
|-----------|------|---------|
| `id` | `str` | Unique slug. Used internally and in config. Must be a valid Python identifier. |
| `name` | `str` | Display name shown in the sidebar. |
| `icon` | `str` | Single emoji or ASCII char shown next to the name. |
| `keybind` | `str` | Global key that switches to this module instantly. |

---

## 2. initialize() — DB migrations

`initialize()` is called once at startup, before any view is rendered. Put your database schema migrations here. Use `CREATE TABLE IF NOT EXISTS` so it's idempotent.

```python
from lifeos.db import get_connection

def initialize(self) -> None:
    db = get_connection()
    db.execute("""
        CREATE TABLE IF NOT EXISTS habits (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            streak INTEGER DEFAULT 0,
            last_done DATE
        )
    """)
```

If `initialize()` raises, LifeOS logs the error and skips your module — the rest of the app continues normally.

---

## 3. get_view() — main widget

Return a Textual `Widget` that renders in the main panel. This is called once when the user first switches to your module.

```python
from lifeos.modules.habits.views import HabitsView

def get_view(self) -> Widget:
    return HabitsView()
```

Build your view as a standard Textual widget. Use `Horizontal`, `Vertical`, `DataTable`, `ListView` etc. Put `DEFAULT_CSS` directly on your widget class.

---

## 4. get_commands() — command palette integration

Return a list of `Command` objects. These appear in the `ctrl+p` command palette.

```python
def get_commands(self) -> list[Command]:
    return [
        Command("habits.new", "New Habit", "Add a new habit", self._new_habit),
        Command("habits.reset", "Reset Streaks", "Reset all habit streaks", self._reset),
    ]
```

`Command(id, name, description, callback)` — `callback` is a zero-arg callable.

---

## 5. on_ai_query() — AI context injection

When the user sends a message in the AI panel while your module is active, LifeOS prepends the string returned by `on_ai_query()` to the query. Return `None` to inject nothing.

```python
from lifeos.db import get_connection

def on_ai_query(self, query: str, provider: str) -> str | None:
    db = get_connection()
    rows = db.execute("SELECT name, streak FROM habits ORDER BY streak DESC LIMIT 5").fetchall()
    lines = ["[LifeOS Habits Context]"]
    for name, streak in rows:
        lines.append(f"  {name}: {streak} day streak")
    return "\n".join(lines)
```

`provider` is `"codex"`, `"claude"`, or `"hermes"` — use it if you want to customize context per provider.

---

## 6. Full example skeleton

```
lifeos_habits/
├── pyproject.toml
├── lifeos_habits/
│   ├── __init__.py
│   ├── module.py
│   ├── models.py
│   └── views.py
```

**`lifeos_habits/module.py`**:
```python
from lifeos.modules.base import BaseModule, Command
from lifeos.modules.habits.views import HabitsView
from lifeos.db import get_connection

class HabitsModule(BaseModule):
    id = "habits"
    name = "Habit Tracker"
    icon = "🔁"
    keybind = "h"

    def initialize(self) -> None:
        db = get_connection()
        db.execute("""
            CREATE TABLE IF NOT EXISTS habits (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                streak INTEGER DEFAULT 0,
                last_done DATE
            )
        """)

    def get_view(self):
        return HabitsView()

    def get_commands(self):
        return [
            Command("habits.new", "New Habit", "Add a habit", self._new),
        ]

    def _new(self):
        pass
```

**`lifeos_habits/__init__.py`**:
```python
from lifeos_habits.module import HabitsModule
__all__ = ["HabitsModule"]
```

---

## 7. Packaging for PyPI

Register your module via the `lifeos.modules` entry point group. LifeOS auto-discovers any installed package that declares this entry point.

**`pyproject.toml`**:
```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "lifeos-habits"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = ["lifeos>=0.1.0"]

[project.entry-points."lifeos.modules"]
habits = "lifeos_habits:HabitsModule"
```

The key (`habits`) is just a label — the value is the dotted import path to your `BaseModule` subclass.

Users install your module with:
```bash
pip install lifeos-habits
```

LifeOS picks it up on next launch with no config changes required.

### Packaging checklist

- [ ] `BaseModule` subclass with `id`, `name`, `icon`, `keybind` set
- [ ] `initialize()` uses `CREATE TABLE IF NOT EXISTS` (idempotent)
- [ ] `get_view()` returns a valid Textual `Widget`
- [ ] Entry point declared under `lifeos.modules` group
- [ ] Standalone import test passes:
  ```bash
  python3 -c "from lifeos_habits import HabitsModule; m = HabitsModule(); m.initialize(); print('ok')"
  ```

---

## 8. Built-in module registration

To add a module to the LifeOS core (not as a plugin), import and register it in `lifeos/registry.py` inside `load_builtin_modules()`:

```python
def load_builtin_modules(self) -> None:
    from lifeos.modules.jobs.module import JobsModule
    from lifeos.modules.habits.module import HabitsModule  # add this

    self.register(JobsModule)
    self.register(HabitsModule)  # and this
```
