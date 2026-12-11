"""
core/macos/hotkey.py
Global hotkey registration for macOS using Carbon RegisterEventHotKey.

Why Carbon RegisterEventHotKey:
- Does NOT require Accessibility permissions (works immediately on first launch).
- Swallows the keystroke cleanly so no stray character is typed into other apps.
- Runs directly on Qt's main Cocoa/CFRunLoop event loop.

Primary shortcut: Option + Shift + Space (⌥⇧Space) — avoids Spotlight (⌘Space)
and macOS Input Source / app bindings on Option+Space.
Fallback shortcut: Control + Option + Space (⌃⌥Space).
"""
from __future__ import annotations

import logging
import sys
from typing import Callable, Optional

log = logging.getLogger(__name__)

# HIToolbox virtual key & modifier constants
_KVK_SPACE = 49
_CMD_KEY = 1 << 8
_SHIFT_KEY = 1 << 9
_OPTION_KEY = 1 << 11
_CONTROL_KEY = 1 << 12

_EVENT_CLASS_KEYBOARD = 0x6B657962  # 'keyb'
_EVENT_HOTKEY_PRESSED = 6
_SIGNATURE = 0x53434E58  # 'SCNX'

_callback: Optional[Callable[[], None]] = None
_hotkey_ref = None
_handler_ref = None
_handler_upp = None
_active_label = "Option+Shift+Space"


def get_hotkey_label() -> str:
    return _active_label


def register(callback: Callable[[], None]) -> bool:
    """Register Option+Shift+Space (fallback Control+Option+Space) via Carbon HIToolbox."""
    global _callback, _hotkey_ref, _handler_ref, _handler_upp, _active_label
    if sys.platform != "darwin":
        return False

    _callback = callback
    try:
        import ctypes

        carbon = ctypes.cdll.LoadLibrary(
            "/System/Library/Frameworks/Carbon.framework/Carbon"
        )

        class EventTypeSpec(ctypes.Structure):
            _fields_ = [
                ("eventClass", ctypes.c_uint32),
                ("eventKind", ctypes.c_uint32),
            ]

        class EventHotKeyID(ctypes.Structure):
            _fields_ = [
                ("signature", ctypes.c_uint32),
                ("id", ctypes.c_uint32),
            ]

        carbon.GetApplicationEventTarget.restype = ctypes.c_void_p

        upp_type = ctypes.CFUNCTYPE(
            ctypes.c_int32, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p
        )

        def _on_hotkey(next_handler, event, user_data):
            if _callback:
                try:
                    _callback()
                except Exception:
                    log.exception("macOS hotkey callback raised")
            return 0  # noErr

        _handler_upp = upp_type(_on_hotkey)

        spec = EventTypeSpec(_EVENT_CLASS_KEYBOARD, _EVENT_HOTKEY_PRESSED)
        carbon.InstallEventHandler.argtypes = [
            ctypes.c_void_p,
            upp_type,
            ctypes.c_uint32,
            ctypes.POINTER(EventTypeSpec),
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_void_p),
        ]
        carbon.InstallEventHandler.restype = ctypes.c_int32

        handler_ref = ctypes.c_void_p()
        target = carbon.GetApplicationEventTarget()
        status = carbon.InstallEventHandler(
            target, _handler_upp, 1, ctypes.byref(spec), None, ctypes.byref(handler_ref)
        )
        if status != 0:
            log.error("InstallEventHandler failed with status %d", status)
            return False
        _handler_ref = handler_ref

        carbon.RegisterEventHotKey.argtypes = [
            ctypes.c_uint32,
            ctypes.c_uint32,
            EventHotKeyID,
            ctypes.c_void_p,
            ctypes.c_uint32,
            ctypes.POINTER(ctypes.c_void_p),
        ]
        carbon.RegisterEventHotKey.restype = ctypes.c_int32

        hk_ref = ctypes.c_void_p()
        hk_id = EventHotKeyID(_SIGNATURE, 1)

        # Primary: Option + Shift + Space
        res = carbon.RegisterEventHotKey(
            _KVK_SPACE,
            _OPTION_KEY | _SHIFT_KEY,
            hk_id,
            target,
            0,
            ctypes.byref(hk_ref),
        )
        if res == 0:
            _hotkey_ref = hk_ref
            _active_label = "Option+Shift+Space"
            log.info("macOS global hotkey Option+Shift+Space registered via Carbon")
            return True

        log.warning("Option+Shift+Space registration failed (%d); trying Control+Option+Space", res)
        res = carbon.RegisterEventHotKey(
            _KVK_SPACE,
            _CONTROL_KEY | _OPTION_KEY,
            hk_id,
            target,
            0,
            ctypes.byref(hk_ref),
        )
        if res == 0:
            _hotkey_ref = hk_ref
            _active_label = "Control+Option+Space"
            log.info("macOS global hotkey Control+Option+Space registered via Carbon")
            return True

        log.error("Failed to register macOS Carbon hotkey (%d)", res)
        return False
    except Exception as exc:
        log.error("macOS Carbon hotkey setup failed: %s", exc)
        return False


def unregister() -> None:
    """Unregister Carbon hotkey and handler."""
    global _hotkey_ref, _handler_ref
    if sys.platform != "darwin":
        return
    try:
        import ctypes

        carbon = ctypes.cdll.LoadLibrary(
            "/System/Library/Frameworks/Carbon.framework/Carbon"
        )
        if _hotkey_ref is not None:
            carbon.UnregisterEventHotKey.argtypes = [ctypes.c_void_p]
            carbon.UnregisterEventHotKey(_hotkey_ref)
            _hotkey_ref = None
        if _handler_ref is not None:
            carbon.RemoveEventHandler.argtypes = [ctypes.c_void_p]
            carbon.RemoveEventHandler(_handler_ref)
            _handler_ref = None
    except Exception:
        pass
