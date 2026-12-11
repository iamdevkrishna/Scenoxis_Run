"""
core/macos/blur.py
Native macOS frosted-glass blur (NSVisualEffectView) + floating window behavior
across all Spaces and fullscreen apps.
"""
from __future__ import annotations

import logging
import sys

log = logging.getLogger(__name__)


def apply_blur(win_id: int, dark_mode: bool = True) -> bool:
    """Attach an NSVisualEffectView behind Qt's translucent surface."""
    if sys.platform != "darwin":
        return False
    try:
        import ctypes
        import objc
        import AppKit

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
            | AppKit.NSWindowCollectionBehaviorTransient
        )

        content_view = ns_window.contentView()
        if content_view is None:
            return False

        # Avoid stacking duplicate visual effect views on theme reload
        effect_view = None
        for sub in content_view.subviews():
            if isinstance(sub, AppKit.NSVisualEffectView):
                effect_view = sub
                break

        if effect_view is None:
            effect_view = AppKit.NSVisualEffectView.alloc().initWithFrame_(
                content_view.bounds()
            )
            effect_view.setAutoresizingMask_(
                AppKit.NSViewWidthSizable | AppKit.NSViewHeightSizable
            )
            effect_view.setWantsLayer_(True)
            effect_view.layer().setCornerRadius_(10.0)
            effect_view.layer().setMasksToBounds_(True)
            content_view.addSubview_positioned_relativeTo_(
                effect_view, AppKit.NSWindowBelow, None
            )

        material = getattr(
            AppKit,
            "NSVisualEffectMaterialHUDWindow",
            AppKit.NSVisualEffectMaterialPopover,
        )
        effect_view.setMaterial_(material)
        effect_view.setBlendingMode_(AppKit.NSVisualEffectBlendingModeBehindWindow)
        effect_view.setState_(AppKit.NSVisualEffectStateActive)
        appearance_name = (
            AppKit.NSAppearanceNameVibrantDark
            if dark_mode
            else AppKit.NSAppearanceNameVibrantLight
        )
        effect_view.setAppearance_(AppKit.NSAppearance.appearanceNamed_(appearance_name))
        return True
    except Exception as exc:
        log.debug("macOS NSVisualEffectView setup failed: %s", exc)
        return False


def remove_blur(win_id: int) -> None:
    """No-op cleanup stub matching Windows dwm_blur interface."""
    return None
