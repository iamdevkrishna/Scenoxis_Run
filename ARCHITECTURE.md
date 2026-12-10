# Scenoxis Run — Comprehensive Architecture & Technical Blueprint

## 1. Executive Summary & System Overview

**Scenoxis Run** is a high-performance, Spotlight/Raycast-inspired desktop application launcher and intelligent AI assistant engineered specifically for Microsoft Windows 10 and 11. Built entirely in Python using **PySide6 (Qt6)**, the system lives resident in the Windows System Tray and activates instantaneously across any display via a low-level Win32 global hotkey (`Alt+Space`).

The application bridges local desktop utilities (application indexing, local file search, system controls, currency conversion, image processing, media extraction) with an autonomous agentic AI brain orchestrated through **LangGraph**, **LangChain**, and **Groq** (Llama-3.3-70b & multi-modal vision models). Long-term user memories are vectorized locally using **HuggingFace MiniLM embeddings** in an encrypted **ChromaDB** store protected by application-level **Fernet AES-128-CBC** cryptography.

```
+=======================================================================================+
|                                    WINDOWS DESKTOP                                    |
|                                                                                       |
|   [ Global Hotkey: Alt+Space ] -------------> [ Win32 Msg Pump (ctypes) ]             |
|                                                          | (Qt Signal)                |
|                                                          v                            |
|       +-----------------------------------------------------------------------+       |
|       |                     SCENOXIS RUN (OverlayWindow)                      |       |
|       |  - Windows 11 DWM Acrylic / Mica Blur (dwmapi.dll & WCA Accent)       |       |
|       |  - 4-Layer QPainter Custom Frosted Glass Styling                      |       |
|       |  - Top Search Input Bar (SearchBar) + Intent Badge Pill               |       |
|       +-----------------------------------------------------------------------+       |
|                                                          |                            |
|             +--------------------------------------------+------------+               |
|             | Keystroke Event (<1ms)                                  | Enter Pressed |
|             v                                                         v               |
|   +-------------------+                                      +--------------------+   |
|   | Local Classifier  |                                      | QThread Dispatcher |   |
|   | (Pure Regex /     |                                      | (Non-blocking)     |   |
|   |  Fuzzy Matcher)   |                                      +---------+----------+   |
|   +---------+---------+                                                |              |
|             |                                                          |              |
|   +---------+--------------------+                                     v              |
|   | Live Previews:               |                           +--------------------+   |
|   | - Math (asteval)             |                           |  LangGraph Agent   |   |
|   | - App Match (rapidfuzz)      |                           |   State Machine    |   |
|   | - Currency & Units           |                           +---------+----------+   |
|   | - Notes & Bookmarks          |                                     |              |
|   | - System / Media Controls    |                  +------------------+----------+   |
|   +------------------------------+                  |                             |   |
|                                                     v                             v   |
|                                         +-----------------------+     +---------------+
|                                         | Local Vector Memory   |     | External APIs |
|                                         | - ChromaDB            |     | - Groq LLM    |
|                                         | - HF MiniLM (CPU)     |     | - Tavily Web  |
|                                         | - Fernet Encrypted    |     | - Groq Vision |
|                                         +-----------------------+     +---------------+
+=======================================================================================+
```

---

## 2. Technology Stack & Dependency Matrix

The project strictly selects libraries designed to minimize memory footprint, avoid cold-start runtime latency, and guarantee native Windows compatibility.

