"""
core/macos/file_search.py
Searches local files on macOS using Spotlight's mdfind CLI.
"""
from __future__ import annotations

import logging
import subprocess

log = logging.getLogger(__name__)


def search_files(query: str, limit: int = 15) -> list[str]:
    """Search files by name on macOS using mdfind."""
    q = query.strip()
    if not q:
        return []
    try:
        result = subprocess.run(
            ["mdfind", "-name", q],
            capture_output=True,
            text=True,
            timeout=3.0,
        )
        if result.returncode == 0:
            lines = [line.strip() for line in result.stdout.splitlines() if line.strip()]
            return lines[:limit]
        log.warning("mdfind returned exit code %d", result.returncode)
        return []
    except Exception as exc:
        log.error("macOS mdfind search failed: %s", exc)
        return []
