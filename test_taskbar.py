import sys
import ctypes
from ctypes import wintypes
from ctypes import c_void_p, HRESULT, POINTER, WINFUNCTYPE

from PySide6.QtWidgets import QApplication, QWidget
from PySide6.QtCore import Qt

app = QApplication(sys.argv)

window = QWidget()
window.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.CustomizeWindowHint)
window.resize(300, 300)
window.setStyleSheet("background-color: blue;")
window.show()

# --- Hide from taskbar using ITaskbarList ---
class GUID(ctypes.Structure):
    _fields_ = [("Data1", ctypes.c_uint32),
                ("Data2", ctypes.c_uint16),
                ("Data3", ctypes.c_uint16),
                ("Data4", ctypes.c_uint8 * 8)]

def GUID_from_string(guid_str):
    guid = GUID()
    ctypes.windll.ole32.CLSIDFromString(ctypes.c_wchar_p(guid_str), ctypes.byref(guid))
    return guid

CLSID_TaskbarList = GUID_from_string("{56FDF344-FD6D-11D0-958A-006097C9A090}")
IID_ITaskbarList = GUID_from_string("{56FDF342-FD6D-11D0-958A-006097C9A090}")

class ITaskbarListVtbl(ctypes.Structure):
    _fields_ = [
        ("QueryInterface", c_void_p),
        ("AddRef", c_void_p),
        ("Release", c_void_p),
        ("HrInit", WINFUNCTYPE(HRESULT, c_void_p)),
        ("AddTab", WINFUNCTYPE(HRESULT, c_void_p, wintypes.HWND)),
        ("DeleteTab", WINFUNCTYPE(HRESULT, c_void_p, wintypes.HWND)),
        ("ActivateTab", WINFUNCTYPE(HRESULT, c_void_p, wintypes.HWND)),
        ("SetActiveAlt", WINFUNCTYPE(HRESULT, c_void_p, wintypes.HWND)),
    ]

class ITaskbarList(ctypes.Structure):
    _fields_ = [("lpVtbl", POINTER(ITaskbarListVtbl))]

ole32 = ctypes.windll.ole32
ole32.CoInitialize(None)

taskbar = POINTER(ITaskbarList)()
res = ole32.CoCreateInstance(ctypes.byref(CLSID_TaskbarList), None, 1, ctypes.byref(IID_ITaskbarList), ctypes.byref(taskbar))

if res == 0:
    taskbar.contents.lpVtbl.contents.HrInit(taskbar)
    hwnd = window.winId()
    taskbar.contents.lpVtbl.contents.DeleteTab(taskbar, int(hwnd))
    print("Deleted from taskbar!")
else:
    print("CoCreateInstance failed:", res)

sys.exit(app.exec())
