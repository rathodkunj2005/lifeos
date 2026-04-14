"""Claude Code subprocess integration for LifeOS."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator


async def stream_claude(query: str, context: str = "") -> AsyncIterator[str]:
    """Stream output from `claude --print <query>` subprocess."""
    full_query = f"{context}\n\n{query}" if context else query
    try:
        proc = await asyncio.create_subprocess_exec(
            "claude", "--print", full_query,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        assert proc.stdout is not None
        async for line in proc.stdout:
            yield line.decode(errors="replace")
        await proc.wait()
    except FileNotFoundError:
        yield "[Claude Code not installed. Run `npm install -g @anthropic-ai/claude-code` to enable.]\n"
    except Exception as exc:
        yield f"[Claude error: {exc}]\n"