| Category | Technology / Library | Version | Role in Architecture |
| :--- | :--- | :--- | :--- |
| **Runtime Language** | Python | `>= 3.10, < 3.13` | Core programming language; leverages typing, async IO, and C-bindings. |
| **GUI Framework** | `PySide6` (Qt 6) | `>= 6.7` | Provides the cross-platform rendering engine, QPainter, QThread, signals/slots, and UI widgets. |
| **Windows API / Interop** | `pywin32` (`win32com`, `win32gui`) | `>= 306` | Resolves Windows `.lnk` shortcuts, extracts Shell icons, interacts with desktop objects. |
| **Windows C-Interop** | `ctypes` / `ctypes.wintypes` | Built-in | Invokes undocumented and native Windows APIs (`user32.dll`, `dwmapi.dll`, `shcore.dll`, `powrprof.dll`). |
| **UI Automation** | `uiautomation` | `>= 2.0` | UIAutomation tree walker for browser URL extraction from active foreground windows. |
| **LLM Orchestration** | `langgraph` | `>= 0.2` | Cyclical state-machine graph orchestrator controlling agent nodes, tools, and transitions. |
| **LLM Interface** | `langchain`, `langchain-core` | `>= 0.3` | Standardized message primitives (`HumanMessage`, `AIMessage`, `ToolMessage`) and `@tool` decorators. |
| **LLM Inference Provider** | `langchain-groq`, `groq` | `>= 0.2`, `>= 0.9` | Ultra-low latency inference for Llama 3.3 70B Versatile and Llama 4 Scout / Qwen 2.5 Vision models. |
| **Vector Store** | `chromadb` | `>= 0.5` | In-process SQLite-backed vector database for durable user facts and session memories. |
| **Text Embeddings** | `sentence-transformers`, `langchain-huggingface` | `>= 3.0`, `>= 0.1` | Local CPU embedding generation (`all-MiniLM-L6-v2`) ensuring zero network latency and privacy. |
| **Data Encryption** | `cryptography` | `>= 43.0` | Symmetric AES-128-CBC (Fernet) encryption for local ChromaDB document storage. |
| **Safe Math Evaluation** | `asteval` | `>= 1.0` | AST-based safe mathematical expression parser that prevents arbitrary code execution vulnerabilities. |
| **Fuzzy Search** | `rapidfuzz` | `>= 3.0` | C++-optimized Levenshtein distance calculations for sub-millisecond application searching. |
| **Web Search** | `tavily-python` | `>= 0.3` | Real-time search engine API designed specifically for autonomous LLM agent retrieval. |
| **Media Extraction** | `yt-dlp` | `>= 2024.1` | Audio/video metadata extraction and stream downloading from YouTube and Instagram. |
| **Image Processing** | `Pillow` (PIL) | `>= 10.0` | Screen capture fallback, bitmap manipulation, image format conversions, and resizing. |
| **Markdown Rendering** | `markdown` | `>= 3.7` | Converts LLM Markdown responses to rich HTML for `QTextBrowser` presentation. |
| **Configuration & Prompts** | `pyyaml`, `python-dotenv` | `>= 6.0`, `>= 1.0` | YAML-based externalized prompt templates with dynamic format strings; environment loader. |
| **Windows Manifest & Packaging** | `PyInstaller` | `>= 6.0` | Freezes Python scripts into standalone Windows executables with custom application manifests. |

---

## 3. System Architecture & Component Interactions

```
                                  +--------------------+
                                  |      main.py       |
                                  +---------+----------+
                                            |
         +----------------------------------+----------------------------------+
         |                                  |                                  |
         v                                  v                                  v
+------------------+               +------------------+               +------------------+
| Hotkey Pump      |               | AppIndex Daemon  |               | Memory Warmup    |
| (core/hotkey.py) |               | (core/app_idx.py)|               | (agent/memory.py)|
| Win32 MSG Loop   |               | WScript.Shell +  |               | HuggingFace CPU  |
| Alt+Space / Alt+Z|               | PowerShell UWP   |               | all-MiniLM-L6-v2 |
+--------+---------+               +--------+---------+               +--------+---------+
         |                                  |                                  |
         | Signal                           | In-memory List                   | Pre-loaded Model
         v                                  v                                  v
+----------------------------------------------------------------------------------------+
|                                    ui/overlay_window.py                                |
|                                                                                        |
|   [ SearchBar (Custom QLineEdit) ] <---- Keyboard Events (Text / Up / Down / Enter)    |
|                 |                                                                      |
|                 v                                                                      |
|   [ agent/classifier.py ] (Zero I/O Keystroke Classifier)                              |
|         |                                                                              |
|         +---> Fast Path (Immediate UI Render in ResultsPanel)                          |
|         |     - Calc, App Launch, System Keys, Bookmarks, Currency, Notes              |
|         |                                                                              |
|         +---> Enter / Complex Path (QThread Background Dispatch)                       |
|               - AgentWorker -> agent/graph.py (LangGraph)                              |
|               - YTListWorker / YTDownloadWorker -> yt-dlp                              |
|               - ScannerOverlay -> Groq Vision Screenshot                               |
+----------------------------------------------------------------------------------------+
```

### 3.1 Application Boot Sequence (`main.py`)
1. **Environment Setup**:
   - `dotenv.load_dotenv()` reads `.env`.
   - SSL unverified context patch is applied to accommodate corporate proxy firewalls that intercept HTTPS certificates.
   - High-DPI scaling policy is configured via `ctypes.windll.shcore.SetProcessDpiAwareness(2)` (`PROCESS_PER_MONITOR_DPI_AWARE`) and Qt's `PassThrough` policy.
2. **QApplication Lifecycle**:
   - `QApplication` instance is created with `setQuitOnLastWindowClosed(False)` to guarantee the process remains alive as a background daemon when the overlay is hidden.
3. **Pre-Compiling Visual Blur**:
   - `OverlayWindow` is instantiated.
   - Because Windows Desktop Window Manager (DWM) requires an initial composition frame to compile the Acrylic/Mica pipeline, the window is briefly shown off-screen (`window.move(-10000, -10000)`), initializing the DWM compositor without visual artifacts.
