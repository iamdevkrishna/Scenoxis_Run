import urllib.request
import json
import os
import time
import threading
import logging

log = logging.getLogger(__name__)

CACHE_FILE = "data/currency_cache.json"
CACHE_EXPIRY = 86400  # 24 hours

_rates = {}

def _get_cache_file() -> str:
    import sys
    if getattr(sys, "frozen", False) or sys.platform == "darwin":
        from core.config import get_config_dir
        cache_dir = os.path.join(get_config_dir(), "data")
        os.makedirs(cache_dir, exist_ok=True)
        user_cache = os.path.join(cache_dir, "currency_cache.json")
        if not os.path.exists(user_cache):
            from core.config import get_resource_path
            bundled = get_resource_path("data", "currency_cache.json")
            if os.path.exists(bundled):
                try:
                    import shutil
                    shutil.copy2(bundled, user_cache)
                except Exception:
                    pass
        return user_cache
    if not os.path.exists("data"):
        os.makedirs("data", exist_ok=True)
    return CACHE_FILE


def init_converter():
    """Initializes the converter by loading cached rates and starting a background update if needed."""
    cache_path = _get_cache_file()
    _load_cache(cache_path)
    if _is_cache_stale(cache_path):
        threading.Thread(target=_update_rates, args=(cache_path,), daemon=True).start()

def _load_cache(cache_path: str | None = None):
    global _rates
    path = cache_path or _get_cache_file()
    if os.path.exists(path):
        try:
            with open(path, "r") as f:
                data = json.load(f)
                _rates = data.get("rates", {})
        except Exception as e:
            log.error(f"Failed to load currency cache: {e}")

def _is_cache_stale(cache_path: str | None = None) -> bool:
    path = cache_path or _get_cache_file()
    if not os.path.exists(path):
        return True
    return (time.time() - os.path.getmtime(path)) > CACHE_EXPIRY

def _update_rates(cache_path: str | None = None):
    global _rates
    path = cache_path or _get_cache_file()
    try:
        url = "https://open.er-api.com/v6/latest/USD"
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=5) as response:
            data = json.loads(response.read().decode('utf-8'))
            if "rates" in data:
                _rates = data["rates"]
                with open(path, "w") as f:
                    json.dump(data, f)
                log.info("Currency rates updated successfully.")
    except Exception as e:
        log.error(f"Failed to update currency rates: {e}")

# Simple unit conversions (base to standard, standard to target)
# Length: base is meters
# Weight: base is grams
# Temperature: specially handled
_UNITS = {
    "length": {
        "m": 1.0, "meter": 1.0, "meters": 1.0,
        "km": 1000.0, "kilometer": 1000.0, "kilometers": 1000.0,
        "cm": 0.01, "centimeter": 0.01, "centimeters": 0.01,
        "mm": 0.001, "millimeter": 0.001, "millimeters": 0.001,
        "in": 0.0254, "inch": 0.0254, "inches": 0.0254,
        "ft": 0.3048, "foot": 0.3048, "feet": 0.3048,
        "yd": 0.9144, "yard": 0.9144, "yards": 0.9144,
        "mi": 1609.34, "mile": 1609.34, "miles": 1609.34,
    },
    "weight": {
        "g": 1.0, "gram": 1.0, "grams": 1.0,
        "kg": 1000.0, "kilogram": 1000.0, "kilograms": 1000.0,
        "mg": 0.001, "milligram": 0.001, "milligrams": 0.001,
        "lb": 453.592, "lbs": 453.592, "pound": 453.592, "pounds": 453.592,
        "oz": 28.3495, "ounce": 28.3495, "ounces": 28.3495,
    }
}

