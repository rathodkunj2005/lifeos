"""Entry point for LifeOS."""

from __future__ import annotations


def main() -> None:
    from lifeos.app import LifeOSApp

    app = LifeOSApp()
    app.run()


if __name__ == "__main__":
    main()