4. **Non-Blocking Background Initializers**:
   - `_build_app_index()` (Daemon thread): Scans Windows Start Menu, Desktop `.lnk` files, and UWP apps.
   - `_warm_memory_model()` (Daemon thread): Lazy-loads the HuggingFace sentence transformer into CPU memory with `HF_HUB_OFFLINE=1` to eliminate network checks.
   - `init_converter()` (Daemon thread): Loads cached foreign currency rates and checks stale intervals.
5. **Win32 Hotkey Listener Registration**:
   - Starts a dedicated background thread running a Win32 message loop registered to `Alt+Space` (with `Alt+Z` as fallback).
6. **System Tray Integration**:
   - Instantiates a `QSystemTrayIcon` equipped with context menus for **Settings**, **Features** (Markdown viewer), and **Quit**.
7. **Qt Event Loop**:
   - Application enters `app.exec()`. On shutdown, hotkeys are unregistered and index timers are cancelled.

---

## 4. UI Architecture & Windows Desktop Integration

The UI layer is engineered to replicate the native feel of Windows 11 Fluent Design and macOS Spotlight, utilizing frosted glassmorphism, hardware-accelerated composition, and zero-flicker resizing.

### 4.1 Native Windows Composition & Blur (`core/dwm_blur.py`)

Achieving seamless Acrylic blur on Windows without black-box corners or rendering bugs requires bypassing standard Qt window borders and interacting directly with `dwmapi.dll` and `user32.dll`.

#### Multi-Tiered Acrylic Engine
1. **Windows 11 Native System Backdrop (Primary)**:
   - Utilizes `DwmSetWindowAttribute` with `DWMWA_SYSTEMBACKDROP_TYPE = 38` and `DWMSBT_TRANSIENTWINDOW = 3` (Acrylic).
   - Extends the window frame into the entire client area via `DwmExtendFrameIntoClientArea(hwnd, MARGINS(-1, -1, -1, -1))`.
   - Eliminates the default Windows 11 border via `DWMWA_BORDER_COLOR = 34` with `0xFFFFFFFE` (`DWMWA_COLOR_NONE`).
   - Applies native hardware corner rounding via `DWMWA_WINDOW_CORNER_PREFERENCE = 33` with `DWMWCP_ROUND = 2`.
2. **Windows 10 SetWindowCompositionAttribute (Fallback)**:
   - Calls the undocumented `SetWindowCompositionAttribute` in `user32.dll`.
   - Passes `WCA_ACCENT_POLICY = 19` and `ACCENT_ENABLE_BLURBEHIND = 3` with a 32-bit `AABBGGRR` gradient tint.
3. **The DWM Black-Corner Solution**:
   - Historically, calling `DwmExtendFrameIntoClientArea` while painting a rounded rectangle in Qt creates black artifact corners because GDI/DWM treats translucent corners outside the clip as opaque black.
   - Scenoxis Run solves this by combining `Qt.WindowType.FramelessWindowHint` with `Qt.WidgetAttribute.WA_TranslucentBackground`, relying on Windows 11 compositor-level rounding (`DWMWCP_ROUND`), and painting across the rect without path clipping.
4. **The 1-Pixel Jiggle Bug Fix**:
   - When Windows 11 displays a hidden window, DWM frequently drops the Acrylic backdrop until the window bounds change. Scenoxis Run handles this with `_jiggle_for_dwm()`: a `QTimer.singleShot(50)` that resizes the window by +1 pixel after paint confirmation, forcing DWM to compile the blur buffer.

### 4.2 Multi-Layered Custom Paint Pipeline (`ui/overlay_window.py`)

The visual appearance of `OverlayWindow` is rendered in `paintEvent` through 4 composited layers:

```
+---------------------------------------------------------------+
| Layer 4: Hairline Cosmetic Border (Gradient Opacity: 40%->10%)|
|  +---------------------------------------------------------+  |
|  | Layer 2: Glossy Top Reflection (Gradient: 18% -> 0%)    |  |
|  |                                                         |  |
|  | Layer 1: Base Tint Fill (QColor(0, 0, 0, 110))          |  |
|  |          - Preserves DWM Acrylic Blur Depth             |  |
|  |                                                         |  |
|  | Layer 3: Subtle Bottom Inner Glow (Gradient: 0% -> 3%)  |  |
|  +---------------------------------------------------------+  |
+---------------------------------------------------------------+
```

1. **Layer 1: Base Background Tint**:
   - Dark Mode: `QColor(0, 0, 0, 110)` (Alpha 110/255).
   - Light Mode: `QColor(245, 245, 245, 140)`.
   - *Rationale*: A pure black or white fill with low opacity gives the window a defined surface without occluding the hardware blur behind it.
2. **Layer 2: Glossy Top Reflection**:
   - A vertical linear gradient (`0px` to `60px`) from `rgba(255, 255, 255, 18)` to `rgba(255, 255, 255, 0)`.
   - Simulates physical light hitting the upper beveled glass edge.
