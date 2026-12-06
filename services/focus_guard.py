"""
V.O.R.I.O.N — Pomodoro Odak Kalkanı (Focus Guard)
Pomodoro başlatıldığında seçilen dakika boyunca:
1. Çalan tüm medyaları (Spotify, tarayıcıdaki YouTube/video oynatıcılar, VLC vb.) güvenli biçimde DURAKLATIR
   (zaten duraklatılmış medyayı yanlışlıkla başlatmaz — idempotent APPCOMMAND_MEDIA_PAUSE + ses tepe ölçümü).
2. Bilgisayar ses çıkışını sessize alır (önceki ses durumunu yedekler ve Pomodoro bitince/iptal edilince geri yükler).
3. Windows bildirim balonlarını ve bildirim seslerini (Do Not Disturb / Rahatsız Etme) geçici olarak kapatır,
   süre dolduğunda veya uygulama kapandığında (`atexit`) eksiksiz eski haline döndürür.
"""

from __future__ import annotations

import atexit
import ctypes
import sys
import threading
import time
from ctypes import POINTER, Structure, byref, c_float, c_int, c_long, c_uint, c_ulong, c_ushort, c_void_p
from typing import Any

WM_APPCOMMAND = 0x0319
APPCOMMAND_MEDIA_STOP = 13
APPCOMMAND_MEDIA_PAUSE = 47
VK_MEDIA_PLAY_PAUSE = 0xB3

_MEDIA_WINDOW_KEYWORDS = (
    "spotify", "youtube", "chrome", "msedge", "edge", "firefox",
    "brave", "opera", "vlc", "media player", "music", "netflix", "twitch",
)


# ── Windows Core Audio COM (Sıfır Harici Bağımlılık: Peak Meter & Master Mute) ─
if sys.platform == "win32":
    class GUID(Structure):
        _fields_ = [
            ("Data1", c_ulong),
            ("Data2", c_ushort),
            ("Data3", c_ushort),
            ("Data4", ctypes.c_ubyte * 8),
        ]

        def __init__(self, d1: int, d2: int, d3: int, d4: tuple[int, ...]):
            super().__init__(d1, d2, d3, (ctypes.c_ubyte * 8)(*d4))

    CLSID_MMDeviceEnumerator = GUID(0xBCDE0395, 0xE52F, 0x467C, (0x8E, 0x3D, 0xC4, 0x57, 0x92, 0x91, 0x69, 0x2E))
    IID_IMMDeviceEnumerator = GUID(0xA95664D2, 0x9614, 0x4F35, (0xA7, 0x46, 0xDE, 0x8D, 0xB6, 0x36, 0x17, 0xE6))
    IID_IAudioEndpointVolume = GUID(0x5CDF2C82, 0x841E, 0x4546, (0x97, 0x22, 0x0C, 0xF7, 0x40, 0x78, 0x22, 0x9A))
    IID_IAudioMeterInformation = GUID(0xC02216F6, 0x8C67, 0x4B5B, (0x9D, 0x00, 0xD0, 0x08, 0xE7, 0x3E, 0x00, 0x64))


def _com_vtable_fn(obj_ptr: c_void_p, slot: int, restype: Any, *argtypes: Any):
    vtbl = ctypes.cast(obj_ptr, POINTER(POINTER(c_void_p))).contents
    fn_type = ctypes.WINFUNCTYPE(restype, c_void_p, *argtypes)
    return fn_type(vtbl[slot])


def _get_default_audio_device() -> c_void_p | None:
    if sys.platform != "win32":
        return None
    try:
        ole32 = ctypes.windll.ole32
        ole32.CoInitialize(None)
        enum_ptr = c_void_p()
        hr = ole32.CoCreateInstance(
            byref(CLSID_MMDeviceEnumerator),
            None,
            23,  # CLSCTX_ALL
            byref(IID_IMMDeviceEnumerator),
            byref(enum_ptr),
        )
        if hr != 0 or not enum_ptr.value:
            return None
        try:
            # IMMDeviceEnumerator::GetDefaultAudioEndpoint (slot 4): eRender=0, eMultimedia=1
            get_ep = _com_vtable_fn(enum_ptr, 4, c_long, c_int, c_int, POINTER(c_void_p))
            dev_ptr = c_void_p()
            hr2 = get_ep(enum_ptr, 0, 1, byref(dev_ptr))
            if hr2 != 0 or not dev_ptr.value:
                return None
            return dev_ptr
        finally:
            rel = _com_vtable_fn(enum_ptr, 2, c_ulong)
            rel(enum_ptr)
    except Exception:
        return None


