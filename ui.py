"""
V.O.R.I.O.N — Modern 4-Tab Obsidian/Amber HUD UI (Windows)
Ana Ekran (3 Sütunlu HUD + Harmonik Neural Core) · Hafıza & Şifreli Kasa ·
Araçlar Kataloğu · Ayarlar & Debug Günlüğü
"""

from __future__ import annotations

import io
import json
import math
import os
import platform
import queue
import random
import subprocess as _sp
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog
import webbrowser
from collections import deque
from pathlib import Path
from typing import Any

import psutil
from PIL import Image, ImageTk

from actions.weather import get_weather_summary
from actions import study_assistant as study
from app_config import get_app_config_value, has_gemini_api_key, load_app_config, save_app_config
from memory.memory_manager import delete_memory, load_memory, update_memory
from memory.secret_memory import delete_secret, get_secret, list_secret_keys, save_secret
from paths import data_path, resource_dir, resource_path

BASE_DIR       = resource_dir()
EMBLEM_PATH    = BASE_DIR / "Icon" / "vorion.ico"
NOTES_PATH     = data_path("memory", "quick_notes.json")
REMINDERS_PATH = data_path("memory", "ui_reminders.json")

SYSTEM_NAME = "V.O.R.I.O.N"
MODEL_BADGE = "VORION NEURAL CORE"

# ── Gemini & Antigravity İlhamlı Yumuşak Modern Palet + 4 Masaüstü Teması ───
DESKTOP_THEMES = {
    "dark-gold": {
        "name": "V.O.R.I.O.N Koyu Altın",
        "bg": "#0D1117", "panel": "#151B23", "card": "#1B2230",
        "border": "#263042", "divider": "#1F2937", "hover": "#232C3D",
        "pri": "#F5A623", "gold": "#FFD166", "text": "#E6EDF3",
        "subtext": "#9BA7B8", "mid": "#6E7B8F", "bar": "#11161F",
    },
    "amoled": {
        "name": "AMOLED Saf Siyah",
        "bg": "#000000", "panel": "#0B0D12", "card": "#12151E",
        "border": "#202532", "divider": "#161A24", "hover": "#1A1F2B",
        "pri": "#FFB703", "gold": "#FFD166", "text": "#FFFFFF",
        "subtext": "#9CA3AF", "mid": "#6B7280", "bar": "#05070B",
    },
    "light": {
        "name": "Açık / Light",
        "bg": "#F6F8FA", "panel": "#FFFFFF", "card": "#FFFFFF",
        "border": "#D8DEE4", "divider": "#E8EDF2", "hover": "#EEF2F6",
        "pri": "#D97706", "gold": "#B45309", "text": "#1F2328",
        "subtext": "#59636E", "mid": "#6E7781", "bar": "#FFFFFF",
    },
    "sepia": {
        "name": "Sıcak Sepya / Okuma Modu",
        "bg": "#F5EFE6", "panel": "#EFE6D8", "card": "#FAF6EE",
        "border": "#DFD1BC", "divider": "#E8DCC8", "hover": "#EAE0CE",
        "pri": "#B45309", "gold": "#92400E", "text": "#2D2218",
        "subtext": "#6B5744", "mid": "#856E57", "bar": "#EFE6D8",
    },
}

C_BG      = "#0D1117"
C_PANEL   = "#151B23"
C_CARD    = "#1B2230"
C_BORDER  = "#263042"
C_DIVIDER = "#1F2937"
C_HOVER   = "#232C3D"
C_PRI     = "#F5A623"   # Vorion Amber
C_GOLD    = "#FFC857"
C_ORG     = "#FF7A00"
C_MID     = "#525866"
C_DIM     = "#1D212B"
C_DIMMER  = "#141821"
C_TEXT    = "#F3F4F6"
C_SUBTEXT = "#8B93A5"
C_GREEN   = "#22C55E"
C_RED     = "#EF4444"
C_BLUE    = "#38BDF8"
C_PURPLE  = "#A855F7"

ORB_COLORS = {
    "LISTENING":    (245, 161, 28),
    "SPEAKING":     (34, 197, 94),
    "THINKING":     (168, 85, 247),
    "MUTED":        (239, 68, 68),
    "PAUSED":       (100, 110, 128),
    "ERROR":        (239, 68, 68),
    "INITIALISING": (255, 200, 87),
}

STATE_HEX_COLORS = {
    "LISTENING":    C_PRI,
    "SPEAKING":     C_GREEN,
    "THINKING":     C_PURPLE,
    "MUTED":        C_RED,
    "PAUSED":       C_SUBTEXT,
    "INITIALISING": C_GOLD,
    "ERROR":        C_RED,
}

STATE_TR = {
    "LISTENING":    "Dinliyor",
    "SPEAKING":     "Konuşuyor",
    "THINKING":     "Düşünüyor",
    "MUTED":        "Mikrofon Kapalı",
    "INITIALISING": "Bağlanıyor",
    "PAUSED":       "Duraklatıldı",
    "ERROR":        "Bağlantı Hatası",
}

STATE_DESC = {
    "LISTENING":    "Sesli komut veya yazılı giriş bekleniyor.",
    "SPEAKING":     "Gemini Live sesli yanıtı aktarılıyor.",
    "THINKING":     "İstek ve araç çağrısı işleniyor...",
    "MUTED":        "Mikrofon susturuldu (F4 ile açabilirsin).",
    "INITIALISING": "V.O.R.I.O.N çekirdeği hazırlanıyor...",
    "PAUSED":       "Oturum duraklatıldı. Devam etmek için çekirdeğe tıkla.",
    "ERROR":        "Bir hata oluştu. Ayarlar > Debug günlüğünü kontrol et.",
}

TR_DAYS = ("Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar")
TR_MONTHS = (
    "", "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
    "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık",
)

WEATHER_CITIES = (
    "Adana", "Adıyaman", "Afyonkarahisar", "Ağrı", "Aksaray", "Amasya", "Ankara",
    "Antalya", "Ardahan", "Artvin", "Aydın", "Balıkesir", "Bartın", "Batman",
    "Bayburt", "Bilecik", "Bingöl", "Bitlis", "Bolu", "Burdur", "Bursa",
    "Çanakkale", "Çankırı", "Çorum", "Denizli", "Diyarbakır", "Düzce", "Edirne",
    "Elazığ", "Erzincan", "Erzurum", "Eskişehir", "Gaziantep", "Giresun", "Gümüşhane",
    "Hakkari", "Hatay", "Iğdır", "Isparta", "İstanbul", "İzmir", "Kahramanmaraş",
    "Karabük", "Karaman", "Kars", "Kastamonu", "Kayseri", "Kırıkkale", "Kırklareli",
    "Kırşehir", "Kilis", "Kocaeli", "Konya", "Kütahya", "Malatya", "Manisa",
    "Mardin", "Mersin", "Muğla", "Muş", "Nevşehir", "Niğde", "Ordu", "Osmaniye",
    "Rize", "Sakarya", "Samsun", "Siirt", "Sinop", "Sivas", "Şanlıurfa", "Şırnak",
    "Tekirdağ", "Tokat", "Trabzon", "Tunceli", "Uşak", "Van", "Yalova", "Yozgat", "Zonguldak",
)
VOICES = ["Charon", "Puck", "Aoede", "Kore", "Fenrir", "Leda", "Orus", "Zephyr"]
VOICE_DISPLAY_TR = {
    "Charon": "Kerem",
    "Puck":   "Emre",
    "Aoede":  "Selin",
    "Kore":   "Defne",
    "Fenrir": "Demir",
    "Leda":   "Ece",
    "Orus":   "Kaan",
    "Zephyr": "Deniz",
}


def voice_display_name(voice_id: str) -> str:
    return VOICE_DISPLAY_TR.get(str(voice_id or "").strip(), str(voice_id or "Kerem"))

QUICK_PROMPTS = [
    ("Sistem bilgisi",     "Sistem durumumu özetle: CPU, RAM, disk ve pil."),
    ("5 dk zamanlayıcı",   "__timer_300__"),
    ("Hava durumu",        "Şu an hava durumu nasıl?"),
    ("Ekranı analiz et",   "Ekranımı analiz et, şu an ekranda ne görüyorsun?"),
    ("Hafızamda ne var?",  "Hakkımda hafızanda neler kayıtlı özetle."),
]

VORION_TOOLS = [
    ("Ekran Analizi", "Görüş & Medya", "analyze_screen",
     "Aktif ekran görüntüsünü yakalar ve Gemini Vision ile detaylı analiz eder.",
     "Ekranımı analiz et, şu an ekranda ne görüyorsun?"),
    ("Canlı Kamera", "Görüş & Medya", "toggle_webcam",
     "Webcam canlı akışını başlatır veya durdurur; kameradaki nesneleri tanır.",
     "__toggle_cam__"),
    ("Spotify & Medya Kontrolü", "Görüş & Medya", "control_media",
     "Spotify veya sistemde çalan şarkıyı tek tıkla duraklatır, başlatır veya değiştirir.",
     "Spotify'daki şarkıyı durdur veya başlat."),
    ("Sistem Telemetri", "Sistem", "sys_info",
     "CPU, RAM, disk doluluğu, pil seviyesi ve sistem çalışma bilgisini raporlar.",
     "Sistem durumumu özetle: CPU, RAM, disk ve pil."),
    ("Uygulama Başlatıcı", "Sistem", "open_app",
     "Windows üzerinde yüklü uygulamaları sesli veya yazılı komutla açar.",
     "Hesap makinesini aç."),
    ("Hava Durumu", "Üretkenlik", "get_weather",
     "Seçili şehir veya istenen konum için anlık sıcaklık, nem ve rüzgar bilgisini getirir.",
     "Şu an hava durumu nasıl?"),
    ("Google Takvim", "Üretkenlik", "add_calendar_event",
     "Tarayıcıda Google Takvim'i açar ve etkinlik oluşturma ekranını hazırlar.",
     "Google Takvimimi aç."),
    ("Hatırlatıcılar", "Üretkenlik", "add_reminder",
     "Microsoft To-Do veya yerel hatırlatıcı akışını yönetir.",
     "Hatırlatıcılarımı aç."),
    ("Kalıcı Hafıza", "Üretkenlik", "update_memory",
     "Tercihlerini, projelerini ve kişisel bilgilerini oturumlar arası hatırlar.",
     "Hakkımda hafızanda neler kayıtlı özetle."),
    ("Şifreli Gizli Kasa", "Üretkenlik", "list_secret_memory_keys",
     "PBKDF2 + Fernet AES ile parola korumalı kişisel kasa başlıklarını listeler.",
     "Gizli hafızamda hangi başlıklar kayıtlı?"),
    ("WhatsApp Otomasyonu", "İletişim", "send_whatsapp_message",
     "Kayıtlı kişilere veya telefon numaralarına hızlı WhatsApp mesajı hazırlar.",
     "__prefill_wa__"),
    ("🤖 Çok Adımlı PC Ajanı", "Sistem", "pc_agent",
     "Çok adımlı klasör düzenleme ve belge özetleme görevlerini planlayıp onayınızla yürütür.",
     "__open_pc_agent__"),
    ("👁 Canlı Ekran Rehberi", "Görüş & Medya", "live_vision",
     "Ekranı periyodik analiz edip anlık sesli ve yazılı adım adım rehberlik sunar.",
     "__toggle_live_vision__"),
    ("🔬 Derin Araştırma (Deep Research)", "Üretkenlik", "deep_research",
     "Çoklu web kaynağı ve belgelerle başlıklandırılmış, tablolu ve kaynakçalı rapor üretir.",
     "__open_deep_research__"),
]

W_TARGET = 1500
H_TARGET = 900

# ── Net, Yüksek Okunurluklu Sistem Tipografisi (ClearType / Retina) ──────────
if platform.system() == "Darwin":
    FONT_BODY_FAMILY    = "SF Pro Text"
    FONT_DISPLAY_FAMILY = "SF Pro Display"
    FONT_MONO_FAMILY    = "Menlo"
elif platform.system() == "Windows":
    FONT_BODY_FAMILY    = "Segoe UI"
    FONT_DISPLAY_FAMILY = "Segoe UI Semibold"
    FONT_MONO_FAMILY    = "Consolas"
else:
    FONT_BODY_FAMILY    = "DejaVu Sans"
    FONT_DISPLAY_FAMILY = "DejaVu Sans"
    FONT_MONO_FAMILY    = "DejaVu Sans Mono"


def _enable_windows_dpi_awareness():
    if platform.system() != "Windows":
        return
    try:
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def font_body(size: int):
    adj = max(9, int(size)) if int(size) <= 8 else int(size)
    return (FONT_BODY_FAMILY, adj)


def font_body_bold(size: int):
    adj = max(9, int(size)) if int(size) <= 8 else int(size)
    return (FONT_BODY_FAMILY, adj, "bold")


def font_display(size: int):
    adj = max(10, int(size))
    return (FONT_DISPLAY_FAMILY, adj, "bold")


# ── SoundManager ─────────────────────────────────────────────────────────────
_SFX_DIR         = BASE_DIR / "SFX"
_HUD_FILE        = _SFX_DIR / "HUD.mp3"
_START_FILE      = _SFX_DIR / "Start.mp3"
_THINK_FILE      = _SFX_DIR / "Think.mp3"
_DONE_FILE       = _SFX_DIR / "Done.mp3"
_ERROR_FILE      = _SFX_DIR / "Error.mp3"
_TIMER_ALARM_FILE = _SFX_DIR / "TimerAlarm.wav"
_CREATE_NO_WINDOW = getattr(_sp, "CREATE_NO_WINDOW", 0)


def _play_audio_file(path: Path, volume: float):
    vol = max(0.0, min(1.0, float(volume)))
    if sys.platform == "darwin":
        return _sp.Popen(
            ["afplay", "-v", f"{vol:.2f}", str(path)],
            stdout=_sp.DEVNULL,
            stderr=_sp.DEVNULL,
        )
    if not sys.platform.startswith("win"):
        return _sp.Popen(["true"], stdout=_sp.DEVNULL, stderr=_sp.DEVNULL)
    uri = str(path).replace("\\", "/")
    script = (
        "Add-Type -AssemblyName presentationCore;"
        "$ErrorActionPreference='SilentlyContinue';"
        "$p=New-Object System.Windows.Media.MediaPlayer;"
        f"$p.Open([System.Uri]'{uri}');"
        f"$p.Volume={vol:.2f};"
        "$p.Play();"
        "$n=0; while(-not $p.NaturalDuration.HasTimeSpan -and $n -lt 40){Start-Sleep -Milliseconds 50; $n++};"
        "if($p.NaturalDuration.HasTimeSpan)"
        "{Start-Sleep -Milliseconds ([int]$p.NaturalDuration.TimeSpan.TotalMilliseconds + 150)}"
        "else{Start-Sleep -Seconds 5}"
    )
    return _sp.Popen(
        ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", script],
        stdout=_sp.DEVNULL,
        stderr=_sp.DEVNULL,
        creationflags=_CREATE_NO_WINDOW,
    )


class SoundManager:
    def __init__(self):
        self._enabled = True
        self._ambient_proc = None
        self._volume = 0.20
        self._ambient_stop = None
        self._ambient_thread = None
        self._foreground_proc = None
        self._foreground_stop = None
        self._foreground_thread = None
        self._foreground_tag = ""
        self._lock = threading.Lock()

    @staticmethod
    def _terminate_process(proc):
        if not proc or proc.poll() is not None:
            return
        try:
            proc.terminate()
            proc.wait(timeout=1.0)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass

    def start_ambient(self):
        if not _HUD_FILE.exists():
            return
        with self._lock:
            if not self._enabled:
                return
            if self._foreground_proc and self._foreground_proc.poll() is None:
                return
            if self._ambient_thread and self._ambient_thread.is_alive():
                return
            stop_event = threading.Event()
            worker = threading.Thread(target=self._loop_ambient, args=(stop_event,), daemon=True)
            self._ambient_stop = stop_event
            self._ambient_thread = worker
        worker.start()

    def _loop_ambient(self, stop_event: threading.Event):
        while not stop_event.is_set():
            with self._lock:
                if not self._enabled or self._ambient_stop is not stop_event:
                    break
                volume = self._volume
            try:
                proc = _play_audio_file(_HUD_FILE, volume)
            except Exception:
                break
            with self._lock:
                if self._ambient_stop is not stop_event or not self._enabled:
                    self._terminate_process(proc)
                    break
                self._ambient_proc = proc
            while proc.poll() is None and not stop_event.wait(0.2):
                pass
            if stop_event.is_set():
                self._terminate_process(proc)
            with self._lock:
                if self._ambient_proc is proc:
                    self._ambient_proc = None
            if stop_event.is_set():
                break
            time.sleep(0.2)
        with self._lock:
            if self._ambient_stop is stop_event:
                self._ambient_stop = None
            if self._ambient_thread and self._ambient_thread.ident == threading.get_ident():
                self._ambient_thread = None

    def _stop_ambient(self):
        with self._lock:
            stop_event = self._ambient_stop
            proc = self._ambient_proc
            self._ambient_stop = None
            self._ambient_thread = None
            self._ambient_proc = None
        if stop_event:
            stop_event.set()
        self._terminate_process(proc)

    def _stop_foreground(self):
        with self._lock:
            stop_event = self._foreground_stop
            proc = self._foreground_proc
            self._foreground_stop = None
            self._foreground_thread = None
            self._foreground_proc = None
            self._foreground_tag = ""
        if stop_event:
            stop_event.set()
        self._terminate_process(proc)

    def _play_foreground(self, path: Path, tag: str, loop: bool = False,
                         volume_factor: float = 1.0, pause_ambient: bool = True):
        if not path.exists():
            return
        with self._lock:
            if not self._enabled:
                return
            if loop and self._foreground_tag == tag and self._foreground_thread and self._foreground_thread.is_alive():
                return
            base_volume = self._volume
        if pause_ambient:
            self._stop_ambient()
        self._stop_foreground()
        stop_event = threading.Event()
        worker = threading.Thread(
            target=self._foreground_worker,
            args=(path, tag, stop_event, loop, max(0.0, min(1.0, base_volume * volume_factor)), pause_ambient),
            daemon=True,
        )
        with self._lock:
            self._foreground_stop = stop_event
            self._foreground_thread = worker
            self._foreground_tag = tag
        worker.start()

    def _foreground_worker(self, path: Path, tag: str, stop_event: threading.Event,
                           loop: bool, volume: float, resume_ambient: bool):
        while not stop_event.is_set():
            try:
                proc = _play_audio_file(path, volume)
            except Exception:
                break
            with self._lock:
                if self._foreground_stop is not stop_event or not self._enabled:
                    self._terminate_process(proc)
                    break
                self._foreground_proc = proc
            while proc.poll() is None and not stop_event.wait(0.12):
                pass
            if stop_event.is_set():
                self._terminate_process(proc)
            with self._lock:
                if self._foreground_proc is proc:
                    self._foreground_proc = None
            if not loop or stop_event.is_set():
                break
            time.sleep(0.08)
        with self._lock:
            if self._foreground_stop is stop_event:
                self._foreground_stop = None
                self._foreground_thread = None
                self._foreground_tag = ""
            should_restart = resume_ambient and self._enabled and self._foreground_stop is None
        if should_restart:
            self.start_ambient()

    def play_startup(self):
        self._play_foreground(_START_FILE, tag="start", loop=False, volume_factor=0.95)

    def play_success(self):
        self._play_foreground(_DONE_FILE, tag="done", loop=False, volume_factor=0.68, pause_ambient=False)

    def play_error(self):
        self._play_foreground(_ERROR_FILE, tag="error", loop=False, volume_factor=0.95)

    def play_timer_alarm(self):
        """Zamanlayıcı süresi dolduğunda anında, net ve duyulur alarm sesi çalar."""
        alarm_path = _TIMER_ALARM_FILE if _TIMER_ALARM_FILE.exists() else _DONE_FILE
        if not alarm_path.exists():
            if sys.platform.startswith("win"):
                try:
                    import winsound
                    threading.Thread(
                        target=lambda: [winsound.Beep(f, 180) for f in (880, 1175, 1568, 1568)],
                        daemon=True,
                    ).start()
                except Exception:
                    pass
            return

        if sys.platform.startswith("win") and alarm_path.suffix.lower() == ".wav":
            try:
                import winsound
                winsound.PlaySound(
                    str(alarm_path),
                    winsound.SND_FILENAME | winsound.SND_ASYNC,
                )
                return
            except Exception:
                pass

        # Fallback: MediaPlayer (Windows) / afplay (macOS) yüksek sesle (ortam sesini susturmadan)
        def _run_alarm():
            try:
                proc = _play_audio_file(alarm_path, max(0.85, self._volume))
                proc.wait(timeout=8)
            except Exception:
                pass
        threading.Thread(target=_run_alarm, daemon=True).start()

    def stop_timer_alarm(self):
        if sys.platform.startswith("win"):
            try:
                import winsound
                winsound.PlaySound(None, winsound.SND_PURGE)
            except Exception:
                pass

    def start_thinking(self):
        self._play_foreground(_THINK_FILE, tag="think", loop=True, volume_factor=0.82, pause_ambient=False)

    def stop_thinking(self):
        with self._lock:
            is_thinking = self._foreground_tag == "think"
        if is_thinking:
            self._stop_foreground()

    def set_enabled(self, enabled: bool):
        enabled = bool(enabled)
        with self._lock:
            self._enabled = enabled
        if enabled:
            self.start_ambient()
        else:
            self._stop_ambient()
            self._stop_foreground()

    def set_volume(self, volume: float):
        with self._lock:
            self._volume = max(0.0, min(1.0, float(volume)))
            fg_tag = self._foreground_tag
            can_restart_ambient = self._enabled and not fg_tag
        if fg_tag == "think":
            self._stop_foreground()
            self.start_thinking()
        elif can_restart_ambient:
            self._stop_ambient()
            self.start_ambient()

    def stop_all(self):
        with self._lock:
            self._enabled = False
        self._stop_ambient()
        self._stop_foreground()

    def get_volume(self) -> float:
        return self._volume


# ─────────────────────────────────────────────────────────────────────────────

class VorionUI:
    def __init__(self):
        _enable_windows_dpi_awareness()
        self.root = tk.Tk()
        self._ui_queue: queue.Queue = queue.Queue()
        self._shutting_down = False

        def _tk_exc_handler(exc, val, tb):
            try:
                import traceback as _tb
                log_file = data_path("logs", "vorion_crash.log")
                log_file.parent.mkdir(parents=True, exist_ok=True)
                with open(log_file, "a", encoding="utf-8", errors="replace") as f:
                    f.write(f"\n[{time.strftime('%Y-%m-%d %H:%M:%S')}] TK_CALLBACK\n")
                    f.write("".join(_tb.format_exception(exc, val, tb)))
            except Exception:
                pass
        self.root.report_callback_exception = _tk_exc_handler
        self.root.withdraw()
        self.root.title("V.O.R.I.O.N")
        try:
            self.root.iconbitmap(str(EMBLEM_PATH))
        except Exception:
            pass

        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.W = min(sw - 48, W_TARGET)
        self.H = min(sh - 84, H_TARGET)
        self._window_geometry = f"{self.W}x{self.H}+{(sw - self.W) // 2}+{(sh - self.H) // 2}"
        self._normal_size = (self.W, self.H)
        self.root.geometry(self._window_geometry)
        self.root.minsize(1160, 700)
        self.root.configure(bg=C_BG)
        self._fullscreen = False

        # ── Core State ───────────────────────────────────────────────────────
        self._active_nav = "hud"  # hud | memory | tools | settings
        self.speaking = False
        self.user_speaking = False
        self.muted = False
        self.paused = False
        self._vorion_state = "INITIALISING"
        self._user_speaking_until = 0.0
        self._started_at = time.time()
        self._error_hold_until = 0.0
        self._panel_focus = ""
        self._panel_focus_until = 0.0
        self._brief_refresh_busy = False
        self._msg_count = 0

        # ── v2.5.0 Masaüstü Durumu (Tema, Claude/Gemini Zen↔Komuta, Uzmanlık, Geçici, Sesli Özet) ─
        self._active_theme = str(get_app_config_value("ui_theme", "dark-gold") or "dark-gold")
        if self._active_theme not in DESKTOP_THEMES:
            self._active_theme = "dark-gold"
        self._apply_theme_globals(self._active_theme)
        self.root.configure(bg=C_BG)
        self._zen_mode = str(get_app_config_value("desktop_view_mode", "zen") or "zen") == "zen"
        self._ephemeral_mode = False
        self._search_grounding = bool(get_app_config_value("google_search_grounding", False))
        self._expert_mode = str(get_app_config_value("active_expert_mode", "auto") or "auto")
        self._lang_coach_target = str(get_app_config_value("language_coach_target", "İngilizce") or "İngilizce")
        self._last_ai_reply = ""
        self._briefing_rate = 1.0
        self._briefing_proc = None
        self._briefing_paused = False
        self._plus_popup = None
        self._study_focus_mode = False
        self._live_vision_active = False
        self._live_vision_question = ""
        self._live_vision_busy = False
        self._pending_chat_tool: dict | None = None
        self._last_youtube_url = ""
        self._zen_img_refs: list[Any] = []
        self._left_widget_order = list(
            get_app_config_value("desktop_widget_order", ["time", "sys", "timer", "notes"])
            or ["time", "sys", "timer", "notes"]
        )
        saved_layout = get_app_config_value("desktop_hud_layout", None)
        if isinstance(saved_layout, dict) and isinstance(saved_layout.get("left"), list) and isinstance(saved_layout.get("right"), list):
            self._hud_layout = {"left": list(saved_layout["left"]), "right": list(saved_layout["right"])}
        else:
            self._hud_layout = {"left": list(self._left_widget_order), "right": ["weather", "sched", "chat"]}

        # ── Orb Animation State ──────────────────────────────────────────────
        self.tick = 0
        self._orb_phase = 0.0
        self._orb_outer = 0.0
        self._orb_mid = math.pi * 0.7
        self._orb_inner = math.pi * 1.4
        self._orb_rgb_cur = [255.0, 200.0, 87.0]

        # ── Timer & Stopwatch ────────────────────────────────────────────────
        self._timer_mode = "idle"
        self._timer_end = 0.0
        self._timer_total = 300.0
        self._timer_label = ""
        self._timer_done_until = 0.0
        self._stopwatch_start = 0.0
        self._pomodoro_active = False

        # ── Notes & Reminders ────────────────────────────────────────────────
        self._quick_notes: list[dict] = self._load_quick_notes()
        self._reminders: list[dict] = self._load_reminders()
        self._schedule_tab = "events"

        # ── Webcam ───────────────────────────────────────────────────────────
        self._webcam_active = False
        self._webcam_photo = None

        # ── Weather & Stats ──────────────────────────────────────────────────
        city_cfg = str(get_app_config_value("weather_location", "İzmir") or "İzmir")
        self._weather_card = {
            "city": city_cfg,
            "primary": "--",
            "condition": "Yükleniyor...",
            "details": ["Anlık hava verisi alınıyor..."],
        }
        self._stats = {
            "cpu": 0.0, "ram": 0.0, "disk": 0.0,
            "battery": 100.0, "charging": False,
            "net_up": 0.0, "net_down": 0.0,
        }
        self._last_net = psutil.net_io_counters()
        self._last_net_t = time.time()

        # ── Callbacks (main.py contract) ─────────────────────────────────────
        self.on_text_command = None
        self.on_pause_toggle = None
        self.on_stop_command = None
        self.on_voice_change = None
        self.on_effects_state_change = None
        self.on_webcam_toggle = None
        self.on_log_mirror = None
        self.on_remote_toggle = None
        self.on_remote_save_account = None
        self.on_timer_finished = None
        self._remote_running = False
        self._remote_public_url = ""

        self._current_voice = self._load_voice()
        self._sfx_on = True
        self._effects_active = None
        self.sound = SoundManager()

        self._debug_entries = deque(maxlen=160)
        self.typing_queue = deque()
        self.is_typing = False

        self.setup_frame = None
        self._setup_overlay = None
        self.api_entry = None
        self.weather_entry = None

        # ── Build UI Hierarchy ───────────────────────────────────────────────
        self._build_header()
        self._content_host = tk.Frame(self.root, bg=C_BG)
        self._content_host.pack(fill="both", expand=True)

        self._views: dict[str, tk.Frame] = {}
        self._build_hud_view()
        self._build_study_view()
        self._build_memory_view()
        self._build_tools_view()
        self._build_remote_view()
        self._build_settings_view()

        self._switch_nav("hud")
        self._apply_view_mode_ui()
        self._bind_task_queue_listener()
        # ── Global Shortcuts ─────────────────────────────────────────────────
        self.root.bind("<F4>",        lambda e: self._toggle_mute())
        self.root.bind("<Control-m>", lambda e: self._toggle_mute())
        self.root.bind("<Escape>",    lambda e: self._esc_action())
        self.root.bind("<F5>",        lambda e: self._toggle_pause())
        self.root.bind("<F6>",        lambda e: self._toggle_webcam_ui())
        self.root.bind("<F7>",        lambda e: self._quick_screen_vision())
        self.root.bind("<Control-Shift-V>", lambda e: self._quick_screen_vision())
        self.root.bind("<Alt-space>", lambda e: self._open_command_palette())
        self.root.bind("<F11>",       lambda e: self._toggle_fullscreen())
        self.root.bind("<Control-f>", lambda e: self._toggle_fullscreen())

        self._auth_gate_locked = False
        self._api_key_ready = has_gemini_api_key()
        if not self._api_key_ready:
            self._show_setup_ui()

        # Açılışta giriş yapılmamışsa sohbeti gizleyip YALNIZCA tam pencere Giriş / Hesap Oluştur ekranını göster
        self._ensure_startup_account_gate()
        if str(get_app_config_value("desktop_pin_hash", "") or "").strip():
            self.root.after(250, self._show_pin_lock_overlay)

        self._sync_sound_state()
        self._kick_brief_refresh()
        threading.Thread(target=self._update_stats, daemon=True).start()

        self.root.update_idletasks()
        self._animate()
        self.root.deiconify()
        self._fullscreen = True
        self._enter_fullscreen()
        self._tray_icon = None
        self._quick_palette_win = None
        self._task_queue_popup = None
        self.root.protocol("WM_DELETE_WINDOW", self._hide_to_tray)
        self.root.bind("<Alt-space>", lambda _e: self._open_quick_command_palette())
        self._init_system_tray()
        self._register_global_alt_space()

    # ── Helpers ──────────────────────────────────────────────────────────────
    @staticmethod
    def _ac(r: float, g: float, b: float, a: float) -> str:
        f = max(0.0, min(1.0, a / 255.0))
        # Blend against C_PANEL (#0A0C10 = 10, 12, 16)
        rr = int(10 + (r - 10) * f)
        gg = int(12 + (g - 12) * f)
        bb = int(16 + (b - 16) * f)
        return f"#{max(0, min(255, rr)):02x}{max(0, min(255, gg)):02x}{max(0, min(255, bb)):02x}"

    def _effective_state(self) -> str:
        if self.paused:
            return "PAUSED"
        if self.muted and self._vorion_state == "LISTENING":
            return "MUTED"
        return self._vorion_state

    def _load_voice(self) -> str:
        try:
            return str(load_app_config().get("voice", "Charon") or "Charon")
        except Exception:
            return "Charon"

    @staticmethod
    def _tr_date_str() -> str:
        lt = time.localtime()
        return f"{TR_DAYS[lt.tm_wday]} · {lt.tm_mday} {TR_MONTHS[lt.tm_mon]}"

    def _make_card(self, parent, padx=14, pady=12):
        outer = tk.Frame(parent, bg=C_CARD, highlightbackground=C_BORDER, highlightthickness=1)
        inner = tk.Frame(outer, bg=C_CARD)
        inner.pack(fill="both", expand=True, padx=padx, pady=pady)
        return outer, inner

    # ── 3-Zone Top Header + Sessiz Güncelleme Bannerı ────────────────────────
    def _build_header(self):
        # İnce Otomatik Güncelleme Bildirim Çubuğu (yeni sürüm yoksa gizli)
        self._update_banner = tk.Frame(self.root, bg=C_PRI, height=30)
        self._update_banner_lbl = tk.Label(
            self._update_banner, text="", fg="#050608", bg=C_PRI, font=font_body_bold(9),
        )
        self._update_banner_lbl.pack(side="left", padx=(18, 8))
        self._update_banner_dl = tk.Button(
            self._update_banner, text="⬇ İndir", command=self._open_update_download,
            fg=C_PRI, bg="#050608", activeforeground=C_GOLD, activebackground="#171B24",
            font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=10, pady=2,
        )
        self._update_banner_dl.pack(side="left", pady=3)
        tk.Button(
            self._update_banner, text="✕", command=self._update_banner.pack_forget,
            fg="#050608", bg=C_PRI, activeforeground="#050608", activebackground=C_GOLD,
            font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=10,
        ).pack(side="right")
        self._pending_update_url = ""

        hdr = tk.Frame(self.root, bg=C_BG, height=56)
        hdr.pack(fill="x", side="top")
        hdr.pack_propagate(False)
        self._hdr_frame = hdr

        # Bottom divider
        self._hdr_div = tk.Frame(self.root, bg=C_BORDER, height=1)
        self._hdr_div.pack(fill="x", side="top")

        # Zone 1: Wordmark + Version Badge
        left = tk.Frame(hdr, bg=C_BG)
        left.pack(side="left", padx=(18, 0), fill="y")
        brand = tk.Button(
            left, text=SYSTEM_NAME, command=lambda: self._switch_nav("hud"),
            fg=C_TEXT, bg=C_BG, activeforeground=C_PRI, activebackground=C_BG,
            font=font_display(13), borderwidth=0, cursor="hand2",
        )
        brand.pack(side="left", pady=12)
        try:
            from core.auto_updater import APP_VERSION as _UI_VER
        except Exception:
            _UI_VER = "4.4"
        self._top_ver_lbl = tk.Label(
            left, text=f"v{_UI_VER}",
            fg=C_PRI, bg=C_CARD, font=font_body_bold(8),
            padx=6, pady=2, highlightthickness=1, highlightbackground=C_BORDER,
        )
        self._top_ver_lbl.pack(side="left", padx=(6, 0), pady=17)

        # Zone 3: v4.1 Klasik Sağ Üst Bar (Kuyruk · Gizle · Mikrofon · Komuta · Gizli · Tema · Tam Ekran · Kapat)
        right = tk.Frame(hdr, bg=C_BG)
        right.pack(side="right", padx=(0, 14), fill="y")

        self._top_close_btn = tk.Button(
            right, text="⏻", command=self._shutdown,
            fg=C_RED, bg="#160B0E", activeforeground="#FFFFFF", activebackground=C_RED,
            font=font_body_bold(10), borderwidth=0, cursor="hand2",
            highlightthickness=1, highlightbackground="#3B1A22", width=3,
        )
        self._top_close_btn.pack(side="right", padx=(6, 0), pady=12)

        self._top_fs_btn = tk.Button(
            right, text="⛶", command=self._toggle_fullscreen,
            fg=C_SUBTEXT, bg=C_CARD, activeforeground=C_PRI, activebackground=C_HOVER,
            font=font_body_bold(10), borderwidth=0, cursor="hand2",
            highlightthickness=1, highlightbackground=C_BORDER, width=3,
        )
        self._top_fs_btn.pack(side="right", padx=(6, 0), pady=12)

        self._theme_top_btn = tk.Button(
            right, text="🎨", command=self._open_theme_menu,
            fg=C_SUBTEXT, bg=C_CARD, activeforeground=C_PRI, activebackground=C_HOVER,
            font=font_body_bold(10), borderwidth=0, cursor="hand2",
            highlightthickness=1, highlightbackground=C_BORDER, width=3,
        )
        self._theme_top_btn.pack(side="right", padx=(6, 0), pady=12)

        self._eph_top_btn = tk.Button(
            right, text="🕶", command=self._toggle_ephemeral_mode,
            fg=C_SUBTEXT, bg=C_CARD, activeforeground=C_PRI, activebackground=C_HOVER,
            font=font_body_bold(10), borderwidth=0, cursor="hand2",
            highlightthickness=1, highlightbackground=C_BORDER, width=3,
        )
        self._eph_top_btn.pack(side="right", padx=(6, 0), pady=12)

        self._view_mode_btn = tk.Button(
            right, text="🎛 Komuta" if self._zen_mode else "✨ Sade",
            command=self._toggle_view_mode,
            fg=C_PRI, bg=C_CARD, activeforeground=C_GOLD, activebackground=C_HOVER,
            font=font_body_bold(8), borderwidth=0, cursor="hand2",
            highlightthickness=1, highlightbackground=C_BORDER, padx=10, pady=5,
        )
        self._view_mode_btn.pack(side="right", padx=(6, 0), pady=12)

        self._top_mic_btn = tk.Button(
            right, text="●  Mikrofon Açık", command=self._toggle_mute,
            fg="#050608", bg=C_PRI, activeforeground="#050608", activebackground=C_GOLD,
            font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=12, pady=5,
        )
        self._top_mic_btn.pack(side="right", padx=(6, 0), pady=12)

        tk.Button(
            right, text="—  Gizle", command=self._hide_to_tray,
            fg=C_SUBTEXT, bg=C_PANEL, activeforeground=C_PRI, activebackground=C_HOVER,
            font=font_body_bold(8), borderwidth=0, cursor="hand2",
            highlightthickness=1, highlightbackground=C_BORDER, padx=10, pady=5,
        ).pack(side="right", padx=(6, 0), pady=12)

        self._bg_task_lbl = tk.Button(
            right, text="⏳ Kuyruk", command=self._open_task_queue_popover,
            fg=C_GOLD, bg=C_PANEL, activeforeground=C_PRI, activebackground=C_HOVER,
            font=font_body_bold(8), borderwidth=0, cursor="hand2",
            highlightthickness=1, highlightbackground=C_BORDER, padx=8, pady=5,
        )
        self._bg_task_lbl.pack(side="right", padx=(6, 0), pady=12)

        # Zone 2: Center Navigation Links (packed so it never overlaps/clips Kuyruk)
        center = tk.Frame(hdr, bg=C_BG)
        center.pack(side="left", padx=(14, 6), fill="y")

        self._nav_btns: dict[str, tuple[tk.Button, tk.Frame]] = {}
        nav_items = [
            ("hud",      "Ana Ekran"),
            ("study",    "Ders & Notlar"),
            ("memory",   "Hafıza & Kasa"),
            ("tools",    "Araçlar"),
            ("remote",   "Mobil Erişim"),
            ("settings", "Ayarlar"),
        ]
        for nav_id, label in nav_items:
            wrap = tk.Frame(center, bg=C_BG)
            wrap.pack(side="left", padx=5)
            btn = tk.Button(
                wrap, text=label, command=lambda nid=nav_id: self._switch_nav(nid),
                fg=C_SUBTEXT, bg=C_BG, activeforeground=C_PRI, activebackground=C_BG,
                font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=4, pady=13,
            )
            btn.pack(side="top")
            bar = tk.Frame(wrap, bg=C_BG, height=2)
            bar.pack(fill="x", side="bottom")
            self._nav_btns[nav_id] = (btn, bar)

    def _switch_nav(self, nav_id: str):
        self._active_nav = nav_id
        # Açık açılır pencereleri (tema / menü) sekme değişiminde güvenle kapat
        for attr in ("_theme_popup_win", "_three_dots_popup", "_plus_popup"):
            pop = getattr(self, attr, None)
            if pop is not None:
                try:
                    if pop.winfo_exists():
                        pop.destroy()
                except Exception:
                    pass
                setattr(self, attr, None)
        for nid, (btn, bar) in self._nav_btns.items():
            active = (nid == nav_id)
            try:
                btn.configure(fg=C_PRI if active else C_SUBTEXT)
                bar.configure(bg=C_PRI if active else C_BG)
            except Exception:
                pass
        for vid, frame in self._views.items():
            try:
                if vid == nav_id:
                    frame.pack(fill="both", expand=True)
                else:
                    frame.pack_forget()
            except Exception:
                pass
        if nav_id == "study":
            self._refresh_study_sidebar()
        elif nav_id == "memory":
            self._refresh_memory_lists()
        elif nav_id == "settings":
            self._refresh_settings_status()
            self._render_debug_logs()

    def _refresh_top_bar_buttons(self):
        if self.muted:
            self._top_mic_btn.configure(
                text="✕  Mikrofon Kapalı", fg=C_RED, bg="#1B0D10",
                activeforeground="#FFFFFF", activebackground=C_RED,
                highlightthickness=1, highlightbackground="#5C1D28",
            )
        else:
            self._top_mic_btn.configure(
                text="●  Mikrofon Açık", fg="#050608", bg=C_PRI,
                activeforeground="#050608", activebackground=C_GOLD,
                highlightthickness=0,
            )
        if hasattr(self, "_cam_dock_btn"):
            if self._webcam_active:
                self._cam_dock_btn.configure(
                    text="📷  Kamerayı Kapat (F6)", fg=C_GREEN, bg="#0E1E14",
                    highlightbackground="#22C55E",
                )
            else:
                self._cam_dock_btn.configure(
                    text="📷  Kamera Akışı (F6)", fg=C_TEXT, bg=C_CARD,
                    highlightbackground=C_BORDER,
                )

    # ── VIEW 1: ANA EKRAN (Claude/Gemini Sade Zen ↔ Komuta Merkezi HUD) ──────
    def _build_hud_view(self):
        root_v = tk.Frame(self._content_host, bg=C_BG)
        self._views["hud"] = root_v

        # Bottom Command Bar (Komuta Merkezi görünümünde gösterilir)
        self._build_bottom_command_bar(root_v)

        # ── v4.1 KLASİK ORTALANMIŞ SADE GÖRÜNÜM (ZEN — VARSAYILAN) ──────────
        self._zen_stage = tk.Frame(root_v, bg=C_BG)
        self._active_session_id = ""
        self._pending_attachments: list[dict] = []
        self._editing_msg_id: str | None = None
        self._last_user_prompt: str = ""
        self._last_sys_log_line: str = ""
        self._chat_sidebar_visible = False
        self._ai_activity_active = False
        self._ai_activity_angle = 0.0
        self._ai_activity_after_id = None
        self._three_dots_popup = None
        self._theme_popup_win = None

        zen_center = tk.Frame(self._zen_stage, bg=C_BG)
        zen_center.pack(fill="both", expand=True, padx=40, pady=(14, 18))

        zen_col = tk.Frame(zen_center, bg=C_BG, width=860)
        zen_col.pack(fill="y", expand=True)
        zen_col.pack_propagate(False)
        self._zen_col = zen_col

        def _resize_zen_col(ev):
            try:
                if not zen_col.winfo_exists():
                    return
                target_w = min(860, max(540, ev.width - 48))
                if abs(zen_col.winfo_width() - target_w) > 8:
                    zen_col.configure(width=target_w)
            except Exception:
                pass
        zen_center.bind("<Configure>", _resize_zen_col)

        # Karşılama & Durum Satırı (v4.1 temiz, çerçevesiz tasarım)
        z_hero = tk.Frame(zen_col, bg=C_BG)
        z_hero.pack(fill="x", pady=(6, 10))
        self._zen_greet_lbl = tk.Label(
            z_hero, text="✦  Merhaba, bugün ne yapalım?",
            fg=C_TEXT, bg=C_BG, font=font_display(20), anchor="w",
        )
        self._zen_greet_lbl.pack(side="left")
        self._zen_state_pill = tk.Label(
            z_hero, text="● Dinliyor", fg=C_PRI, bg=C_BG, font=font_body_bold(9),
        )
        self._zen_state_pill.pack(side="right", pady=(6, 0))

        self._expert_chip_btns: dict[str, tk.Button] = {}
        self._lang_coach_var = tk.StringVar(value=self._lang_coach_target)
        self._lang_coach_menu = tk.OptionMenu(
            zen_col, self._lang_coach_var,
            "İngilizce", "Almanca", "Fransızca", "İspanyolca", "Japonca",
            command=self._on_lang_coach_change,
        )

        zen_input_outer = tk.Frame(zen_col, bg=C_BG)
        zen_input_outer.pack(side="bottom", fill="x", pady=(8, 0))

        # Dinamik V.O.R.I.O.N İşlem Sembolü (Yörünge Çekirdeği + Canlı Durum Metni)
        self._ai_activity_frame = tk.Frame(zen_input_outer, bg=C_BG)
        self._ai_activity_canvas = tk.Canvas(
            self._ai_activity_frame, width=30, height=30, bg=C_BG, highlightthickness=0,
        )
        self._ai_activity_canvas.pack(side="left", padx=(4, 8))
        self._ai_activity_lbl = tk.Label(
            self._ai_activity_frame, text="V.O.R.I.O.N düşünüyor...",
            fg=C_PRI, bg=C_BG, font=font_body_bold(9),
        )
        self._ai_activity_lbl.pack(side="left")

        self._chat_edit_bar = tk.Frame(zen_input_outer, bg=C_CARD, highlightbackground=C_PRI, highlightthickness=1)
        self._chat_edit_lbl = tk.Label(
            self._chat_edit_bar, text="✏️ Mesaj düzenleniyor — Enter ile tekrar gönder",
            fg=C_PRI, bg=C_CARD, font=font_body_bold(8),
        )
        self._chat_edit_lbl.pack(side="left", padx=10, pady=4)
        tk.Button(
            self._chat_edit_bar, text="✕ İptal", command=self._cancel_edit_message,
            fg=C_SUBTEXT, bg=C_PANEL, font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=8, pady=2,
        ).pack(side="right", padx=6, pady=3)

        self._chat_attach_strip = tk.Frame(zen_input_outer, bg=C_BG)

        self._briefing_bar = tk.Frame(zen_input_outer, bg=C_PANEL, highlightbackground=C_PRI, highlightthickness=1)
        self._briefing_lbl = tk.Label(self._briefing_bar, text="🎧 Sesli Özet hazır", fg=C_PRI, bg=C_PANEL, font=font_body_bold(8))
        self._briefing_lbl.pack(side="left", padx=10, pady=5)
        tk.Button(
            self._briefing_bar, text="⏹ Durdur", command=self._stop_audio_briefing,
            fg=C_RED, bg=C_CARD, font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=8, pady=3,
        ).pack(side="right", padx=(4, 8), pady=4)
        self._briefing_rate_btn = tk.Button(
            self._briefing_bar, text="1x", command=self._cycle_briefing_rate,
            fg=C_PRI, bg=C_CARD, font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=8, pady=3,
        )
        self._briefing_rate_btn.pack(side="right", padx=4, pady=4)

        pill = tk.Frame(zen_input_outer, bg=C_PANEL, highlightbackground=C_BORDER, highlightthickness=1, padx=4, pady=3)
        pill.pack(fill="x", pady=(4, 0))
        self._zen_pill = pill

        self._zen_plus_btn = tk.Button(
            pill, text="+", command=lambda: self._open_plus_popover(self._zen_plus_btn),
            fg=C_PRI, bg=C_CARD, activeforeground="#050608", activebackground=C_PRI,
            font=font_display(14), borderwidth=0, cursor="hand2", width=3,
        )
        self._zen_plus_btn.pack(side="left", padx=(6, 4), pady=5)

        self._zen_attach_btn = tk.Button(
            pill, text="📎", command=self._attach_chat_files,
            fg=C_SUBTEXT, bg=C_PANEL, activeforeground=C_PRI, activebackground=C_HOVER,
            font=font_body_bold(11), borderwidth=0, cursor="hand2", padx=6, pady=4,
        )
        self._zen_attach_btn.pack(side="left", padx=(0, 4), pady=5)

        self._zen_send_btn = tk.Button(
            pill, text="↑", command=self._on_zen_submit,
            fg="#050608", bg=C_PRI, activeforeground="#050608", activebackground=C_GOLD,
            font=font_display(13), borderwidth=0, cursor="hand2", padx=13, pady=4,
        )
        self._zen_send_btn.pack(side="right", padx=(6, 6), pady=5)

        self._zen_placeholder = "V.O.R.I.O.N'a sor, resim/PDF ekle veya Ctrl+V ile yapıştır..."
        self._zen_input_var = tk.StringVar()
        self._zen_entry = tk.Text(
            pill, height=1, fg=C_SUBTEXT, bg=C_PANEL, insertbackground=C_PRI,
            borderwidth=0, highlightthickness=0, wrap="word", font=font_body(11),
            padx=6, pady=7, undo=True,
        )
        self._zen_entry.pack(side="left", fill="both", expand=True, padx=2)
        self._zen_entry.insert("1.0", self._zen_placeholder)
        self._zen_entry.bind("<FocusIn>", self._on_zen_focus_in)
        self._zen_entry.bind("<FocusOut>", self._on_zen_focus_out)
        self._zen_entry.bind("<Return>", self._on_zen_return_key)
        self._zen_entry.bind("<KP_Enter>", self._on_zen_return_key)
        self._zen_entry.bind("<Control-v>", self._on_zen_paste)
        self._zen_entry.bind("<Control-V>", self._on_zen_paste)
        self._zen_entry.bind("<KeyRelease>", self._auto_resize_zen_entry)

        zen_chat_wrap = tk.Frame(zen_col, bg=C_BG)
        zen_chat_wrap.pack(fill="both", expand=True)
        zen_scroll = tk.Scrollbar(
            zen_chat_wrap, orient="vertical", bg=C_HOVER, troughcolor=C_BG,
            activebackground=C_PRI, highlightthickness=0, borderwidth=0, width=7,
        )
        self._zen_chat_text = tk.Text(
            zen_chat_wrap, fg=C_TEXT, bg=C_BG, insertbackground=C_PRI,
            borderwidth=0, highlightthickness=0, wrap="word",
            font=font_body(10), padx=8, pady=8, spacing1=3, spacing3=4,
            yscrollcommand=zen_scroll.set,
        )
        zen_scroll.configure(command=self._zen_chat_text.yview)
        zen_scroll.pack(side="right", fill="y")
        self._zen_chat_text.pack(side="left", fill="both", expand=True)
        self._configure_zen_chat_tags()
        self._zen_chat_text.configure(state="disabled")
        self.root.after(200, self._init_chat_sessions_ui)

        # ── KOMUTA MERKEZİ (SERBEST SOLA/SAĞA/YUKARI/AŞAĞI SÜRÜKLE-BIRAK HUD) ─
        grid = tk.Frame(root_v, bg=C_BG)
        self._cmd_grid = grid
        grid.grid_columnconfigure(0, minsize=316, weight=0)
        grid.grid_columnconfigure(1, weight=1)
        grid.grid_columnconfigure(2, minsize=356, weight=0)

        # Üst Komuta Düzen Çubuğu (Düzeni Sıfırla + Sürükleme İpucu)
        lw_bar = tk.Frame(grid, bg=C_BG)
        lw_bar.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 8))
        tk.Label(
            lw_bar, text="Komuta Paneli  ·  Kartları ⠿ tutamacıyla sola, sağa, yukarı veya aşağı serbestçe sürükle",
            fg=C_SUBTEXT, bg=C_BG, font=font_body_bold(8),
        ).pack(side="left")
        tk.Button(
            lw_bar, text="↺ Düzeni Sıfırla", command=self._reset_left_widgets,
            fg=C_PRI, bg=C_PANEL, activeforeground="#050608", activebackground=C_PRI,
            font=font_body_bold(8), borderwidth=0, cursor="hand2",
            highlightthickness=1, highlightbackground=C_BORDER, padx=10, pady=3,
        ).pack(side="right")

        # Görsel Yer Tutucu (Drop Indicator — sürükleme sırasında aktif hedefi gösterir)
        self._drop_indicator = tk.Frame(grid, bg=C_PRI, height=4)

        # 1. Yerel Zaman Card (ortak parent: grid -> sol/sağ sütuna serbest taşınır!)
        self._card_time, t_in = self._make_card(grid, padx=14, pady=10)
        self._attach_widget_order_bar(t_in, "time", "Yerel Zaman")
        t_row = tk.Frame(t_in, bg=C_CARD)
        t_row.pack(fill="x", pady=(4, 0))
        self._clock_canvas = tk.Canvas(t_row, width=74, height=74, bg=C_CARD, highlightthickness=0)
        self._clock_canvas.pack(side="left", padx=(0, 12))
        t_txt = tk.Frame(t_row, bg=C_CARD)
        t_txt.pack(side="left", fill="both", expand=True)
        self._date_lbl = tk.Label(t_txt, text=self._tr_date_str(), fg=C_TEXT, bg=C_CARD, font=font_display(11), anchor="w")
        self._date_lbl.pack(fill="x", pady=(6, 2))
        self._uptime_lbl = tk.Label(t_txt, text="Oturum · 00:00:00", fg=C_SUBTEXT, bg=C_CARD, font=font_body(8), anchor="w")
        self._uptime_lbl.pack(fill="x")

        # 2. Sistem Durumu Card (Sadece Masaüstü)
        self._card_sys, s_in = self._make_card(grid, padx=14, pady=10)
        s_hdr = self._attach_widget_order_bar(s_in, "sys", "Sistem Durumu")
        tk.Button(
            s_hdr, text="↻", command=self._manual_refresh_stats,
            fg=C_SUBTEXT, bg=C_CARD, activeforeground=C_PRI, activebackground=C_HOVER,
            font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=4,
        ).pack(side="right", padx=(0, 4))

        s_body = tk.Frame(s_in, bg=C_CARD)
        s_body.pack(fill="x", pady=(6, 0))
        self._cpu_canvas = tk.Canvas(s_body, width=70, height=70, bg=C_CARD, highlightthickness=0)
        self._cpu_canvas.pack(side="left", padx=(0, 12))

        bars = tk.Frame(s_body, bg=C_CARD)
        bars.pack(side="left", fill="both", expand=True)
        self._ram_lbl = self._build_stat_bar(bars, "RAM", C_PRI)
        self._disk_lbl = self._build_stat_bar(bars, "Disk", C_SUBTEXT)

        batt_row = tk.Frame(bars, bg=C_CARD)
        batt_row.pack(fill="x", pady=(4, 0))
        tk.Label(batt_row, text="Pil", fg=C_SUBTEXT, bg=C_CARD, font=font_body(8)).pack(side="left")
        self._batt_lbl = tk.Label(batt_row, text="%100", fg=C_GREEN, bg=C_CARD, font=font_body_bold(8))
        self._batt_lbl.pack(side="right")

        net_row = tk.Frame(s_in, bg=C_CARD)
        net_row.pack(fill="x", pady=(6, 0))
        tk.Frame(net_row, bg=C_DIVIDER, height=1).pack(fill="x", pady=(0, 5))
        self._net_lbl = tk.Label(net_row, text="Ağ  ↓ 0 KB/s   ↑ 0 KB/s", fg=C_SUBTEXT, bg=C_CARD, font=font_body(8), anchor="w")
        self._net_lbl.pack(fill="x")

        # 3. Zamanlayıcı & Tam Esnek Pomodoro Card
        self._card_timer, tm_in = self._make_card(grid, padx=14, pady=10)
        tm_hdr = self._attach_widget_order_bar(tm_in, "timer", "Zamanlayıcı & Pomodoro")
        tk.Button(
            tm_hdr, text="↺ Sıfırla", command=self._reset_timer,
            fg=C_SUBTEXT, bg=C_CARD, activeforeground=C_RED, activebackground=C_HOVER,
            font=font_body(8), borderwidth=0, cursor="hand2",
        ).pack(side="right", padx=(0, 4))

        tm_body = tk.Frame(tm_in, bg=C_CARD)
        tm_body.pack(fill="x", pady=(6, 0))
        self._timer_canvas = tk.Canvas(tm_body, width=70, height=70, bg=C_CARD, highlightthickness=0)
        self._timer_canvas.pack(side="left", padx=(0, 10))

        tm_btns = tk.Frame(tm_body, bg=C_CARD)
        tm_btns.pack(side="left", fill="both", expand=True)
        row_p = tk.Frame(tm_btns, bg=C_CARD)
        row_p.pack(fill="x", pady=(0, 5))
        for idx, (lbl, secs) in enumerate((("1 dk", 60), ("5 dk", 300), ("15 dk", 900))):
            b = tk.Button(
                row_p, text=lbl, command=lambda s=secs: self._start_countdown(s),
                fg=C_TEXT, bg=C_PANEL, activeforeground="#050608", activebackground=C_PRI,
                font=font_body_bold(8), borderwidth=0, cursor="hand2",
                highlightthickness=1, highlightbackground=C_BORDER, pady=3,
            )
            b.pack(side="left", fill="x", expand=True, padx=(0, 4) if idx < 2 else 0)

        # Tam Esnek Pomodoro Özel Dakika Girişi (kullanıcı kaç dk isterse!)
        pom_row = tk.Frame(tm_btns, bg=C_CARD)
        pom_row.pack(fill="x", pady=(0, 5))
        self._custom_pom_var = tk.StringVar(value="25")
        tk.Entry(
            pom_row, textvariable=self._custom_pom_var, width=5, justify="center",
            fg=C_TEXT, bg=C_PANEL, insertbackground=C_PRI, font=font_body_bold(8),
            borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER,
        ).pack(side="left", ipady=3, padx=(0, 4))
        tk.Label(pom_row, text="dk", fg=C_SUBTEXT, bg=C_CARD, font=font_body(8)).pack(side="left", padx=(0, 5))
        tk.Button(
            pom_row, text="🍅 Başlat", command=self._start_custom_pomodoro,
            fg="#050608", bg=C_PRI, activeforeground="#050608", activebackground=C_GOLD,
            font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=8, pady=3,
        ).pack(side="left", fill="x", expand=True)

        self._tbtn_sw = tk.Button(
            tm_btns, text="Kronometre Başlat", command=self._toggle_stopwatch,
            fg=C_SUBTEXT, bg=C_PANEL, activeforeground=C_TEXT, activebackground=C_HOVER,
            font=font_body_bold(8), borderwidth=0, cursor="hand2",
            highlightthickness=1, highlightbackground=C_BORDER, pady=4,
        )
        self._tbtn_sw.pack(fill="x")
        self._timer_status_lbl = tk.Label(
            tm_in, text="", fg=C_SUBTEXT, bg=C_CARD, font=font_body(8), anchor="w",
        )
        self._timer_status_lbl.pack(fill="x", pady=(4, 0))

        # 4. Hızlı Notlar Card
        self._card_notes, n_in = self._make_card(grid, padx=14, pady=10)
        n_hdr = self._attach_widget_order_bar(n_in, "notes", "Hızlı Notlar")
        self._notes_count_lbl = tk.Label(n_hdr, text="0 kayıt", fg=C_SUBTEXT, bg=C_CARD, font=font_body(8))
        self._notes_count_lbl.pack(side="right", padx=(0, 4))

        n_form = tk.Frame(n_in, bg=C_CARD)
        n_form.pack(fill="x", pady=(8, 8))
        self._note_var = tk.StringVar()
        self._note_entry = tk.Entry(
            n_form, textvariable=self._note_var,
            fg=C_MID, bg=C_PANEL, insertbackground=C_PRI,
            borderwidth=0, font=font_body(9),
            highlightthickness=1, highlightbackground=C_BORDER, highlightcolor=C_PRI,
        )
        self._note_entry.pack(side="left", fill="x", expand=True, ipady=4, padx=(0, 6))
        self._note_entry.insert(0, "Not ekle...")
        self._note_entry.bind("<FocusIn>", self._on_note_focus_in)
        self._note_entry.bind("<FocusOut>", self._on_note_focus_out)
        self._note_entry.bind("<Return>", self._on_note_submit)
        tk.Button(
            n_form, text="+", command=self._on_note_submit,
            fg=C_PRI, bg=C_PANEL, activeforeground="#050608", activebackground=C_PRI,
            font=font_body_bold(10), borderwidth=0, cursor="hand2",
            highlightthickness=1, highlightbackground=C_BORDER, width=3,
        ).pack(side="right", ipady=1)

        self._notes_list_frame = tk.Frame(n_in, bg=C_CARD)
        self._notes_list_frame.pack(fill="both", expand=True)
        self._render_quick_notes()

        # ── CENTER STAGE ─────────────────────────────────────────────────────
        center_card = tk.Frame(grid, bg=C_PANEL, highlightbackground=C_BORDER, highlightthickness=1)
        center_card.grid(row=1, column=1, rowspan=8, sticky="nsew", padx=14)
        self._center_card = center_card

        # Optional Webcam Preview Container (hidden by default)
        self._cam_container = tk.Frame(center_card, bg=C_BG, highlightbackground=C_BORDER, highlightthickness=1)
        cam_hdr = tk.Frame(self._cam_container, bg=C_BG)
        cam_hdr.pack(fill="x", padx=10, pady=(6, 4))
        tk.Label(cam_hdr, text="Kamera Canlı Akışı · F6", fg=C_PRI, bg=C_BG, font=font_body_bold(8)).pack(side="left")
        tk.Button(
            cam_hdr, text="✕ Kapat", command=self._toggle_webcam_ui,
            fg=C_SUBTEXT, bg=C_BG, activeforeground=C_RED, activebackground=C_BG,
            font=font_body_bold(8), borderwidth=0, cursor="hand2",
        ).pack(side="right")
        self._cam_label = tk.Label(self._cam_container, bg="#080A0F")
        self._cam_label.pack(fill="both", expand=True, padx=6, pady=(0, 6))

        # Action Dock + Quick Prompts (bottom of center card)
        dock_wrap = tk.Frame(center_card, bg=C_PANEL)
        dock_wrap.pack(side="bottom", fill="x", padx=18, pady=(0, 14))
        tk.Frame(dock_wrap, bg=C_DIVIDER, height=1).pack(fill="x", pady=(0, 12))

        dock_btns = tk.Frame(dock_wrap, bg=C_PANEL)
        dock_btns.pack()
        dock_style = dict(
            fg=C_TEXT, bg=C_CARD, activeforeground=C_PRI, activebackground=C_HOVER,
            font=font_body_bold(9), borderwidth=0, cursor="hand2",
            highlightthickness=1, highlightbackground=C_BORDER, padx=12, pady=6,
        )
        self._pause_btn = tk.Button(dock_btns, text="⏸  Duraklat (F5)", command=self._toggle_pause, **dock_style)
        self._pause_btn.pack(side="left", padx=4)

        self._cam_dock_btn = tk.Button(dock_btns, text="📷  Kamera Akışı (F6)", command=self._toggle_webcam_ui, **dock_style)
        self._cam_dock_btn.pack(side="left", padx=4)

        self._screen_dock_btn = tk.Button(
            dock_btns, text="🖥  Ekranı Analiz Et",
            command=lambda: self._send_quick_command("Ekranımı analiz et, şu an ekranda ne görüyorsun?"),
            **dock_style,
        )
        self._screen_dock_btn.pack(side="left", padx=4)

        self._stop_dock_btn = tk.Button(
            dock_btns, text="⏹  Sesi Kes", command=self._stop_speaking_click,
            fg=C_GOLD, bg="#18140C", activeforeground="#050608", activebackground=C_GOLD,
            font=font_body_bold(9), borderwidth=0, cursor="hand2",
            highlightthickness=1, highlightbackground="#3A2D14", padx=12, pady=6,
        )
        self._stop_dock_btn.pack(side="left", padx=4)

        # Quick Turkish Prompt Links
        prompts_row = tk.Frame(dock_wrap, bg=C_PANEL)
        prompts_row.pack(pady=(10, 0))
        for idx, (label, payload) in enumerate(QUICK_PROMPTS):
            tk.Button(
                prompts_row, text=label,
                command=lambda p=payload: self._handle_quick_prompt(p),
                fg=C_SUBTEXT, bg=C_PANEL, activeforeground=C_PRI, activebackground=C_PANEL,
                font=font_body(8), borderwidth=0, cursor="hand2", padx=6, pady=2,
            ).pack(side="left")
            if idx < len(QUICK_PROMPTS) - 1:
                tk.Label(prompts_row, text="·", fg=C_MID, bg=C_PANEL, font=font_body(8)).pack(side="left")

        # Center Orb & State Readout
        orb_stage = tk.Frame(center_card, bg=C_PANEL)
        orb_stage.pack(fill="both", expand=True)
        orb_inner = tk.Frame(orb_stage, bg=C_PANEL)
        orb_inner.place(relx=0.5, rely=0.5, anchor="center")

        self._orb_canvas = tk.Canvas(orb_inner, width=296, height=296, bg=C_PANEL, highlightthickness=0, cursor="hand2")
        self._orb_canvas.pack()
        self._orb_canvas.bind("<Button-1>", lambda _e: self._toggle_pause())

        state_row = tk.Frame(orb_inner, bg=C_PANEL)
        state_row.pack(pady=(10, 0))
        self._state_main_lbl = tk.Label(state_row, text="Bağlanıyor", fg=C_GOLD, bg=C_PANEL, font=font_display(13))
        self._state_main_lbl.pack(side="left")
        tk.Label(state_row, text="  ·  ", fg=C_MID, bg=C_PANEL, font=font_body(9)).pack(side="left")
        self._voice_badge_lbl = tk.Label(state_row, text=f"Ses: {voice_display_name(self._current_voice)}", fg=C_SUBTEXT, bg=C_PANEL, font=font_body(9))
        self._voice_badge_lbl.pack(side="left")

        self._state_desc_lbl = tk.Label(
            orb_inner, text=STATE_DESC["INITIALISING"],
            fg=C_SUBTEXT, bg=C_PANEL, font=font_body(9),
        )
        self._state_desc_lbl.pack(pady=(4, 0))

        # ── RIGHT COLUMN CARDS (ortak parent: grid -> sola/sağa serbest taşınır!) ─
        # 1. Weather Card (Şehir adı yalnızca sol tarafta; sağda sade şehir seçici ve yenile)
        self._card_weather, w_in = self._make_card(grid, padx=14, pady=10)
        self._attach_widget_order_bar(w_in, "weather", "Hava Durumu")
        w_top = tk.Frame(w_in, bg=C_CARD)
        w_top.pack(fill="x", pady=(4, 0))
        self._w_temp_lbl = tk.Label(w_top, text="--°", fg=C_TEXT, bg=C_CARD, font=font_display(22))
        self._w_temp_lbl.pack(side="left", padx=(0, 10))
        w_mid = tk.Frame(w_top, bg=C_CARD)
        w_mid.pack(side="left", fill="x", expand=True)
        self._w_city_lbl = tk.Label(
            w_mid, text=self._weather_card["city"], fg=C_PRI, bg=C_CARD,
            font=font_display(11), anchor="w", cursor="hand2",
        )
        self._w_city_lbl.pack(fill="x")
        self._w_city_lbl.bind("<Button-1>", lambda _e: self._open_city_picker_modal())
        self._w_cond_lbl = tk.Label(w_mid, text=self._weather_card["condition"], fg=C_SUBTEXT, bg=C_CARD, font=font_body(8), anchor="w")
        self._w_cond_lbl.pack(fill="x")

        w_ctrl = tk.Frame(w_top, bg=C_CARD)
        w_ctrl.pack(side="right")
        self._city_var = tk.StringVar(value=self._weather_card["city"])
        tk.Button(
            w_ctrl, text="✎", command=self._open_city_picker_modal,
            fg=C_PRI, bg=C_PANEL, activeforeground="#050608", activebackground=C_PRI,
            font=font_body_bold(9), borderwidth=0, cursor="hand2",
            highlightthickness=1, highlightbackground=C_BORDER, padx=6, pady=2,
        ).pack(side="left", padx=(0, 4))
        tk.Button(
            w_ctrl, text="↻", command=self._refresh_weather_click,
            fg=C_SUBTEXT, bg=C_CARD, activeforeground=C_PRI, activebackground=C_HOVER,
            font=font_body_bold(10), borderwidth=0, cursor="hand2",
        ).pack(side="left")

        tk.Frame(w_in, bg=C_DIVIDER, height=1).pack(fill="x", pady=(8, 6))
        self._w_details_lbl = tk.Label(w_in, text="Hava verisi güncelleniyor...", fg=C_SUBTEXT, bg=C_CARD, font=font_body(8), anchor="w")
        self._w_details_lbl.pack(fill="x")

        # 2. Takvim & Anımsatıcılar Card
        self._card_sched, sc_in = self._make_card(grid, padx=14, pady=10)
        self._attach_widget_order_bar(sc_in, "sched", "Takvim & Anımsatıcılar")
        sc_tabs = tk.Frame(sc_in, bg=C_PANEL, padx=2, pady=2)
        sc_tabs.pack(anchor="w", pady=(4, 0))
        self._tab_ev_btn = tk.Button(
            sc_tabs, text="Takvim", command=lambda: self._set_schedule_tab("events"),
            fg=C_PRI, bg=C_HOVER, font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=10, pady=3,
        )
        self._tab_ev_btn.pack(side="left")
        self._tab_rem_btn = tk.Button(
            sc_tabs, text="Anımsatıcılar", command=lambda: self._set_schedule_tab("reminders"),
            fg=C_SUBTEXT, bg=C_PANEL, font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=10, pady=3,
        )
        self._tab_rem_btn.pack(side="left", padx=(2, 0))

        self._sched_body = tk.Frame(sc_in, bg=C_CARD)
        self._sched_body.pack(fill="x", pady=(8, 0))
        self._render_schedule_body()

        # 3. Sohbet Akışı Card
        self._card_chat, ch_in = self._make_card(grid, padx=14, pady=10)
        ch_hdr = self._attach_widget_order_bar(ch_in, "chat", "Sohbet Akışı")
        tk.Button(
            ch_hdr, text="Temizle", command=self._clear_chat_log,
            fg=C_SUBTEXT, bg=C_CARD, activeforeground=C_RED, activebackground=C_HOVER,
            font=font_body(8), borderwidth=0, cursor="hand2", padx=4,
        ).pack(side="right", padx=(0, 4))
        self._chat_count_lbl = tk.Label(ch_hdr, text="0 ileti", fg=C_MID, bg=C_CARD, font=font_body(8))
        self._chat_count_lbl.pack(side="right", padx=(0, 6))
        tk.Frame(ch_in, bg=C_DIVIDER, height=1).pack(fill="x", pady=(4, 6))

        self._all_hud_cards = {
            "time": self._card_time,
            "sys": self._card_sys,
            "timer": self._card_timer,
            "notes": self._card_notes,
            "weather": self._card_weather,
            "sched": self._card_sched,
            "chat": self._card_chat,
        }
        self._left_cards_map = self._all_hud_cards
        self._pack_left_widgets()

        log_wrap = tk.Frame(ch_in, bg=C_CARD)
        log_wrap.pack(fill="both", expand=True)
        self._log_scroll = tk.Scrollbar(
            log_wrap, orient="vertical", bg=C_HOVER, troughcolor=C_CARD,
            activebackground=C_PRI, highlightthickness=0, borderwidth=0, width=7,
        )
        self.log_text = tk.Text(
            log_wrap, fg=C_TEXT, bg=C_CARD, insertbackground=C_PRI,
            borderwidth=0, wrap="word", font=font_body(9), padx=4, pady=4,
            yscrollcommand=self._log_scroll.set,
        )
        self._log_scroll.configure(command=self.log_text.yview)
        self._log_scroll.pack(side="right", fill="y")
        self.log_text.pack(side="left", fill="both", expand=True)
        self.log_text.configure(state="disabled")
        self.log_text.tag_config("ts",  foreground=C_MID, font=font_body(8))
        self.log_text.tag_config("you", foreground="#F9FAFB")
        self.log_text.tag_config("ai",  foreground=C_PRI)
        self.log_text.tag_config("sys", foreground=C_GOLD)
        self.log_text.tag_config("err", foreground=C_RED)

    def _build_stat_bar(self, parent, label: str, color: str):
        row = tk.Frame(parent, bg=C_CARD)
        row.pack(fill="x", pady=(0, 5))
        hdr = tk.Frame(row, bg=C_CARD)
        hdr.pack(fill="x")
        tk.Label(hdr, text=label, fg=C_SUBTEXT, bg=C_CARD, font=font_body(8)).pack(side="left")
        val_lbl = tk.Label(hdr, text="%0", fg=C_TEXT, bg=C_CARD, font=font_body_bold(8))
        val_lbl.pack(side="right")
        bar_bg = tk.Canvas(row, height=5, bg=C_BORDER, highlightthickness=0)
        bar_bg.pack(fill="x", pady=(2, 0))
        return (val_lbl, bar_bg, color)

    def _update_stat_bar(self, bundle, pct: float, suffix: str = ""):
        val_lbl, canvas, base_col = bundle
        pct = max(0.0, min(100.0, float(pct)))
        val_lbl.configure(text=f"%{pct:.0f}{suffix}")
        canvas.delete("all")
        w = max(1, canvas.winfo_width())
        col = C_RED if pct >= 85 else base_col
        canvas.create_rectangle(0, 0, int(w * pct / 100.0), 5, fill=col, outline="")

    def _build_bottom_command_bar(self, parent):
        self._cmd_bar_div = tk.Frame(parent, bg=C_BORDER, height=1)
        bar = tk.Frame(parent, bg="#07090D", height=58)
        bar.pack_propagate(False)
        self._cmd_bar_frame = bar

        inner = tk.Frame(bar, bg="#07090D")
        inner.pack(fill="both", expand=True, padx=18, pady=10)

        # Left "+" popover button
        self._cmd_plus_btn = tk.Button(
            inner, text="+", command=lambda: self._open_plus_popover(self._cmd_plus_btn),
            fg=C_PRI, bg=C_CARD, activeforeground="#050608", activebackground=C_PRI,
            font=font_display(13), borderwidth=0, cursor="hand2",
            highlightthickness=1, highlightbackground=C_BORDER, width=3,
        )
        self._cmd_plus_btn.pack(side="left", padx=(0, 8))

        # Right shortcut legend + brand link
        right = tk.Frame(inner, bg="#07090D")
        right.pack(side="right", padx=(14, 0))
        tk.Label(
            right, text="F4 Mikrofon · F5 Duraklat · F6 Kamera · ",
            fg=C_SUBTEXT, bg="#07090D", font=font_body(8),
        ).pack(side="left")
        tk.Button(
            right, text="Vorion Robotics ↗", command=self._open_instagram,
            fg=C_PRI, bg="#07090D", activeforeground=C_GOLD, activebackground="#07090D",
            font=font_body_bold(8), borderwidth=0, cursor="hand2",
        ).pack(side="left")

        # Send button
        tk.Button(
            inner, text="Gönder ↵", command=self._on_input_submit,
            fg="#050608", bg=C_PRI, activeforeground="#050608", activebackground=C_GOLD,
            font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=16, pady=6,
        ).pack(side="right", padx=(8, 0))

        # Command Entry
        self._input_var = tk.StringVar()
        self._input_entry = tk.Entry(
            inner, textvariable=self._input_var,
            fg=C_MID, bg=C_CARD, insertbackground=C_PRI,
            borderwidth=0, font=font_body(10),
            highlightthickness=1, highlightbackground=C_BORDER, highlightcolor=C_PRI,
        )
        self._input_entry.pack(side="left", fill="both", expand=True, ipady=4)
        self._input_entry.insert(0, "Konuş ya da komut yaz... (örn. sistem bilgisi, 5 dakika zamanlayıcı, ekranı analiz et)")
        self._input_entry.bind("<FocusIn>", self._on_cmd_focus_in)
        self._input_entry.bind("<FocusOut>", self._on_cmd_focus_out)
        self._input_entry.bind("<Return>", self._on_input_submit)
        self._input_entry.bind("<KP_Enter>", self._on_input_submit)

    # ── VIEW 1B: DERS, NOT DEFTERLERİ & KİTAPLIK (Gemini Tarzı Yan Menü) ─────
    def _build_study_view(self):
        v = tk.Frame(self._content_host, bg=C_BG)
        self._views["study"] = v

        self._study_mode = "study"   # study | library | images
        self._study_nb_id = "default"
        self._study_chat_id = ""
        self._study_selected_file = ""

        # Main 2-column layout: Left Gemini Sidebar + Right Workspace
        body = tk.Frame(v, bg=C_BG)
        body.pack(fill="both", expand=True, padx=16, pady=14)
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, minsize=272, weight=0)
        body.grid_columnconfigure(1, weight=1)

        # Left Gemini-style Sidebar
        sb = tk.Frame(body, bg=C_PANEL, highlightbackground=C_BORDER, highlightthickness=1, width=272)
        sb.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        sb.grid_propagate(False)
        self._study_sidebar = sb
        self._study_body = body
        sb_in = tk.Frame(sb, bg=C_PANEL)
        sb_in.pack(fill="both", expand=True, padx=12, pady=12)

        def _sb_btn(parent, text, cmd, accent=False):
            b = tk.Button(
                parent, text=text, command=cmd, anchor="w",
                fg=C_PRI if accent else C_TEXT, bg=C_PANEL,
                activeforeground=C_PRI, activebackground=C_HOVER,
                font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=10, pady=6,
            )
            b.pack(fill="x", pady=1)
            return b

        _sb_btn(sb_in, "✏   Yeni Sohbet", self._study_new_chat, accent=True)
        _sb_btn(sb_in, "⊞   Kitaplık (Tüm Dosyalar)", lambda: self._set_study_section("library"))
        _sb_btn(sb_in, "🖼   Resimler", lambda: self._set_study_section("images"))
        _sb_btn(sb_in, "🎓   Ders & Özet Asistanı", lambda: self._set_study_section("study"))

        tk.Frame(sb_in, bg=C_DIVIDER, height=1).pack(fill="x", pady=(10, 8))

        # Not defterleri
        nb_hdr = tk.Frame(sb_in, bg=C_PANEL)
        nb_hdr.pack(fill="x", pady=(0, 4))
        tk.Label(nb_hdr, text="Not defterleri", fg=C_SUBTEXT, bg=C_PANEL, font=font_body_bold(8)).pack(side="left", padx=4)
        tk.Button(
            nb_hdr, text="+ Yeni", command=self._study_prompt_new_notebook,
            fg=C_PRI, bg=C_PANEL, activeforeground=C_GOLD, activebackground=C_HOVER,
            font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=6,
        ).pack(side="right")

        self._nb_new_frame = tk.Frame(sb_in, bg=C_PANEL)
        self._nb_new_var = tk.StringVar()
        nb_ent = tk.Entry(
            self._nb_new_frame, textvariable=self._nb_new_var, fg=C_TEXT, bg=C_CARD,
            insertbackground=C_PRI, borderwidth=0, font=font_body(8),
            highlightthickness=1, highlightbackground=C_PRI,
        )
        nb_ent.pack(side="left", fill="x", expand=True, ipady=3, padx=(0, 4))
        nb_ent.bind("<Return>", lambda _e: self._study_create_notebook())
        tk.Button(
            self._nb_new_frame, text="Ekle", command=self._study_create_notebook,
            fg="#050608", bg=C_PRI, font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=8, pady=3,
        ).pack(side="right")

        self._sb_notebooks_box = tk.Frame(sb_in, bg=C_PANEL)
        self._sb_notebooks_box.pack(fill="x", pady=(2, 8))

        tk.Frame(sb_in, bg=C_DIVIDER, height=1).pack(fill="x", pady=(4, 8))
        tk.Label(sb_in, text="Tümü (Sohbet Geçmişi)", fg=C_SUBTEXT, bg=C_PANEL, font=font_body_bold(8), anchor="w").pack(fill="x", padx=4, pady=(0, 4))

        self._sb_chats_box = tk.Frame(sb_in, bg=C_PANEL)
        self._sb_chats_box.pack(fill="both", expand=True)

        # Right Workspace — V.O.R.I.O.N Study Studio
        ws = tk.Frame(body, bg=C_CARD, highlightbackground=C_BORDER, highlightthickness=1)
        ws.grid(row=0, column=1, sticky="nsew")
        ws_in = tk.Frame(ws, bg=C_CARD)
        ws_in.pack(fill="both", expand=True, padx=20, pady=14)

        # Top Action Bar
        top_bar = tk.Frame(ws_in, bg=C_CARD)
        top_bar.pack(fill="x", pady=(0, 8))
        self._study_title_lbl = tk.Label(top_bar, text="🎓 Ders & Özet · Genel Not Defteri", fg=C_TEXT, bg=C_CARD, font=font_display(13))
        self._study_title_lbl.pack(side="left")

        btn_grp = tk.Frame(top_bar, bg=C_CARD)
        btn_grp.pack(side="right")
        tk.Button(
            btn_grp, text="📎 Dosya / Not Yükle", command=self._study_upload_dialog,
            fg="#050608", bg=C_PRI, activeforeground="#050608", activebackground=C_GOLD,
            font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=12, pady=6,
        ).pack(side="left", padx=(0, 6))
        for lbl, mode in (
            ("📑 Akıllı Özet", "summarize"),
            ("🎓 Adım Adım Anlat", "teach"),
            ("🎯 İnteraktif Quiz", "interactive_quiz"),
            ("🃏 Bilgi Kartları", "flashcards"),
        ):
            tk.Button(
                btn_grp, text=lbl, command=lambda m=mode: self._study_run_action(m),
                fg=C_TEXT, bg=C_PANEL, activeforeground=C_PRI, activebackground=C_HOVER,
                font=font_body_bold(8), borderwidth=0, cursor="hand2",
                highlightthickness=1, highlightbackground=C_BORDER, padx=10, pady=6,
            ).pack(side="left", padx=3)

        self._study_focus_btn = tk.Button(
            btn_grp, text="⛶ Odak / Sunum", command=self._toggle_study_focus_mode,
            fg=C_PRI, bg=C_PANEL, activeforeground="#050608", activebackground=C_PRI,
            font=font_body_bold(8), borderwidth=0, cursor="hand2",
            highlightthickness=1, highlightbackground=C_BORDER, padx=10, pady=6,
        )
        self._study_focus_btn.pack(side="left", padx=(6, 0))

        # Uploaded Files Strip + V.O.R.I.O.N Studio Mode Switcher
        meta_row = tk.Frame(ws_in, bg=C_CARD)
        meta_row.pack(fill="x", pady=(0, 10))

        self._study_files_strip = tk.Frame(meta_row, bg=C_PANEL, highlightbackground=C_DIVIDER, highlightthickness=1)
        self._study_files_strip.pack(side="left", fill="x", expand=True, padx=(0, 10))

        # Segmented Studio Tabs (Eğitmen & Özet | İnteraktif Quiz | Bilgi Kartları)
        self._study_subtab = "tutor"
        self._study_subtab_btns: dict[str, tk.Button] = {}
        tab_strip = tk.Frame(meta_row, bg=C_PANEL, highlightbackground=C_BORDER, highlightthickness=1, padx=3, pady=3)
        tab_strip.pack(side="right")
        for tk_key, tk_lbl in (("tutor", "💬 Eğitmen & Özet"), ("quiz", "🎯 Quiz"), ("cards", "🃏 Kartlar")):
            tb = tk.Button(
                tab_strip, text=tk_lbl, command=lambda k=tk_key: self._switch_study_subtab(k),
                fg="#050608" if tk_key == "tutor" else C_SUBTEXT,
                bg=C_PRI if tk_key == "tutor" else C_PANEL,
                activeforeground="#050608", activebackground=C_GOLD,
                font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=10, pady=5,
            )
            tb.pack(side="left", padx=1)
            self._study_subtab_btns[tk_key] = tb

        # Main Studio Stack Host (switches between Tutor Rich View, Interactive Quiz, Flashcards)
        self._study_stage = tk.Frame(ws_in, bg=C_CARD)
        self._study_stage.pack(fill="both", expand=True, pady=(0, 8))

        # ── SUBTAB 1: Rich Markdown Tutor & Summary Canvas ──
        self._study_tutor_frame = tk.Frame(self._study_stage, bg="#0B0E15", highlightbackground=C_BORDER, highlightthickness=1)
        self._study_tutor_frame.pack(fill="both", expand=True)

        out_scroll = tk.Scrollbar(
            self._study_tutor_frame, orient="vertical", bg="#1B2130", troughcolor="#0B0E15",
            activebackground=C_PRI, highlightthickness=0, borderwidth=0, width=8,
        )
        self._study_output = tk.Text(
            self._study_tutor_frame, fg="#E5E9F0", bg="#0B0E15", insertbackground=C_PRI,
            borderwidth=0, wrap="word", font=font_body(11), padx=28, pady=20,
            spacing1=3, spacing2=5, spacing3=5,
            yscrollcommand=out_scroll.set,
        )
        out_scroll.configure(command=self._study_output.yview)
        out_scroll.pack(side="right", fill="y")
        self._study_output.pack(side="left", fill="both", expand=True)

        # Rich Typography Tags (V.O.R.I.O.N clean styling — ZERO raw ### or **)
        self._study_output.tag_config("user_badge", foreground="#050608", background=C_PRI, font=font_body_bold(9), spacing1=10)
        self._study_output.tag_config("user_msg", foreground="#FFF7E6", background="#171C28", font=font_body_bold(11), lmargin1=14, lmargin2=14, rmargin=14, spacing1=6, spacing3=8)
        self._study_output.tag_config("ai_badge", foreground=C_PRI, font=font_body_bold(9), spacing1=12, spacing3=4)
        self._study_output.tag_config("h1", foreground=C_PRI, font=font_display(15), spacing1=14, spacing3=6)
        self._study_output.tag_config("h2", foreground=C_GOLD, font=font_display(13), spacing1=12, spacing3=5)
        self._study_output.tag_config("h3", foreground="#7DD3FC", font=font_body_bold(11), spacing1=9, spacing3=3)
        self._study_output.tag_config("body", foreground="#E2E8F0", font=font_body(11))
        self._study_output.tag_config("bold", foreground="#FFFFFF", font=font_body_bold(11))
        self._study_output.tag_config("bullet", foreground="#E2E8F0", font=font_body(11), lmargin1=18, lmargin2=32, spacing1=2, spacing3=3)
        self._study_output.tag_config("bullet_bold", foreground="#FFFFFF", font=font_body_bold(11), lmargin1=18, lmargin2=32)
        self._study_output.tag_config("bullet_dot", foreground=C_PRI, font=font_body_bold(11), lmargin1=18, lmargin2=32)
        self._study_output.tag_config("code_inline", foreground="#67E8F9", background="#151C2C", font=("Consolas", 10))
        self._study_output.tag_config("code_block", foreground="#86EFAC", background="#101624", font=("Consolas", 10), lmargin1=20, lmargin2=20, rmargin=20, spacing1=3, spacing3=3)
        self._study_output.tag_config("callout", foreground="#FDE68A", background="#1D180F", font=font_body_bold(10), lmargin1=16, lmargin2=16, rmargin=16, spacing1=6, spacing3=6)
        self._study_output.tag_config("divider", foreground="#252C3D", font=font_body(8), spacing1=8, spacing3=8)
        self._study_output.tag_config("sys", foreground=C_SUBTEXT, font=font_body(10), spacing1=4, spacing3=4)

        self._render_study_welcome()

        # ── SUBTAB 2: V.O.R.I.O.N Interactive Clickable Quiz Panel ──
        self._study_quiz_frame = tk.Frame(self._study_stage, bg="#0B0E15", highlightbackground=C_BORDER, highlightthickness=1)
        self._quiz_data: dict = {}
        self._quiz_idx = 0
        self._quiz_score = 0
        self._quiz_wrong_topics: list[str] = []
        self._quiz_answered = False
        self._render_quiz_empty()

        # ── SUBTAB 3: Click-to-Flip Flashcards Panel ──
        self._study_cards_frame = tk.Frame(self._study_stage, bg="#0B0E15", highlightbackground=C_BORDER, highlightthickness=1)
        self._cards_data: dict = {}
        self._cards_idx = 0
        self._cards_flipped = False
        self._render_cards_empty()

        # Quick V.O.R.I.O.N Follow-up Chips
        chip_row = tk.Frame(ws_in, bg=C_CARD)
        chip_row.pack(fill="x", pady=(0, 8))
        for c_lbl, c_prompt in (
            ("✨ Daha basit anlat", "Bunu hiç bilmeyen birine anlatır gibi çok daha basit ve günlük örnekle tekrar anlat."),
            ("✏️ Örnek soru çöz", "Bu konudan sınav ayarında 1 örnek soru yaz ve adım adım çöz."),
            ("📐 Formüller & Kurallar", "Bu belgedeki tüm formülleri, kuralları ve kritik kod kalıplarını madde madde çıkar."),
            ("⚠️ Sınavda ne çıkar?", "Hocaların bu konudan en çok sorduğu 5 sınav sorusu tipini ve tuzaklarını söyle."),
        ):
            tk.Button(
                chip_row, text=c_lbl,
                command=lambda p=c_prompt: self._study_quick_followup(p),
                fg=C_SUBTEXT, bg=C_PANEL, activeforeground=C_PRI, activebackground=C_HOVER,
                font=font_body(8), borderwidth=0, cursor="hand2",
                highlightthickness=1, highlightbackground=C_DIVIDER, padx=10, pady=4,
            ).pack(side="left", padx=(0, 6))

        # Bottom Question / Note Paste Input
        in_row = tk.Frame(ws_in, bg=C_CARD)
        in_row.pack(fill="x")
        self._study_q_var = tk.StringVar()
        q_ent = tk.Entry(
            in_row, textvariable=self._study_q_var, fg=C_TEXT, bg=C_PANEL,
            insertbackground=C_PRI, borderwidth=0, font=font_body(10),
            highlightthickness=1, highlightbackground=C_BORDER, highlightcolor=C_PRI,
        )
        q_ent.pack(side="left", fill="x", expand=True, ipady=8, padx=(0, 8))
        q_ent.bind("<Return>", lambda _e: self._study_run_action("ask"))
        tk.Button(
            in_row, text="Gönder ↵", command=lambda: self._study_run_action("ask"),
            fg="#050608", bg=C_PRI, activeforeground="#050608", activebackground=C_GOLD,
            font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=18, pady=8,
        ).pack(side="right")

        self._refresh_study_sidebar()

    def _switch_study_subtab(self, key: str):
        self._study_subtab = key
        for k, btn in self._study_subtab_btns.items():
            active = (k == key)
            btn.configure(
                fg="#050608" if active else C_SUBTEXT,
                bg=C_PRI if active else C_PANEL,
            )
        for fr in (self._study_tutor_frame, self._study_quiz_frame, self._study_cards_frame):
            fr.pack_forget()
        target = {
            "tutor": self._study_tutor_frame,
            "quiz": self._study_quiz_frame,
            "cards": self._study_cards_frame,
        }.get(key, self._study_tutor_frame)
        target.pack(fill="both", expand=True)

    def _render_study_welcome(self):
        self._study_output.configure(state="normal")
        self._study_output.delete("1.0", tk.END)
        self._study_output.insert(tk.END, "🎓 V.O.R.I.O.N · Çalışma Stüdyosu\n", "h1")
        self._study_output.insert(
            tk.END,
            "PDF, fotoğraf, Word (.docx) veya ders notu yükle; ardından yukarıdan istediğin çalışma modunu seç:\n\n",
            "sys",
        )
        for ico, title, desc in (
            ("📑", "Akıllı Özet: ", "Sınav odaklı, ham kodsuz, 2 dakikada taranabilir yapılandırılmış çalışma kağıdı."),
            ("🎓", "Adım Adım Anlat: ", "Feynman & Sokratik yöntemle günlük benzetmeler, çözümlü örnek ve kontrol sorusu."),
            ("🎯", "İnteraktif Quiz: ", "Tıklanabilir A/B/C/D şıkları, anında Yeşil/Kırmızı geri bildirim ve açıklamalı skor ekranı."),
            ("🃏", "Bilgi Kartları: ", "Tıkla-çevir çalışma kartlarıyla kavram ve formülleri hızlı ezberle."),
        ):
            self._study_output.insert(tk.END, f"{ico} ", "bullet_dot")
            self._study_output.insert(tk.END, title, "bullet_bold")
            self._study_output.insert(tk.END, desc + "\n", "bullet")
        self._study_output.configure(state="disabled")

    def _insert_inline_md(self, text: str, base_tag: str = "body", bold_tag: str = "bold"):
        """Satır içindeki **kalın** ve `kod` işaretlerini temizleyip zengin etiketlerle ekler."""
        import re as _re
        pattern = _re.compile(r"(\*\*[^*]+\*\*|`[^`]+`)")
        pos = 0
        for m in pattern.finditer(text):
            if m.start() > pos:
                self._study_output.insert(tk.END, text[pos:m.start()], base_tag)
            tok = m.group(0)
            if tok.startswith("**") and tok.endswith("**"):
                self._study_output.insert(tk.END, tok[2:-2], bold_tag)
            elif tok.startswith("`") and tok.endswith("`"):
                self._study_output.insert(tk.END, f" {tok[1:-1]} ", "code_inline")
            pos = m.end()
        if pos < len(text):
            self._study_output.insert(tk.END, text[pos:], base_tag)

    def _render_rich_markdown(self, md_text: str):
        """Ham Markdown'ı (###, **, ```, ---, -) ve LaTeX formüllerini ($...$, $$...$$, \\frac) temiz Unicode görünümüne dönüştürür."""
        import re as _re
        from services.math_formatter import format_math_in_text
        in_code = False
        cleaned_md = format_math_in_text(md_text or "")
        for raw_line in cleaned_md.splitlines():
            line = raw_line.rstrip()
            stripped = line.strip()
            if stripped.startswith("```"):
                in_code = not in_code
                continue
            if in_code:
                self._study_output.insert(tk.END, "  " + line + "\n", "code_block")
                continue
            if not stripped:
                self._study_output.insert(tk.END, "\n", "body")
                continue
            if stripped in ("---", "***", "___"):
                self._study_output.insert(tk.END, "─" * 78 + "\n", "divider")
                continue
            if stripped.startswith("### "):
                self._study_output.insert(tk.END, stripped[4:].replace("**", "") + "\n", "h3")
                continue
            if stripped.startswith("## "):
                self._study_output.insert(tk.END, stripped[3:].replace("**", "") + "\n", "h2")
                continue
            if stripped.startswith("# "):
                self._study_output.insert(tk.END, stripped[2:].replace("**", "") + "\n", "h1")
                continue
            if stripped.startswith(("💡", "⚠️", "🎯", "🤔")) and not stripped.startswith("-"):
                self._study_output.insert(tk.END, "  " + stripped.replace("**", "") + "\n", "callout")
                continue
            m_bul = _re.match(r"^[-*•]\s+(.*)$", stripped)
            if m_bul:
                self._study_output.insert(tk.END, "•  ", "bullet_dot")
                self._insert_inline_md(m_bul.group(1), base_tag="bullet", bold_tag="bullet_bold")
                self._study_output.insert(tk.END, "\n", "bullet")
                continue
            m_num = _re.match(r"^(\d+[\.\)])\s+(.*)$", stripped)
            if m_num:
                self._study_output.insert(tk.END, m_num.group(1) + " ", "bullet_dot")
                self._insert_inline_md(m_num.group(2), base_tag="bullet", bold_tag="bullet_bold")
                self._study_output.insert(tk.END, "\n", "bullet")
                continue
            self._insert_inline_md(stripped, base_tag="body", bold_tag="bold")
            self._study_output.insert(tk.END, "\n", "body")

    def _study_quick_followup(self, prompt: str):
        self._study_q_var.set(prompt)
        self._study_run_action("ask")

    # ── Interactive Clickable Quiz UI (Kullanıcı Soru Sayısı Seçicili) ───────
    def _get_selected_quiz_count(self) -> int:
        raw = self._quiz_count_var.get().strip() if hasattr(self, "_quiz_count_var") else "10"
        try:
            n = int(raw)
        except ValueError:
            n = 10
        return max(1, min(30, n))

    def _render_quiz_empty(self, msg: str = "Yüklediğin belgeden istediğin soru sayısıyla interaktif sınav oluştur."):
        for w in self._study_quiz_frame.winfo_children():
            w.destroy()
        if not hasattr(self, "_quiz_count_var"):
            self._quiz_count_var = tk.StringVar(value="10")
        box = tk.Frame(self._study_quiz_frame, bg=C_BG)
        box.place(relx=0.5, rely=0.45, anchor="center")
        tk.Label(box, text="🎯 İnteraktif Sınav Stüdyosu", fg=C_PRI, bg=C_BG, font=font_display(16)).pack(pady=(0, 8))
        tk.Label(box, text=msg, fg=C_SUBTEXT, bg=C_BG, font=font_body(10), wraplength=540, justify="center").pack(pady=(0, 14))

        # Soru sayısı seçici (hızlı butonlar + özel sayı girişi)
        cnt_row = tk.Frame(box, bg=C_BG)
        cnt_row.pack(pady=(0, 16))
        tk.Label(cnt_row, text="Soru sayısı:", fg=C_SUBTEXT, bg=C_BG, font=font_body_bold(9)).pack(side="left", padx=(0, 8))
        for preset in (5, 10, 15, 20):
            tk.Button(
                cnt_row, text=str(preset), command=lambda p=preset: self._quiz_count_var.set(str(p)),
                fg=C_TEXT, bg=C_CARD, activeforeground="#050608", activebackground=C_PRI,
                font=font_body_bold(9), borderwidth=0, cursor="hand2",
                highlightthickness=1, highlightbackground=C_BORDER, padx=10, pady=4,
            ).pack(side="left", padx=3)
        tk.Entry(
            cnt_row, textvariable=self._quiz_count_var, width=4, justify="center",
            fg=C_PRI, bg=C_PANEL, insertbackground=C_PRI, font=font_body_bold(10),
            borderwidth=0, highlightthickness=1, highlightbackground=C_PRI,
        ).pack(side="left", padx=(8, 4), ipady=4)
        tk.Label(cnt_row, text="soru", fg=C_MID, bg=C_BG, font=font_body(8)).pack(side="left")

        tk.Button(
            box, text="🎯 İnteraktif Quiz Üret", command=lambda: self._study_run_action("interactive_quiz"),
            fg="#050608", bg=C_PRI, activeforeground="#050608", activebackground=C_GOLD,
            font=font_body_bold(10), borderwidth=0, cursor="hand2", padx=22, pady=10,
        ).pack()

    def _render_quiz_question(self):
        for w in self._study_quiz_frame.winfo_children():
            w.destroy()
        qs = self._quiz_data.get("questions") or []
        total = len(qs)
        if not qs:
            self._render_quiz_empty()
            return
        if self._quiz_idx >= total:
            self._render_quiz_summary()
            return

        q = qs[self._quiz_idx]
        self._quiz_answered = False
        wrap = tk.Frame(self._study_quiz_frame, bg="#0B0E15")
        wrap.pack(fill="both", expand=True, padx=32, pady=22)

        # Header + Progress + Live Score
        hdr = tk.Frame(wrap, bg="#0B0E15")
        hdr.pack(fill="x", pady=(0, 10))
        tk.Label(hdr, text=self._quiz_data.get("title", "İnteraktif Quiz"), fg=C_TEXT, bg="#0B0E15", font=font_display(13)).pack(side="left")
        tk.Label(
            hdr,
            text=f"Soru {self._quiz_idx + 1} / {total}   •   Doğru: {self._quiz_score}",
            fg=C_PRI, bg="#171C28", font=font_body_bold(9), padx=10, pady=4,
        ).pack(side="right")

        # Progress Bar
        pbar_bg = tk.Frame(wrap, bg="#1A202E", height=6)
        pbar_bg.pack(fill="x", pady=(0, 18))
        pbar_bg.pack_propagate(False)
        frac = (self._quiz_idx + 1) / max(1, total)
        tk.Frame(pbar_bg, bg=C_PRI, height=6).place(relx=0, rely=0, relwidth=frac, relheight=1.0)

        # Topic Badge + Question Card
        q_card = tk.Frame(wrap, bg="#111622", highlightbackground=C_BORDER, highlightthickness=1, padx=22, pady=18)
        q_card.pack(fill="x", pady=(0, 16))
        tk.Label(q_card, text=f"🏷️  {q.get('topic', 'Genel')}", fg="#7DD3FC", bg="#111622", font=font_body_bold(8), anchor="w").pack(fill="x", pady=(0, 6))
        tk.Label(
            q_card, text=q["question"], fg="#FFFFFF", bg="#111622",
            font=font_body_bold(12), anchor="w", justify="left", wraplength=780,
        ).pack(fill="x")

        # 4 Clickable Option Buttons
        opts_box = tk.Frame(wrap, bg="#0B0E15")
        opts_box.pack(fill="x", pady=(0, 14))
        opt_btns: list[tk.Button] = []
        letters = ("A", "B", "C", "D")

        exp_card = tk.Frame(wrap, bg="#101826", highlightbackground=C_PRI, highlightthickness=1, padx=18, pady=12)
        exp_lbl = tk.Label(exp_card, text="", fg="#E2E8F0", bg="#101826", font=font_body(10), anchor="w", justify="left", wraplength=780)
        exp_lbl.pack(fill="x")

        next_btn = tk.Button(
            wrap, text="Sonraki Soru →" if self._quiz_idx + 1 < total else "Sonuçları Gör ✓",
            command=self._quiz_next,
            fg="#050608", bg=C_PRI, activeforeground="#050608", activebackground=C_GOLD,
            font=font_body_bold(10), borderwidth=0, cursor="hand2", padx=20, pady=9,
        )

        def _pick(idx: int):
            if self._quiz_answered:
                return
            self._quiz_answered = True
            correct = int(q["correct_index"])
            if idx == correct:
                self._quiz_score += 1
                verdict = "✅ Doğru! "
            else:
                verdict = f"❌ Yanlış (Doğru şık: {letters[correct]}). "
                topic = q.get("topic") or q["question"][:40]
                if topic not in self._quiz_wrong_topics:
                    self._quiz_wrong_topics.append(topic)

            for i, b in enumerate(opt_btns):
                if i == correct:
                    b.configure(bg="#113322", fg="#4ADE80", highlightbackground="#22C55E")
                elif i == idx and idx != correct:
                    b.configure(bg="#36141A", fg="#F87171", highlightbackground="#EF4444")
                else:
                    b.configure(fg=C_SUBTEXT)
            exp_lbl.configure(text=verdict + q.get("explanation", ""))
            exp_card.pack(fill="x", pady=(0, 12))
            next_btn.pack(anchor="e")

        for i, opt_txt in enumerate(q["options"]):
            b = tk.Button(
                opts_box, text=f"  {letters[i]})   {opt_txt}",
                command=lambda idx=i: _pick(idx),
                anchor="w", justify="left", wraplength=760,
                fg="#E2E8F0", bg="#111520", activeforeground=C_PRI, activebackground="#1A2030",
                font=font_body(11), borderwidth=0, cursor="hand2",
                highlightthickness=1, highlightbackground=C_BORDER, padx=14, pady=11,
            )
            b.pack(fill="x", pady=4)
            opt_btns.append(b)

    def _quiz_next(self):
        self._quiz_idx += 1
        self._render_quiz_question()

    def _render_quiz_summary(self):
        for w in self._study_quiz_frame.winfo_children():
            w.destroy()
        total = max(1, len(self._quiz_data.get("questions") or []))
        pct = round((self._quiz_score / total) * 100)
        box = tk.Frame(self._study_quiz_frame, bg="#111622", highlightbackground=C_PRI, highlightthickness=1, padx=34, pady=28)
        box.place(relx=0.5, rely=0.46, anchor="center")
        tk.Label(box, text="🏆 Quiz Tamamlandı!", fg=C_PRI, bg="#111622", font=font_display(18)).pack(pady=(0, 8))
        tk.Label(
            box, text=f"Skorun: {self._quiz_score} / {total}  (%{pct})",
            fg=C_GREEN if pct >= 70 else C_GOLD, bg="#111622", font=font_display(15),
        ).pack(pady=(0, 12))
        if self._quiz_wrong_topics:
            tk.Label(
                box,
                text="Tekrar etmen önerilen konular:\n• " + "\n• ".join(self._quiz_wrong_topics[:5]),
                fg="#FDE68A", bg="#111622", font=font_body(10), justify="left",
            ).pack(pady=(0, 16))
        btn_row = tk.Frame(box, bg="#111622")
        btn_row.pack()
        if self._quiz_wrong_topics:
            topics_str = ", ".join(self._quiz_wrong_topics[:5])
            tk.Button(
                btn_row, text="🎓 Yanlışlarımı Tekrar Anlat",
                command=lambda ts=topics_str: (
                    self._switch_study_subtab("tutor"),
                    self._study_quick_followup(f"Quizde şu konularda zorlandım, bana bunları çok basit ve örnekli tekrar anlat: {ts}"),
                ),
                fg="#050608", bg=C_PRI, font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=14, pady=8,
            ).pack(side="left", padx=6)
        tk.Button(
            btn_row, text="🔄 Yeni Quiz Üret",
            command=lambda: self._study_run_action("interactive_quiz"),
            fg=C_TEXT, bg=C_PANEL, font=font_body_bold(9), borderwidth=0,
            highlightthickness=1, highlightbackground=C_BORDER, cursor="hand2", padx=14, pady=8,
        ).pack(side="left", padx=6)

    # ── Click-to-Flip Flashcards UI ──────────────────────────────────────────
    def _render_cards_empty(self, msg: str = "Yukarıdan '🃏 Bilgi Kartları' butonuna basarak belgenden tıkla-çevir çalışma kartları üret."):
        for w in self._study_cards_frame.winfo_children():
            w.destroy()
        box = tk.Frame(self._study_cards_frame, bg="#0B0E15")
        box.place(relx=0.5, rely=0.45, anchor="center")
        tk.Label(box, text="🃏 Akıllı Bilgi Kartları", fg=C_PRI, bg="#0B0E15", font=font_display(16)).pack(pady=(0, 8))
        tk.Label(box, text=msg, fg=C_SUBTEXT, bg="#0B0E15", font=font_body(10), wraplength=520, justify="center").pack(pady=(0, 16))
        tk.Button(
            box, text="🃏 8 Bilgi Kartı Üret", command=lambda: self._study_run_action("flashcards"),
            fg="#050608", bg=C_PRI, font=font_body_bold(10), borderwidth=0, cursor="hand2", padx=18, pady=9,
        ).pack()

    def _render_flashcard(self):
        for w in self._study_cards_frame.winfo_children():
            w.destroy()
        cards = self._cards_data.get("cards") or []
        if not cards:
            self._render_cards_empty()
            return
        self._cards_idx = max(0, min(len(cards) - 1, self._cards_idx))
        card = cards[self._cards_idx]

        wrap = tk.Frame(self._study_cards_frame, bg="#0B0E15")
        wrap.pack(fill="both", expand=True, padx=40, pady=28)

        hdr = tk.Frame(wrap, bg="#0B0E15")
        hdr.pack(fill="x", pady=(0, 16))
        tk.Label(hdr, text=self._cards_data.get("title", "Bilgi Kartları"), fg=C_TEXT, bg="#0B0E15", font=font_display(13)).pack(side="left")
        tk.Label(hdr, text=f"Kart {self._cards_idx + 1} / {len(cards)}", fg=C_PRI, bg="#171C28", font=font_body_bold(9), padx=10, pady=4).pack(side="right")

        border_col = C_GREEN if self._cards_flipped else C_PRI
        side_lbl = "ARKA YÜZ · CEVAP" if self._cards_flipped else "ÖN YÜZ · KAVRAM / SORU (Çevirmek için tıkla)"
        main_txt = card["back"] if self._cards_flipped else card["front"]

        fc = tk.Frame(wrap, bg="#111622", highlightbackground=border_col, highlightthickness=2, padx=32, pady=36, cursor="hand2")
        fc.pack(fill="both", expand=True, pady=(0, 18))
        l1 = tk.Label(fc, text=side_lbl, fg=border_col, bg="#111622", font=font_body_bold(9))
        l1.pack(pady=(0, 16))
        l2 = tk.Label(fc, text=main_txt, fg="#FFFFFF", bg="#111622", font=font_display(15) if not self._cards_flipped else font_body(13), wraplength=660, justify="center")
        l2.pack(expand=True)
        if self._cards_flipped and card.get("hint"):
            l3 = tk.Label(fc, text=f"💡 İpucu: {card['hint']}", fg="#FDE68A", bg="#111622", font=font_body(10), wraplength=640)
            l3.pack(pady=(12, 0))
            l3.bind("<Button-1>", lambda _e: self._flip_flashcard())
        for w in (fc, l1, l2):
            w.bind("<Button-1>", lambda _e: self._flip_flashcard())

        # SM-2 Aralıklı Tekrar (Spaced Repetition) Zorluk Puanlama Çubuğu
        sr_row = tk.Frame(wrap, bg="#0B0E15")
        sr_row.pack(pady=(0, 10))
        tk.Label(sr_row, text="Aralıklı Tekrar (SM-2):", fg=C_SUBTEXT, bg="#0B0E15", font=font_body_bold(8)).pack(side="left", padx=(0, 8))
        for lbl, key, col in (
            ("🔴 Zor", "hard", C_RED),
            ("🟡 Orta", "medium", C_GOLD),
            ("🟢 Kolay", "easy", C_GREEN),
        ):
            tk.Button(
                sr_row, text=lbl, command=lambda k=key, c=card: self._rate_flashcard_sm2(c, k),
                fg="#050608", bg=col, activeforeground="#050608", activebackground=C_PRI,
                font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=12, pady=5,
            ).pack(side="left", padx=4)

        nav = tk.Frame(wrap, bg="#0B0E15")
        nav.pack()
        tk.Button(
            nav, text="← Önceki", command=lambda: self._step_flashcard(-1),
            fg=C_TEXT, bg=C_PANEL, font=font_body_bold(9), borderwidth=0,
            highlightthickness=1, highlightbackground=C_BORDER, cursor="hand2", padx=16, pady=8,
        ).pack(side="left", padx=6)
        tk.Button(
            nav, text="🔄 Kartı Çevir", command=self._flip_flashcard,
            fg="#050608", bg=C_PRI, font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=18, pady=8,
        ).pack(side="left", padx=6)
        tk.Button(
            nav, text="Sonraki →", command=lambda: self._step_flashcard(1),
            fg=C_TEXT, bg=C_PANEL, font=font_body_bold(9), borderwidth=0,
            highlightthickness=1, highlightbackground=C_BORDER, cursor="hand2", padx=16, pady=8,
        ).pack(side="left", padx=6)

    def _flip_flashcard(self):
        self._cards_flipped = not self._cards_flipped
        self._render_flashcard()

    def _step_flashcard(self, delta: int):
        cards = self._cards_data.get("cards") or []
        if not cards:
            return
        self._cards_idx = (self._cards_idx + delta) % len(cards)
        self._cards_flipped = False
        self._render_flashcard()

    def _rate_flashcard_sm2(self, card: dict, rating: str):
        try:
            from services import spaced_repetition
            deck = self._cards_data.get("title", "Genel")
            rec = spaced_repetition.record_review(
                card.get("front", ""), card.get("back", ""), rating, deck=deck,
            )
            days = rec.get("interval_days", 1)
            self._show_toast(f"🃏 Kaydedildi ({rating.upper()}) · Sonraki tekrar: {days} gün sonra")
        except Exception as exc:
            self._show_toast(f"⚠ SM-2 hatası: {exc}")
        self._step_flashcard(1)

    def _study_prompt_new_notebook(self):
        if self._nb_new_frame.winfo_ismapped():
            self._nb_new_frame.pack_forget()
        else:
            self._nb_new_frame.pack(fill="x", pady=(2, 6), before=self._sb_notebooks_box)

    def _study_create_notebook(self):
        title = self._nb_new_var.get().strip()
        if not title:
            return
        nb = study.create_notebook(title)
        self._nb_new_var.set("")
        self._nb_new_frame.pack_forget()
        self._study_nb_id = nb["id"]
        self._study_mode = "study"
        self._refresh_study_sidebar()

    def _study_new_chat(self):
        ch = study.create_chat("Yeni Sohbet")
        self._study_chat_id = ch["id"]
        self._study_mode = "study"
        self._study_selected_file = ""
        self._switch_study_subtab("tutor")
        self._render_study_welcome()
        self._refresh_study_sidebar()

    def _set_study_section(self, mode: str, nb_id: str | None = None):
        self._study_mode = mode
        if nb_id is not None:
            self._study_nb_id = nb_id
        self._refresh_study_sidebar()

    def _study_open_chat(self, chat_id: str):
        ch = study.get_chat(chat_id)
        if not ch:
            return
        self._study_chat_id = chat_id
        self._study_mode = "study"
        chat_fids = study.get_chat_file_ids(chat_id)
        self._study_selected_file = chat_fids[0] if chat_fids else ""
        self._switch_study_subtab("tutor")
        self._study_output.configure(state="normal")
        self._study_output.delete("1.0", tk.END)
        for m in ch.get("messages", []):
            if m.get("sender") == "user":
                self._study_output.insert(tk.END, " SEN ", "user_badge")
                self._study_output.insert(tk.END, f"\n{m.get('text', '')}\n\n", "user_msg")
            else:
                self._study_output.insert(tk.END, "✦ V.O.R.I.O.N · EĞİTMEN\n", "ai_badge")
                self._render_rich_markdown(m.get("text", ""))
                self._study_output.insert(tk.END, "\n", "body")
        self._study_output.see(tk.END)
        self._study_output.configure(state="disabled")
        self._refresh_study_sidebar()

    def _refresh_study_sidebar(self):
        if not hasattr(self, "_sb_notebooks_box"):
            return
        # Notebooks
        for w in self._sb_notebooks_box.winfo_children():
            w.destroy()
        nbs = study.list_notebooks()
        active_nb_title = "Genel Not Defteri"
        for nb in nbs[:8]:
            active = (self._study_mode == "study" and nb["id"] == self._study_nb_id)
            if nb["id"] == self._study_nb_id:
                active_nb_title = nb["title"]
            tk.Button(
                self._sb_notebooks_box,
                text=f"📓  {nb['title']} ({nb.get('file_count', 0)})",
                command=lambda nid=nb["id"]: self._set_study_section("study", nid),
                anchor="w", fg=C_PRI if active else C_SUBTEXT,
                bg=C_HOVER if active else C_PANEL,
                activeforeground=C_PRI, activebackground=C_HOVER,
                font=font_body_bold(8) if active else font_body(8),
                borderwidth=0, cursor="hand2", padx=8, pady=4,
            ).pack(fill="x", pady=1)

        # Past Chats
        for w in self._sb_chats_box.winfo_children():
            w.destroy()
        chats = study.list_chats()
        if not chats:
            tk.Label(self._sb_chats_box, text="Henüz kayıtlı sohbet yok.", fg=C_MID, bg=C_PANEL, font=font_body(8)).pack(pady=8)
        else:
            for ch in chats[:10]:
                active = (ch["id"] == self._study_chat_id)
                tk.Button(
                    self._sb_chats_box,
                    text=f"💬  {ch['title']}",
                    command=lambda cid=ch["id"]: self._study_open_chat(cid),
                    anchor="w", fg=C_TEXT if active else C_SUBTEXT,
                    bg=C_HOVER if active else C_PANEL,
                    activeforeground=C_PRI, activebackground=C_HOVER,
                    font=font_body(8), borderwidth=0, cursor="hand2", padx=8, pady=4,
                ).pack(fill="x", pady=1)

        # Title
        if self._study_mode == "library":
            self._study_title_lbl.configure(text="⊞ Kitaplık · Tüm Yüklenen Dosyalar")
            files = study.list_files()
        elif self._study_mode == "images":
            self._study_title_lbl.configure(text="🖼 Resimler · Yüklenen Fotoğraflar")
            files = study.list_files(only_images=True)
        else:
            self._study_title_lbl.configure(text=f"🎓 Ders & Özet · {active_nb_title}")
            all_nb_files = study.list_files(notebook_id=self._study_nb_id)
            if self._study_chat_id:
                allowed = set(study.get_chat_file_ids(self._study_chat_id))
                files = [f for f in all_nb_files if f["id"] in allowed]
            else:
                files = []

        # Files strip
        for w in self._study_files_strip.winfo_children():
            w.destroy()
        if not files:
            tk.Label(
                self._study_files_strip,
                text="Bu bölümde dosya yok. '📎 Dosya / Not Yükle' ile PDF, resim, Word veya not ekle.",
                fg=C_MID, bg=C_PANEL, font=font_body(8),
            ).pack(anchor="w", padx=10, pady=8)
            self._study_selected_file = ""
        else:
            if not any(f["id"] == self._study_selected_file for f in files):
                self._study_selected_file = files[0]["id"]
            self._study_thumb_refs = []
            row = tk.Frame(self._study_files_strip, bg=C_PANEL)
            row.pack(fill="x", padx=8, pady=6)
            for f in files[:6]:
                sel = (f["id"] == self._study_selected_file)
                card_bg = "#151B28" if sel else C_CARD
                chip = tk.Frame(
                    row, bg=card_bg,
                    highlightbackground=C_PRI if sel else C_BORDER,
                    highlightthickness=2 if sel else 1,
                )
                chip.pack(side="left", padx=(0, 8), pady=2)

                # Sol ince vurgu çubuğu
                tk.Frame(chip, bg=C_PRI if sel else C_DIVIDER, width=3).pack(side="left", fill="y")

                # Mini görsel önizleme veya renkli dosya tipi rozeti
                ext = str(f.get("ext") or "").lower().lstrip(".")
                thumb_added = False
                if f.get("is_image"):
                    try:
                        fp = study.FILES_DIR / f.get("stored_name", "")
                        if fp.exists():
                            im = Image.open(fp).convert("RGB")
                            im.thumbnail((34, 34), Image.Resampling.LANCZOS)
                            ph = ImageTk.PhotoImage(im)
                            self._study_thumb_refs.append(ph)
                            tl = tk.Label(chip, image=ph, bg=card_bg, cursor="hand2")
                            tl.pack(side="left", padx=(6, 4), pady=4)
                            tl.bind("<Button-1>", lambda _e, fid=f["id"]: self._study_select_file(fid))
                            thumb_added = True
                    except Exception:
                        pass
                if not thumb_added:
                    badge_col = "#EF4444" if ext == "pdf" else ("#3B82F6" if ext in ("doc", "docx") else C_GREEN)
                    bl = tk.Label(
                        chip, text=(ext or "DOSYA").upper()[:4], fg="#FFFFFF", bg=badge_col,
                        font=font_body_bold(7), padx=5, pady=3, cursor="hand2",
                    )
                    bl.pack(side="left", padx=(6, 4), pady=5)
                    bl.bind("<Button-1>", lambda _e, fid=f["id"]: self._study_select_file(fid))

                info_col = tk.Frame(chip, bg=card_bg, cursor="hand2")
                info_col.pack(side="left", padx=(2, 6), pady=3)
                raw_name = str(f.get("name") or "Belge")
                short = raw_name if len(raw_name) <= 24 else raw_name[:21] + "…"
                sz_kb = max(1, int((f.get("size") or 0) / 1024))
                l_name = tk.Label(
                    info_col, text=short, fg=C_TEXT if sel else C_SUBTEXT, bg=card_bg,
                    font=font_body_bold(8), anchor="w", cursor="hand2",
                )
                l_name.pack(anchor="w")
                l_meta = tk.Label(
                    info_col, text=f"{sz_kb} KB · {'Seçili' if sel else 'Seç'}",
                    fg=C_PRI if sel else C_MID, bg=card_bg, font=font_body(7), anchor="w", cursor="hand2",
                )
                l_meta.pack(anchor="w")
                for w_click in (info_col, l_name, l_meta):
                    w_click.bind("<Button-1>", lambda _e, fid=f["id"]: self._study_select_file(fid))

                tk.Button(
                    chip, text="✕", command=lambda fid=f["id"]: self._study_delete_file(fid),
                    fg=C_MID, bg=card_bg, activeforeground=C_RED, activebackground=card_bg,
                    font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=6,
                ).pack(side="right", fill="y")

    def _study_select_file(self, file_id: str):
        self._study_selected_file = file_id
        self._refresh_study_sidebar()

    def _study_delete_file(self, file_id: str):
        if self._study_mode == "study" and self._study_chat_id:
            study.detach_file_from_chat(self._study_chat_id, file_id)
        else:
            study.delete_file(file_id)
        if self._study_selected_file == file_id:
            self._study_selected_file = ""
        self._refresh_study_sidebar()

    def _study_upload_dialog(self):
        from tkinter import filedialog
        path = filedialog.askopenfilename(
            title="VORION'a Dosya / Not Yükle",
            filetypes=[
                ("Desteklenen Dosyalar", "*.pdf *.png *.jpg *.jpeg *.webp *.txt *.md *.docx *.py *.cpp *.json *.csv"),
                ("Tüm Dosyalar", "*.*"),
            ],
        )
        if not path:
            return
        try:
            p = Path(path)
            rec = study.save_uploaded_file(p.name, p.read_bytes(), notebook_id=self._study_nb_id)
            if not self._study_chat_id:
                ch = study.create_chat(p.stem[:40] or "Yeni Sohbet")
                self._study_chat_id = ch["id"]
            study.attach_file_to_chat(self._study_chat_id, rec["id"])
            self._study_mode = "study"
            self._study_selected_file = rec["id"]
            self._refresh_study_sidebar()
            self._append_study_text("sys", f"✓ '{rec['name']}' bu sohbete eklendi. Şimdi '📝 Akıllı Özet', '🎓 Adım Adım Anlat' veya '🎯 İnteraktif Quiz' diyebilirsin.")
        except Exception as exc:
            self._append_study_text("sys", f"Yükleme hatası: {exc}")

    def _append_study_text(self, tag: str, text: str):
        def _do():
            self._study_output.configure(state="normal")
            if tag == "user":
                self._study_output.insert(tk.END, " SEN ", "user_badge")
                self._study_output.insert(tk.END, f"\n{text}\n\n", "user_msg")
            elif tag == "ai":
                self._study_output.insert(tk.END, "✦ V.O.R.I.O.N · EĞİTMEN\n", "ai_badge")
                self._render_rich_markdown(text)
                self._study_output.insert(tk.END, "\n", "body")
            else:
                self._study_output.insert(tk.END, text + "\n\n", "sys")
            self._study_output.see(tk.END)
            self._study_output.configure(state="disabled")
        self.root.after(0, _do)

    def _study_run_action(self, mode: str):
        q = self._study_q_var.get().strip()
        fid = self._study_selected_file
        if not fid:
            nb_files = study.list_files(self._study_nb_id)
            if nb_files:
                fid = nb_files[0]["id"]
                self._study_selected_file = fid
        if mode == "ask" and not q and not fid:
            return
        if q:
            self._study_q_var.set("")

        # İnteraktif Tıklanabilir Quiz modu
        if mode == "interactive_quiz":
            q_count = self._get_selected_quiz_count()
            self._switch_study_subtab("quiz")
            self._render_quiz_empty(f"🎯 {q_count} soruluk kavrama sınavı hazırlanıyor... (birkaç saniye)")
            def _quiz_worker():
                try:
                    res = study.generate_interactive_quiz(file_id=fid, text=q, count=q_count)
                except Exception as exc:
                    res = {"ok": False, "error": str(exc)}
                def _apply():
                    if res.get("ok"):
                        self._quiz_data = res
                        self._quiz_idx = 0
                        self._quiz_score = 0
                        self._quiz_wrong_topics = []
                        self._render_quiz_question()
                    else:
                        self._render_quiz_empty(f"Quiz üretilemedi: {res.get('error', 'Hata')}")
                self.root.after(0, _apply)
            threading.Thread(target=_quiz_worker, daemon=True).start()
            return

        # Tıkla-Çevir Bilgi Kartları modu
        if mode == "flashcards":
            self._switch_study_subtab("cards")
            self._render_cards_empty("🃏 Kritik kavramlar ve formüllerden bilgi kartları hazırlanıyor...")
            def _cards_worker():
                try:
                    res = study.generate_flashcards(file_id=fid, text=q, count=8)
                except Exception as exc:
                    res = {"ok": False, "error": str(exc)}
                def _apply():
                    if res.get("ok"):
                        self._cards_data = res
                        self._cards_idx = 0
                        self._cards_flipped = False
                        self._render_flashcard()
                    else:
                        self._render_cards_empty(f"Kart üretilemedi: {res.get('error', 'Hata')}")
                self.root.after(0, _apply)
            threading.Thread(target=_cards_worker, daemon=True).start()
            return

        self._switch_study_subtab("tutor")
        if not self._study_chat_id:
            ch = study.create_chat(q[:40] if q else "Ders & Özet")
            self._study_chat_id = ch["id"]

        label_map = {
            "summarize": "📑 Akıllı özet hazırlanıyor...",
            "teach": "🎓 Adım adım V.O.R.I.O.N ders anlatımı hazırlanıyor...",
            "quiz": "🎯 Sınav soruları hazırlanıyor...",
            "ask": q or "Belgeyi analiz et",
        }
        self._append_study_text("user", label_map.get(mode, q))
        self._append_study_text("ai", "⏳ PDF / belge analiz ediliyor, lütfen bekleyin...")

        def _worker():
            try:
                if fid and (mode in ("summarize", "teach", "quiz") or (mode == "ask" and (q or fid))):
                    res = study.analyze_study_file(fid, mode=mode, question=q or "Bu belgeyi detaylı analiz et ve özetle.")
                else:
                    res = study.teach_or_summarize_text(q, mode="teach" if mode == "ask" else mode)
                if not res or not str(res).strip():
                    res = "Belgeden yanıt alınamadı. Lütfen API anahtarınızı ve internet bağlantınızı kontrol edin."
                study.append_chat_message(self._study_chat_id, "user", q or mode)
                study.append_chat_message(self._study_chat_id, "vorion", res)
                self._append_study_text("ai", res)
            except Exception as exc:
                self._append_study_text("ai", f"⚠ PDF / belge analizi sırasında hata oluştu: {exc}")
            finally:
                self.root.after(0, self._refresh_study_sidebar)

        threading.Thread(target=_worker, daemon=True).start()

    # ── VIEW 2: HAFIZA & ŞİFRELİ KASA ────────────────────────────────────────
    def _build_memory_view(self):
        v = tk.Frame(self._content_host, bg=C_BG)
        self._views["memory"] = v

        # Üst Başlık & Canlı Özet Rozetleri
        hdr = tk.Frame(v, bg=C_BG)
        hdr.pack(fill="x", padx=28, pady=(18, 12))
        hdr_l = tk.Frame(hdr, bg=C_BG)
        hdr_l.pack(side="left")
        tk.Label(hdr_l, text="Kalıcı Hafıza ve Şifreli Gizli Kasa", fg=C_TEXT, bg=C_BG, font=font_display(18)).pack(anchor="w")
        tk.Label(
            hdr_l,
            text="Seni tanıyan normal hafıza ile parola korumalı gizli kasa (PBKDF2 + AES Fernet) birbirinden tamamen ayrı saklanır.",
            fg=C_SUBTEXT, bg=C_BG, font=font_body(9),
        ).pack(anchor="w", pady=(3, 0))

        hdr_r = tk.Frame(hdr, bg=C_BG)
        hdr_r.pack(side="right", pady=6)
        self._mem_count_badge = tk.Label(
            hdr_r, text="0 Hafıza", fg=C_PRI, bg="#19140A",
            font=font_body_bold(9), padx=10, pady=4,
            highlightthickness=1, highlightbackground="#423011",
        )
        self._mem_count_badge.pack(side="left", padx=(0, 8))
        self._sec_count_badge = tk.Label(
            hdr_r, text="0 Gizli Kayıt", fg=C_GREEN, bg="#0B1912",
            font=font_body_bold(9), padx=10, pady=4,
            highlightthickness=1, highlightbackground="#1A422B",
        )
        self._sec_count_badge.pack(side="left", padx=(0, 10))
        tk.Button(
            hdr_r, text="↻  Yenile", command=self._refresh_memory_lists,
            fg=C_TEXT, bg=C_PANEL, activeforeground=C_PRI, activebackground=C_HOVER,
            font=font_body_bold(9), borderwidth=0, cursor="hand2",
            highlightthickness=1, highlightbackground=C_BORDER, padx=12, pady=5,
        ).pack(side="left")

        tk.Frame(v, bg=C_BORDER, height=1).pack(fill="x", padx=28)

        cols = tk.Frame(v, bg=C_BG)
        cols.pack(fill="both", expand=True, padx=28, pady=16)
        cols.grid_rowconfigure(0, weight=1)
        cols.grid_columnconfigure(0, weight=11)
        cols.grid_columnconfigure(1, weight=10)

        # ══════════════════════════════════════════════════════════════════════
        # SOL SÜTUN: KALICI HAFIZA
        # ══════════════════════════════════════════════════════════════════════
        m_card, m_in = self._make_card(cols, padx=20, pady=18)
        m_card.grid(row=0, column=0, sticky="nsew", padx=(0, 14))

        mh = tk.Frame(m_in, bg=C_CARD)
        mh.pack(fill="x", pady=(0, 10))
        tk.Label(mh, text="●  Kalıcı Hafıza", fg=C_PRI, bg=C_CARD, font=font_display(14)).pack(side="left")
        tk.Label(
            mh, text="AI Kişiselleştirme", fg=C_GOLD, bg="#1D170C",
            font=font_body_bold(9), padx=8, pady=2,
        ).pack(side="right")

        # Kısa Kullanım Rehberi Kutusu (Kalıcı Hafıza)
        m_guide = tk.Frame(m_in, bg="#111520", highlightbackground="#2A3142", highlightthickness=1)
        m_guide.pack(fill="x", pady=(0, 12))
        tk.Frame(m_guide, bg=C_PRI, width=4).pack(side="left", fill="y")
        mg_in = tk.Frame(m_guide, bg="#111520")
        mg_in.pack(side="left", fill="both", expand=True, padx=12, pady=9)
        tk.Label(
            mg_in, text="Ne için kullanılır?", fg=C_GOLD, bg="#111520",
            font=font_body_bold(9), anchor="w",
        ).pack(fill="x")
        tk.Label(
            mg_in,
            text="Adın, bölümün, sevdiğin araçlar ve aktif projelerin gibi VORION'un her sohbette hatırlamasını istediğin bilgileri tutar.",
            fg="#D6DCE8", bg="#111520", font=font_body(9), anchor="w", justify="left", wraplength=520,
        ).pack(fill="x", pady=(1, 5))
        tk.Label(
            mg_in, text="Nasıl kullanılır?", fg=C_GOLD, bg="#111520",
            font=font_body_bold(9), anchor="w",
        ).pack(fill="x")
        tk.Label(
            mg_in,
            text="Aşağıdan kategori seçip ekle veya sesli olarak \"Bunu hafızana kaydet: ...\" / \"Hafızamda neler var?\" de.",
            fg=C_SUBTEXT, bg="#111520", font=font_body(9), anchor="w", justify="left", wraplength=520,
        ).pack(fill="x", pady=(1, 0))

        # Hızlı Kategori Seçici Çipler
        self._mem_cat_var = tk.StringVar(value="tercihler")
        self._mem_cat_btns: dict[str, tk.Button] = {}
        cat_row = tk.Frame(m_in, bg=C_CARD)
        cat_row.pack(fill="x", pady=(0, 8))
        tk.Label(cat_row, text="Kategori:", fg=C_SUBTEXT, bg=C_CARD, font=font_body_bold(9)).pack(side="left", padx=(0, 8))
        for cid, clbl in (("kimlik", "Kimlik"), ("tercihler", "Tercihler"), ("projeler", "Projeler"), ("notlar", "Notlar")):
            b = tk.Button(
                cat_row, text=clbl, command=lambda c=cid: self._select_mem_category(c),
                fg="#050608" if cid == "tercihler" else C_SUBTEXT,
                bg=C_PRI if cid == "tercihler" else C_PANEL,
                activeforeground="#050608", activebackground=C_GOLD,
                font=font_body_bold(9), borderwidth=0, cursor="hand2",
                highlightthickness=1, highlightbackground=C_PRI if cid == "tercihler" else C_BORDER,
                padx=11, pady=3,
            )
            b.pack(side="left", padx=(0, 6))
            self._mem_cat_btns[cid] = b

        # Yeni Hafıza Ekleme Formu
        mf = tk.Frame(m_in, bg=C_PANEL, highlightbackground=C_BORDER, highlightthickness=1)
        mf.pack(fill="x", pady=(0, 10))
        mf_in = tk.Frame(mf, bg=C_PANEL)
        mf_in.pack(fill="x", padx=12, pady=10)
        self._mem_key_var = tk.StringVar()
        self._mem_val_var = tk.StringVar()
        tk.Label(mf_in, text="Başlık (ör. Meslek, Sevdiğim dil)", fg=C_SUBTEXT, bg=C_PANEL, font=font_body(9)).grid(row=0, column=0, sticky="w", pady=(0, 4))
        tk.Label(mf_in, text="Bilgi / Değer (ör. Python, Mekatronik)", fg=C_SUBTEXT, bg=C_PANEL, font=font_body(9)).grid(row=0, column=1, sticky="w", padx=(10, 0), pady=(0, 4))
        e_mk = tk.Entry(
            mf_in, textvariable=self._mem_key_var, width=20, fg=C_TEXT, bg=C_CARD, insertbackground=C_PRI,
            borderwidth=0, font=font_body(10), highlightthickness=1, highlightbackground=C_BORDER, highlightcolor=C_PRI,
        )
        e_mk.grid(row=1, column=0, ipady=6, sticky="ew")
        e_mv = tk.Entry(
            mf_in, textvariable=self._mem_val_var, fg=C_TEXT, bg=C_CARD, insertbackground=C_PRI,
            borderwidth=0, font=font_body(10), highlightthickness=1, highlightbackground=C_BORDER, highlightcolor=C_PRI,
        )
        e_mv.grid(row=1, column=1, padx=(10, 0), ipady=6, sticky="ew")
        e_mv.bind("<Return>", lambda _e: self._ui_add_memory())
        tk.Button(
            mf_in, text="+ Ekle", command=self._ui_add_memory,
            fg="#050608", bg=C_PRI, activeforeground="#050608", activebackground=C_GOLD,
            font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=16, pady=7,
        ).grid(row=1, column=2, padx=(10, 0))
        mf_in.columnconfigure(0, weight=2)
        mf_in.columnconfigure(1, weight=4)

        # Arama / Filtre Satırı
        s_row = tk.Frame(m_in, bg=C_CARD)
        s_row.pack(fill="x", pady=(0, 8))
        tk.Label(s_row, text="Kayıtlı Bilgiler", fg=C_TEXT, bg=C_CARD, font=font_body_bold(10)).pack(side="left")
        self._mem_search_var = tk.StringVar()
        self._mem_search_var.trace_add("write", lambda *_: self._refresh_memory_lists())
        tk.Entry(
            s_row, textvariable=self._mem_search_var, width=22, fg=C_TEXT, bg=C_PANEL, insertbackground=C_PRI,
            borderwidth=0, font=font_body(9), highlightthickness=1, highlightbackground=C_BORDER, highlightcolor=C_PRI,
        ).pack(side="right", ipady=4)
        tk.Label(s_row, text="Ara:", fg=C_SUBTEXT, bg=C_CARD, font=font_body(9)).pack(side="right", padx=(0, 6))

        # Kaydırılabilir Hafıza Listesi
        m_scroll_host = tk.Frame(m_in, bg=C_CARD)
        m_scroll_host.pack(fill="both", expand=True)
        m_canvas = tk.Canvas(m_scroll_host, bg=C_CARD, highlightthickness=0)
        m_sb = tk.Scrollbar(m_scroll_host, orient="vertical", command=m_canvas.yview)
        self._mem_list_box = tk.Frame(m_canvas, bg=C_CARD)
        self._mem_list_box.bind("<Configure>", lambda _e: m_canvas.configure(scrollregion=m_canvas.bbox("all")))
        m_win = m_canvas.create_window((0, 0), window=self._mem_list_box, anchor="nw")
        m_canvas.bind("<Configure>", lambda e: m_canvas.itemconfigure(m_win, width=e.width))
        m_canvas.configure(yscrollcommand=m_sb.set)
        m_canvas.pack(side="left", fill="both", expand=True)
        m_sb.pack(side="right", fill="y")

        # ══════════════════════════════════════════════════════════════════════
        # SAĞ SÜTUN: ŞİFRELİ GİZLİ KASA
        # ══════════════════════════════════════════════════════════════════════
        s_card, s_in = self._make_card(cols, padx=20, pady=18)
        s_card.grid(row=0, column=1, sticky="nsew")

        sh = tk.Frame(s_in, bg=C_CARD)
        sh.pack(fill="x", pady=(0, 10))
        tk.Label(sh, text="●  Şifreli Gizli Kasa", fg=C_GREEN, bg=C_CARD, font=font_display(14)).pack(side="left")
        tk.Label(
            sh, text="PBKDF2 + AES Şifreli", fg=C_GREEN, bg="#0B1E14",
            font=font_body_bold(9), padx=8, pady=2,
            highlightthickness=1, highlightbackground="#1B432C",
        ).pack(side="right")

        # Kısa Kullanım Rehberi Kutusu (Gizli Kasa)
        s_guide = tk.Frame(s_in, bg="#0D1614", highlightbackground="#1E3830", highlightthickness=1)
        s_guide.pack(fill="x", pady=(0, 12))
        tk.Frame(s_guide, bg=C_GREEN, width=4).pack(side="left", fill="y")
        sg_in = tk.Frame(s_guide, bg="#0D1614")
        sg_in.pack(side="left", fill="both", expand=True, padx=12, pady=9)
        tk.Label(
            sg_in, text="Ne için kullanılır?", fg="#4ADE80", bg="#0D1614",
            font=font_body_bold(9), anchor="w",
        ).pack(fill="x")
        tk.Label(
            sg_in,
            text="Wi-Fi şifreleri, IBAN, kurtarma kodları veya özel notları parolayla şifreleyerek saklar. Parolan olmadan çözülmez ve yapay zekaya otomatik gönderilmez.",
            fg="#D6E8DF", bg="#0D1614", font=font_body(9), anchor="w", justify="left", wraplength=460,
        ).pack(fill="x", pady=(1, 5))
        tk.Label(
            sg_in, text="Nasıl kullanılır?", fg="#4ADE80", bg="#0D1614",
            font=font_body_bold(9), anchor="w",
        ).pack(fill="x")
        tk.Label(
            sg_in,
            text="Aşağıdan başlık + gizli bilgi + parola girerek kaydet (ya da sesli: \"Bunu gizli kasaya kaydet\"). Görüntülemek için altta parolanı yazıp 'Aç'a bas.",
            fg=C_SUBTEXT, bg="#0D1614", font=font_body(9), anchor="w", justify="left", wraplength=460,
        ).pack(fill="x", pady=(1, 0))

        # Şifreli Kayıt Ekleme Formu
        sf = tk.Frame(s_in, bg=C_PANEL, highlightbackground=C_BORDER, highlightthickness=1)
        sf.pack(fill="x", pady=(0, 12))
        sf_in = tk.Frame(sf, bg=C_PANEL)
        sf_in.pack(fill="x", padx=12, pady=10)
        self._sec_key_var = tk.StringVar()
        self._sec_val_var = tk.StringVar()
        self._sec_pass_var = tk.StringVar()
        self._sec_show_pw = False

        tk.Label(sf_in, text="Başlık (ör. Ev Wi-Fi, IBAN)", fg=C_SUBTEXT, bg=C_PANEL, font=font_body(9)).grid(row=0, column=0, sticky="w", pady=(0, 4))
        tk.Entry(
            sf_in, textvariable=self._sec_key_var, fg=C_TEXT, bg=C_CARD, insertbackground=C_PRI,
            borderwidth=0, font=font_body(10), highlightthickness=1, highlightbackground=C_BORDER, highlightcolor=C_GREEN,
        ).grid(row=0, column=1, columnspan=2, sticky="ew", padx=(10, 0), pady=(0, 6), ipady=5)

        tk.Label(sf_in, text="Gizli Değer", fg=C_SUBTEXT, bg=C_PANEL, font=font_body(9)).grid(row=1, column=0, sticky="w", pady=(0, 4))
        self._sec_val_entry = tk.Entry(
            sf_in, textvariable=self._sec_val_var, show="*", fg=C_TEXT, bg=C_CARD, insertbackground=C_PRI,
            borderwidth=0, font=font_body(10), highlightthickness=1, highlightbackground=C_BORDER, highlightcolor=C_GREEN,
        )
        self._sec_val_entry.grid(row=1, column=1, columnspan=2, sticky="ew", padx=(10, 0), pady=(0, 6), ipady=5)

        tk.Label(sf_in, text="Kasa Parolası (min 4)", fg=C_SUBTEXT, bg=C_PANEL, font=font_body(9)).grid(row=2, column=0, sticky="w", pady=(0, 4))
        self._sec_pass_entry = tk.Entry(
            sf_in, textvariable=self._sec_pass_var, show="*", fg=C_TEXT, bg=C_CARD, insertbackground=C_PRI,
            borderwidth=0, font=font_body(10), highlightthickness=1, highlightbackground=C_BORDER, highlightcolor=C_GREEN,
        )
        self._sec_pass_entry.grid(row=2, column=1, sticky="ew", padx=(10, 6), pady=(0, 6), ipady=5)
        self._sec_pass_entry.bind("<Return>", lambda _e: self._ui_add_secret())
        self._sec_eye_btn = tk.Button(
            sf_in, text="Göster", command=self._toggle_secret_mask,
            fg=C_SUBTEXT, bg=C_CARD, activeforeground=C_TEXT, activebackground=C_HOVER,
            font=font_body_bold(9), borderwidth=0, cursor="hand2",
            highlightthickness=1, highlightbackground=C_BORDER, padx=10, pady=4,
        )
        self._sec_eye_btn.grid(row=2, column=2, pady=(0, 6))
        sf_in.columnconfigure(1, weight=1)

        btn_row = tk.Frame(sf_in, bg=C_PANEL)
        btn_row.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(4, 0))
        tk.Button(
            btn_row, text="✓  Şifrele ve Kasaya Kaydet", command=self._ui_add_secret,
            fg="#050608", bg=C_GREEN, activeforeground="#050608", activebackground="#4ADE80",
            font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=16, pady=7,
        ).pack(side="left")
        self._sec_status_lbl = tk.Label(btn_row, text="", fg=C_GREEN, bg=C_PANEL, font=font_body(9))
        self._sec_status_lbl.pack(side="left", padx=(12, 0))

        # Kasa Açma & Görüntüleme Paneli
        uf = tk.Frame(s_in, bg=C_CARD)
        uf.pack(fill="x", pady=(0, 8))
        tk.Label(uf, text="Kayıtlı Gizli Başlıklar (Açmak için parolayı girip 'Aç'a bas)", fg=C_TEXT, bg=C_CARD, font=font_body_bold(9)).pack(anchor="w")
        self._sec_unlock_pass = tk.StringVar()
        up_row = tk.Frame(uf, bg=C_CARD)
        up_row.pack(fill="x", pady=(6, 6))
        tk.Label(up_row, text="Açma Parolası:", fg=C_SUBTEXT, bg=C_CARD, font=font_body(9)).pack(side="left")
        tk.Entry(
            up_row, textvariable=self._sec_unlock_pass, show="*", fg=C_TEXT, bg=C_PANEL,
            insertbackground=C_PRI, borderwidth=0, font=font_body(10),
            highlightthickness=1, highlightbackground=C_BORDER, highlightcolor=C_PRI,
        ).pack(side="left", fill="x", expand=True, padx=(8, 0), ipady=5)

        self._sec_last_revealed = ""
        self._sec_reveal_box = tk.Frame(uf, bg="#111916", highlightbackground="#1F4432", highlightthickness=1)
        self._sec_reveal_lbl = tk.Label(
            self._sec_reveal_box, text="", fg="#4ADE80", bg="#111916",
            font=font_body_bold(10), anchor="w", justify="left", wraplength=340,
        )
        self._sec_reveal_lbl.pack(side="left", fill="x", expand=True, padx=10, pady=7)
        self._sec_copy_btn = tk.Button(
            self._sec_reveal_box, text="Kopyala", command=self._copy_revealed_secret,
            fg="#050608", bg=C_PRI, activeforeground="#050608", activebackground=C_GOLD,
            font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=10, pady=4,
        )
        self._sec_copy_btn.pack(side="right", padx=(4, 4), pady=5)
        tk.Button(
            self._sec_reveal_box, text="Gizle", command=self._hide_revealed_secret,
            fg=C_SUBTEXT, bg="#111916", activeforeground=C_TEXT, activebackground=C_HOVER,
            font=font_body(9), borderwidth=0, cursor="hand2", padx=8, pady=4,
        ).pack(side="right", pady=5)

        # Kaydırılabilir Kasa Başlıkları
        s_scroll_host = tk.Frame(s_in, bg=C_CARD)
        s_scroll_host.pack(fill="both", expand=True)
        s_canvas = tk.Canvas(s_scroll_host, bg=C_CARD, highlightthickness=0)
        s_sb = tk.Scrollbar(s_scroll_host, orient="vertical", command=s_canvas.yview)
        self._sec_list_box = tk.Frame(s_canvas, bg=C_CARD)
        self._sec_list_box.bind("<Configure>", lambda _e: s_canvas.configure(scrollregion=s_canvas.bbox("all")))
        s_win = s_canvas.create_window((0, 0), window=self._sec_list_box, anchor="nw")
        s_canvas.bind("<Configure>", lambda e: s_canvas.itemconfigure(s_win, width=e.width))
        s_canvas.configure(yscrollcommand=s_sb.set)
        s_canvas.pack(side="left", fill="both", expand=True)
        s_sb.pack(side="right", fill="y")

    def _select_mem_category(self, cat: str):
        self._mem_cat_var.set(cat)
        for cid, btn in getattr(self, "_mem_cat_btns", {}).items():
            active = (cid == cat)
            btn.configure(
                fg="#050608" if active else C_SUBTEXT,
                bg=C_PRI if active else C_PANEL,
                highlightbackground=C_PRI if active else C_BORDER,
            )

    def _toggle_secret_mask(self):
        self._sec_show_pw = not getattr(self, "_sec_show_pw", False)
        ch = "" if self._sec_show_pw else "*"
        self._sec_val_entry.configure(show=ch)
        self._sec_pass_entry.configure(show=ch)
        self._sec_eye_btn.configure(text="Gizle" if self._sec_show_pw else "Göster")

    def _copy_revealed_secret(self):
        if not self._sec_last_revealed:
            return
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(self._sec_last_revealed)
            self._sec_copy_btn.configure(text="Kopyalandı ✓", bg=C_GREEN)
            self.root.after(1500, lambda: self._sec_copy_btn.configure(text="Kopyala", bg=C_PRI))
        except Exception:
            pass

    def _hide_revealed_secret(self):
        self._sec_last_revealed = ""
        self._sec_reveal_lbl.configure(text="")
        self._sec_reveal_box.pack_forget()

    def _refresh_memory_lists(self):
        # Persistent memory
        for w in self._mem_list_box.winfo_children():
            w.destroy()
        mem = load_memory()
        all_rows: list[tuple[str, str, str]] = []
        for cat, bucket in mem.items():
            if isinstance(bucket, dict):
                for k, v in bucket.items():
                    val = v.get("value", v) if isinstance(v, dict) else v
                    all_rows.append((str(cat), str(k), str(val)))
            else:
                all_rows.append(("genel", str(cat), str(bucket)))

        if hasattr(self, "_mem_count_badge"):
            self._mem_count_badge.configure(text=f"{len(all_rows)} Hafıza")

        q = (self._mem_search_var.get().strip().lower() if hasattr(self, "_mem_search_var") else "")
        rows = [r for r in all_rows if not q or q in r[0].lower() or q in r[1].lower() or q in r[2].lower()]

        if not rows:
            empty_txt = (
                "Aramayla eşleşen kayıt bulunamadı."
                if q else
                "Henüz kalıcı hafıza kaydı yok.\nYukarıdan ekleyebilir veya sesli olarak \"Bunu hafızana kaydet\" diyebilirsin."
            )
            tk.Label(
                self._mem_list_box, text=empty_txt, fg=C_MID, bg=C_CARD,
                font=font_body(9), justify="center",
            ).pack(pady=28)
        else:
            cat_colors = {
                "kimlik": ("#38BDF8", "#0C1D2B"),
                "tercihler": (C_PRI, "#1F170A"),
                "projeler": ("#C084FC", "#1B1126"),
                "notlar": ("#4ADE80", "#0C1E14"),
            }
            for cat, k, val in rows[:40]:
                r = tk.Frame(self._mem_list_box, bg=C_PANEL, highlightbackground=C_BORDER, highlightthickness=1)
                r.pack(fill="x", pady=4, padx=(0, 4))
                top_r = tk.Frame(r, bg=C_PANEL)
                top_r.pack(fill="x", padx=10, pady=(7, 3))
                fg_c, bg_c = cat_colors.get(cat.lower(), (C_GOLD, "#1B1810"))
                tk.Label(
                    top_r, text=cat.upper(), fg=fg_c, bg=bg_c,
                    font=font_body_bold(9), padx=7, pady=1,
                ).pack(side="left", padx=(0, 8))
                tk.Label(top_r, text=k, fg=C_TEXT, bg=C_PANEL, font=font_body_bold(10)).pack(side="left")
                tk.Button(
                    top_r, text="Sil", command=lambda c=cat, key=k: self._ui_delete_memory(c, key),
                    fg=C_SUBTEXT, bg=C_PANEL, activeforeground=C_RED, activebackground=C_PANEL,
                    font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=6,
                ).pack(side="right")
                short_v = val if len(val) <= 130 else val[:127] + "..."
                tk.Label(
                    r, text=short_v, fg="#CBD5E1", bg=C_PANEL,
                    font=font_body(9), anchor="w", justify="left", wraplength=500,
                ).pack(fill="x", padx=10, pady=(0, 8))

        # Secret vault keys
        for w in self._sec_list_box.winfo_children():
            w.destroy()
        keys = list_secret_keys()
        if hasattr(self, "_sec_count_badge"):
            self._sec_count_badge.configure(text=f"{len(keys)} Gizli Kayıt")
        if not keys:
            tk.Label(
                self._sec_list_box,
                text="Şifreli kasada henüz kayıt yok.\nÖrn. Wi-Fi şifresi veya IBAN ekleyip parolanla kilitleyebilirsin.",
                fg=C_MID, bg=C_CARD, font=font_body(9), justify="center",
            ).pack(pady=24)
        else:
            for k in keys[:30]:
                r = tk.Frame(self._sec_list_box, bg=C_PANEL, highlightbackground=C_BORDER, highlightthickness=1)
                r.pack(fill="x", pady=4, padx=(0, 4))
                tk.Label(r, text=f"●  {k}", fg=C_TEXT, bg=C_PANEL, font=font_body_bold(10)).pack(side="left", padx=12, pady=8)
                tk.Button(
                    r, text="Sil", command=lambda key=k: self._ui_delete_secret(key),
                    fg=C_RED, bg=C_PANEL, activeforeground="#FFFFFF", activebackground=C_RED,
                    font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=10, pady=4,
                ).pack(side="right", padx=(2, 8))
                tk.Button(
                    r, text="Aç", command=lambda key=k: self._ui_reveal_secret(key),
                    fg="#050608", bg=C_PRI, activeforeground="#050608", activebackground=C_GOLD,
                    font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=14, pady=4,
                ).pack(side="right", padx=4)

    def _ui_add_memory(self):
        cat = self._mem_cat_var.get().strip() or "genel"
        k = self._mem_key_var.get().strip()
        v = self._mem_val_var.get().strip()
        if not k or not v:
            return
        update_memory({cat: {k: v}})
        self._mem_key_var.set("")
        self._mem_val_var.set("")
        self._refresh_memory_lists()
        self.write_log(f"SYS: Hafızaya kaydedildi ({cat}/{k}).")

    def _ui_delete_memory(self, cat: str, key: str):
        delete_memory(category=cat, key=key)
        self._refresh_memory_lists()

    def _ui_add_secret(self):
        msg = save_secret(self._sec_key_var.get(), self._sec_val_var.get(), self._sec_pass_var.get())
        self._sec_status_lbl.configure(text=msg, fg=C_GREEN if "kaydedildi" in msg else C_RED)
        if "kaydedildi" in msg:
            self._sec_key_var.set("")
            self._sec_val_var.set("")
            self._sec_pass_var.set("")
            self._refresh_memory_lists()

    def _ui_reveal_secret(self, key: str):
        ok, res = get_secret(key, self._sec_unlock_pass.get())
        self._sec_reveal_box.pack(fill="x", pady=(4, 2))
        if ok:
            self._sec_last_revealed = str(res)
            self._sec_reveal_box.configure(bg="#111916", highlightbackground="#1F4432")
            self._sec_reveal_lbl.configure(text=f"✓  {key}:  {res}", fg="#4ADE80", bg="#111916")
            self._sec_copy_btn.configure(state="normal")
        else:
            self._sec_last_revealed = ""
            self._sec_reveal_box.configure(bg="#1D1114", highlightbackground="#4B1F27")
            self._sec_reveal_lbl.configure(text=f"✕  {res}", fg="#FCA5A5", bg="#1D1114")
            self._sec_copy_btn.configure(state="disabled")

    def _ui_delete_secret(self, key: str):
        res = delete_secret(key, self._sec_unlock_pass.get())
        self._sec_reveal_box.pack(fill="x", pady=(4, 2))
        self._sec_last_revealed = ""
        ok = "silindi" in res
        self._sec_reveal_box.configure(bg="#1A160E" if ok else "#1D1114", highlightbackground="#423315" if ok else "#4B1F27")
        self._sec_reveal_lbl.configure(text=res, fg=C_GOLD if ok else "#FCA5A5", bg="#1A160E" if ok else "#1D1114")
        self._sec_copy_btn.configure(state="disabled")
        self._refresh_memory_lists()

    # ── VIEW 3: ARAÇLAR KATALOĞU ─────────────────────────────────────────────
    def _build_tools_view(self):
        v = tk.Frame(self._content_host, bg=C_BG)
        self._views["tools"] = v

        hdr = tk.Frame(v, bg=C_BG)
        hdr.pack(fill="x", padx=28, pady=(20, 12))
        left_h = tk.Frame(hdr, bg=C_BG)
        left_h.pack(side="left")
        tk.Label(left_h, text="Otomasyon ve Araç Kataloğu", fg=C_TEXT, bg=C_BG, font=font_display(18)).pack(anchor="w")
        tk.Label(
            left_h, text="V.O.R.I.O.N çekirdeğine bağlı gerçek zamanlı sistem, görüş, medya ve iletişim araçları.",
            fg=C_SUBTEXT, bg=C_BG, font=font_body(9),
        ).pack(anchor="w", pady=(3, 0))

        self._tool_cat = "Tümü"
        cat_bar = tk.Frame(hdr, bg=C_PANEL, highlightbackground=C_BORDER, highlightthickness=1, padx=3, pady=3)
        cat_bar.pack(side="right", pady=8)
        self._tool_cat_btns: dict[str, tk.Button] = {}
        for cat in ("Tümü", "Görüş & Medya", "Sistem", "Üretkenlik", "İletişim"):
            b = tk.Button(
                cat_bar, text=cat, command=lambda c=cat: self._set_tool_category(c),
                fg=C_PRI if cat == "Tümü" else C_SUBTEXT,
                bg=C_HOVER if cat == "Tümü" else C_PANEL,
                font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=10, pady=4,
            )
            b.pack(side="left", padx=1)
            self._tool_cat_btns[cat] = b

        tk.Frame(v, bg=C_BORDER, height=1).pack(fill="x", padx=28)

        self._tools_grid = tk.Frame(v, bg=C_BG)
        self._tools_grid.pack(fill="both", expand=True, padx=28, pady=18)
        self._render_tools_grid()

    def _set_tool_category(self, cat: str):
        self._tool_cat = cat
        for c, b in self._tool_cat_btns.items():
            b.configure(fg=C_PRI if c == cat else C_SUBTEXT, bg=C_HOVER if c == cat else C_PANEL)
        self._render_tools_grid()

    def _render_tools_grid(self):
        for w in self._tools_grid.winfo_children():
            w.destroy()
        cat_accent = {
            "Görüş & Medya": "#F59E0B",
            "Sistem": "#38BDF8",
            "Üretkenlik": "#22C55E",
            "İletişim": "#A78BFA",
        }
        items = [t for t in VORION_TOOLS if self._tool_cat == "Tümü" or t[1] == self._tool_cat]
        for col in range(3):
            self._tools_grid.columnconfigure(col, weight=1, uniform="toolcol")
        for idx, (title, cat, fn_name, desc, sample) in enumerate(items):
            r, c = divmod(idx, 3)
            accent = cat_accent.get(cat, C_PRI)
            card = tk.Frame(self._tools_grid, bg=C_CARD, highlightbackground=C_BORDER, highlightthickness=1)
            card.grid(row=r, column=c, sticky="nsew", padx=8, pady=8)
            # Üst kategori renk şeridi
            tk.Frame(card, bg=accent, height=3).pack(fill="x", side="top")
            inner = tk.Frame(card, bg=C_CARD)
            inner.pack(fill="both", expand=True, padx=16, pady=12)

            card.bind("<Enter>", lambda _e, cd=card, ac=accent: cd.configure(highlightbackground=ac))
            card.bind("<Leave>", lambda _e, cd=card: cd.configure(highlightbackground=C_BORDER))

            top_row = tk.Frame(inner, bg=C_CARD)
            top_row.pack(fill="x", pady=(0, 6))
            tk.Label(
                top_row, text=cat.upper(), fg=accent, bg=C_PANEL,
                font=font_body_bold(7), padx=7, pady=2,
            ).pack(side="left")

            tk.Label(inner, text=title, fg=C_TEXT, bg=C_CARD, font=font_display(12), anchor="w").pack(fill="x", pady=(2, 4))
            tk.Label(
                inner, text=desc, fg=C_SUBTEXT, bg=C_CARD, font=font_body(9),
                anchor="w", justify="left", wraplength=320,
            ).pack(fill="x", pady=(0, 12))

            ft = tk.Frame(inner, bg=C_CARD)
            ft.pack(fill="x", side="bottom")
            run_b = tk.Button(
                ft, text="▶  Başlat", command=lambda s=sample: self._run_tool_from_catalog(s),
                fg=C_TEXT, bg=C_PANEL, activeforeground="#050608", activebackground=accent,
                font=font_body_bold(9), borderwidth=0, cursor="hand2",
                highlightthickness=1, highlightbackground=C_BORDER, padx=14, pady=5,
            )
            run_b.pack(fill="x")
            run_b.bind("<Enter>", lambda _e, bt=run_b, ac=accent: bt.configure(bg=ac, fg="#050608", highlightbackground=ac))
            run_b.bind("<Leave>", lambda _e, bt=run_b: bt.configure(bg=C_PANEL, fg=C_TEXT, highlightbackground=C_BORDER))

    def _run_tool_from_catalog(self, sample: str):
        if sample == "__open_pc_agent__":
            self._open_pc_agent_dialog()
            return
        if sample == "__toggle_live_vision__":
            self._toggle_live_screen_guide()
            return
        if sample == "__open_deep_research__":
            self._prompt_deep_research()
            return
        self._switch_nav("hud")
        if sample == "__toggle_cam__":
            self._toggle_webcam_ui()
        elif sample == "__prefill_wa__":
            self._prefill_whatsapp()
        else:
            self._send_quick_command(sample)

    # ── VIEW 4A: MOBİL UZAKTAN ERİŞİM (MODERN & SADE) ───────────────────────
    def _build_remote_view(self):
        v = tk.Frame(self._content_host, bg=C_BG)
        self._views["remote"] = v

        hdr = tk.Frame(v, bg=C_BG)
        hdr.pack(fill="x", padx=28, pady=(20, 12))
        hdr_top = tk.Frame(hdr, bg=C_BG)
        hdr_top.pack(fill="x")
        tk.Label(hdr_top, text="Mobil Erişim & Telefon Bağlantısı", fg=C_TEXT, bg=C_BG, font=font_display(18)).pack(side="left")
        self._remote_status_lbl = tk.Label(hdr_top, text="● Kapalı", fg=C_SUBTEXT, bg=C_PANEL, font=font_body_bold(9), padx=10, pady=4, highlightthickness=1, highlightbackground=C_BORDER)
        self._remote_status_lbl.pack(side="right")
        tk.Label(
            hdr,
            text="Telefon uygulamasından tek tık QR kod tarayarak veya uzak hesabınla bilgisayarına bağlan.",
            fg=C_SUBTEXT, bg=C_BG, font=font_body(9),
        ).pack(anchor="w", pady=(4, 0))
        tk.Frame(v, bg=C_BORDER, height=1).pack(fill="x", padx=28)

        cols = tk.Frame(v, bg=C_BG)
        cols.pack(fill="both", expand=True, padx=28, pady=18)
        cols.grid_rowconfigure(0, weight=1)
        cols.grid_columnconfigure(0, weight=5)
        cols.grid_columnconfigure(1, weight=6)

        # ── SOL SÜTUN: Hızlı QR Eşleştirme + Bağlantı Kontrolü + Tailscale ──
        rm_card, rm_in = self._make_card(cols, padx=22, pady=20)
        rm_card.grid(row=0, column=0, sticky="nsew", padx=(0, 14))

        tk.Label(rm_in, text="📱  Hızlı Bağlantı (Önerilen)", fg=C_PRI, bg=C_CARD, font=font_display(13)).pack(anchor="w", pady=(0, 6))
        self._remote_hint_lbl = tk.Label(
            rm_in,
            text="Telefonunda V.O.R.I.O.N uygulamasını aç ve QR kodunu okut — Wi-Fi, 4.5G veya Tailscale üzerinden otomatik bağlanır.",
            fg=C_SUBTEXT, bg=C_CARD, font=font_body(9), anchor="w", justify="left", wraplength=440,
        )
        self._remote_hint_lbl.pack(fill="x", pady=(0, 14))

        tk.Button(
            rm_in, text="📷  QR Kod ile Telefonu Eşleştir", command=self._open_qr_pairing_modal,
            fg="#050608", bg=C_PRI, activeforeground="#050608", activebackground=C_GOLD,
            font=font_body_bold(11), borderwidth=0, cursor="hand2", pady=11,
        ).pack(fill="x", pady=(0, 10))

        self._remote_toggle_btn = tk.Button(
            rm_in, text="▶  Uzaktan Erişimi Başlat", command=self._click_remote_toggle,
            fg=C_TEXT, bg=C_PANEL, activeforeground=C_PRI, activebackground=C_HOVER,
            font=font_body_bold(10), borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER,
            cursor="hand2", pady=9,
        )
        self._remote_toggle_btn.pack(fill="x", pady=(0, 14))

        # 🌐 Tailscale & Güvenlik Duvarı Kutusu
        ts_box = tk.Frame(rm_in, bg=C_PANEL, highlightbackground=C_BORDER, highlightthickness=1)
        ts_box.pack(fill="x", pady=(0, 14))
        ts_in = tk.Frame(ts_box, bg=C_PANEL)
        ts_in.pack(fill="x", padx=14, pady=12)
        tk.Label(ts_in, text="🌐  Tailscale & Uzaktan Uyandırma (WOL)", fg=C_PRI, bg=C_PANEL, font=font_body_bold(9)).pack(anchor="w")
        self._tailscale_url_val = ""
        self._tailscale_info_lbl = tk.Label(
            ts_in,
            text="Tailscale kontrol ediliyor...",
            fg=C_SUBTEXT, bg=C_PANEL, font=font_body(8), anchor="w", justify="left", wraplength=420,
        )
        self._tailscale_info_lbl.pack(fill="x", pady=(4, 10))

        ts_btns = tk.Frame(ts_in, bg=C_PANEL)
        ts_btns.pack(fill="x", pady=(0, 6))
        tk.Button(
            ts_btns, text="⚡ Tailscale Bağla", command=self._connect_tailscale_now,
            fg="#050608", bg=C_GREEN, activeforeground="#050608", activebackground=C_PRI,
            font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=10, pady=5,
        ).pack(side="left", padx=(0, 6))
        tk.Button(
            ts_btns, text="📋 URL Kopyala", command=self._copy_tailscale_url,
            fg=C_TEXT, bg=C_CARD, activeforeground=C_PRI, activebackground=C_HOVER,
            font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=10, pady=5,
        ).pack(side="left", padx=(0, 6))
        tk.Button(
            ts_btns, text="📖 Rehber", command=self._open_tailscale_guide_modal,
            fg=C_PRI, bg=C_CARD, activeforeground="#050608", activebackground=C_PRI,
            font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=10, pady=5,
        ).pack(side="left")

        tk.Button(
            ts_in, text="🛡  Güvenlik Duvarı Port 8765 İzni Ver",
            command=self._allow_firewall_port_8765,
            fg=C_SUBTEXT, bg=C_CARD, activeforeground=C_PRI, activebackground=C_HOVER,
            font=font_body(8), borderwidth=0, cursor="hand2", padx=10, pady=5,
        ).pack(anchor="w")

        tk.Button(
            rm_in, text="🚨  Acil Bağlantı Kes / Anahtarı Yenile", command=self._click_emergency_rotate,
            fg=C_RED, bg="#1B0D10", activeforeground="#FFFFFF", activebackground=C_RED,
            font=font_body_bold(9), borderwidth=0, highlightthickness=1, highlightbackground="#5C1D28",
            cursor="hand2", pady=8,
        ).pack(side="bottom", fill="x")

        # ── SAĞ SÜTUN: Sekmeli Uzak Hesap & Şifre Yönetimi ──────────────────
        g_card, g_in = self._make_card(cols, padx=22, pady=20)
        g_card.grid(row=0, column=1, sticky="nsew")

        tk.Label(g_in, text="🔐  Uzak Erişim Hesabı & Şifre", fg=C_PRI, bg=C_CARD, font=font_display(13)).pack(anchor="w", pady=(0, 10))

        rm_tabs = tk.Frame(g_in, bg=C_PANEL, padx=4, pady=4, highlightthickness=1, highlightbackground=C_BORDER)
        rm_tabs.pack(fill="x", pady=(0, 14))

        self._rm_user_var = tk.StringVar()
        self._rm_pass_var = tk.StringVar()
        self._rm_gmail_var = tk.StringVar()
        self._rm_gmail_app_var = tk.StringVar()
        self._rm_otp_var = tk.StringVar()
        self._rm_reset_pass_var = tk.StringVar()
        self._rm_cur_pass_var = tk.StringVar()
        self._rm_new_pass_var = tk.StringVar()

        pane_host = tk.Frame(g_in, bg=C_CARD)
        pane_host.pack(fill="both", expand=True)

        p_acc = tk.Frame(pane_host, bg=C_CARD)
        p_chg = tk.Frame(pane_host, bg=C_CARD)
        p_rst = tk.Frame(pane_host, bg=C_CARD)

        def _rm_input(parent, lbl: str, var: tk.StringVar, secret: bool = False):
            tk.Label(parent, text=lbl, fg=C_SUBTEXT, bg=C_CARD, font=font_body_bold(8), anchor="w").pack(fill="x")
            tk.Entry(
                parent, textvariable=var, show="•" if secret else "", fg=C_TEXT, bg=C_PANEL,
                insertbackground=C_PRI, borderwidth=0, font=font_body(10),
                highlightthickness=1, highlightbackground=C_BORDER, highlightcolor=C_PRI,
            ).pack(fill="x", pady=(3, 10), ipady=7)

        # Sekme 1: Hesap Bilgileri
        _rm_input(p_acc, "Kullanıcı Adı", self._rm_user_var)
        _rm_input(p_acc, "Şifre (en az 4 karakter)", self._rm_pass_var, secret=True)
        _rm_input(p_acc, "Gmail Adresi (şifre kurtarma için)", self._rm_gmail_var)
        _rm_input(p_acc, "Gmail Uygulama Şifresi (16 hane · isteğe bağlı)", self._rm_gmail_app_var, secret=True)
        tk.Button(
            p_acc, text="💾  Hesabı Kaydet", command=self._click_remote_save_account,
            fg="#050608", bg=C_PRI, activeforeground="#050608", activebackground=C_GOLD,
            font=font_body_bold(10), borderwidth=0, cursor="hand2", pady=9,
        ).pack(fill="x", pady=(2, 8))
        self._rm_acc_msg = tk.Label(p_acc, text="", fg=C_GREEN, bg=C_CARD, font=font_body(8), anchor="w", justify="left", wraplength=440)
        self._rm_acc_msg.pack(fill="x")

        # Sekme 2: Şifre Değiştir
        _rm_input(p_chg, "Mevcut Şifre", self._rm_cur_pass_var, secret=True)
        _rm_input(p_chg, "Yeni Şifre (en az 4 karakter)", self._rm_new_pass_var, secret=True)
        tk.Button(
            p_chg, text="✓  Şifreyi Güncelle", command=self._click_change_password,
            fg="#050608", bg=C_PRI, activeforeground="#050608", activebackground=C_GOLD,
            font=font_body_bold(10), borderwidth=0, cursor="hand2", pady=9,
        ).pack(fill="x", pady=(4, 8))
        self._rm_chg_msg = tk.Label(p_chg, text="", fg=C_GOLD, bg=C_CARD, font=font_body(8), anchor="w", justify="left", wraplength=440)
        self._rm_chg_msg.pack(fill="x")

        # Sekme 3: Şifremi Unuttum (Gmail OTP)
        tk.Label(
            p_rst, text="Kayıtlı Gmail adresine 6 haneli tek kullanımlık kod gönderilir.",
            fg=C_SUBTEXT, bg=C_CARD, font=font_body(8), anchor="w", justify="left", wraplength=440,
        ).pack(fill="x", pady=(0, 10))
        tk.Button(
            p_rst, text="✉  Gmail'e 6 Haneli Doğrulama Kodu Gönder", command=self._click_forgot_password,
            fg=C_PRI, bg=C_PANEL, activeforeground="#050608", activebackground=C_PRI,
            font=font_body_bold(9), borderwidth=0, highlightthickness=1, highlightbackground=C_PRI,
            cursor="hand2", pady=8,
        ).pack(fill="x", pady=(0, 12))
        _rm_input(p_rst, "6 Haneli Gmail Doğrulama Kodu", self._rm_otp_var)
        _rm_input(p_rst, "Yeni Şifre", self._rm_reset_pass_var, secret=True)
        tk.Button(
            p_rst, text="✓  Kodu Doğrula ve Şifreyi Sıfırla", command=self._click_reset_password,
            fg="#050608", bg=C_GREEN, activeforeground="#050608", activebackground=C_PRI,
            font=font_body_bold(10), borderwidth=0, cursor="hand2", pady=9,
        ).pack(fill="x", pady=(2, 8))
        self._rm_reset_msg = tk.Label(p_rst, text="", fg=C_GOLD, bg=C_CARD, font=font_body(8), anchor="w", justify="left", wraplength=440)
        self._rm_reset_msg.pack(fill="x")

        tab_btns: dict[str, tk.Button] = {}
        panes = {"acc": p_acc, "chg": p_chg, "rst": p_rst}

        def _show_rm_tab(tid: str):
            for k, fr in panes.items():
                if k == tid:
                    fr.pack(fill="both", expand=True)
                else:
                    fr.pack_forget()
            for k, b in tab_btns.items():
                act = (k == tid)
                b.configure(bg=C_PRI if act else C_PANEL, fg="#050608" if act else C_SUBTEXT)

        for tid, label in (("acc", "👤 Hesap"), ("chg", "↻ Şifre Değiştir"), ("rst", "✉ Şifremi Unuttum")):
            b = tk.Button(
                rm_tabs, text=label, command=lambda t=tid: _show_rm_tab(t),
                font=font_body_bold(8), borderwidth=0, cursor="hand2", pady=6,
            )
            b.pack(side="left", fill="x", expand=True, padx=2)
            tab_btns[tid] = b
        _show_rm_tab("acc")

    # ── VIEW 4: AYARLAR & DEBUG ──────────────────────────────────────────────
    def _build_settings_view(self):
        v = tk.Frame(self._content_host, bg=C_BG)
        self._views["settings"] = v

        hdr = tk.Frame(v, bg=C_BG)
        hdr.pack(fill="x", padx=28, pady=(20, 12))
        tk.Label(hdr, text="Sistem Ayarları ve Günlük", fg=C_TEXT, bg=C_BG, font=font_display(18)).pack(anchor="w")
        tk.Label(
            hdr, text="Gemini API anahtarı, ses profili, ses efektleri, Windows entegrasyonu ve anlık debug kayıtları.",
            fg=C_SUBTEXT, bg=C_BG, font=font_body(9),
        ).pack(anchor="w", pady=(3, 0))
        tk.Frame(v, bg=C_BORDER, height=1).pack(fill="x", padx=28)

        cols = tk.Frame(v, bg=C_BG)
        cols.pack(fill="both", expand=True, padx=28, pady=18)
        cols.grid_rowconfigure(0, weight=1)
        cols.grid_columnconfigure(0, weight=5)
        cols.grid_columnconfigure(1, weight=6)

        # Left: Controls
        l_card, l_in = self._make_card(cols, padx=18, pady=16)
        l_card.grid(row=0, column=0, sticky="nsew", padx=(0, 14))

        # API & Status
        api_row = tk.Frame(l_in, bg=C_CARD)
        api_row.pack(fill="x", pady=(0, 14))
        self._settings_status_primary = tk.Label(api_row, text="", fg=C_GREEN, bg=C_CARD, font=font_body_bold(10))
        self._settings_status_primary.pack(side="left")
        tk.Button(
            api_row, text="⚙ API Anahtarı & Şehir", command=self._open_api_settings,
            fg="#050608", bg=C_PRI, activeforeground="#050608", activebackground=C_GOLD,
            font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=12, pady=6,
        ).pack(side="right")

        tk.Frame(l_in, bg=C_DIVIDER, height=1).pack(fill="x", pady=(0, 12))

        # Voice Selector Grid (Türkçe Ses Profili İsimleri)
        tk.Label(l_in, text="Ses Profili", fg=C_PRI, bg=C_CARD, font=font_body_bold(9)).pack(anchor="w")
        v_grid = tk.Frame(l_in, bg=C_CARD)
        v_grid.pack(fill="x", pady=(8, 14))
        self._voice_btns: dict[str, tk.Button] = {}
        for idx, voice in enumerate(VOICES):
            r, c = divmod(idx, 4)
            active = (voice == self._current_voice)
            b = tk.Button(
                v_grid, text=voice_display_name(voice), command=lambda vn=voice: self._on_voice_select(vn),
                fg="#050608" if active else C_TEXT,
                bg=C_PRI if active else C_PANEL,
                activeforeground="#050608", activebackground=C_GOLD,
                font=font_body_bold(8), borderwidth=0, cursor="hand2",
                highlightthickness=1, highlightbackground=C_PRI if active else C_BORDER, pady=6,
            )
            b.grid(row=r, column=c, sticky="ew", padx=3, pady=3)
            self._voice_btns[voice] = b
        for c in range(4):
            v_grid.columnconfigure(c, weight=1)

        tk.Frame(l_in, bg=C_DIVIDER, height=1).pack(fill="x", pady=(0, 12))

        # SFX Controls
        sfx_row = tk.Frame(l_in, bg=C_CARD)
        sfx_row.pack(fill="x", pady=(0, 8))
        self._volume_label = tk.Label(
            sfx_row, text=f"SFX Ses Seviyesi · %{int(self.sound.get_volume() * 100)}",
            fg=C_TEXT, bg=C_CARD, font=font_body_bold(9),
        )
        self._volume_label.pack(side="left")
        self._sfx_btn = tk.Button(
            sfx_row, text="♪ SFX Açık", command=self._toggle_sfx,
            fg=C_PRI, bg="#1B160D", activeforeground="#050608", activebackground=C_PRI,
            font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=10, pady=4,
        )
        self._sfx_btn.pack(side="right")

        self._volume_scale = tk.Scale(
            l_in, from_=0, to=100, orient="horizontal", showvalue=False,
            resolution=1, troughcolor="#1C1F2B", bg=C_CARD, fg=C_TEXT,
            activebackground=C_PRI, highlightthickness=0, borderwidth=0, sliderlength=16, width=8,
            command=self._on_volume_change,
        )
        self._volume_scale.set(int(self.sound.get_volume() * 100))
        self._volume_scale.pack(fill="x", pady=(0, 12))

        # Vori Maskot Aç/Kapat & Odak Modu Ayarı
        self._mascot_visible_on = bool(get_app_config_value("mascot_enabled", True))
        self._mascot_reading_on = bool(get_app_config_value("mascot_focus_reading", True))
        self._manual_focus_on = False
        vori_row = tk.Frame(l_in, bg=C_CARD)
        vori_row.pack(fill="x", pady=(0, 12))
        self._mascot_vis_btn = tk.Button(
            vori_row,
            text="🤖 Vori Maskotu: AÇIK" if self._mascot_visible_on else "🤖 Vori Maskotu: KAPALI",
            command=self._toggle_mascot_visibility,
            fg=C_PRI if self._mascot_visible_on else C_SUBTEXT,
            bg="#1B160D" if self._mascot_visible_on else C_PANEL,
            activeforeground="#050608", activebackground=C_PRI,
            font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=10, pady=5,
        )
        self._mascot_vis_btn.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self._focus_mode_btn = tk.Button(
            vori_row, text="🎯 Odak Modu", command=self._toggle_manual_focus_mode,
            fg=C_TEXT, bg=C_PANEL, activeforeground="#050608", activebackground=C_PRI,
            font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=10, pady=5,
        )
        self._focus_mode_btn.pack(side="right")

        tk.Frame(l_in, bg=C_DIVIDER, height=1).pack(fill="x", pady=(0, 12))

        # Windows Integration
        tk.Label(l_in, text="Windows Entegrasyonu", fg=C_PRI, bg=C_CARD, font=font_body_bold(9)).pack(anchor="w", pady=(0, 8))
        on = self._is_autostart_installed()
        self._autostart_btn = tk.Button(
            l_in,
            text=f"{'◉' if on else '○'}  Windows Açılışında Başlat  {'[AÇIK]' if on else '[KAPALI]'}",
            command=self._toggle_autostart,
            fg=C_GREEN if on else C_SUBTEXT, bg=C_PANEL,
            activeforeground=C_TEXT, activebackground=C_HOVER,
            font=font_body_bold(9), borderwidth=0, cursor="hand2",
            highlightthickness=1, highlightbackground=C_BORDER, pady=7,
        )
        self._autostart_btn.pack(fill="x", pady=(0, 8))

        self._shortcut_btn = tk.Button(
            l_in, text="⊞  Masaüstüne Kısayol Ekle", command=self._create_desktop_shortcut,
            fg=C_TEXT, bg=C_PANEL, activeforeground=C_PRI, activebackground=C_HOVER,
            font=font_body_bold(9), borderwidth=0, cursor="hand2",
            highlightthickness=1, highlightbackground=C_BORDER, pady=7,
        )
        self._shortcut_btn.pack(fill="x", pady=(0, 8))

        tk.Button(
            l_in, text="📂  Veri ve Hafıza Klasörünü Aç (%LOCALAPPDATA%\\VORION)",
            command=self._open_data_folder,
            fg=C_SUBTEXT, bg=C_PANEL, activeforeground=C_PRI, activebackground=C_HOVER,
            font=font_body_bold(8), borderwidth=0, cursor="hand2",
            highlightthickness=1, highlightbackground=C_BORDER, pady=7,
        ).pack(fill="x", pady=(0, 8))

        hb_row = tk.Frame(l_in, bg=C_CARD)
        hb_row.pack(fill="x")
        tk.Button(
            hb_row, text="🩺  Sistem Sağlığı", command=self._click_health_report,
            fg=C_GREEN, bg=C_PANEL, activeforeground="#050608", activebackground=C_GREEN,
            font=font_body_bold(8), borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER,
            cursor="hand2", pady=6,
        ).pack(side="left", fill="x", expand=True, padx=(0, 4))
        tk.Button(
            hb_row, text="💾  Şifreli Yedek Al", command=self._click_export_backup,
            fg=C_PRI, bg=C_PANEL, activeforeground="#050608", activebackground=C_PRI,
            font=font_body_bold(8), borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER,
            cursor="hand2", pady=6,
        ).pack(side="left", fill="x", expand=True, padx=(4, 4))
        tk.Button(
            hb_row, text="📥  Yedek Yükle", command=self._click_import_backup,
            fg=C_TEXT, bg=C_PANEL, activeforeground=C_PRI, activebackground=C_HOVER,
            font=font_body_bold(8), borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER,
            cursor="hand2", pady=6,
        ).pack(side="left", fill="x", expand=True, padx=(4, 0))

        tk.Frame(l_in, bg=C_DIVIDER, height=1).pack(fill="x", pady=(12, 10))
        tk.Label(l_in, text="Akıllı Altyapı, Gizlilik & Masaüstü Eklentileri", fg=C_PRI, bg=C_CARD, font=font_body_bold(9)).pack(anchor="w", pady=(0, 8))
        adv_grid = tk.Frame(l_in, bg=C_CARD)
        adv_grid.pack(fill="x")
        adv_items = [
            ("⚙ Gelişmiş API & Drive", self._open_advanced_settings_dialog),
            ("📧 E-posta Kurulum & Test", self._open_mail_integration_modal),
            ("🧠 Kişisel Hafıza", self._open_personal_memory_dialog),
            ("🔒 4 Haneli PIN Kilidi", self._open_pin_settings_dialog),
            ("🔌 MCP Sunucuları", self._open_mcp_dialog),
            ("📚 Yerel Bilgi Bankası (RAG)", self._open_rag_dialog),
            ("☀️ Günlük Özet & Sınavlar", self._open_morning_brief_settings_dialog),
            ("👤 Hesap / Çıkış Yap", self._open_account_auth_modal),
        ]
        for idx, (lbl, fn) in enumerate(adv_items):
            r, c = divmod(idx, 3)
            tk.Button(
                adv_grid, text=lbl, command=fn,
                fg=C_TEXT, bg=C_PANEL, activeforeground="#050608", activebackground=C_PRI,
                font=font_body_bold(8), borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER,
                cursor="hand2", pady=7, padx=6,
            ).grid(row=r, column=c, sticky="ew", padx=3, pady=3)
        for c in range(3):
            adv_grid.columnconfigure(c, weight=1)

        # Right: Debug Console
        r_card, r_in = self._make_card(cols, padx=18, pady=16)
        r_card.grid(row=0, column=1, sticky="nsew")
        dh = tk.Frame(r_in, bg=C_CARD)
        dh.pack(fill="x", pady=(0, 8))
        tk.Label(dh, text="Sistem & Debug Günlüğü", fg=C_PRI, bg=C_CARD, font=font_display(12)).pack(side="left")
        tk.Button(
            dh, text="Temizle", command=self._clear_debug_logs,
            fg=C_SUBTEXT, bg=C_PANEL, activeforeground=C_RED, activebackground=C_HOVER,
            font=font_body_bold(8), borderwidth=0, cursor="hand2",
            highlightthickness=1, highlightbackground=C_BORDER, padx=10, pady=3,
        ).pack(side="right")

        self._debug_text = tk.Text(
            r_in, fg=C_TEXT, bg="#080A0F", insertbackground=C_PRI,
            borderwidth=0, wrap="word", font=font_body(9), padx=10, pady=8,
            highlightthickness=1, highlightbackground=C_BORDER,
        )
        self._debug_text.pack(fill="both", expand=True)
        self._debug_text.tag_config("info", foreground=C_TEXT)
        self._debug_text.tag_config("warn", foreground=C_GOLD)
        self._debug_text.tag_config("err",  foreground=C_RED)
        self._debug_text.configure(state="disabled")
        self._render_debug_logs()
        self._refresh_settings_status()

    # ── Notes & Reminders Persistence ────────────────────────────────────────
    def _load_quick_notes(self) -> list[dict]:
        try:
            if NOTES_PATH.exists():
                raw = json.loads(NOTES_PATH.read_text(encoding="utf-8"))
                if isinstance(raw, list):
                    out = []
                    for item in raw[-8:]:
                        if isinstance(item, dict) and "text" in item:
                            out.append({"text": str(item["text"]), "time": str(item.get("time", ""))})
                        elif isinstance(item, str):
                            out.append({"text": item, "time": ""})
                    return out
        except Exception:
            pass
        return []

    def _save_quick_notes(self):
        try:
            NOTES_PATH.parent.mkdir(parents=True, exist_ok=True)
            NOTES_PATH.write_text(json.dumps(self._quick_notes[-8:], ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass

    def _render_quick_notes(self):
        if not hasattr(self, "_notes_list_frame"):
            return
        for w in self._notes_list_frame.winfo_children():
            w.destroy()
        self._notes_count_lbl.configure(text=f"{len(self._quick_notes)} kayıt")
        if not self._quick_notes:
            tk.Label(self._notes_list_frame, text="Henüz hızlı not eklenmedi.", fg=C_MID, bg=C_CARD, font=font_body(8)).pack(pady=16)
            return
        for idx, n in enumerate(reversed(self._quick_notes[-5:])):
            real_idx = len(self._quick_notes) - 1 - idx
            row = tk.Frame(self._notes_list_frame, bg=C_CARD)
            row.pack(fill="x", pady=2)
            txt = n["text"] if len(n["text"]) <= 34 else n["text"][:31] + "..."
            tk.Label(row, text=txt, fg="#D6DAE3", bg=C_CARD, font=font_body(8), anchor="w").pack(side="left", fill="x", expand=True)
            if n.get("time"):
                tk.Label(row, text=n["time"], fg=C_MID, bg=C_CARD, font=font_body(7)).pack(side="left", padx=(4, 4))
            tk.Button(
                row, text="✕", command=lambda i=real_idx: self._delete_quick_note(i),
                fg=C_MID, bg=C_CARD, activeforeground=C_RED, activebackground=C_CARD,
                font=font_body_bold(7), borderwidth=0, cursor="hand2",
            ).pack(side="right")

    def _delete_quick_note(self, idx: int):
        if 0 <= idx < len(self._quick_notes):
            self._quick_notes.pop(idx)
            self._save_quick_notes()
            self._render_quick_notes()

    def _on_note_focus_in(self, _e):
        if self._note_entry.get() == "Not ekle...":
            self._note_entry.delete(0, tk.END)
            self._note_entry.configure(fg=C_TEXT)

    def _on_note_focus_out(self, _e):
        if not self._note_entry.get().strip():
            self._note_entry.insert(0, "Not ekle...")
            self._note_entry.configure(fg=C_MID)

    def _on_note_submit(self, _e=None):
        txt = self._note_var.get().strip()
        if not txt or txt == "Not ekle...":
            return
        self._quick_notes.append({"text": txt, "time": time.strftime("%H:%M")})
        self._quick_notes = self._quick_notes[-8:]
        self._save_quick_notes()
        self._note_var.set("")
        self._render_quick_notes()

    def _load_reminders(self) -> list[dict]:
        try:
            if REMINDERS_PATH.exists():
                raw = json.loads(REMINDERS_PATH.read_text(encoding="utf-8"))
                if isinstance(raw, list):
                    return [r for r in raw if isinstance(r, dict) and "text" in r][-8:]
        except Exception:
            pass
        return []

    def _save_reminders(self):
        try:
            REMINDERS_PATH.parent.mkdir(parents=True, exist_ok=True)
            REMINDERS_PATH.write_text(json.dumps(self._reminders[-8:], ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass

    def _set_schedule_tab(self, tab: str):
        self._schedule_tab = tab
        self._tab_ev_btn.configure(fg=C_PRI if tab == "events" else C_SUBTEXT, bg=C_HOVER if tab == "events" else C_PANEL)
        self._tab_rem_btn.configure(fg=C_PRI if tab == "reminders" else C_SUBTEXT, bg=C_HOVER if tab == "reminders" else C_PANEL)
        self._render_schedule_body()

    def _render_schedule_body(self):
        for w in self._sched_body.winfo_children():
            w.destroy()
        open_rem = sum(1 for r in self._reminders if not r.get("done"))
        self._tab_rem_btn.configure(text=f"Anımsatıcılar ({open_rem})")

        if self._schedule_tab == "events":
            try:
                from services import calendar_service
                sched = calendar_service.get_today_schedule_summary(include_google=False)
            except Exception:
                sched = {"course_lines": [], "exam_lines": [], "university_label": "", "google_connected": False}

            gcal_badge = "● Google Takvim Bağlı" if sched.get("google_connected") else "○ Google Takvim (Ayarlar'dan Bağla)"
            tk.Label(
                self._sched_body,
                text=(sched.get("university_label") or "Üniversite, derslik ve sınav haftanı ekle") + f" · {gcal_badge}",
                fg=C_GREEN if sched.get("google_connected") else C_SUBTEXT,
                bg=C_CARD, font=font_body(7), anchor="w", wraplength=310, justify="left",
            ).pack(fill="x", pady=(0, 5))

            lines_to_show = list(sched.get("course_lines") or [])[:3] + list(sched.get("exam_lines") or [])[:2]
            if lines_to_show:
                for ln in lines_to_show:
                    tk.Label(
                        self._sched_body, text=ln[:54], fg="#D6DAE3", bg=C_CARD,
                        font=font_body(8), anchor="w",
                    ).pack(fill="x", pady=1)
            else:
                tk.Label(
                    self._sched_body,
                    text="Bugün kayıtlı ders yok. Sesli söyle (örn. 'Her Pazartesi 10:00 M-204 Mukavemet') veya aşağıdan ekle.",
                    fg=C_SUBTEXT, bg=C_CARD, font=font_body(8), anchor="w", wraplength=310, justify="left",
                ).pack(fill="x", pady=(0, 6))

            row = tk.Frame(self._sched_body, bg=C_CARD)
            row.pack(fill="x", pady=(6, 0))
            tk.Button(
                row, text="🎓 Ders & Sınavlar", command=self._open_university_schedule_modal,
                fg="#050608", bg=C_PRI, activeforeground="#050608", activebackground=C_GOLD,
                font=font_body_bold(8), borderwidth=0, cursor="hand2", pady=5,
            ).pack(side="left", fill="x", expand=True, padx=(0, 5))
            tk.Button(
                row, text="📅 Google Takvim", command=lambda: webbrowser.open("https://calendar.google.com"),
                fg=C_TEXT, bg=C_PANEL, activeforeground="#050608", activebackground=C_PRI,
                font=font_body_bold(8), borderwidth=0, cursor="hand2",
                highlightthickness=1, highlightbackground=C_BORDER, pady=5,
            ).pack(side="left", fill="x", expand=True)
        else:
            form = tk.Frame(self._sched_body, bg=C_CARD)
            form.pack(fill="x", pady=(0, 6))
            self._rem_var = tk.StringVar()
            ent = tk.Entry(
                form, textvariable=self._rem_var, fg=C_TEXT, bg=C_PANEL, insertbackground=C_PRI,
                borderwidth=0, font=font_body(8), highlightthickness=1, highlightbackground=C_BORDER,
            )
            ent.pack(side="left", fill="x", expand=True, ipady=3, padx=(0, 5))
            ent.bind("<Return>", lambda _e: self._add_reminder())
            tk.Button(
                form, text="+", command=self._add_reminder,
                fg=C_PRI, bg=C_PANEL, activeforeground="#050608", activebackground=C_PRI,
                font=font_body_bold(9), borderwidth=0, cursor="hand2",
                highlightthickness=1, highlightbackground=C_BORDER, width=3,
            ).pack(side="right")

            if not self._reminders:
                tk.Label(self._sched_body, text="Henüz anımsatıcı yok.", fg=C_MID, bg=C_CARD, font=font_body(8)).pack(pady=6)
            else:
                for idx, r in enumerate(reversed(self._reminders[-4:])):
                    real_idx = len(self._reminders) - 1 - idx
                    done = bool(r.get("done"))
                    row = tk.Frame(self._sched_body, bg=C_CARD)
                    row.pack(fill="x", pady=1)
                    tk.Button(
                        row, text="✓" if done else "○", command=lambda i=real_idx: self._toggle_reminder(i),
                        fg=C_GREEN if done else C_SUBTEXT, bg=C_CARD, borderwidth=0, cursor="hand2",
                        font=font_body_bold(9),
                    ).pack(side="left")
                    lbl = r["text"] if len(r["text"]) <= 32 else r["text"][:29] + "..."
                    tk.Label(row, text=lbl, fg=C_MID if done else "#D6DAE3", bg=C_CARD, font=font_body(8), anchor="w").pack(side="left", fill="x", expand=True, padx=4)
                    tk.Button(
                        row, text="✕", command=lambda i=real_idx: self._delete_reminder(i),
                        fg=C_MID, bg=C_CARD, activeforeground=C_RED, activebackground=C_CARD,
                        font=font_body_bold(7), borderwidth=0, cursor="hand2",
                    ).pack(side="right")

    def _add_reminder(self):
        txt = self._rem_var.get().strip()
        if not txt:
            return
        self._reminders.append({"text": txt, "done": False, "time": time.strftime("%H:%M")})
        self._save_reminders()
        self._render_schedule_body()

    def _toggle_reminder(self, idx: int):
        if 0 <= idx < len(self._reminders):
            self._reminders[idx]["done"] = not self._reminders[idx].get("done", False)
            self._save_reminders()
            self._render_schedule_body()

    def _delete_reminder(self, idx: int):
        if 0 <= idx < len(self._reminders):
            self._reminders.pop(idx)
            self._save_reminders()
            self._render_schedule_body()

    # ── Timer Actions ────────────────────────────────────────────────────────
    @staticmethod
    def _format_duration_tr(seconds: int) -> str:
        secs = max(1, int(seconds))
        h, rem = divmod(secs, 3600)
        m, s = divmod(rem, 60)
        parts = []
        if h:
            parts.append(f"{h} saat")
        if m:
            parts.append(f"{m} dakika")
        if s or not parts:
            parts.append(f"{s} saniye")
        return " ".join(parts)

    def _start_countdown(self, seconds: int, label: str = ""):
        from services.focus_guard import FOCUS_GUARD
        secs = max(1, min(86400, int(seconds)))
        self.sound.stop_timer_alarm()
        self._timer_mode = "countdown"
        self._timer_total = float(secs)
        self._timer_end = time.time() + secs
        self._timer_label = (label or "").strip()[:36]
        self._timer_done_until = 0.0
        self._tbtn_sw.configure(text="Kronometre Başlat", fg=C_SUBTEXT, bg=C_PANEL)
        dur_txt = self._format_duration_tr(secs)
        if hasattr(self, "_timer_status_lbl"):
            st_txt = f"● {self._timer_label} ({dur_txt})" if self._timer_label else f"● {dur_txt} geri sayım aktif"
            self._timer_status_lbl.configure(text=st_txt, fg=C_PRI)
        self.focus_panel("timer", duration_ms=4200)
        lbl_part = f" ({self._timer_label})" if self._timer_label else ""
        self.write_log(f"SYS: ⏱ {dur_txt} zamanlayıcı başlatıldı{lbl_part}.")

        is_pom = "pomodoro" in self._timer_label.lower()
        if is_pom:
            self._pomodoro_active = True
            FOCUS_GUARD.activate(duration_sec=secs, mute_delay_sec=2.3)
            cb_foc = getattr(self, "on_focus_mode_toggle", None)
            if callable(cb_foc):
                try:
                    cb_foc(True)
                except Exception:
                    pass
            self.write_log(
                f"SYS: 🔇 Pomodoro Odak Kalkanı ({dur_txt}) devrede — Spotify/video duraklatıldı, "
                "bilgisayar sesleri ve bildirimler süre bitene kadar sessize alındı."
            )
        elif getattr(self, "_pomodoro_active", False):
            self._pomodoro_active = False
            FOCUS_GUARD.deactivate()
            if not getattr(self, "_manual_focus_on", False):
                cb_foc = getattr(self, "on_focus_mode_toggle", None)
                if callable(cb_foc):
                    try:
                        cb_foc(False)
                    except Exception:
                        pass

    def start_timer_from_tool(self, duration_seconds: int = 0, label: str = "", action: str = "start") -> str:
        """Araç / sesli komut veya çevrimdışı motordan thread-safe zamanlayıcı kontrolü."""
        act = (action or "start").strip().lower()
        if act in ("stop", "reset", "cancel", "iptal", "durdur", "sıfırla", "sifirla"):
            self.root.after(0, self._reset_timer)
            return "Zamanlayıcı durduruldu ve sıfırlandı."
        if act in ("stopwatch", "kronometre"):
            def _start_sw():
                if self._timer_mode != "stopwatch":
                    self._toggle_stopwatch()
            self.root.after(0, _start_sw)
            return "Kronometre başlatıldı."
        secs = max(1, min(86400, int(duration_seconds or 0)))
        dur_txt = self._format_duration_tr(secs)
        clean_lbl = (label or "").strip()[:36]
        self.root.after(0, lambda: self._start_countdown(secs, label=clean_lbl))
        lbl_suffix = f" ({clean_lbl})" if clean_lbl else ""
        return f"VORION zamanlayıcısı {dur_txt} olarak başlatıldı{lbl_suffix}. Süre bitince alarm çalacak."

    def _toggle_stopwatch(self):
        self.sound.stop_timer_alarm()
        self._timer_done_until = 0.0
        if self._timer_mode == "stopwatch":
            self._timer_mode = "idle"
            self._tbtn_sw.configure(text="Kronometre Başlat", fg=C_SUBTEXT, bg=C_PANEL)
            if hasattr(self, "_timer_status_lbl"):
                self._timer_status_lbl.configure(text="", fg=C_SUBTEXT)
        else:
            self._timer_mode = "stopwatch"
            self._stopwatch_start = time.time()
            self._tbtn_sw.configure(text="Kronometreyi Durdur", fg=C_GREEN, bg="#0E1E14")
            if hasattr(self, "_timer_status_lbl"):
                self._timer_status_lbl.configure(text="● Kronometre çalışıyor", fg=C_GREEN)
            self.focus_panel("timer", duration_ms=3200)

    def _reset_timer(self):
        from services.focus_guard import FOCUS_GUARD
        self.sound.stop_timer_alarm()
        was_pom = getattr(self, "_pomodoro_active", False)
        self._pomodoro_active = False
        if was_pom or FOCUS_GUARD.is_active:
            FOCUS_GUARD.deactivate()
            if not getattr(self, "_manual_focus_on", False):
                cb_foc = getattr(self, "on_focus_mode_toggle", None)
                if callable(cb_foc):
                    try:
                        cb_foc(False)
                    except Exception:
                        pass
        self._timer_mode = "idle"
        self._timer_label = ""
        self._timer_done_until = 0.0
        self._tbtn_sw.configure(text="Kronometre Başlat", fg=C_SUBTEXT, bg=C_PANEL)
        if hasattr(self, "_timer_status_lbl"):
            self._timer_status_lbl.configure(text="", fg=C_SUBTEXT)

    # ── Window & Fullscreen ──────────────────────────────────────────────────
    def _force_taskbar_visibility(self):
        if platform.system() != "Windows":
            return
        try:
            import ctypes
            hwnd = self.root.winfo_id()
            hwnd = ctypes.windll.user32.GetAncestor(hwnd, 2) or hwnd
            style = ctypes.windll.user32.GetWindowLongW(hwnd, -20)
            style = (style & ~0x00000080) | 0x00040000
            ctypes.windll.user32.SetWindowLongW(hwnd, -20, style)
            self.root.withdraw()
            self.root.after(10, lambda: (self.root.deiconify(), self.root.lift(), self.root.focus_force()))
        except Exception:
            pass

    def _enter_fullscreen(self):
        try:
            self.root.state("zoomed")
        except Exception:
            pass
        try:
            self.root.attributes("-fullscreen", True)
        except Exception:
            pass
        self.root.after(50, self._force_taskbar_visibility)

    def _toggle_fullscreen(self):
        self._fullscreen = not self._fullscreen
        if self._fullscreen:
            self._enter_fullscreen()
        else:
            try:
                self.root.attributes("-fullscreen", False)
            except Exception:
                pass
            try:
                self.root.state("normal")
            except Exception:
                pass
            self.root.geometry(self._window_geometry)

    def _safe_ui(self, fn):
        """Arka plan threadlerinden Tkinter arayüzünü çökme riski olmadan güvenle çağırır."""
        if getattr(self, "_shutting_down", False):
            return
        try:
            self._ui_queue.put_nowait(fn)
        except Exception:
            pass

    def _esc_action(self):
        if getattr(self, "_quick_palette_win", None) and self._quick_palette_win.winfo_exists():
            try:
                self._quick_palette_win.destroy()
            except Exception:
                pass
            self._quick_palette_win = None
            return
        if getattr(self, "_study_focus_mode", False):
            self._toggle_study_focus_mode()
        elif self._fullscreen:
            self._toggle_fullscreen()
        # Not: ESC artık uygulamayı asla zorla kapatmaz (kendi kendine kapanma sorunu giderildi).

    # ── Interactions & Callbacks ─────────────────────────────────────────────
    @staticmethod
    def _open_instagram():
        webbrowser.open("https://www.instagram.com/vorionrobotics/")

    def _open_data_folder(self):
        try:
            if sys.platform.startswith("win"):
                os.startfile(str(data_path()))
            elif sys.platform == "darwin":
                _sp.Popen(["open", str(data_path())])
            else:
                _sp.Popen(["xdg-open", str(data_path())])
        except Exception as exc:
            self.write_log(f"SYS: Klasör açılamadı — {exc}")

    def _on_cmd_focus_in(self, _e):
        if self._input_entry.get().startswith("Konuş ya da komut yaz"):
            self._input_entry.delete(0, tk.END)
            self._input_entry.configure(fg=C_TEXT)

    def _on_cmd_focus_out(self, _e):
        if not self._input_entry.get().strip():
            self._input_entry.insert(0, "Konuş ya da komut yaz... (örn. sistem bilgisi, 5 dakika zamanlayıcı, ekranı analiz et)")
            self._input_entry.configure(fg=C_MID)

    def _on_input_submit(self, _e=None):
        text = self._input_var.get().strip()
        if not text or text.startswith("Konuş ya da komut yaz"):
            return
        self._input_var.set("")
        self._handle_submitted_text(text)

    def _handle_quick_prompt(self, payload: str):
        if payload == "__timer_300__":
            self._start_countdown(300)
        else:
            self._send_quick_command(payload)

    def _send_quick_command(self, text: str):
        if self.paused:
            self.write_log("SYS: VORION duraklatılmış durumda.")
            return
        if self.on_text_command:
            threading.Thread(target=self.on_text_command, args=(text,), daemon=True).start()
        else:
            self.write_log(f"Siz: {text}")

    def _prefill_whatsapp(self):
        self._input_entry.focus_set()
        self._input_entry.delete(0, tk.END)
        self._input_entry.configure(fg=C_TEXT)
        self._input_entry.insert(0, "WhatsApp'tan mesaj gönder: ")
        self._input_entry.icursor(tk.END)

    def _stop_speaking_click(self):
        self.write_log("SYS: ⏹ Ses kesildi.")
        if self.on_stop_command:
            threading.Thread(target=self.on_stop_command, daemon=True).start()

    def _toggle_webcam_ui(self):
        if getattr(self, "_auth_gate_locked", False):
            return
        if self.on_webcam_toggle:
            self.on_webcam_toggle(not self._webcam_active)

    def _toggle_mute(self):
        if getattr(self, "_auth_gate_locked", False):
            return
        self.muted = not self.muted
        self._refresh_top_bar_buttons()
        self.write_log("SYS: Mikrofon kapatıldı." if self.muted else "SYS: Mikrofon açık.")
        self._sync_sound_state()

    def _toggle_pause(self):
        if getattr(self, "_auth_gate_locked", False):
            return
        self.paused = not self.paused
        self._pause_btn.configure(
            text="▶  Devam Et (F5)" if self.paused else "⏸  Duraklat (F5)",
            fg=C_PRI if self.paused else C_TEXT,
        )
        if self.paused:
            self.set_state("PAUSED")
            self.write_log("SYS: VORION duraklatıldı.")
        else:
            self.set_state("LISTENING")
            self.write_log("SYS: VORION devam ediyor...")
        self._sync_sound_state()
        if self.on_pause_toggle:
            threading.Thread(target=self.on_pause_toggle, args=(self.paused,), daemon=True).start()

    def _shutdown(self):
        if getattr(self, "_shutting_down", False):
            return
        self._shutting_down = True
        try:
            self.sound.set_enabled(False)
            self.sound.stop_all()
        except Exception:
            pass
        try:
            self.root.withdraw()
        except Exception:
            pass
        cb = getattr(self, "on_shutdown", None)
        if cb:
            try:
                cb()
            except Exception:
                pass
        try:
            self.root.quit()
            self.root.destroy()
        except Exception:
            pass
        os._exit(0)

    def _sync_sound_state(self):
        enabled = self._sfx_on and not self.paused
        self.sound.set_enabled(enabled)
        if enabled and self._vorion_state == "THINKING":
            self.sound.start_thinking()
        if enabled != self._effects_active:
            self._effects_active = enabled
            if self.on_effects_state_change:
                threading.Thread(target=self.on_effects_state_change, args=(enabled,), daemon=True).start()

    def _toggle_sfx(self):
        self._sfx_on = not self._sfx_on
        self._sfx_btn.configure(
            text="♪ SFX Açık" if self._sfx_on else "♪ SFX Kapalı",
            fg=C_PRI if self._sfx_on else C_SUBTEXT,
        )
        self._sync_sound_state()

    def _toggle_mascot_visibility(self):
        self._mascot_visible_on = not getattr(self, "_mascot_visible_on", True)
        save_app_config({"mascot_enabled": self._mascot_visible_on})
        if hasattr(self, "_mascot_vis_btn"):
            self._mascot_vis_btn.configure(
                text="🤖 Vori Maskotu: AÇIK" if self._mascot_visible_on else "🤖 Vori Maskotu: KAPALI",
                fg=C_PRI if self._mascot_visible_on else C_SUBTEXT,
                bg="#1B160D" if self._mascot_visible_on else C_PANEL,
            )
        cb = getattr(self, "on_mascot_visibility_toggle", None)
        if callable(cb):
            try:
                cb(self._mascot_visible_on)
            except Exception:
                pass
        self._show_toast("🤖 Vori maskotu " + ("açıldı." if self._mascot_visible_on else "kapatıldı."))

    def _toggle_mascot_focus_reading(self):
        self._mascot_reading_on = not getattr(self, "_mascot_reading_on", True)
        save_app_config({"mascot_focus_reading": self._mascot_reading_on})
        if hasattr(self, "_mascot_read_btn"):
            self._mascot_read_btn.configure(
                text="📖 Odaklanmada Vori Kitap Okusun: AÇIK" if self._mascot_reading_on else "📖 Odaklanmada Vori Kitap Okusun: Kapalı",
                fg=C_PRI if self._mascot_reading_on else C_SUBTEXT,
                bg="#1B160D" if self._mascot_reading_on else C_PANEL,
            )
        cb = getattr(self, "on_mascot_reading_toggle", None)
        if callable(cb):
            try:
                cb(self._mascot_reading_on)
            except Exception:
                pass
        self._show_toast("📖 Odaklanma modunda Vori kitap okuma " + ("açıldı." if self._mascot_reading_on else "kapatıldı."))

    def _toggle_manual_focus_mode(self):
        self._manual_focus_on = not getattr(self, "_manual_focus_on", False)
        if hasattr(self, "_focus_mode_btn"):
            self._focus_mode_btn.configure(
                text="🎯 Odak: AÇIK" if self._manual_focus_on else "🎯 Odak Modu",
                fg="#050608" if self._manual_focus_on else C_TEXT,
                bg=C_PRI if self._manual_focus_on else C_PANEL,
            )
        cb = getattr(self, "on_focus_mode_toggle", None)
        if callable(cb):
            try:
                cb(self._manual_focus_on)
            except Exception:
                pass
        self._show_toast("🎯 Odaklanma Modu " + ("açıldı — Vori kitap okuyor!" if (self._manual_focus_on and self._mascot_reading_on) else ("açıldı." if self._manual_focus_on else "kapatıldı.")))

    def _on_volume_change(self, value):
        try:
            vol = max(0, min(100, int(float(value))))
        except (TypeError, ValueError):
            return
        self._volume_label.configure(text=f"SFX Ses Seviyesi · %{vol}")
        self.sound.set_volume(vol / 100.0)

    def _on_voice_select(self, voice: str):
        self._current_voice = voice
        save_app_config({"voice": voice})
        self._voice_badge_lbl.configure(text=f"Ses: {voice_display_name(voice)}")
        for vn, btn in self._voice_btns.items():
            active = (vn == voice)
            btn.configure(
                fg="#050608" if active else C_TEXT,
                bg=C_PRI if active else C_PANEL,
                highlightbackground=C_PRI if active else C_BORDER,
            )
        if self.on_voice_change:
            threading.Thread(target=self.on_voice_change, args=(voice,), daemon=True).start()

    def _is_autostart_installed(self) -> bool:
        try:
            from make_shortcut import startup_shortcut_path
            return startup_shortcut_path().exists()
        except Exception:
            return False

    def _toggle_autostart(self):
        try:
            from make_shortcut import create_startup_shortcut, remove_startup_shortcut
            if self._is_autostart_installed():
                remove_startup_shortcut()
                self.write_log("SYS: Otomatik başlatma kapatıldı.")
            else:
                create_startup_shortcut()
                self.write_log("SYS: Otomatik başlatma açıldı.")
        except Exception as exc:
            self.write_log(f"SYS: Autostart hatası — {exc}")
        on = self._is_autostart_installed()
        self._autostart_btn.configure(
            text=f"{'◉' if on else '○'}  Windows Açılışında Başlat  {'[AÇIK]' if on else '[KAPALI]'}",
            fg=C_GREEN if on else C_SUBTEXT,
        )

    def _create_desktop_shortcut(self):
        def _run():
            try:
                from make_shortcut import create_desktop_shortcut
                create_desktop_shortcut()
                self.write_log("SYS: Masaüstü kısayolu oluşturuldu.")
                self.root.after(0, lambda: self._shortcut_btn.configure(text="✓  Masaüstü Kısayolu Eklendi", fg=C_GREEN))
            except Exception as exc:
                self.write_log(f"SYS: Kısayol hatası — {exc}")
        threading.Thread(target=_run, daemon=True).start()

    def _refresh_settings_status(self):
        if not hasattr(self, "_settings_status_primary"):
            return
        ok = has_gemini_api_key()
        self._settings_status_primary.configure(
            text="●  Gemini API Bağlı" if ok else "○  Gemini API Anahtarı Eksik",
            fg=C_GREEN if ok else C_RED,
        )

    # ── Public API (called from main.py) ─────────────────────────────────────
    def set_state(self, state: str):
        previous = getattr(self, "_vorion_state", "")
        self._vorion_state = state
        self.speaking = (state == "SPEAKING")
        if state == "THINKING":
            self.sound.start_thinking()
        elif previous == "THINKING":
            self.sound.stop_thinking()
        if state == "ERROR" and previous != "ERROR":
            self.sound.play_error()
        if hasattr(self, "_zen_state_pill"):
            lbl = STATE_TR.get(state, state)
            col = STATE_HEX_COLORS.get(state, C_PRI)
            try:
                self.root.after(0, lambda l=lbl, c=col: self._zen_state_pill.configure(text=f"● {l}", fg=c))
            except Exception:
                pass

    def mark_user_activity(self, active: bool = True):
        self.user_speaking = active
        self._user_speaking_until = time.time() + (0.9 if active else 0.0)

    def play_success_sfx(self):
        self.root.after(0, self.sound.play_success)

    def play_error_sfx(self):
        self.root.after(0, self.sound.play_error)

    def wake_up(self):
        if getattr(self, "_shutting_down", False):
            return
        def _do():
            if getattr(self, "_shutting_down", False):
                return
            try:
                self.root.deiconify()
                self.root.attributes("-topmost", True)
                self.root.lift()
                self.root.focus_force()
                self.root.after(3000, lambda: self.root.attributes("-topmost", False))
            except Exception:
                pass
        self.root.after(0, _do)

    def focus_panel(self, section: str, duration_ms: int = 4200):
        self._panel_focus = (section or "").strip().lower()
        self._panel_focus_until = time.time() + max(0.8, duration_ms / 1000.0)

    def hide_for_screenshot(self):
        done = threading.Event()
        def _do():
            try:
                self.root.withdraw()
                self.root.update_idletasks()
            except Exception:
                pass
            finally:
                done.set()
        try:
            self.root.after(0, _do)
            done.wait(timeout=1.0)
            time.sleep(0.22)
        except Exception:
            pass

    def restore_after_screenshot(self):
        def _do():
            try:
                self.root.deiconify()
                self.root.lift()
                if self._fullscreen:
                    try:
                        self.root.attributes("-fullscreen", True)
                    except Exception:
                        pass
            except Exception:
                pass
        try:
            self.root.after(0, _do)
        except Exception:
            pass

    # ── Webcam ───────────────────────────────────────────────────────────────
    def _quick_screen_vision(self):
        if getattr(self, "_auth_gate_locked", False):
            return
        if self.on_text_command:
            threading.Thread(
                target=self.on_text_command,
                args=("Ekrana bak: aktif penceredeki hataları, kodları veya içeriği kısaca analiz et.",),
                daemon=True,
            ).start()

    def _open_command_palette(self):
        """Alt+Space Spotlight / Raycast tarzı hızlı komut paleti."""
        if getattr(self, "_palette_win", None) and self._palette_win.winfo_exists():
            self._palette_win.lift()
            return
        win = tk.Toplevel(self.root)
        self._palette_win = win
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.configure(bg=C_PRI)
        sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
        pw, ph = 640, 128
        win.geometry(f"{pw}x{ph}+{(sw - pw)//2}+{(sh - ph)//3}")

        inner = tk.Frame(win, bg=C_CARD, padx=16, pady=14)
        inner.pack(fill="both", expand=True, padx=1, pady=1)
        tk.Label(
            inner,
            text="⚡ V.O.R.I.O.N Hızlı Komut Paleti  (Alt+Space)  •  /makro · /rag · /pano · /iot · /saglik",
            fg=C_PRI, bg=C_CARD, font=font_body_bold(8), anchor="w",
        ).pack(fill="x", pady=(0, 8))

        p_var = tk.StringVar()
        ent = tk.Entry(
            inner, textvariable=p_var, fg=C_TEXT, bg=C_PANEL, insertbackground=C_PRI,
            borderwidth=0, font=font_body(12), highlightthickness=1, highlightbackground=C_PRI,
        )
        ent.pack(fill="x", ipady=8)
        ent.focus_force()

        def _close(_e=None):
            try:
                win.destroy()
            except Exception:
                pass

        def _submit(_e=None):
            cmd = p_var.get().strip()
            _close()
            if not cmd:
                return
            cb = getattr(self, "on_palette_command", None) or self.on_text_command
            if cb:
                threading.Thread(target=cb, args=(cmd,), daemon=True).start()

        ent.bind("<Return>", _submit)
        ent.bind("<Escape>", _close)
        win.bind("<Escape>", _close)

    def _click_emergency_rotate(self):
        cb = getattr(self, "on_emergency_rotate", None)
        if not cb:
            return
        ok, msg = cb()
        self._rm_acc_msg.configure(text=msg, fg=C_GREEN if ok else C_RED)
        self.write_log(f"SYS: {msg}")

    def _click_qr_pairing(self):
        cb = getattr(self, "on_create_qr_pairing", None)
        if not cb:
            return
        try:
            bundle = cb()
            pin = bundle.get("pin", "")
            uri = bundle.get("qr_uri", "")
            self._rm_acc_msg.configure(
                text=f"📱 5 dk geçerli QR Eşleştirme PIN: {pin} (URI panoya kopyalandı)",
                fg=C_PRI,
            )
            try:
                self.root.clipboard_clear()
                self.root.clipboard_append(uri)
            except Exception:
                pass
            self.write_log(f"SYS: Tek kullanımlık QR eşleştirme üretildi (PIN: {pin}, 5 dk geçerli).")
        except Exception as exc:
            self._rm_acc_msg.configure(text=f"QR üretilemedi: {exc}", fg=C_RED)

    def _click_health_report(self):
        cb = getattr(self, "on_get_health_report", None)
        if not cb:
            return
        rep = cb()
        lines = [
            "=== SİSTEM SAĞLIĞI RAPORU (v3.0) ===",
            f"Firebase: {rep.get('firebase_status')}",
            f"HMAC-SHA256: {rep.get('hmac_status')}",
            f"AI Motoru: {rep.get('active_ai_engine')}",
            f"Karakter Profili: {rep.get('active_tts_profile')} | Tema: {rep.get('active_theme')}",
            f"Güvenli Mod (Watchdog): {'AKTİF' if rep.get('safe_mode') else 'Normal'} | Eklenti: {rep.get('loaded_plugins')}",
            f"Seri Portlar: {rep.get('serial_ports')}",
            "--- Son 5 Güvenlik Denetim Kaydı ---",
        ] + (rep.get("recent_audit_logs") or ["(Henüz kayıt yok)"])
        for ln in lines:
            self.write_debug(ln, level="INFO")
        self.write_log("SYS: 🩺 Sistem Sağlığı raporu sağdaki Debug Günlüğü'ne yazıldı.")

    def _ask_themed_password(self, title: str, prompt_text: str, on_submit):
        win = tk.Toplevel(self.root)
        win.title(title)
        win.configure(bg=C_BG)
        win.geometry("380x180")
        win.transient(self.root)
        pad = tk.Frame(win, bg=C_BG, padx=18, pady=16)
        pad.pack(fill="both", expand=True)
        tk.Label(pad, text=prompt_text, fg=C_TEXT, bg=C_BG, font=font_body_bold(9), anchor="w").pack(fill="x", pady=(0, 8))
        pw_var = tk.StringVar()
        ent = tk.Entry(pad, textvariable=pw_var, show="*", fg=C_TEXT, bg=C_CARD, insertbackground=C_PRI, font=font_body(10), borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER)
        ent.pack(fill="x", ipady=6, pady=(0, 12))
        ent.focus_set()

        def _ok(_e=None):
            val = pw_var.get().strip()
            win.destroy()
            if val:
                on_submit(val)

        ent.bind("<Return>", _ok)
        btns = tk.Frame(pad, bg=C_BG)
        btns.pack(fill="x")
        tk.Button(btns, text="Onayla", command=_ok, fg="#050608", bg=C_PRI, font=font_body_bold(9), borderwidth=0, cursor="hand2", pady=7).pack(side="left", fill="x", expand=True, padx=(0, 6))
        tk.Button(btns, text="İptal", command=win.destroy, fg=C_SUBTEXT, bg=C_CARD, font=font_body_bold(9), borderwidth=0, cursor="hand2", pady=7).pack(side="left", fill="x", expand=True)

    def _click_export_backup(self):
        cb = getattr(self, "on_export_backup", None)
        if not cb:
            return
        from tkinter import filedialog
        dst = filedialog.asksaveasfilename(
            title="Şifreli Yedek Kaydet",
            defaultextension=".vorionbackup",
            filetypes=[("VORION Şifreli Yedek", "*.vorionbackup")],
        )
        if not dst:
            return
        self._ask_themed_password(
            "Şifreli Yedekleme",
            "Yedek parolası belirleyin (en az 6 karakter):",
            lambda pw: self.write_log(f"SYS: {cb(dst, pw)[1]}"),
        )

    def _click_import_backup(self):
        cb = getattr(self, "on_import_backup", None)
        if not cb:
            return
        from tkinter import filedialog
        src = filedialog.askopenfilename(
            title="Şifreli Yedek Seç",
            filetypes=[("VORION Şifreli Yedek", "*.vorionbackup")],
        )
        if not src:
            return
        self._ask_themed_password(
            "Şifreli Yedek Geri Yükle",
            "Yedek parolasını girin:",
            lambda pw: self.write_log(f"SYS: {cb(src, pw)[1]}"),
        )

    def set_webcam_active(self, active: bool):
        self._webcam_active = bool(active)
        def _apply():
            self._refresh_top_bar_buttons()
            if self._webcam_active:
                self._cam_container.pack(side="top", fill="x", padx=16, pady=(14, 4))
                self._orb_canvas.configure(width=208, height=208)
            else:
                self._cam_container.pack_forget()
                self._webcam_photo = None
                self._orb_canvas.configure(width=296, height=296)
        self.root.after(0, _apply)
        self.write_log(f"SYS: Kamera {'CANLI' if active else 'KAPALI'}")

    def update_webcam_preview(self, jpeg_bytes: bytes) -> None:
        self.root.after(0, lambda: self._show_webcam_preview(jpeg_bytes))

    def _show_webcam_preview(self, jpeg_bytes: bytes) -> None:
        if not self._webcam_active:
            return
        try:
            cam_w = max(360, min(560, self._cam_container.winfo_width() - 16))
            cam_h = int(cam_w * 9 / 16)
            img = Image.open(io.BytesIO(jpeg_bytes))
            iw, ih = img.size
            tr, sr = cam_w / cam_h, iw / ih
            if sr > tr:
                nw = int(ih * tr)
                img = img.crop(((iw - nw) // 2, 0, (iw + nw) // 2, ih))
            else:
                nh = int(iw / tr)
                img = img.crop((0, (ih - nh) // 2, iw, (ih + nh) // 2))
            img = img.resize((cam_w, cam_h), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            self._cam_label.configure(image=photo)
            self._webcam_photo = photo
        except Exception:
            pass

    # ── Logging & Debug ──────────────────────────────────────────────────────
    def write_debug(self, text: str, level: str = "INFO"):
        clean = " ".join(str(text or "").split())
        if clean:
            self.root.after(0, self._append_debug_entry, clean, level)

    def _append_debug_entry(self, text: str, level: str = "INFO"):
        stamp = time.strftime("%H:%M:%S")
        self._debug_entries.append((level.upper(), f"[{stamp}] {level.upper()}: {text}"))
        self._render_debug_logs()

    def _clear_debug_logs(self):
        self._debug_entries.clear()
        self._render_debug_logs()

    def _render_debug_logs(self):
        if not hasattr(self, "_debug_text"):
            return
        self._debug_text.configure(state="normal")
        self._debug_text.delete("1.0", tk.END)
        if not self._debug_entries:
            self._debug_text.insert(tk.END, "Henüz kayıtlı sistem/hata günlüğü yok.\n", "info")
        else:
            for lvl, line in self._debug_entries:
                tag = "err" if lvl == "ERROR" else "warn" if lvl == "WARN" else "info"
                self._debug_text.insert(tk.END, line + "\n", tag)
        self._debug_text.see(tk.END)
        self._debug_text.configure(state="disabled")

    def _clear_chat_log(self):
        self._msg_count = 0
        self._chat_count_lbl.configure(text="0 ileti")
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", tk.END)
        self.log_text.configure(state="disabled")
        if hasattr(self, "_zen_chat_text"):
            self._zen_chat_text.configure(state="normal")
            self._zen_chat_text.delete("1.0", tk.END)
            self._zen_chat_text.configure(state="disabled")

    def write_log(self, text: str):
        if self.on_log_mirror:
            try:
                self.on_log_mirror(str(text))
            except Exception:
                pass
        try:
            self.root.after(0, self._write_log_main, str(text))
        except Exception:
            pass

    def write_ai_stream_chunk(self, chunk: str):
        """V.O.R.I.O.N konuşurken metni eşzamanlı olarak canlı ekrana yazar."""
        if not chunk:
            return
        def _do():
            self.hide_ai_activity()
            starting = not getattr(self, "_ai_stream_active", False)
            self._ai_stream_active = True
            stamp = time.strftime("%H:%M")
            if hasattr(self, "_zen_chat_text"):
                t = self._zen_chat_text
                t.configure(state="normal")
                if starting:
                    t.insert(tk.END, f"\n✦ V.O.R.I.O.N  ·  {stamp}\n", "ai_lbl")
                t.insert(tk.END, chunk, "ai_body")
                t.see(tk.END)
                t.configure(state="disabled")
            if hasattr(self, "log_text"):
                lt = self.log_text
                lt.configure(state="normal")
                if starting:
                    lt.insert(tk.END, f"[{stamp}] ", "ts")
                    lt.insert(tk.END, "VORION: ", "ai")
                lt.insert(tk.END, chunk, "ai")
                lt.see(tk.END)
                lt.configure(state="disabled")
        self._safe_ui(_do)

    def finish_ai_stream_turn(self, full_text: str):
        """Canlı konuşma+yazma turu bittiğinde satırı kapatır, hızlı aksiyon butonlarını ekler ve mobile aynalar."""
        if self.on_log_mirror and full_text:
            try:
                self.on_log_mirror(f"VORION: {full_text}")
            except Exception:
                pass
        def _do():
            self.hide_ai_activity()
            was_streaming = getattr(self, "_ai_stream_active", False)
            self._ai_stream_active = False
            if not was_streaming:
                if full_text:
                    self._write_log_main(f"VORION: {full_text}")
                return
            self._msg_count += 1
            if hasattr(self, "_chat_count_lbl"):
                self._chat_count_lbl.configure(text=f"{self._msg_count} ileti")
            if hasattr(self, "log_text"):
                lt = self.log_text
                lt.configure(state="normal")
                lt.insert(tk.END, "\n\n")
                lt.see(tk.END)
                lt.configure(state="disabled")
            body = (full_text or "").strip()
            saved_id = ""
            if body and not getattr(self, "_ephemeral_chat", False):
                try:
                    from services import chat_sessions
                    if not getattr(self, "_active_session_id", ""):
                        s = chat_sessions.create_session("Yeni Sohbet")
                        self._active_session_id = s["id"]
                    rec = chat_sessions.append_message(self._active_session_id, "ai", body)
                    saved_id = rec.get("id", "")
                    self.root.after(40, self._refresh_chat_sidebar)
                except Exception:
                    pass
            if hasattr(self, "_zen_chat_text"):
                t = self._zen_chat_text
                t.configure(state="normal")
                t.insert(tk.END, "\n")
                if body:
                    bar = self._create_ai_action_bar(t, body, saved_id=saved_id)
                    t.window_create(tk.END, window=bar)
                    t.insert(tk.END, "\n")
                t.see(tk.END)
                t.configure(state="disabled")
        self._safe_ui(_do)

    def _click_remote_toggle(self):
        if self.on_remote_toggle:
            threading.Thread(target=self.on_remote_toggle, args=(not self._remote_running,), daemon=True).start()

    def _click_remote_save_account(self):
        if not self.on_remote_save_account:
            return
        u = self._rm_user_var.get().strip()
        p = self._rm_pass_var.get().strip()
        g = self._rm_gmail_var.get().strip() if hasattr(self, "_rm_gmail_var") else ""
        gap = self._rm_gmail_app_var.get().strip() if hasattr(self, "_rm_gmail_app_var") else ""
        ok, msg = self.on_remote_save_account(u, p, g, gap)
        self._rm_acc_msg.configure(text=msg, fg=C_GREEN if ok else C_RED)
        if ok:
            self._rm_pass_var.set("")
            if hasattr(self, "_rm_gmail_app_var"):
                self._rm_gmail_app_var.set("")
            self.write_log(f"SYS: Mobil hesap güncellendi ({u}).")

    def _click_forgot_password(self):
        cb = getattr(self, "on_remote_forgot_password", None)
        if not cb:
            return
        g = self._rm_gmail_var.get().strip() if hasattr(self, "_rm_gmail_var") else ""
        self._rm_reset_msg.configure(text="Gmail'e 6 haneli kod gönderiliyor...", fg=C_GOLD)
        def _run():
            ok, msg = cb(g)
            self.root.after(0, lambda: self._rm_reset_msg.configure(text=msg, fg=C_GREEN if ok else C_RED))
        threading.Thread(target=_run, daemon=True).start()

    def _click_reset_password(self):
        cb = getattr(self, "on_remote_reset_password", None)
        if not cb:
            return
        code = self._rm_otp_var.get().strip()
        new_p = self._rm_reset_pass_var.get().strip()
        ok, msg = cb(code, new_p)
        self._rm_reset_msg.configure(text=msg, fg=C_GREEN if ok else C_RED)
        if ok:
            self._rm_otp_var.set("")
            self._rm_reset_pass_var.set("")

    def _click_change_password(self):
        cb = getattr(self, "on_remote_change_password", None)
        if not cb:
            return
        cur_p = self._rm_cur_pass_var.get().strip()
        new_p = self._rm_new_pass_var.get().strip()
        ok, msg = cb(cur_p, new_p)
        self._rm_chg_msg.configure(text=msg, fg=C_GREEN if ok else C_RED)
        if ok:
            self._rm_cur_pass_var.set("")
            self._rm_new_pass_var.set("")

    def _copy_remote_url(self):
        url = self._remote_public_url or self._remote_url_var.get()
        if url and url.startswith("http"):
            try:
                self.root.clipboard_clear()
                self.root.clipboard_append(url)
                self.write_log("SYS: Mobil erişim linki panoya kopyalandı.")
            except Exception:
                pass

    def _copy_tailscale_url(self):
        url = getattr(self, "_tailscale_url_val", "") or ""
        if url:
            try:
                self.root.clipboard_clear()
                self.root.clipboard_append(url)
                self.write_log(f"SYS: 🌐 Tailscale adresi panoya kopyalandı: {url}")
            except Exception:
                pass
        else:
            self.write_log("SYS: Tailscale aktif değil — tailscale.com üzerinden kurup telefonla aynı hesaba giriş yapabilirsin.")

    def update_remote_info(self, info: dict):
        def _apply():
            if not hasattr(self, "_remote_status_lbl"):
                return
            self._remote_running = bool(info.get("running"))
            pub = str(info.get("public_url") or "")
            lan = str(info.get("local_url") or "")
            ts_active = bool(info.get("tailscale_active"))
            ts_url = str(info.get("tailscale_url") or "")
            pc_mac = str(info.get("pc_mac") or "")
            lan_bc = str(info.get("lan_broadcast") or "")
            st = str(info.get("tunnel_status") or "Kapalı")
            uname = str(info.get("username") or "")
            gmail = str(info.get("gmail") or "")
            has_acc = bool(info.get("has_account"))
            self._remote_public_url = pub
            self._tailscale_url_val = ts_url
            if hasattr(self, "_tailscale_info_lbl"):
                if ts_active and ts_url:
                    self._tailscale_info_lbl.configure(
                        text=f"● Tailscale Aktif: {ts_url}  |  MAC: {pc_mac or '--'}  |  Broadcast: {lan_bc or '--'}\n"
                             "Telefonda Tailscale açıkken bu adresle doğrudan bağlanabilir ve WOL (Subnet Router / Relay) ile PC'yi her yerden uyandırabilirsin.",
                        fg=C_GREEN,
                    )
                else:
                    self._tailscale_info_lbl.configure(
                        text=f"○ Tailscale algılanmadı (MAC: {pc_mac or '--'} · Broadcast: {lan_bc or '--'}).\n"
                             "Telefon ve PC'ye ücretsiz Tailscale kurduğunda aynı ağdaymış gibi bağlanır ve WOL her zaman hazır olur.",
                        fg=C_SUBTEXT,
                    )
            if uname and not self._rm_user_var.get():
                self._rm_user_var.set(uname)
            if gmail and hasattr(self, "_rm_gmail_var") and not self._rm_gmail_var.get():
                self._rm_gmail_var.set(gmail)
            if has_acc:
                self._rm_acc_msg.configure(text=f"✓ Aktif Hesap: {uname} (Şifre güvenli PBKDF2 hash ile kayıtlı)", fg=C_GREEN)
            else:
                self._rm_acc_msg.configure(text="Hesap ayarlanmadı — önce kullanıcı adı ve şifre kaydet.", fg=C_GOLD)
            self._remote_status_lbl.configure(
                text=f"● {st}",
                fg=C_GREEN if pub else (C_PRI if self._remote_running else C_SUBTEXT),
            )
            if self._remote_running:
                self._remote_toggle_btn.configure(
                    text="⏹  Uzaktan Erişimi Durdur", fg=C_RED, bg="#1B0D10",
                    activeforeground="#FFFFFF", activebackground=C_RED,
                )
            else:
                self._remote_toggle_btn.configure(
                    text="▶  Uzaktan Erişimi Başlat (Linksiz)", fg="#050608", bg=C_PRI,
                    activeforeground="#050608", activebackground=C_GOLD,
                )
        try:
            self.root.after(0, _apply)
        except Exception:
            pass

    def _write_log_main(self, text: str):
        tl = text.lower()
        if tl.startswith("sys:"):
            norm_sys = text.strip()
            if norm_sys == getattr(self, "_last_sys_log_line", ""):
                return
            self._last_sys_log_line = norm_sys
        else:
            self._last_sys_log_line = ""
        self.typing_queue.append(text)
        if tl.startswith("siz:") or tl.startswith("you:"):
            self.mark_user_activity(True)
            self.set_state("THINKING")
        elif tl.startswith("vorion:"):
            self.hide_ai_activity()
        elif tl.startswith("err:") or "error" in tl:
            self.hide_ai_activity()
            self._error_hold_until = time.time() + 8.0
            self.set_state("ERROR")
            self.write_debug(text, level="ERROR")
        if not self.is_typing:
            self._start_typing()

    def _start_typing(self):
        if not self.typing_queue:
            self.is_typing = False
            if self._vorion_state == "ERROR" and time.time() < self._error_hold_until:
                return
            if not self.speaking and not self.paused:
                self.set_state("LISTENING")
            return
        self.is_typing = True
        text = self.typing_queue.popleft()
        self._msg_count += 1
        self._chat_count_lbl.configure(text=f"{self._msg_count} ileti")
        tl = text.lower()
        tag = "you" if tl.startswith("siz:") else "ai" if tl.startswith("vorion:") else "err" if tl.startswith("err:") else "sys"
        if tag == "ai":
            clean_ai = text.split(":", 1)[1].strip() if ":" in text else text
            self._last_ai_reply = clean_ai
        if hasattr(self, "_zen_chat_text"):
            try:
                self._append_zen_message(text, tag)
            except Exception:
                pass
        self.log_text.configure(state="normal")
        self.log_text.insert(tk.END, f"[{time.strftime('%H:%M')}] ", "ts")
        self._type_char(text, 0, tag)

    def _type_char(self, text: str, i: int, tag: str):
        if i < len(text):
            chunk = text[i:i + 3]
            self.log_text.insert(tk.END, chunk, tag)
            self.log_text.see(tk.END)
            self.root.after(10, self._type_char, text, i + 3, tag)
        else:
            self.log_text.insert(tk.END, "\n\n")
            self.log_text.configure(state="disabled")
            self.root.after(16, self._start_typing)

    # ── Telemetry & Weather ──────────────────────────────────────────────────
    def _manual_refresh_stats(self):
        self.focus_panel("system", duration_ms=3000)
        threading.Thread(target=self._update_stats, daemon=True).start()

    def _update_stats(self):
        try:
            # interval=0.35 arka plan iş parçacığında gerçek CPU yüzdesini %0 hatası olmadan ölçer
            self._stats["cpu"] = round(float(psutil.cpu_percent(interval=0.35)), 1)
            self._stats["ram"] = psutil.virtual_memory().percent
            disk_root = os.environ.get("SystemDrive", "C:") + "\\"
            self._stats["disk"] = psutil.disk_usage(disk_root).percent
            batt = psutil.sensors_battery()
            if batt:
                self._stats["battery"] = batt.percent
                self._stats["charging"] = bool(batt.power_plugged)
            else:
                self._stats["battery"] = 100.0
                self._stats["charging"] = True
            now = time.time()
            net = psutil.net_io_counters()
            dt = max(0.2, now - self._last_net_t)
            if self._last_net is not None and net is not None:
                self._stats["net_down"] = max(0.0, (net.bytes_recv - self._last_net.bytes_recv) / 1024.0 / dt)
                self._stats["net_up"] = max(0.0, (net.bytes_sent - self._last_net.bytes_sent) / 1024.0 / dt)
            self._last_net = net
            self._last_net_t = now
        except Exception:
            pass

    def _on_city_change(self, city: str):
        clean = str(city or "").strip()
        if not clean:
            return
        save_app_config({"weather_location": clean})
        if hasattr(self, "_city_var"):
            self._city_var.set(clean)
        if hasattr(self, "_w_city_lbl"):
            self._w_city_lbl.configure(text=clean)
        self.focus_panel("weather", duration_ms=3500)
        self._kick_brief_refresh()

    def _open_city_picker_modal(self):
        """81 il + dünyadaki herhangi bir şehri arayıp seçmeye yarayan sade şehir seçici."""
        win = tk.Toplevel(self.root)
        self._apply_window_icon(win)
        win.title("Hava Durumu Şehri Seç")
        win.configure(bg=C_BG)
        win.geometry("360x440")
        win.transient(self.root)
        pad = tk.Frame(win, bg=C_BG, padx=14, pady=12)
        pad.pack(fill="both", expand=True)

        tk.Label(pad, text="Şehir Seç veya Yaz", fg=C_PRI, bg=C_BG, font=font_display(12), anchor="w").pack(fill="x")
        tk.Label(
            pad, text="81 ilden birini seç ya da istediğin ilçe/şehri yazıp Enter'a bas:",
            fg=C_SUBTEXT, bg=C_BG, font=font_body(8), anchor="w",
        ).pack(fill="x", pady=(2, 8))

        q_var = tk.StringVar(value=str(get_app_config_value("weather_location", "İzmir") or "İzmir"))
        ent = tk.Entry(
            pad, textvariable=q_var, fg=C_TEXT, bg=C_CARD, insertbackground=C_PRI,
            font=font_body(10), borderwidth=0, highlightthickness=1, highlightbackground=C_PRI,
        )
        ent.pack(fill="x", ipady=6, pady=(0, 8))

        lb = tk.Listbox(
            pad, fg=C_TEXT, bg=C_PANEL, selectbackground=C_PRI, selectforeground="#050608",
            font=font_body(9), borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER,
            activestyle="none",
        )
        lb.pack(fill="both", expand=True, pady=(0, 8))

        def _norm_tr(s: str) -> str:
            return s.replace("İ", "i").replace("I", "ı").lower()

        def _refill(*_a):
            q = _norm_tr(q_var.get().strip())
            lb.delete(0, tk.END)
            for c in WEATHER_CITIES:
                if not q or q in _norm_tr(c):
                    lb.insert(tk.END, c)

        _refill()
        q_var.trace_add("write", _refill)

        def _confirm(_e=None):
            sel = lb.curselection()
            typed = q_var.get().strip()
            chosen = lb.get(sel[0]) if sel else typed
            if chosen:
                self._on_city_change(chosen)
                win.destroy()

        lb.bind("<Double-Button-1>", _confirm)
        ent.bind("<Return>", _confirm)
        tk.Button(
            pad, text="✓ Seçili Şehri Uygula", command=_confirm,
            fg="#050608", bg=C_PRI, font=font_body_bold(9), borderwidth=0, cursor="hand2", pady=7,
        ).pack(fill="x")
        ent.focus_set()
        ent.select_range(0, tk.END)

    def _refresh_weather_click(self):
        self.focus_panel("weather", duration_ms=3500)
        self._kick_brief_refresh()

    def _parse_weather_card(self, text: str, fallback_city: str) -> dict:
        if not text or "alınamadı" in text.lower() or "alınamadi" in text.lower():
            return {"city": fallback_city, "primary": "--", "condition": "Veri alınamadı", "details": ["Hava durumu alınamadı."]}
        prefix, _, body = text.partition(":")
        city = prefix.split(" için", 1)[0].strip().title() if " için" in prefix else fallback_city
        details = [p.strip(" .") for p in body.split(",") if p.strip()]
        primary = details[0].replace(" derece", "°") if details else "--"
        cond = details[1] if len(details) > 1 else "Güncel"
        rest = details[2:5] or ["Anlık veri hazır."]
        return {"city": city, "primary": primary, "condition": cond, "details": rest}

    def _kick_brief_refresh(self):
        if self._brief_refresh_busy:
            return
        self._brief_refresh_busy = True
        threading.Thread(target=self._refresh_brief_cards, daemon=True).start()

    def _refresh_brief_cards(self):
        location = str(get_app_config_value("weather_location", "İzmir") or "İzmir")
        try:
            self._weather_card = self._parse_weather_card(get_weather_summary(location), location)
        except Exception:
            self._weather_card = {"city": location, "primary": "--", "condition": "Hata", "details": ["Hava durumu alınamadı."]}
        finally:
            self._brief_refresh_busy = False
            try:
                self.root.after(0, self._apply_weather_widgets)
            except Exception:
                pass

    def _apply_weather_widgets(self):
        if not hasattr(self, "_w_temp_lbl"):
            return
        self._w_temp_lbl.configure(text=self._weather_card["primary"])
        self._w_city_lbl.configure(text=self._weather_card["city"])
        self._w_cond_lbl.configure(text=self._weather_card.get("condition", "")[:26])
        self._w_details_lbl.configure(text=" · ".join(self._weather_card.get("details", []))[:46])

    # ── Ring Gauge & Orb Rendering ───────────────────────────────────────────
    @staticmethod
    def _draw_ring_gauge(canvas: tk.Canvas, progress: float, color: str, primary: str, secondary: str):
        canvas.delete("all")
        s = int(canvas["width"])
        pad = 6
        canvas.create_oval(pad, pad, s - pad, s - pad, outline=C_BORDER, width=3.5)
        ext = -max(0.0, min(1.0, progress)) * 360.0
        if abs(ext) >= 1.0:
            canvas.create_arc(pad, pad, s - pad, s - pad, start=90, extent=ext, outline=color, width=3.5, style="arc")
        pri_size = 9 if len(primary) > 5 else 10
        canvas.create_text(s // 2, s // 2 - 5, text=primary, fill=C_TEXT, font=(FONT_BODY_FAMILY, pri_size, "bold"))
        canvas.create_text(s // 2, s // 2 + 12, text=secondary, fill=C_SUBTEXT, font=(FONT_BODY_FAMILY, 8))

    def _draw_orb(self):
        c = self._orb_canvas
        c.delete("all")
        size = int(c["width"])
        cx = cy = size // 2
        base_r = int(size * 0.365)

        st = self._effective_state()
        tgt_rgb = ORB_COLORS.get(st, ORB_COLORS["LISTENING"])
        for i in range(3):
            self._orb_rgb_cur[i] += (tgt_rgb[i] - self._orb_rgb_cur[i]) * 0.12
        r, g, b = self._orb_rgb_cur

        spd = 2.4 if st == "THINKING" else 1.8 if st == "SPEAKING" else 1.0 if st == "LISTENING" else 0.18
        self._orb_phase += 0.045 * spd
        self._orb_outer = (self._orb_outer + 0.015 * spd) % (math.pi * 2)
        self._orb_mid = (self._orb_mid - 0.022 * spd) % (math.pi * 2)
        self._orb_inner = (self._orb_inner + 0.030 * spd) % (math.pi * 2)

        breath = 0.0 if st in ("PAUSED", "MUTED") else math.sin(self._orb_phase) * (5.5 if st == "SPEAKING" else 3.0)

        # Ambient radial halo
        for i in range(6, 0, -1):
            rr = int(base_r * (0.62 + 0.11 * i) + breath)
            c.create_oval(cx - rr, cy - rr, cx + rr, cy + rr, outline=self._ac(r, g, b, int(11 * (7 - i))), width=4)

        # Precision outer calibration ring + 24 dial ticks
        c.create_oval(cx - base_r, cy - base_r, cx + base_r, cy + base_r, outline="#181C26", width=1)
        for t in range(24):
            ang = (t / 24.0) * math.pi * 2.0
            tlen = 6 if t % 6 == 0 else 3
            r0 = base_r + 4
            r1 = r0 + tlen
            c.create_line(
                cx + math.cos(ang) * r0, cy + math.sin(ang) * r0,
                cx + math.cos(ang) * r1, cy + math.sin(ang) * r1,
                fill="#2C3342" if t % 6 == 0 else "#1B202C", width=1,
            )

        # Rotating primary outer arc + counterweight arc
        deg_o = math.degrees(self._orb_outer)
        c.create_arc(cx - base_r, cy - base_r, cx + base_r, cy + base_r,
                     start=deg_o, extent=100, outline=self._ac(r, g, b, 235), width=2.5, style="arc")
        c.create_arc(cx - base_r, cy - base_r, cx + base_r, cy + base_r,
                     start=(deg_o + 180) % 360, extent=44, outline=self._ac(r, g, b, 95), width=1.5, style="arc")

        # Counter-rotating mid ring
        mid_r = int(base_r * 0.76)
        c.create_oval(cx - mid_r, cy - mid_r, cx + mid_r, cy + mid_r, outline="#141821", width=1)
        c.create_arc(cx - mid_r, cy - mid_r, cx + mid_r, cy + mid_r,
                     start=math.degrees(self._orb_mid), extent=140,
                     outline=self._ac(r, g, b, 175), width=2, style="arc")

        # 72-point harmonic acoustic wave ring
        wave_r = base_r * 0.54
        if st in ("SPEAKING", "LISTENING", "THINKING"):
            amp = 5.2 if st == "SPEAKING" else 3.2 if st == "THINKING" else (2.6 if self.user_speaking else 1.7)
            pts = []
            for i in range(72):
                th = (i / 72.0) * math.pi * 2.0
                harm = math.sin(th * 6.0 + self._orb_phase * 2.2) * amp + math.cos(th * 3.0 - self._orb_phase * 1.5) * (amp * 0.5)
                rad = wave_r + harm
                pts.extend([cx + math.cos(th) * rad, cy + math.sin(th) * rad])
            c.create_polygon(*pts, outline=self._ac(r, g, b, 145), fill="", width=1.5, smooth=True)
        else:
            ir = int(wave_r)
            c.create_arc(cx - ir, cy - ir, cx + ir, cy + ir,
                         start=math.degrees(self._orb_inner), extent=80,
                         outline=self._ac(r, g, b, 80), width=1.5, style="arc")

        # Luminous layered core
        core_r = int((base_r * 0.24) + breath * 0.35)
        for step in range(4, 0, -1):
            cr = int(core_r * (0.55 + 0.28 * step))
            c.create_oval(cx - cr, cy - cr, cx + cr, cy + cr, fill=self._ac(r, g, b, int(235 / step)), outline="")
        pt = max(6, int(core_r * 0.42))
        c.create_oval(cx - pt, cy - pt, cx + pt, cy + pt, fill="#CBD5E1" if st == "PAUSED" else "#FFF8EB", outline="")

    # ── Main Animation Loop ──────────────────────────────────────────────────
    def _animate(self):
        if getattr(self, "_shutting_down", False):
            return
        # Arka plan threadlerinden gelen UI işlerini ana Tk threadinde güvenle çalıştır
        for _ in range(24):
            try:
                cb = self._ui_queue.get_nowait()
            except queue.Empty:
                break
            try:
                cb()
            except Exception:
                pass
        try:
            self._animate_step()
        except Exception:
            pass
        if not getattr(self, "_shutting_down", False):
            try:
                self.root.after(40, self._animate)
            except Exception:
                pass

    def _animate_step(self):
        self.tick += 1
        t, now = self.tick, time.time()

        if self.user_speaking and now > self._user_speaking_until:
            self.user_speaking = False
        if t % 50 == 0:
            threading.Thread(target=self._update_stats, daemon=True).start()
        if t % 1800 == 1:
            self._kick_brief_refresh()

        if self._timer_mode == "countdown" and now >= self._timer_end:
            from services.focus_guard import FOCUS_GUARD
            finished_label = self._timer_label
            was_pom = getattr(self, "_pomodoro_active", False)
            self._pomodoro_active = False
            if was_pom or FOCUS_GUARD.is_active:
                # Önce PC sesini ve bildirimleri geri aç ki bitiş alarmı ve V.O.R.I.O.N sesi net duyulsun!
                FOCUS_GUARD.deactivate()
                if not getattr(self, "_manual_focus_on", False):
                    cb_foc = getattr(self, "on_focus_mode_toggle", None)
                    if callable(cb_foc):
                        try:
                            cb_foc(False)
                        except Exception:
                            pass
            self._timer_mode = "idle"
            self._timer_done_until = now + 8.0
            self.sound.play_timer_alarm()
            self.focus_panel("timer", duration_ms=8000)
            if hasattr(self, "_timer_status_lbl"):
                done_lbl = f"⏰ Süre bitti! ({finished_label})" if finished_label else "⏰ Süre bitti!"
                self._timer_status_lbl.configure(text=done_lbl, fg=C_GREEN)
            log_lbl = f" ({finished_label})" if finished_label else ""
            self.write_log(f"SYS: ⏰ Süre bitti! Zamanlayıcı tamamlandı{log_lbl}.")
            if self.on_timer_finished:
                threading.Thread(target=self.on_timer_finished, args=(finished_label,), daemon=True).start()

        if self._active_nav == "hud":
            self._draw_orb()

            # Update state readout
            st = self._effective_state()
            self._state_main_lbl.configure(text=STATE_TR.get(st, st), fg=STATE_HEX_COLORS.get(st, C_PRI))
            self._state_desc_lbl.configure(text=STATE_DESC.get(st, ""))

            # Focus highlights
            fk = self._panel_focus if now < self._panel_focus_until else ""
            self._card_time.configure(highlightbackground=C_PRI if fk == "time" else C_BORDER)
            self._card_sys.configure(highlightbackground=C_PRI if fk == "system" else C_BORDER)
            self._card_timer.configure(highlightbackground=C_PRI if fk == "timer" else C_BORDER)
            self._card_weather.configure(highlightbackground=C_PRI if fk == "weather" else C_BORDER)

            # Update gauges & text every ~200ms
            if t % 5 == 0:
                lt = time.localtime()
                self._draw_ring_gauge(
                    self._clock_canvas, lt.tm_sec / 60.0, C_PRI,
                    f"{lt.tm_hour:02d}:{lt.tm_min:02d}", f"{lt.tm_sec:02d}",
                )
                self._date_lbl.configure(text=self._tr_date_str())
                up = int(now - self._started_at)
                uh, rem = divmod(up, 3600)
                um, us = divmod(rem, 60)
                self._uptime_lbl.configure(text=f"Oturum · {uh:02d}:{um:02d}:{us:02d}")

                cpu = self._stats["cpu"]
                self._draw_ring_gauge(
                    self._cpu_canvas, cpu / 100.0, C_RED if cpu > 80 else C_PRI,
                    f"%{cpu:.0f}", "CPU",
                )
                self._update_stat_bar(self._ram_lbl, self._stats["ram"])
                self._update_stat_bar(self._disk_lbl, self._stats["disk"], " dolu")
                batt = self._stats["battery"]
                chg = " · Şarjda" if self._stats.get("charging") else ""
                self._batt_lbl.configure(text=f"%{batt:.0f}{chg}", fg=C_GREEN if batt > 25 else C_RED)

                dn, up_k = self._stats["net_down"], self._stats["net_up"]
                dn_s = f"{dn / 1024:.1f} MB/s" if dn >= 1024 else f"{dn:.0f} KB/s"
                up_s = f"{up_k / 1024:.1f} MB/s" if up_k >= 1024 else f"{up_k:.0f} KB/s"
                self._net_lbl.configure(text=f"Ağ   ↓ {dn_s}   ↑ {up_s}")

                if self._timer_mode == "countdown":
                    rem_t = max(0, int(math.ceil(self._timer_end - now)))
                    h, rem_m = divmod(rem_t, 3600)
                    m, s = divmod(rem_m, 60)
                    txt_t = f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"
                    self._draw_ring_gauge(self._timer_canvas, rem_t / max(1.0, self._timer_total), C_PRI, txt_t, "Kalan")
                elif self._timer_mode == "stopwatch":
                    el = int(now - self._stopwatch_start)
                    h, rem_m = divmod(el, 3600)
                    m, s = divmod(rem_m, 60)
                    txt_t = f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"
                    self._draw_ring_gauge(self._timer_canvas, (el % 60) / 60.0, C_GREEN, txt_t, "Aktif")
                elif now < self._timer_done_until:
                    pulse_c = C_GREEN if (int(now * 2) % 2 == 0) else C_PRI
                    self._draw_ring_gauge(self._timer_canvas, 1.0, pulse_c, "BİTTİ!", "Süre Doldu")
                else:
                    self._draw_ring_gauge(self._timer_canvas, 0.0, C_PRI, "00:00", "Hazır")
                    if hasattr(self, "_timer_status_lbl") and self._timer_status_lbl.cget("text").startswith("⏰"):
                        self._timer_status_lbl.configure(text="", fg=C_SUBTEXT)

    # ── Setup / API Modal ────────────────────────────────────────────────────
    def wait_for_api_key(self):
        while not self._api_key_ready or getattr(self, "_auth_gate_locked", False):
            time.sleep(0.1)

    def _open_api_settings(self):
        self._show_setup_ui(edit_mode=self._api_key_ready)

    def _close_setup_ui(self):
        ov = getattr(self, "_setup_overlay", None)
        if ov is not None and ov.winfo_exists():
            ov.destroy()
        self._setup_overlay = None
        if self.setup_frame and self.setup_frame.winfo_exists():
            self.setup_frame.destroy()
        self.setup_frame = None

    def _show_setup_ui(self, edit_mode: bool = False):
        self._close_setup_ui()
        overlay = tk.Frame(self.root, bg=C_BG)
        overlay.place(x=0, y=0, relwidth=1, relheight=1)
        overlay.lift()
        self._setup_overlay = overlay

        card = tk.Frame(overlay, bg=C_CARD, highlightbackground=C_BORDER, highlightthickness=1)
        card.place(relx=0.5, rely=0.5, anchor="center")
        self.setup_frame = card
        pad = tk.Frame(card, bg=C_CARD)
        pad.pack(padx=38, pady=30)

        try:
            lg_p = resource_path("Icon", "vorion.png")
            if lg_p.exists():
                ph = ImageTk.PhotoImage(Image.open(lg_p).resize((52, 52), Image.Resampling.LANCZOS))
                lg = tk.Label(pad, image=ph, bg=C_CARD)
                lg._img_ref = ph  # type: ignore[attr-defined]
                lg.pack(pady=(0, 6))
        except Exception:
            pass

        tk.Label(pad, text=SYSTEM_NAME, fg=C_PRI, bg=C_CARD, font=font_display(20)).pack()
        tk.Label(
            pad,
            text="API Anahtarını Güncelle" if edit_mode else "Tek Adımda Başla — Sadece Gemini API Anahtarı Yeterli",
            fg=C_TEXT, bg=C_CARD, font=font_body_bold(10),
        ).pack(pady=(4, 14))

        guide = tk.Frame(pad, bg=C_PANEL, highlightbackground=C_BORDER, highlightthickness=1)
        guide.pack(fill="x", pady=(0, 14))
        gpad = tk.Frame(guide, bg=C_PANEL)
        gpad.pack(fill="x", padx=14, pady=12)
        tk.Label(
            gpad,
            text="1. Aşağıdaki butona basıp ücretsiz anahtarını oluştur (AIza... ile başlar).\n"
                 "2. Kopyaladığın anahtarı yapıştır ve 'Kaydet ve Başla'ya tıkla — hepsi bu kadar!",
            fg=C_SUBTEXT, bg=C_PANEL, font=font_body(9), anchor="w", justify="left", wraplength=420,
        ).pack(fill="x", pady=(0, 10))

        tk.Button(
            gpad, text="🌐  1. Ücretsiz Gemini API Anahtarı Al (Google AI Studio)",
            command=lambda: webbrowser.open("https://aistudio.google.com/apikey"),
            bg=C_HOVER, fg=C_PRI, activebackground=C_PRI, activeforeground="#050608",
            font=font_body_bold(9), borderwidth=0, pady=8, cursor="hand2",
        ).pack(fill="x")

        config = load_app_config()
        key_hdr = tk.Frame(pad, bg=C_CARD)
        key_hdr.pack(fill="x")
        tk.Label(key_hdr, text="GEMINI API ANAHTARI", fg=C_SUBTEXT, bg=C_CARD, font=font_body_bold(8), anchor="w").pack(side="left")

        self.api_entry = tk.Entry(
            pad, width=42, fg=C_TEXT, bg=C_PANEL, insertbackground=C_PRI,
            borderwidth=0, font=font_body(11), show="•",
            highlightthickness=1, highlightbackground=C_BORDER,
        )

        def _paste_clip():
            try:
                clip = str(self.root.clipboard_get() or "").strip()
                if clip:
                    self.api_entry.delete(0, tk.END)
                    self.api_entry.insert(0, clip)
            except Exception:
                pass

        tk.Button(
            key_hdr, text="📋 Panodan Yapıştır", command=_paste_clip,
            fg=C_PRI, bg=C_PANEL, font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=8, pady=2,
        ).pack(side="right")

        self.api_entry.pack(fill="x", pady=(6, 8), ipady=7)
        saved_k = str(config.get("gemini_api_key") or "").strip()
        if saved_k:
            self.api_entry.insert(0, saved_k)
        else:
            # Panoda halihazırda AIza... ile başlayan bir Gemini anahtarı varsa otomatik doldur!
            try:
                clip_cand = str(self.root.clipboard_get() or "").strip()
                if clip_cand.startswith("AIza") and 28 <= len(clip_cand) <= 64 and " " not in clip_cand:
                    self.api_entry.insert(0, clip_cand)
            except Exception:
                pass

        self._setup_err_lbl = tk.Label(pad, text="", fg=C_RED, bg=C_CARD, font=font_body_bold(8))
        self._setup_err_lbl.pack(fill="x", pady=(0, 8))

        # Şehir arka planda varsayılan olarak saklanır (ekstra zorunlu alan kalabalığı yok)
        self.weather_entry = None
        self._setup_default_city = str(config.get("weather_location", "") or "İzmir")

        btns = tk.Frame(pad, bg=C_CARD)
        btns.pack(fill="x")
        tk.Button(
            btns, text="🚀  Kaydet ve Başla" if not edit_mode else "✓  Kaydet",
            command=self._save_api_key, bg=C_PRI, fg="#050608", activebackground=C_GOLD,
            font=font_body_bold(10), borderwidth=0, pady=10, cursor="hand2",
        ).pack(side="left", fill="x", expand=True)
        if edit_mode:
            tk.Button(
                btns, text="Kapat", command=self._close_setup_ui, bg=C_PANEL, fg=C_TEXT,
                font=font_body_bold(10), borderwidth=0, padx=18, pady=10, cursor="hand2",
            ).pack(side="left", padx=(8, 0))

        self.api_entry.focus_set()
        self.api_entry.bind("<Return>", lambda e: self._save_api_key())

    def _save_api_key(self):
        was_ready = self._api_key_ready
        key = self.api_entry.get().strip() if self.api_entry else ""
        if not key or len(key) < 15:
            if hasattr(self, "_setup_err_lbl") and self._setup_err_lbl.winfo_exists():
                self._setup_err_lbl.configure(text="⚠ Lütfen geçerli bir Gemini API anahtarı (AIza...) yapıştır.")
            return
        loc = (
            self.weather_entry.get().strip()
            if getattr(self, "weather_entry", None) is not None
            else getattr(self, "_setup_default_city", "İzmir")
        )
        save_app_config({"gemini_api_key": key, "voice": self._current_voice, "weather_location": loc or "İzmir"})
        self._close_setup_ui()
        self._api_key_ready = True
        self._refresh_settings_status()
        self._kick_brief_refresh()
        self.write_log("SYS: API ayarları güncellendi." if was_ready else "SYS: VORION hazır. Dinliyorum...")

    # ══════════════════════════════════════════════════════════════════════════
    # v2.5.0 MASAÜSTÜ MOTORLARI: 4 TEMA · CLAUDE/GEMINI ZEN · + MENÜSÜ · URL ·
    # GÖREV KUYRUĞU · QR EŞLEŞTİRME · MCP · RAG · PC AJANI · CANLI REHBER · PIN
    # ══════════════════════════════════════════════════════════════════════════

    @staticmethod
    def _apply_theme_globals(theme_id: str):
        global C_BG, C_PANEL, C_CARD, C_BORDER, C_DIVIDER, C_HOVER, C_PRI, C_GOLD, C_TEXT, C_SUBTEXT, C_MID
        pal = DESKTOP_THEMES.get(theme_id) or DESKTOP_THEMES["dark-gold"]
        C_BG = pal["bg"]
        C_PANEL = pal["panel"]
        C_CARD = pal["card"]
        C_BORDER = pal["border"]
        C_DIVIDER = pal["divider"]
        C_HOVER = pal["hover"]
        C_PRI = pal["pri"]
        C_GOLD = pal["gold"]
        C_TEXT = pal["text"]
        C_SUBTEXT = pal["subtext"]
        C_MID = pal["mid"]
        STATE_HEX_COLORS["LISTENING"] = C_PRI
        STATE_HEX_COLORS["INITIALISING"] = C_GOLD
        STATE_HEX_COLORS["PAUSED"] = C_SUBTEXT

    def _open_theme_menu(self):
        """Modern renk önizlemeli görsel Tema Seçici (🎨 butonunun hemen altında açılır)."""
        existing = getattr(self, "_theme_popup_win", None)
        if existing is not None:
            try:
                if existing.winfo_exists():
                    existing.destroy()
                    self._theme_popup_win = None
                    return
            except Exception:
                pass

        pop = tk.Toplevel(self.root)
        pop.overrideredirect(True)
        pop.configure(bg=C_PRI)
        self._theme_popup_win = pop

        box = tk.Frame(pop, bg=C_PANEL, padx=12, pady=10)
        box.pack(padx=1, pady=1)

        def _close():
            try:
                if pop.winfo_exists():
                    pop.destroy()
            except Exception:
                pass
            self._theme_popup_win = None

        hdr = tk.Frame(box, bg=C_PANEL)
        hdr.pack(fill="x", pady=(0, 8))
        tk.Label(hdr, text="🎨  Görünüm Teması", fg=C_PRI, bg=C_PANEL, font=font_display(10)).pack(side="left")
        tk.Button(
            hdr, text="✕", command=_close, fg=C_SUBTEXT, bg=C_PANEL,
            activeforeground=C_RED, activebackground=C_PANEL,
            font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=4,
        ).pack(side="right")

        descs = {
            "dark-gold": "Koyu derin arka plan · Altın vurgu",
            "amoled": "Saf siyah OLED · Yüksek kontrast",
            "light": "Aydınlık gündüz arayüzü",
            "sepia": "Göz yormayan sıcak okuma tonu",
        }

        for tid, pal in DESKTOP_THEMES.items():
            is_act = (tid == self._active_theme)
            card = tk.Frame(
                box, bg=C_CARD if is_act else C_PANEL,
                highlightthickness=1, highlightbackground=C_PRI if is_act else C_BORDER,
                padx=10, pady=8, cursor="hand2",
            )
            card.pack(fill="x", pady=3)

            # Renk önizleme dairesi (arka plan + altın vurgu)
            sw = tk.Canvas(card, width=28, height=28, bg=card["bg"], highlightthickness=0, cursor="hand2")
            sw.pack(side="left", padx=(0, 10))
            sw.create_oval(2, 2, 26, 26, fill=pal["bg"], outline=pal["pri"], width=2.2)
            sw.create_oval(10, 10, 18, 18, fill=pal["pri"], outline="")

            txt_f = tk.Frame(card, bg=card["bg"], cursor="hand2")
            txt_f.pack(side="left", fill="x", expand=True)
            l1 = tk.Label(txt_f, text=pal["name"], fg=C_PRI if is_act else C_TEXT, bg=card["bg"], font=font_body_bold(9), anchor="w", cursor="hand2")
            l1.pack(anchor="w")
            l2 = tk.Label(txt_f, text=descs.get(tid, ""), fg=C_SUBTEXT, bg=card["bg"], font=font_body(7), anchor="w", cursor="hand2")
            l2.pack(anchor="w")

            if is_act:
                tk.Label(card, text="✓ Aktif", fg=C_GREEN, bg=card["bg"], font=font_body_bold(8)).pack(side="right", padx=(8, 0))

            def _pick(_e=None, t=tid):
                _close()
                self._set_desktop_theme(t)

            for w in (card, sw, txt_f, l1, l2):
                w.bind("<Button-1>", _pick)

        pop.update_idletasks()
        pw, ph = max(270, pop.winfo_reqwidth()), pop.winfo_reqheight()
        sw_scr = self.root.winfo_screenwidth()
        try:
            bx = self._theme_top_btn.winfo_rootx()
            by = self._theme_top_btn.winfo_rooty() + self._theme_top_btn.winfo_height() + 6
            if bx <= 10 and by <= 10:
                raise ValueError("unmapped")
            x = max(12, min(sw_scr - pw - 14, bx + self._theme_top_btn.winfo_width() - pw))
            y = max(48, by)
        except Exception:
            x = max(12, sw_scr - pw - 24)
            y = 64
        pop.geometry(f"{pw}x{ph}+{x}+{y}")
        pop.bind("<FocusOut>", lambda _e: pop.after(120, lambda: _close() if pop.winfo_exists() and pop.focus_get() is None else None))
        pop.bind("<Escape>", lambda _e: _close())
        pop.focus_force()

    def _set_desktop_theme(self, theme_id: str):
        if theme_id not in DESKTOP_THEMES:
            return
        old_pal = DESKTOP_THEMES.get(self._active_theme, DESKTOP_THEMES["dark-gold"])
        new_pal = DESKTOP_THEMES[theme_id]
        cmap = {old_pal[k].lower(): new_pal[k] for k in old_pal if isinstance(old_pal[k], str) and old_pal[k].startswith("#")}
        self._active_theme = theme_id
        self._apply_theme_globals(theme_id)
        save_app_config({"ui_theme": theme_id})

        def _recolor(widget):
            for opt in ("bg", "fg", "insertbackground", "highlightbackground", "highlightcolor", "troughcolor", "activebackground", "activeforeground"):
                try:
                    cur = str(widget.cget(opt) or "").lower()
                    if cur in cmap:
                        widget.configure(**{opt: cmap[cur]})
                except Exception:
                    pass
            for ch in widget.winfo_children():
                _recolor(ch)

        _recolor(self.root)
        self._configure_zen_chat_tags()
        if hasattr(self, "log_text"):
            self.log_text.tag_config("you", foreground=C_TEXT)
            self.log_text.tag_config("ai", foreground=C_PRI)
            self.log_text.tag_config("sys", foreground=C_GOLD)
        self.write_log(f"SYS: 🎨 Tema değiştirildi → {new_pal['name']}")

    def _toggle_view_mode(self):
        self._zen_mode = not self._zen_mode
        save_app_config({"desktop_view_mode": "zen" if self._zen_mode else "command"})
        self._apply_view_mode_ui()

    def _apply_view_mode_ui(self):
        if not hasattr(self, "_zen_stage") or not hasattr(self, "_cmd_grid"):
            return
        if self._zen_mode:
            self._cmd_grid.pack_forget()
            self._cmd_bar_frame.pack_forget()
            self._cmd_bar_div.pack_forget()
            self._zen_stage.pack(fill="both", expand=True)
            if hasattr(self, "_view_mode_btn"):
                self._view_mode_btn.configure(text="🎛 Komuta")
        else:
            self._zen_stage.pack_forget()
            self._cmd_bar_div.pack(fill="x", side="bottom")
            self._cmd_bar_frame.pack(fill="x", side="bottom")
            self._cmd_grid.pack(fill="both", expand=True, padx=16, pady=14)
            if hasattr(self, "_view_mode_btn"):
                self._view_mode_btn.configure(text="✨ Sade")

    def _toggle_ephemeral_mode(self):
        self._ephemeral_mode = not self._ephemeral_mode
        if hasattr(self, "_eph_top_btn"):
            self._eph_top_btn.configure(
                fg="#050608" if self._ephemeral_mode else C_SUBTEXT,
                bg=C_PRI if self._ephemeral_mode else C_CARD,
            )
        self.write_log(
            "SYS: 🕶 Geçici (Gizli) Sohbet AÇIK — bu oturum geçmişe ve hafızaya kaydedilmeyecek."
            if self._ephemeral_mode else "SYS: 🕶 Geçici Sohbet kapatıldı."
        )

    def _select_expert_mode(self, mode: str):
        self._expert_mode = mode
        for eid, btn in getattr(self, "_expert_chip_btns", {}).items():
            act = (eid == mode)
            btn.configure(
                fg="#050608" if act else C_SUBTEXT,
                bg=C_PRI if act else C_PANEL,
                highlightbackground=C_PRI if act else C_BORDER,
            )
        if hasattr(self, "_lang_coach_menu"):
            if mode == "language_coach":
                self._lang_coach_menu.pack(side="left", padx=(2, 0))
            else:
                self._lang_coach_menu.pack_forget()
        try:
            from services import expert_modes
            expert_modes.set_expert_mode_config(mode, self._lang_coach_target, "B1")
            name = expert_modes.EXPERT_MODES.get(mode, {}).get("name", mode)
        except Exception:
            save_app_config({"active_expert_mode": mode})
            name = mode
        extra = f" ({self._lang_coach_target})" if mode == "language_coach" else ""
        self.write_log(f"SYS: Uzman modu → {name}{extra}")

    def _on_lang_coach_change(self, lang: str):
        self._lang_coach_target = lang
        save_app_config({"language_coach_target": lang})
        self.write_log(f"SYS: 🗣 Dil Koçu hedef dili → {lang}")

    # ── Sürükle-Bırak (Sola/Sağa/Yukarı/Aşağı) + ◀/▶/▲/▼ Masaüstü HUD Düzeni ─
    def _attach_widget_order_bar(self, parent, widget_id: str, title: str):
        hdr = tk.Frame(parent, bg=C_CARD)
        hdr.pack(fill="x")
        grip = tk.Label(hdr, text="⠿", fg=C_MID, bg=C_CARD, font=font_body_bold(10), cursor="fleur")
        grip.pack(side="left", padx=(0, 4))
        lbl = tk.Label(hdr, text=title, fg=C_PRI, bg=C_CARD, font=font_body_bold(9), cursor="fleur")
        lbl.pack(side="left")

        for g in (grip, lbl):
            g.bind("<ButtonPress-1>", lambda e, wid=widget_id: self._on_widget_drag_start(e, wid))
            g.bind("<B1-Motion>", lambda e, wid=widget_id: self._on_widget_drag_motion(e, wid))
            g.bind("<ButtonRelease-1>", lambda e, wid=widget_id: self._on_widget_drag_drop(e, wid))

        tk.Button(
            hdr, text="⇄", command=lambda wid=widget_id: self._move_widget_column(wid),
            fg=C_MID, bg=C_CARD, activeforeground=C_PRI, activebackground=C_HOVER,
            font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=3,
        ).pack(side="right")
        tk.Button(
            hdr, text="▼", command=lambda wid=widget_id: self._move_left_widget(wid, 1),
            fg=C_MID, bg=C_CARD, activeforeground=C_PRI, activebackground=C_HOVER,
            font=font_body(7), borderwidth=0, cursor="hand2", padx=2,
        ).pack(side="right")
        tk.Button(
            hdr, text="▲", command=lambda wid=widget_id: self._move_left_widget(wid, -1),
            fg=C_MID, bg=C_CARD, activeforeground=C_PRI, activebackground=C_HOVER,
            font=font_body(7), borderwidth=0, cursor="hand2", padx=2,
        ).pack(side="right")
        return hdr

    def _widget_column_of(self, widget_id: str) -> str:
        if widget_id in self._hud_layout.get("right", []):
            return "right"
        return "left"

    def _resolve_drop_target(self, x_root: int, y_root: int) -> tuple[str, int]:
        """Sürükleme sırasında hedef sütunu (left/right) ve satır indeksini hesaplar."""
        try:
            cx = self._center_card.winfo_rootx() + (self._center_card.winfo_width() / 2.0)
            target_col = "right" if x_root >= cx else "left"
        except Exception:
            target_col = "left"
        col_list = list(self._hud_layout.get(target_col, []))
        insert_idx = len(col_list)
        for idx, wid in enumerate(col_list):
            card = self._all_hud_cards.get(wid)
            if card is None:
                continue
            try:
                mid_y = card.winfo_rooty() + (card.winfo_height() / 2.0)
                if y_root < mid_y:
                    insert_idx = idx
                    break
            except Exception:
                continue
        return target_col, insert_idx

    def _on_widget_drag_start(self, event, widget_id: str):
        self._dragging_widget_id = widget_id
        self._dragging_start_x = event.x_root
        self._dragging_start_y = event.y_root
        card = self._all_hud_cards.get(widget_id)
        if card is not None:
            try:
                card.configure(highlightbackground=C_PRI, highlightthickness=2)
            except Exception:
                pass

    def _on_widget_drag_motion(self, event, widget_id: str):
        if getattr(self, "_dragging_widget_id", None) != widget_id:
            return
        dx = abs(event.x_root - getattr(self, "_dragging_start_x", event.x_root))
        dy = abs(event.y_root - getattr(self, "_dragging_start_y", event.y_root))
        if dx < 14 and dy < 14:
            return
        target_col, insert_idx = self._resolve_drop_target(event.x_root, event.y_root)
        try:
            col_num = 0 if target_col == "left" else 2
            self._drop_indicator.grid(row=insert_idx + 1, column=col_num, sticky="ew", pady=2)
            self._drop_indicator.lift()
        except Exception:
            pass

    def _on_widget_drag_drop(self, event, widget_id: str):
        if getattr(self, "_dragging_widget_id", None) != widget_id:
            return
        self._dragging_widget_id = None
        try:
            self._drop_indicator.grid_forget()
        except Exception:
            pass
        card = self._all_hud_cards.get(widget_id)
        if card is not None:
            try:
                card.configure(highlightbackground=C_BORDER, highlightthickness=1)
            except Exception:
                pass
        dx = event.x_root - getattr(self, "_dragging_start_x", event.x_root)
        dy = event.y_root - getattr(self, "_dragging_start_y", event.y_root)
        if abs(dx) < 22 and abs(dy) < 22:
            return
        target_col, insert_idx = self._resolve_drop_target(event.x_root, event.y_root)
        src_col = self._widget_column_of(widget_id)
        if target_col == src_col and abs(dx) > 120:
            target_col = "right" if src_col == "left" else "left"
            insert_idx = len(self._hud_layout.get(target_col, []))
        self._place_widget_at(widget_id, target_col, insert_idx)

    def _place_widget_at(self, widget_id: str, target_col: str, insert_idx: int):
        if widget_id not in self._all_hud_cards:
            return
        left = [w for w in self._hud_layout.get("left", []) if w != widget_id]
        right = [w for w in self._hud_layout.get("right", []) if w != widget_id]
        dest = right if target_col == "right" else left
        idx = max(0, min(insert_idx, len(dest)))
        dest.insert(idx, widget_id)
        self._hud_layout = {"left": left, "right": right}
        self._left_widget_order = list(left)
        save_app_config({"desktop_hud_layout": self._hud_layout, "desktop_widget_order": left})
        self._pack_left_widgets()

    def _move_widget_column(self, widget_id: str):
        src_col = self._widget_column_of(widget_id)
        dst_col = "right" if src_col == "left" else "left"
        self._place_widget_at(widget_id, dst_col, len(self._hud_layout.get(dst_col, [])))

    def _pack_left_widgets(self):
        default_left = ["time", "sys", "timer", "notes"]
        default_right = ["weather", "sched", "chat"]
        all_known = list(self._all_hud_cards.keys())
        left = [w for w in self._hud_layout.get("left", []) if w in self._all_hud_cards]
        right = [w for w in self._hud_layout.get("right", []) if w in self._all_hud_cards and w not in left]
        for w in default_left:
            if w in all_known and w not in left and w not in right:
                left.append(w)
        for w in default_right:
            if w in all_known and w not in left and w not in right:
                right.append(w)
        self._hud_layout = {"left": left, "right": right}
        self._left_widget_order = list(left)

        for card in self._all_hud_cards.values():
            try:
                card.grid_forget()
            except Exception:
                pass
        try:
            self._drop_indicator.grid_forget()
        except Exception:
            pass

        max_rows = max(len(left), len(right), 1)
        for r in range(1, 10):
            self._cmd_grid.grid_rowconfigure(r, weight=0)
        for idx, wid in enumerate(left):
            row = idx + 1
            expand = idx == len(left) - 1
            self._all_hud_cards[wid].grid(
                row=row, column=0, sticky="nsew" if expand else "new",
                pady=(0, 0 if expand else 10),
            )
            if expand:
                self._cmd_grid.grid_rowconfigure(row, weight=1)
        for idx, wid in enumerate(right):
            row = idx + 1
            expand = idx == len(right) - 1
            self._all_hud_cards[wid].grid(
                row=row, column=2, sticky="nsew" if expand else "new",
                pady=(0, 0 if expand else 10),
            )
            if expand:
                self._cmd_grid.grid_rowconfigure(row, weight=1)
        try:
            self._center_card.grid_configure(row=1, column=1, rowspan=max(max_rows, 4), sticky="nsew", padx=12)
        except Exception:
            pass

    def _move_left_widget(self, widget_id: str, delta: int):
        col = self._widget_column_of(widget_id)
        order = list(self._hud_layout.get(col, []))
        if widget_id not in order:
            return
        idx = order.index(widget_id)
        nxt = idx + delta
        if 0 <= nxt < len(order):
            order[idx], order[nxt] = order[nxt], order[idx]
            self._hud_layout[col] = order
            self._left_widget_order = list(self._hud_layout["left"])
            save_app_config({"desktop_hud_layout": self._hud_layout, "desktop_widget_order": self._left_widget_order})
            self._pack_left_widgets()

    def _reset_left_widgets(self):
        self._hud_layout = {"left": ["time", "sys", "timer", "notes"], "right": ["weather", "sched", "chat"]}
        self._left_widget_order = list(self._hud_layout["left"])
        save_app_config({"desktop_hud_layout": self._hud_layout, "desktop_widget_order": self._left_widget_order})
        self._pack_left_widgets()
        self.write_log("SYS: ↺ Komuta Paneli kart düzeni varsayılana sıfırlandı.")

    def _start_custom_pomodoro(self):
        raw = self._custom_pom_var.get().strip().replace(",", ".") if hasattr(self, "_custom_pom_var") else "25"
        try:
            mins = float(raw)
        except ValueError:
            mins = 25.0
        mins = max(1.0, min(180.0, mins))
        secs = int(round(mins * 60))
        label = f"Pomodoro ({mins:g} dk)"
        self._start_countdown(secs, label=label)
        self.write_log(f"SYS: 🍅 {label} başlatıldı.")

    def _speak_vorion_voice(self, text: str, rate: float = 1.0) -> bool:
        """V.O.R.I.O.N'un kendi orijinal ses motoruyla (Gemini Live) sesli konuşur."""
        cb = getattr(self, "on_speak_vorion", None)
        if callable(cb):
            try:
                return bool(cb(text, rate))
            except Exception:
                return False
        return False

    # ── Claude/Gemini Zen Sohbet Akışı + Markdown + AI Aksiyonları ───────────
    def _configure_zen_chat_tags(self):
        if not hasattr(self, "_zen_chat_text"):
            return
        t = self._zen_chat_text
        t.tag_config("ts", foreground=C_MID, font=font_body(8))
        t.tag_config("you_lbl", foreground=C_PRI, font=font_body_bold(9))
        t.tag_config("you_body", foreground=C_TEXT, font=font_body(10), lmargin1=14, lmargin2=14)
        t.tag_config("ai_lbl", foreground=C_PRI, font=font_body_bold(9))
        t.tag_config("ai_body", foreground=C_TEXT, font=font_body(10), lmargin1=6, lmargin2=6)
        t.tag_config("md_h", foreground=C_PRI, font=font_display(12), spacing1=6, spacing3=3)
        t.tag_config("md_bold", foreground=C_TEXT, font=font_body_bold(10))
        t.tag_config("md_code", foreground=C_GOLD, background=C_PANEL, font=(FONT_MONO_FAMILY, 9))
        t.tag_config("sys", foreground=C_SUBTEXT, font=font_body(9))
        t.tag_config("err", foreground=C_RED, font=font_body_bold(9))

    def _insert_markdown_zen(self, t: tk.Text, body: str):
        import re
        from services.math_formatter import format_math_in_text
        in_code = False
        cleaned = format_math_in_text(str(body or ""))
        for line in cleaned.splitlines():
            if line.strip().startswith("```"):
                in_code = not in_code
                continue
            if in_code:
                t.insert(tk.END, "  " + line + "\n", "md_code")
                continue
            if line.startswith("#"):
                t.insert(tk.END, line.lstrip("# ").replace("**", "").strip() + "\n", "md_h")
                continue
            # Inline **bold** ve `code`
            parts = re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", line)
            for p in parts:
                if p.startswith("**") and p.endswith("**") and len(p) > 4:
                    t.insert(tk.END, p[2:-2], "md_bold")
                elif p.startswith("`") and p.endswith("`") and len(p) > 2:
                    t.insert(tk.END, p[1:-1], "md_code")
                else:
                    t.insert(tk.END, p, "ai_body")
            t.insert(tk.END, "\n")

    def _create_ai_action_bar(self, parent: tk.Widget, body: str, saved_id: str = "", feedback_init: str = "") -> tk.Frame:
        bar = tk.Frame(parent, bg=C_BG, pady=4)
        fb_state = {"val": feedback_init}

        up_btn = tk.Button(
            bar, text="👍",
            fg=C_GREEN if feedback_init == "up" else C_SUBTEXT, bg=C_BG,
            activeforeground=C_GREEN, activebackground=C_PANEL,
            font=font_body(10), borderwidth=0, cursor="hand2", padx=6, pady=2,
        )
        dn_btn = tk.Button(
            bar, text="👎",
            fg=C_RED if feedback_init == "down" else C_SUBTEXT, bg=C_BG,
            activeforeground=C_RED, activebackground=C_PANEL,
            font=font_body(10), borderwidth=0, cursor="hand2", padx=6, pady=2,
        )

        def _toggle_fb(kind: str, mid=saved_id, ub=up_btn, db=dn_btn):
            new_val = "" if fb_state["val"] == kind else kind
            fb_state["val"] = new_val
            ub.configure(fg=C_GREEN if new_val == "up" else C_SUBTEXT)
            db.configure(fg=C_RED if new_val == "down" else C_SUBTEXT)
            if mid and getattr(self, "_active_session_id", ""):
                try:
                    from services import chat_sessions
                    chat_sessions.set_feedback(self._active_session_id, mid, new_val)
                except Exception:
                    pass

        up_btn.configure(command=lambda: _toggle_fb("up"))
        dn_btn.configure(command=lambda: _toggle_fb("down"))
        up_btn.pack(side="left", padx=1)
        dn_btn.pack(side="left", padx=1)

        tk.Button(
            bar, text="↻", command=self._regenerate_last_reply,
            fg=C_SUBTEXT, bg=C_BG, activeforeground=C_PRI, activebackground=C_PANEL,
            font=font_body_bold(11), borderwidth=0, cursor="hand2", padx=6, pady=2,
        ).pack(side="left", padx=1)

        cp_btn = tk.Button(
            bar, text="📋",
            fg=C_SUBTEXT, bg=C_BG, activeforeground=C_PRI, activebackground=C_PANEL,
            font=font_body(10), borderwidth=0, cursor="hand2", padx=6, pady=2,
        )

        def _copy_ai(b=body, br=cp_btn):
            try:
                self.root.clipboard_clear()
                self.root.clipboard_append(b)
                br.configure(text="✓", fg=C_GREEN)
                self.root.after(1400, lambda: br.configure(text="📋", fg=C_SUBTEXT) if br.winfo_exists() else None)
            except Exception:
                pass

        cp_btn.configure(command=_copy_ai)
        cp_btn.pack(side="left", padx=1)

        tk.Button(
            bar, text="🔊", command=lambda b=body: self._play_audio_briefing(b, "VORION Yanıtı"),
            fg=C_PRI, bg=C_BG, activeforeground=C_GOLD, activebackground=C_PANEL,
            font=font_body(10), borderwidth=0, cursor="hand2", padx=6, pady=2,
        ).pack(side="left", padx=1)

        more_btn = tk.Button(
            bar, text="•••",
            fg=C_SUBTEXT, bg=C_BG, activeforeground=C_PRI, activebackground=C_PANEL,
            font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=6, pady=2,
        )
        more_btn.configure(command=lambda btn=more_btn, b=body: self._open_reply_more_menu(btn, b))
        more_btn.pack(side="left", padx=2)
        return bar

    def _append_zen_message(
        self,
        text: str,
        tag: str,
        *,
        attachments: list[dict] | None = None,
        msg_id: str = "",
        persist: bool = True,
        ts_override: str = "",
        feedback_init: str = "",
    ):
        t = self._zen_chat_text
        t.configure(state="normal")
        ts_str = ts_override or time.strftime("%H:%M")

        saved_id = msg_id
        if persist and tag in ("you", "ai") and not getattr(self, "_ephemeral_chat", False):
            try:
                from services import chat_sessions
                if not getattr(self, "_active_session_id", ""):
                    s = chat_sessions.create_session("Yeni Sohbet")
                    self._active_session_id = s["id"]
                clean_body = text.split(":", 1)[1].strip() if ":" in text else text
                rec = chat_sessions.append_message(
                    self._active_session_id, tag, clean_body,
                    attachments=attachments, msg_id=msg_id,
                )
                saved_id = rec.get("id", saved_id)
                self.root.after(40, self._refresh_chat_sidebar)
            except Exception:
                pass

        if tag == "you":
            body = text.split(":", 1)[1].strip() if ":" in text else text
            if body:
                self._last_user_prompt = body
            row = tk.Frame(t, bg=C_BG)
            bubble_outer = tk.Frame(row, bg=C_BG)
            bubble_outer.pack(side="right", padx=(60, 6), pady=(6, 2))

            bubble = tk.Frame(
                bubble_outer, bg=C_CARD,
                highlightthickness=1, highlightbackground=C_BORDER, padx=14, pady=9,
            )
            bubble.pack(anchor="e")

            if attachments:
                att_row = tk.Frame(bubble, bg=C_CARD)
                att_row.pack(anchor="e", pady=(0, 6 if body else 0))
                for att in attachments:
                    ap = str(att.get("path") or "")
                    aname = str(att.get("name") or Path(ap).name)
                    if att.get("kind") == "image" and ap and Path(ap).exists():
                        try:
                            im = Image.open(ap)
                            im.thumbnail((180, 120), Image.Resampling.LANCZOS)
                            ph = ImageTk.PhotoImage(im)
                            self._zen_img_refs.append(ph)
                            tk.Label(att_row, image=ph, bg=C_PANEL, highlightthickness=1, highlightbackground=C_PRI).pack(side="left", padx=3)
                        except Exception:
                            tk.Label(att_row, text=f"🖼️ {aname[:28]}", fg=C_PRI, bg=C_PANEL, font=font_body_bold(8), padx=8, pady=4).pack(side="left", padx=3)
                    else:
                        tk.Label(att_row, text=f"📄 {aname[:28]}", fg=C_PRI, bg=C_PANEL, font=font_body_bold(8), padx=8, pady=4).pack(side="left", padx=3)

            if body:
                tk.Label(
                    bubble, text=body, fg=C_TEXT, bg=C_CARD,
                    font=font_body(10), justify="left", anchor="w", wraplength=520,
                ).pack(anchor="w")

            u_acts = tk.Frame(bubble_outer, bg=C_BG)
            u_acts.pack(anchor="e", pady=(2, 0))
            tk.Label(u_acts, text=ts_str, fg=C_MID, bg=C_BG, font=font_body(7)).pack(side="left", padx=(0, 6))

            def _copy_user(b=body, btn_ref=None):
                try:
                    self.root.clipboard_clear()
                    self.root.clipboard_append(b)
                    if btn_ref is not None:
                        btn_ref.configure(text="✓", fg=C_GREEN)
                        self.root.after(1200, lambda: btn_ref.configure(text="📋", fg=C_MID) if btn_ref.winfo_exists() else None)
                except Exception:
                    pass

            u_cp = tk.Button(
                u_acts, text="📋", fg=C_MID, bg=C_BG, activeforeground=C_PRI, activebackground=C_PANEL,
                font=font_body(9), borderwidth=0, cursor="hand2", padx=4, pady=1,
            )
            u_cp.configure(command=lambda b=body, br=u_cp: _copy_user(b, br))
            u_cp.pack(side="left", padx=1)

            tk.Button(
                u_acts, text="✏️", command=lambda b=body, mid=saved_id: self._begin_edit_message(b, mid),
                fg=C_MID, bg=C_BG, activeforeground=C_PRI, activebackground=C_PANEL,
                font=font_body(9), borderwidth=0, cursor="hand2", padx=4, pady=1,
            ).pack(side="left", padx=1)

            t.insert(tk.END, "\n")
            t.window_create(tk.END, window=row, stretch=True)
            t.insert(tk.END, "\n")

        elif tag == "ai":
            body = text.split(":", 1)[1].strip() if ":" in text else text
            t.insert(tk.END, f"\n✦ V.O.R.I.O.N  ·  {ts_str}\n", "ai_lbl")
            self._insert_markdown_zen(t, body)
            bar = self._create_ai_action_bar(t, body, saved_id=saved_id, feedback_init=feedback_init)
            t.window_create(tk.END, window=bar)
            t.insert(tk.END, "\n")
        elif tag == "err":
            t.insert(tk.END, f"⚠ {text}\n", "err")
        else:
            t.insert(tk.END, f"· {text.replace('SYS:', '').strip()}\n", "sys")
        t.see(tk.END)
        t.configure(state="disabled")

    def _get_zen_input_text(self) -> str:
        raw = self._zen_entry.get("1.0", "end-1c")
        if raw.strip() == getattr(self, "_zen_placeholder", ""):
            return ""
        return raw.strip()

    def _set_zen_input_text(self, value: str):
        self._zen_entry.delete("1.0", tk.END)
        if value:
            self._zen_entry.insert("1.0", value)
            self._zen_entry.configure(fg=C_TEXT)
        else:
            self._zen_entry.insert("1.0", getattr(self, "_zen_placeholder", ""))
            self._zen_entry.configure(fg=C_SUBTEXT)
        self._auto_resize_zen_entry()

    def _auto_resize_zen_entry(self, _e=None):
        try:
            txt = self._zen_entry.get("1.0", "end-1c")
            lines = max(1, min(5, txt.count("\n") + 1 + len(txt) // 95))
            if int(self._zen_entry.cget("height")) != lines:
                self._zen_entry.configure(height=lines)
        except Exception:
            pass

    def _on_zen_focus_in(self, _e=None):
        if self._zen_entry.get("1.0", "end-1c").strip() == getattr(self, "_zen_placeholder", ""):
            self._zen_entry.delete("1.0", tk.END)
            self._zen_entry.configure(fg=C_TEXT)

    def _on_zen_focus_out(self, _e=None):
        if not self._zen_entry.get("1.0", "end-1c").strip():
            self._zen_entry.insert("1.0", getattr(self, "_zen_placeholder", ""))
            self._zen_entry.configure(fg=C_SUBTEXT)
            self._zen_entry.configure(height=1)

    def _on_zen_return_key(self, event=None):
        if event is not None and (event.state & 0x0001):
            return None
        self._on_zen_submit()
        return "break"

    def _on_zen_paste(self, _event=None):
        """Ctrl+V ile hem panodaki kopyalanmış metni hem de ekran görüntüsü/resmi doğrudan sohbete yapıştırır."""
        self._on_zen_focus_in()
        try:
            from PIL import ImageGrab
            clip = ImageGrab.grabclipboard()
            if isinstance(clip, Image.Image):
                mdir = data_path("media")
                mdir.mkdir(parents=True, exist_ok=True)
                fp = mdir / f"pano_{int(time.time() * 1000)}.png"
                clip.save(fp, format="PNG")
                self._add_chat_attachment(str(fp))
                return "break"
            if isinstance(clip, list) and clip:
                added = False
                for p_str in clip:
                    if isinstance(p_str, str) and Path(p_str).is_file():
                        self._add_chat_attachment(p_str)
                        added = True
                if added:
                    return "break"
        except Exception:
            pass
        try:
            clip_txt = self.root.clipboard_get()
            if clip_txt:
                try:
                    self._zen_entry.delete("sel.first", "sel.last")
                except tk.TclError:
                    pass
                self._zen_entry.insert(tk.INSERT, clip_txt)
                self._zen_entry.configure(fg=C_TEXT)
                self._auto_resize_zen_entry()
                return "break"
        except Exception:
            pass
        return None

    def _attach_chat_files(self):
        """Sohbete resim (PNG/JPG/WEBP), PDF, Word (.docx) veya metin dosyası ekler."""
        paths = filedialog.askopenfilenames(
            title="Sohbete Resim / PDF / Dosya Ekle",
            filetypes=[
                ("Desteklenen Dosyalar", "*.png *.jpg *.jpeg *.webp *.bmp *.pdf *.docx *.txt *.md *.csv *.json *.py"),
                ("Görseller", "*.png *.jpg *.jpeg *.webp *.bmp"),
                ("PDF & Belgeler", "*.pdf *.docx *.txt *.md"),
                ("Tüm Dosyalar", "*.*"),
            ],
        )
        for p in paths or []:
            self._add_chat_attachment(p)
        if paths:
            self._focus_chat_input()

    def _add_chat_attachment(self, file_path: str):
        p = Path(file_path)
        if not p.exists() or not p.is_file():
            return
        ext = p.suffix.lower()
        kind = "image" if ext in (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif") else "file"
        if any(a.get("path") == str(p) for a in self._pending_attachments):
            return
        self._pending_attachments.append({"path": str(p), "name": p.name, "kind": kind})
        self._render_attach_strip()

    def _remove_chat_attachment(self, path_str: str):
        self._pending_attachments = [a for a in self._pending_attachments if a.get("path") != path_str]
        self._render_attach_strip()

    def _render_attach_strip(self):
        strip = getattr(self, "_chat_attach_strip", None)
        if strip is None:
            return
        for w in strip.winfo_children():
            w.destroy()
        if not self._pending_attachments:
            strip.pack_forget()
            return
        strip.pack(fill="x", pady=(0, 4), before=self._zen_pill)
        for att in self._pending_attachments:
            ap = att["path"]
            chip = tk.Frame(strip, bg=C_CARD, highlightbackground=C_PRI, highlightthickness=1, padx=8, pady=4)
            chip.pack(side="left", padx=(0, 6))
            if att["kind"] == "image":
                try:
                    im = Image.open(ap)
                    im.thumbnail((36, 36), Image.Resampling.LANCZOS)
                    ph = ImageTk.PhotoImage(im)
                    self._zen_img_refs.append(ph)
                    tk.Label(chip, image=ph, bg=C_CARD).pack(side="left", padx=(0, 6))
                except Exception:
                    pass
            icon = "🖼️" if att["kind"] == "image" else "📄"
            tk.Label(chip, text=f"{icon} {att['name'][:26]}", fg=C_TEXT, bg=C_CARD, font=font_body_bold(8)).pack(side="left")
            tk.Button(
                chip, text="✕", command=lambda p_s=ap: self._remove_chat_attachment(p_s),
                fg=C_RED, bg=C_CARD, font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=4,
            ).pack(side="left", padx=(4, 0))

    def _begin_edit_message(self, body: str, msg_id: str = ""):
        self._editing_msg_id = msg_id or "__edit__"
        self._set_zen_input_text(body)
        self._zen_entry.focus_set()
        self._zen_entry.mark_set(tk.INSERT, tk.END)
        try:
            self._chat_edit_bar.pack(fill="x", pady=(0, 4), before=self._zen_pill)
        except Exception:
            pass

    def _cancel_edit_message(self):
        self._editing_msg_id = None
        try:
            self._chat_edit_bar.pack_forget()
        except Exception:
            pass
        self._set_zen_input_text("")

    def _regenerate_last_reply(self):
        prompt = (getattr(self, "_last_user_prompt", "") or "").strip()
        if not prompt:
            return
        self.show_ai_activity("Yeniden üretiliyor...")
        if self.on_text_command:
            threading.Thread(
                target=lambda: self._invoke_text_command(prompt, None, skip_user_echo=True),
                daemon=True,
            ).start()

    def _invoke_text_command(self, text: str, attachments: list[dict] | None = None, skip_user_echo: bool = False):
        if not self.on_text_command:
            return
        try:
            self.on_text_command(text, attachments=attachments, skip_user_echo=skip_user_echo)
        except TypeError:
            self.on_text_command(text)

    def _on_zen_submit(self, _e=None):
        text = self._get_zen_input_text()
        atts = list(self._pending_attachments)
        if not text and not atts:
            return
        if self._editing_msg_id:
            if self._editing_msg_id != "__edit__" and getattr(self, "_active_session_id", ""):
                try:
                    from services import chat_sessions
                    chat_sessions.update_message(self._active_session_id, self._editing_msg_id, text)
                except Exception:
                    pass
            self._editing_msg_id = None
            try:
                self._chat_edit_bar.pack_forget()
            except Exception:
                pass
        self._pending_attachments.clear()
        self._render_attach_strip()
        self._set_zen_input_text("")
        self._handle_submitted_text(text, attachments=atts)

    # ── Dinamik V.O.R.I.O.N İşlem Sembolü (Yörünge Çekirdeği Animasyonu) ─────
    def show_ai_activity(self, label: str = "Düşünüyor..."):
        def _apply():
            if not hasattr(self, "_ai_activity_frame"):
                return
            self._ai_activity_lbl.configure(text=f"V.O.R.I.O.N · {label}")
            if not self._ai_activity_active:
                self._ai_activity_active = True
                try:
                    self._ai_activity_frame.pack(fill="x", pady=(0, 4), before=self._zen_pill)
                except Exception:
                    self._ai_activity_frame.pack(fill="x", pady=(0, 4))
                self._tick_ai_activity()
        self._safe_ui(_apply)

    def hide_ai_activity(self):
        def _apply():
            self._ai_activity_active = False
            if self._ai_activity_after_id:
                try:
                    self.root.after_cancel(self._ai_activity_after_id)
                except Exception:
                    pass
                self._ai_activity_after_id = None
            if hasattr(self, "_ai_activity_frame"):
                try:
                    self._ai_activity_frame.pack_forget()
                except Exception:
                    pass
        self._safe_ui(_apply)

    def _tick_ai_activity(self):
        if not self._ai_activity_active or not hasattr(self, "_ai_activity_canvas"):
            return
        try:
            c = self._ai_activity_canvas
            if not c.winfo_exists():
                return
            c.delete("all")
            a = self._ai_activity_angle
            self._ai_activity_angle = (a + 14.0) % 360.0
            c.create_arc(3, 3, 27, 27, start=a, extent=125, style="arc", outline=C_PRI, width=2.2)
            c.create_arc(7, 7, 23, 23, start=(-a * 1.4) % 360, extent=110, style="arc", outline=C_GOLD, width=1.6)
            pulse = 2.6 + 1.2 * math.sin(math.radians(a * 2.0))
            cx, cy = 15.0, 15.0
            c.create_polygon(
                cx, cy - pulse - 1.5, cx + pulse, cy, cx, cy + pulse + 1.5, cx - pulse, cy,
                fill=C_PRI, outline="",
            )
            self._ai_activity_after_id = self.root.after(45, self._tick_ai_activity)
        except Exception:
            self._ai_activity_active = False

    # ── Sol Kenar Çubuğu & Geçmiş Sohbet Yönetimi ────────────────────────────
    def _init_chat_sessions_ui(self):
        try:
            from services import chat_sessions
            sessions = chat_sessions.list_sessions()
            if sessions:
                self._active_session_id = sessions[0]["id"]
            else:
                s = chat_sessions.create_session("Yeni Sohbet")
                self._active_session_id = s["id"]
            self._refresh_chat_sidebar()
        except Exception:
            pass

    def _toggle_chat_sidebar(self):
        if not hasattr(self, "_chat_sidebar"):
            return
        if self._chat_sidebar_visible:
            self._chat_sidebar.pack_forget()
            self._chat_sidebar_visible = False
        else:
            self._chat_sidebar.pack(side="left", fill="y", before=self._zen_col.master)
            self._chat_sidebar_visible = True

    def _refresh_chat_sidebar(self):
        inner = getattr(self, "_sb_sessions_inner", None)
        if inner is None:
            return
        try:
            if not inner.winfo_exists():
                return
            from services import chat_sessions
            q = self._sb_search_var.get() if hasattr(self, "_sb_search_var") else ""
            sessions = chat_sessions.list_sessions(query=q)
            for w in inner.winfo_children():
                w.destroy()
            if not sessions:
                tk.Label(inner, text="Henüz sohbet yok.", fg=C_MID, bg=C_PANEL, font=font_body(8), pady=12).pack(fill="x")
                return
            for s in sessions[:35]:
                sid = s["id"]
                active = (sid == self._active_session_id)
                pin_prefix = "📌 " if s.get("pinned") else ""
                title = f"{pin_prefix}{s.get('title') or 'Yeni Sohbet'}"
                if len(title) > 28:
                    title = title[:27] + "…"
                btn = tk.Button(
                    inner, text=title, anchor="w",
                    command=lambda s_id=sid: self._load_chat_session(s_id),
                    fg=C_PRI if active else C_TEXT,
                    bg=C_CARD if active else C_PANEL,
                    activeforeground=C_PRI, activebackground=C_HOVER,
                    font=font_body_bold(8) if active else font_body(8),
                    borderwidth=0, cursor="hand2", padx=10, pady=6,
                )
                btn.pack(fill="x", pady=1, padx=2)
        except Exception:
            pass

    def _new_chat_session(self):
        try:
            from services import chat_sessions
            s = chat_sessions.create_session("Yeni Sohbet")
            self._active_session_id = s["id"]
            self._last_user_prompt = ""
            self._pending_attachments.clear()
            self._render_attach_strip()
            self._clear_log()
            self._refresh_chat_sidebar()
            self._focus_chat_input()
        except Exception:
            pass

    def _load_chat_session(self, session_id: str):
        try:
            from services import chat_sessions
            sess = chat_sessions.get_session(session_id)
            if not sess:
                return
            self._active_session_id = session_id
            self._clear_log()
            for m in sess.get("messages") or []:
                role = m.get("role", "sys")
                prefix = "Siz: " if role == "you" else ("VORION: " if role == "ai" else "SYS: ")
                self._append_zen_message(
                    prefix + str(m.get("text") or ""),
                    role,
                    attachments=m.get("attachments"),
                    msg_id=str(m.get("id") or ""),
                    persist=False,
                    ts_override=str(m.get("ts") or ""),
                    feedback_init=str(m.get("feedback") or ""),
                )
            self._refresh_chat_sidebar()
        except Exception:
            pass

    def _open_chat_three_dots_menu(self, anchor_btn: tk.Widget):
        """Sağ üstteki ⋮ üç nokta menüsü (Sohbet aksiyonları + sadeleştirilmiş görünüm/tema kontrolleri)."""
        if self._three_dots_popup and self._three_dots_popup.winfo_exists():
            self._three_dots_popup.destroy()
            self._three_dots_popup = None
            return
        pop = tk.Toplevel(self.root)
        pop.overrideredirect(True)
        pop.configure(bg=C_BORDER)
        self._three_dots_popup = pop
        box = tk.Frame(pop, bg=C_PANEL, padx=6, pady=6)
        box.pack(padx=1, pady=1)

        def _close():
            if pop.winfo_exists():
                pop.destroy()
            self._three_dots_popup = None

        def _row(txt, cmd, danger=False):
            tk.Button(
                box, text=txt, command=lambda: (_close(), cmd()), anchor="w",
                fg=C_RED if danger else C_TEXT, bg=C_PANEL,
                activeforeground="#050608" if not danger else "#FFFFFF",
                activebackground=C_RED if danger else C_PRI,
                font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=12, pady=6, width=26,
            ).pack(fill="x", pady=1)

        _row("📤   Sohbeti paylaş / kopyala", self._copy_active_chat_markdown)
        _row("📌   Sabitle / Kaldır", self._toggle_pin_active_chat)
        _row("✏️   Yeniden adlandır", self._rename_active_chat_modal)
        _row("📄   PDF dosyasını indir", self._export_active_chat_pdf)
        _row("📝   Not defterine ekle", self._save_active_chat_to_notes)
        tk.Frame(box, bg=C_DIVIDER, height=1).pack(fill="x", pady=4)
        _row("🎛   Komuta Paneli ↔ Sade Görünüm", self._toggle_view_mode)
        _row("🤖   Vori Maskotu Aç / Kapat", self._toggle_mascot_visibility)
        _row("🎨   Temayı Değiştir", lambda: self._open_theme_menu())
        _row("🕶   Geçici (Gizli) Sohbet", self._toggle_ephemeral_mode)
        _row("⛶   Tam Ekran (F11)", self._toggle_fullscreen)
        tk.Frame(box, bg=C_DIVIDER, height=1).pack(fill="x", pady=4)
        _row("🗑️   Sohbeti sil", self._delete_active_chat, danger=True)

        pop.update_idletasks()
        pw, ph = pop.winfo_reqwidth(), pop.winfo_reqheight()
        x = max(12, anchor_btn.winfo_rootx() + anchor_btn.winfo_width() - pw)
        y = anchor_btn.winfo_rooty() + anchor_btn.winfo_height() + 6
        pop.geometry(f"{pw}x{ph}+{x}+{y}")
        pop.bind("<FocusOut>", lambda _e: _close())
        pop.bind("<Escape>", lambda _e: _close())
        pop.focus_force()

    def _open_reply_more_menu(self, anchor_btn: tk.Widget, reply_body: str):
        pop = tk.Toplevel(self.root)
        pop.overrideredirect(True)
        pop.configure(bg=C_BORDER)
        box = tk.Frame(pop, bg=C_PANEL, padx=6, pady=6)
        box.pack(padx=1, pady=1)

        def _close():
            if pop.winfo_exists():
                pop.destroy()

        def _item(txt, fn):
            tk.Button(
                box, text=txt, command=lambda: (_close(), fn()), anchor="w",
                fg=C_TEXT, bg=C_PANEL, activeforeground="#050608", activebackground=C_PRI,
                font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=10, pady=6, width=22,
            ).pack(fill="x", pady=1)

        _item("🌱  Özüne İn (Basitleştir)", lambda: self._rewrite_reply(reply_body, "simplify_10"))
        _item("🔬  Derinlemesine Açıkla", lambda: self._rewrite_reply(reply_body, "technical"))
        _item("⚡  Kısaca Özetle", lambda: self._rewrite_reply(reply_body, "executive"))
        _item("📝  Not Defterine Ekle", lambda: self._save_text_to_notes("VORION Yanıtı", reply_body))

        pop.update_idletasks()
        pw, ph = pop.winfo_reqwidth(), pop.winfo_reqheight()
        x = anchor_btn.winfo_rootx()
        y = max(16, anchor_btn.winfo_rooty() - ph - 6)
        pop.geometry(f"{pw}x{ph}+{x}+{y}")
        pop.bind("<FocusOut>", lambda _e: _close())
        pop.bind("<Escape>", lambda _e: _close())
        pop.focus_force()

    def _copy_active_chat_markdown(self):
        try:
            from services import chat_sessions
            sess = chat_sessions.get_session(self._active_session_id)
            if not sess:
                return
            md = chat_sessions.format_session_markdown(sess)
            self.root.clipboard_clear()
            self.root.clipboard_append(md)
            self.write_log("SYS: 📤 Sohbet metni panoya kopyalandı.")
        except Exception:
            pass

    def _toggle_pin_active_chat(self):
        try:
            from services import chat_sessions
            pinned = chat_sessions.toggle_pin(self._active_session_id)
            self._refresh_chat_sidebar()
            self.write_log(f"SYS: 📌 Sohbet {'sabitlendi' if pinned else 'sabitlemesi kaldırıldı'}.")
        except Exception:
            pass

    def _rename_active_chat_modal(self):
        try:
            from services import chat_sessions
            sess = chat_sessions.get_session(self._active_session_id)
            if not sess:
                return
            win = tk.Toplevel(self.root)
            self._apply_window_icon(win)
            win.title("Sohbeti Yeniden Adlandır")
            win.configure(bg=C_BG)
            win.geometry("400x150")
            win.transient(self.root)
            pad = tk.Frame(win, bg=C_BG, padx=18, pady=16)
            pad.pack(fill="both", expand=True)
            tk.Label(pad, text="Yeni sohbet başlığı:", fg=C_PRI, bg=C_BG, font=font_body_bold(9)).pack(anchor="w")
            v = tk.StringVar(value=str(sess.get("title") or ""))
            ent = tk.Entry(pad, textvariable=v, fg=C_TEXT, bg=C_PANEL, insertbackground=C_PRI, font=font_body(10), borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER)
            ent.pack(fill="x", pady=10, ipady=6)
            ent.focus_set()

            def _save(_e=None):
                chat_sessions.rename_session(self._active_session_id, v.get())
                self._refresh_chat_sidebar()
                win.destroy()

            ent.bind("<Return>", _save)
            tk.Button(pad, text="Kaydet", command=_save, fg="#050608", bg=C_PRI, font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=16, pady=6).pack(side="right")
        except Exception:
            pass

    def _export_active_chat_pdf(self):
        try:
            from services import chat_sessions, doc_exporter
            sess = chat_sessions.get_session(self._active_session_id)
            if not sess:
                return
            md = chat_sessions.format_session_markdown(sess)
            res = doc_exporter.export_document(md, fmt="pdf", title=sess.get("title") or "VORION_Sohbet")
            if res.get("ok"):
                self.write_log(f"SYS: 📄 Sohbet PDF olarak indirildi: {res.get('path')}")
            else:
                self.write_log(f"ERR: PDF aktarma hatası: {res.get('error', '')}")
        except Exception as exc:
            self.write_log(f"ERR: PDF aktarma hatası: {exc}")

    def _save_text_to_notes(self, title: str, body: str):
        try:
            ndir = data_path("notes")
            ndir.mkdir(parents=True, exist_ok=True)
            safe = "".join(ch if ch.isalnum() or ch in " -_" else "_" for ch in (title or "not"))[:40].strip() or "not"
            fp = ndir / f"{safe}_{int(time.time())}.md"
            fp.write_text(f"# {title}\n\n{body}\n", encoding="utf-8")
            self.write_log(f"SYS: 📝 Not defterine kaydedildi: {fp.name}")
        except Exception as exc:
            self.write_log(f"ERR: Not kaydedilemedi: {exc}")

    def _save_active_chat_to_notes(self):
        try:
            from services import chat_sessions
            sess = chat_sessions.get_session(self._active_session_id)
            if not sess:
                return
            md = chat_sessions.format_session_markdown(sess)
            self._save_text_to_notes(sess.get("title") or "VORION Sohbeti", md)
        except Exception:
            pass

    def _delete_active_chat(self):
        try:
            from services import chat_sessions
            chat_sessions.delete_session(self._active_session_id)
            sessions = chat_sessions.list_sessions()
            if sessions:
                self._load_chat_session(sessions[0]["id"])
            else:
                self._new_chat_session()
        except Exception:
            pass

    def _open_images_gallery_modal(self):
        """Sohbete eklenen ve üretilen tüm görselleri yumuşak kartlarla gösterir."""
        win = tk.Toplevel(self.root)
        self._apply_window_icon(win)
        win.title("V.O.R.I.O.N — Resimler Galerisi")
        win.configure(bg=C_BG)
        win.geometry("680x500")
        win.transient(self.root)
        pad = tk.Frame(win, bg=C_BG, padx=18, pady=14)
        pad.pack(fill="both", expand=True)

        hdr = tk.Frame(pad, bg=C_BG)
        hdr.pack(fill="x", pady=(0, 10))
        tk.Label(hdr, text="🖼️  Resimler", fg=C_PRI, bg=C_BG, font=font_display(14)).pack(side="left")
        tk.Button(
            hdr, text="➕ Sohbete Resim Ekle", command=lambda: (win.destroy(), self._attach_chat_files()),
            fg="#050608", bg=C_PRI, font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=12, pady=5,
        ).pack(side="right")

        from services import chat_sessions
        imgs = chat_sessions.list_gallery_images(limit=36)
        if not imgs:
            tk.Label(
                pad, text="Henüz sohbete eklenmiş veya üretilmiş görsel yok.\nSohbette 📎 butonuna basabilir veya Ctrl+V ile ekran görüntüsü yapıştırabilirsin.",
                fg=C_SUBTEXT, bg=C_BG, font=font_body(10), pady=40, justify="center",
            ).pack(fill="both", expand=True)
            return

        canvas = tk.Canvas(pad, bg=C_BG, highlightthickness=0)
        sb = tk.Scrollbar(pad, orient="vertical", command=canvas.yview)
        grid_f = tk.Frame(canvas, bg=C_BG)
        grid_f.bind("<Configure>", lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=grid_f, anchor="nw")
        canvas.configure(yscrollcommand=sb.set)
        canvas.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        win._gal_refs = []  # type: ignore[attr-defined]
        for idx, item in enumerate(imgs):
            r, col = divmod(idx, 3)
            card = tk.Frame(grid_f, bg=C_CARD, highlightbackground=C_BORDER, highlightthickness=1, padx=8, pady=8)
            card.grid(row=r, column=col, padx=6, pady=6, sticky="nsew")
            try:
                im = Image.open(item["path"])
                im.thumbnail((175, 125), Image.Resampling.LANCZOS)
                ph = ImageTk.PhotoImage(im)
                win._gal_refs.append(ph)  # type: ignore[attr-defined]
                lbl = tk.Label(card, image=ph, bg=C_PANEL, cursor="hand2")
                lbl.pack()
                lbl.bind("<Button-1>", lambda _e, p=item["path"]: os.startfile(p) if sys.platform.startswith("win") else None)
            except Exception:
                tk.Label(card, text="🖼️", fg=C_PRI, bg=C_PANEL, font=font_display(20), width=12, height=4).pack()
            tk.Label(card, text=item["name"][:22], fg=C_TEXT, bg=C_CARD, font=font_body_bold(8)).pack(pady=(6, 0))
            tk.Button(
                card, text="Sohbete Ekle", command=lambda p=item["path"]: (self._add_chat_attachment(p), win.destroy()),
                fg=C_PRI, bg=C_PANEL, font=font_body_bold(7), borderwidth=0, cursor="hand2", padx=8, pady=3,
            ).pack(pady=(4, 0))

    def _focus_chat_input(self):
        try:
            self._switch_nav("hud")
            if self._zen_mode and hasattr(self, "_zen_entry"):
                self._zen_entry.focus_set()
                self._on_zen_focus_in()
            elif hasattr(self, "_input_entry"):
                self._input_entry.focus_set()
                self._on_cmd_focus_in()
        except Exception:
            pass

    def _ask_in_chat_tool(self, tool_kind: str, question: str):
        """Beyaz pop-up olmadan doğrudan sohbet içinde yazılı + sesli soru sorar."""
        self._pending_chat_tool = tool_kind
        self._switch_nav("hud")
        self.write_log(f"VORION: {question}")
        self._speak_vorion_voice(question)
        self._focus_chat_input()

    def _handle_pending_chat_tool(self, tool_kind: str, text: str):
        """Sohbetten beklenen araç cevabını işler (görsel, video, müzik, link, araştırma, pomodoro, canlı rehber)."""
        self._pending_chat_tool = None
        low = text.strip().lower()
        if low in ("iptal", "vazgeç", "vazgec", "cancel"):
            self.write_log("SYS: İşlem iptal edildi.")
            return
        if tool_kind in ("url_youtube", "url_web"):
            try:
                from services import url_analyzer
                urls = url_analyzer.detect_urls(text.strip())
                if urls:
                    if urls[0].get("kind") == "youtube":
                        self._last_youtube_url = urls[0]["url"]
                    self._render_zen_url_card(urls[0])
                else:
                    self.write_log("VORION: Geçerli bir http/https bağlantısı algılayamadım. Lütfen linki tam olarak yapıştır.")
            except Exception as exc:
                self.write_log(f"ERR: {exc}")
            return
        if tool_kind == "deep_research":
            self._run_deep_research_topic(text.strip())
            return
        if tool_kind in ("image", "video", "music"):
            self._run_media_generation(tool_kind, text.strip())
            return
        if tool_kind == "pomodoro":
            import re as _re
            m = _re.search(r"(\d+(?:[.,]\d+)?)", text)
            mins = float(m.group(1).replace(",", ".")) if m else 25.0
            mins = max(1.0, min(180.0, mins))
            if hasattr(self, "_custom_pom_var"):
                self._custom_pom_var.set(f"{mins:g}")
            self._start_countdown(int(round(mins * 60)), label=f"Pomodoro ({mins:g} dk)")
            msg = f"{mins:g} dakikalık Pomodoro başlatıldı. İyi odaklanmalar!"
            self.write_log(f"VORION: 🍅 {msg}")
            self._speak_vorion_voice(msg)
            return
        if tool_kind == "live_vision":
            q = text.strip()
            self._live_vision_question = q
            self._live_vision_active = False
            self.write_log("SYS: 👁 Ekranın inceleniyor, soruna göre yanıt hazırlanıyor...")
            def _ask_once():
                try:
                    from services import live_vision
                    jpg = live_vision.capture_screen_jpeg(max_width=1024, quality=72)
                    res = live_vision.analyze_frame(jpg, question=q)
                    if res.get("ok") and res.get("guidance"):
                        g = str(res["guidance"]).strip()
                        self.write_log(f"VORION: 👁 [Canlı Rehber] {g}")
                        self._speak_vorion_voice(g)
                    else:
                        self.write_log(f"ERR: Canlı Rehber yanıt üretemedi: {res.get('error', '')}")
                except Exception as exc:
                    self.write_log(f"ERR: Canlı Rehber hatası: {exc}")
            threading.Thread(target=_ask_once, daemon=True).start()
            return

    def _handle_submitted_text(self, text: str, attachments: list | None = None):
        if self.paused:
            self.write_log("SYS: VORION duraklatılmış durumda.")
            return
        if text.lower() in ("sus", "dur", "stop", "sessiz", "kes") and not attachments:
            self._stop_speaking_click()
            return
        if self._pending_chat_tool and not attachments:
            self.write_log(f"Siz: {text}")
            self._handle_pending_chat_tool(self._pending_chat_tool, text)
            return
        if attachments:
            shown_txt = text or ", ".join(a.get("name", "dosya") for a in attachments)
            if hasattr(self, "_zen_chat_text"):
                self._append_zen_message(f"Siz: {shown_txt}", "you", attachments=attachments)
            has_img = any(a.get("kind") == "image" for a in attachments)
            self.show_ai_activity("Görsel analiz ediliyor..." if has_img else "Belge okunuyor...")
            if self.on_text_command:
                threading.Thread(
                    target=lambda: self._invoke_text_command(text, attachments, skip_user_echo=True),
                    daemon=True,
                ).start()
            return
        try:
            from services import url_analyzer
            urls = url_analyzer.detect_urls(text)
            for u in urls:
                if u.get("kind") == "youtube":
                    self._last_youtube_url = u["url"]
                    break
            if text.startswith(("http://", "https://")) and " " not in text and urls:
                self._render_zen_url_card(urls[0])
                return
        except Exception:
            pass
        if self.on_text_command:
            self.show_ai_activity("Düşünüyor...")
            threading.Thread(target=lambda: self._invoke_text_command(text, None, skip_user_echo=False), daemon=True).start()
        else:
            self.write_log(f"Siz: {text}")

    def _active_chat_text_widget(self):
        """Kullanıcının o an baktığı sohbet metin alanını döndürür (Zen veya Komuta modu)."""
        if not getattr(self, "_zen_mode", True) and hasattr(self, "log_text"):
            return self.log_text
        if hasattr(self, "_zen_chat_text"):
            return self._zen_chat_text
        return getattr(self, "log_text", None)

    # ── Kapak Görselli URL Önizleme Kartı (YouTube & Web/Makale) ─────────────
    def _render_zen_url_card(self, url_info: dict):
        t = self._active_chat_text_widget()
        if t is None:
            return
        card = tk.Frame(t, bg=C_CARD, highlightbackground=C_PRI, highlightthickness=1, padx=12, pady=10)
        kind = url_info.get("kind", "web")
        url = url_info.get("url", "")
        vid = url_info.get("video_id", "")
        if kind == "youtube" and url:
            self._last_youtube_url = url

        top = tk.Frame(card, bg=C_CARD)
        top.pack(fill="x")
        thumb_lbl = tk.Label(top, text="▶" if kind == "youtube" else "🌐", fg=C_PRI, bg=C_PANEL, font=font_display(18), width=6, height=3)
        thumb_lbl.pack(side="left", padx=(0, 12))

        info_box = tk.Frame(top, bg=C_CARD)
        info_box.pack(side="left", fill="both", expand=True)
        tk.Label(info_box, text="▶ YOUTUBE VİDEO" if kind == "youtube" else "🌐 WEB / MAKALE", fg=C_PRI, bg=C_CARD, font=font_body_bold(8), anchor="w").pack(fill="x")
        tk.Label(info_box, text=url[:90], fg=C_TEXT, bg=C_CARD, font=font_body_bold(9), anchor="w", wraplength=520, justify="left").pack(fill="x", pady=(2, 6))

        act_row = tk.Frame(info_box, bg=C_CARD)
        act_row.pack(fill="x")
        actions = [
            ("Özetle", "summarize"),
            ("Ders Notu Çıkar", "study_notes"),
        ]
        if kind == "youtube":
            actions.append(("Zaman Damgalı Bölümler", "timestamps"))
        actions.extend([
            ("Bilgi Kartı / Test", "flashcards_quiz"),
            ("🎧 Sesli Dinle", "audio_briefing"),
        ])
        for lbl, act_id in actions:
            tk.Button(
                act_row, text=lbl,
                command=lambda u=url, a=act_id, lb=lbl: self._run_url_analysis_bg(u, a, lb),
                fg="#050608" if act_id == "summarize" else C_TEXT,
                bg=C_PRI if act_id == "summarize" else C_PANEL,
                activeforeground="#050608", activebackground=C_GOLD,
                font=font_body_bold(8), borderwidth=0, cursor="hand2",
                highlightthickness=1, highlightbackground=C_BORDER, padx=8, pady=4,
            ).pack(side="left", padx=(0, 5), pady=2)
        if kind == "youtube":
            tk.Button(
                act_row, text="⬇ İndir (MP4/MP3)",
                command=lambda u=url: self.show_youtube_download_card(u),
                fg="#050608", bg=C_GREEN,
                activeforeground="#050608", activebackground=C_GOLD,
                font=font_body_bold(8), borderwidth=0, cursor="hand2",
                padx=8, pady=4,
            ).pack(side="left", padx=(0, 5), pady=2)

        if kind == "youtube" and vid:
            def _fetch_thumb():
                try:
                    import ssl, urllib.request
                    req = urllib.request.Request(f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg", headers={"User-Agent": "VORION/2.5"})
                    with urllib.request.urlopen(req, context=ssl._create_unverified_context(), timeout=6) as r:
                        im = Image.open(io.BytesIO(r.read())).resize((112, 64), Image.Resampling.LANCZOS)
                        photo = ImageTk.PhotoImage(im)
                        def _set_im():
                            self._zen_img_refs.append(photo)
                            thumb_lbl.configure(image=photo, text="", width=112, height=64)
                        self.root.after(0, _set_im)
                except Exception:
                    pass
            threading.Thread(target=_fetch_thumb, daemon=True).start()

        t.configure(state="normal")
        t.insert(tk.END, "\n")
        t.window_create(tk.END, window=card)
        t.insert(tk.END, "\n\n")
        t.see(tk.END)
        t.configure(state="disabled")

    # ── Sohbet İçi YouTube İndirme Kartı (Format & Kalite Seçimi) ────────────
    def show_youtube_download_card(self, url: str):
        def _build():
            self._switch_nav("hud")
            t = self._active_chat_text_widget()
            if t is None:
                return
            card = tk.Frame(t, bg=C_CARD, highlightbackground=C_GREEN, highlightthickness=1, padx=14, pady=12)
            tk.Label(card, text="⬇ YOUTUBE İNDİRME ASİSTANI", fg=C_GREEN, bg=C_CARD, font=font_body_bold(8), anchor="w").pack(fill="x")
            tk.Label(card, text=url[:88], fg=C_TEXT, bg=C_CARD, font=font_body_bold(9), anchor="w").pack(fill="x", pady=(2, 6))
            status_lbl = tk.Label(card, text="Hangi formatta indirmek istersin?", fg=C_SUBTEXT, bg=C_CARD, font=font_body(9), anchor="w", wraplength=520, justify="left")
            status_lbl.pack(fill="x", pady=(0, 8))

            step_host = tk.Frame(card, bg=C_CARD)
            step_host.pack(fill="x")

            def _open_dl_folder(folder_path: str):
                try:
                    if os.name == "nt":
                        os.startfile(folder_path)  # type: ignore[attr-defined]
                    elif sys.platform == "darwin":
                        _sp.Popen(["open", folder_path])
                    else:
                        _sp.Popen(["xdg-open", folder_path])
                except Exception:
                    pass

            def _start_dl(fmt: str, qual: str):
                for w in step_host.winfo_children():
                    w.destroy()
                status_lbl.configure(text=f"⏳ Hazırlanıyor ({fmt.upper()} · {qual})... Sağ üst Kuyruk'tan iptal edebilirsin.", fg=C_GOLD)
                try:
                    from services import task_queue, youtube_downloader

                    def _on_prog_ui(pct: int, msg: str):
                        def _upd():
                            if status_lbl.winfo_exists():
                                status_lbl.configure(text=f"⏳ {msg} ({fmt.upper()} · {qual})", fg=C_GOLD)
                        self._safe_ui(_upd)

                    def _on_done_ui(res: dict):
                        def _fin():
                            if not card.winfo_exists():
                                return
                            for w in step_host.winfo_children():
                                w.destroy()
                            if res.get("ok"):
                                folder = str(res.get("folder") or youtube_downloader.get_downloads_dir())
                                title_done = str(res.get("title") or "Video")
                                status_lbl.configure(text=f"✅ İndirildi: {title_done}\n📁 Klasör: {folder}", fg=C_GREEN)
                                tk.Button(
                                    step_host, text="📂 İndirilen Klasörü Aç",
                                    command=lambda fd=folder: _open_dl_folder(fd),
                                    fg="#050608", bg=C_GREEN, activeforeground="#050608", activebackground=C_GOLD,
                                    font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=12, pady=5,
                                ).pack(side="left", padx=(0, 6))
                                self.write_log(f"VORION: {res.get('message', 'YouTube indirmesi tamamlandı.')}")
                            else:
                                err_txt = str(res.get("error") or "İndirme başarısız oldu.")
                                status_lbl.configure(text=f"❌ {err_txt}", fg=C_RED)
                                tk.Button(
                                    step_host, text="↻ Tekrar Dene",
                                    command=lambda f=fmt, qv=qual: _start_dl(f, qv),
                                    fg="#050608", bg=C_PRI, font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=10, pady=5,
                                ).pack(side="left", padx=(0, 6))
                                self.write_log(f"ERR: {err_txt}")
                        self._safe_ui(_fin)

                    def _job(progress_cb=None, cancel_check=None):
                        def _merged_prog(pct: int, msg: str):
                            if callable(progress_cb):
                                progress_cb(pct, msg)
                            _on_prog_ui(pct, msg)

                        res = youtube_downloader.download_youtube(
                            url, fmt=fmt, quality=qual,
                            progress_cb=_merged_prog, cancel_check=cancel_check,
                        )
                        _on_done_ui(res)
                        return res

                    task_queue.submit("youtube_download", f"YouTube {fmt.upper()} ({qual})", _job)
                    self._speak_vorion_voice(f"{fmt.upper()} formatında {qual} kalitesinde indirme başlatıldı.")
                except Exception as exc:
                    status_lbl.configure(text=f"⚠ Hata: {exc}", fg=C_RED)

            def _choose_fmt(fmt: str):
                for w in step_host.winfo_children():
                    w.destroy()
                if fmt == "mp4":
                    status_lbl.configure(text="Video kalitesini seçin:")
                    opts = [("1080p Full HD", "1080p"), ("720p HD", "720p"), ("480p", "480p"), ("En İyi Kalite", "best")]
                else:
                    status_lbl.configure(text="Ses kalitesini (MP3) seçin:")
                    opts = [("320 kbps (En Yüksek)", "320"), ("192 kbps (Standart)", "192"), ("128 kbps (Hafif)", "128")]
                for lbl, q in opts:
                    tk.Button(
                        step_host, text=lbl, command=lambda f=fmt, qv=q: _start_dl(f, qv),
                        fg="#050608" if q in ("1080p", "320") else C_TEXT,
                        bg=C_PRI if q in ("1080p", "320") else C_PANEL,
                        activeforeground="#050608", activebackground=C_GOLD,
                        font=font_body_bold(8), borderwidth=0, cursor="hand2",
                        highlightthickness=1, highlightbackground=C_BORDER, padx=10, pady=5,
                    ).pack(side="left", padx=(0, 6))

            tk.Button(
                step_host, text="🎬 MP4 (Video)", command=lambda: _choose_fmt("mp4"),
                fg="#050608", bg=C_PRI, activeforeground="#050608", activebackground=C_GOLD,
                font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=14, pady=6,
            ).pack(side="left", padx=(0, 8))
            tk.Button(
                step_host, text="🎵 MP3 (Ses)", command=lambda: _choose_fmt("mp3"),
                fg="#050608", bg=C_GREEN, activeforeground="#050608", activebackground=C_GOLD,
                font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=14, pady=6,
            ).pack(side="left", padx=(0, 8))
            tk.Button(
                step_host, text="↻ yt-dlp Güncelle", command=self._run_yt_dlp_update,
                fg=C_SUBTEXT, bg=C_PANEL, activeforeground=C_PRI, activebackground=C_HOVER,
                font=font_body_bold(8), borderwidth=0, cursor="hand2",
                highlightthickness=1, highlightbackground=C_BORDER, padx=10, pady=6,
            ).pack(side="left")

            t.configure(state="normal")
            t.insert(tk.END, "\n")
            t.window_create(tk.END, window=card)
            t.insert(tk.END, "\n\n")
            t.see(tk.END)
            t.configure(state="disabled")
            self._speak_vorion_voice("Videoyu MP4 video olarak mı yoksa MP3 ses olarak mı indirmek istersin?")
        self.root.after(0, _build)

    # ── Sohbet İçi Üretilen Görsel Önizleme Kartı ────────────────────────────
    def _render_zen_image_card(self, img_bytes: bytes, saved_path: Path, prompt: str, model_used: str = ""):
        def _build():
            if not hasattr(self, "_zen_chat_text"):
                return
            t = self._zen_chat_text
            card = tk.Frame(t, bg=C_CARD, highlightbackground=C_PRI, highlightthickness=1, padx=12, pady=10)
            tk.Label(
                card, text=f"🎨 ÜRETİLEN GÖRSEL{(' · ' + model_used) if model_used else ''}",
                fg=C_PRI, bg=C_CARD, font=font_body_bold(8), anchor="w",
            ).pack(fill="x")
            tk.Label(card, text=prompt[:100], fg=C_SUBTEXT, bg=C_CARD, font=font_body(8), anchor="w").pack(fill="x", pady=(2, 6))
            try:
                im = Image.open(io.BytesIO(img_bytes))
                im.thumbnail((420, 320), Image.Resampling.LANCZOS)
                photo = ImageTk.PhotoImage(im)
                self._zen_img_refs.append(photo)
                tk.Label(card, image=photo, bg=C_PANEL).pack(anchor="w", pady=(0, 8))
            except Exception:
                tk.Label(card, text=f"Kaydedildi: {saved_path}", fg=C_TEXT, bg=C_CARD, font=font_body(9)).pack(anchor="w", pady=(0, 6))

            btn_row = tk.Frame(card, bg=C_CARD)
            btn_row.pack(fill="x")
            def _save_as():
                dst = filedialog.asksaveasfilename(
                    title="Görseli Kaydet", defaultextension=".png",
                    initialfile=saved_path.name,
                    filetypes=[("PNG Görsel", "*.png"), ("Tüm Dosyalar", "*.*")],
                )
                if dst:
                    Path(dst).write_bytes(img_bytes)
                    self._show_toast(f"✓ Kaydedildi: {Path(dst).name}")
            def _open_folder():
                try:
                    os.startfile(str(saved_path.parent))
                except Exception:
                    pass
            tk.Button(
                btn_row, text="💾 Farklı Kaydet", command=_save_as,
                fg="#050608", bg=C_PRI, font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=10, pady=4,
            ).pack(side="left", padx=(0, 6))
            tk.Button(
                btn_row, text="📂 Klasörü Aç", command=_open_folder,
                fg=C_TEXT, bg=C_PANEL, font=font_body_bold(8), borderwidth=0, cursor="hand2",
                highlightthickness=1, highlightbackground=C_BORDER, padx=10, pady=4,
            ).pack(side="left")

            t.configure(state="normal")
            t.insert(tk.END, "\n")
            t.window_create(tk.END, window=card)
            t.insert(tk.END, "\n\n")
            t.see(tk.END)
            t.configure(state="disabled")
        self.root.after(0, _build)

    def _run_url_analysis_bg(self, url: str, action: str, label: str):
        self.write_log(f"Siz: [{label}] {url}")
        try:
            from services import task_queue, url_analyzer
            def _job(progress_cb=None):
                if progress_cb:
                    progress_cb(25, "İçerik alınıyor...")
                res = url_analyzer.analyze_url(url, action=action, search_grounding=True)
                if progress_cb:
                    progress_cb(95, "Sonuç hazırlanıyor...")
                res["_action"] = action
                return res
            task_queue.submit("analyze_url", f"{label}: {url[:36]}", _job)
        except Exception as exc:
            self.write_log(f"ERR: URL analizi başlatılamadı: {exc}")

    # ── Modern "+" İki Bölümlü Açılır Menü (Popover) ─────────────────────────
    def _open_plus_popover(self, anchor_btn: tk.Widget):
        if self._plus_popup and self._plus_popup.winfo_exists():
            self._plus_popup.destroy()
            self._plus_popup = None
            return
        pop = tk.Toplevel(self.root)
        pop.overrideredirect(True)
        pop.configure(bg=C_BORDER)
        self._plus_popup = pop

        box = tk.Frame(pop, bg=C_PANEL, padx=8, pady=8)
        box.pack(padx=1, pady=1)

        def _close():
            if pop.winfo_exists():
                pop.destroy()
            self._plus_popup = None

        def _sec(title: str):
            tk.Label(box, text=title.upper(), fg=C_MID, bg=C_PANEL, font=font_body_bold(7), anchor="w").pack(fill="x", padx=6, pady=(4, 2))

        def _item(lbl: str, fn, badge: str = ""):
            row = tk.Frame(box, bg=C_PANEL)
            row.pack(fill="x", pady=1)
            b = tk.Button(
                row, text=lbl, command=lambda: (_close(), fn()), anchor="w",
                fg=C_TEXT, bg=C_PANEL, activeforeground="#050608", activebackground=C_PRI,
                font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=10, pady=6, width=28,
            )
            b.pack(side="left", fill="x", expand=True)
            if badge:
                tk.Label(row, text=badge, fg=C_PRI, bg=C_CARD, font=font_body_bold(7), padx=6, pady=2).pack(side="right", padx=6)

        _sec("Yükle & Ekle")
        _item("📎  Sohbete Resim / PDF / Dosya Ekle", self._attach_chat_files)
        _item("🖼️  Resimler Galerisinden Seç", self._open_images_gallery_modal)
        _item("🎓  Ders Stüdyosuna Yükle (Özet/Quiz)", lambda: (self._switch_nav("study"), self._study_upload_dialog()))
        _item("☁  Drive'dan ekle", self._open_drive_info)
        _item("▶  YouTube linki analiz et / indir", lambda: self._prompt_url_dialog("youtube"))
        _item("🌐  Web / Makale linki analiz et", lambda: self._prompt_url_dialog("web"))
        _item("👁  Canlı Ekran Rehberi", self._toggle_live_screen_guide, "AÇIK" if self._live_vision_active else "")
        try:
            from services.meeting_recorder import RECORDER as _MR
            rec_badge = f"KAYIT {_MR.elapsed_seconds}s" if _MR.is_recording else ""
        except Exception:
            rec_badge = ""
        _item("🎙  Ders / Toplantı Kaydedici", self._toggle_meeting_recorder, rec_badge)
        _item("⚡  Hızlı Komut Paleti (Alt+Space)", self._open_quick_command_palette)

        tk.Frame(box, bg=C_DIVIDER, height=1).pack(fill="x", pady=6)
        _sec("Üretim & Araçlar")
        _item("🌐  Google'da Ara (Search Grounding)", self._toggle_search_grounding, "AÇIK" if self._search_grounding else "Kapalı")
        _item("🔬  Derin Araştırma (Deep Research)", self._prompt_deep_research)
        _item("🎨  Görüntü oluştur", lambda: self._prompt_media_generation("image"))
        _item("🎬  Video oluştur", lambda: self._prompt_media_generation("video"))
        _item("🎵  Müzik oluştur", lambda: self._prompt_media_generation("music"))
        _item("🎓  Ders Özeti & Bilgi Kartları", lambda: self._switch_nav("study"))
        _item("🍅  Esnek Pomodoro Başlat", lambda: self._ask_in_chat_tool("pomodoro", "Kaç dakikalık Pomodoro / odaklanma oturumu başlatmamı istersin? (örn. 15, 25, 40)"))
        _item("🗣  Dil Koçu Modu", lambda: self._select_expert_mode("language_coach"))

        pop.update_idletasks()
        pw, ph = pop.winfo_reqwidth(), pop.winfo_reqheight()
        x = anchor_btn.winfo_rootx()
        y = max(16, anchor_btn.winfo_rooty() - ph - 8)
        pop.geometry(f"{pw}x{ph}+{x}+{y}")
        pop.bind("<FocusOut>", lambda _e: _close())
        pop.bind("<Escape>", lambda _e: _close())
        pop.focus_force()

    def _toggle_search_grounding(self):
        self._search_grounding = not self._search_grounding
        save_app_config({"google_search_grounding": self._search_grounding})
        self.write_log(f"SYS: 🌐 Google'da Ara (Search Grounding) {'AÇIK' if self._search_grounding else 'Kapalı'}.")

    def _prompt_url_dialog(self, kind: str):
        q = (
            "Hangi YouTube videosunu analiz etmemi veya indirmemi istersin? Linki sohbete yapıştırabilirsin."
            if kind == "youtube"
            else "Hangi web sayfasını veya makaleyi analiz etmemi istersin? Linki sohbete yapıştırabilirsin."
        )
        self._ask_in_chat_tool(f"url_{kind}", q)

    def _prompt_deep_research(self):
        self._ask_in_chat_tool(
            "deep_research",
            "Hangi konuda kapsamlı, tablolu ve kaynakçalı Derin Araştırma raporu hazırlamamı istersin?",
        )

    def _run_deep_research_topic(self, topic: str):
        self._switch_nav("hud")
        try:
            from services import task_queue, deep_research
            max_src = int(get_app_config_value("deep_research_max_sources", 6) or 6)
            task_queue.submit(
                "deep_research",
                f"Derin Araştırma: {topic[:36]}",
                deep_research.run_deep_research,
                topic,
                None,
                max_src,
            )
            self.write_log("SYS: 🔬 Derin Araştırma arka planda başlatıldı. Bu sırada diğer sekmeleri kullanabilirsin.")
        except Exception as exc:
            self.write_log(f"ERR: Derin Araştırma başlatılamadı: {exc}")

    def _prompt_media_generation(self, kind: str):
        questions = {
            "image": "Hangi görseli oluşturmamı istersin? Aklındaki sahneyi kısaca tarif edebilirsin.",
            "video": "Nasıl bir video oluşturmamı istersin? Sahneyi sohbete yazabilirsin.",
            "music": "Nasıl bir müzik oluşturmamı istersin? Tarz ve ruh halini yazabilirsin.",
        }
        self._ask_in_chat_tool(kind, questions.get(kind, "Ne oluşturmamı istersin?"))

    def _run_media_generation(self, kind: str, prompt: str):
        self.write_log(f"SYS: ⏳ {kind.upper()} üretiliyor, lütfen bekleyin...")
        def _run():
            try:
                from services import media_generation
                res = (
                    media_generation.generate_image(prompt) if kind == "image"
                    else media_generation.generate_video(prompt) if kind == "video"
                    else media_generation.generate_music(prompt)
                )
                if res.get("ok") and res.get("data_b64"):
                    import base64
                    raw_bytes = base64.b64decode(res["data_b64"])
                    out_dir = data_path("generated")
                    out_dir.mkdir(parents=True, exist_ok=True)
                    out_file = out_dir / f"vorion_{int(time.time())}.png"
                    out_file.write_bytes(raw_bytes)
                    self._render_zen_image_card(raw_bytes, out_file, prompt, res.get("model", ""))
                    self.write_log(f"VORION: 🎨 Görsel oluşturuldu ve kaydedildi → {out_file.name}")
                    self._speak_vorion_voice("İstediğin görseli oluşturdum, sohbet ekranından inceleyip kaydedebilirsin.")
                else:
                    msg = str(res.get("message") or res.get("error") or "Gelişmiş Ayarlar'dan ilgili API anahtarını ekleyebilirsiniz.")
                    self.write_log("VORION: " + msg)
            except Exception as exc:
                self.write_log(f"ERR: {exc}")
        threading.Thread(target=_run, daemon=True).start()

    def _open_drive_info(self):
        def _run():
            try:
                from services import drive_service
                res = drive_service.list_drive_files("")
                if res.get("ok"):
                    names = ", ".join(f.get("name", "") for f in (res.get("files") or [])[:6]) or "Dosya bulunamadı."
                    self.write_log(f"VORION: ☁ Google Drive dosyaları: {names}")
                else:
                    self.write_log("SYS: ☁ " + str(res.get("message") or "Google Drive OAuth token'ı Ayarlar → Gelişmiş API & Drive bölümünden eklenebilir."))
            except Exception as exc:
                self.write_log(f"SYS: ☁ {exc}")
        threading.Thread(target=_run, daemon=True).start()

    # ── Anlatım Seviyesi Yeniden Yazıcı & Sesli Özet (V.O.R.I.O.N Orijinal Sesi)
    def _rewrite_reply(self, text: str, level: str):
        names = {"simplify_10": "🌱 Özüne İn", "technical": "🔬 Derinlemesine", "executive": "⚡ Kısaca Özet"}
        self.write_log(f"SYS: Yanıt yeniden yazılıyor ({names.get(level, level)})...")
        def _run():
            try:
                from services import expert_modes
                res = expert_modes.rewrite_explanation(text, level)
                if res.get("ok") and res.get("result"):
                    self.write_log(f"VORION: {res['result']}")
                else:
                    self.write_log(f"ERR: {res.get('error', 'Yeniden yazılamadı.')}")
            except Exception as exc:
                self.write_log(f"ERR: {exc}")
        threading.Thread(target=_run, daemon=True).start()

    def _play_audio_briefing(self, text: str, title: str = "Sesli Özet"):
        self._stop_audio_briefing()
        try:
            from services import study_briefing
            clean = study_briefing.clean_text_for_tts(text)[:1800]
        except Exception:
            clean = str(text or "")[:1800]
        if not clean.strip():
            return
        self._briefing_last_text = clean
        self._briefing_last_title = title
        if hasattr(self, "_briefing_bar"):
            self._briefing_lbl.configure(text=f"🎧 {title} · V.O.R.I.O.N Sesi ({self._briefing_rate:g}x)")
            self._briefing_rate_btn.configure(text=f"{self._briefing_rate:g}x")
            self._briefing_bar.pack(fill="x", pady=(0, 6))
        # 1. ÖNCELİK: V.O.R.I.O.N'un kendi orijinal ses motoru (Gemini Live)
        if self._speak_vorion_voice(clean, self._briefing_rate):
            est_ms = max(4500, min(60000, int(len(clean) * 65 / max(0.5, self._briefing_rate))))
            self.root.after(est_ms, lambda: self._briefing_bar.pack_forget() if hasattr(self, "_briefing_bar") else None)
            return
        # 2. YEDEK (Çevrimdışı): Türkçe sistem sesi (varsa tr-* sesi seçilir)
        def _speak():
            try:
                if sys.platform.startswith("win"):
                    rate_val = 0 if self._briefing_rate <= 1.0 else (3 if self._briefing_rate <= 1.5 else 6)
                    safe_txt = clean.replace("'", " ").replace('"', " ")
                    ps = (
                        "Add-Type -AssemblyName System.Speech; "
                        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                        "$tr = $s.GetInstalledVoices() | Where-Object { $_.VoiceInfo.Culture.Name -like 'tr*' } | Select-Object -First 1; "
                        "if ($tr) { $s.SelectVoice($tr.VoiceInfo.Name) }; "
                        f"$s.Rate = {rate_val}; $s.Speak('{safe_txt}')"
                    )
                    self._briefing_proc = _sp.Popen(["powershell", "-NoProfile", "-Command", ps], creationflags=_sp.CREATE_NO_WINDOW)
                    self._briefing_proc.wait()
                elif sys.platform == "darwin":
                    wpm = int(175 * self._briefing_rate)
                    self._briefing_proc = _sp.Popen(["say", "-r", str(wpm), clean])
                    self._briefing_proc.wait()
            except Exception:
                pass
            finally:
                self.root.after(0, lambda: self._briefing_bar.pack_forget() if hasattr(self, "_briefing_bar") else None)
        threading.Thread(target=_speak, daemon=True).start()

    def _stop_audio_briefing(self):
        if self._briefing_proc is not None:
            try:
                self._briefing_proc.terminate()
            except Exception:
                pass
            self._briefing_proc = None
        if hasattr(self, "_briefing_bar"):
            self._briefing_bar.pack_forget()

    def _cycle_briefing_rate(self):
        rates = [1.0, 1.5, 2.0]
        cur = self._briefing_rate
        nxt = rates[(rates.index(cur) + 1) % len(rates)] if cur in rates else 1.5
        self._briefing_rate = nxt
        if hasattr(self, "_briefing_rate_btn"):
            self._briefing_rate_btn.configure(text=f"{nxt:g}x")
        if getattr(self, "_briefing_last_text", ""):
            self._play_audio_briefing(self._briefing_last_text, getattr(self, "_briefing_last_title", "Sesli Özet"))

    # ── Arka Plan Görev Kuyruğu İlerleme & Toast Bildirimi ───────────────────
    def _bind_task_queue_listener(self):
        try:
            from services import task_queue
            def _on_task(snap: dict):
                self.root.after(0, lambda s=snap: self._handle_task_update_ui(s))
            task_queue.add_listener(_on_task)
        except Exception:
            pass

    def _handle_task_update_ui(self, snap: dict):
        try:
            from services import task_queue
            active = task_queue.active_count()
        except Exception:
            active = 0
        if hasattr(self, "_bg_task_lbl"):
            if active > 0:
                self._bg_task_lbl.configure(text=f"⏳ {active} görev · %{snap.get('progress', 0)}", fg=C_GOLD)
            else:
                self._bg_task_lbl.configure(text="⏳ Kuyruk", fg=C_SUBTEXT)
        st = snap.get("status")
        if st == "done":
            res = snap.get("result") or {}
            title = snap.get("title", "Görev")
            self._show_toast(f"✓ {title} hazır!")
            if snap.get("kind") == "deep_research" and isinstance(res, dict) and res.get("report_markdown"):
                self.write_log("VORION: " + res["report_markdown"])
            elif snap.get("kind") == "analyze_url" and isinstance(res, dict) and res.get("result"):
                self.write_log("VORION: " + res["result"])
                if res.get("_action") == "audio_briefing":
                    self._play_audio_briefing(res["result"], res.get("title") or "Sesli Özet")
            elif snap.get("kind") == "youtube_download" and isinstance(res, dict):
                if res.get("ok"):
                    fp = res.get("file_path") or res.get("output_dir") or ""
                    self.write_log(f"VORION: ⬇ İndirme tamamlandı → {fp}")
                    self._speak_vorion_voice("YouTube indirmesi tamamlandı.")
                else:
                    self.write_log(f"ERR: İndirme başarısız: {res.get('error', 'Bilinmeyen hata')}")
            elif snap.get("kind") == "meeting_summary" and isinstance(res, dict) and res.get("summary"):
                self.write_log("VORION: " + res["summary"])
                self._speak_vorion_voice("Ders ve toplantı özeti hazır, sohbet ekranından inceleyebilirsin.")
            elif snap.get("kind") == "yt_dlp_update" and isinstance(res, dict):
                self.write_log("SYS: " + str(res.get("message") or res.get("error") or "yt-dlp güncellendi."))
        elif st == "cancelled":
            self._show_toast(f"✕ İptal edildi: {snap.get('title', 'Görev')}")
        elif st == "error":
            self._show_toast(f"⚠ {snap.get('title', 'Görev')}: {snap.get('error', 'Hata')}")

    def _send_native_notification(self, title: str, message: str):
        """Uygulama arka planda (sistem tepsisinde) çalışırken yerel Windows bildirimi gönderir."""
        tray = getattr(self, "_tray_icon", None)
        if tray is not None:
            try:
                tray.notify(str(message or "")[:200], str(title or "V.O.R.I.O.N")[:64])
            except Exception:
                pass

    def _show_toast(self, message: str, duration_ms: int = 4500):
        # Pomodoro Odak Kalkanı aktifken zamanlayıcı dışındaki bildirim balonlarını sessizce bastır
        try:
            from services.focus_guard import FOCUS_GUARD
            if FOCUS_GUARD.is_active and not any(
                str(message or "").lstrip().startswith(p) for p in ("⏰", "🍅", "🎯", "🔇")
            ):
                return
        except Exception:
            pass
        # Pencere gizliyse veya arka plandaysa yerel Windows tepsi bildirimi gönder
        try:
            if self.root.state() in ("withdrawn", "iconic"):
                self._send_native_notification("V.O.R.I.O.N", message)
        except Exception:
            pass
        try:
            toast = tk.Toplevel(self.root)
            toast.overrideredirect(True)
            toast.attributes("-topmost", True)
            toast.configure(bg=C_PRI)
            inner = tk.Frame(toast, bg=C_CARD, padx=14, pady=10)
            inner.pack(padx=1, pady=1)
            tk.Label(inner, text=message[:110], fg=C_TEXT, bg=C_CARD, font=font_body_bold(9)).pack()
            toast.update_idletasks()
            tw, th = toast.winfo_reqwidth(), toast.winfo_reqheight()
            rx = self.root.winfo_rootx() + self.root.winfo_width() - tw - 24
            ry = self.root.winfo_rooty() + self.root.winfo_height() - th - 24
            toast.geometry(f"{tw}x{th}+{max(10, rx)}+{max(10, ry)}")
            self.root.after(duration_ms, lambda: toast.destroy() if toast.winfo_exists() else None)
        except Exception:
            pass

    # ── Otomatik Güncelleme Bannerı, Bildirim & Güncelleme Sonrası Farklılıklar ─
    def show_update_banner(self, info: dict):
        def _apply():
            if not info or not info.get("update_available"):
                return
            self._pending_update_info = dict(info)
            self._pending_update_url = info.get("download_url_windows") or info.get("url") or "https://github.com/fgud2383/Vorion/releases"
            latest = info.get("latest", "")
            self._update_banner_lbl.configure(text=f"✨ Yeni V.O.R.I.O.N v{latest} sürümü geldi! Yeni sürümü güncelleyelim mi?")
            self._update_banner.pack(fill="x", side="top", before=self._hdr_frame)
            self._send_native_notification("✨ V.O.R.I.O.N Güncellemesi", f"Yeni sürüm v{latest} çıktı! Yeni sürümü güncelleyelim mi?")
            self._prompt_auto_update_dialog(info)
        self.root.after(0, _apply)

    def _apply_window_icon(self, win: tk.Toplevel):
        """Açılır pencerelerin sol üst köşesine V.O.R.I.O.N simgesini (tüy ikonu yerine) uygular."""
        try:
            if EMBLEM_PATH.exists():
                win.iconbitmap(str(EMBLEM_PATH))
        except Exception:
            pass
        try:
            png_ico = BASE_DIR / "Icon" / "vorion.png"
            if png_ico.exists():
                ph = ImageTk.PhotoImage(Image.open(png_ico).resize((32, 32)))
                win.iconphoto(False, ph)
                win._vorion_icon_ref = ph  # type: ignore[attr-defined]
        except Exception:
            pass

    def show_post_update_whats_new(self, diff: dict):
        """Güncelleme tamamlanıp yeni sürüm açıldığında önceki sürümden farklılıkları sohbete ve pencereye yazar."""
        def _apply():
            if not diff or not diff.get("ok"):
                return
            old_v = diff.get("from_version", "önceki")
            new_v = diff.get("to_version", "")
            bullets = diff.get("bullets") or []
            lines_md = "\n".join(f"- {b}" for b in bullets) if bullets else "- Yeni özellikler, performans ve kararlılık iyileştirmeleri eklendi."
            chat_msg = (
                f"VORION: 🎉 **v{old_v} → v{new_v} Sürümüne Güncellendi!**\n\n"
                f"**Önceki sürümden farklılıklar ve yenilikler:**\n{lines_md}"
            )
            self.write_log(chat_msg)
            self._send_native_notification(f"🎉 V.O.R.I.O.N v{new_v} Hazır!", f"v{old_v} sürümünden v{new_v} sürümüne güncellendi.")

            win = tk.Toplevel(self.root)
            self._apply_window_icon(win)
            win.title(f"V.O.R.I.O.N v{new_v} — Önceki Sürümden Farklılıklar")
            win.configure(bg=C_BG)
            win.geometry("540x430")
            win.minsize(460, 360)
            win.transient(self.root)
            pad = tk.Frame(win, bg=C_BG, padx=20, pady=16)
            pad.pack(fill="both", expand=True)

            tk.Button(pad, text="✓ Harika, Başlayalım", command=win.destroy, fg="#050608", bg=C_PRI, font=font_body_bold(10), borderwidth=0, cursor="hand2", pady=8).pack(side="bottom", fill="x", pady=(10, 0))
            tk.Label(pad, text=f"🎉 v{old_v} → v{new_v} Güncellemesi Tamamlandı!", fg=C_GREEN, bg=C_BG, font=font_display(13)).pack(anchor="w")
            tk.Label(pad, text="Önceki sürümden farklılıklar ve yeni gelen özellikler:", fg=C_PRI, bg=C_BG, font=font_body_bold(9)).pack(anchor="w", pady=(6, 8))

            box = tk.Text(pad, bg=C_CARD, fg=C_TEXT, font=font_body(9), wrap="word", borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER, padx=10, pady=8)
            box.pack(fill="both", expand=True)
            box.insert("1.0", lines_md)
            box.configure(state="disabled")
        self._safe_ui(_apply)

    def _prompt_auto_update_dialog(self, info: dict, auto_start: bool = False):
        """Yeni sürüm bulunduğunda V.O.R.I.O.N simgeli pencerede sorar; İndir/Evet denildiğinde canlı ilerlemeyle indirip kurar."""
        existing = getattr(self, "_active_update_win", None)
        if existing is not None:
            try:
                if existing.winfo_exists():
                    existing.lift()
                    existing.focus_force()
                    if auto_start and callable(getattr(self, "_active_update_start_fn", None)):
                        self._active_update_start_fn()
                    return
            except Exception:
                pass
        if not auto_start and getattr(self, "_update_dialog_shown", False):
            return
        self._update_dialog_shown = True
        latest = info.get("latest", "")
        cur_v = info.get("current", "")
        notes_preview = str(info.get("notes") or "").strip()
        preview_lines = [ln.strip() for ln in notes_preview.splitlines() if ln.strip().startswith(("- ", "* "))][:10]
        preview_txt = "\n".join(ln.replace("**", "").replace("`", "") for ln in preview_lines)

        win = tk.Toplevel(self.root)
        self._apply_window_icon(win)
        self._active_update_win = win
        win.title(f"V.O.R.I.O.N v{latest} Güncellemesi")
        win.configure(bg=C_BG)
        win.geometry("560x520")
        win.minsize(500, 440)
        win.transient(self.root)

        def _on_win_destroy(evt=None):
            if evt is None or evt.widget is win:
                if getattr(self, "_active_update_win", None) is win:
                    self._active_update_win = None
                    self._active_update_start_fn = None

        win.bind("<Destroy>", _on_win_destroy)
        pad = tk.Frame(win, bg=C_BG, padx=20, pady=16)
        pad.pack(fill="both", expand=True)

        # Alt buton çubuğu ÖNCE side="bottom" ile yerleştirilir — yüksek DPI'da bile asla taşmaz!
        btns = tk.Frame(pad, bg=C_BG)
        btns.pack(side="bottom", fill="x", pady=(10, 0))

        # İlerleme çubuğu + durum etiketi (butonların hemen üstünde)
        prog_frame = tk.Frame(pad, bg=C_BG)
        prog_frame.pack(side="bottom", fill="x", pady=(8, 0))
        st_lbl = tk.Label(prog_frame, text="", fg=C_GOLD, bg=C_BG, font=font_body_bold(8), anchor="w")
        st_lbl.pack(fill="x", pady=(0, 4))
        prog_canvas = tk.Canvas(prog_frame, height=8, bg=C_PANEL, highlightthickness=1, highlightbackground=C_BORDER)
        prog_canvas.pack(fill="x")
        prog_bar = prog_canvas.create_rectangle(0, 0, 0, 8, fill=C_PRI, width=0)

        def _set_progress(pct: int, done_b: int = 0, total_b: int = 0):
            try:
                if not win.winfo_exists():
                    return
                w = max(1, prog_canvas.winfo_width() or 500)
                fill_w = int(w * max(0, min(100, pct)) / 100)
                prog_canvas.coords(prog_bar, 0, 0, fill_w, 8)
                if total_b > 0:
                    mb_done = done_b / (1024 * 1024)
                    mb_tot = total_b / (1024 * 1024)
                    st_lbl.configure(text=f"⬇ İndiriliyor: %{pct} ({mb_done:.1f} / {mb_tot:.1f} MB)", fg=C_GOLD)
                else:
                    st_lbl.configure(text=f"⬇ İndiriliyor: %{pct}", fg=C_GOLD)
            except Exception:
                pass

        # Üst başlık: Sol üstte V.O.R.I.O.N logosu + başlık
        hdr = tk.Frame(pad, bg=C_BG)
        hdr.pack(fill="x", pady=(0, 8))
        try:
            png_ico = BASE_DIR / "Icon" / "vorion.png"
            if png_ico.exists():
                logo_ph = ImageTk.PhotoImage(Image.open(png_ico).resize((30, 30)))
                logo_lbl = tk.Label(hdr, image=logo_ph, bg=C_BG)
                logo_lbl._img_ref = logo_ph  # type: ignore[attr-defined]
                logo_lbl.pack(side="left", padx=(0, 10))
        except Exception:
            pass
        tk.Label(hdr, text=f"Yeni Sürüm Geldi: v{latest}", fg=C_PRI, bg=C_BG, font=font_display(14)).pack(side="left", anchor="w")

        tk.Label(
            pad,
            text=(
                f"Şu anki sürümün v{cur_v}. Yeni sürümü şimdi güncelleyelim mi?\n"
                "Evet / İndir dersen yeni sürümü indirip kurarım, açıldığında da önceki sürümden farklılıkları anlatırım.\n"
                "🔒 SHA-256 doğrulamalı · 💾 Tüm API anahtarların ve hafızan %100 korunur."
            ),
            fg=C_TEXT, bg=C_BG, font=font_body(9), justify="left", anchor="w", wraplength=500,
        ).pack(fill="x", pady=(0, 10))

        # Sürüm notları — kaydırılabilir alan (butonları asla itmez)
        notes_wrap = tk.Frame(pad, bg=C_PANEL, highlightthickness=1, highlightbackground=C_BORDER)
        notes_wrap.pack(fill="both", expand=True)
        notes_sb = tk.Scrollbar(notes_wrap, orient="vertical")
        notes_sb.pack(side="right", fill="y")
        notes_box = tk.Text(
            notes_wrap, fg=C_SUBTEXT, bg=C_PANEL, font=font_body(8), wrap="word",
            borderwidth=0, highlightthickness=0, padx=10, pady=8, height=6,
            yscrollcommand=notes_sb.set,
        )
        notes_box.pack(side="left", fill="both", expand=True)
        notes_sb.configure(command=notes_box.yview)
        notes_box.insert("1.0", preview_txt or "Yeni özellikler, hata düzeltmeleri ve kararlılık iyileştirmeleri içerir.")
        notes_box.configure(state="disabled")

        dl_running = {"busy": False}
        dl_btn_ref: dict[str, tk.Button] = {}

        def _do_update():
            if dl_running["busy"]:
                return
            dl_running["busy"] = True
            if "btn" in dl_btn_ref and win.winfo_exists():
                dl_btn_ref["btn"].configure(text="⏳ İndiriliyor...", state="disabled")
            if win.winfo_exists():
                st_lbl.configure(text="⏳ GitHub'dan yeni sürüm paketi alınıyor...", fg=C_GOLD)

            def _bg():
                try:
                    from core import auto_updater
                    chk = auto_updater.check_for_updates()
                    dl_url = chk.get("download_url") or info.get("download_url_windows") or ""
                    sums_url = chk.get("sha256sums_url") or info.get("sha256sums_url") or ""
                    asset_name = chk.get("asset_name") or info.get("asset_name_windows") or ""
                    notes_all = chk.get("notes") or info.get("notes") or ""
                    auto_updater.record_pending_update_summary(auto_updater.APP_VERSION, latest, notes_all)
                    is_installer = dl_url.lower().endswith((".exe", ".dmg"))
                    if dl_url and sums_url and is_installer:
                        ok, msg = auto_updater.download_and_launch_installer(
                            dl_url,
                            asset_name=asset_name,
                            sha256sums_url=sums_url,
                            silent_replace=True,
                            progress_cb=lambda p, d, t: self._safe_ui(lambda pp=p, dd=d, tt=t: _set_progress(pp, dd, tt)),
                        )
                        if ok:
                            self._safe_ui(lambda: st_lbl.configure(text=f"✓ {msg} — Yeniden başlatılıyor...", fg=C_GREEN) if win.winfo_exists() else None)
                            self._safe_ui(lambda: self.root.after(450, self._hard_exit_for_update))
                        else:
                            dl_running["busy"] = False
                            def _fail_ui():
                                if win.winfo_exists():
                                    st_lbl.configure(text=f"⚠ {msg}", fg=C_RED)
                                    if "btn" in dl_btn_ref:
                                        dl_btn_ref["btn"].configure(text="↻ Tekrar İndir", state="normal")
                            self._safe_ui(_fail_ui)
                    else:
                        dl_running["busy"] = False
                        target_u = dl_url or self._pending_update_url or "https://github.com/fgud2383/Vorion/releases"
                        webbrowser.open(target_u)
                        def _browser_ui():
                            if win.winfo_exists():
                                st_lbl.configure(text="🌐 Tarayıcıda indirme başlatıldı.", fg=C_GREEN)
                                if "btn" in dl_btn_ref:
                                    dl_btn_ref["btn"].configure(text="⬇ Evet, Şimdi İndir & Kur", state="normal")
                        self._safe_ui(_browser_ui)
                except Exception as exc:
                    dl_running["busy"] = False
                    def _err_ui(err=str(exc)):
                        if win.winfo_exists():
                            st_lbl.configure(text=f"⚠ Güncelleme hatası: {err}", fg=C_RED)
                            if "btn" in dl_btn_ref:
                                dl_btn_ref["btn"].configure(text="↻ Tekrar İndir", state="normal")
                    self._safe_ui(_err_ui)
            threading.Thread(target=_bg, daemon=True).start()

        self._active_update_start_fn = _do_update
        dl_btn = tk.Button(btns, text="⬇ Evet, Şimdi İndir & Kur", command=_do_update, fg="#050608", bg=C_PRI, font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=14, pady=8)
        dl_btn.pack(side="left", padx=(0, 6))
        dl_btn_ref["btn"] = dl_btn
        tk.Button(btns, text="🌐 GitHub'da Gör", command=lambda: webbrowser.open(info.get("url") or self._pending_update_url), fg=C_TEXT, bg=C_CARD, font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=10, pady=8).pack(side="left", padx=(0, 6))
        tk.Button(btns, text="Sonra", command=win.destroy, fg=C_SUBTEXT, bg=C_PANEL, font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=10, pady=8).pack(side="right")

        if auto_start:
            win.after(180, _do_update)

    def _hard_exit_for_update(self):
        """Güncelleme kurulumu için tüm ses, tepsi ve dosya kilitlerini anında serbest bırakıp çıkar."""
        try:
            if getattr(self, "_tray_icon", None) is not None:
                self._tray_icon.stop()
                self._tray_icon = None
        except Exception:
            pass
        try:
            self.sound.set_enabled(False)
            self.sound.stop_all()
        except Exception:
            pass
        cb = getattr(self, "on_shutdown", None)
        if callable(cb):
            try:
                cb()
            except Exception:
                pass
        try:
            self.root.destroy()
        except Exception:
            pass
        os._exit(0)

    def _open_update_download(self):
        info = getattr(self, "_pending_update_info", None)
        if info:
            self._prompt_auto_update_dialog(info, auto_start=True)
        elif self._pending_update_url:
            webbrowser.open(self._pending_update_url)

    def show_morning_brief(self, brief: dict):
        def _apply():
            if not brief or not brief.get("ok") or not hasattr(self, "_zen_chat_text"):
                return
            t = self._zen_chat_text
            card = tk.Frame(t, bg=C_CARD, highlightbackground=C_PRI, highlightthickness=1, padx=14, pady=10)
            hdr = tk.Frame(card, bg=C_CARD)
            hdr.pack(fill="x")
            tk.Label(hdr, text=brief.get("title", "☀️ Günlük Özet"), fg=C_PRI, bg=C_CARD, font=font_display(11)).pack(side="left")
            tk.Button(
                hdr, text="🎧 Dinle",
                command=lambda txt=brief.get("text", ""): self._play_audio_briefing(txt, "Günlük Özet"),
                fg="#050608", bg=C_PRI, font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=10, pady=3,
            ).pack(side="right")
            for it in (brief.get("items") or [])[:5]:
                tk.Label(card, text=it, fg=C_TEXT, bg=C_CARD, font=font_body(9), anchor="w", justify="left", wraplength=700).pack(fill="x", pady=1)
            t.configure(state="normal")
            t.insert("1.0", "\n\n")
            t.window_create("1.0", window=card)
            t.configure(state="disabled")
        self.root.after(0, _apply)

    # ── Tam Ekran Ders Anlatım / Sunum Modu (Sadece Masaüstü) ────────────────
    def _toggle_study_focus_mode(self):
        self._study_focus_mode = not self._study_focus_mode
        if self._study_focus_mode:
            if hasattr(self, "_hdr_frame"):
                self._hdr_frame.pack_forget()
            if hasattr(self, "_hdr_div"):
                self._hdr_div.pack_forget()
            if hasattr(self, "_study_sidebar"):
                self._study_sidebar.grid_remove()
            if hasattr(self, "_study_focus_btn"):
                self._study_focus_btn.configure(text="✕ Sunumdan Çık (ESC)", bg=C_PRI, fg="#050608")
        else:
            if hasattr(self, "_hdr_frame"):
                self._hdr_frame.pack(fill="x", side="top", before=self._content_host)
            if hasattr(self, "_hdr_div"):
                self._hdr_div.pack(fill="x", side="top", before=self._content_host)
            if hasattr(self, "_study_sidebar"):
                self._study_sidebar.grid()
            if hasattr(self, "_study_focus_btn"):
                self._study_focus_btn.configure(text="⛶ Odak / Sunum", bg=C_PANEL, fg=C_PRI)

    # ── QR Kod Eşleştirme Üreticisi (Sadece Masaüstü) ────────────────────────
    def _open_qr_pairing_modal(self):
        gen_fn = getattr(self, "on_generate_pair_qr", None)
        if not callable(gen_fn):
            self._show_toast("Önce Uzaktan Erişimi Başlat butonuna basın.")
            return
        data = gen_fn()
        if not data or not data.get("ok"):
            self._show_toast("QR kodu üretilemedi.")
            return
        uri = data["uri"]
        exp = int(data.get("expires_at") or (time.time() + 180))
        cands = list(data.get("candidates") or [])
        cand_summary = " · ".join(
            ("🌐 İnternet Tüneli" if u.startswith("https://") else "🔒 Tailscale" if "100." in u else "📶 Wi-Fi")
            for u in cands[:3]
        ) or str(data.get("server") or "")

        win = tk.Toplevel(self.root)
        self._apply_window_icon(win)
        win.title("📱 Telefon ile QR Kod Eşleştirme (Tek Kullanımlık)")
        win.configure(bg=C_BG)
        win.geometry("430x535")
        win.transient(self.root)
        self._qr_modal_win = win

        tk.Label(win, text="📱 Tek Tıkla PC–Telefon Eşleştirme", fg=C_PRI, bg=C_BG, font=font_display(13)).pack(pady=(14, 4))
        sub_lbl = tk.Label(
            win,
            text=f"Çoklu bağlantı yedekli QR ({cand_summary}).\nTelefon otomatik olarak erişilebilen en hızlı yoldan bağlanır.",
            fg=C_SUBTEXT, bg=C_BG, font=font_body(8), justify="center", wraplength=390,
        )
        sub_lbl.pack(pady=(0, 10))

        qr_lbl = tk.Label(win, bg="#FFFFFF", padx=10, pady=10)
        qr_lbl.pack(pady=6)
        uri_box = {"uri": uri, "exp": exp, "has_https": any(u.startswith("https://") for u in cands)}

        def _render_qr_img(cur_uri: str):
            try:
                import qrcode
                qr_img = qrcode.make(cur_uri).resize((240, 240))
                photo = ImageTk.PhotoImage(qr_img)
                qr_lbl.configure(image=photo, text="", bg="#FFFFFF")
                qr_lbl._img_ref = photo  # type: ignore[attr-defined]
            except Exception as exc:
                qr_lbl.configure(text=f"QR oluşturulamadı: {exc}", bg=C_CARD, fg=C_RED)

        _render_qr_img(uri)

        tunnel_lbl = tk.Label(
            win,
            text=("✅ İnternet Tüneli (HTTPS) hazır — 4.5G/Wi-Fi her yerden bağlanır!"
                  if uri_box["has_https"]
                  else "⏳ İnternet tüneli (HTTPS) açılıyor — hazır olunca QR otomatik yenilenecek..."),
            fg=C_GREEN if uri_box["has_https"] else C_GOLD,
            bg=C_BG, font=font_body_bold(8), wraplength=390, justify="center",
        )
        tunnel_lbl.pack(pady=(4, 2))

        cd_lbl = tk.Label(win, text="Tek kullanımlık kod · Kalan süre: 03:00", fg=C_GOLD, bg=C_BG, font=font_body_bold(9))
        cd_lbl.pack(pady=(4, 6))
        self._qr_modal_cd_lbl = cd_lbl
        self._qr_modal_tunnel_lbl = tunnel_lbl
        self._qr_modal_paired = False

        def _tick_cd():
            if not win.winfo_exists() or getattr(self, "_qr_modal_paired", False):
                return
            # Eğer QR açıldığında HTTPS tüneli henüz hazır değilse, hazır olur olmaz QR'ı otomatik güncelle!
            if not uri_box["has_https"]:
                try:
                    fresh = gen_fn()
                    f_cands = list((fresh or {}).get("candidates") or [])
                    if any(u.startswith("https://") for u in f_cands):
                        uri_box["uri"] = fresh["uri"]
                        uri_box["exp"] = int(fresh.get("expires_at") or (time.time() + 180))
                        uri_box["has_https"] = True
                        _render_qr_img(uri_box["uri"])
                        f_sum = " · ".join(
                            ("🌐 İnternet Tüneli" if u.startswith("https://") else "🔒 Tailscale" if "100." in u else "📶 Wi-Fi")
                            for u in f_cands[:3]
                        )
                        sub_lbl.configure(text=f"Çoklu bağlantı yedekli QR ({f_sum}).\nTelefon otomatik olarak erişilebilen en hızlı yoldan bağlanır.")
                        tunnel_lbl.configure(text="✅ İnternet Tüneli (HTTPS) hazır — şimdi okutabilirsin!", fg=C_GREEN)
                except Exception:
                    pass
            rem = max(0, int(uri_box["exp"] - time.time()))
            if rem > 0:
                cd_lbl.configure(text=f"Tek kullanımlık kod · Kalan süre: {rem // 60:02d}:{rem % 60:02d}", fg=C_GOLD if rem > 15 else C_RED)
                win.after(1000, _tick_cd)
            else:
                cd_lbl.configure(text="✕ Süresi doldu — güvenlik için geçersiz kılındı.", fg=C_RED)
                qr_lbl.configure(image="", text="QR KODUN SÜRESİ DOLDU\nYeni kod üretmek için kapatıp tekrar açın.", bg=C_CARD, fg=C_RED, font=font_body_bold(9))
        _tick_cd()

        def _copy_uri():
            self.root.clipboard_clear()
            self.root.clipboard_append(uri_box["uri"])
            self._show_toast("✓ Eşleştirme bağlantısı panoya kopyalandı.")

        tk.Button(
            win, text="📋 Eşleştirme Bağlantısını Kopyala", command=_copy_uri,
            fg="#050608", bg=C_PRI, font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=14, pady=7,
        ).pack(pady=(4, 8))

    def notify_qr_paired(self):
        """Telefon QR kodu okutup bağlandığında PC'de bildirim gösterir ve QR penceresini otomatik kapatır."""
        def _do():
            self._qr_modal_paired = True
            self._show_toast("✅ Telefon bağlandı!")
            win = getattr(self, "_qr_modal_win", None)
            if win is not None and win.winfo_exists():
                try:
                    t_lbl = getattr(self, "_qr_modal_tunnel_lbl", None)
                    c_lbl = getattr(self, "_qr_modal_cd_lbl", None)
                    if t_lbl and t_lbl.winfo_exists():
                        t_lbl.configure(text="✅ Telefon bağlandı! Pencere kapatılıyor...", fg=C_GREEN)
                    if c_lbl and c_lbl.winfo_exists():
                        c_lbl.configure(text="📱 Eşleştirme tamamlandı", fg=C_GREEN)
                    win.after(1300, lambda: win.destroy() if win.winfo_exists() else None)
                except Exception:
                    pass
        self._safe_ui(_do)

    # ── Çok Adımlı PC Ajanı (Makro Planlayıcı — Sadece Masaüstü) ─────────────
    def _open_pc_agent_dialog(self):
        win = tk.Toplevel(self.root)
        win.title("🤖 Çok Adımlı PC Ajanı (Makro Planlayıcı)")
        win.configure(bg=C_BG)
        win.geometry("640x500")
        win.transient(self.root)

        tk.Label(win, text="🤖 Çok Adımlı PC Ajanı", fg=C_PRI, bg=C_BG, font=font_display(14)).pack(anchor="w", padx=18, pady=(14, 2))
        tk.Label(win, text="Görevi yazın; V.O.R.I.O.N adımları planlar ve yalnızca onayladıklarınızı güvenle yürütür.", fg=C_SUBTEXT, bg=C_BG, font=font_body(8)).pack(anchor="w", padx=18, pady=(0, 10))

        top = tk.Frame(win, bg=C_BG)
        top.pack(fill="x", padx=18)
        goal_var = tk.StringVar(value="İndirilenlerdeki PDF'leri 'Dersler' klasörüne taşı ve en yenisini özetle")
        tk.Entry(top, textvariable=goal_var, fg=C_TEXT, bg=C_CARD, insertbackground=C_PRI, font=font_body(10), borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER).pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 8))

        steps_frame = tk.Frame(win, bg=C_PANEL, padx=10, pady=10)
        steps_frame.pack(fill="both", expand=True, padx=18, pady=10)
        out_txt = tk.Text(win, height=7, fg=C_TEXT, bg=C_CARD, font=font_body(9), borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER)
        out_txt.pack(fill="x", padx=18, pady=(0, 10))

        step_vars: list[tuple[tk.BooleanVar, dict]] = []

        def _do_plan():
            for w in steps_frame.winfo_children():
                w.destroy()
            step_vars.clear()
            tk.Label(steps_frame, text="Plan hazırlanıyor...", fg=C_GOLD, bg=C_PANEL, font=font_body(9)).pack(anchor="w")
            def _bg():
                from services import pc_agent
                res = pc_agent.plan(goal_var.get())
                def _show():
                    for w in steps_frame.winfo_children():
                        w.destroy()
                    for st in res.get("steps") or []:
                        v = tk.BooleanVar(value=True)
                        step_vars.append((v, st))
                        tk.Checkbutton(
                            steps_frame,
                            text=f"Adım {st['id']} [{st['action']}]: {st['description']}",
                            variable=v, fg=C_TEXT, bg=C_PANEL, selectcolor=C_CARD,
                            activebackground=C_PANEL, activeforeground=C_PRI, font=font_body(9), anchor="w",
                        ).pack(fill="x", pady=2)
                win.after(0, _show)
            threading.Thread(target=_bg, daemon=True).start()

        def _do_run():
            selected = [st for v, st in step_vars if v.get()]
            if not selected:
                return
            out_txt.delete("1.0", tk.END)
            def _bg():
                from services import pc_agent
                for st in selected:
                    r = pc_agent.execute_step(st)
                    line = f"{'✓' if r.get('ok') else '✕'} Adım {st['id']}: {r.get('output', '')}\n"
                    win.after(0, lambda ln=line: (out_txt.insert(tk.END, ln), out_txt.see(tk.END)))
            threading.Thread(target=_bg, daemon=True).start()

        tk.Button(top, text="Planla", command=_do_plan, fg="#050608", bg=C_PRI, font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=14, pady=6).pack(side="right")
        tk.Button(win, text="▶ Seçili Adımları Onayla ve Çalıştır", command=_do_run, fg="#050608", bg=C_GREEN, font=font_body_bold(9), borderwidth=0, cursor="hand2", pady=8).pack(fill="x", padx=18, pady=(0, 14))

    # ── Canlı Ekran Rehberi (Soru Odaklı — Rastgele Konuşmaz!) ───────────────
    def _toggle_live_screen_guide(self):
        self._live_vision_active = False
        self._live_vision_busy = False
        self._ask_in_chat_tool(
            "live_vision",
            "👁 Canlı Ekran Rehberi hazır. Ekranda bana sormak istediğin şey ne?",
        )

    def _live_vision_loop(self):
        if not self._live_vision_active:
            return
        if self._live_vision_busy:
            self.root.after(2500, self._live_vision_loop)
            return
        self._live_vision_busy = True
        def _step():
            try:
                from services import live_vision
                jpg = live_vision.capture_screen_jpeg(max_width=800, quality=58)
                res = live_vision.analyze_frame(jpg, question=self._live_vision_question)
                if self._live_vision_active and res.get("ok") and res.get("guidance"):
                    g = str(res["guidance"]).strip()
                    self.write_log(f"VORION: 👁 [Canlı Rehber] {g}")
                    self._speak_vorion_voice(g)
            except Exception:
                pass
            finally:
                self._live_vision_busy = False
                if self._live_vision_active:
                    self.root.after(8000, self._live_vision_loop)
        threading.Thread(target=_step, daemon=True).start()

    # ── Gelişmiş Ayarlar · API Rehberi · Tailscale Rehberi · Üniversite Programı ─
    def _connect_tailscale_now(self):
        self._show_toast("🌐 Tailscale bağlantısı kontrol ediliyor...")
        def _bg():
            try:
                from remote_server import connect_tailscale_pc
                res = connect_tailscale_pc(8765)
                msg = str(res.get("message") or "")
                if not res.get("installed"):
                    webbrowser.open("https://tailscale.com/download")
                def _apply():
                    self._show_toast(("✓ " if res.get("ok") else "ℹ ") + msg)
                    if res.get("url"):
                        self._tailscale_url_val = res["url"]
                        if hasattr(self, "_tailscale_info_lbl"):
                            self._tailscale_info_lbl.configure(
                                text=f"● Tailscale Aktif: {res['url']} (Telefon ve PC aynı Tailscale hesabındayken doğrudan bağlanır.)",
                                fg=C_GREEN,
                            )
                self._safe_ui(_apply)
            except Exception as exc:
                self._safe_ui(lambda: self._show_toast(f"Tailscale hatası: {exc}"))
        threading.Thread(target=_bg, daemon=True).start()

    def _allow_firewall_port_8765(self):
        def _bg():
            try:
                from remote_server import ensure_windows_firewall_rule
                ok, msg = ensure_windows_firewall_rule(8765, interactive=True)
                self._safe_ui(lambda: self._show_toast(("🛡 " if ok else "⚠ ") + msg))
            except Exception as exc:
                self._safe_ui(lambda: self._show_toast(f"Güvenlik duvarı hatası: {exc}"))
        threading.Thread(target=_bg, daemon=True).start()

    def _open_tailscale_guide_modal(self):
        win = tk.Toplevel(self.root)
        self._apply_window_icon(win)
        win.title("🌐 Tailscale & Her Yerden PC Kontrolü Kurulum Rehberi")
        win.configure(bg=C_BG)
        win.geometry("560x540")
        win.transient(self.root)
        pad = tk.Frame(win, bg=C_BG, padx=18, pady=14)
        pad.pack(fill="both", expand=True)

        tk.Label(pad, text="🌐 Tailscale Nasıl Kurulur & Bağlanır? (3 Dakika · Ücretsiz)", fg=C_PRI, bg=C_BG, font=font_display(12), anchor="w").pack(fill="x")
        tk.Label(
            pad,
            text="Tailscale telefonun ile bilgisayarını internet üzerinden şifreli tek bir özel ağda (100.x.y.z) birleştirir.",
            fg=C_SUBTEXT, bg=C_BG, font=font_body(8), anchor="w", wraplength=510, justify="left",
        ).pack(fill="x", pady=(2, 10))

        steps_txt = (
            "1. BİLGİSAYARA KUR:\n"
            "   • Aşağıdaki butondan tailscale.com/download sayfasından Windows/macOS sürümünü indir ve kur.\n"
            "   • Google / Microsoft / GitHub hesabınla giriş yap. Sağ altta Tailscale ikonu 'Connected' olur.\n"
            "   • V.O.R.I.O.N'da '⚡ Tailscale Bağla' butonuna bas — 100.x.y.z adresin otomatik algılanır.\n\n"
            "2. TELEFONA KUR:\n"
            "   • Google Play veya App Store'dan 'Tailscale' uygulamasını indir.\n"
            "   • BİLGİSAYARDAKİ AYNI HESAP ile giriş yap ve üstteki anahtarı AÇIK konuma getir.\n\n"
            "3. İNTERNETTEN EKRAN KONTROLÜ, KAPATMA & AÇMA (WOL):\n"
            "   • PC açık ve internete bağlıyken: V.O.R.I.O.N otomatik Cloudflare HTTPS Tüneli + Tailscale açar.\n"
            "   • Telefondan QR okut ya da kullanıcı adı/şifre ile gir — ekranı canlı kontrol edip PC'yi kapatabilirsin.\n"
            "   • PC kapalıyken açmak (Wake-on-LAN) için: BIOS'ta 'Wake on LAN' ayarını aç, telefon Ayarlar'da\n"
            "     PC MAC adresinin kayıtlı olduğundan emin ol (QR eşleştirme bunu otomatik kaydeder).\n"
            "   • Farklı şehirden WOL için ev ağında açık bir cihazda (ör. Raspberry Pi / modem) Tailscale Subnet Router\n"
            "     veya V.O.R.I.O.N WOL Relay (/api/wol_relay) kullanabilirsin."
        )
        box = tk.Text(
            pad, fg=C_TEXT, bg=C_CARD, font=font_body(9), wrap="word",
            borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER, padx=10, pady=10,
        )
        box.insert("1.0", steps_txt)
        box.configure(state="disabled")
        box.pack(fill="both", expand=True, pady=(0, 10))

        btn_row = tk.Frame(pad, bg=C_BG)
        btn_row.pack(fill="x")
        tk.Button(
            btn_row, text="⬇ Tailscale İndir (tailscale.com)", command=lambda: webbrowser.open("https://tailscale.com/download"),
            fg="#050608", bg=C_PRI, font=font_body_bold(9), borderwidth=0, cursor="hand2", pady=7,
        ).pack(side="left", fill="x", expand=True, padx=(0, 6))
        tk.Button(
            btn_row, text="⚡ Şimdi Tailscale Bağla", command=self._connect_tailscale_now,
            fg="#050608", bg=C_GREEN, font=font_body_bold(9), borderwidth=0, cursor="hand2", pady=7,
        ).pack(side="left", fill="x", expand=True, padx=(0, 6))
        tk.Button(
            btn_row, text="Kapat", command=win.destroy,
            fg=C_TEXT, bg=C_PANEL, font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=14, pady=7,
        ).pack(side="right")

    def _open_all_apis_guide_modal(self):
        """Gelişmiş Ayarlar'daki tüm API anahtarlarının (Görüntü, Video, Müzik, Google Drive+Takvim, Ollama) adım adım alma rehberi."""
        win = tk.Toplevel(self.root)
        self._apply_window_icon(win)
        win.title("📖 Tüm API Anahtarları Nasıl ve Nereden Alınır?")
        win.configure(bg=C_BG)
        win.geometry("620x590")
        win.transient(self.root)
        pad = tk.Frame(win, bg=C_BG, padx=18, pady=14)
        pad.pack(fill="both", expand=True)

        tk.Label(pad, text="📖 API Anahtarları & Google OAuth + Ollama Kurulum Rehberi", fg=C_PRI, bg=C_BG, font=font_display(12), anchor="w").pack(fill="x")
        tk.Label(
            pad, text="Not: Ana sohbet için yalnızca ÜCRETSİZ Gemini API anahtarı yeterlidir; aşağıdakiler opsiyoneldir.",
            fg=C_SUBTEXT, bg=C_BG, font=font_body(8), anchor="w",
        ).pack(fill="x", pady=(2, 8))

        guide_text = (
            "1) GÖRÜNTÜ API ANAHTARI (Boş bırakabilirsin!)\n"
            "   • Boş bırakırsan V.O.R.I.O.N ücretsiz Gemini API anahtarını otomatik kullanır.\n"
            "   • Ayrı anahtar istersen: aistudio.google.com/apikey -> 'Create API Key'.\n\n"
            "2) VİDEO API ANAHTARI (Veo / Runway / Luma)\n"
            "   • Google Veo: aistudio.google.com/apikey (Gemini API anahtarı ile uyumlu).\n"
            "   • Runway: app.runwayml.com -> Settings -> API Keys -> New Secret Key.\n"
            "   • Luma Dream Machine: lumalabs.ai/dream-machine/api -> API Key oluştur.\n\n"
            "3) MÜZİK API ANAHTARI (Suno / Udio)\n"
            "   • suno.com veya udio.com hesabına giriş yap; kullandığın resmi/üçüncü parti Suno/Udio API\n"
            "     paneli (örn. api.sunoapi.org / aimlapi.com) üzerinden API Token oluşturup yapıştır.\n\n"
            "4) GOOGLE DRIVE & GOOGLE TAKVİM OAUTH CLIENT ID + CLIENT SECRET (Ücretsiz)\n"
            "   • Adım 1: console.cloud.google.com adresine gir ve üstten 'New Project' (örn. VORION) oluştur.\n"
            "   • Adım 2: Sol menü -> APIs & Services -> Library -> 'Google Drive API' ve 'Google Calendar API'\n"
            "     servislerini aratıp ikisini de ENABLE (Etkinleştir) yap.\n"
            "   • Adım 3: APIs & Services -> OAuth consent screen -> External seç -> Uygulama adı 'VORION' yaz\n"
            "     -> Test users kısmına KENDİ Gmail adresini ekle ve kaydet.\n"
            "   • Adım 4: Credentials -> + Create Credentials -> OAuth client ID -> Application type: 'Desktop app'\n"
            "     -> Oluşan 'Client ID' ve 'Client Secret' değerlerini kopyalayıp V.O.R.I.O.N'a yapıştır.\n"
            "   • Adım 5: '🔗 Google ile Bağlan' butonuna bas — hem Google Drive hem Google Takvim paralel çalışır!\n\n"
            "5) YEREL OLLAMA (İnternetsiz Tamamen Ücretsiz Yapay Zeka)\n"
            "   • ollama.com/download adresinden Windows sürümünü indirip kur.\n"
            "   • Komut İstemi (CMD) açıp şunu yaz:  ollama pull qwen2.5  (veya  ollama pull llama3.2)\n"
            "   • Sunucu Adresi varsayılan olarak http://127.0.0.1:11434 kalır, Model Adı kutusuna 'qwen2.5' yaz."
        )
        txt = tk.Text(
            pad, fg=C_TEXT, bg=C_CARD, font=font_body(9), wrap="word",
            borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER, padx=10, pady=10,
        )
        txt.insert("1.0", guide_text)
        txt.configure(state="disabled")
        txt.pack(fill="both", expand=True, pady=(0, 10))

        links = tk.Frame(pad, bg=C_BG)
        links.pack(fill="x", pady=(0, 6))
        for label, url in (
            ("🔑 AI Studio", "https://aistudio.google.com/apikey"),
            ("☁ Google Cloud", "https://console.cloud.google.com/apis/credentials"),
            ("🎬 Runway", "https://app.runwayml.com"),
            ("🦙 Ollama İndir", "https://ollama.com/download"),
        ):
            tk.Button(
                links, text=label, command=lambda u=url: webbrowser.open(u),
                fg=C_PRI, bg=C_PANEL, activeforeground="#050608", activebackground=C_PRI,
                font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=8, pady=5,
            ).pack(side="left", fill="x", expand=True, padx=2)
        tk.Button(
            pad, text="Kapat", command=win.destroy,
            fg="#050608", bg=C_PRI, font=font_body_bold(9), borderwidth=0, cursor="hand2", pady=7,
        ).pack(fill="x")

    def _open_university_schedule_modal(self):
        """Üniversite profili, haftalık ders programı (derslik dahil), sınav haftaları & Google Takvim paralel yöneticisi."""
        from services import calendar_service as cal

        win = tk.Toplevel(self.root)
        self._apply_window_icon(win)
        win.title("🎓 Üniversite Ders Programı, Sınav Haftaları & Google Takvim")
        win.configure(bg=C_BG)
        win.geometry("600x640")
        win.transient(self.root)
        pad = tk.Frame(win, bg=C_BG, padx=16, pady=12)
        pad.pack(fill="both", expand=True)

        st = cal.load_schedule()
        prof = st["profile"]

        tk.Label(pad, text="🎓 Üniversite Profili & Ders / Sınav Programı", fg=C_PRI, bg=C_BG, font=font_display(13), anchor="w").pack(fill="x")
        g_ok = cal.is_google_calendar_connected()
        tk.Label(
            pad,
            text=("● Google Takvim paralel senkronizasyonu AKTİF — eklenen dersler ve sınavlar otomatik işlenir."
                  if g_ok else "○ Google Takvim henüz bağlı değil (Gelişmiş Ayarlar'dan bağlayabilirsin — yerel kayıt çalışır)."),
            fg=C_GREEN if g_ok else C_GOLD, bg=C_BG, font=font_body(8), anchor="w",
        ).pack(fill="x", pady=(2, 8))

        # 1) Üniversite Profili
        pf = tk.Frame(pad, bg=C_CARD, padx=10, pady=8, highlightbackground=C_BORDER, highlightthickness=1)
        pf.pack(fill="x", pady=(0, 8))
        p_row = tk.Frame(pf, bg=C_CARD)
        p_row.pack(fill="x")
        uni_v = tk.StringVar(value=prof.get("university", ""))
        dep_v = tk.StringVar(value=prof.get("department", ""))
        grd_v = tk.StringVar(value=prof.get("grade", ""))
        for lbl, var, w in (("Üniversite", uni_v, 22), ("Bölüm", dep_v, 20), ("Sınıf", grd_v, 8)):
            col = tk.Frame(p_row, bg=C_CARD)
            col.pack(side="left", fill="x", expand=True, padx=3)
            tk.Label(col, text=lbl, fg=C_SUBTEXT, bg=C_CARD, font=font_body_bold(7), anchor="w").pack(fill="x")
            tk.Entry(col, textvariable=var, width=w, fg=C_TEXT, bg=C_PANEL, insertbackground=C_PRI, font=font_body(9), borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER).pack(fill="x", ipady=3)

        def _save_prof():
            r = cal.set_university_profile(uni_v.get(), dep_v.get(), grd_v.get())
            self._show_toast("✓ " + r["message"][:70])
            self._render_schedule_body()

        tk.Button(pf, text="💾 Üniversite Bilgisini Kaydet", command=_save_prof, fg="#050608", bg=C_PRI, font=font_body_bold(8), borderwidth=0, cursor="hand2", pady=4).pack(fill="x", pady=(6, 0))

        # 2) Haftalık Ders Ekle (Gün, Saat, Ders Adı, Sınıf/Derslik)
        cf = tk.Frame(pad, bg=C_CARD, padx=10, pady=8, highlightbackground=C_BORDER, highlightthickness=1)
        cf.pack(fill="x", pady=(0, 8))
        tk.Label(cf, text="📚 Haftalık Ders Ekle (Google Takvim'e Her Hafta Tekrarlı Eklenir)", fg=C_PRI, bg=C_CARD, font=font_body_bold(8), anchor="w").pack(fill="x", pady=(0, 4))
        c_row = tk.Frame(cf, bg=C_CARD)
        c_row.pack(fill="x")
        c_name_v = tk.StringVar()
        c_day_v = tk.StringVar(value="Pazartesi")
        c_time_v = tk.StringVar(value="10:00")
        c_room_v = tk.StringVar()
        for lbl, var, w in (("Ders (ör. Mukavemet)", c_name_v, 16), ("Saat", c_time_v, 7), ("Derslik/Sınıf (ör. M-204)", c_room_v, 13)):
            col = tk.Frame(c_row, bg=C_CARD)
            col.pack(side="left", fill="x", expand=True, padx=2)
            tk.Label(col, text=lbl, fg=C_SUBTEXT, bg=C_CARD, font=font_body_bold(7), anchor="w").pack(fill="x")
            tk.Entry(col, textvariable=var, width=w, fg=C_TEXT, bg=C_PANEL, insertbackground=C_PRI, font=font_body(9), borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER).pack(fill="x", ipady=3)
        day_col = tk.Frame(c_row, bg=C_CARD)
        day_col.pack(side="left", padx=2)
        tk.Label(day_col, text="Gün", fg=C_SUBTEXT, bg=C_CARD, font=font_body_bold(7), anchor="w").pack(fill="x")
        dm = tk.OptionMenu(day_col, c_day_v, *TR_DAYS)
        dm.config(fg=C_TEXT, bg=C_PANEL, font=font_body(8), borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER)
        dm.pack(fill="x")

        # 3) Sınav Haftası Ekle
        ef = tk.Frame(pad, bg=C_CARD, padx=10, pady=8, highlightbackground=C_BORDER, highlightthickness=1)
        ef.pack(fill="x", pady=(0, 8))
        tk.Label(ef, text="🚨 Sınav Haftası / Sınav Tarihi Ekle (Günlük Özette Geri Sayım)", fg=C_PRI, bg=C_CARD, font=font_body_bold(8), anchor="w").pack(fill="x", pady=(0, 4))
        e_row = tk.Frame(ef, bg=C_CARD)
        e_row.pack(fill="x")
        e_name_v = tk.StringVar(value="Vize Haftası")
        e_start_v = tk.StringVar(value=time.strftime("%Y-%m-%d"))
        e_end_v = tk.StringVar(value="")
        for lbl, var, w in (("Sınav Adı", e_name_v, 18), ("Başlangıç (YYYY-AA-GG)", e_start_v, 13), ("Bitiş (opsiyonel)", e_end_v, 13)):
            col = tk.Frame(e_row, bg=C_CARD)
            col.pack(side="left", fill="x", expand=True, padx=2)
            tk.Label(col, text=lbl, fg=C_SUBTEXT, bg=C_CARD, font=font_body_bold(7), anchor="w").pack(fill="x")
            tk.Entry(col, textvariable=var, width=w, fg=C_TEXT, bg=C_PANEL, insertbackground=C_PRI, font=font_body(9), borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER).pack(fill="x", ipady=3)

        # 4) Kayıtlı Dersler & Sınav Haftaları Listesi
        list_box = tk.Listbox(pad, fg=C_TEXT, bg=C_PANEL, font=font_body(9), borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER, height=8)
        list_box.pack(fill="both", expand=True, pady=(0, 8))

        def _refresh_list():
            list_box.delete(0, tk.END)
            cur = cal.load_schedule()
            for c in cur["courses"]:
                rm = f" · Sınıf: {c['room']}" if c.get("room") else ""
                list_box.insert(tk.END, f"📚 {c['day']} {c['start_time']}–{c['end_time']} · {c['name']}{rm}")
            for ex in cur["exam_weeks"]:
                list_box.insert(tk.END, f"🎓 {ex['name']} ({ex['start_date']} .. {ex['end_date']})")
            self._render_schedule_body()

        def _add_course():
            if not c_name_v.get().strip():
                return
            r = cal.add_weekly_course(c_name_v.get().strip(), c_day_v.get(), c_time_v.get().strip() or "10:00", "", c_room_v.get().strip())
            c_name_v.set("")
            c_room_v.set("")
            self._show_toast(("✓ " if r.get("ok") else "⚠ ") + str(r.get("message", ""))[:80])
            _refresh_list()

        def _add_exam():
            r = cal.add_exam_week(e_name_v.get().strip(), e_start_v.get().strip(), e_end_v.get().strip())
            self._show_toast(("✓ " if r.get("ok") else "⚠ ") + str(r.get("message", ""))[:80])
            _refresh_list()

        tk.Button(cf, text="+ Dersi Programa & Google Takvim'e Ekle", command=_add_course, fg="#050608", bg=C_GREEN, font=font_body_bold(8), borderwidth=0, cursor="hand2", pady=4).pack(fill="x", pady=(6, 0))
        tk.Button(ef, text="+ Sınav Haftasını Kaydet", command=_add_exam, fg="#050608", bg=C_GOLD, font=font_body_bold(8), borderwidth=0, cursor="hand2", pady=4).pack(fill="x", pady=(6, 0))
        _refresh_list()

    def _open_advanced_settings_dialog(self):
        win = tk.Toplevel(self.root)
        self._apply_window_icon(win)
        win.title("⚙ Gelişmiş Ayarlar — API Anahtarları, Google Drive + Takvim & Ollama")
        win.configure(bg=C_BG)
        win.geometry("680x735")
        win.minsize(620, 620)
        win.transient(self.root)

        outer = tk.Frame(win, bg=C_BG)
        outer.pack(fill="both", expand=True)

        # Üst başlık + tam rehber butonu
        top_hdr = tk.Frame(outer, bg=C_BG, padx=18, pady=12)
        top_hdr.pack(fill="x")
        tk.Label(
            top_hdr, text="⚙ Gelişmiş API, Google Drive + Takvim & Ollama",
            fg=C_PRI, bg=C_BG, font=font_display(13), anchor="w",
        ).pack(side="left")
        tk.Button(
            top_hdr, text="📖 Detaylı Tam Rehber",
            command=self._open_all_apis_guide_modal,
            fg=C_PRI, bg=C_PANEL, activeforeground="#050608", activebackground=C_PRI,
            font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=12, pady=5,
            highlightthickness=1, highlightbackground=C_PRI,
        ).pack(side="right")

        # Kaydırılabilir içerik alanı
        cv_wrap = tk.Frame(outer, bg=C_BG)
        cv_wrap.pack(fill="both", expand=True, padx=(16, 4))
        cv = tk.Canvas(cv_wrap, bg=C_BG, highlightthickness=0, bd=0)
        sb = tk.Scrollbar(cv_wrap, orient="vertical", command=cv.yview)
        cv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        cv.pack(side="left", fill="both", expand=True)

        pad = tk.Frame(cv, bg=C_BG, padx=4, pady=4)
        cv_win = cv.create_window((0, 0), window=pad, anchor="nw")
        pad.bind("<Configure>", lambda _e: cv.configure(scrollregion=cv.bbox("all")))
        cv.bind("<Configure>", lambda e: cv.itemconfigure(cv_win, width=e.width))

        def _on_wheel(ev):
            try:
                if cv.winfo_exists():
                    cv.yview_scroll(int(-1 * (ev.delta / 120)), "units")
            except Exception:
                pass
        cv.bind("<Enter>", lambda _e: cv.bind_all("<MouseWheel>", _on_wheel))
        cv.bind("<Leave>", lambda _e: cv.unbind_all("<MouseWheel>"))

        cfg = load_app_config()
        entries: dict[str, tk.Entry] = {}

        def _add_api_card(
            title_txt: str,
            how_to_txt: str,
            links: list[tuple[str, str]],
            field_specs: list[tuple[str, str, bool]],
            extra_builder=None,
        ):
            card = tk.Frame(pad, bg=C_CARD, padx=14, pady=11, highlightthickness=1, highlightbackground=C_BORDER)
            card.pack(fill="x", pady=(0, 10))
            hdr_r = tk.Frame(card, bg=C_CARD)
            hdr_r.pack(fill="x")
            tk.Label(hdr_r, text=title_txt, fg=C_PRI, bg=C_CARD, font=font_body_bold(9), anchor="w").pack(side="left")
            for btn_lbl, url in reversed(links):
                tk.Button(
                    hdr_r, text=btn_lbl, command=lambda u=url: webbrowser.open(u),
                    fg=C_PRI, bg=C_PANEL, activeforeground="#050608", activebackground=C_PRI,
                    font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=8, pady=3,
                    highlightthickness=1, highlightbackground=C_BORDER,
                ).pack(side="right", padx=(5, 0))
            tk.Label(
                card, text=how_to_txt, fg=C_SUBTEXT, bg=C_CARD,
                font=font_body(8), anchor="w", justify="left", wraplength=595,
            ).pack(fill="x", pady=(4, 6))
            for flbl, fkey, fsec in field_specs:
                tk.Label(card, text=flbl, fg=C_TEXT, bg=C_CARD, font=font_body_bold(8), anchor="w").pack(fill="x", pady=(3, 2))
                ent = tk.Entry(
                    card, show="•" if fsec else "", fg=C_TEXT, bg=C_PANEL, insertbackground=C_PRI,
                    font=font_body(9), borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER,
                )
                ent.pack(fill="x", ipady=5, pady=(0, 4))
                default_val = "http://127.0.0.1:11434" if fkey == "ollama_base_url" else ""
                if cfg.get(fkey) or default_val:
                    ent.insert(0, str(cfg.get(fkey) or default_val))
                entries[fkey] = ent
            if callable(extra_builder):
                extra_builder(card)

        # 1) Görüntü API
        _add_api_card(
            "🖼 1. Görüntü Üretme API Anahtarı (İsteğe Bağlı)",
            "Nasıl alınır? Boş bırakırsan V.O.R.I.O.N ana Gemini API anahtarınla ücretsiz görsel üretir. "
            "Ayrı bir Imagen / Gemini anahtarı kullanmak istersen sağdaki linkten Google AI Studio'yu açıp 'Create API key' ile ücretsiz alabilirsin.",
            [("🔗 Google AI Studio ↗", "https://aistudio.google.com/apikey")],
            [("Görüntü API Anahtarı (boşsa ücretsiz Gemini kullanılır)", "image_api_key", True)],
        )

        # 2) Video API
        _add_api_card(
            "🎬 2. Video Üretme API Anahtarı (Veo / Runway / Luma)",
            "Nasıl alınır? Google Veo için AI Studio'dan Gemini API anahtarı alabilir; Runway için dev.runwayml.com → API Keys → Create Key; "
            "Luma Dream Machine için lumalabs.ai/dream-machine/api sayfasından API anahtarı oluşturup buraya yapıştırabilirsin.",
            [
                ("🔗 Veo (AI Studio) ↗", "https://aistudio.google.com/apikey"),
                ("🔗 Runway API ↗", "https://dev.runwayml.com/"),
                ("🔗 Luma API ↗", "https://lumalabs.ai/dream-machine/api"),
            ],
            [("Video API Anahtarı", "video_api_key", True)],
        )

        # 3) Müzik API
        _add_api_card(
            "🎵 3. Müzik Üretme API Anahtarı (Suno / Udio)",
            "Nasıl alınır? Suno veya Udio destekli API sağlayıcına (ör. AIMLAPI veya Suno API paneli) giriş yapıp Dashboard → API Keys menüsünden anahtar oluştur ve aşağıya yapıştır.",
            [
                ("🔗 AIMLAPI (Suno/Udio) ↗", "https://aimlapi.com/"),
                ("🔗 Suno ↗", "https://suno.com/"),
            ],
            [("Müzik API Anahtarı", "music_api_key", True)],
        )

        # 4) Google Drive & Google Takvim OAuth2
        def _build_drive_extra(card_parent):
            oauth_status = tk.Label(
                card_parent,
                text=("☁ Durum: Google Drive & Takvim BAĞLI (otomatik token yenileme aktif)"
                      if cfg.get("google_drive_refresh_token")
                      else "☁ Durum: Henüz bağlı değil — üstteki Client ID ve Secret'ı girip aşağıdaki yeşil butona bas."),
                fg=C_GREEN if cfg.get("google_drive_refresh_token") else C_GOLD,
                bg=C_CARD, font=font_body_bold(8), anchor="w", wraplength=585, justify="left",
            )
            oauth_status.pack(fill="x", pady=(4, 6))

            def _connect_google_drive():
                cid = entries["google_drive_client_id"].get().strip()
                csec = entries["google_drive_client_secret"].get().strip()
                if not cid:
                    oauth_status.configure(text="⚠ Önce 3. adımdan aldığın OAuth Client ID değerini kutuya yapıştır.", fg=C_RED)
                    return
                save_app_config({"google_drive_client_id": cid, "google_drive_client_secret": csec})
                oauth_status.configure(text="⏳ Tarayıcı açıldı — Google hesabınla giriş yapıp izin ver...", fg=C_GOLD)

                def _bg():
                    from services import drive_service
                    res = drive_service.start_oauth_flow(client_id=cid, client_secret=csec)
                    self._safe_ui(lambda: (
                        oauth_status.configure(text=str(res.get("message") or ""), fg=C_GREEN if res.get("ok") else C_RED),
                        self._render_schedule_body(),
                    ))
                threading.Thread(target=_bg, daemon=True).start()

            tk.Button(
                card_parent, text="🔗 Google ile Bağlan (Drive + Takvim OAuth2 Başlat)",
                command=_connect_google_drive,
                fg="#050608", bg=C_GREEN, activeforeground="#050608", activebackground=C_GOLD,
                font=font_body_bold(9), borderwidth=0, cursor="hand2", pady=7,
            ).pack(fill="x")

        _add_api_card(
            "☁ 4. Google Drive & Google Takvim Bağlantısı (Ücretsiz · 3 Adım)",
            "Adım 1 ('1. API Aç'): Google Cloud'da yeni proje açıp 'Google Drive API' ve 'Google Calendar API'yi ENABLE yap.\n"
            "Adım 2 ('2. İzin Ekranı'): OAuth consent screen → External → Test users kısmına kendi Gmail adresini ekle.\n"
            "Adım 3 ('3. Client ID Al'): Credentials → + Create Credentials → OAuth client ID → Application type: 'Desktop app' seç; çıkan Client ID ve Client Secret'ı aşağıya yapıştırıp 'Google ile Bağlan'a tıkla.",
            [
                ("1. API Aç ↗", "https://console.cloud.google.com/apis/library"),
                ("2. İzin Ekranı ↗", "https://console.cloud.google.com/apis/credentials/consent"),
                ("3. Client ID Al ↗", "https://console.cloud.google.com/apis/credentials"),
            ],
            [
                ("Google OAuth Client ID (ör. 123456-abc.apps.googleusercontent.com)", "google_drive_client_id", False),
                ("Google OAuth Client Secret (GOCSPX-...)", "google_drive_client_secret", True),
            ],
            extra_builder=_build_drive_extra,
        )

        # 5) Yerel Ollama
        def _build_ollama_extra(card_parent):
            def _copy_ollama_cmd():
                try:
                    self.root.clipboard_clear()
                    self.root.clipboard_append("ollama pull qwen2.5")
                    self._show_toast("📋 'ollama pull qwen2.5' komutu panoya kopyalandı!")
                except Exception:
                    pass
            tk.Button(
                card_parent, text="📋 'ollama pull qwen2.5' Kurulum Komutunu Kopyala",
                command=_copy_ollama_cmd,
                fg=C_PRI, bg=C_PANEL, font=font_body_bold(8), borderwidth=0, cursor="hand2", pady=5,
                highlightthickness=1, highlightbackground=C_BORDER,
            ).pack(fill="x", pady=(2, 0))

        _add_api_card(
            "🦙 5. Yerel Ollama (İnternetsiz Tamamen Ücretsiz Yapay Zeka)",
            "Nasıl kurulur? Sağdan Ollama'yı indirip kur. Ardından CMD / PowerShell açıp 'ollama pull qwen2.5' (veya llama3.2) çalıştır. "
            "Sunucu adresi varsayılan olarak http://127.0.0.1:11434 kalır; Model Adı kutusuna indirdiğin modeli yaz.",
            [("🔗 Ollama İndir ↗", "https://ollama.com/download")],
            [
                ("Yerel Ollama Sunucu Adresi", "ollama_base_url", False),
                ("Yerel Ollama Model Adı (örn. qwen2.5 / llama3.2)", "ollama_model", False),
            ],
            extra_builder=_build_ollama_extra,
        )

        # Alt sabit Kaydet çubuğu
        bot = tk.Frame(outer, bg=C_PANEL, padx=18, pady=10, highlightthickness=1, highlightbackground=C_BORDER)
        bot.pack(fill="x", side="bottom")

        def _save():
            cv.unbind_all("<MouseWheel>")
            updates = {k: e.get().strip() for k, e in entries.items() if e.get().strip()}
            save_app_config(updates)
            self._show_toast("✓ Gelişmiş ayarlar şifreli kasaya kaydedildi.")
            win.destroy()

        tk.Button(
            bot, text="Kapat", command=lambda: (cv.unbind_all("<MouseWheel>"), win.destroy()),
            fg=C_TEXT, bg=C_CARD, font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=18, pady=8,
        ).pack(side="right", padx=(8, 0))
        tk.Button(
            bot, text="✓ Tüm Gelişmiş Ayarları Kaydet", command=_save,
            fg="#050608", bg=C_PRI, activeforeground="#050608", activebackground=C_GOLD,
            font=font_body_bold(9), borderwidth=0, cursor="hand2", pady=8,
        ).pack(side="left", fill="x", expand=True)

    def _open_personal_memory_dialog(self):
        win = tk.Toplevel(self.root)
        win.title("🧠 V.O.R.I.O.N'un Hafızası (Kişisel Kurallar)")
        win.configure(bg=C_BG)
        win.geometry("480x420")
        win.transient(self.root)
        pad = tk.Frame(win, bg=C_BG, padx=16, pady=14)
        pad.pack(fill="both", expand=True)

        tk.Label(pad, text="Her sohbette sistem promptuna otomatik dahil edilen kurallar:", fg=C_SUBTEXT, bg=C_BG, font=font_body(8)).pack(anchor="w", pady=(0, 8))
        add_row = tk.Frame(pad, bg=C_BG)
        add_row.pack(fill="x", pady=(0, 10))
        rule_var = tk.StringVar()
        tk.Entry(add_row, textvariable=rule_var, fg=C_TEXT, bg=C_CARD, insertbackground=C_PRI, font=font_body(9), borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER).pack(side="left", fill="x", expand=True, ipady=5, padx=(0, 6))
        list_host = tk.Frame(pad, bg=C_BG)
        list_host.pack(fill="both", expand=True)

        def _render():
            for w in list_host.winfo_children():
                w.destroy()
            rules = list(get_app_config_value("personal_memory_rules", []) or [])
            if not rules:
                tk.Label(list_host, text="Henüz kural yok (örn. 'Cevapları kısa tut').", fg=C_MID, bg=C_BG, font=font_body(9)).pack(anchor="w")
                return
            for i, r in enumerate(rules):
                row = tk.Frame(list_host, bg=C_CARD, padx=8, pady=6)
                row.pack(fill="x", pady=2)
                tk.Label(row, text=str(r), fg=C_TEXT, bg=C_CARD, font=font_body(9), anchor="w").pack(side="left", fill="x", expand=True)
                tk.Button(row, text="Sil", command=lambda idx=i: _del(idx), fg=C_RED, bg=C_PANEL, font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=8, pady=2).pack(side="right")

        def _add():
            txt = rule_var.get().strip()
            if not txt:
                return
            rules = list(get_app_config_value("personal_memory_rules", []) or [])
            rules.append(txt)
            save_app_config({"personal_memory_rules": rules})
            rule_var.set("")
            _render()

        def _del(idx: int):
            rules = list(get_app_config_value("personal_memory_rules", []) or [])
            if 0 <= idx < len(rules):
                rules.pop(idx)
                save_app_config({"personal_memory_rules": rules})
            _render()

        tk.Button(add_row, text="Ekle", command=_add, fg="#050608", bg=C_PRI, font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=12, pady=5).pack(side="right")
        _render()

    @staticmethod
    def _hash_desktop_pin(pin: str, salt: str) -> str:
        import hashlib
        return hashlib.sha256((salt + ":" + pin).encode("utf-8")).hexdigest()

    def verify_desktop_pin(self, pin: str) -> bool:
        stored_hash = str(get_app_config_value("desktop_pin_hash", "") or "")
        stored_salt = str(get_app_config_value("desktop_pin_salt", "") or "")
        if not stored_hash or not stored_salt:
            return True
        return self._hash_desktop_pin(str(pin or ""), stored_salt) == stored_hash

    def _open_pin_settings_dialog(self):
        import secrets
        win = tk.Toplevel(self.root)
        win.title("🔒 4 Haneli PIN Kilidi")
        win.configure(bg=C_BG)
        win.geometry("360x240")
        win.transient(self.root)
        pad = tk.Frame(win, bg=C_BG, padx=18, pady=16)
        pad.pack(fill="both", expand=True)
        enabled = bool(get_app_config_value("desktop_pin_hash", ""))
        tk.Label(pad, text=f"Durum: {'AKTİF' if enabled else 'Kapalı'}", fg=C_GREEN if enabled else C_SUBTEXT, bg=C_BG, font=font_body_bold(10)).pack(anchor="w", pady=(0, 8))
        pin_var = tk.StringVar()
        tk.Entry(pad, textvariable=pin_var, show="●", fg=C_TEXT, bg=C_CARD, insertbackground=C_PRI, font=font_display(14), justify="center", borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER).pack(fill="x", ipady=6, pady=(0, 12))
        msg_lbl = tk.Label(pad, text="", fg=C_GOLD, bg=C_BG, font=font_body(8))
        msg_lbl.pack(pady=(0, 8))

        def _save_pin():
            p = pin_var.get().strip()
            if not (len(p) == 4 and p.isdigit()):
                msg_lbl.configure(text="PIN tam 4 rakamdan oluşmalıdır.", fg=C_RED)
                return
            salt = secrets.token_hex(8)
            save_app_config({"desktop_pin_salt": salt, "desktop_pin_hash": self._hash_desktop_pin(p, salt)})
            self._show_toast("✓ 4 haneli PIN kilidi etkinleştirildi.")
            win.destroy()

        def _disable_pin():
            save_app_config({"desktop_pin_salt": "", "desktop_pin_hash": ""})
            self._show_toast("✓ PIN kilidi kapatıldı.")
            win.destroy()

        btns = tk.Frame(pad, bg=C_BG)
        btns.pack(fill="x")
        tk.Button(btns, text="PIN Kaydet", command=_save_pin, fg="#050608", bg=C_PRI, font=font_body_bold(9), borderwidth=0, cursor="hand2", pady=7).pack(side="left", fill="x", expand=True, padx=(0, 6))
        tk.Button(btns, text="PIN Kapat", command=_disable_pin, fg=C_RED, bg=C_CARD, font=font_body_bold(9), borderwidth=0, cursor="hand2", pady=7).pack(side="left", fill="x", expand=True)

    def _show_pin_lock_overlay(self):
        from core import pin_security
        ov = tk.Frame(self.root, bg=C_BG)
        ov.place(relx=0, rely=0, relwidth=1, relheight=1)
        card = tk.Frame(ov, bg=C_CARD, highlightbackground=C_PRI, highlightthickness=1, padx=28, pady=24)
        card.place(relx=0.5, rely=0.5, anchor="center")
        tk.Label(card, text="🔒 V.O.R.I.O.N PIN Kilidi", fg=C_PRI, bg=C_CARD, font=font_display(14)).pack(pady=(0, 6))
        dots_lbl = tk.Label(card, text="○  ○  ○  ○", fg=C_PRI, bg=C_CARD, font=font_display(18))
        dots_lbl.pack(pady=(6, 12))
        err_lbl = tk.Label(card, text="", fg=C_RED, bg=C_CARD, font=font_body(8), wraplength=260, justify="center")
        err_lbl.pack(pady=(0, 6))
        buf = [""]

        def _tick_lock():
            if not ov.winfo_exists():
                return
            rem = pin_security.get_lockout_remaining()
            if rem > 0:
                err_lbl.configure(text=f"⏳ Güvenlik kilidi aktif: {rem} sn bekleyin...", fg=C_GOLD)
                ov.after(1000, _tick_lock)
            elif "Güvenlik kilidi" in err_lbl.cget("text"):
                err_lbl.configure(text="Kilitleme süresi doldu. Tekrar deneyin.", fg=C_SUBTEXT)

        def _update_dots():
            n = len(buf[0])
            dots_lbl.configure(text="  ".join("●" if i < n else "○" for i in range(4)))

        def _press(d: str):
            if pin_security.get_lockout_remaining() > 0:
                _tick_lock()
                return
            if len(buf[0]) >= 4:
                return
            buf[0] += d
            _update_dots()
            if len(buf[0]) == 4:
                res = pin_security.verify_pin_with_lockout(buf[0])
                if res.get("ok"):
                    ov.destroy()
                else:
                    buf[0] = ""
                    _update_dots()
                    err_lbl.configure(text=str(res.get("message") or "Hatalı PIN."), fg=C_RED)
                    if res.get("locked"):
                        _tick_lock()

        pad = tk.Frame(card, bg=C_CARD)
        pad.pack()
        keys = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "C", "0", "⌫"]
        for i, k in enumerate(keys):
            r, c = divmod(i, 3)
            def _cmd(ch=k):
                if ch == "C":
                    buf[0] = ""; _update_dots(); err_lbl.configure(text="")
                elif ch == "⌫":
                    buf[0] = buf[0][:-1]; _update_dots()
                else:
                    _press(ch)
            tk.Button(pad, text=k, command=_cmd, fg=C_TEXT, bg=C_PANEL, activeforeground="#050608", activebackground=C_PRI, font=font_display(12), width=4, pady=8, borderwidth=0, cursor="hand2").grid(row=r, column=c, padx=4, pady=4)

        if sys.platform.startswith("win"):
            def _try_hello():
                err_lbl.configure(text="🔐 Windows Hello doğrulanıyor...", fg=C_GOLD)
                def _bg():
                    r = pin_security.verify_windows_hello()
                    def _done():
                        if not ov.winfo_exists():
                            return
                        if r.get("ok"):
                            ov.destroy()
                        else:
                            err_lbl.configure(text=str(r.get("message") or "Windows Hello başarısız."), fg=C_RED)
                    ov.after(0, _done)
                threading.Thread(target=_bg, daemon=True).start()

            tk.Button(
                card, text="🔐 Windows Hello (Parmak İzi / Yüz) ile Aç", command=_try_hello,
                fg="#050608", bg=C_PRI, font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=12, pady=6,
            ).pack(fill="x", pady=(12, 0))
        _tick_lock()

    def _open_mcp_dialog(self):
        from services import mcp_client
        win = tk.Toplevel(self.root)
        win.title("🔌 MCP (Model Context Protocol) Sunucuları")
        win.configure(bg=C_BG)
        win.geometry("620x480")
        win.transient(self.root)
        pad = tk.Frame(win, bg=C_BG, padx=16, pady=14)
        pad.pack(fill="both", expand=True)
        tk.Label(pad, text="Harici MCP sunucularını JSON olarak yapılandırın (config/mcp_servers.json):", fg=C_SUBTEXT, bg=C_BG, font=font_body(8)).pack(anchor="w", pady=(0, 6))
        txt = tk.Text(pad, height=16, fg=C_TEXT, bg=C_CARD, insertbackground=C_PRI, font=(FONT_MONO_FAMILY, 9), borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER)
        txt.pack(fill="both", expand=True)
        txt.insert("1.0", json.dumps(mcp_client.load_config(), ensure_ascii=False, indent=2))
        st_lbl = tk.Label(pad, text="", fg=C_GOLD, bg=C_BG, font=font_body(8), anchor="w", justify="left", wraplength=580)
        st_lbl.pack(fill="x", pady=6)

        def _save_mcp():
            try:
                cfg = json.loads(txt.get("1.0", tk.END))
                res = mcp_client.save_config(cfg)
                st_lbl.configure(text="✓ Kaydedildi." if res.get("ok") else res.get("error", "Hata"), fg=C_GREEN if res.get("ok") else C_RED)
            except Exception as exc:
                st_lbl.configure(text=f"JSON hatası: {exc}", fg=C_RED)

        def _list_mcp_tools():
            servers = [s["name"] for s in mcp_client.list_servers() if s.get("enabled")]
            if not servers:
                st_lbl.configure(text="Etkin (enabled: true) MCP sunucusu bulunamadı.", fg=C_GOLD)
                return
            st_lbl.configure(text=f"'{servers[0]}' araçları sorgulanıyor...", fg=C_GOLD)
            def _bg():
                res = mcp_client.list_tools(servers[0])
                msg = f"Araçlar: {', '.join(t.get('name','') for t in res.get('tools',[]))}" if res.get("ok") else f"Hata: {res.get('error','')}"
                win.after(0, lambda: st_lbl.configure(text=msg, fg=C_GREEN if res.get("ok") else C_RED))
            threading.Thread(target=_bg, daemon=True).start()

        row = tk.Frame(pad, bg=C_BG)
        row.pack(fill="x")
        tk.Button(row, text="✓ Kaydet", command=_save_mcp, fg="#050608", bg=C_PRI, font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=14, pady=7).pack(side="left", padx=(0, 8))
        tk.Button(row, text="🔍 Araçları Listele", command=_list_mcp_tools, fg=C_TEXT, bg=C_CARD, font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=14, pady=7).pack(side="left")

    def _open_rag_dialog(self):
        from tkinter import filedialog
        from services import rag_service
        win = tk.Toplevel(self.root)
        win.title("📚 Kişisel Bilgi Bankası (Yerel RAG)")
        win.configure(bg=C_BG)
        win.geometry("620x480")
        win.transient(self.root)
        pad = tk.Frame(win, bg=C_BG, padx=16, pady=14)
        pad.pack(fill="both", expand=True)

        fld_lbl = tk.Label(pad, text="Klasörler: " + (", ".join(rag_service.list_folders()) or "Henüz eklenmedi"), fg=C_SUBTEXT, bg=C_BG, font=font_body(8), anchor="w", wraplength=580, justify="left")
        fld_lbl.pack(fill="x", pady=(0, 8))

        btn_row = tk.Frame(pad, bg=C_BG)
        btn_row.pack(fill="x", pady=(0, 10))

        def _add_fld():
            d = filedialog.askdirectory(title="Ders / Not Klasörü Seç", parent=win)
            if not d:
                return
            res = rag_service.add_folder(d)
            fld_lbl.configure(text="Klasörler: " + ", ".join(res.get("folders") or []))
            out.insert(tk.END, f"✓ {res.get('message', '')}\n")

        def _reidx():
            res = rag_service.reindex()
            out.insert(tk.END, f"↻ {res.get('message', '')}\n")

        tk.Button(btn_row, text="+ Klasör Ekle", command=_add_fld, fg="#050608", bg=C_PRI, font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=10, pady=5).pack(side="left", padx=(0, 6))
        tk.Button(btn_row, text="↻ Yeniden İndeksle", command=_reidx, fg=C_TEXT, bg=C_CARD, font=font_body_bold(8), borderwidth=0, cursor="hand2", padx=10, pady=5).pack(side="left")

        q_row = tk.Frame(pad, bg=C_BG)
        q_row.pack(fill="x", pady=(0, 8))
        q_var = tk.StringVar()
        tk.Entry(q_row, textvariable=q_var, fg=C_TEXT, bg=C_CARD, insertbackground=C_PRI, font=font_body(10), borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER).pack(side="left", fill="x", expand=True, ipady=5, padx=(0, 6))

        out = tk.Text(pad, fg=C_TEXT, bg=C_CARD, font=font_body(9), wrap="word", borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER)
        out.pack(fill="both", expand=True)

        def _ask():
            q = q_var.get().strip()
            if not q:
                return
            out.delete("1.0", tk.END)
            out.insert(tk.END, "Yerel belgeler aranıyor...\n")
            def _bg():
                res = rag_service.query(q)
                cites = "\n".join(f"• {c['file']} ({c['page']})" for c in (res.get("citations") or []))
                txt_out = res.get("answer", res.get("error", "")) + (f"\n\nKaynaklar:\n{cites}" if cites else "")
                win.after(0, lambda: (out.delete("1.0", tk.END), out.insert(tk.END, txt_out)))
            threading.Thread(target=_bg, daemon=True).start()

        tk.Button(q_row, text="Sor", command=_ask, fg="#050608", bg=C_PRI, font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=14, pady=5).pack(side="right")

    def _open_morning_brief_settings_dialog(self):
        win = tk.Toplevel(self.root)
        self._apply_window_icon(win)
        win.title("☀️ Günlük Özet, E-posta & Sınav Tarihleri")
        win.configure(bg=C_BG)
        win.geometry("490x520")
        win.transient(self.root)
        pad = tk.Frame(win, bg=C_BG, padx=16, pady=14)
        pad.pack(fill="both", expand=True)

        en_var = tk.BooleanVar(value=bool(get_app_config_value("morning_brief_enabled", True)))
        tk.Checkbutton(pad, text="Günün ilk açılışında Günlük Özet kartı göster", variable=en_var, fg=C_TEXT, bg=C_BG, selectcolor=C_CARD, font=font_body_bold(9)).pack(anchor="w", pady=(0, 8))

        tm_row = tk.Frame(pad, bg=C_BG)
        tm_row.pack(fill="x", pady=(0, 8))
        tk.Label(tm_row, text="Özet Saati (HH:MM):", fg=C_SUBTEXT, bg=C_BG, font=font_body(9)).pack(side="left")
        tm_var = tk.StringVar(value=str(get_app_config_value("morning_brief_time", "08:00") or "08:00"))
        tk.Entry(tm_row, textvariable=tm_var, width=10, fg=C_TEXT, bg=C_CARD, font=font_body(9), borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER).pack(side="left", padx=8, ipady=3)

        # E-posta (Gmail OAuth / IMAP) Bağlantısı
        tk.Label(
            pad,
            text="📧 E-posta Bağlantısı (Günlük Özet'te gelen mailleri sesli okur — Google ile Bağlan veya IMAP):",
            fg=C_PRI, bg=C_BG, font=font_body_bold(8), wraplength=450, justify="left",
        ).pack(anchor="w", pady=(6, 4))
        mail_row1 = tk.Frame(pad, bg=C_BG)
        mail_row1.pack(fill="x", pady=(0, 4))
        tk.Label(mail_row1, text="E-posta:", fg=C_SUBTEXT, bg=C_BG, font=font_body(8), width=14, anchor="w").pack(side="left")
        mail_em_var = tk.StringVar(value=str(get_app_config_value("mail_email", "") or ""))
        tk.Entry(mail_row1, textvariable=mail_em_var, fg=C_TEXT, bg=C_CARD, insertbackground=C_PRI, font=font_body(9), borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER).pack(side="left", fill="x", expand=True, ipady=3)

        mail_row2 = tk.Frame(pad, bg=C_BG)
        mail_row2.pack(fill="x", pady=(0, 8))
        tk.Label(mail_row2, text="Uygulama Şifresi:", fg=C_SUBTEXT, bg=C_BG, font=font_body(8), width=14, anchor="w").pack(side="left")
        mail_pw_var = tk.StringVar(value=str(get_app_config_value("mail_app_password", "") or ""))
        tk.Entry(mail_row2, textvariable=mail_pw_var, show="•", fg=C_TEXT, bg=C_CARD, insertbackground=C_PRI, font=font_body(9), borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER).pack(side="left", fill="x", expand=True, ipady=3)

        tk.Label(pad, text="Sınav Tarihleri (her satır: Sınav Adı | YYYY-AA-GG):", fg=C_SUBTEXT, bg=C_BG, font=font_body(8)).pack(anchor="w", pady=(4, 4))
        ex_txt = tk.Text(pad, height=6, fg=C_TEXT, bg=C_CARD, font=font_body(9), borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER)
        ex_txt.pack(fill="both", expand=True, pady=(0, 10))
        for item in (get_app_config_value("exam_dates", []) or []):
            if isinstance(item, dict):
                ex_txt.insert(tk.END, f"{item.get('name', '')} | {item.get('date', '')}\n")

        def _save_mb():
            exams = []
            for ln in ex_txt.get("1.0", tk.END).splitlines():
                if "|" in ln:
                    nm, dt = [p.strip() for p in ln.split("|", 1)]
                    if nm and dt:
                        exams.append({"name": nm, "date": dt})
            from services import mail_service, morning_brief
            if mail_em_var.get().strip() or mail_pw_var.get().strip():
                mail_service.save_mail_imap_config(mail_em_var.get().strip(), mail_pw_var.get().strip())
            save_app_config({
                "morning_brief_enabled": bool(en_var.get()),
                "morning_brief_time": tm_var.get().strip() or "08:00",
                "exam_dates": exams,
            })
            self.show_morning_brief(morning_brief.build_morning_brief())
            self._show_toast("✓ Günlük Özet ve E-posta ayarları kaydedildi.")
            win.destroy()

        tk.Button(pad, text="✓ Kaydet ve Şimdi Özetle", command=_save_mb, fg="#050608", bg=C_PRI, font=font_body_bold(9), borderwidth=0, cursor="hand2", pady=8).pack(fill="x")

    def _open_mail_integration_modal(self):
        """E-posta (Gmail / Outlook / IMAP) entegrasyonu, canlı bağlantı testi ve adım adım kurulum rehberi."""
        from services import mail_service
        import webbrowser

        win = tk.Toplevel(self.root)
        self._apply_window_icon(win)
        win.title("📧 E-posta Entegrasyonu & Kurulum Rehberi")
        win.configure(bg=C_BG)
        win.geometry("600x610")
        win.transient(self.root)

        pad = tk.Frame(win, bg=C_BG, padx=18, pady=14)
        pad.pack(fill="both", expand=True)

        tk.Label(pad, text="📧 E-posta Entegrasyonu (Gmail / Outlook / IMAP)", fg=C_PRI, bg=C_BG, font=font_display(13)).pack(anchor="w")
        tk.Label(
            pad,
            text="E-postanı bağladığında Günlük Özet dinlemesinde ve 'Maillerimi oku' dediğinde gelen kutunu sesli özetler.",
            fg=C_SUBTEXT, bg=C_BG, font=font_body(8), wraplength=555, justify="left",
        ).pack(anchor="w", pady=(2, 10))

        card = tk.Frame(pad, bg=C_CARD, padx=14, pady=12, highlightthickness=1, highlightbackground=C_BORDER)
        card.pack(fill="x", pady=(0, 10))

        r1 = tk.Frame(card, bg=C_CARD)
        r1.pack(fill="x", pady=(0, 6))
        tk.Label(r1, text="E-posta Adresi:", fg=C_SUBTEXT, bg=C_CARD, font=font_body_bold(8), width=18, anchor="w").pack(side="left")
        em_var = tk.StringVar(value=str(get_app_config_value("mail_email", "") or ""))
        tk.Entry(r1, textvariable=em_var, fg=C_TEXT, bg=C_PANEL, insertbackground=C_PRI, font=font_body(9), borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER).pack(side="left", fill="x", expand=True, ipady=4)

        r2 = tk.Frame(card, bg=C_CARD)
        r2.pack(fill="x", pady=(0, 6))
        tk.Label(r2, text="Uygulama Şifresi:", fg=C_SUBTEXT, bg=C_CARD, font=font_body_bold(8), width=18, anchor="w").pack(side="left")
        pw_var = tk.StringVar(value=str(get_app_config_value("mail_app_password", "") or ""))
        tk.Entry(r2, textvariable=pw_var, show="•", fg=C_TEXT, bg=C_PANEL, insertbackground=C_PRI, font=font_body(9), borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER).pack(side="left", fill="x", expand=True, ipady=4)

        r3 = tk.Frame(card, bg=C_CARD)
        r3.pack(fill="x", pady=(0, 8))
        tk.Label(r3, text="IMAP Sunucu (opsiyonel):", fg=C_SUBTEXT, bg=C_CARD, font=font_body(8), width=18, anchor="w").pack(side="left")
        host_var = tk.StringVar(value=str(get_app_config_value("mail_imap_host", "") or ""))
        tk.Entry(r3, textvariable=host_var, fg=C_TEXT, bg=C_PANEL, insertbackground=C_PRI, font=font_body(9), borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER).pack(side="left", fill="x", expand=True, ipady=4)

        status_lbl = tk.Label(
            card,
            text=("✅ E-posta yapılandırılmış." if mail_service.is_mail_configured() else "⏳ Henüz bağlı değil — aşağıdaki 1 dakikalık rehberi izle."),
            fg=C_GREEN if mail_service.is_mail_configured() else C_GOLD,
            bg=C_CARD, font=font_body_bold(8), wraplength=525, justify="left",
        )
        status_lbl.pack(anchor="w", pady=(0, 8))

        btn_row = tk.Frame(card, bg=C_CARD)
        btn_row.pack(fill="x")

        def _test_save():
            status_lbl.configure(text="⏳ Bağlantı test ediliyor...", fg=C_GOLD)
            def _bg():
                res = mail_service.test_mail_connection(em_var.get().strip(), pw_var.get().strip(), host_var.get().strip())
                self._safe_ui(lambda: status_lbl.configure(
                    text=res.get("message", ""),
                    fg=C_GREEN if res.get("ok") else C_RED,
                ) if status_lbl.winfo_exists() else None)
                if res.get("ok"):
                    self._safe_ui(lambda: self._show_toast("✅ E-posta bağlantısı hazır!"))
            threading.Thread(target=_bg, daemon=True).start()

        tk.Button(
            btn_row, text="✓ Kaydet ve Test Et", command=_test_save,
            fg="#050608", bg=C_PRI, font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=12, pady=6,
        ).pack(side="left", padx=(0, 6))
        tk.Button(
            btn_row, text="🔑 Gmail Uygulama Şifresi Al",
            command=lambda: webbrowser.open("https://myaccount.google.com/apppasswords"),
            fg=C_TEXT, bg=C_PANEL, font=font_body_bold(8), borderwidth=0,
            highlightthickness=1, highlightbackground=C_BORDER, cursor="hand2", padx=10, pady=6,
        ).pack(side="left", padx=(0, 6))
        tk.Button(
            btn_row, text="🔗 Google OAuth Ayarları",
            command=lambda: (win.destroy(), self._open_advanced_settings_dialog()),
            fg=C_PRI, bg=C_PANEL, font=font_body_bold(8), borderwidth=0,
            highlightthickness=1, highlightbackground=C_BORDER, cursor="hand2", padx=10, pady=6,
        ).pack(side="right")

        tk.Label(pad, text="📖 Adım Adım Kurulum Rehberi", fg=C_PRI, bg=C_BG, font=font_body_bold(9)).pack(anchor="w", pady=(2, 4))
        guide_txt = tk.Text(
            pad, fg=C_TEXT, bg=C_CARD, font=font_body(9), wrap="word",
            borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER, padx=12, pady=10,
        )
        guide_txt.pack(fill="both", expand=True)
        guide_txt.insert("1.0", mail_service.MAIL_SETUP_GUIDE_TR.strip())
        guide_txt.configure(state="disabled")

    def _hash_account_password(self, password: str, salt_hex: str = "") -> tuple[str, str]:
        import hashlib, secrets
        salt = bytes.fromhex(salt_hex) if salt_hex else secrets.token_bytes(16)
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120000)
        return salt.hex(), dk.hex()

    def _ensure_startup_account_gate(self):
        """Uygulamaya girildiğinde telefondaki gibi YALNIZCA tam pencere Giriş / Hesap Oluşturma ekranını açar (sohbet gizli kalır)."""
        has_acc = bool(str(get_app_config_value("account_username", "") or "").strip()
                       and str(get_app_config_value("account_password_hash", "") or "").strip())
        logged_in = bool(get_app_config_value("account_logged_in", False))
        remember = bool(get_app_config_value("account_remember_me", True))
        if (not has_acc) or (not logged_in) or (not remember):
            self._open_account_auth_modal(startup_gate=True)

    def _open_account_auth_modal(self, startup_gate: bool = False):
        """
        Telefondaki gibi tam pencere (exclusive) Giriş Yap / Hesap Oluştur ekranı.
        - Sohbet ve üst bar arkada görünmez; tüm pencereyi sade giriş ekranı kaplar.
        - Sekme sırası: Solda '🔐 Giriş Yap', sağda '✨ Hesap Oluştur'.
        - Bilgiler doğru girilince (veya hesap oluşturulunca) bu ekran kapanır ve sohbet ekranı açılır.
        """
        import hmac

        existing = getattr(self, "_account_modal_win", None)
        if existing is not None:
            try:
                if existing.winfo_exists():
                    existing.lift()
                    existing.focus_force()
                    return
            except Exception:
                pass

        has_acc = bool(str(get_app_config_value("account_username", "") or "").strip()
                       and str(get_app_config_value("account_password_hash", "") or "").strip())
        cur_user = str(get_app_config_value("account_username", "") or "")
        cur_name = str(get_app_config_value("account_full_name", "") or "")
        is_logged_in = bool(get_app_config_value("account_logged_in", False))

        # Tam pencere kaplama (sohbeti tamamen gizler)
        gate = tk.Frame(self.root, bg=C_BG)
        gate.place(relx=0, rely=0, relwidth=1, relheight=1)
        gate.lift()
        self._account_modal_win = gate
        self._auth_gate_locked = bool(startup_gate or not is_logged_in)

        def _unlock_and_open_chat():
            self._auth_gate_locked = False
            try:
                if gate.winfo_exists():
                    gate.destroy()
            except Exception:
                pass
            self._account_modal_win = None
            if not self._api_key_ready and self._setup_overlay and self._setup_overlay.winfo_exists():
                self._setup_overlay.lift()

        # Üst pencere çubuğu (Giriş yapılmışsa '← Sohbete Dön', sağ üstte küçült / tam ekran / kapat)
        top_ctrl = tk.Frame(gate, bg=C_BG, padx=18, pady=12)
        top_ctrl.pack(fill="x", side="top")

        back_btn = tk.Button(
            top_ctrl, text="← Sohbete Dön", command=_unlock_and_open_chat,
            fg=C_PRI, bg=C_CARD, activeforeground="#050608", activebackground=C_PRI,
            font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=14, pady=6,
            highlightthickness=1, highlightbackground=C_BORDER,
        )
        if is_logged_in and not startup_gate:
            back_btn.pack(side="left")

        tk.Button(
            top_ctrl, text="⏻", command=self._shutdown,
            fg=C_RED, bg="#160B0E", activeforeground="#FFFFFF", activebackground=C_RED,
            font=font_body_bold(10), borderwidth=0, cursor="hand2",
            highlightthickness=1, highlightbackground="#3B1A22", width=3, pady=4,
        ).pack(side="right", padx=(6, 0))
        tk.Button(
            top_ctrl, text="⛶", command=self._toggle_fullscreen,
            fg=C_SUBTEXT, bg=C_CARD, activeforeground=C_PRI, activebackground=C_HOVER,
            font=font_body_bold(10), borderwidth=0, cursor="hand2",
            highlightthickness=1, highlightbackground=C_BORDER, width=3, pady=4,
        ).pack(side="right", padx=(6, 0))
        tk.Button(
            top_ctrl, text="—", command=self._hide_to_tray,
            fg=C_SUBTEXT, bg=C_CARD, activeforeground=C_PRI, activebackground=C_HOVER,
            font=font_body_bold(10), borderwidth=0, cursor="hand2",
            highlightthickness=1, highlightbackground=C_BORDER, width=3, pady=4,
        ).pack(side="right")

        # Ortalanmış telefon tarzı giriş kartı
        center_wrap = tk.Frame(gate, bg=C_BG)
        center_wrap.pack(fill="both", expand=True)

        outer = tk.Frame(center_wrap, bg=C_BG, width=440)
        outer.place(relx=0.5, rely=0.5, anchor="center", width=440)

        # Üst Logo + Başlık
        logo_path = resource_path("Icon", "vorion.png")
        if logo_path.exists():
            try:
                im = Image.open(logo_path).resize((58, 58))
                ph = ImageTk.PhotoImage(im)
                lg = tk.Label(outer, image=ph, bg=C_BG)
                lg._img_ref = ph  # type: ignore[attr-defined]
                lg.pack(pady=(0, 6))
            except Exception:
                pass
        tk.Label(outer, text="V.O.R.I.O.N", fg=C_PRI, bg=C_BG, font=font_display(20)).pack()
        sub_lbl = tk.Label(
            outer,
            text=("Kişisel asistanına erişmek için giriş yap veya hesap oluştur."
                  if not has_acc else f"Tekrar hoş geldin{', ' + cur_name if cur_name else ''}! Devam etmek için giriş yap."),
            fg=C_SUBTEXT, bg=C_BG, font=font_body(9), wraplength=410, justify="center",
        )
        sub_lbl.pack(pady=(2, 14))

        # Sekme Seçici — SOLDA: 🔐 Giriş Yap | SAĞDA: ✨ Hesap Oluştur
        tab_bar = tk.Frame(outer, bg=C_PANEL, padx=4, pady=4, highlightthickness=1, highlightbackground=C_BORDER)
        tab_bar.pack(fill="x", pady=(0, 12))
        mode_var = tk.StringVar(value=("login" if has_acc else "register"))

        btn_log_tab = tk.Button(tab_bar, text="🔐 Giriş Yap", borderwidth=0, cursor="hand2", font=font_body_bold(9), pady=8)
        btn_reg_tab = tk.Button(tab_bar, text="✨ Hesap Oluştur", borderwidth=0, cursor="hand2", font=font_body_bold(9), pady=8)
        btn_log_tab.pack(side="left", fill="x", expand=True, padx=(0, 3))
        btn_reg_tab.pack(side="right", fill="x", expand=True, padx=(3, 0))

        card = tk.Frame(outer, bg=C_CARD, padx=20, pady=16, highlightthickness=1, highlightbackground=C_BORDER)
        card.pack(fill="x")

        msg_lbl = tk.Label(outer, text="", fg=C_RED, bg=C_BG, font=font_body_bold(8), wraplength=410, justify="center")
        msg_lbl.pack(pady=(8, 0))

        def _render_form(tab: str):
            nonlocal is_logged_in, has_acc, cur_user, cur_name
            mode_var.set(tab)
            msg_lbl.configure(text="")
            for w in card.winfo_children():
                w.destroy()
            is_reg = (tab == "register")
            btn_log_tab.configure(bg=C_PRI if not is_reg else C_PANEL, fg="#050608" if not is_reg else C_SUBTEXT)
            btn_reg_tab.configure(bg=C_PRI if is_reg else C_PANEL, fg="#050608" if is_reg else C_SUBTEXT)

            entries_list: list[tk.Entry] = []

            def _field(label_txt: str, default_val: str = "", secret: bool = False) -> tk.StringVar:
                tk.Label(card, text=label_txt, fg=C_SUBTEXT, bg=C_CARD, font=font_body_bold(8)).pack(anchor="w", pady=(3, 1))
                v = tk.StringVar(value=default_val)
                ent = tk.Entry(
                    card, textvariable=v, show="•" if secret else "",
                    fg=C_TEXT, bg=C_PANEL, insertbackground=C_PRI,
                    font=font_body(10), borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER,
                )
                ent.pack(fill="x", ipady=5, pady=(0, 4))
                entries_list.append(ent)
                return v

            rem_var = tk.BooleanVar(value=bool(get_app_config_value("account_remember_me", True)))

            if is_reg:
                name_v = _field("Ad Soyad", cur_name)
                user_v = _field("Kullanıcı Adı (en az 3 karakter)", cur_user)
                email_v = _field("E-posta (opsiyonel — şifre kurtarma & mail)", str(get_app_config_value("account_email", "") or ""))
                pw1_v = _field("Şifre (en az 4 karakter)", "", secret=True)
                pw2_v = _field("Şifre Tekrar", "", secret=True)
                tk.Checkbutton(
                    card, text="Beni hatırla (sonraki açılışta otomatik giriş yap)",
                    variable=rem_var, fg=C_TEXT, bg=C_CARD, selectcolor=C_PANEL,
                    activebackground=C_CARD, activeforeground=C_TEXT, font=font_body(8),
                ).pack(anchor="w", pady=(3, 10))

                def _do_register(_ev=None):
                    nm = name_v.get().strip()
                    u = user_v.get().strip()
                    em = email_v.get().strip()
                    p1 = pw1_v.get()
                    p2 = pw2_v.get()
                    if len(u) < 3:
                        msg_lbl.configure(text="⚠ Kullanıcı adı en az 3 karakter olmalı.", fg=C_RED)
                        return
                    if len(p1) < 4:
                        msg_lbl.configure(text="⚠ Şifre en az 4 karakter olmalı.", fg=C_RED)
                        return
                    if p1 != p2:
                        msg_lbl.configure(text="⚠ Şifreler eşleşmiyor.", fg=C_RED)
                        return
                    salt_h, pw_h = self._hash_account_password(p1)
                    save_app_config({
                        "account_full_name": nm or u,
                        "account_username": u,
                        "account_email": em,
                        "account_password_salt": salt_h,
                        "account_password_hash": pw_h,
                        "account_remember_me": bool(rem_var.get()),
                        "account_logged_in": True,
                    })
                    if callable(getattr(self, "on_remote_save_account", None)):
                        try:
                            self.on_remote_save_account(u, p1, em, "")
                        except Exception:
                            pass
                    self._show_toast(f"✅ Hoş geldin, {nm or u}! Sohbet ekranı açıldı.")
                    _unlock_and_open_chat()

                for e_w in entries_list:
                    e_w.bind("<Return>", _do_register)

                tk.Button(
                    card, text="🚀 Hesabı Oluştur ve Sohbete Başla", command=_do_register,
                    fg="#050608", bg=C_PRI, activeforeground="#050608", activebackground=C_GOLD,
                    font=font_body_bold(10), borderwidth=0, cursor="hand2", pady=9,
                ).pack(fill="x")
            else:
                user_v = _field("Kullanıcı Adı", cur_user)
                pw_v = _field("Şifre", "", secret=True)
                tk.Checkbutton(
                    card, text="Beni hatırla (sonraki açılışta otomatik giriş yap)",
                    variable=rem_var, fg=C_TEXT, bg=C_CARD, selectcolor=C_PANEL,
                    activebackground=C_CARD, activeforeground=C_TEXT, font=font_body(8),
                ).pack(anchor="w", pady=(6, 12))

                def _do_login(_ev=None):
                    u = user_v.get().strip()
                    p = pw_v.get()
                    saved_u = str(get_app_config_value("account_username", "") or "")
                    saved_s = str(get_app_config_value("account_password_salt", "") or "")
                    saved_h = str(get_app_config_value("account_password_hash", "") or "")
                    if not saved_u or not saved_h:
                        msg_lbl.configure(text="⚠ Henüz kayıtlı hesap yok. Sağdaki '✨ Hesap Oluştur' sekmesinden oluşturabilirsin.", fg=C_RED)
                        return
                    _, calc_h = self._hash_account_password(p, saved_s)
                    if u.lower() == saved_u.lower() and hmac.compare_digest(calc_h, saved_h):
                        save_app_config({
                            "account_remember_me": bool(rem_var.get()),
                            "account_logged_in": True,
                        })
                        self._show_toast(f"✅ Hoş geldin, {cur_name or saved_u}!")
                        _unlock_and_open_chat()
                    else:
                        msg_lbl.configure(text="❌ Kullanıcı adı veya şifre hatalı.", fg=C_RED)

                for e_w in entries_list:
                    e_w.bind("<Return>", _do_login)

                tk.Button(
                    card, text="🔐 Giriş Yap ve Sohbeti Aç", command=_do_login,
                    fg="#050608", bg=C_PRI, activeforeground="#050608", activebackground=C_GOLD,
                    font=font_body_bold(10), borderwidth=0, cursor="hand2", pady=9,
                ).pack(fill="x", pady=(0, 8))

                if is_logged_in:
                    def _do_logout():
                        nonlocal is_logged_in
                        is_logged_in = False
                        self._auth_gate_locked = True
                        save_app_config({"account_logged_in": False})
                        try:
                            back_btn.pack_forget()
                        except Exception:
                            pass
                        sub_lbl.configure(text="Çıkış yapıldı. Sohbet ekranına erişmek için giriş yap.")
                        self._show_toast("🚪 Hesaptan çıkış yapıldı.")
                        _render_form("login")
                    tk.Button(
                        card, text="🚪 Hesaptan Çıkış Yap (Sohbeti Kilitle)", command=_do_logout,
                        fg=C_RED, bg=C_PANEL, font=font_body_bold(8), borderwidth=0,
                        highlightthickness=1, highlightbackground=C_BORDER, cursor="hand2", pady=7,
                    ).pack(fill="x")

            if entries_list:
                try:
                    (entries_list[1] if (not is_reg and cur_user and len(entries_list) > 1) else entries_list[0]).focus_set()
                except Exception:
                    pass

        btn_log_tab.configure(command=lambda: _render_form("login"))
        btn_reg_tab.configure(command=lambda: _render_form("register"))
        _render_form(mode_var.get())

    # ── Sistem Tepsisi (Görev Çubuğu Simgesi + Arka Planda Çalışma) ──────────
    def _build_tray_icon_image(self):
        try:
            for logo_p in (resource_path("Icon", "vorion.png"), resource_path("assets", "vorion_logo.png")):
                if logo_p.exists():
                    return Image.open(logo_p).convert("RGBA").resize((64, 64), Image.Resampling.LANCZOS)
        except Exception:
            pass
        from PIL import ImageDraw
        im = Image.new("RGBA", (64, 64), (11, 14, 21, 255))
        draw = ImageDraw.Draw(im)
        draw.ellipse((4, 4, 60, 60), fill=(15, 20, 30, 255), outline=(245, 158, 11, 255), width=4)
        draw.line((18, 20, 32, 48, 46, 20), fill=(245, 158, 11, 255), width=6)
        return im

    def _init_system_tray(self):
        try:
            import pystray
            icon_img = self._build_tray_icon_image()
            menu = pystray.Menu(
                pystray.MenuItem("V.O.R.I.O.N'u Göster", lambda _i, _it: self._safe_ui(self._restore_from_tray), default=True),
                pystray.MenuItem("⚡ Hızlı Komut (Alt+Space)", lambda _i, _it: self._safe_ui(self._open_quick_command_palette)),
                pystray.MenuItem("🎙 Mikrofon Aç / Kapat", lambda _i, _it: self._safe_ui(self._toggle_mute)),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("Tamamen Çıkış", lambda _i, _it: self._safe_ui(self._exit_from_tray)),
            )
            tray = pystray.Icon("VORION", icon_img, "V.O.R.I.O.N — Arka Planda Çalışıyor", menu)
            self._tray_icon = tray
            def _run_tray():
                try:
                    tray.run()
                except Exception:
                    self._tray_icon = None
            threading.Thread(target=_run_tray, daemon=True).start()
        except Exception:
            self._tray_icon = None

    def _hide_to_tray(self):
        """Pencereyi kapatmadan görev çubuğu sistem tepsisine gizler; arka planda çalışmaya devam eder."""
        if self._tray_icon is not None:
            try:
                self.root.withdraw()
                return
            except Exception:
                pass
        # pystray kullanılamıyorsa normal küçült
        try:
            self.root.iconify()
        except Exception:
            self._shutdown()

    def _restore_from_tray(self):
        try:
            self.root.deiconify()
            self.root.lift()
            self.root.focus_force()
        except Exception:
            pass

    def _exit_from_tray(self):
        try:
            if self._tray_icon is not None:
                self._tray_icon.stop()
                self._tray_icon = None
        except Exception:
            pass
        self._shutdown()

    # ── Global Hızlı Komut Paleti (Alt + Space) ──────────────────────────────
    def _register_global_alt_space(self):
        try:
            import keyboard
            keyboard.add_hotkey("alt+space", lambda: self._safe_ui(self._open_quick_command_palette))
        except Exception:
            pass

    def _open_quick_command_palette(self):
        """Hangi uygulamada olunursa olunsun ekranın ortasında açılan tek satırlık hızlı komut çubuğu."""
        if getattr(self, "_auth_gate_locked", False):
            return
        if self._quick_palette_win and self._quick_palette_win.winfo_exists():
            try:
                self._quick_palette_win.destroy()
            except Exception:
                pass
            self._quick_palette_win = None
            return

        pal = tk.Toplevel(self.root)
        pal.overrideredirect(True)
        pal.attributes("-topmost", True)
        pal.configure(bg=C_PRI)
        self._quick_palette_win = pal

        w, h = 580, 108
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        pal.geometry(f"{w}x{h}+{(sw - w) // 2}+{int(sh * 0.28)}")

        inner = tk.Frame(pal, bg=C_PANEL, padx=16, pady=12)
        inner.pack(fill="both", expand=True, padx=2, pady=2)

        hdr = tk.Frame(inner, bg=C_PANEL)
        hdr.pack(fill="x", pady=(0, 6))
        tk.Label(hdr, text="⚡ V.O.R.I.O.N Hızlı Komut Paleti", fg=C_PRI, bg=C_PANEL, font=font_body_bold(9)).pack(side="left")
        tk.Label(hdr, text="not: ... · 5 dk zamanlayıcı · pano · steam aç · ESC kapat", fg=C_SUBTEXT, bg=C_PANEL, font=font_body(7)).pack(side="right")

        cmd_var = tk.StringVar()
        ent = tk.Entry(
            inner, textvariable=cmd_var, fg=C_TEXT, bg=C_CARD, insertbackground=C_PRI,
            font=font_body(12), borderwidth=0, highlightthickness=1, highlightbackground=C_PRI,
        )
        ent.pack(fill="x", ipady=8)
        status_lbl = tk.Label(inner, text="", fg=C_GREEN, bg=C_PANEL, font=font_body(8), anchor="w")
        status_lbl.pack(fill="x", pady=(4, 0))

        def _close(_e=None):
            if pal.winfo_exists():
                pal.destroy()
            self._quick_palette_win = None

        def _run_cmd(_e=None):
            raw = cmd_var.get().strip()
            if not raw:
                _close()
                return
            low = raw.lower()
            if low.startswith("not:") or low.startswith("not "):
                note_txt = raw.split(":", 1)[1].strip() if ":" in raw else raw[4:].strip()
                if note_txt and hasattr(self, "_note_var"):
                    self._note_var.set(note_txt)
                    self._add_quick_note()
                    self._show_toast(f"📝 Not eklendi: {note_txt[:40]}")
                _close()
                return
            if low in ("pano", "clipboard", "/pano"):
                try:
                    from core.clipboard_history import ClipboardHistory
                    ch = ClipboardHistory()
                    latest = ch.find_latest("any", "")
                    if latest:
                        self.root.clipboard_clear()
                        self.root.clipboard_append(latest)
                        self._show_toast(f"📋 Panoya kopyalandı: {latest[:42]}")
                    else:
                        self._show_toast("📋 Pano geçmişi boş.")
                except Exception:
                    pass
                _close()
                return
            _close()
            self._handle_submitted_text(raw)

        ent.bind("<Return>", _run_cmd)
        ent.bind("<KP_Enter>", _run_cmd)
        ent.bind("<Escape>", _close)
        pal.bind("<Escape>", _close)
        pal.bind("<FocusOut>", lambda _e: pal.after(150, lambda: _close() if (pal.winfo_exists() and not pal.focus_get()) else None))
        ent.focus_force()

    # ── Tıklanabilir İptal Edilebilir Arka Plan İşlem Kuyruğu Popover ────────
    def _open_task_queue_popover(self):
        if self._task_queue_popup and self._task_queue_popup.winfo_exists():
            self._task_queue_popup.destroy()
            self._task_queue_popup = None
            return
        from services import task_queue
        pop = tk.Toplevel(self.root)
        pop.overrideredirect(True)
        pop.attributes("-topmost", True)
        pop.configure(bg=C_PRI)
        self._task_queue_popup = pop

        box = tk.Frame(pop, bg=C_PANEL, padx=12, pady=10)
        box.pack(padx=1, pady=1)

        hdr = tk.Frame(box, bg=C_PANEL)
        hdr.pack(fill="x", pady=(0, 6))
        tk.Label(hdr, text="⏳ Arka Plan İşlem Kuyruğu", fg=C_PRI, bg=C_PANEL, font=font_body_bold(9)).pack(side="left")
        tk.Button(
            hdr, text="✕", command=lambda: pop.destroy() if pop.winfo_exists() else None,
            fg=C_SUBTEXT, bg=C_PANEL, font=font_body_bold(9), borderwidth=0, cursor="hand2",
        ).pack(side="right")

        tasks = task_queue.list_tasks(limit=8)
        if not tasks:
            tk.Label(box, text="Aktif veya son görev yok.", fg=C_SUBTEXT, bg=C_PANEL, font=font_body(8), width=36, anchor="w").pack(pady=6)
        else:
            for t in tasks:
                row = tk.Frame(box, bg=C_CARD, padx=8, pady=6)
                row.pack(fill="x", pady=2)
                st = t.get("status", "")
                pct = t.get("progress", 0)
                badge = "✓" if st == "done" else ("✕" if st in ("error", "cancelled") else f"%{pct}")
                col = C_GREEN if st == "done" else (C_RED if st in ("error", "cancelled") else C_GOLD)
                tk.Label(row, text=f"[{badge}] {t.get('title', '')[:32]}", fg=col, bg=C_CARD, font=font_body_bold(8), anchor="w", width=34).pack(side="left")
                if st in ("queued", "running"):
                    tk.Button(
                        row, text="İptal", command=lambda tid=t["id"]: (task_queue.cancel(tid), pop.destroy()),
                        fg="#FFFFFF", bg=C_RED, font=font_body_bold(7), borderwidth=0, cursor="hand2", padx=6, pady=2,
                    ).pack(side="right", padx=(6, 0))

        pop.update_idletasks()
        pw, ph = pop.winfo_reqwidth(), pop.winfo_reqheight()
        rx = max(16, self.root.winfo_rootx() + self.root.winfo_width() - pw - 24)
        ry = max(56, self.root.winfo_rooty() + 56)
        pop.geometry(f"{pw}x{ph}+{rx}+{ry}")
        pop.bind("<Escape>", lambda _e: pop.destroy() if pop.winfo_exists() else None)
        pop.focus_force()

    # ── Ders & Toplantı Kaydedici (Canlı Kayıt + Transkript + Özet) ──────────
    def _toggle_meeting_recorder(self):
        from services import meeting_recorder, task_queue
        rec = meeting_recorder.RECORDER
        if not rec.is_recording:
            res = rec.start("Ders_Toplanti")
            if res.get("ok"):
                self.write_log("SYS: 🎙 Ders / Toplantı kaydı başlatıldı. Bitirmek için '+' → Ders / Toplantı Kaydedici'ye tekrar tıkla.")
                self._speak_vorion_voice("Ders ve toplantı kaydı başlatıldı.")
                self._show_toast("🎙 Ders / Toplantı kaydı başladı")
            else:
                self.write_log(f"ERR: Kayıt başlatılamadı: {res.get('error', '')}")
        else:
            res = rec.stop()
            if res.get("ok") and res.get("path"):
                self.write_log(f"SYS: ⏹ {res.get('message', 'Kayıt durduruldu.')} Transkript ve özet hazırlanıyor...")
                self._speak_vorion_voice("Kayıt durduruldu, şimdi özet ve sınav noktalarını hazırlıyorum.")
                task_queue.submit(
                    "meeting_summary",
                    f"Ders/Toplantı Özeti ({res.get('duration_sec', 0)} sn)",
                    meeting_recorder.analyze_recording,
                    res["path"],
                )
            else:
                self.write_log(f"ERR: Kayıt durdurulamadı: {res.get('error', '')}")

    # ── Tek Tıkla yt-dlp Güncelleyici ────────────────────────────────────────
    def _run_yt_dlp_update(self):
        from services import task_queue, youtube_downloader
        self.write_log("SYS: ↻ yt-dlp arka planda güncelleniyor...")
        task_queue.submit("yt_dlp_update", "yt-dlp Güncellemesi", youtube_downloader.update_yt_dlp)


JarvisUI = VorionUI