3. **Layer 3: Subtle Bottom Glow**:
   - A vertical gradient (`height - 20px` to `height`) adding slight ambient bounce lighting at the bottom frame.
4. **Layer 4: Hairline Cosmetic Border**:
   - Drawn using `QPen` with width `0.5`, set to `cosmetic=True` so it never scales unevenly across High-DPI screens.
   - Uses a linear gradient from `rgba(255, 255, 255, 40)` at the top to `rgba(255, 255, 255, 10)` at the bottom.

### 4.3 Multi-Monitor Intelligent Positioning
When `Alt+Space` is triggered:
1. `QCursor.pos()` queries the physical mouse coordinates.
2. `QGuiApplication.screens()` iterates through all connected displays to identify which monitor bounding box contains the cursor.
3. The overlay is dynamically centered horizontally on that specific display:
   $$\text{X} = \text{Screen.X} + \frac{\text{Screen.Width} - 560}{2}$$
   $$\text{Y} = \text{Screen.Y} + (\text{Screen.Height} \times 0.18)$$
4. This ensures the launcher appears at eye-level directly in front of where the user is looking.

### 4.4 Global Win32 Hotkey Thread (`core/hotkey.py`)
To intercept `Alt+Space` globally without dropping keystrokes or stalling the Qt GUI thread:
1. A Python daemon thread (`HotkeyPump`) creates a dedicated invisible Win32 message-only window (`HWND_MESSAGE`).
2. `RegisterHotKey(hwnd, HOTKEY_ID, MOD_ALT | MOD_NOREPEAT, VK_SPACE)` binds the keystroke.
3. An internal `PeekMessageW` loop processes `WM_HOTKEY` events.
4. When `WM_HOTKEY` fires, it calls `window.hotkey_callback()`, which emits `toggle_visibility`, a thread-safe **Qt Signal**.
5. Qt delivers this signal onto the GUI event loop, invoking `_on_toggle()` without race conditions.

### 4.5 Active Window URL Extraction (`core/browser_tracker.py`)
Before stealing focus when opening the launcher, Scenoxis Run inspects the foreground window to detect active web content:
1. Calls `uiautomation.GetForegroundControl()`.
2. Inspects UI automation trees for known browser address bars:
   - Chrome / Edge / Brave: `EditControl(Name="Address and search bar")`
   - Firefox: `EditControl(Name="Search with Google or enter address")`
3. Fallback: Walks the first 10 levels of the UIAutomation tree searching for any `EditControl` containing URL protocols or domains.
4. Passes this URL into `_active_tab_url`, enabling zero-click YouTube downloads and context-aware web queries.

### 4.6 UI Components Breakdown

| File / Component | Type | Responsibility & Implementation |
| :--- | :--- | :--- |
| `ui/search_bar.py` (`SearchBar`) | `QLineEdit` | Borderless input with Segoe UI Variable font; intercepts Arrow Up/Down (navigates list), Tab (focuses chat follow-up), Escape (dismisses), and Enter (executes). |
| `ui/results_panel.py` (`ResultsPanel`) | `QWidget` | Central coordinator hosting a `QStackedWidget` with 5 views: App List, Calculator, Chat Viewer, YouTube Manager, and Shimmer. |
| `ui/results_panel.py` (`ShimmerWidget`) | `QWidget` | Animated indeterminate thinking bar. Uses a `QTimer` at 60 FPS moving a `QLinearGradient` (transparent $\to$ semi-white $\to$ transparent) across the width. |
| `ui/results_panel.py` (`BorderScanOverlay`) | `QWidget` | Internal widget border animation that cycles a bright scanning beam around the panel outline. |
| `ui/scanner_overlay.py` (`ScannerOverlay`) | `QWidget` | Full-screen transparent overlay (`WA_TransparentForMouseEvents`, `WA_ShowWithoutActivating`) with a rotating `QConicalGradient` sweep animation used during screen analysis. |
| `ui/result_item.py` (`ResultItem`) | Data Class | Unified payload model containing item type (`ResultKind`), title, subtitle, icon path, raw text, pre-rendered HTML, and action callbacks. |
| `ui/settings_window.py` (`SettingsWindow`) | `QDialog` | Clean settings modal for storing Groq/Tavily API keys and switching between System, Dark, and Light themes. |
| `ui/features_window.py` (`FeaturesWindow`) | `QDialog` | Help modal rendering `README.md` into rich interactive HTML via Python-Markdown. |
| `ui/styles.qss` | QSS | High-performance stylesheet defining base translucent states, selection highlights, badge borders, and font metrics. |

---

## 5. Local Search & Native Tools Engine

Scenoxis Run prioritizes local execution speed. All tools run either synchronously on the GUI thread if $< 2\text{ms}$ or on background `QThread` workers.

