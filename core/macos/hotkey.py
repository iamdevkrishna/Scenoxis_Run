"""
core/macos/hotkey.py
Global hotkey registration for macOS using Quartz CGEventTap (Option+Space,
with fallback NSEvent global monitor).

Swallows Option+Space so macOS does not insert a non-breaking space into the
active application when opening Scenoxis Run.
"""
from __future__ import annotations

import logging
import threading
from typing import Callable, Optional

log = logging.getLogger(__name__)

# macOS virtual key codes (HIToolbox Events.h)
_KVK_SPACE = 49

_callback: Optional[Callable[[], None]] = None
_tap_thread: Optional[threading.Thread] = None
_run_loop = None
_stop_event = threading.Event()


def is_accessibility_trusted(prompt: bool = False) -> bool:
    """Return True if Accessibility permission is granted (optionally prompting)."""
    try:
        import ApplicationServices
        if prompt:
            options = {ApplicationServices.kAXTrustedCheckOptionPrompt: True}
            return bool(ApplicationServices.AXIsProcessTrustedWithOptions(options))
        return bool(ApplicationServices.AXIsProcessTrusted())
    except Exception:
        try:
            import ctypes
            app_svc = ctypes.cdll.LoadLibrary(
                "/System/Library/Frameworks/ApplicationServices.framework/ApplicationServices"
            )
            app_svc.AXIsProcessTrusted.restype = ctypes.c_bool
            return bool(app_svc.AXIsProcessTrusted())
        except Exception:
            return False


def _run_event_tap() -> None:
    global _run_loop
    try:
        import Quartz

        mask = Quartz.CGEventMaskBit(Quartz.kCGEventKeyDown)

        def _handler(proxy, event_type, event, refcon):
            if event_type == Quartz.kCGEventTapDisabledByTimeout:
                Quartz.CGEventTapEnable(tap, True)
                return event
            if event_type == Quartz.kCGEventKeyDown:
                keycode = Quartz.CGEventGetIntegerValueField(
                    event, Quartz.kCGKeyboardEventKeycode
                )
                flags = Quartz.CGEventGetFlags(event)
                opt_down = bool(flags & Quartz.kCGEventFlagMaskAlternate)
                other_mods = bool(
                    flags
                    & (
                        Quartz.kCGEventFlagMaskCommand
                        | Quartz.kCGEventFlagMaskControl
                        | Quartz.kCGEventFlagMaskShift
                    )
                )
                if keycode == _KVK_SPACE and opt_down and not other_mods:
                    if _callback:
                        try:
                            _callback()
                        except Exception:
                            log.exception("macOS hotkey callback raised")
                    # Swallow Option+Space so it does not insert NBSP
                    return None
            return event

        tap = Quartz.CGEventTapCreate(
            Quartz.kCGSessionEventTap,
            Quartz.kCGHeadInsertEventTap,
            Quartz.kCGEventTapOptionDefault,
            mask,
            _handler,
            None,
        )
        if tap is None:
            log.warning(
                "CGEventTapCreate returned None — grant Accessibility access to Scenoxis Run for Option+Space."
            )
            return

        source = Quartz.CFMachPortCreateRunLoopSource(None, tap, 0)
        _run_loop = Quartz.CFRunLoopGetCurrent()
        Quartz.CFRunLoopAddSource(_run_loop, source, Quartz.kCFRunLoopCommonModes)
        Quartz.CGEventTapEnable(tap, True)
        log.info("macOS global hotkey Option+Space registered via CGEventTap")

        while not _stop_event.is_set():
            Quartz.CFRunLoopRunInMode(Quartz.kCFRunLoopDefaultMode, 0.25, False)

        Quartz.CGEventTapEnable(tap, False)
        _run_loop = None
    except Exception as exc:
        log.error("macOS hotkey tap failed: %s", exc)


def register(callback: Callable[[], None]) -> bool:
    """
    Start listening for Option+Space globally on macOS.
    Triggers macOS Accessibility prompt on first run if not yet trusted.
    """
    global _callback, _tap_thread
    _callback = callback
    _stop_event.clear()

    trusted = is_accessibility_trusted(prompt=True)
    if not trusted:
        log.warning("Accessibility permission not yet granted; Option+Space may require approval in System Settings.")

    _tap_thread = threading.Thread(
        target=_run_event_tap, daemon=True, name="MacHotkeyTap"
    )
    _tap_thread.start()
    return trusted


def unregister() -> None:
    """Stop the macOS CGEventTap run loop."""
    _stop_event.set()
    try:
        if _run_loop is not None:
            import Quartz
            Quartz.CFRunLoopStop(_run_loop)
    except Exception:
        pass
    if _tap_thread:
        _tap_thread.join(timeout=1.0)
