import os
import json
import logging
from typing import Any, Dict

log = logging.getLogger(__name__)

APP_NAME = "ScenoxisRun"

def get_config_dir() -> str:
    import sys
    if sys.platform == "darwin":
        base_dir = os.path.expanduser("~/Library/Application Support")
    elif sys.platform == "win32":
        base_dir = os.environ.get("APPDATA", os.path.expanduser("~"))
    else:
        base_dir = os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config"))
    config_dir = os.path.join(base_dir, APP_NAME)
    if not os.path.exists(config_dir):
        try:
            os.makedirs(config_dir, exist_ok=True)
        except Exception as e:
            log.error(f"Failed to create config directory: {e}")
    return config_dir

def get_config_file() -> str:
    return os.path.join(get_config_dir(), "config.json")

def load_config() -> Dict[str, Any]:
    config_file = get_config_file()
    if os.path.exists(config_file):
        try:
            with open(config_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            log.error(f"Failed to load config: {e}")
            return {}
    return {}

def save_config(config: Dict[str, Any]):
    config_file = get_config_file()
    try:
        with open(config_file, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=4)
    except Exception as e:
        log.error(f"Failed to save config: {e}")

def get(key: str, default: Any = None) -> Any:
    return load_config().get(key, default)

def set(key: str, value: Any):
    config = load_config()
    config[key] = value
    save_config(config)

def get_api_key(service: str) -> str:
    """Gets API key from config, fallback to environment variable."""
    key = get(f"{service.upper()}_API_KEY", "")
    if not key:
        key = os.environ.get(f"{service.upper()}_API_KEY", "")
    return key

def get_llm_model() -> str:
    """Gets the main LLM model from saved config, env, or default."""
    return get("LLM_MODEL", "") or os.environ.get("LLM_MODEL") or "openai/gpt-oss-120b"

def get_vision_model() -> str:
    """Gets the vision model from saved config, env, or default."""
    return get("VISION_MODEL", "") or os.environ.get("VISION_MODEL") or "qwen/qwen3.8-27b"

def get_window_width() -> int:
    """Gets configured overlay width in pixels (default 600)."""
    try:
        return max(480, min(960, int(get("window_width", 600))))
    except Exception:
        return 600

def get_ui_scale() -> float:
    """Gets configured UI scale factor (default 1.0)."""
    try:
        return max(0.80, min(1.60, float(get("ui_scale", 1.0))))
    except Exception:
        return 1.0

def get_blur_amount() -> int:
    """Gets configured blur radius (0-100, default 48 on macOS)."""
    try:
        return max(0, min(100, int(get("blur_amount", 48))))
    except Exception:
        return 48

def get_glow_intensity() -> int:
    """Gets configured Windows logo glow intensity percentage (0-180, default 115)."""
    try:
        return max(0, min(180, int(get("glow_intensity", 115))))
    except Exception:
        return 115

def get_show_splash() -> bool:
    """Gets whether the Windows startup splash screen should be shown."""
    val = get("show_splash", True)
    return True if val is None else bool(val)

def get_show_intent_badge() -> bool:
    """Gets whether intent badges (CALC, LAUNCH, VISION...) appear in the search bar."""
    val = get("show_intent_badge", True)
    return True if val is None else bool(val)

def get_max_panel_height() -> int:
    """Gets maximum chat/results panel height in pixels (320-760, default 540)."""
    try:
        return max(320, min(760, int(get("max_panel_height", 540))))
    except Exception:
        return 540

def is_dark_mode() -> bool:
    """Determine if we should use dark mode."""
    theme = get("theme", "system").lower()
    if theme == "dark":
        return True
    if theme == "light":
        return False
    
    # System default detection
    import sys
    if sys.platform == "darwin":
        try:
            import subprocess
            res = subprocess.run(
                ["defaults", "read", "-g", "AppleInterfaceStyle"],
                capture_output=True, text=True, timeout=1.0,
            )
            return res.returncode == 0 and "dark" in res.stdout.lower()
        except Exception:
            return True

    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize")
        value, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
        return value == 0
    except Exception:
        return True # Default to dark on error

def get_resource_path(*path_parts: str) -> str:
    """Gets the absolute path to a resource, handling PyInstaller's _MEIPASS."""
    import sys
    base_path = getattr(sys, '_MEIPASS', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(base_path, *path_parts)