```
                              +--------------------+
                              |  Keystroke Input   |
                              +---------+----------+
                                        |
                   +--------------------+--------------------+
                   |                                         |
                   v                                         v
         [ Pure Regex Match ]                      [ App Index Search ]
                   |                                         |
     +-------------+-------------+                  +--------+--------+
     |             |             |                  |                 |
     v             v             v                  v                 v
[calc.py]    [converter.py]  [system.py]     [rapidfuzz WRatio]   [Empty / Chat]
asteval      Currency &      Win32 Keys      Prefix Boost         Groq LLM
Eval         Units           Sleep/Mute      System Apps / UWP    Graph
```

### 5.1 Local Application Indexing (`core/app_index.py`)
- **Shortcut Crawling**: Recursively walks Start Menu directories (`User` and `All Users`) and Desktop directories.
- **COM Shortcut Resolution**: Initializes `pythoncom` on a background thread and uses `win32com.client.Dispatch("WScript.Shell")` to parse `.lnk` targets, working directories, and icon locations.
- **UWP App Discovery**: Executes an invisible PowerShell command:
  ```powershell
  Get-StartApps | Select-Object -Property Name, AppID | ConvertTo-Json -Compress
  ```
  Appends UWP targets via the Windows Virtual Shell Protocol: `shell:AppsFolder\<AppID>`.
- **System App Injections**: Seeds non-shortcut administrative tools (`Taskmgr.exe`, `notepad.exe`, `regedit.exe`, `devmgmt.msc`, `calc.exe`).
- **Rapidfuzz Scoring Algorithm**:
  1. Computes base similarity using `rapidfuzz.fuzz.WRatio` (or `QRatio` for multi-word queries).
  2. **Prefix Boost**: If app name begins exactly with the query, score receives $+40$ points.
  3. **Word Match Boost**: If query exists as a standalone token inside the name, score receives $+20$ points.
  4. **Acronym Matching**: Multi-word apps (e.g. "Visual Studio Code") generate acronym tokens ("vsc", "vscode"). If the query matches the acronym, score is elevated to $\ge 85$.
- **Process Launching (`launch_app_direct`)**:
  - Executables run detached via:
    `subprocess.Popen([path], creationflags=DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP)`
  - Shell items and control panel applets run via `os.startfile(path)`.

### 5.2 Safe Mathematical Evaluator (`core/calculator.py`)
- Eliminates the severe security risk of Python's built-in `eval()`.
- Utilizes `asteval.Interpreter`, an AST-based evaluator with a restricted symbol table containing math constants ($\pi, e$) and safe functions ($\sin, \cos, \sqrt{}$, etc.).
- Regex gatekeeper `_ARITH_PATTERN` rejects any query containing alphabetic characters before invoking the AST parser.

### 5.3 Currency & Unit Converter (`core/converter.py`)
- **Real-Time Exchange Rates**: Periodically fetches live exchange rates from `https://open.er-api.com/v6/latest/USD` and caches them locally in `data/currency_cache.json` with a 24-hour expiration check.
- **Cross-Currency Formula**: Converts any source currency to USD, then from USD to target currency:
  $$\text{Target} = \text{Amount} \times \left(\frac{\text{Rate}_{\text{target}}}{\text{Rate}_{\text{source}}}\right)$$
- **Physical Unit Converter**: Built-in dimensional conversion tables for Length (meters, kilometers, miles, feet, inches), Weight (grams, kilograms, pounds, ounces), and Temperature (Celsius, Fahrenheit, Kelvin).

### 5.4 Image Utilities Engine
- **Image Converter (`_start_image_convert`)**:
  - Triggers native Windows `QFileDialog` prompts.
  - Converts between `PNG`, `JPG`, `JPEG`, `WEBP`, and `BMP` using Pillow. Handles RGB conversions when saving RGBA buffers to JPEG.
- **Image Resizer (`_start_image_resize`)**:
  - Parses dimensions (e.g. "1920x1080", "500x500").
  - Employs Pillow's high-quality `LANCZOS` downsampling filter for crisp output.

### 5.5 Fast File Search (`core/file_search.py`)
- Interfaces with the Voidtools Everything search engine command-line interface (`es.exe`).
- Executes sub-10ms system-wide NTFS file searches and streams results back to the launcher UI.

### 5.6 Native System Controls (`core/system_controls.py`)
- Intercepts keywords ("sleep", "lock", "shutdown", "mute", "volume 50", "play", "next").
- Triggers Win32 hardware keys:
  - `keybd_event` with virtual key codes: `VK_MEDIA_PLAY_PAUSE (0xB3)`, `VK_VOLUME_MUTE (0xAD)`, `VK_VOLUME_UP (0xAF)`.
  - Workstation locking via `ctypes.windll.user32.LockWorkStation()`.
  - Sleep via `rundll32.exe powrprof.dll,SetSuspendState 0,1,0`.

