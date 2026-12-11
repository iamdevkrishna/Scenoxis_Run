"""
core/macos/app_index.py
Scans macOS /Applications, /System/Applications, and ~/Applications for .app
bundles, parses Info.plist via plistlib, and provides prefix-aware rapidfuzz search.
"""
from __future__ import annotations

import logging
import os
import plistlib
import re
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from rapidfuzz import fuzz

log = logging.getLogger(__name__)

SCAN_ROOTS = [
    "/Applications",
    "/System/Applications",
    "/System/Applications/Utilities",
    os.path.expanduser("~/Applications"),
]
FUZZY_THRESHOLD = 75
MAX_RESULTS = 7
REFRESH_INTERVAL = 300


@dataclass
class AppEntry:
    name: str
    exe_path: str
    icon_path: Optional[str] = None
    lnk_path: Optional[str] = None
    score: float = field(default=0.0, repr=False)
    _norm: str = field(default="", init=False, repr=False)

    def __post_init__(self):
        self._norm = re.sub(r"[^a-z0-9 ]", "", self.name.lower()).strip()


def _read_app_metadata(app_path: Path) -> Optional[AppEntry]:
    """Extract display name and icon path from a macOS .app bundle."""
    name = app_path.stem
    icon_path: Optional[str] = None
    plist_path = app_path / "Contents" / "Info.plist"
    if plist_path.is_file():
        try:
            with plist_path.open("rb") as fh:
                info = plistlib.load(fh)
            name = (
                info.get("CFBundleDisplayName")
                or info.get("CFBundleName")
                or app_path.stem
            )
            icon_file = info.get("CFBundleIconFile") or info.get("CFBundleIconName")
            if icon_file:
                if not icon_file.endswith(".icns"):
                    icon_file_icns = icon_file + ".icns"
                else:
                    icon_file_icns = icon_file
                candidate = app_path / "Contents" / "Resources" / icon_file_icns
                if candidate.is_file():
                    icon_path = str(candidate)
        except Exception:
            pass

    if not icon_path:
        res_dir = app_path / "Contents" / "Resources"
        if res_dir.is_dir():
            for p in res_dir.glob("*.icns"):
                icon_path = str(p)
                break

    return AppEntry(
        name=str(name),
        exe_path=str(app_path),
        icon_path=icon_path,
    )


class AppIndex:
    """Thread-safe in-memory index of installed macOS .app bundles."""

    def __init__(self, scan_roots: list[str] | None = None):
        self._entries: list[AppEntry] = []
        self._lock = threading.RLock()
        self._timer: threading.Timer | None = None
        self._scan_roots = scan_roots if scan_roots is not None else SCAN_ROOTS

    def build(self) -> None:
        self._scan()
        self._schedule_refresh()

    def search(self, query: str, limit: int = MAX_RESULTS) -> list[AppEntry]:
        if not query.strip():
            return []

        with self._lock:
            entries = list(self._entries)

        if not entries:
            return []

        norm_query = re.sub(r"[^a-z0-9 ]", "", query.lower()).strip()
        scored: list[tuple[int, int, AppEntry]] = []

        for i, e in enumerate(entries):
            name = e._norm
            if " " in norm_query or len(norm_query) > len(name) + 4:
                continue

            if name == norm_query:
                score = 100
            elif name.startswith(norm_query):
                score = 95 - min(10, len(name) - len(norm_query))
            elif any(w.startswith(norm_query) for w in name.split()):
                score = 88
            else:
                if len(norm_query) < 3:
                    continue
                ratio = fuzz.ratio(norm_query, name)
                if ratio >= FUZZY_THRESHOLD:
                    score = int(ratio * 0.85)
                else:
                    continue

            scored.append((score, i, e))

        scored.sort(key=lambda t: (-t[0], len(t[2].name), t[1]))
        return [e for _, _, e in scored[:limit]]

    def get_entry(self, name: str) -> Optional[AppEntry]:
        results = self.search(name, limit=1)
        return results[0] if results else None

    def count(self) -> int:
        with self._lock:
            return len(self._entries)

    def stop(self) -> None:
        if self._timer:
            self._timer.cancel()

    def _scan(self) -> None:
        t0 = time.perf_counter()
        seen: dict[str, AppEntry] = {}

        for root_str in self._scan_roots:
            root = Path(root_str)
            if not root.is_dir():
                continue
            try:
                for child in root.iterdir():
                    if child.suffix == ".app" and child.is_dir():
                        entry = _read_app_metadata(child)
                        if entry:
                            seen.setdefault(entry.name.lower(), entry)
                    elif child.is_dir() and not child.name.startswith("."):
                        # Check one subfolder level (e.g. /Applications/Setapp or Utilities)
                        try:
                            for sub in child.iterdir():
                                if sub.suffix == ".app" and sub.is_dir():
                                    entry = _read_app_metadata(sub)
                                    if entry:
                                        seen.setdefault(entry.name.lower(), entry)
                        except OSError:
                            continue
            except OSError:
                continue

        entries = sorted(seen.values(), key=lambda e: e.name.lower())
        with self._lock:
            self._entries = entries

        elapsed = (time.perf_counter() - t0) * 1000
        log.info("macOS app index built: %d apps in %.0f ms", len(entries), elapsed)

    def _schedule_refresh(self) -> None:
        self._timer = threading.Timer(REFRESH_INTERVAL, self._refresh_tick)
        self._timer.daemon = True
        self._timer.start()

    def _refresh_tick(self) -> None:
        self._scan()
        self._schedule_refresh()
