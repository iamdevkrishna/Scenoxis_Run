"""
main.py
Scenoxis Run — entry point.

Startup sequence:
  1. Load .env / configure logging
  2. Build QApplication, load stylesheet
  3. Create OverlayWindow (hidden)
  4. Kick off app index scan on a background thread
  5. Register Alt+Space global hotkey → calls window.hotkey_callback()
  6. Enter Qt event loop
"""
import logging
import os
import sys
import threading

from dotenv import load_dotenv

# ── Environment first ────────────────────────────────────────────────────────
load_dotenv()

# Workaround for corporate/proxy SSL certificate issues
import ssl
ssl._create_default_https_context = ssl._create_unverified_context
os.environ.setdefault("PYTHONHTTPSVERIFY", "0")

# ── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("scenoxis")

# ── Qt ───────────────────────────────────────────────────────────────────────
from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QMenu
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFontDatabase, QFont, QAction, QIcon


# Enable High-DPI scaling before creating QApplication (Windows only)
if sys.platform == "win32":
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(2) # PROCESS_PER_MONITOR_DPI_AWARE
    except Exception:
        pass

QApplication.setHighDpiScaleFactorRoundingPolicy(
    Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
)

# ── Project imports ──────────────────────────────────────────────────────────
from ui.overlay_window import OverlayWindow
import core.hotkey as hotkey
import core.app_index as app_index


def _build_app_index():
    """Run on a daemon thread so startup is non-blocking."""
    log.info("Building app index…")
    app_index.init()
    log.info("App index ready — %d entries", app_index.get_index().count())