### 5.7 Reminders & Notes (`core/reminders.py` & `core/notes.py`)
- **Persistent Notes**: Stored in JSON format in the user's `APPDATA/ScenoxisRun/data/notes.json` directory, complete with UUIDs and Unix timestamps. Supports inline deletion from the results list using the `Delete` key.
- **Windows Toast Notifications**: Reminders parse natural delays ("in 5m", "in 1h") and spawn background timers. When elapsed, a PowerShell script generates native Windows 10/11 WinRT XML toast notifications through `[Windows.UI.Notifications.ToastNotificationManager]`.

### 5.8 Media Downloader (`agent/tools/yt_downloader.py`)
- Built on `yt-dlp`.
- Extracts format streams (Video $1080\text{p}$, $720\text{p}$, Best Audio MP3/M4A).
- Intercepts download hooks to pipe byte progress into the `QProgressBar` in `ResultsPanel`.
- **NLE Codec Re-encoding**: Videos using modern web codecs (`VP9`, `AV1`) often fail to open in video editors like Premiere Pro and DaVinci Resolve. The tool invokes `ffmpeg` to automatically transcode streams to `H.264` (`yuv420p`) + `AAC` audio.

---

## 6. AI Agent & LLM Architecture

```
                                  +---------------------+
                                  |    Query Input      |
                                  +----------+----------+
                                             |
                                             v
                                  +---------------------+
                                  |   classify_intent   |
                                  +----------+----------+
                                             |
         +-----------------+-----------------+-----------------+-----------------+
         |                 |                 |                 |                 |
         v                 v                 v                 v                 v
   "app_launch"         "calc"        "page_analyze"     "yt_download"        "chat"
         |                 |                 |                 |                 |
         v                 v                 v                 v                 v
  node_launch_app   node_calculate   node_page_analyze node_yt_download  node_retrieve_memory
         |                 |                 |                 |                 |
         |                 |                 |                 |                 v
         |                 |                 |                 |           node_groq_chat
         |                 |                 |                 |                 |
         |                 |                 |                 |        [Tool Call? Yes]
         |                 |                 |                 |                 |
         |                 |                 |                 |                 v
         |                 |                 |                 |            web_search
         |                 |                 |                 |                 |
         |                 |                 |                 |                 v
         |                 |                 |                 |          (Loop back to chat)
         |                 |                 |                 |                 |
         |                 |                 |                 |        [Tool Call? No]
         |                 |                 |                 |                 |
         |                 |                 |                 |                 v
         |                 |                 |                 |      node_maybe_write_memory
         |                 |                 |                 |                 |
         +-----------------+-----------------+-----------------+-----------------+
                                             |
                                             v
                                          [ END ]
```

### 6.1 LangGraph State Machine (`agent/graph.py`)

The conversational AI core is formulated as a directed cyclical graph using **LangGraph**. The state container is typed via `AgentState` (`agent/state.py`):

```python
class AgentState(TypedDict, total=False):
    query: str
    intent: str
    memory_context: list[str]
    active_tab_url: Optional[str]
    image_bytes: Optional[bytes]
    result: str
    tool_output: Optional[dict]
    messages: list[Any]
    search_results: list[dict]
    is_thinking: bool
    error: Optional[str]
```

#### Graph Nodes & Execution Pipeline
1. **`classify_intent`**: Maps the query into execution buckets (`app_launch`, `calc`, `page_analyze`, `yt_download`, `chat`).
2. **`retrieve_memory`**: Queries the encrypted ChromaDB store for top-5 personal user facts and top-3 session facts matching the current query embedding.
3. **`groq_chat`**:
   - Injects personal memories and current system timestamp into `chat_system.yaml`.
   - Sends the message sequence to Groq's high-speed inference engine (`ChatGroq`).
   - If the model issues a tool call (e.g. `web_search`), the tool is executed immediately, results are appended as a `ToolMessage`, and the graph loops back to Groq for synthesis.
4. **`maybe_write_memory`**: Inspects completed conversation exchanges. If a new durable user fact is identified, it is vectorized and committed to disk.

### 6.2 Dual Vector Store & Fernet Encryption (`agent/memory.py`)

Personal AI context must remain private and secure on disk. Scenoxis Run implements an application-layer cryptography wrapper around ChromaDB:

```
[ User Text: "I live in Seattle" ] 
         |
         +---> 1. HuggingFace all-MiniLM-L6-v2 (CPU) ---> Vector Embedding [384 floats]
         |                                                               |
         +---> 2. Fernet AES-128-CBC (.memory_key)   ---> Ciphertext     |
                                                               |         |
                                                               v         v
                                                     [ ChromaDB Collection ]
```

1. **Dual Collections**:
   - `personal_memory`: Permanent facts about the user (identity, preferences, family, profession, tech stack).
   - `session_context`: Ephemeral context (screen summaries, temporary document reviews).
