"""
core/macos/browser_tracker.py
Fetches the active browser tab URL on macOS via AppleScript (osascript).
"""
from __future__ import annotations

import logging
import subprocess
from typing import Optional

log = logging.getLogger("scenoxis.macos.browser_tracker")

_CHROMIUM_BROWSERS = {
    "Google Chrome",
    "Google Chrome Canary",
    "Brave Browser",
    "Microsoft Edge",
    "Arc",
    "Vivaldi",
    "Opera",
}


def get_active_browser_url() -> Optional[str]:
    """Return the active tab URL if the frontmost macOS app is a supported browser."""
    try:
        front = subprocess.run(
            [
                "osascript",
                "-e",
                'tell application "System Events" to get name of first application process whose frontmost is true',
            ],
            capture_output=True,
            text=True,
            timeout=0.6,
        )
        if front.returncode != 0:
            return None
        app_name = front.stdout.strip()
        if not app_name:
            return None

        script = None
        if app_name in ("Safari", "Safari Technology Preview"):
            script = f'tell application "{app_name}" to return URL of front document'
        elif app_name in _CHROMIUM_BROWSERS:
            script = f'tell application "{app_name}" to return URL of active tab of front window'

        if not script:
            return None

        res = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True,
            timeout=0.6,
        )
        if res.returncode == 0:
            url = res.stdout.strip()
            if url:
                if not url.startswith(("http://", "https://")):
                    url = "https://" + url
                return url
    except Exception as exc:
        log.debug("macOS browser URL fetch failed: %s", exc)
    return None