def _warm_memory_model():
    """Warm up the HuggingFace embeddings in the background so the first query is fast."""
    try:
        # Setting this env var stops HuggingFace from making dozens of HTTP HEAD requests
        os.environ["HF_HUB_OFFLINE"] = "1"
        from agent.memory import get_store
        # This will trigger _get_embeddings() and load the model into memory
        get_store()
    except Exception as exc:
        log.warning("Memory warmup failed (might be first run without cache): %s", exc)
        os.environ.pop("HF_HUB_OFFLINE", None)


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Scenoxis Run")
    app.setApplicationVersion("0.1.0")
    app.setQuitOnLastWindowClosed(False)   # Stay resident when overlay is hidden

    # ── App icon (optional, graceful if missing) ──────────────────────────
    try:
        from PySide6.QtGui import QIcon
        from core.config import get_resource_path
        icon = QIcon(get_resource_path("assets", "icon.png"))
        if not icon.isNull():
            app.setWindowIcon(icon)
    except Exception:
        pass

    # ── Windows-only startup splash screen (like DaVinci Resolve) ────────
    splash = None
    splash_start = 0.0
    from core.config import get_show_splash
    if sys.platform == "win32" and get_show_splash():
        import time
        from ui.splash_screen import ScenoxisSplash
        splash = ScenoxisSplash()
        splash.show()
        splash_start = time.monotonic()
        app.processEvents()

    # ── Create overlay (hidden) ───────────────────────────────────────────
    # We cannot use dummy_parent because it breaks PySide6 WA_TranslucentBackground
    window = OverlayWindow()
    if sys.platform == "win32":
        # Initialize the window by showing it off-screen, forcing DWM to compile the blur frame.
        window.show()
        window.move(-10000, -10000)
    else:
        window.hide()
    log.info("Overlay window created")

    # ── App index scan (background thread) ───────────────────────────────
    if splash:
        splash.set_status("Indexing installed applications...")
    idx_thread = threading.Thread(target=_build_app_index, daemon=True, name="AppIndex")
    idx_thread.start()

    # ── Warm up memory models (background thread) ─────────────────────────
    if splash:
        splash.set_status("Warming up semantic memory...")
    mem_thread = threading.Thread(target=_warm_memory_model, daemon=True, name="MemoryWarmup")
    mem_thread.start()

    # ── Init Currency Converter (background thread) ───────────────────────
    from core.converter import init_converter
    init_converter()

    # ── Global hotkey ─────────────────────────────────────────────────────
    # The hotkey callback is called on the native pump thread; it emits
    # window.toggle_visibility (a Qt signal) which is delivered safe
    # on the main thread via the event loop.
    hotkey_registered = hotkey.register(window.hotkey_callback)
    if sys.platform == "darwin":
        from core.macos.hotkey import get_hotkey_label
        hotkey_label = get_hotkey_label()
    else:
        hotkey_label = "Alt+Space"

    if not hotkey_registered:
        log.warning("Failed to register %s hotkey (check permissions/conflicts)", hotkey_label)
    else:
        log.info("%s hotkey registered — press to open Scenoxis Run", hotkey_label)

    # ── System Tray / Menu Bar ────────────────────────────────────────────
    tray_icon = QSystemTrayIcon(app)
    
    from core.config import get_resource_path
    icon_path = get_resource_path("assets", "icon.png")
    icon = QIcon(icon_path)
    if not icon.isNull():
        tray_icon.setIcon(icon)
    else:
        from PySide6.QtWidgets import QStyle
        tray_icon.setIcon(app.style().standardIcon(QStyle.StandardPixmap.SP_ComputerIcon))
    
    tray_menu = QMenu()

    open_action = QAction(f"Open Scenoxis Run ({hotkey_label})", app)
    open_action.triggered.connect(window.show_overlay)
    tray_menu.addAction(open_action)
    tray_menu.addSeparator()
    
    settings_action = QAction("Settings", app)
    def _open_settings():
        from ui.settings_window import SettingsWindow
        s = SettingsWindow()
        s.exec()
        # Reload theme, width, scale, and blur after settings close
        window.reload_appearance()
    settings_action.triggered.connect(_open_settings)
    tray_menu.addAction(settings_action)
    
    features_action = QAction("Features", app)
    def _open_features():
        from ui.features_window import FeaturesWindow
        f = FeaturesWindow()
        f.exec()
    features_action.triggered.connect(_open_features)
    tray_menu.addAction(features_action)
    
    tray_menu.addSeparator()
    
    quit_action = QAction("Quit", app)
    quit_action.triggered.connect(app.quit)
    tray_menu.addAction(quit_action)
    
    tray_icon.setContextMenu(tray_menu)
    tray_icon.show()

    # ── First-run API key prompt ──────────────────────────────────────────
    def _maybe_first_run_setup():
        from core.config import get_api_key
        if not get_api_key("GROQ"):
            log.info("GROQ_API_KEY not configured — opening first-run setup")
            from ui.settings_window import SettingsWindow
            s = SettingsWindow(first_run=True)
            s.exec()
            window.reload_appearance()
            window.show_overlay()

    # ── Startup splash coordination & ready check ─────────────────────────
    def _check_ready_and_show():
        if splash is not None:
            import time
            elapsed = time.monotonic() - splash_start
            still_loading = idx_thread.is_alive() or mem_thread.is_alive()
            if idx_thread.is_alive():
                splash.set_status("Indexing applications...")
            elif mem_thread.is_alive():
                splash.set_status("Loading memory & AI engine...")
            else:
                splash.set_status("Ready  •  Press Alt+Space anytime")

            # Show splash for at least 1.8s (up to 6.0s if background warmup runs longer)
            if (still_loading and elapsed < 6.0) or elapsed < 1.8:
                QTimer.singleShot(100, _check_ready_and_show)
                return

            log.info("Initialization complete")
            splash.finished.connect(_maybe_first_run_setup)
            splash.fade_out_and_close()
        else:
            if mem_thread.is_alive():
                QTimer.singleShot(100, _check_ready_and_show)
            else:
                log.info("Initialization complete")
                QTimer.singleShot(150, _maybe_first_run_setup)

    _check_ready_and_show()

    # ── Event loop ────────────────────────────────────────────────────────
    exit_code = app.exec()

    # Cleanup
    hotkey.unregister()
    app_index.get_index().stop()
    log.info("Scenoxis Run exited (code=%d)", exit_code)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())

