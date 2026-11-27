"""
VORION AI — Minimalist HUD UI (Windows)
Dairesel Saat & CPU Göstergeleri · Zamanlayıcı & Kronometre · Hızlı Notlar ·
Hava & Sistem Telemetrisi · Vorion Turuncu/Altın Neural Core
"""

from __future__ import annotations

import json
import os
import time
import math
import random
import threading
import platform
import subprocess as _sp
import tkinter as tk
from collections import deque
from pathlib import Path
import psutil

from PIL import Image, ImageTk
from app_config import has_gemini_api_key, load_app_config, save_app_config, get_app_config_value
from actions.weather import get_weather_summary
from paths import resource_dir, data_path

BASE_DIR    = resource_dir()
EMBLEM_PATH = BASE_DIR / "Icon" / "vorion.ico"
NOTES_PATH  = data_path("memory", "quick_notes.json")

SYSTEM_NAME = "V.O.R.I.O.N"
MODEL_BADGE = "VORION NEURAL CORE"

# ── Vorion Minimalist Dark HUD Paleti ────────────────────────────────────────
C_BG      = "#050608"
C_PANEL   = "#0A0C10"
C_CARD    = "#0D1016"
C_PRI     = "#F5A11C"   # Vorion Turuncu-Altın
C_GOLD    = "#FFC857"
C_ORG     = "#FF7A00"
C_MID     = "#525866"
C_DIM     = "#1D212B"
C_DIMMER  = "#12151C"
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
    "MUTED":        (220, 38, 38),
    "PAUSED":       (90, 96, 110),
    "ERROR":        (239, 68, 68),
    "INITIALISING": (255, 200, 87),
}

STATE_HEX_COLORS = {
    "LISTENING":    C_PRI,
    "SPEAKING":     C_GREEN,
    "THINKING":     C_PURPLE,
    "INITIALISING": C_GOLD,
    "ERROR":        C_RED,
}

STATE_TR = {
    "LISTENING":    "DİNLİYOR",
    "SPEAKING":     "KONUŞUYOR",
    "THINKING":     "DÜŞÜNÜYOR",
    "INITIALISING": "BAĞLANIYOR",
    "PAUSED":       "DURAKLATILDI",
    "ERROR":        "HATA",
}

W_TARGET  = 1540
H_TARGET  = 920
LEFT_W_T  = 310
RIGHT_W_T = 330
HDR_H     = 52
FOOTER_H  = 58

VOICES = ["Charon", "Puck", "Aoede", "Kore", "Fenrir", "Leda", "Orus", "Zephyr"]

FONT_BODY_FAMILY    = "Grift"
FONT_DISPLAY_FAMILY = "Grift Extra Bold"


def font_body(size: int):
    return (FONT_BODY_FAMILY, size)


def font_body_bold(size: int):
    return (FONT_BODY_FAMILY, size, "bold")


def font_display(size: int):
    return (FONT_DISPLAY_FAMILY, size)


# ── SoundManager ─────────────────────────────────────────────────────────────
_SFX_DIR    = BASE_DIR / "SFX"
_HUD_FILE   = _SFX_DIR / "HUD.mp3"
_START_FILE = _SFX_DIR / "Start.mp3"
_THINK_FILE = _SFX_DIR / "Think.mp3"
_DONE_FILE  = _SFX_DIR / "Done.mp3"
_ERROR_FILE = _SFX_DIR / "Error.mp3"
_CREATE_NO_WINDOW = getattr(_sp, "CREATE_NO_WINDOW", 0)


