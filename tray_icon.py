"""
Lightweight Windows system tray icon using ctypes + Shell_NotifyIconW.
No external dependencies required (works cleanly in source and PyInstaller exe).
"""
import atexit
import ctypes
from ctypes import wintypes
import os
import sys
import threading

WM_NULL = 0x0000
WM_DESTROY = 0x0002
WM_CLOSE = 0x0010
WM_QUIT = 0x0012
WM_APP = 0x8000
WM_TRAYICON = WM_APP + 20

WM_LBUTTONUP = 0x0202
WM_LBUTTONDBLCLK = 0x0203
WM_RBUTTONUP = 0x0205

NIM_ADD = 0x00000000
NIM_MODIFY = 0x00000001
NIM_DELETE = 0x00000002

NIF_MESSAGE = 0x00000001
NIF_ICON = 0x00000002
NIF_TIP = 0x00000004
NIF_INFO = 0x00000010

NIIF_INFO = 0x00000001

IMAGE_ICON = 1
LR_LOADFROMFILE = 0x00000010
LR_DEFAULTSIZE = 0x00000040
IDI_APPLICATION = 32512

MF_STRING = 0x00000000
MF_SEPARATOR = 0x00000800
TPM_RIGHTBUTTON = 0x0002
TPM_NONOTIFY = 0x0080
TPM_RETURNCMD = 0x0100

CMD_RESTORE = 1001
CMD_TOGGLE = 1002
CMD_EXIT = 1003

LRESULT = ctypes.c_ssize_t
WPARAM = ctypes.c_size_t
LPARAM = ctypes.c_ssize_t


def is_supported():
    return sys.platform == "win32"


def truncate_tip(text, limit=127):
    s = str(text or "").replace("\r", " ").replace("\n", " ").strip()
    if len(s) <= limit:
        return s
    return s[: max(0, limit - 3)].rstrip() + "..."


def build_menu_items(is_running):
    """Returns ordered tray menu entries: (cmd_id_or_None, label)."""
    toggle_label = "Stop Bridge" if is_running else "Start Bridge"
    return [
        (CMD_RESTORE, "Open Window"),
        (None, None),
        (CMD_TOGGLE, toggle_label),
        (None, None),
        (CMD_EXIT, "Exit"),
    ]


if is_supported():
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    shell32 = ctypes.WinDLL("shell32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, WPARAM, LPARAM)

    class GUID(ctypes.Structure):
        _fields_ = [
            ("Data1", wintypes.DWORD),
            ("Data2", wintypes.WORD),
            ("Data3", wintypes.WORD),
            ("Data4", ctypes.c_ubyte * 8),
        ]

    class WNDCLASSW(ctypes.Structure):
        _fields_ = [
            ("style", wintypes.UINT),
            ("lpfnWndProc", WNDPROC),
            ("cbClsExtra", ctypes.c_int),
            ("cbWndExtra", ctypes.c_int),
            ("hInstance", wintypes.HINSTANCE),
            ("hIcon", wintypes.HICON),
            ("hCursor", wintypes.HANDLE),
            ("hbrBackground", wintypes.HBRUSH),
            ("lpszMenuName", wintypes.LPCWSTR),
            ("lpszClassName", wintypes.LPCWSTR),
        ]

    class NOTIFYICONDATAW(ctypes.Structure):
        _fields_ = [
            ("cbSize", wintypes.DWORD),
            ("hWnd", wintypes.HWND),
            ("uID", wintypes.UINT),
            ("uFlags", wintypes.UINT),
            ("uCallbackMessage", wintypes.UINT),
            ("hIcon", wintypes.HICON),
            ("szTip", wintypes.WCHAR * 128),
            ("dwState", wintypes.DWORD),
            ("dwStateMask", wintypes.DWORD),
            ("szInfo", wintypes.WCHAR * 256),
            ("uTimeoutOrVersion", wintypes.UINT),
            ("szInfoTitle", wintypes.WCHAR * 64),
            ("dwInfoFlags", wintypes.DWORD),
            ("guidItem", GUID),
            ("hBalloonIcon", wintypes.HICON),
        ]

    class POINT(ctypes.Structure):
        _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]

    kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
    kernel32.GetModuleHandleW.restype = wintypes.HMODULE

    user32.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASSW)]
    user32.RegisterClassW.restype = wintypes.ATOM

    user32.CreateWindowExW.argtypes = [
        wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID,
    ]
    user32.CreateWindowExW.restype = wintypes.HWND

    user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, WPARAM, LPARAM]
    user32.DefWindowProcW.restype = LRESULT

    user32.DestroyWindow.argtypes = [wintypes.HWND]
    user32.DestroyWindow.restype = wintypes.BOOL

    user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, WPARAM, LPARAM]
    user32.PostMessageW.restype = wintypes.BOOL

    user32.PostQuitMessage.argtypes = [ctypes.c_int]
    user32.PostQuitMessage.restype = None

    user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
    user32.GetMessageW.restype = wintypes.BOOL

    user32.TranslateMessage.argtypes = [ctypes.POINTER(wintypes.MSG)]
    user32.TranslateMessage.restype = wintypes.BOOL

    user32.DispatchMessageW.argtypes = [ctypes.POINTER(wintypes.MSG)]
    user32.DispatchMessageW.restype = LRESULT

    user32.RegisterWindowMessageW.argtypes = [wintypes.LPCWSTR]
    user32.RegisterWindowMessageW.restype = wintypes.UINT

    user32.LoadImageW.argtypes = [
        wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT,
        ctypes.c_int, ctypes.c_int, wintypes.UINT,
    ]
    user32.LoadImageW.restype = wintypes.HANDLE

    user32.LoadIconW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR]
    user32.LoadIconW.restype = wintypes.HICON

    user32.DestroyIcon.argtypes = [wintypes.HICON]
    user32.DestroyIcon.restype = wintypes.BOOL

    user32.CreatePopupMenu.argtypes = []
    user32.CreatePopupMenu.restype = wintypes.HMENU

    user32.AppendMenuW.argtypes = [wintypes.HMENU, wintypes.UINT, WPARAM, wintypes.LPCWSTR]
    user32.AppendMenuW.restype = wintypes.BOOL

    user32.SetMenuDefaultItem.argtypes = [wintypes.HMENU, wintypes.UINT, wintypes.UINT]
    user32.SetMenuDefaultItem.restype = wintypes.BOOL

    user32.DestroyMenu.argtypes = [wintypes.HMENU]
    user32.DestroyMenu.restype = wintypes.BOOL

    user32.GetCursorPos.argtypes = [ctypes.POINTER(POINT)]
    user32.GetCursorPos.restype = wintypes.BOOL

    user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    user32.SetForegroundWindow.restype = wintypes.BOOL

    user32.TrackPopupMenu.argtypes = [
        wintypes.HMENU, wintypes.UINT, ctypes.c_int, ctypes.c_int,
        ctypes.c_int, wintypes.HWND, ctypes.c_void_p,
    ]
    user32.TrackPopupMenu.restype = ctypes.c_int

    shell32.Shell_NotifyIconW.argtypes = [wintypes.DWORD, ctypes.POINTER(NOTIFYICONDATAW)]
    shell32.Shell_NotifyIconW.restype = wintypes.BOOL


