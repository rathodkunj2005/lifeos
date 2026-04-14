# LifeOS

A modular, keyboard-driven TUI operating system for personal productivity. One terminal. Every tool in one place.

![Demo GIF - coming soon]

---

## What is LifeOS?

LifeOS turns your terminal into a persistent workspace. Modules are full-featured apps — job tracker, notes, tasks — each with a kanban board or table view, an AI panel that understands your context, and a command palette to drive everything without touching the mouse.

The design constraint: keyboard-first, always. No modal popups that need a mouse. No context-switching to a browser tab. One keybind per module, one panel at a time.

---

## Install

```bash
pip install lifeos
```

Or with pipx for isolation:

```bash
pipx install lifeos
```

---

## Quickstart

```bash
lifeos
```

### Keybindings

| Key | Action |
|-----|--------|
| `ctrl+q` | Quit |
| `ctrl+a` | Toggle AI panel |
| `ctrl+p` | Command palette |
| `?` | Show keybinding help |
| `1`–`9` | Jump to module by index |
| `[` / `]` | Cycle through modules |
| `j` | Jump to Job Tracker |

### Job Tracker keybindings

| Key | Action |
|-----|--------|
| `h` / `l` or ←/→ | Move between Kanban columns |
| `j` / `k` or ↑/↓ | Move between job cards |
| `Enter` | Open detail panel |
| `m` | Move card to next stage |
| `n` | New job application |
| `d` | Delete (with confirmation) |
| `v` | Switch between Kanban / Table view |
| `e` (in detail) | Edit job inline |
| `o` (in detail) | Open URL in browser |
| `ESC` | Close detail / modal |

---

## Modules

| Module | Key | Description |
|--------|-----|-------------|
| Job Tracker | `j` | Track applications across outreach → offer with a Kanban board |

More modules coming. Add your own — see [docs/adding-a-module.md](docs/adding-a-module.md).

---

## AI Panel

`ctrl+a` opens a tabbed panel with three providers:

- **Codex** — OpenAI Codex (OAuth2 PKCE or API key)
- **Claude** — Anthropic Claude Code CLI (`claude --print`)
- **Hermes** — Hermes CLI

Each provider is given context from the active module before your query. The Jobs module injects your current stage counts automatically.

---

## Adding your own module

Every module is a Python class that subclasses `BaseModule`:

```python
from lifeos.modules.base import BaseModule

class MyModule(BaseModule):
    id = "my"
    name = "My Module"
    icon = "🔧"
    keybind = "m"

    def get_view(self):
        from textual.widgets import Static
        return Static("Hello, LifeOS!")
```

Register it as a PyPI entry point under `lifeos.modules` and it auto-loads on next launch. Full guide: [docs/adding-a-module.md](docs/adding-a-module.md).

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

Run locally:

```bash
git clone https://github.com/kunjrathod/lifeos
cd lifeos
pip install -e ".[dev]"
lifeos
```

Lint and test:

```bash
ruff check lifeos/
python -m pytest tests/ -v
```
