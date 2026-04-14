"""Hermes subprocess integration for LifeOS."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator


async def stream_hermes(query: str, context: str = "") -> AsyncIterator[str]:
    """Stream output from `hermes <query>` subprocess."""
    full_query = f"{context}\n\n{query}" if context else query
    try:
        proc = await asyncio.create_subprocess_exec(
            "hermes", full_query,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        assert proc.stdout is not None
        async for line in proc.stdout:
            yield line.decode(errors="replace")
        await proc.wait()
    except FileNotFoundError:
        yield "[Hermes not installed. Install Hermes to enable this provider.]\n"
    except Exception as exc:
        yield f"[Hermes error: {exc}]\n"
