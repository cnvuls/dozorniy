import base64
import sys
import ctypes
from functools import lru_cache
import os
import platform
import subprocess
import threading
from typing import Optional, Tuple

import cv2
import mss
import numpy as np

_local = threading.local()


def get_resource():
    res = getattr(_local, "res", None)
    if res is None:
        res = mss.mss()
        _local.res = res
    return res


@lru_cache(maxsize=1)
def get_primary_wayland_display() -> Optional[str]:
    try:
        proc = subprocess.run(["wlr-randr"], capture_output=True, text=True, check=True)
        for line in proc.stdout.splitlines():
            if line and not line.startswith(" "):
                return line.split()[0]
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass
    return None


class SessionInactiveError(RuntimeError):
    pass


def is_interactive_session_active() -> bool:
    if sys.platform != "win32":
        return True

    kernel32 = ctypes.windll.kernel32
    kernel32.GetCurrentProcessId.restype = ctypes.c_uint32
    kernel32.ProcessIdToSessionId.argtypes = [
        ctypes.c_uint32,
        ctypes.POINTER(ctypes.c_uint32),
    ]
    kernel32.ProcessIdToSessionId.restype = ctypes.c_int
    kernel32.WTSGetActiveConsoleSessionId.restype = ctypes.c_uint32

    pid_user = kernel32.GetCurrentProcessId()
    session_id = ctypes.c_uint32(0)
    ok = kernel32.ProcessIdToSessionId(pid_user, ctypes.byref(session_id))
    if not ok:
        return False

    active_id = kernel32.WTSGetActiveConsoleSessionId()
    if active_id == 0xFFFFFFFF or session_id.value != active_id:
        return False

    user32 = ctypes.windll.user32
    user32.OpenInputDesktop.argtypes = [
        ctypes.c_uint32,
        ctypes.c_int,
        ctypes.c_uint32,
    ]
    user32.OpenInputDesktop.restype = ctypes.c_void_p
    user32.CloseDesktop.argtypes = [ctypes.c_void_p]
    user32.CloseDesktop.restype = ctypes.c_int

    desktop_switchdesktop = 0x0100
    hdesk = user32.OpenInputDesktop(0, False, desktop_switchdesktop)
    if not hdesk:
        return False

    user32.CloseDesktop(hdesk)
    return True


def capture_screen(target_size: Optional[Tuple[int, int]] = None) -> np.ndarray:
    system = platform.system().lower()

    if system == "windows":
        if not is_interactive_session_active():
            raise SessionInactiveError("Windows session is inactive or locked")
        sct = get_resource()
        monitor = sct.monitors[1]
        sct_img = sct.grab(monitor)
        raw_bgra = np.array(sct_img)

        bgr_frame = cv2.cvtColor(raw_bgra, cv2.COLOR_BGRA2BGR)
        if bgr_frame is None:
            raise RuntimeError("OpenCV cvtColor вернул None на Windows")

        if target_size is None:
            return bgr_frame

        resized_frame = cv2.resize(bgr_frame, target_size, interpolation=cv2.INTER_AREA)
        if resized_frame is None:
            raise RuntimeError("OpenCV resize вернул None на Windows")

        return resized_frame

    elif system == "linux":
        is_wayland = os.environ.get("XDG_SESSION_TYPE") == "wayland"
        if is_wayland:
            display_name = get_primary_wayland_display()
            cmd = (
                ["grim", "-o", display_name, "-t", "ppm", "-"]
                if display_name
                else ["grim", "-t", "ppm", "-"]
            )

            try:
                proc = subprocess.run(cmd, capture_output=True, check=True)
            except Exception as e:
                get_primary_wayland_display.cache_clear()
                raise RuntimeError(f"Grim capture failed: {e}")

            nparr = np.frombuffer(proc.stdout, np.uint8)

            decoded = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            if decoded is None:
                raise ValueError("Не удалось декодировать кадр от grim")

            if not display_name:
                h, w = decoded.shape[:2]
                if w > h * 2.5:
                    decoded = decoded[:, : w // 2]

            if target_size is None:
                return decoded

            resized_frame = cv2.resize(
                decoded, target_size, interpolation=cv2.INTER_AREA
            )
            if resized_frame is None:
                raise RuntimeError("OpenCV resize вернул None на Wayland")

            return resized_frame
        else:
            sct = get_resource()
            monitor = sct.monitors[1]
            sct_img = sct.grab(monitor)
            raw_bgra = np.array(sct_img)

            bgr_frame = cv2.cvtColor(raw_bgra, cv2.COLOR_BGRA2BGR)
            if bgr_frame is None:
                raise RuntimeError("OpenCV cvtColor вернул None на X11")

            if target_size is None:
                return bgr_frame

            resized_frame = cv2.resize(
                bgr_frame, target_size, interpolation=cv2.INTER_AREA
            )
            if resized_frame is None:
                raise RuntimeError("OpenCV resize вернул None на X11")

            return resized_frame

    else:
        raise OSError(f"ОС {system} не поддерживается")


def to_base64(frame: np.ndarray, quality: int = 80) -> str:
    encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), quality]
    success, buffer = cv2.imencode(".jpg", frame, encode_param)

    if not success:
        raise ValueError("Ошибка кодирования JPEG")

    return base64.b64encode(buffer).decode("utf-8")