def _release_com(ptr: c_void_p | None) -> None:
    if ptr is not None and getattr(ptr, "value", None):
        try:
            rel = _com_vtable_fn(ptr, 2, c_ulong)
            rel(ptr)
        except Exception:
            pass


def get_system_audio_peak() -> float:
    """Anlık ses çıkışı seviyesini (0.0 .. 1.0) ölçer. >0.0015 ise bilgisayarda aktif ses/müzik/video çalıyordur."""
    if sys.platform != "win32":
        return 0.0
    dev = _get_default_audio_device()
    if not dev:
        return 0.0
    meter = c_void_p()
    try:
        # IMMDevice::Activate (slot 3)
        activate = _com_vtable_fn(dev, 3, c_long, POINTER(GUID), c_ulong, c_void_p, POINTER(c_void_p))
        hr = activate(dev, byref(IID_IAudioMeterInformation), 23, None, byref(meter))
        if hr != 0 or not meter.value:
            return 0.0
        # IAudioMeterInformation::GetPeakValue (slot 3)
        get_peak = _com_vtable_fn(meter, 3, c_long, POINTER(c_float))
        val = c_float(0.0)
        if get_peak(meter, byref(val)) == 0:
            return float(val.value)
        return 0.0
    except Exception:
        return 0.0
    finally:
        _release_com(meter)
        _release_com(dev)


def get_system_master_mute() -> bool | None:
    if sys.platform != "win32":
        return None
    dev = _get_default_audio_device()
    if not dev:
        return None
    epv = c_void_p()
    try:
        activate = _com_vtable_fn(dev, 3, c_long, POINTER(GUID), c_ulong, c_void_p, POINTER(c_void_p))
        hr = activate(dev, byref(IID_IAudioEndpointVolume), 23, None, byref(epv))
        if hr != 0 or not epv.value:
            return None
        # IAudioEndpointVolume::GetMute (slot 15)
        get_mute = _com_vtable_fn(epv, 15, c_long, POINTER(c_int))
        muted = c_int(0)
        if get_mute(epv, byref(muted)) == 0:
            return bool(muted.value)
        return None
    except Exception:
        return None
    finally:
        _release_com(epv)
        _release_com(dev)


def set_system_master_mute(mute: bool) -> bool:
    if sys.platform != "win32":
        return False
    dev = _get_default_audio_device()
    if not dev:
        return False
    epv = c_void_p()
    try:
        activate = _com_vtable_fn(dev, 3, c_long, POINTER(GUID), c_ulong, c_void_p, POINTER(c_void_p))
        hr = activate(dev, byref(IID_IAudioEndpointVolume), 23, None, byref(epv))
        if hr != 0 or not epv.value:
            return False
        # IAudioEndpointVolume::SetMute (slot 14)
        set_mute = _com_vtable_fn(epv, 14, c_long, c_int, c_void_p)
        hr2 = set_mute(epv, 1 if mute else 0, None)
        return hr2 == 0
    except Exception:
        return False
    finally:
        _release_com(epv)
        _release_com(dev)


def pause_all_active_media() -> dict[str, Any]:
    """
    Spotify, Chrome/Edge/Firefox YouTube videoları ve medya oynatıcıları DURAKLATIR.
    1) Tüm medya/tarayıcı pencerelerine yalnızca duraklatma anlamına gelen APPCOMMAND_MEDIA_PAUSE (47) gönderir
       (duran müziği asla başlatmaz!).
    2) Hâlâ hoparlörden aktif ses çıkışı varsa (peak > 0.002), VK_MEDIA_PLAY_PAUSE ile kalan oynatıcıyı duraklatır.
    """
    if sys.platform != "win32":
        return {"ok": True, "paused_windows": 0}

    paused_wins = 0
    try:
        user32 = ctypes.windll.user32
        lparam_pause = APPCOMMAND_MEDIA_PAUSE << 16

        WNDENUMPROC = ctypes.WINFUNCTYPE(c_int, c_void_p, c_void_p)

        def _enum_cb(hwnd, _lp):
            nonlocal paused_wins
            try:
                if not user32.IsWindowVisible(hwnd):
                    return 1
                length = user32.GetWindowTextLengthW(hwnd)
                if length <= 0:
                    return 1
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                title = (buf.value or "").lower()
                if any(k in title for k in _MEDIA_WINDOW_KEYWORDS):
                    user32.PostMessageW(hwnd, WM_APPCOMMAND, hwnd, lparam_pause)
                    paused_wins += 1
            except Exception:
                pass
            return 1

        cb_ref = WNDENUMPROC(_enum_cb)
        user32.EnumWindows(cb_ref, 0)

        # Aktif ses çıkışı hâlâ sürüyorsa (ör. arka plan sekmesi veya GSMTC), tek seferlik donanım duraklatma gönder
        time.sleep(0.28)
        peak = get_system_audio_peak()
        if peak > 0.0025:
            user32.keybd_event(VK_MEDIA_PLAY_PAUSE, 0, 0, 0)
            user32.keybd_event(VK_MEDIA_PLAY_PAUSE, 0, 2, 0)
            paused_wins += 1
    except Exception:
        pass
    return {"ok": True, "paused_windows": paused_wins}


