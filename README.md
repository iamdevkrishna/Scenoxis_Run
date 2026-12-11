# Scenoxis Run

A fast, AI-powered desktop overlay, command launcher, and personal assistant for **Windows** and **macOS**.

- **Windows Hotkey:** `Alt + Space`
- **macOS Hotkey:** `Option + Shift + Space` (fallback: `Control + Option + Space`)
- **Follow-up Questions:** Press `Tab` after any AI response
- **Close Overlay:** `Esc` or click outside

---

## Detailed Feature Guide & How to Use

### 1. AI Chat, Live Web Search & Personal Memory
Ask questions naturally and press **Enter**:
- Live facts and current events are automatically fetched via **Tavily Web Search** when configured.
- Relevant long-term personal memory is recalled across sessions.
- You can ask Scenoxis itself how any built-in feature works (e.g., *"how do I download YouTube videos?"* or *"how do reminders work?"*).
- Mathematical formulas (`$...$` / `$$...$$`) render with native typeset formatting, and code blocks render with syntax highlighting and a one-click **Copy** button.

### 2. Screen & Active Browser Page Analysis (Vision AI)
Make sure the window, webpage, diagram, or error you want explained is visible, then type:
- `analyze the screen`
- `explain this page`
- `what's on my screen`
- `summarize the current tab`
- `capture screen`

Scenoxis captures a compressed screenshot and sends it to the configured Vision Model (default: `qwen/qwen3.8-27b`). Press `Tab` afterwards for follow-up questions.

### 3. YouTube & Instagram Video / Audio Downloader
- Paste a YouTube or Instagram URL directly, **or** type `download this video`, `download this`, or `get audio` while watching in your browser.
- Choose from **Video + Audio (HQ Muxed)**, **Video + Audio**, **Video Only**, **Audio Only**, or **Images** and press **Enter**.
- Saved automatically to `Downloads/Scenoxis`. Falls back to bundled `imageio-ffmpeg` when system `ffmpeg` is absent.

### 4. Image Format Converter
- Type `convert png to jpg` (supports `png`, `jpg`, `jpeg`, `webp`, `bmp`, `gif`, `tiff`) and press **Enter**.
- Pick your source file and save location in the native dialogs.

### 5. Image Resizer
- Type `resize 1920x1080` or `resize image to 800x600` (also supports `*` or `by`) and press **Enter**.
- Pick an input image (`png`, `jpg`, `jpeg`, `webp`, `bmp`) and save location.

### 6. Instant App Launcher
- Type 2+ characters (up to 3 words) matching any installed app (e.g., `code`, `spotify`, `chrome`, `terminal`).
- Press **Enter** or click a match to launch immediately.

### 7. Instant Calculator & Scientific Math
- Evaluates live as you type: `24 * (100 - 45.3) / pi`, `sqrt(144) + 2**8`, `sin(pi/4)`.

### 8. Currency, Temperature & Unit Converter
- **Currency:** `100 usd to inr`, `convert 250 eur to usd` (rates cached & refreshed every 24h)
- **Temperature:** `25 c to f`, `300 kelvin to celsius`
- **Length (`m`, `km`, `cm`, `mm`, `in`, `ft`, `yd`, `mi`):** `10 km to miles`
- **Weight (`g`, `kg`, `mg`, `lb`/`lbs`, `oz`):** `5 kg to lbs`

### 9. Quick Notes
- Save: `note: buy groceries`
- View: `notes`, `view notes`, or `my notes`
- Delete: select any note in the list and press **Delete**

### 10. Timed Reminders
- Type `remind me in 10m stretch`, `remind in 30s check timer`, or `remind me in 2h call Alex` (`s`, `m`, `h`, `d`).
- Fires a native Windows toast notification or macOS notification when due.

### 11. Bookmarks / Watch Later
- Save active browser tab: `save`, `bookmark`, or `watch later` (or `save https://example.com`)
- View saved links: `bookmarks` or `saved`
- Open with **Enter** or remove with **Delete**

### 12. Local File Search
- Type `find <filename>` or `search <filename>` (requires `es.exe` Everything CLI on Windows; uses Spotlight `mdfind` on macOS).
- Press **Enter** on a result to open it.

### 13. System & Media Controls
- **Media:** `play`, `pause`, `play/pause`, `next`, `skip`, `previous`, `prev`, `back`
- **Audio & Power:** `mute`, `volume up`, `volume down`, `volume 50`, `lock`, `sleep`, `shutdown`

---

## Settings & Customization

Right-click the **Windows System Tray** icon or click the **macOS Menu Bar** icon and select **Settings** (or **Features** to open the in-app guide):
- **API Keys:** `GROQ_API_KEY` (Chat & Vision) and `TAVILY_API_KEY` (Live Web Search)
- **Appearance:** `Theme` (`System`, `Dark`, `Light`), `Window Width` (`480–960 px`), `UI Scale` (`0.80x–1.60x`), and `Blur Amount` (`0–100`)
- **AI Models (editable):** Preset or custom model strings for **Chat Model** and **Vision Model** (default `qwen/qwen3.8-27b`)

---

## Building from Source

### Windows
```bash
pip install -r requirements.txt
pip install pyinstaller
python build.py
```
Outputs to `dist/ScenoxisRun/ScenoxisRun.exe`.

### macOS
```bash
python macos/build_mac.py
```
Outputs `.app` and `.dmg` in `dist/`.