2. **Local CPU Embeddings**:
   - Uses `sentence-transformers/all-MiniLM-L6-v2` generating 384-dimensional cosine normalized vectors.
   - Runs locally on CPU via PyTorch / ONNX without hitting external APIs, preventing data leakage.
3. **Fernet Encryption at Rest**:
   - A 256-bit key is generated once and saved to `APPDATA/ScenoxisRun/data/.memory_key` with strict Windows user read/write file permissions (`stat.S_IRUSR | stat.S_IWUSR`).
   - All text stored inside ChromaDB is encrypted before indexing. Raw strings never appear in the Chroma SQLite or Parquet files.
4. **Hybrid Memory Write-Decision Engine**:
   - To avoid bloating the vector database with trivia, Scenoxis Run uses a 2-stage filter:
     - **Stage 1 (Regex Heuristic)**: Queries matching patterns like `"my name is"`, `"I work at"`, `"I prefer"` pass immediately.
     - **Stage 2 (LLM Validation)**: Ambiguous statements are checked against Groq with a temperature of $0.0$ (`memory_write_decision.yaml`), requiring a single-word `YES` or `NO` confirmation.

### 6.3 Multi-Modal Screen Analysis (`agent/tools/page_analyzer.py`)
When the user asks "What's on my screen?" or "Explain this error":
1. The overlay instantly hides itself (`self.hide()`) to reveal the user's workspace.
2. A 100ms pause allows the Windows DWM compositor to refresh the background window.
3. **Capture Pipeline**:
   - Primary: Uses Win32 GDI `PrintWindow` to capture the foreground window DC into a DIB bitmap.
   - Fallback: Uses Pillow `ImageGrab.grab()` to capture the full primary monitor.
4. An interactive `ScannerOverlay` activates, displaying a rotating radar-scan animation across the screen while inference runs.
5. The screenshot bytes are base64-encoded and transmitted to Groq's multi-modal vision model (`meta-llama/llama-4-scout-17b-16e-instruct` / `qwen/qwen3.6-27b`).
6. The overlay reappears and renders the structured visual analysis.

---

## 7. Threading, Concurrency & Memory Safety

Python's Global Interpreter Lock (GIL) and PySide6's C++ bindings present specific stability challenges in long-running desktop overlays.

```
+-------------------------------------------------------------------------------+
|                                  MAIN THREAD                                  |
|   - QApplication Event Loop                                                   |
|   - QPainter Rendering / Widget Geometry                                     |
|   - SearchBar Keystroke Handling (<1ms)                                       |
+-------------------------------------------------------------------------------+
       ^                          ^                          ^
       | Qt Signals               | Qt Signals               | Qt Signals
       v                          v                          v
+---------------+          +---------------+          +---------------+
| Hotkey Thread |          | AppIndex Scan |          | AgentWorker   |
| (ctypes Win32 |          | (Daemon)      |          | (QThread)     |
|  PeekMessage) |          | CoInitialize  |          | Groq API /    |
+---------------+          +---------------+          | LangGraph     |
+---------------+          +---------------+          +---------------+
| Memory Warmup |          | YTDownload    |
| (Daemon)      |          | (QThread)     |
| HuggingFace   |          | yt-dlp Hook   |
+---------------+          +---------------+
```

### 7.1 Garbage Collection Protection for Asynchronous Workers
In PySide6, if a `QThread` or `QObject` is created inside a method without a persistent Python reference, Python's garbage collector destroys the wrapper while the underlying C++ Qt thread is still running, triggering fatal runtime access violations (`EXCEPTION_ACCESS_VIOLATION`).

Scenoxis Run prevents this by maintaining internal tracking sets on `OverlayWindow`:
```python
self._active_workers.append(worker)
self._active_threads.append(thread)
# Released only when worker.finished or worker.error signal fires
```

### 7.2 COM Multi-Threading Apartment Handling
Windows COM APIs (like `WScript.Shell` used in `.lnk` parsing) must be initialized on the specific thread using them. `AppIndex._scan()` explicitly wraps iterations with:
```python
import pythoncom
pythoncom.CoInitialize()
try:
    # COM calls...
finally:
    pythoncom.CoUninitialize()
```

---

## 8. Directory Structure & File Map