class TrayIcon:
    """Runs a native Windows notification-area icon on a background thread."""

    def __init__(self, icon_path, tooltip="NSO GameCube Controller Bridge",
                 on_restore=None, on_toggle_bridge=None, on_exit=None):
        self.icon_path = icon_path
        self._tooltip = truncate_tip(tooltip)
        self._is_running = False
        self._on_restore = on_restore
        self._on_toggle_bridge = on_toggle_bridge
        self._on_exit = on_exit

        self._lock = threading.Lock()
        self._ready = threading.Event()
        self._thread = None
        self._hwnd = None
        self._hicon = None
        self._owns_icon = False
        self._added = False
        self._stopped = False
        self._taskbar_created_msg = 0
        self._wndproc_ref = None
        self._class_name = f"NSOGCBridgeTray_{os.getpid()}_{id(self)}"

    def start(self):
        if not is_supported():
            return False
        if self._thread is not None and self._thread.is_alive():
            return self._added
        self._stopped = False
        self._ready.clear()
        self._thread = threading.Thread(target=self._run_loop, name="nso-gc-tray", daemon=True)
        self._thread.start()
        self._ready.wait(timeout=2.0)
        atexit.register(self.stop)
        return self._added

    def stop(self):
        if not is_supported():
            return
        with self._lock:
            if self._stopped:
                return
            self._stopped = True
            hwnd = self._hwnd
        if hwnd:
            try:
                user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
            except Exception:
                pass
        if self._thread is not None and self._thread.is_alive() and threading.current_thread() is not self._thread:
            self._thread.join(timeout=1.5)

    def set_running(self, is_running):
        with self._lock:
            self._is_running = bool(is_running)

    def set_tooltip(self, text):
        tip = truncate_tip(text)
        with self._lock:
            self._tooltip = tip
            hwnd = self._hwnd
            hicon = self._hicon
            added = self._added
        if is_supported() and hwnd and added:
            nid = self._make_nid(hwnd, hicon, NIF_TIP)
            nid.szTip = tip
            try:
                shell32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(nid))
            except Exception:
                pass

    def show_balloon(self, title, message):
        with self._lock:
            hwnd = self._hwnd
            hicon = self._hicon
            added = self._added
        if not (is_supported() and hwnd and added):
            return
        nid = self._make_nid(hwnd, hicon, NIF_INFO)
        nid.szInfoTitle = truncate_tip(title, 63)
        nid.szInfo = truncate_tip(message, 255)
        nid.dwInfoFlags = NIIF_INFO
        try:
            shell32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(nid))
        except Exception:
            pass

    def _make_nid(self, hwnd, hicon, flags):
        nid = NOTIFYICONDATAW()
        nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        nid.hWnd = hwnd
        nid.uID = 1
        nid.uFlags = flags
        nid.uCallbackMessage = WM_TRAYICON
        nid.hIcon = hicon
        return nid

    def _add_icon(self, hwnd, hicon):
        nid = self._make_nid(hwnd, hicon, NIF_MESSAGE | NIF_ICON | NIF_TIP)
        with self._lock:
            nid.szTip = self._tooltip
        ok = bool(shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(nid)))
        with self._lock:
            self._added = ok
        return ok

    def _remove_icon(self, hwnd):
        with self._lock:
            if not self._added:
                return
            self._added = False
        nid = self._make_nid(hwnd, None, 0)
        try:
            shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(nid))
        except Exception:
            pass

    def _load_icon(self):
        if self.icon_path and os.path.exists(self.icon_path):
            hicon = user32.LoadImageW(None, self.icon_path, IMAGE_ICON, 0, 0, LR_LOADFROMFILE | LR_DEFAULTSIZE)
            if hicon:
                return hicon, True
        return user32.LoadIconW(None, ctypes.cast(IDI_APPLICATION, wintypes.LPCWSTR)), False

    def _show_menu(self, hwnd):
        menu = user32.CreatePopupMenu()
        if not menu:
            return
        try:
            with self._lock:
                running = self._is_running
            for cmd_id, label in build_menu_items(running):
                if cmd_id is None:
                    user32.AppendMenuW(menu, MF_SEPARATOR, 0, None)
                else:
                    user32.AppendMenuW(menu, MF_STRING, cmd_id, label)
            user32.SetMenuDefaultItem(menu, CMD_RESTORE, 0)

            pt = POINT()
            user32.GetCursorPos(ctypes.byref(pt))
            user32.SetForegroundWindow(hwnd)
            chosen = user32.TrackPopupMenu(
                menu,
                TPM_RIGHTBUTTON | TPM_RETURNCMD | TPM_NONOTIFY,
                pt.x,
                pt.y,
                0,
                hwnd,
                None,
            )
            user32.PostMessageW(hwnd, WM_NULL, 0, 0)
        finally:
            user32.DestroyMenu(menu)

        if chosen == CMD_RESTORE and self._on_restore:
            self._on_restore()
        elif chosen == CMD_TOGGLE and self._on_toggle_bridge:
            self._on_toggle_bridge()
        elif chosen == CMD_EXIT and self._on_exit:
            self._on_exit()

    def _run_loop(self):
        hinst = kernel32.GetModuleHandleW(None)
        self._taskbar_created_msg = user32.RegisterWindowMessageW("TaskbarCreated")

        def wndproc(hwnd, msg, wparam, lparam):
            if msg == WM_TRAYICON:
                event = lparam & 0xFFFF
                if event in (WM_LBUTTONUP, WM_LBUTTONDBLCLK):
                    if self._on_restore:
                        self._on_restore()
                    return 0
                if event == WM_RBUTTONUP:
                    self._show_menu(hwnd)
                    return 0
            elif msg == self._taskbar_created_msg and self._taskbar_created_msg != 0:
                self._add_icon(hwnd, self._hicon)
                return 0
            elif msg == WM_CLOSE:
                self._remove_icon(hwnd)
                user32.DestroyWindow(hwnd)
                return 0
            elif msg == WM_DESTROY:
                self._remove_icon(hwnd)
                user32.PostQuitMessage(0)
                return 0
            return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

        self._wndproc_ref = WNDPROC(wndproc)
        wc = WNDCLASSW()
        wc.lpfnWndProc = self._wndproc_ref
        wc.hInstance = hinst
        wc.lpszClassName = self._class_name
        user32.RegisterClassW(ctypes.byref(wc))

        hwnd = user32.CreateWindowExW(
            0, self._class_name, "NSO-GC-Bridge Tray", 0,
            0, 0, 0, 0, None, None, hinst, None,
        )
        if not hwnd:
            self._ready.set()
            return

        hicon, owns_icon = self._load_icon()
        with self._lock:
            self._hwnd = hwnd
            self._hicon = hicon
            self._owns_icon = owns_icon

        self._add_icon(hwnd, hicon)
        self._ready.set()

        msg = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))

        with self._lock:
            self._hwnd = None
            hicon_to_free = self._hicon if self._owns_icon else None
            self._hicon = None
            self._owns_icon = False
        if hicon_to_free:
            try:
                user32.DestroyIcon(hicon_to_free)
            except Exception:
                pass
