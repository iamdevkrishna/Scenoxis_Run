"""
core/macos/blur.py
Configures the macOS NSWindow for Scenoxis Run without adding any AppKit subview
on top of Qt's QNSView (adding NSVisualEffectView as a subview of QNSView covers
Qt's widgets). Uses WindowServer background blur via CoreGraphics when available,
alongside Qt's own translucent rounded card in paintEvent.
"""
from __future__ import annotations

import logging
import sys

log = logging.getLogger(__name__)


def apply_blur(win_id: int, dark_mode: bool = True, blur_radius: int | None = None) -> bool:
    """Configure floating NSWindow behavior and compositor background blur on macOS."""
    if sys.platform != "darwin":
        return False
    try:
        import ctypes
        import AppKit
        import objc
        from core.config import get_blur_amount

        radius = get_blur_amount() if blur_radius is None else max(0, min(100, int(blur_radius)))

        ns_view = objc.objc_object(c_void_p=ctypes.c_void_p(int(win_id)))
        ns_window = ns_view.window()
        if ns_window is None:
            return False

        ns_window.setOpaque_(False)
        ns_window.setBackgroundColor_(AppKit.NSColor.clearColor())
        ns_window.setHasShadow_(True)
        ns_window.setLevel_(AppKit.NSFloatingWindowLevel)
        ns_window.setCollectionBehavior_(
            AppKit.NSWindowCollectionBehaviorCanJoinAllSpaces
            | AppKit.NSWindowCollectionBehaviorFullScreenAuxiliary
            | AppKit.NSWindowCollectionBehaviorMoveToActiveSpace
        )

        # Clean up any previously attached NSVisualEffectView if present
        content_view = ns_window.contentView()
        if content_view is not None:
            for sub in list(content_view.subviews()):
                if isinstance(sub, AppKit.NSVisualEffectView):
                    sub.removeFromSuperview()

        # Request WindowServer compositor blur directly on the NSWindow (no subview overlay)
        try:
            cg = ctypes.cdll.LoadLibrary(
                "/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics"
            )
            cg.CGSMainConnectionID.restype = ctypes.c_uint32
            cg.CGSSetWindowBackgroundBlurRadius.argtypes = [
                ctypes.c_uint32,
                ctypes.c_uint32,
                ctypes.c_int,
            ]
            cg.CGSSetWindowBackgroundBlurRadius.restype = ctypes.c_int32
            cid = cg.CGSMainConnectionID()
            wid = int(ns_window.windowNumber())
            if wid > 0:
                cg.CGSSetWindowBackgroundBlurRadius(cid, wid, radius)
        except Exception as exc:
            log.debug("CGSSetWindowBackgroundBlurRadius unavailable: %s", exc)

        return True
    except Exception as exc:
        log.debug("macOS window configuration failed: %s", exc)
        return False


def activate_app() -> None:
    """Bring the LSUIElement Qt app to the foreground so SearchBar receives keyboard input."""
    if sys.platform != "darwin":
        return
    try:
        import AppKit
        app = AppKit.NSApplication.sharedApplication()
        app.activateIgnoringOtherApps_(True)
    except Exception as exc:
        log.debug("activateIgnoringOtherApps failed: %s", exc)


def remove_blur(win_id: int) -> None:
    """No-op cleanup stub matching Windows dwm_blur interface."""
    return None