```
Scenoxis Run/
├── assets/
│   ├── icon.ico                     # Windows executable icon (multi-resolution)
│   └── icon.png                     # System tray and taskbar icon
├── agent/                           # LangGraph AI Core
│   ├── __init__.py
│   ├── classifier.py                # Pure regex keystroke intent router
│   ├── graph.py                     # LangGraph StateGraph orchestration & nodes
│   ├── memory.py                    # ChromaDB + HuggingFace + Fernet vector store
│   ├── state.py                     # AgentState TypedDict schema
│   └── tools/                       # LangChain agent tools
│       ├── __init__.py
│       ├── calculator_tool.py       # LangChain tool wrapper for calculator
│       ├── launch_app.py            # LangChain tool wrapper for app launching
│       ├── page_analyzer.py         # Win32 screen capture & Groq vision API
│       ├── ui_actions.py            # Bridges LLM actions to native Qt dialogs
│       ├── web_search.py            # Tavily web search integration
│       └── yt_downloader.py         # yt-dlp extraction & ffmpeg re-encoder
├── core/                            # Native Desktop Utilities
│   ├── __init__.py
│   ├── app_index.py                 # Windows Start Menu & UWP app indexer
│   ├── bookmarks.py                 # Persistent bookmark storage
│   ├── browser_tracker.py           # UIAutomation active browser URL tracker
│   ├── calculator.py                # Safe asteval math parser
│   ├── config.py                    # AppData settings & theme manager
│   ├── converter.py                 # Currency & physical unit converter
│   ├── dwm_blur.py                  # Win32 ctypes DWM Acrylic & corner rounding
│   ├── file_search.py               # Everything (es.exe) command line search
│   ├── hotkey.py                    # Win32 RegisterHotKey message pump
│   ├── notes.py                     # Instant JSON note persistence
│   ├── reminders.py                 # Windows WinRT toast notification daemon
│   └── system_controls.py           # Virtual key events & system power commands
├── data/                            # Persistent Local Storage
│   ├── .gitkeep
│   ├── .memory_key                  # Auto-generated AES-128 Fernet key
│   ├── currency_cache.json          # Cached Open Exchange Rates
│   └── notes.json                   # Saved user notes
├── prompts/                         # Externalized YAML Prompt Templates
│   ├── chat_system.yaml             # Main Scenoxis system prompt & memory injection
│   ├── memory_write_decision.yaml   # Few-shot prompt for fact extraction
│   └── vision_analysis.yaml         # System instructions for vision analysis
├── ui/                              # PySide6 Presentation Layer
│   ├── __init__.py
│   ├── features_window.py           # Markdown feature guide dialog
│   ├── overlay_window.py            # Main Spotlight overlay window (1500+ lines)
│   ├── result_item.py               # ResultItem dataclass & ResultKind enum
│   ├── results_panel.py             # Custom results list, chat view, shimmer
│   ├── scanner_overlay.py           # Full-screen radar scan animation
│   ├── search_bar.py                # Custom QLineEdit with key navigation hooks
│   ├── settings_window.py           # API keys and appearance dialog
│   └── styles.qss                   # Fluent frosted-glass stylesheet
├── app.manifest                     # Win32 executable manifest
├── build.py                         # PyInstaller freeze and bundle automation script
├── main.py                          # Application entry point & service bootstrap
├── requirements.txt                 # Pinned Python package dependencies
└── README.md                        # User-facing documentation
```

---

## 9. Build, Packaging & Distribution (`build.py`)

Scenoxis Run is compiled into a standalone Windows binary via `PyInstaller`:

### 9.1 Build Configuration
- **Windowed Execution**: `--windowed` suppresses standard console windows.
- **Embedded Manifest (`app.manifest`)**: Configures `asInvoker` execution rights. Deliberately omits modern OS GUIDs to force compatibility with legacy Windows Composition APIs.
- **Data Bundling**:
  - `ui/styles.qss` $\to$ `ui`
  - `README.md` $\to$ `.`
  - `assets/` $\to$ `assets`
  - `uiautomation/bin` $\to$ `uiautomation/bin` (Packs native UIAutomation C-helpers).
- **Hidden Imports**: Forces dynamic modules (`chromadb`, `posthog`, `agent.graph`, `core.dwm_blur`, etc.) into the frozen binary.

### 9.2 Build Command
```bash
python build.py
```
Output executable is generated in:
`dist/ScenoxisRun/ScenoxisRun.exe`

---

## 10. Summary & Future Extensibility Guidelines

When adding new features to Scenoxis Run, adhere to the following architecture principles:
1. **Keystroke Performance**: Code path inside `agent/classifier.py` and `_on_text_changed` must execute in under $2\text{ms}$. Never perform disk I/O, network requests, or heavy imports during keystroke evaluation.
2. **PySide6 Thread Isolation**: Never call Qt GUI methods from a background thread or Win32 pump. Always emit a Qt `Signal` connected to a slot on `OverlayWindow`.
3. **Groq Tool Calling Sequence**: When adding tools to `_CHAT_TOOLS` in `agent/graph.py`, ensure that tool errors return valid string representations rather than raising exceptions, as Groq API requires strict alternating `AIMessage(tool_calls)` $\to$ `ToolMessage(result)` ordering.
4. **Window Transparency**: Never invoke `DwmExtendFrameIntoClientArea` without testing on both Windows 10 and Windows 11. Acrylic composition relies strictly on `WA_TranslucentBackground` and `DWMWA_WINDOW_CORNER_PREFERENCE`.
