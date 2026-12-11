"""
core/macos/system_controls.py
System and media controls for macOS (osascript, pmset, Quartz HID media keys).
"""
from __future__ import annotations

import logging
import re
import subprocess

log = logging.getLogger(__name__)

# HID NX_KEYTYPE values (IOKit/hidsystem/ev_keymap.h)
_NX_KEYTYPE_PLAY = 16
_NX_KEYTYPE_NEXT = 17
_NX_KEYTYPE_PREVIOUS = 18


def _send_media_key(key_type: int) -> bool:
    """Post a system-defined HID media key down+up event on macOS."""
    try:
        import AppKit
        import Quartz

        for state in (0xA, 0xB):  # NX_KEYDOWN = 0xA, NX_KEYUP = 0xB
            ev = AppKit.NSEvent.otherEventWithType_location_modifierFlags_timestamp_windowNumber_context_subtype_data1_data2_(
                14,  # NSEventTypeSystemDefined
                (0, 0),
                state << 8,
                0,
                0,
                None,
                8,
                (key_type << 16) | (state << 8),
                -1,
            )
            Quartz.CGEventPost(Quartz.kCGHIDEventTap, ev.CGEvent())
        return True
    except Exception as exc:
        log.debug("Quartz media key failed (%s), trying AppleScript fallback", exc)
        return False


def execute_sys_control(action: str) -> str:
    """Execute a system or media control command on macOS."""
    act = action.lower().strip()

    if act in ("play", "pause", "play/pause"):
        if not _send_media_key(_NX_KEYTYPE_PLAY):
            subprocess.run(
                ["osascript", "-e", 'tell application "Music" to playpause'],
                capture_output=True,
            )
        return "Media toggled."

    if act in ("next", "skip"):
        if not _send_media_key(_NX_KEYTYPE_NEXT):
            subprocess.run(
                ["osascript", "-e", 'tell application "Music" to next track'],
                capture_output=True,
            )
        return "Skipped to next track."

    if act in ("previous", "prev", "back"):
        if not _send_media_key(_NX_KEYTYPE_PREVIOUS):
            subprocess.run(
                ["osascript", "-e", 'tell application "Music" to previous track'],
                capture_output=True,
            )
        return "Skipped to previous track."

    if act == "mute":
        subprocess.run(
            [
                "osascript",
                "-e",
                "set volume output muted not (output muted of (get volume settings))",
            ],
            capture_output=True,
        )
        return "System volume muted/unmuted."

    if act == "lock":
        subprocess.run(["pmset", "displaysleepnow"], capture_output=True)
        return "Display locked / put to sleep."

    if act == "sleep":
        subprocess.run(["pmset", "sleepnow"], capture_output=True)
        return "System sleep initiated."

    if act == "shutdown":
        subprocess.run(
            ["osascript", "-e", 'tell application "System Events" to shut down'],
            capture_output=True,
        )
        return "System shutting down."

    if act == "volume up":
        subprocess.run(
            [
                "osascript",
                "-e",
                "set volume output volume ((output volume of (get volume settings)) + 10)",
            ],
            capture_output=True,
        )
        return "Volume increased."

    if act == "volume down":
        subprocess.run(
            [
                "osascript",
                "-e",
                "set volume output volume ((output volume of (get volume settings)) - 10)",
            ],
            capture_output=True,
        )
        return "Volume decreased."

    if act.startswith("volume"):
        match = re.search(r"volume\s+(\d+)", act)
        if match:
            target = max(0, min(100, int(match.group(1))))
            subprocess.run(
                ["osascript", "-e", f"set volume output volume {target}"],
                capture_output=True,
            )
            return f"Volume set to {target}%."

    return f"Unknown system control: {action}"
