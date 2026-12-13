import psutil
import win32api
import win32gui
import win32process
import ctypes

def foreground_process() -> str | None:
    try:
        hwnd = win32gui.GetForegroundWindow()
        if not hwnd:
            return None
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        if not pid:
            return None
        return psutil.Process(pid).name() or None
    except Exception:
        return None


def idle_seconds() -> float:
    try:
        last_input = win32api.GetLastInputInfo()
        now_tick = win32api.GetTickCount()
        return ((now_tick - last_input) & 0xFFFFFFFF) / 1000.0
    except Exception:
        return 0.0

def is_locked():
    try:
        DESKTOP_SWITCHDESKTOP = 0x0100
        hdesk = ctypes.windll.user32.OpenInputDesktop(0, False, DESKTOP_SWITCHDESKTOP)
        if not hdesk:
            return True
        ctypes.windll.user32.CloseDesktop(hdesk)
        return False
    except Exception:
        return False

def acquire_single_instance(name="Local\\telemetry_tracker"):
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateMutexW.restype = ctypes.c_void_p
    handle = kernel32.CreateMutexW(None, False, name)
    already_running = ctypes.get_last_error() == 183
    return handle, already_running

if __name__ == "__main__":
    import time

    for _ in range(15):
        print(foreground_process(), f"idle={idle_seconds():.1f}s")
        time.sleep(1)