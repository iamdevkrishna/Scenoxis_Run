"""
macos/build_mac.py
Builds Scenoxis Run.app and packages dist/ScenoxisRun-macOS.dmg on macOS.
Run on macOS:
    python3 macos/build_mac.py
"""
from __future__ import annotations

import os
import plistlib
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST_DIR = ROOT / "dist"
BUILD_DIR = ROOT / "build"
APP_NAME = "Scenoxis Run"
APP_BUNDLE = DIST_DIR / f"{APP_NAME}.app"
DMG_PATH = DIST_DIR / "ScenoxisRun-macOS.dmg"


def _make_icns(png_path: Path, out_icns: Path) -> Path | None:
    """Convert assets/icon.png to a macOS .icns icon using sips + iconutil."""
    if not png_path.exists():
        return None
    iconset = BUILD_DIR / "ScenoxisRun.iconset"
    if iconset.exists():
        shutil.rmtree(iconset)
    iconset.mkdir(parents=True, exist_ok=True)

    # Valid Apple iconutil sizes ONLY (64x64 is invalid in .iconset and causes iconutil to fail!)
    sizes = [16, 32, 128, 256, 512]
    try:
        for sz in sizes:
            subprocess.run(
                ["sips", "-z", str(sz), str(sz), str(png_path), "--out", str(iconset / f"icon_{sz}x{sz}.png")],
                check=True,
                capture_output=True,
            )
            sz2 = sz * 2
            subprocess.run(
                ["sips", "-z", str(sz2), str(sz2), str(png_path), "--out", str(iconset / f"icon_{sz}x{sz}@2x.png")],
                check=True,
                capture_output=True,
            )
        subprocess.run(
            ["iconutil", "-c", "icns", str(iconset), "-o", str(out_icns)],
            check=True,
            capture_output=True,
        )
        return out_icns
    except Exception as exc:
        print(f"[build_mac] Warning: .icns generation failed ({exc}); continuing without custom .icns")
        return None


def _merge_info_plist(app_bundle: Path, overlay_plist: Path) -> None:
    target = app_bundle / "Contents" / "Info.plist"
    if not target.exists() or not overlay_plist.exists():
        return
    with target.open("rb") as f:
        data = plistlib.load(f)
    with overlay_plist.open("rb") as f:
        extra = plistlib.load(f)
    data.update(extra)
    with target.open("wb") as f:
        plistlib.dump(data, f)


def main() -> int:
    if sys.platform != "darwin":
        print(
            "ERROR: macos/build_mac.py must run on macOS (darwin).\n"
            "Windows cannot cross-compile macOS PySide6/Mach-O binaries or run hdiutil.\n"
            "Push to GitHub to build via .github/workflows/build-mac.yml, or run this script on a Mac."
        )
        return 1

    import PyInstaller.__main__

    os.chdir(ROOT)
    icns_path = _make_icns(ROOT / "assets" / "icon.png", BUILD_DIR / "icon.icns")

    args = [
        str(ROOT / "main.py"),
        f"--name={APP_NAME}",
        "--windowed",
        "--onedir",
        "--osx-bundle-identifier=com.scenoxis.run",
        f"--add-data={ROOT / 'ui' / 'styles.qss'}:ui",
        f"--add-data={ROOT / 'README.md'}:.",
        f"--add-data={ROOT / 'assets'}:assets",
        f"--add-data={ROOT / 'prompts'}:prompts",
        f"--add-data={ROOT / 'data' / 'currency_cache.json'}:data",
        "--hidden-import=agent.classifier",
        "--hidden-import=agent.graph",
        "--hidden-import=agent.memory",
        "--hidden-import=agent.tools.calculator_tool",
        "--hidden-import=agent.tools.launch_app",
        "--hidden-import=agent.tools.page_analyzer",
        "--hidden-import=agent.tools.ui_actions",
        "--hidden-import=agent.tools.web_search",
        "--hidden-import=agent.tools.yt_downloader",
        "--hidden-import=core.app_index",
        "--hidden-import=core.browser_tracker",
        "--hidden-import=core.config",
        "--hidden-import=core.converter",
        "--hidden-import=core.dwm_blur",
        "--hidden-import=core.file_search",
        "--hidden-import=core.hotkey",
        "--hidden-import=core.notes",
        "--hidden-import=core.reminders",
        "--hidden-import=core.system_controls",
        "--hidden-import=core.macos.app_index",
        "--hidden-import=core.macos.blur",
        "--hidden-import=core.macos.browser_tracker",
        "--hidden-import=core.macos.file_search",
        "--hidden-import=core.macos.hotkey",
        "--hidden-import=core.macos.system_controls",
        "--hidden-import=ui.settings_window",
        "--hidden-import=ui.features_window",
        "--hidden-import=ui.math_renderer",
        "--collect-all=chromadb",
        "--collect-all=posthog",
        "--collect-all=pygments",
        "--collect-all=imageio_ffmpeg",
        "--collect-submodules=markdown.extensions",
        "--noconfirm",
        "--clean",
    ]
    if icns_path and icns_path.exists():
        args.append(f"--icon={icns_path}")

    PyInstaller.__main__.run(args)

    if not APP_BUNDLE.exists():
        print(f"ERROR: Expected app bundle not found at {APP_BUNDLE}")
        return 1

    _merge_info_plist(APP_BUNDLE, ROOT / "macos" / "Info.plist")

    if icns_path and icns_path.exists():
        res_dir = APP_BUNDLE / "Contents" / "Resources"
        res_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(icns_path, res_dir / "icon.icns")
    else:
        raise RuntimeError("Failed to generate macOS icon.icns — aborting build so app icon is not missing")

    # Ad-hoc sign so Apple Silicon accepts the updated Info.plist
    subprocess.run(
        ["codesign", "--force", "--deep", "--sign", "-", str(APP_BUNDLE)],
        check=False,
    )

    # Create drag-and-drop DMG staging folder
    dmg_stage = BUILD_DIR / "dmg_stage"
    if dmg_stage.exists():
        shutil.rmtree(dmg_stage)
    dmg_stage.mkdir(parents=True, exist_ok=True)
    shutil.copytree(APP_BUNDLE, dmg_stage / f"{APP_NAME}.app", symlinks=True)
    os.symlink("/Applications", dmg_stage / "Applications")

    if DMG_PATH.exists():
        DMG_PATH.unlink()

    import time
    for attempt in range(3):
        try:
            subprocess.run(
                [
                    "hdiutil",
                    "create",
                    "-volname",
                    APP_NAME,
                    "-srcfolder",
                    str(dmg_stage),
                    "-ov",
                    "-format",
                    "UDZO",
                    str(DMG_PATH),
                ],
                check=True,
            )
            break
        except subprocess.CalledProcessError:
            if attempt == 2:
                raise
            time.sleep(2)

    print(f"macOS DMG built successfully: {DMG_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