class PomodoroFocusGuard:
    """Pomodoro süresince medya duraklatma, sistem sesi susturma ve Rahatsız Etme (DND) yöneticisi."""

    _NOTIF_REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Notifications\Settings"
    _NOTIF_KEYS = ("NOC_GLOBAL_SETTING_TOASTS_ENABLED", "NOC_GLOBAL_SETTING_ALLOW_NOTIFICATION_SOUND")

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._active = False
        self._session_token = 0
        self._prev_muted: bool | None = None
        self._prev_reg_values: dict[str, tuple[bool, int]] = {}
        self._mute_timer: threading.Timer | None = None

    @property
    def is_active(self) -> bool:
        return self._active

    def activate(self, duration_sec: int, mute_delay_sec: float = 2.0) -> dict[str, Any]:
        """
        Pomodoro başladığında çağrılır:
        - Spotify/video/medyayı anında duraklatır,
        - Windows bildirimlerini (Toast + bildirim sesi) geçici olarak kapatır,
        - `mute_delay_sec` sonra (V.O.R.I.O.N'un kısa başlangıç cümlesi biter bitmez) PC sesini sessize alır.
        """
        with self._lock:
            self._session_token += 1
            tok = self._session_token
            if self._mute_timer is not None:
                try:
                    self._mute_timer.cancel()
                except Exception:
                    pass
                self._mute_timer = None

            was_already_active = self._active
            self._active = True

            if not was_already_active:
                self._prev_muted = get_system_master_mute()
                self._apply_windows_dnd(enable_dnd=True)

        # Medyayı arka plan iş parçacığında hemen duraklat (UI'ı hiç bekletmez)
        def _bg_pause_and_mute():
            pause_all_active_media()
            if mute_delay_sec > 0:
                time.sleep(mute_delay_sec)
            with self._lock:
                if self._active and self._session_token == tok:
                    set_system_master_mute(True)

        threading.Thread(target=_bg_pause_and_mute, daemon=True, name="vorion-focus-guard").start()
        return {"ok": True, "duration_sec": duration_sec, "dnd": True}

    def deactivate(self) -> dict[str, Any]:
        """Pomodoro bittiğinde, iptal edildiğinde veya uygulama kapanırken sesi ve bildirimleri eski haline getirir."""
        with self._lock:
            self._session_token += 1
            if self._mute_timer is not None:
                try:
                    self._mute_timer.cancel()
                except Exception:
                    pass
                self._mute_timer = None

            if not self._active:
                return {"ok": True, "restored": False}

            self._active = False
            prev_mute = self._prev_muted
            self._prev_muted = None

            # Önceki ses durumunu geri yükle (önceden sessizde değilse sesi aç)
            if prev_mute is False or prev_mute is None:
                set_system_master_mute(False)
            self._apply_windows_dnd(enable_dnd=False)

        return {"ok": True, "restored": True}

    def _apply_windows_dnd(self, enable_dnd: bool) -> None:
        if sys.platform != "win32":
            return
        try:
            import winreg
            key = winreg.CreateKeyEx(
                winreg.HKEY_CURRENT_USER,
                self._NOTIF_REG_PATH,
                0,
                winreg.KEY_READ | winreg.KEY_WRITE,
            )
            try:
                if enable_dnd:
                    self._prev_reg_values = {}
                    for val_name in self._NOTIF_KEYS:
                        try:
                            cur_val, _ = winreg.QueryValueEx(key, val_name)
                            self._prev_reg_values[val_name] = (True, int(cur_val))
                        except FileNotFoundError:
                            self._prev_reg_values[val_name] = (False, 1)
                        winreg.SetValueEx(key, val_name, 0, winreg.REG_DWORD, 0)
                else:
                    for val_name, (existed, old_val) in self._prev_reg_values.items():
                        try:
                            if existed:
                                winreg.SetValueEx(key, val_name, 0, winreg.REG_DWORD, int(old_val))
                            else:
                                winreg.DeleteValue(key, val_name)
                        except OSError:
                            pass
                    self._prev_reg_values = {}
            finally:
                winreg.CloseKey(key)
        except Exception:
            pass


FOCUS_GUARD = PomodoroFocusGuard()
atexit.register(FOCUS_GUARD.deactivate)