def _play_audio_file(path: Path, volume: float):
    vol = max(0.0, min(1.0, float(volume)))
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
        self.root = tk.Tk()
        self.root.withdraw()
        self.root.title("V.O.R.I.O.N")
        self.root.resizable(False, False)
        try:
            self.root.iconbitmap(str(EMBLEM_PATH))
        except Exception:
            pass

        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.W = min(sw - 48, W_TARGET)
        self.H = min(sh - 84, H_TARGET)
        _geo = f"{self.W}x{self.H}+{(sw-self.W)//2}+{(sh-self.H)//2}"
        self.root.geometry(_geo)
        self.root.configure(bg=C_BG)

        self._window_geometry = _geo
        self._normal_size = (self.W, self.H)
        self._fullscreen = False
        self._resize_job = None

        self._set_layout_metrics(self.W, self.H)

        # ── State ────────────────────────────────────────────────────────────
        self.speaking        = False
        self.user_speaking   = False
        self.muted           = False
        self.paused          = False
        self.scale           = 1.0
        self.target_scale    = 1.0
        self.halo_a          = 70.0
        self.target_halo     = 70.0
        self.last_t          = time.time()
        self.tick            = 0
        self.rings_spin      = [0.0, 75.0, 160.0]
        self.pulse_r         = []
        self.status_blink    = True
        self._vorion_state   = "INITIALISING"
        self._user_speaking_until = 0.0

        # ── Zamanlayıcı & Kronometre ─────────────────────────────────────────
        self._timer_mode      = "idle"   # idle | countdown | stopwatch
        self._timer_end       = 0.0
        self._timer_total     = 0.0
        self._stopwatch_start = 0.0

        # ── Hızlı Notlar ─────────────────────────────────────────────────────
        self._quick_notes: list[str] = self._load_quick_notes()

        # ── Webcam ───────────────────────────────────────────────────────────
        self._webcam_active        = False
        self._webcam_photo         = None
        self._cam_label: "tk.Label | None" = None
        self._cam_orb_shift        = 0.0
        self._cam_orb_shift_target = 0.0
        self._cam_orb_face         = 0.0
        self._cam_orb_face_target  = 0.0

        self._weather_card = {
            "city": str(get_app_config_value("weather_location", "Izmir") or "Izmir"),
            "primary": "--",
            "details": ["Hava durumu yükleniyor..."],
        }
        self._panel_focus = ""
        self._panel_focus_until = 0.0
        self._brief_refresh_busy = False
        self._started_at = time.time()
        self._error_hold_until = 0.0
        self._settings_open = False
        self._settings_tab = "settings"
        self._debug_entries = deque(maxlen=160)

        self.setup_frame = None
        self.api_entry = None
        self.weather_entry = None

        self.on_text_command = None
        self.on_pause_toggle = None
        self.on_stop_command = None
        self.on_voice_change = None
        self.on_effects_state_change = None
        self.on_webcam_toggle = None

        self._current_voice = self._load_voice()
        self.sound = SoundManager()

        self._stats      = {'cpu': 0.0, 'ram': 0.0, 'disk': 0.0,
                            'battery': 100.0, 'net_up': 0.0, 'net_down': 0.0}
        self._last_net   = psutil.net_io_counters()
        self._last_net_t = time.time()

        self.typing_queue = deque()
        self.is_typing    = False

        # ── Canvas ───────────────────────────────────────────────────────────
        self.bg = tk.Canvas(self.root, width=self.W, height=self.H,
                            bg=C_BG, highlightthickness=0)
        self.bg.place(x=0, y=0)

        # ── Sağ Alt Sohbet Akışı ─────────────────────────────────────────────
        self.log_frame = tk.Frame(self.root, bg="#090B10",
                                  highlightbackground=C_DIM,
                                  highlightthickness=1)
        self.log_text = tk.Text(
            self.log_frame, fg=C_TEXT, bg="#090B10",
            insertbackground=C_PRI, borderwidth=0,
            wrap="word", font=font_body(10), padx=10, pady=8)
        self.log_text.pack(fill="both", expand=True)
        self.log_text.configure(state="disabled")
        self.log_text.tag_config("you", foreground="#F9FAFB")
        self.log_text.tag_config("ai",  foreground=C_PRI)
        self.log_text.tag_config("sys", foreground=C_GOLD)
        self.log_text.tag_config("err", foreground=C_RED)

        self._build_top_bar_controls()
        self._build_timer_widgets()
        self._build_notes_widgets()
        self._build_bottom_bar()
        self._build_settings_panel()
        self._build_voice_selector(self._settings_body)
        self._build_sfx_button(self._settings_body)
        self._build_api_button(self._settings_body)
        self._build_fx_slider(self._settings_body)
        self._build_autostart_button(self._settings_body)
        self._build_shortcut_button(self._settings_body)
        self._layout_settings_controls()
        self._place_layout_widgets()

        self.bg.bind("<Button-1>", self._on_canvas_click)

        self.root.bind("<F4>",        lambda e: self._toggle_mute())
        self.root.bind("<Control-m>", lambda e: self._toggle_mute())
        self.root.bind("<Escape>",    lambda e: self._esc_action())
        self.root.bind("<F5>",        lambda e: self._toggle_pause())
        self.root.bind("<F6>",        lambda e: self._toggle_webcam_ui())
        self.root.bind("<F11>",       lambda e: self._toggle_fullscreen())
        self.root.bind("<Control-f>", lambda e: self._toggle_fullscreen())

        self._api_key_ready = has_gemini_api_key()
        if not self._api_key_ready:
            self._show_setup_ui()

        self.root.bind("<Configure>", self._on_configure)

        self._effects_active = None
        self._sync_sound_state()
        self._kick_brief_refresh()
        self.root.update_idletasks()
        self._draw()
        self.root.update()
        self._animate()
        self.root.deiconify()
        self.root.update()
        self._draw()
        self._fullscreen = True
        self._enter_fullscreen()
        self.root.protocol("WM_DELETE_WINDOW", self._shutdown)

    # ── Layout ───────────────────────────────────────────────────────────────
    def _on_configure(self, event):
        if event.widget is not self.root:
            return
        w, h = event.width, event.height
        if w == self.W and h == self.H:
            return
        if not hasattr(self, "bg"):
            return
        if self._resize_job:
            self.root.after_cancel(self._resize_job)
        self._resize_job = self.root.after(80, lambda: self._resize_surface(w, h))

    def _set_layout_metrics(self, width: int, height: int):
        self.W = int(width)
        self.H = int(height)
        self.LEFT_W = min(LEFT_W_T, int(self.W * 0.23))
        self.RIGHT_W = min(RIGHT_W_T, int(self.W * 0.24))
        center_w = self.W - self.LEFT_W - self.RIGHT_W
        orb_area_h = self.H - HDR_H - FOOTER_H
        self.FCX = self.LEFT_W + center_w // 2
        self.FCY = HDR_H + orb_area_h // 2
        self.FACE = min(int(orb_area_h * 0.56), int(center_w * 0.56), 400)
        self.CENTER_X0 = self.LEFT_W
        self.CENTER_X1 = self.W - self.RIGHT_W
        self.CTRL_Y = self.H - FOOTER_H

    def _force_taskbar_visibility(self):
        if platform.system() != "Windows":
            return
        try:
            import ctypes
            GWL_EXSTYLE = -20
            WS_EX_APPWINDOW = 0x00040000
            WS_EX_TOOLWINDOW = 0x00000080
            hwnd = self.root.winfo_id()
            hwnd = ctypes.windll.user32.GetAncestor(hwnd, 2) or hwnd
            style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            style = (style & ~WS_EX_TOOLWINDOW) | WS_EX_APPWINDOW
            ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)
            self.root.withdraw()

            def _restore():
                self.root.deiconify()
                self.root.lift()
                try:
                    self.root.attributes("-topmost", True)
                    self.root.after(400, lambda: self.root.attributes("-topmost", False))
                except Exception:
                    pass
                self.root.focus_force()

            self.root.after(10, _restore)
        except Exception:
            pass

    def _enter_fullscreen(self):
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.root.resizable(True, True)
        try:
            self.root.state("zoomed")
        except Exception:
            pass
        try:
            self.root.attributes("-fullscreen", True)
        except Exception:
            pass
        self.root.geometry(f"{sw}x{sh}+0+0")
        self._resize_surface(sw, sh)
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
            self.root.resizable(False, False)
            self.root.geometry(self._window_geometry)
            self._resize_surface(*self._normal_size)

    def _esc_action(self):
        if self._fullscreen:
            self._fullscreen = False
            try:
                self.root.attributes("-fullscreen", False)
            except Exception:
                pass
            try:
                self.root.state("normal")
            except Exception:
                pass
            self.root.resizable(False, False)
            self.root.geometry(self._window_geometry)
            self._resize_surface(*self._normal_size)
        else:
            self._shutdown()

    def _resize_surface(self, width: int, height: int):
        self._set_layout_metrics(width, height)
        self.bg.configure(width=self.W, height=self.H)
        self.bg.place(x=0, y=0)
        self._place_layout_widgets()
        if self._webcam_active:
            cam_w, cam_h, cam_x, cam_y, shift, face = self._calc_cam_layout()
            self._cam_orb_shift_target = float(shift)
            self._cam_orb_face_target  = float(face)
            if self._cam_label is not None:
                self._cam_label.place(x=cam_x, y=cam_y, width=cam_w, height=cam_h)

    def _load_voice(self) -> str:
        try:
            return str(load_app_config().get("voice", "Charon") or "Charon")
        except Exception:
            return "Charon"

    # ── Hızlı Notlar ─────────────────────────────────────────────────────────
    def _load_quick_notes(self) -> list[str]:
        try:
            if NOTES_PATH.exists():
                data = json.loads(NOTES_PATH.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    return [str(x) for x in data[-6:]]
        except Exception:
            pass
        return []

    def _save_quick_notes(self):
        try:
            NOTES_PATH.parent.mkdir(parents=True, exist_ok=True)
            NOTES_PATH.write_text(json.dumps(self._quick_notes[-6:], ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass

    def _build_notes_widgets(self):
        self._note_var = tk.StringVar()
        self._note_entry = tk.Entry(
            self.root, textvariable=self._note_var,
            fg=C_TEXT, bg="#0D1016", insertbackground=C_PRI,
            borderwidth=0, font=font_body(9),
            highlightthickness=1, highlightbackground=C_DIM, highlightcolor=C_PRI,
        )
        self._note_entry.insert(0, "Not ekle...")
        self._note_entry.configure(fg=C_MID)
        self._note_entry.bind("<FocusIn>", self._on_note_focus_in)
        self._note_entry.bind("<FocusOut>", self._on_note_focus_out)
        self._note_entry.bind("<Return>", self._on_note_submit)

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
        stamp = time.strftime("%d %b · %H:%M")
        self._quick_notes.append(f"{stamp} — {txt}")
        self._quick_notes = self._quick_notes[-4:]
        self._save_quick_notes()
        self._note_var.set("")

    # ── Zamanlayıcı & Kronometre Widgetları ──────────────────────────────────
    def _build_timer_widgets(self):
        self._timer_frame = tk.Frame(self.root, bg=C_BG)
        btn_cfg = dict(
            fg=C_TEXT, bg="#0D1016", activeforeground="#050608", activebackground=C_PRI,
            font=font_body_bold(8), borderwidth=0, cursor="hand2",
            highlightthickness=1, highlightbackground=C_DIM, padx=6, pady=3,
        )
        self._tbtn_1  = tk.Button(self._timer_frame, text="1 DK",  command=lambda: self._start_countdown(60),   **btn_cfg)
        self._tbtn_5  = tk.Button(self._timer_frame, text="5 DK",  command=lambda: self._start_countdown(300),  **btn_cfg)
        self._tbtn_10 = tk.Button(self._timer_frame, text="10 DK", command=lambda: self._start_countdown(600),  **btn_cfg)
        self._tbtn_25 = tk.Button(self._timer_frame, text="25 DK", command=lambda: self._start_countdown(1500), **btn_cfg)
        self._tbtn_sw = tk.Button(self._timer_frame, text="⏱ KRONOMETRE", command=self._toggle_stopwatch, **btn_cfg)

        self._tbtn_1.grid(row=0, column=0, padx=(0, 4), pady=(0, 4), sticky="ew")
        self._tbtn_5.grid(row=0, column=1, pady=(0, 4), sticky="ew")
        self._tbtn_10.grid(row=1, column=0, padx=(0, 4), pady=(0, 4), sticky="ew")
        self._tbtn_25.grid(row=1, column=1, pady=(0, 4), sticky="ew")
        self._tbtn_sw.grid(row=2, column=0, columnspan=2, sticky="ew")
        self._timer_frame.columnconfigure(0, weight=1)
        self._timer_frame.columnconfigure(1, weight=1)

    def _start_countdown(self, seconds: int):
        self._timer_mode = "countdown"
        self._timer_total = float(seconds)
        self._timer_end = time.time() + seconds
        self.write_log(f"SYS: {seconds // 60} dakikalık zamanlayıcı başlatıldı.")

    def _toggle_stopwatch(self):
        if self._timer_mode == "stopwatch":
            self._timer_mode = "idle"
            self._tbtn_sw.configure(text="⏱ KRONOMETRE")
        else:
            self._timer_mode = "stopwatch"
            self._stopwatch_start = time.time()
            self._tbtn_sw.configure(text="⏹ DURDUR")

    # ── Üst Bar Kontrolleri ──────────────────────────────────────────────────
    def _build_top_bar_controls(self):
        btn_style = dict(
            bg=C_BG, activebackground=C_CARD, borderwidth=0,
            cursor="hand2", font=font_body_bold(9), padx=8, pady=4,
        )
        self._top_mic_btn = tk.Button(
            self.root, text="● MİKROFON AÇIK", fg=C_PRI, activeforeground=C_GOLD,
            command=self._toggle_mute, **btn_style
        )
        self._top_cam_btn = tk.Button(
            self.root, text="● KAMERA KAPALI", fg=C_SUBTEXT, activeforeground=C_TEXT,
            command=self._toggle_webcam_ui, **btn_style
        )
        self._top_set_btn = tk.Button(
            self.root, text="AYARLAR", fg=C_SUBTEXT, activeforeground=C_PRI,
            command=self._toggle_settings_panel, **btn_style
        )

    def _refresh_top_bar_buttons(self):
        if self.muted:
            self._top_mic_btn.configure(text="● MİKROFON KAPALI", fg=C_RED)
        else:
            self._top_mic_btn.configure(text="● MİKROFON AÇIK", fg=C_PRI)
        if self._webcam_active:
            self._top_cam_btn.configure(text="● KAMERA AÇIK", fg=C_GREEN)
        else:
            self._top_cam_btn.configure(text="● KAMERA KAPALI", fg=C_SUBTEXT)

    # ── Alt Komut Çubuğu ─────────────────────────────────────────────────────
    def _build_bottom_bar(self):
        self._input_var = tk.StringVar()
        self._input_entry = tk.Entry(
            self.root, textvariable=self._input_var,
            fg=C_MID, bg="#0A0C10", insertbackground=C_PRI,
            borderwidth=0, font=font_body(10),
            highlightthickness=1, highlightbackground=C_DIM, highlightcolor=C_PRI,
        )
        self._input_entry.insert(0, "> KONUŞ YA DA YAZ")
        self._input_entry.bind("<FocusIn>", self._on_cmd_focus_in)
        self._input_entry.bind("<FocusOut>", self._on_cmd_focus_out)
        self._input_entry.bind("<Return>", self._on_input_submit)
        self._input_entry.bind("<KP_Enter>", self._on_input_submit)

        self._pause_btn = tk.Button(
            self.root, text="⏸", command=self._toggle_pause,
            fg=C_SUBTEXT, bg="#0D1016", activeforeground=C_PRI, activebackground="#161A24",
            font=font_body_bold(11), borderwidth=0, cursor="hand2",
            highlightthickness=1, highlightbackground=C_DIM,
        )
        self._shutdown_btn = tk.Button(
            self.root, text="⏻  KAPAT", command=self._shutdown,
            fg=C_RED, bg="#140B0E", activeforeground="#FFFFFF", activebackground=C_RED,
            font=font_body_bold(9), borderwidth=0, cursor="hand2",
            highlightthickness=1, highlightbackground="#3B1A22",
        )
        self._ig_btn = tk.Button(
            self.root, text="VORION ROBOTICS ↗",
            command=self._open_instagram,
            fg=C_PRI, bg=C_BG, activeforeground=C_GOLD, activebackground=C_BG,
            font=font_body_bold(8), borderwidth=0, cursor="hand2",
        )

    @staticmethod
    def _open_instagram():
        import webbrowser
        webbrowser.open("https://www.instagram.com/vorionrobotics/")

    def _on_cmd_focus_in(self, _e):
        if self._input_entry.get() == "> KONUŞ YA DA YAZ":
            self._input_entry.delete(0, tk.END)
            self._input_entry.configure(fg=C_TEXT)

    def _on_cmd_focus_out(self, _e):
        if not self._input_entry.get().strip():
            self._input_entry.insert(0, "> KONUŞ YA DA YAZ")
            self._input_entry.configure(fg=C_MID)

    # ── Settings Panel ───────────────────────────────────────────────────────
    def _build_settings_panel(self):
        self._settings_panel = tk.Frame(
            self.root, bg=C_CARD, highlightbackground=C_PRI, highlightthickness=1,
        )
        self._settings_panel.place_forget()

        self._settings_title = tk.Label(
            self._settings_panel, text="VORION AYARLAR",
            fg=C_PRI, bg=C_CARD, font=font_display(11),
        )
        self._settings_tab_settings = tk.Button(
            self._settings_panel, text="AYARLAR", command=lambda: self._set_settings_tab("settings"),
            fg=C_PRI, bg="#1B160D", borderwidth=0, font=font_body_bold(9), cursor="hand2", padx=12, pady=4,
        )
        self._settings_tab_debug = tk.Button(
            self._settings_panel, text="DEBUG", command=lambda: self._set_settings_tab("debug"),
            fg=C_SUBTEXT, bg=C_PANEL, borderwidth=0, font=font_body_bold(9), cursor="hand2", padx=12, pady=4,
        )
        self._settings_body = tk.Frame(self._settings_panel, bg=C_CARD)
        self._debug_body = tk.Frame(self._settings_panel, bg=C_CARD)
        self._settings_status_primary = tk.Label(
            self._settings_body, text="", fg=C_TEXT, bg=C_CARD, font=font_body_bold(9), anchor="w"
        )
        self._debug_text = tk.Text(
            self._debug_body, fg=C_TEXT, bg="#080A0F", insertbackground=C_PRI,
            borderwidth=0, wrap="word", font=font_body(9), padx=8, pady=8,
            highlightthickness=1, highlightbackground=C_DIM,
        )
        self._debug_text.tag_config("info", foreground=C_TEXT)
        self._debug_text.tag_config("warn", foreground=C_GOLD)
        self._debug_text.tag_config("err",  foreground=C_RED)
        self._debug_text.configure(state="disabled")
        self._render_debug_logs()
        self._refresh_settings_status()

    def _toggle_settings_panel(self):
        self._settings_open = not self._settings_open
        self._place_layout_widgets()

    def _set_settings_tab(self, tab: str):
        self._settings_tab = "debug" if tab == "debug" else "settings"
        self._settings_tab_settings.configure(
            fg=C_PRI if self._settings_tab == "settings" else C_SUBTEXT,
            bg="#1B160D" if self._settings_tab == "settings" else C_PANEL,
        )
        self._settings_tab_debug.configure(
            fg=C_PRI if self._settings_tab == "debug" else C_SUBTEXT,
            bg="#1B160D" if self._settings_tab == "debug" else C_PANEL,
        )
        self._place_layout_widgets()

    def _build_api_button(self, parent):
        self._api_btn = tk.Button(
            parent, text="⚙ API AYARLARI", command=self._open_api_settings,
            fg=C_PRI, bg="#1B160D", activeforeground="#050608", activebackground=C_PRI,
            font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=10, pady=6,
        )

    def _build_sfx_button(self, parent):
        self._sfx_on = True
        self._sfx_btn = tk.Button(
            parent, text="♪ SFX AÇIK", command=self._toggle_sfx,
            fg=C_PRI, bg="#1B160D", activeforeground="#050608", activebackground=C_PRI,
            font=font_body_bold(9), borderwidth=0, cursor="hand2", padx=10, pady=6,
        )

    def _toggle_sfx(self):
        self._sfx_on = not self._sfx_on
        self._sfx_btn.configure(
            text="♪ SFX AÇIK" if self._sfx_on else "♪ SFX KAPALI",
            fg=C_PRI if self._sfx_on else C_SUBTEXT,
        )
        self._sync_sound_state()

    def _build_fx_slider(self, parent):
        self._volume_label = tk.Label(
            parent, text=f"FX SEVİYESİ  {int(self.sound.get_volume() * 100)}%",
            fg=C_PRI, bg=C_CARD, font=font_body_bold(9),
        )
        self._volume_scale = tk.Scale(
            parent, from_=0, to=100, orient="horizontal", length=260, showvalue=False,
            resolution=1, troughcolor="#1C1F2B", bg=C_CARD, fg=C_TEXT,
            activebackground=C_PRI, highlightthickness=0, borderwidth=0, sliderlength=16, width=8,
            command=self._on_volume_change,
        )
        self._volume_scale.set(int(self.sound.get_volume() * 100))

    def _on_volume_change(self, value):
        try:
            volume = max(0, min(100, int(float(value))))
        except (TypeError, ValueError):
            return
        self._volume_label.configure(text=f"FX SEVİYESİ  {volume}%")
        self.sound.set_volume(volume / 100.0)

    def _build_voice_selector(self, parent):
        self._voice_var = tk.StringVar(value=self._current_voice)
        self._voice_label = tk.Label(parent, text="SES TONU", fg=C_SUBTEXT, bg=C_CARD, font=font_body_bold(8))
        self._voice_menu = tk.OptionMenu(parent, self._voice_var, *VOICES, command=self._on_voice_select)
        self._voice_menu.config(
            fg=C_PRI, bg=C_PANEL, activeforeground=C_BG, activebackground=C_PRI,
            font=font_body(10), borderwidth=0, highlightthickness=1, highlightbackground=C_DIM, width=12)
        self._voice_menu["menu"].config(
            fg=C_PRI, bg=C_PANEL, font=font_body(10), activeforeground=C_BG, activebackground=C_PRI)

    def _on_voice_select(self, voice: str):
        self._current_voice = voice
        save_app_config({"voice": voice})
        if self.on_voice_change:
            threading.Thread(target=self.on_voice_change, args=(voice,), daemon=True).start()

    def _is_autostart_installed(self) -> bool:
        try:
            from make_shortcut import startup_shortcut_path
            return startup_shortcut_path().exists()
        except Exception:
            return False

    def _build_autostart_button(self, parent):
        on = self._is_autostart_installed()
        self._autostart_btn = tk.Button(
            parent,
            text=f"{'◉' if on else '○'} AÇILIŞTA BAŞLAT {'[AÇIK]' if on else '[KAPALI]'}",
            command=self._toggle_autostart,
            fg=C_GREEN if on else C_SUBTEXT, bg=C_PANEL,
            font=font_body_bold(9), borderwidth=0, cursor="hand2", pady=6,
        )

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
            text=f"{'◉' if on else '○'} AÇILIŞTA BAŞLAT {'[AÇIK]' if on else '[KAPALI]'}",
            fg=C_GREEN if on else C_SUBTEXT,
        )

    def _build_shortcut_button(self, parent):
        self._shortcut_btn = tk.Button(
            parent, text="⊞ MASAÜSTÜNE KISAYOL EKLE", command=self._create_desktop_shortcut,
            fg=C_SUBTEXT, bg=C_PANEL, font=font_body_bold(9), borderwidth=0, cursor="hand2", pady=6,
        )

    def _create_desktop_shortcut(self):
        def _run():
            try:
                from make_shortcut import create_desktop_shortcut
                create_desktop_shortcut()
                self.write_log("SYS: Masaüstü kısayolu oluşturuldu.")
                self.root.after(0, lambda: self._shortcut_btn.configure(text="✓ KISAYOL EKLENDİ", fg=C_GREEN))
            except Exception as exc:
                self.write_log(f"SYS: Kısayol hatası — {exc}")
        threading.Thread(target=_run, daemon=True).start()

    def _layout_settings_controls(self):
        inner_w = 296
        self._api_btn.place(x=0, y=4, width=142, height=32)
        self._sfx_btn.place(x=152, y=4, width=144, height=32)
        self._settings_status_primary.place(x=0, y=44, width=inner_w)
        self._volume_label.place(x=0, y=74)
        self._volume_scale.place(x=0, y=96, width=inner_w, height=26)
        self._voice_label.place(x=0, y=138)
        self._voice_menu.place(x=86, y=132, width=inner_w - 86, height=30)
        self._autostart_btn.place(x=0, y=178, width=inner_w, height=32)
        self._shortcut_btn.place(x=0, y=218, width=inner_w, height=32)

    def _refresh_settings_status(self):
        if not hasattr(self, "_settings_status_primary"):
            return
        cfg = load_app_config()
        ok = bool(str(cfg.get("gemini_api_key", "") or "").strip())
        self._settings_status_primary.configure(
            text="● Gemini API Bağlı" if ok else "○ Gemini API Eksik",
            fg=C_GREEN if ok else C_RED,
        )

    def write_debug(self, text: str, level: str = "INFO"):
        clean = " ".join(str(text or "").split())
        if clean:
            self.root.after(0, self._append_debug_entry, clean, level)

    def _append_debug_entry(self, text: str, level: str = "INFO"):
        stamp = time.strftime("%H:%M:%S")
        self._debug_entries.append((level.upper(), f"[{stamp}] {level.upper()}: {text}"))
        self._render_debug_logs()

    def _render_debug_logs(self):
        if not hasattr(self, "_debug_text"):
            return
        self._debug_text.configure(state="normal")
        self._debug_text.delete("1.0", tk.END)
        if not self._debug_entries:
            self._debug_text.insert(tk.END, "Henüz kayıtlı hata yok.\n", "info")
        else:
            for lvl, line in self._debug_entries:
                tag = "err" if lvl == "ERROR" else "warn" if lvl == "WARN" else "info"
                self._debug_text.insert(tk.END, line + "\n", tag)
        self._debug_text.see(tk.END)
        self._debug_text.configure(state="disabled")

    def _place_layout_widgets(self):
        # Üst bar butonları (sağ taraf)
        self._top_set_btn.place(x=self.W - 148, y=11, width=76, height=28)
        self._top_cam_btn.place(x=self.W - 294, y=11, width=136, height=28)
        self._top_mic_btn.place(x=self.W - 442, y=11, width=140, height=28)

        # Sol panel: Zamanlayıcı butonları & Not giriş kutusu
        timer_y = HDR_H + 340
        self._timer_frame.place(x=108, y=timer_y, width=self.LEFT_W - 124, height=82)
        notes_y = self.H - FOOTER_H - 44
        self._note_entry.place(x=22, y=notes_y, width=self.LEFT_W - 40, height=30)

        # Sağ panel: Sohbet akışı (Hava + Takvim kartlarının altında)
        chat_x = self.W - self.RIGHT_W + 14
        chat_y = HDR_H + 286
        chat_w = self.RIGHT_W - 28
        chat_h = max(140, self.H - FOOTER_H - chat_y - 16)
        self.log_frame.place(x=chat_x, y=chat_y, width=chat_w, height=chat_h)

        # Alt komut çubuğu
        bar_y = self.H - FOOTER_H + 11
        cmd_w = min(560, int(self.W * 0.42))
        cmd_x = self.FCX - cmd_w // 2
        self._input_entry.place(x=cmd_x, y=bar_y, width=cmd_w, height=34)
        self._ig_btn.place(x=18, y=bar_y + 4, width=148, height=26)
        self._shutdown_btn.place(x=self.W - 104, y=bar_y, width=88, height=34)
        self._pause_btn.place(x=self.W - 146, y=bar_y, width=34, height=34)

        # Ayarlar açılır paneli (sağ üstten aşağı)
        if self._settings_open:
            pw, ph = 320, 344
            px = self.W - pw - 16
            py = HDR_H + 8
            self._settings_panel.place(x=px, y=py, width=pw, height=ph)
            self._settings_panel.lift()
            self._settings_title.place(x=14, y=12)
            self._settings_tab_settings.place(x=14, y=42)
            self._settings_tab_debug.place(x=112, y=42)
            if self._settings_tab == "debug":
                self._settings_body.place_forget()
                self._debug_body.place(x=12, y=78, width=pw - 24, height=ph - 90)
                self._debug_text.place(x=0, y=0, width=pw - 24, height=ph - 90)
                self._debug_body.lift()
            else:
                self._debug_body.place_forget()
                self._settings_body.place(x=12, y=78, width=pw - 24, height=ph - 90)
                self._settings_body.lift()
        else:
            self._settings_panel.place_forget()

    # ── Etkileşim & Durum ────────────────────────────────────────────────────
    def _on_input_submit(self, _e=None):
        text = self._input_var.get().strip()
        if not text or text == "> KONUŞ YA DA YAZ":
            return
        if self.paused:
            self.write_log("SYS: VORION duraklatılmış durumda.")
            return
        self._input_var.set("")
        if text.lower() in ("sus", "dur", "stop", "sessiz", "kes"):
            self.write_log("SYS: ⏹ Ses kesildi.")
            if self.on_stop_command:
                threading.Thread(target=self.on_stop_command, daemon=True).start()
            return
        if self.on_text_command:
            threading.Thread(target=self.on_text_command, args=(text,), daemon=True).start()

    def _toggle_webcam_ui(self):
        if self.on_webcam_toggle:
            self.on_webcam_toggle(not self._webcam_active)

    def _toggle_mute(self):
        self.muted = not self.muted
        self._refresh_top_bar_buttons()
        self.write_log("SYS: Mikrofon kapatıldı." if self.muted else "SYS: Mikrofon açık.")
        self._sync_sound_state()

    def _on_canvas_click(self, event):
        dx = event.x - self.FCX
        dy = event.y - self.FCY
        if dx * dx + dy * dy <= (self.FACE * 0.42) ** 2:
            self._toggle_pause()

    def _toggle_pause(self):
        self.paused = not self.paused
        self._pause_btn.configure(text="▶" if self.paused else "⏸", fg=C_PRI if self.paused else C_SUBTEXT)
        if self.paused:
            self.set_state("PAUSED")
            self.write_log("SYS: VORION duraklatıldı.")
        else:
            self.set_state("THINKING")
            self.write_log("SYS: VORION devam ediyor...")
        self._sync_sound_state()
        if self.on_pause_toggle:
            threading.Thread(target=self.on_pause_toggle, args=(self.paused,), daemon=True).start()

    def _shutdown(self):
        self.sound.stop_all()
        self.root.after(200, os._exit, 0)

    def _sync_sound_state(self):
        enabled = self._sfx_on and not self.paused
        self.sound.set_enabled(enabled)
        if enabled and self._vorion_state == "THINKING":
            self.sound.start_thinking()
        if enabled != self._effects_active:
            self._effects_active = enabled
            if self.on_effects_state_change:
                threading.Thread(target=self.on_effects_state_change, args=(enabled,), daemon=True).start()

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

    def mark_user_activity(self, active: bool = True):
        self.user_speaking = active
        self._user_speaking_until = time.time() + (0.9 if active else 0.0)

    def play_success_sfx(self):
        self.root.after(0, self.sound.play_success)

    def play_error_sfx(self):
        self.root.after(0, self.sound.play_error)

    def wake_up(self):
        def _do():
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

    # ── Webcam ───────────────────────────────────────────────────────────────
    def _calc_cam_layout(self):
        center_w  = self.CENTER_X1 - self.CENTER_X0
        cam_w     = min(center_w - 40, 540)
        cam_h     = int(cam_w * 9 / 16)
        total_h   = self.CTRL_Y - HDR_H
        remaining = total_h - cam_h - 24
        new_face  = max(110, min(int(remaining * 0.72), int(center_w * 0.56), 360))
        new_cy    = HDR_H + cam_h + 14 + remaining // 2
        shift     = new_cy - self.FCY
        cam_x     = self.FCX - cam_w // 2
        cam_y     = HDR_H + 10
        return cam_w, cam_h, cam_x, cam_y, shift, new_face

    def set_webcam_active(self, active: bool):
        self._webcam_active = bool(active)
        self.root.after(0, self._refresh_top_bar_buttons)
        if active:
            _, _, _, _, shift, face = self._calc_cam_layout()
            self._cam_orb_shift_target = float(shift)
            self._cam_orb_face_target  = float(face)
            if self._cam_orb_face < 1.0:
                self._cam_orb_face = float(self.FACE)
        else:
            self._cam_orb_shift_target = 0.0
            self._cam_orb_face_target  = float(self.FACE)
            self._webcam_photo = None
            if self._cam_label is not None:
                self._cam_label.place_forget()
        self.write_log(f"SYS: Kamera {'CANLI' if active else 'KAPALI'}")

    def update_webcam_preview(self, jpeg_bytes: bytes) -> None:
        self.root.after(0, lambda: self._show_webcam_preview(jpeg_bytes))

    def _show_webcam_preview(self, jpeg_bytes: bytes) -> None:
        if not self._webcam_active:
            return
        try:
            import io
            cam_w, cam_h, cam_x, cam_y, _, _ = self._calc_cam_layout()
            img = Image.open(io.BytesIO(jpeg_bytes))
            iw, ih = img.size
            tr = cam_w / cam_h
            sr = iw / ih
            if sr > tr:
                nw = int(ih * tr)
                img = img.crop(((iw - nw) // 2, 0, (iw + nw) // 2, ih))
            else:
                nh = int(iw / tr)
                img = img.crop((0, (ih - nh) // 2, iw, (ih + nh) // 2))
            img = img.resize((cam_w, cam_h), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            if self._cam_label is None:
                self._cam_label = tk.Label(self.root, bg=C_BG, highlightthickness=1, highlightbackground=C_PRI)
            self._cam_label.configure(image=photo)
            self._webcam_photo = photo
            self._cam_label.place(x=cam_x, y=cam_y, width=cam_w, height=cam_h)
            self._cam_label.lift(self.bg)
        except Exception:
            pass

    # ── Log ──────────────────────────────────────────────────────────────────
    def write_log(self, text: str):
        self.typing_queue.append(text)
        tl = text.lower()
        if tl.startswith("siz:") or tl.startswith("you:"):
            self.mark_user_activity(True)
            self.set_state("THINKING")
        elif tl.startswith("err:") or "error" in tl:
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
            if not self.speaking:
                self.set_state("LISTENING")
            return
        self.is_typing = True
        text = self.typing_queue.popleft()
        tl   = text.lower()
        tag = "you" if tl.startswith("siz:") else "ai" if tl.startswith("vorion:") else "err" if tl.startswith("err:") else "sys"
        self.log_text.configure(state="normal")
        self._type_char(text, 0, tag)

    def _type_char(self, text, i, tag):
        if i < len(text):
            self.log_text.insert(tk.END, text[i], tag)
            self.log_text.see(tk.END)
            self.root.after(6, self._type_char, text, i + 1, tag)
        else:
            self.log_text.insert(tk.END, "\n")
            self.log_text.configure(state="disabled")
            self.root.after(18, self._start_typing)

    # ── Stats & Weather ──────────────────────────────────────────────────────
    def _update_stats(self):
        try:
            self._stats['cpu']  = psutil.cpu_percent()
            self._stats['ram']  = psutil.virtual_memory().percent
            disk_root = os.environ.get("SystemDrive", "C:") + "\\"
            self._stats['disk'] = psutil.disk_usage(disk_root).percent
            batt = psutil.sensors_battery()
            self._stats['battery'] = batt.percent if batt else 100.0
        except Exception:
            pass

    def _parse_weather_card(self, text: str) -> dict:
        if not text or "alınamadı" in text.lower() or "alınamadi" in text.lower():
            return {"city": "Izmir", "primary": "--", "details": ["Hava durumu alınamadı."]}
        prefix, _, body = text.partition(":")
        city = prefix.split(" için", 1)[0].strip().title() if " için" in prefix else "Izmir"
        details = [p.strip(" .") for p in body.split(",") if p.strip()]
        primary = details[0].replace(" derece", "°") if details else "--"
        return {"city": city, "primary": primary, "details": details[1:4] or ["Anlık veri hazır."]}

    def _kick_brief_refresh(self):
        if self._brief_refresh_busy:
            return
        self._brief_refresh_busy = True
        threading.Thread(target=self._refresh_brief_cards, daemon=True).start()

    def _refresh_brief_cards(self):
        location = str(get_app_config_value("weather_location", "Izmir") or "Izmir")
        try:
            self._weather_card = self._parse_weather_card(get_weather_summary(location))
        except Exception:
            self._weather_card = {"city": location, "primary": "--", "details": ["Hava durumu alınamadı."]}
        finally:
            self._brief_refresh_busy = False

    # ── Animasyon Döngüsü ────────────────────────────────────────────────────
    def _animate(self):
        self.tick += 1
        t, now = self.tick, time.time()

        if self.user_speaking and now > self._user_speaking_until:
            self.user_speaking = False
        if t % 75 == 0:
            threading.Thread(target=self._update_stats, daemon=True).start()
        if t % 1800 == 1:
            self._kick_brief_refresh()

        if self._timer_mode == "countdown" and now >= self._timer_end:
            self._timer_mode = "idle"
            self.play_success_sfx()
            self.write_log("SYS: ⏰ Zamanlayıcı tamamlandı!")

        if now - self.last_t > (0.12 if self.speaking else 0.45):
            if self.paused:
                self.target_scale, self.target_halo = 0.65, 10.0
            elif self.speaking:
                self.target_scale = random.uniform(0.96, 1.08)
                self.target_halo  = random.uniform(180, 250)
            elif self.user_speaking:
                self.target_scale = random.uniform(0.88, 0.96)
                self.target_halo  = random.uniform(120, 175)
            else:
                self.target_scale = random.uniform(0.76, 0.82)
                self.target_halo  = random.uniform(45, 75)
            self.last_t = now

        sp = 0.30 if self.speaking else 0.16
        self.scale  += (self.target_scale - self.scale) * sp
        self.halo_a += (self.target_halo  - self.halo_a) * sp

        _CE = 0.07
        self._cam_orb_shift += (self._cam_orb_shift_target - self._cam_orb_shift) * _CE
        self._cam_orb_face  += (self._cam_orb_face_target  - self._cam_orb_face)  * _CE
        if abs(self._cam_orb_face_target - self._cam_orb_face) < 0.5 and not self._webcam_active:
            self._cam_orb_face = self._cam_orb_face_target = 0.0

        spds = [0.0, 0.0, 0.0] if self.paused else ([1.8, -1.2, 2.5] if self.speaking else [0.5, -0.35, 0.9])
        for i, spd in enumerate(spds):
            self.rings_spin[i] = (self.rings_spin[i] + spd) % 360

        self._draw()
        self.root.after(40, self._animate)

    @staticmethod
    def _ac(r, g, b, a):
        f = max(0, min(255, int(a))) / 255.0
        return f"#{int(r*f):02x}{int(g*f):02x}{int(b*f):02x}"

    def _orb_rgb(self):
        return ORB_COLORS.get("PAUSED" if self.paused else self._vorion_state, ORB_COLORS["LISTENING"])

    # ── HUD Çizim ────────────────────────────────────────────────────────────
    def _draw(self):
        c, W, H = self.bg, self.W, self.H
        c.delete("all")

        # 1. Üst Bar
        c.create_rectangle(0, 0, W, HDR_H, fill=C_BG, outline="")
        c.create_line(0, HDR_H, W, HDR_H, fill=C_DIMMER, width=1)
        st = "PAUSED" if self.paused else self._vorion_state
        st_col = STATE_HEX_COLORS.get(st, C_PRI) if st != "PAUSED" else C_MID
        c.create_text(22, HDR_H // 2, text="VORION", fill=C_TEXT, font=font_display(13), anchor="w")
        c.create_text(112, HDR_H // 2, text=STATE_TR.get(st, st), fill=st_col, font=font_body_bold(9), anchor="w")
        c.create_text(W - 22, HDR_H // 2, text=time.strftime("%H:%M"), fill=C_TEXT, font=font_body_bold(11), anchor="e")

        # 2. Sol Sütun — Dairesel Saat + Sistem CPU + Zamanlayıcı + Notlar
        lx = 22
        # Dairesel Saat
        scx, scy, sr = lx + 64, HDR_H + 62, 46
        c.create_oval(scx - sr, scy - sr, scx + sr, scy + sr, outline=C_DIM, width=3)
        sec_ext = -(int(time.strftime("%S")) / 60.0) * 360.0
        c.create_arc(scx - sr, scy - sr, scx + sr, scy + sr, start=90, extent=sec_ext,
                     outline=C_PRI, width=3, style="arc")
        c.create_text(scx, scy, text=time.strftime("%H:%M"), fill=C_TEXT, font=font_display(14))
        c.create_text(lx, scy + 64, text="ZAMAN", fill=C_PRI, font=font_display(9), anchor="w")
        c.create_text(lx, scy + 82, text=time.strftime("%A · %d %B").upper(), fill=C_SUBTEXT, font=font_body(9), anchor="w")

        # Dairesel CPU + RAM / DİSK
        ccx, ccy, cr = lx + 34, HDR_H + 224, 30
        cpu = self._stats["cpu"]
        c.create_oval(ccx - cr, ccy - cr, ccx + cr, ccy + cr, outline=C_DIM, width=4)
        c.create_arc(ccx - cr, ccy - cr, ccx + cr, ccy + cr, start=90, extent=-(cpu / 100.0) * 360.0,
                     outline=C_PRI if cpu < 80 else C_RED, width=4, style="arc")
        c.create_text(ccx, ccy - 4, text=f"{cpu:.0f}", fill=C_TEXT, font=font_display(12))
        c.create_text(ccx, ccy + 12, text="CPU %", fill=C_SUBTEXT, font=font_body(7))
        c.create_text(lx + 86, ccy - 22, text="SİSTEM", fill=C_PRI, font=font_display(9), anchor="w")
        c.create_text(lx + 86, ccy + 0,  text=f"RAM    %{self._stats['ram']:.0f}", fill=C_TEXT, font=font_body(9), anchor="w")
        c.create_text(lx + 86, ccy + 18, text=f"DİSK   %{self._stats['disk']:.0f} dolu", fill=C_SUBTEXT, font=font_body(9), anchor="w")

        # Zamanlayıcı Dairesi
        tcx, tcy, tr = lx + 34, HDR_H + 372, 32
        c.create_text(lx + 86, HDR_H + 318, text="ZAMANLAYICI", fill=C_PRI, font=font_display(9), anchor="w")
        c.create_oval(tcx - tr, tcy - tr, tcx + tr, tcy + tr, outline=C_DIM, width=3)
        if self._timer_mode == "countdown":
            rem = max(0, int(self._timer_end - time.time()))
            m, s = divmod(rem, 60)
            t_txt, t_sub = f"{m:02d}:{s:02d}", "KALAN"
            frac = rem / max(1.0, self._timer_total)
            c.create_arc(tcx - tr, tcy - tr, tcx + tr, tcy + tr, start=90, extent=-frac * 360.0,
                         outline=C_PRI, width=3, style="arc")
        elif self._timer_mode == "stopwatch":
            el = int(time.time() - self._stopwatch_start)
            m, s = divmod(el, 60)
            t_txt, t_sub = f"{m:02d}:{s:02d}", "AKTİF"
            c.create_oval(tcx - tr, tcy - tr, tcx + tr, tcy + tr, outline=C_GREEN, width=3)
        else:
            t_txt, t_sub = "--:--", "HAZIR"
        c.create_text(tcx, tcy - 5, text=t_txt, fill=C_TEXT, font=font_body_bold(10))
        c.create_text(tcx, tcy + 12, text=t_sub, fill=C_SUBTEXT, font=font_body(7))

        # Hızlı Notlar
        ny = self.H - FOOTER_H - 160
        c.create_text(lx, ny, text="NOTLAR", fill=C_PRI, font=font_display(9), anchor="w")
        c.create_text(lx, ny + 22, text=f"{len(self._quick_notes)} NOT", fill=C_TEXT, font=font_display(12), anchor="w")
        c.create_line(lx, ny + 38, self.LEFT_W - 20, ny + 38, fill=C_DIMMER)
        for i, note in enumerate(self._quick_notes[-3:]):
            short = note if len(note) <= 34 else note[:31] + "..."
            c.create_text(lx, ny + 52 + i * 19, text=short, fill=C_SUBTEXT, font=font_body(8), anchor="w")

        # 3. Sağ Sütun — Hava + Sohbet Başlığı
        rx = self.W - self.RIGHT_W + 14
        rw = self.RIGHT_W - 28
        hy = HDR_H + 16
        c.create_rectangle(rx, hy, rx + rw, hy + 110, fill=C_CARD, outline=C_DIM, width=1)
        c.create_text(rx + 14, hy + 34, text=self._weather_card["primary"], fill=C_TEXT, font=font_display(26), anchor="w")
        c.create_text(rx + 88, hy + 28, text=self._weather_card["city"].upper(), fill=C_PRI, font=font_body_bold(10), anchor="w")
        det0 = self._weather_card["details"][0] if self._weather_card["details"] else ""
        c.create_text(rx + 88, hy + 46, text=det0[:24], fill=C_SUBTEXT, font=font_body(8), anchor="w")
        c.create_line(rx + 14, hy + 72, rx + rw - 14, hy + 72, fill=C_DIM)
        c.create_text(rx + 14, hy + 90, text=" · ".join(self._weather_card["details"][1:3])[:38],
                      fill=C_SUBTEXT, font=font_body(8), anchor="w")

        c.create_text(rx, hy + 136, text="HAVA & DURUM", fill=C_PRI, font=font_display(9), anchor="w")
        c.create_text(rx, hy + 160, text="TAKVİM & ANIMSATICILAR", fill=C_TEXT, font=font_body_bold(9), anchor="w")
        c.create_text(rx, hy + 180, text="Sesli komutla etkinlik veya hatırlatıcı ekle.", fill=C_SUBTEXT, font=font_body(8), anchor="w")
        c.create_line(rx, hy + 204, rx + rw, hy + 204, fill=C_DIMMER)
        c.create_text(rx, hy + 248, text="SOHBET AKIŞI", fill=C_PRI, font=font_display(9), anchor="w")

        # 4. Merkez Glowing Minimalist Orb
        self._draw_orb(c)

        # 5. Alt Bar Çizgisi
        c.create_line(0, H - FOOTER_H, W, H - FOOTER_H, fill=C_DIMMER, width=1)

    def _draw_orb(self, c):
        FCX = self.FCX
        FCY = self.FCY + int(self._cam_orb_shift)
        base_face = int(self._cam_orb_face) if self._cam_orb_face > 1.0 else self.FACE
        FW = int(base_face * self.scale)
        R, G, B = self._orb_rgb()
        ha = self.halo_a
        outer_r = int(FW * 0.48)

        # Yumuşak dış hale
        for i in range(9, 0, -1):
            rr = int(outer_r * (0.45 + 0.08 * i))
            c.create_oval(FCX - rr, FCY - rr, FCX + rr, FCY + rr,
                          outline=self._ac(R, G, B, int(ha * 0.09 * (10 - i))), width=4)

        # İnce dönen dış segment halkası (referans görseldeki gibi)
        r1 = int(outer_r * 0.98)
        c.create_oval(FCX - r1, FCY - r1, FCX + r1, FCY + r1, outline=C_DIM, width=1)
        c.create_arc(FCX - r1, FCY - r1, FCX + r1, FCY + r1,
                     start=self.rings_spin[0], extent=95,
                     outline=self._ac(R, G, B, 200), width=2.5, style="arc")
        r2 = int(outer_r * 0.72)
        c.create_arc(FCX - r2, FCY - r2, FCX + r2, FCY + r2,
                     start=self.rings_spin[1], extent=130,
                     outline=self._ac(R, G, B, 130), width=2, style="arc")

        # Parlak çekirdek
        core_r = int(outer_r * 0.24)
        for step in range(4, 0, -1):
            cr = int(core_r * (0.55 + 0.22 * step))
            c.create_oval(FCX - cr, FCY - cr, FCX + cr, FCY + cr,
                          fill=self._ac(R, G, B, int(255 / step)), outline="")
        c.create_oval(FCX - core_r // 2, FCY - core_r // 2, FCX + core_r // 2, FCY + core_r // 2,
                      fill="#FFF8EB", outline="")

    # ── Setup Modal ──────────────────────────────────────────────────────────
    def wait_for_api_key(self):
        while not self._api_key_ready:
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
        overlay = tk.Frame(self.root, bg="#040508")
        overlay.place(x=0, y=0, relwidth=1, relheight=1)
        self._setup_overlay = overlay

        card = tk.Frame(overlay, bg=C_CARD, highlightbackground=C_PRI, highlightthickness=1)
        card.place(relx=0.5, rely=0.5, anchor="center")
        self.setup_frame = card
        pad = tk.Frame(card, bg=C_CARD)
        pad.pack(padx=40, pady=32)

        tk.Label(pad, text=SYSTEM_NAME, fg=C_PRI, bg=C_CARD, font=font_display(22)).pack()
        tk.Label(pad, text="API AYARLARI" if edit_mode else "VORION'A HOŞ GELDİN",
                 fg=C_TEXT, bg=C_CARD, font=font_body_bold(11)).pack(pady=(4, 18))

        config = load_app_config()
        tk.Label(pad, text="GEMINI API KEY", fg=C_SUBTEXT, bg=C_CARD, font=font_body_bold(9), anchor="w").pack(fill="x")
        self.api_entry = tk.Entry(pad, width=40, fg=C_TEXT, bg="#090B10", insertbackground=C_PRI,
                                  borderwidth=0, font=font_body(12), show="*", highlightthickness=1, highlightbackground=C_DIM)
        self.api_entry.pack(fill="x", pady=(6, 14), ipady=6)
        if config.get("gemini_api_key"):
            self.api_entry.insert(0, str(config.get("gemini_api_key")))

        tk.Label(pad, text="HAVA DURUMU KONUMU", fg=C_SUBTEXT, bg=C_CARD, font=font_body_bold(9), anchor="w").pack(fill="x")
        self.weather_entry = tk.Entry(pad, width=40, fg=C_TEXT, bg="#090B10", insertbackground=C_PRI,
                                      borderwidth=0, font=font_body(12), highlightthickness=1, highlightbackground=C_DIM)
        self.weather_entry.pack(fill="x", pady=(6, 18), ipady=6)
        self.weather_entry.insert(0, str(config.get("weather_location", "") or "Izmir"))

        btns = tk.Frame(pad, bg=C_CARD)
        btns.pack(fill="x")
        tk.Button(btns, text="Kaydet ve Başla" if not edit_mode else "Kaydet",
                  command=self._save_api_key, bg=C_PRI, fg="#050608",
                  font=font_body_bold(11), borderwidth=0, pady=9, cursor="hand2").pack(side="left", fill="x", expand=True)
        if edit_mode:
            tk.Button(btns, text="Kapat", command=self._close_setup_ui, bg=C_DIM, fg=C_TEXT,
                      font=font_body_bold(11), borderwidth=0, padx=16, pady=9, cursor="hand2").pack(side="left", padx=(8, 0))

        self.api_entry.focus_set()
        self.api_entry.bind("<Return>", lambda e: self._save_api_key())

    def _save_api_key(self):
        was_ready = self._api_key_ready
        key = self.api_entry.get().strip() if self.api_entry else ""
        if not key:
            return
        loc = self.weather_entry.get().strip() if self.weather_entry else ""
        save_app_config({"gemini_api_key": key, "voice": self._current_voice, "weather_location": loc or "Izmir"})
        self._close_setup_ui()
        self._api_key_ready = True
        self._refresh_settings_status()
        self._kick_brief_refresh()
        self.write_log("SYS: API ayarları güncellendi." if was_ready else "SYS: VORION hazır. Dinliyorum...")


JarvisUI = VorionUI