_CURRENCY_MAP = {
    "us dollar": "USD", "us dollars": "USD", "american dollar": "USD", "american dollars": "USD",
    "canadian dollar": "CAD", "canadian dollars": "CAD", "canadian": "CAD",
    "indian rupee": "INR", "indian rupees": "INR", "rupee": "INR", "rupees": "INR",
    "euro": "EUR", "euros": "EUR",
    "british pound": "GBP", "british pounds": "GBP", "pound": "GBP", "pounds": "GBP", "sterling": "GBP",
    "australian dollar": "AUD", "australian dollars": "AUD", "australian": "AUD",
    "japanese yen": "JPY", "yen": "JPY",
    "chinese yuan": "CNY", "yuan": "CNY", "renminbi": "CNY",
    "swiss franc": "CHF", "franc": "CHF", "francs": "CHF",
    "new zealand dollar": "NZD", "new zealand dollars": "NZD",
    "singapore dollar": "SGD", "singapore dollars": "SGD"
}

def convert(amount: float, source: str, target: str) -> str:
    source = source.lower().strip()
    target = target.lower().strip()
    
    # Check currency first
    source_cur = _CURRENCY_MAP.get(source, source).upper()
    target_cur = _CURRENCY_MAP.get(target, target).upper()
    
    if source_cur in _rates and target_cur in _rates:
        # Convert to USD first, then to target
        usd_amount = amount / _rates[source_cur]
        target_amount = usd_amount * _rates[target_cur]
        return f"{target_amount:,.2f} {target_cur}"
        
    # Check Temperature
    if source in ["c", "celsius", "f", "fahrenheit", "k", "kelvin"] and target in ["c", "celsius", "f", "fahrenheit", "k", "kelvin"]:
        # Convert to celsius first
        c = amount
        if source in ["f", "fahrenheit"]:
            c = (amount - 32) * 5/9
        elif source in ["k", "kelvin"]:
            c = amount - 273.15
            
        # Convert celsius to target
        if target in ["f", "fahrenheit"]:
            res = (c * 9/5) + 32
            return f"{res:,.2f} °F"
        elif target in ["k", "kelvin"]:
            res = c + 273.15
            return f"{res:,.2f} K"
        else:
            return f"{c:,.2f} °C"
            
    # Check simple units
    for category, units in _UNITS.items():
        if source in units and target in units:
            base_amount = amount * units[source]
            target_amount = base_amount / units[target]
            return f"{target_amount:,.4g} {target}"
            
    return ""

_PIL_FORMAT_MAP = {
    "jpg": "JPEG",
    "jpeg": "JPEG",
    "png": "PNG",
    "webp": "WEBP",
    "bmp": "BMP",
    "gif": "GIF",
    "tif": "TIFF",
    "tiff": "TIFF",
}


def convert_image(src_path: str, tgt_path: str, target_format: str) -> tuple[bool, str]:
    try:
        from PIL import Image
        fmt_key = target_format.strip().lower().lstrip(".")
        pil_fmt = _PIL_FORMAT_MAP.get(fmt_key, fmt_key.upper())
        img = Image.open(src_path)
        if pil_fmt in ("JPEG", "BMP") and img.mode not in ("RGB", "L"):
            img = img.convert("RGB")
        img.save(tgt_path, format=pil_fmt)
        return True, tgt_path
    except Exception as e:
        log.error(f"Image conversion failed: {e}")
        return False, ""


def resize_image(src_path: str, tgt_path: str, width: int, height: int) -> tuple[bool, str]:
    try:
        from PIL import Image
        img = Image.open(src_path)
        ext = os.path.splitext(tgt_path)[1].lower().lstrip(".")
        pil_fmt = _PIL_FORMAT_MAP.get(ext)
        if pil_fmt in ("JPEG", "BMP") and img.mode not in ("RGB", "L"):
            img = img.convert("RGB")
        img = img.resize((width, height), Image.Resampling.LANCZOS)
        if pil_fmt:
            img.save(tgt_path, format=pil_fmt)
        else:
            img.save(tgt_path)
        return True, tgt_path
    except Exception as e:
        log.error(f"Image resize failed: {e}")
        return False, ""
