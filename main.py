#!/usr/bin/env python3
"""
VORION Windows — Gerçek zamanlı sesli yapay zeka asistanı çekirdeği
(Vorion Robotics Modern UI + Vori Masaüstü Maskotu entegreli)
"""

from __future__ import annotations

import asyncio
import datetime
import threading
import traceback
import os
import sys
import time
import re
from pathlib import Path

import pyaudio  # type: ignore[reportMissingModuleSource]
from google import genai  # type: ignore[reportMissingImports]
from google.genai import types  # type: ignore[reportMissingImports]

from app_config import get_app_config_value, save_app_config
from ui import VorionUI
from memory.memory_manager import load_memory, update_memory, delete_memory, format_memory_for_prompt
from memory.secret_memory import save_secret, get_secret, delete_secret, list_secret_keys
from actions.open_app import open_app
from actions.sys_info  import sys_info
from actions.calendar import get_calendar_events, add_calendar_event, delete_calendar_event
from actions.reminders import get_reminders, add_reminder
from actions.browser   import browser_control
from actions.shell     import shell_run
from actions.whatsapp  import send_whatsapp_message, save_whatsapp_contact
from actions.media     import control_media
from actions.weather   import get_weather_summary
from actions.screen_vision import analyze_screen
from actions.macros    import run_macro
from actions.iot_bridge import iot_control, register_iot_device, list_serial_ports
from actions.file_organizer import organize_folder_safe
from core.offline_commands import try_offline_command, parse_timer_command, parse_duration_seconds
from core.context_modes import ContextModeMonitor
from core.auto_updater import check_for_updates
from core.plugin_manager import plugin_registry
from core.task_watcher import TaskWatcher
from core.cloud_bridge import HybridCloudBridge
from core.security_crypto import generate_device_shared_secret
from core.local_rag import LocalMiniRAG
from core.clipboard_history import SmartClipboardHistory
from core.voice_profiles import get_personality_prompt_addon, set_personality_profile
from core.watchdog import StartupWatchdog
from core.qr_pairing import OneTimeQRPairing
from core.health_backup import get_system_health_report, export_encrypted_backup, import_encrypted_backup
from core.ai_router import HybridAIRouter
from core.memory_compressor import TokenCostTracker
from paths import resource_dir

try:
    from wakeup_listener import WakeGestureListener
except Exception:
    WakeGestureListener = None

try:
    from mascot_overlay import MascotOverlay
except Exception:
    MascotOverlay = None

BASE_DIR    = resource_dir()
PROMPT_PATH = BASE_DIR / "core" / "prompt.txt"


class WebcamStreamer:
    JPEG_QUALITY = 72
    MAX_DIM      = 640
    WARMUP       = 6

    def __init__(self):
        self._latest: bytes | None = None
        self._lock   = threading.Lock()
        self._active = False
        self._thread: threading.Thread | None = None

    @property
    def is_active(self) -> bool:
        return self._active

    def get_latest_frame(self) -> bytes | None:
        with self._lock:
            return self._latest

    def start(self) -> str:
        with self._lock:
            if self._active:
                return "already_active"
            self._active = True
            self._latest = None
        t = threading.Thread(target=self._run, daemon=True)
        self._thread = t
        t.start()
        return "ok"

    def stop(self):
        with self._lock:
            self._active = False
            self._latest = None

    def _run(self):
        try:
            import cv2
        except ImportError:
            print("[Webcam] opencv-python yüklü değil.")
            with self._lock:
                self._active = False
            return

        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            print("[Webcam] Kamera açılamadı.")
            with self._lock:
                self._active = False
            return

        for _ in range(self.WARMUP):
            cap.read()

        enc_params = [cv2.IMWRITE_JPEG_QUALITY, self.JPEG_QUALITY]
        try:
            while True:
                with self._lock:
                    if not self._active:
                        break
                ret, frame = cap.read()
                if not ret:
                    break
                h, w = frame.shape[:2]
                if max(h, w) > self.MAX_DIM:
                    s = self.MAX_DIM / max(h, w)
                    frame = cv2.resize(frame, (int(w * s), int(h * s)))
                frame = cv2.flip(frame, 1)
                ok, buf = cv2.imencode(".jpg", frame, enc_params)
                if ok:
                    with self._lock:
                        self._latest = buf.tobytes()
                time.sleep(0.03)
        finally:
            cap.release()
            with self._lock:
                self._active = False
                self._latest = None


CONTROL_TOKEN_RE = re.compile(r"<ctrl\d+>", re.IGNORECASE)
LIVE_MODEL       = "models/gemini-2.5-flash-native-audio-latest"

FORMAT           = pyaudio.paInt16
CHANNELS         = 1
SEND_SAMPLE_RATE = 16000
RECV_SAMPLE_RATE = 24000
CHUNK_SIZE       = 1024
try:
    pya = pyaudio.PyAudio()
except Exception as _pya_exc:
    print(f"[VORION] PyAudio başlatılamadı (yazılı mod aktif kalacak): {_pya_exc}")
    pya = None

from tool_defs import TOOL_DECLARATIONS


def get_api_key() -> str:
    return str(get_app_config_value("gemini_api_key", "") or "")


def load_system_prompt() -> str:
    try:
        raw = PROMPT_PATH.read_text(encoding="utf-8")
        # Prompt içindeki eski marka adını da otomatik VORION yap
        base = raw.replace("J.A.R.V.I.S", "VORION").replace("JARVIS", "VORION").replace("Jarvis", "Vorion")
    except Exception:
        base = (
            "Sen VORION'sun — Vorion Robotics tarafından geliştirilen Windows kişisel AI asistanı. "
            "Türkçe konuş. Kısa ve net yanıtlar ver. "
            "Araçları kullanarak görevleri tamamla, asla taklit etme."
        )
    try:
        from services import calendar_service
        acad = calendar_service.format_academic_context_for_prompt()
        if acad:
            base = base + "\n\n[AKADEMİK PROFİL, DERS PROGRAMI & GOOGLE TAKVİM]\n" + acad
    except Exception:
        pass
    try:
        from services.expert_modes import build_dynamic_system_prompt
        return build_dynamic_system_prompt(base_prompt=base)
    except Exception:
        return base


class VorionLive:
    def __init__(self, ui: VorionUI, mascot=None, voice_override: str | None = None, companion_mode: bool = False):
        self.ui             = ui
        self.mascot         = mascot
        self._voice_override = voice_override
        self._companion_mode = bool(companion_mode)
        self.session        = None
        self.audio_in_queue = None
        self.out_queue      = None
        self._loop          = None
        self._is_speaking   = False
        self._speaking_lock = threading.Lock()
        self._last_ai_turn_ts = 0.0
        self._music_proc    = None
        self._webcam_streamer = WebcamStreamer()

        self.ui.on_text_command         = self._on_text_command
        self.ui.on_speak_vorion         = self.speak_as_vorion
        self.ui.on_pause_toggle         = self._on_pause_toggle
        self._last_youtube_url          = ""
        self._awaiting_youtube_download = False
        self.ui.on_effects_state_change = self._on_effects_state_change
        self.ui.on_webcam_toggle        = self._on_webcam_toggle_ui
        self.ui.on_timer_finished       = self._on_timer_finished
        self.ui.on_mascot_reading_toggle = lambda on: (self.mascot.set_focus_reading_enabled(on) if self.mascot else None)
        self.ui.on_mascot_visibility_toggle = lambda on: (self.mascot.set_visible(on) if self.mascot else None)
        if self.mascot and not bool(get_app_config_value("mascot_enabled", True)):
            self.mascot.set_visible(False)
        def _on_focus_toggle(on: bool):
            self.ui.set_state("FOCUS" if on else "LISTENING")
            if self.mascot is not None:
                self.mascot.set_focus_lock(
                    bool(on),
                    "📖 Odaklanma modu aktif — sessizce kitabımı okuyorum!" if on else "Dinliyorum!",
                )
        self.ui.on_focus_mode_toggle    = _on_focus_toggle
        self._paused                    = False

        # Mobil PWA & Uzaktan Tünel Sunucusu
        from remote_server import VorionRemoteServer, _get_active_window_title, _lock_workstation, _sleep_workstation
        self._remote_server = VorionRemoteServer(port=8765)
        self._remote_server.on_command       = self._on_text_command
        self._remote_server.get_ui_state     = lambda: self.ui._vorion_state
        self._remote_server.on_status_change = self.ui.update_remote_info
        def _on_remote_file_received(info: dict):
            fn = info.get("filename", "dosya")
            self.ui.write_log(f"SYS: 📁 Telefondan dosya alındı: {fn} (İndirilenler\\VORION_Gelen)")
            self._mascot_say(f"📁 Telefondan dosya geldi: {fn}", duration_ms=5500)
            self.ui.play_success_sfx()
        self._remote_server.on_file_received = _on_remote_file_received
        def _on_phone_paired(info: dict):
            self.ui.write_log("SYS: 📱 Telefon QR kodu ile başarıyla bağlandı!")
            self._mascot_say("📱 Telefon bağlandı!", duration_ms=4500)
            self.ui.play_success_sfx()
            fn_qr = getattr(self.ui, "notify_qr_paired", None)
            if callable(fn_qr):
                fn_qr()
        self._remote_server.on_pair_claimed  = _on_phone_paired
        self.ui.on_log_mirror                = self._remote_server.push_log
        self.ui.on_remote_toggle             = self._on_remote_toggle
        self.ui.on_remote_save_account       = self._remote_server.set_credentials
        self.ui.on_remote_forgot_password    = self._remote_server.request_password_reset
        self.ui.on_remote_reset_password     = self._remote_server.verify_reset_and_change_password
        self.ui.on_remote_change_password    = self._remote_server.change_current_password
        def _generate_pair_qr():
            if not self._remote_server._running:
                self._remote_server.start(with_tunnel=True)
            return self._remote_server.create_pair_uri()
        self.ui.on_generate_pair_qr          = _generate_pair_qr
        self.ui.update_remote_info(self._remote_server.get_info())
        # İnternet bağlı olduğu sürece telefonun PC'ye erişip ekranı kontrol edebilmesi / kapatabilmesi için otomatik başlat
        if self._remote_server.has_credentials() and get_app_config_value("auto_start_remote_server", True):
            threading.Thread(
                target=lambda: self._remote_server.start(with_tunnel=True),
                daemon=True,
                name="vorion-auto-remote",
            ).start()

        # v3.6: Güncelleme Sonrası Farklılıklar Anlatımı + Periyodik GitHub Güncelleme Bildirimi + Proaktif Günlük Özet
        def _startup_v250_checks():
            # 1) Yeni sürümden hemen sonra açıldıysa önceki sürümden farklılıkları göster & sesli anlat!
            try:
                from core import auto_updater
                diff = auto_updater.consume_post_update_diff()
                if diff and diff.get("ok"):
                    fn_diff = getattr(self.ui, "show_post_update_whats_new", None)
                    if callable(fn_diff):
                        fn_diff(diff)
                    time.sleep(3.5)
                    self.speak_as_vorion(diff.get("spoken_summary", ""))
            except Exception:
                pass
            # 2) Proaktif Günlük Özet
            try:
                time.sleep(4.0)
                if get_app_config_value("morning_brief_enabled", True):
                    from services import morning_brief
                    brief = morning_brief.build_morning_brief()
                    if brief.get("ok"):
                        fn = getattr(self.ui, "show_morning_brief", None)
                        if callable(fn):
                            fn(brief)
            except Exception:
                pass
            # 3) GitHub'dan yeni güncelleme kontrolü (başlangıçta + her 30 dakikada bir)
            notified_ver = ""
            while True:
                try:
                    from services import update_checker
                    from core.auto_updater import CURRENT_VERSION
                    info = update_checker.check_latest(CURRENT_VERSION)
                    latest_v = str(info.get("latest") or "")
                    if info.get("ok") and info.get("update_available") and latest_v != notified_ver:
                        notified_ver = latest_v
                        fn = getattr(self.ui, "show_update_banner", None)
                        if callable(fn):
                            fn(info)
                        self._mascot_say(f"✨ Yeni sürüm v{latest_v} çıktı! Güncelleyelim mi?", duration_ms=7000)
                except Exception:
                    pass
                time.sleep(1800)
        threading.Thread(target=_startup_v250_checks, daemon=True, name="vorion-startup-checks").start()

        # Watchdog (Ardışık 2 çökmede Güvenli Mod), Hibrit AI Router, QR Eşleştirme ve Gecikmeli Yükleme
        self._lock_fn = _lock_workstation
        self._sleep_fn = _sleep_workstation
        self._watchdog = StartupWatchdog()
        safe_mode, wd_msg = self._watchdog.begin_startup()
        if safe_mode:
            self.ui.write_log(f"SYS: 🛡️ {wd_msg}")
        self._qr_pairing = OneTimeQRPairing()
        self._ai_router = HybridAIRouter()
        self._token_tracker = TokenCostTracker()

        self.ui.on_emergency_rotate = lambda: self._cloud_bridge.emergency_revoke_and_rotate_secret(self._remote_server)
        self.ui.on_create_qr_pairing = lambda: self._qr_pairing.create_pairing_bundle(
            device_shared_secret=self._cloud_bridge._get_shared_secret() or generate_device_shared_secret(),
            username=self._remote_server.username,
            firebase_db_url=self._cloud_bridge.db_url,
            owner_uid=self._cloud_bridge.owner_uid,
        )
        self.ui.on_get_health_report = lambda: get_system_health_report(
            cloud_bridge=self._cloud_bridge,
            plugin_registry=plugin_registry,
            watchdog=self._watchdog,
            ai_router=self._ai_router,
        )
        self.ui.on_export_backup = lambda dst, pw: export_encrypted_backup(dst, pw)
        self.ui.on_import_backup = lambda src, pw: import_encrypted_backup(src, pw)[:2]
        self.ui.on_palette_command = self._handle_palette_command

        def _lazy_init_background():
            try:
                plugin_registry.load_all(
                    safe_mode=safe_mode,
                    disabled_plugins=self._watchdog.disabled_plugins,
                    watchdog=self._watchdog,
                )
            except Exception:
                pass
            try:
                self._watchdog.mark_boot_healthy()
            except Exception:
                pass

        threading.Thread(target=_lazy_init_background, daemon=True, name="LazyInit").start()

        def _on_task_done(title: str, body: str):
            from services.focus_guard import FOCUS_GUARD
            self.ui.write_log(f"SYS: ✅ {title} — {body}")
            if not FOCUS_GUARD.is_active:
                self._mascot_say(f"{title}! {body}", duration_ms=6500)
                self.ui.play_success_sfx()
                self._remote_server.push_notification(title, body)

        self._task_watcher = TaskWatcher(on_complete=_on_task_done)

        def _on_context_mode(mode: str, win_title: str):
            from services.focus_guard import FOCUS_GUARD
            focus_pinned = (
                bool(getattr(self.ui, "_manual_focus_on", False))
                or bool(getattr(self.ui, "_pomodoro_active", False))
                or FOCUS_GUARD.is_active
            )
            if focus_pinned:
                if self.mascot is not None:
                    self.mascot.set_focus_lock(True)
                return
            if mode == "GAMING":
                self.ui.sound.set_enabled(False)
                if self.mascot is not None:
                    self.mascot.set_state("GAMING", "🎮 Oyun Modu aktif — bildirimler sessiz.")
                self.ui.write_log(f"SYS: 🎮 Oyun Modu otomatik etkinleştirildi ({win_title[:36]}).")
            elif mode == "FOCUS":
                if self.mascot is not None:
                    self.mascot.set_state("FOCUS", "🎯 Odak Modu aktif.")
            else:
                if self.ui._sfx_on and not self._paused:
                    self.ui.sound.set_enabled(True)
                if self.mascot is not None and not self._paused:
                    self.mascot.set_state("LISTENING")

        self._context_monitor = ContextModeMonitor(
            get_window_title=_get_active_window_title,
            on_mode_change=_on_context_mode,
        )
        self._context_monitor.start()

        # Zero-Trust Hibrit Bulut Köprüsü (Firebase RTDB: pending_on_boot + live)
        self._cloud_bridge = HybridCloudBridge(on_log=self.ui.write_log)
        if self._cloud_bridge.start():
            self.ui.write_log("SYS: ☁️ Zero-Trust Hibrit Bulut Köprüsü aktif (pending_on_boot + canlı dinleme).")

        # Yerel Belge Asistanı (Mini RAG) ve Hassas Veri Filtreli Pano Geçmişi
        self._local_rag = LocalMiniRAG()
        self._clipboard_history = SmartClipboardHistory(maxlen=20, filter_sensitive=True)
        self._clipboard_history.start()

        def _bg_update_check():
            try:
                info = check_for_updates()
                if info.get("available"):
                    self.ui.write_log(
                        f"SYS: ⬆️ Yeni V.O.R.I.O.N sürümü mevcut: v{info['latest']} "
                        f"({info.get('release_url', '')})"
                    )
            except Exception:
                pass
        threading.Thread(target=_bg_update_check, daemon=True).start()

    def _on_remote_toggle(self, enable: bool):
        if enable:
            if not self._remote_server.has_credentials():
                self.ui.write_log("SYS: Mobil erişim için önce Ayarlar'dan Kullanıcı Adı ve Şifre belirleyin.")
                self.ui.update_remote_info(self._remote_server.get_info())
                return
            self._remote_server.start(with_tunnel=True)
            self.ui.write_log("SYS: Mobil uzaktan erişim başlatılıyor...")
        else:
            self._remote_server.stop()
            self.ui.write_log("SYS: Mobil uzaktan erişim durduruldu.")

    def _set_ui_and_mascot_state(self, state: str, message: str = ""):
        self.ui.set_state(state)
        if self.mascot is not None:
            self.mascot.set_state(state, message)

    def _mascot_say(self, text: str, duration_ms: int = 4500):
        if self.mascot is not None and text:
            self.mascot.say(text, duration_ms=duration_ms)

    def _on_pause_toggle(self, paused: bool):
        self._paused = paused
        if paused:
            self._stop_music()
            if self.mascot is not None:
                self.mascot.set_state("IDLE", "Duraklatıldı.")
        else:
            if self.mascot is not None:
                self.mascot.set_state("LISTENING", "Tekrar dinliyorum.")

    def _on_effects_state_change(self, enabled: bool):
        if not enabled:
            self._stop_music()

    def _on_webcam_toggle_ui(self, activate: bool):
        if activate:
            status = self._webcam_streamer.start()
            self.ui.set_webcam_active(status == "ok" or status == "already_active")
        else:
            self._webcam_streamer.stop()
            self.ui.set_webcam_active(False)

    def _focus_ui_section_for_tool(self, tool_name: str, args: dict):
        if tool_name == "sys_info":
            query = str(args.get("query", "")).strip().lower()
            if query in {"time", "saat", "zaman", "date", "tarih"}:
                self.ui.focus_panel("time", duration_ms=5200)
            else:
                self.ui.focus_panel("system", duration_ms=5200)
        elif tool_name in ("get_weather", "set_weather_location"):
            self.ui.focus_panel("weather", duration_ms=5600)

    def _handle_palette_command(self, text: str):
        raw = (text or "").strip()
        if not raw:
            return
        low = raw.lower()
        if low.startswith("/makro "):
            res = run_macro(raw[7:].strip()) or "Makro bulunamadı."
            self.ui.write_log(f"VORION (Palet): {res}")
            return
        if low.startswith("/rag "):
            res = self._local_rag.answer_query(raw[5:].strip())
            self.ui.write_log(f"VORION (Mini RAG): {res}")
            return
        if low.startswith("/pano"):
            kw = raw[5:].strip()
            hit = self._clipboard_history.find_latest("any", kw)
            self.ui.write_log(f"VORION (Pano): {hit or 'Kayıt bulunamadı.'}")
            return
        if low.startswith("/iot "):
            parts = raw[5:].strip().split(" ", 1)
            res = iot_control(parts[0], parts[1] if len(parts) > 1 else "STATUS")
            self.ui.write_log(f"VORION (IoT): {res}")
            return
        if low.startswith("/saglik"):
            self.ui._click_health_report()
            return
        self._on_text_command(raw)

    def _on_timer_finished(self, label: str = ""):
        msg = f"Süre bitti! ({label})" if label else "Süre bitti!"
        self._mascot_say(f"⏰ {msg}", duration_ms=7000)
        try:
            self._remote_server.push_notification("⏰ Süre Bitti!", msg)
        except Exception:
            pass
        # Canlı oturum açıksa alarm melodisinin hemen ardından sesli olarak da "Süre bitti" bildir
        if self._loop and self.session and not self._paused:
            def _announce():
                time.sleep(1.3)
                if not self._loop or not self.session or self._paused:
                    return
                cue = (
                    f"[SİSTEM ZAMANLAYICI BİLDİRİMİ] Kurulan zamanlayıcının süresi az önce doldu"
                    f"{f' ({label})' if label else ''}. "
                    f"Kullanıcıya sadece çok kısa ve net bir şekilde 'Süre bitti!' diyerek sesli haber ver."
                )
                try:
                    asyncio.run_coroutine_threadsafe(
                        self.session.send_client_content(
                            turns={"role": "user", "parts": [{"text": cue}]},
                            turn_complete=True,
                        ),
                        self._loop,
                    )
                except Exception:
                    pass
            threading.Thread(target=_announce, daemon=True).start()

    def speak_as_vorion(self, text: str, rate: float = 1.0) -> bool:
        """V.O.R.I.O.N'un kendi orijinal ses motoru ve ses profiliyle (Gemini Live) Türkçe seslendirme."""
        clean = " ".join(str(text or "").replace("*", " ").replace("#", " ").replace("`", " ").split()).strip()
        if not clean:
            return False
        if self._loop and self.session and not self._paused:
            speed_note = (
                "Biraz hızlı ve akıcı bir tempoyla" if rate >= 1.8
                else ("Akıcı ve hafif hızlı bir tempoyla" if rate >= 1.4 else "Doğal ve akıcı bir tempoyla")
            )
            cue = (
                f"[SESLİ OKUMA GÖREVİ — SADECE TÜRKÇE] {speed_note} yalnızca aşağıdaki Türkçe metni "
                f"kendi V.O.R.I.O.N sesinle seslendir. Ekstra yorum veya İngilizce kelime ekleme:\n\n{clean[:1400]}"
            )
            try:
                asyncio.run_coroutine_threadsafe(
                    self.session.send_client_content(
                        turns={"parts": [{"text": cue}]},
                        turn_complete=True,
                    ),
                    self._loop,
                )
                return True
            except Exception:
                pass
        return False

    def _on_text_command(self, text: str, attachments: list | None = None, skip_user_echo: bool = False):
        if self._paused:
            return
        if not skip_user_echo:
            self.ui.write_log(f"Siz: {text}")

        _act_show = getattr(self.ui, "show_ai_activity", None)
        _act_hide = getattr(self.ui, "hide_ai_activity", None)

        # Sohbete eklenen resim / PDF / belge analizi (Gemini Vision & Native PDF)
        if attachments:
            has_img = any(str(a.get("kind") or "") == "image" for a in attachments)
            has_pdf = any(str(a.get("name") or "").lower().endswith(".pdf") for a in attachments)
            status_lbl = (
                "Görsel analiz ediliyor..." if has_img
                else ("PDF belgesi okunuyor..." if has_pdf else "Dosya inceleniyor...")
            )
            if callable(_act_show):
                _act_show(status_lbl)
            try:
                from services import gemini_extended
                res = gemini_extended.gemini_chat_multimodal(
                    text,
                    attachments,
                    system_instruction=load_system_prompt(),
                )
                if res.get("ok") and res.get("reply"):
                    reply_txt = str(res["reply"]).strip()
                    self._last_ai_turn_ts = time.monotonic()
                    self.ui.write_log(f"VORION: {reply_txt}")
                    self._mascot_say(reply_txt[:140], duration_ms=5500)
                else:
                    err_m = str(res.get("error") or "Görsel/belge analiz edilemedi.")
                    self.ui.write_log(f"ERR: {err_m}")
            except Exception as exc:
                self.ui.write_log(f"ERR: Dosya analiz hatası: {exc}")
            finally:
                if callable(_act_hide):
                    _act_hide()
            return

        if callable(_act_show):
            _act_show("Düşünüyor...")

        # Son paylaşılan YouTube linkini bağlamda hatırla
        detected_yt_url = ""
        try:
            from services import url_analyzer
            for u in url_analyzer.detect_urls(text):
                if u.get("kind") == "youtube":
                    detected_yt_url = u["url"]
                    self._last_youtube_url = detected_yt_url
                    break
        except Exception:
            pass

        # Önceki turda kullanıcı "YouTube videosu indir" dediyse ve şimdi linki yapıştırdıysa doğrudan indirme kartını aç!
        low_tr = text.lower()
        wants_yt_dl = (
            any(k in low_tr for k in ("videoyu indir", "video indir", "videosu indir", "videosunu indir", "bunu indir", "mp3 indir", "mp4 indir", "youtube indir", "youtube'dan indir"))
            or ("indir" in low_tr and ("youtube" in low_tr or "youtu.be" in low_tr or bool(detected_yt_url) or bool(self._last_youtube_url)))
            or (self._awaiting_youtube_download and bool(detected_yt_url))
        )
        if wants_yt_dl:
            target_url = detected_yt_url or self._last_youtube_url
            if target_url:
                self._awaiting_youtube_download = False
                if callable(_act_hide):
                    _act_hide()
                fn = getattr(self.ui, "show_youtube_download_card", None)
                if callable(fn):
                    fn(target_url)
                    return
            else:
                self._awaiting_youtube_download = True
                if callable(_act_hide):
                    _act_hide()
                ask_msg = "İndirmek istediğin YouTube video linkini sohbete yapıştır, hemen MP4 veya MP3 olarak indireyim."
                self.ui.write_log(f"VORION: {ask_msg}")
                self.speak_as_vorion(ask_msg)
                return

        # Steam'den oyun güncelleme ("Steam'den Rob Run'ı güncelle", "Rob Run güncelle")
        steam_upd_m = re.search(
            r"(?:steam(?:'?den|den)?\s+)?([a-zçğıöşü0-9\s\.\-'’]{2,40}?)\s+(?:güncelle|guncelle|update)",
            low_tr.strip(),
        )
        if steam_upd_m and any(k in low_tr for k in ("steam", "oyun", "rob run", "cs2", "rocket", "euro truck", "ranch", "dying light")):
            game_q = steam_upd_m.group(1).strip()
            game_q = re.sub(r"^(?:steam(?:'?den|den)?\s+)", "", game_q).strip()
            if game_q:
                from services import steam_manager
                r = steam_manager.update_steam_game(game_q)
                msg = r.get("message", "Steam güncelleme komutu gönderildi.")
                self.ui.write_log(f"VORION: {msg}")
                self.speak_as_vorion(msg)
                return

        # Şifresiz / Keychain'siz Gmail mesaj gönderme ("gmail'den ...'a mesaj/mail at")
        if ("gmail" in low_tr or "e-posta" in low_tr or "mail" in low_tr) and any(
            k in low_tr for k in ("at", "gönder", "gonder", "yaz", "mesaj")
        ):
            from actions import gmail_send
            to_m = re.search(r"([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})", text)
            to_addr = to_m.group(1) if to_m else ""
            r = gmail_send.open_gmail_compose(to=to_addr, subject="", body="")
            msg = r.get("message", "Gmail mesaj ekranı açıldı.")
            self.ui.write_log(f"VORION: {msg}")
            self.speak_as_vorion(msg)
            return

        # Ayrıntılı kamera cisim tanıma ("elimdeki ne", "bu ne", "kamerada ne görüyorsun")
        if any(k in low_tr for k in ("elimdeki ne", "ne tutuyorum", "kameraya bak", "kamerada ne var", "kamerada ne görüyorsun", "kamerada ne goruyorsun", "gösterdiğim ne", "gosterdigim ne")):
            from actions import webcam_vision
            jpg = self._webcam_streamer.get_latest_frame() if self._webcam_streamer.is_active else None
            if jpg:
                reply = webcam_vision.analyze_jpeg_bytes(jpg, question=text)
            else:
                reply = webcam_vision.analyze_webcam(question=text)
            self.ui.write_log(f"VORION: 📷 {reply}")
            self._mascot_say(reply[:140], duration_ms=5000)
            self.speak_as_vorion(reply)
            return

        # "Steami aç / Steam'i aç / Steam ı aç" gibi doğrudan uygulama açma komutlarını anında çalıştır
        app_m = re.match(r"^([a-zçğıöşü0-9\s\.\-'’]{2,36})\s+(aç|ac|başlat|baslat)$", low_tr.strip())
        if app_m:
            cand = app_m.group(1).strip()
            if cand not in ("sesi", "mikrofonu", "kamerayı", "ekranı", "pomodoro", "kronometre") and not any(
                w in cand for w in ("dakika", "dk", "saniye", "saat", "zamanlayıcı", "modunu", "rutinini")
            ):
                from actions.open_app import open_app, _strip_turkish_accusative, APP_ALIASES
                norm = _strip_turkish_accusative(cand)
                if norm in APP_ALIASES or norm == "steam":
                    reply = open_app(cand)
                    self.ui.write_log(f"VORION: {reply}")
                    self._mascot_say(reply, duration_ms=4500)
                    self.speak_as_vorion(reply)
                    return

        # Yazılı zamanlayıcı / kronometre / esnek Pomodoro komutlarını anında VORION arayüzünde çalıştır
        parsed_timer = parse_timer_command(text)
        if parsed_timer:
            act, secs, lbl = parsed_timer
            reply = self.ui.start_timer_from_tool(duration_seconds=secs, label=lbl, action=act)
            self.ui.write_log(f"VORION: {reply}")
            self._mascot_say(reply, duration_ms=4500)
            self.speak_as_vorion(reply)
            return

        # Hızlı Harcama & Abonelik komutları (Şifreli Kasa)
        try:
            from services import finance_tracker
            fin = finance_tracker.parse_finance_command(text)
            if fin and fin.get("ok"):
                self.ui.write_log(f"VORION: {fin['message']}")
                self.speak_as_vorion(fin["message"])
                return
            if any(k in low_tr for k in ("aylık harcama", "bu ay ne kadar harcadım", "harcama özeti")):
                s = finance_tracker.monthly_summary()
                reply = f"Bu ay ({s['month']}) toplam {s['total']:g} TL ({s['count']} kayıt) harcaman var."
                self.ui.write_log(f"VORION: 💳 {reply}")
                self.speak_as_vorion(reply)
                return
        except Exception:
            pass

        # Çalışma Düzeni / Pencere Yerleşimi & "Bugün ne değiştirdim?" (git diff)
        if any(k in low_tr for k in ("çalışma düzenini kur", "calisma duzenini kur", "pencereleri düzenle")):
            from services import workspaces
            r = workspaces.arrange_workspace_windows("split")
            msg = r.get("message", "Pencere düzeni uygulandı.")
            self.ui.write_log(f"VORION: {msg}")
            self.speak_as_vorion(msg)
            return
        if any(k in low_tr for k in ("bugün ne değiştirdim", "bugun ne degistirdim", "git diff özet")):
            from services import dev_github_tracker
            r = dev_github_tracker.summarize_local_git_diff(".")
            msg = r.get("summary", "") + (f"\nÖnerilen commit: `{r.get('suggested_commit')}`" if r.get("suggested_commit") else "")
            self.ui.write_log(f"VORION: 💻 {msg}")
            return
        if not self._loop or not self.session:
            # 1. Çevrimdışı (Offline) yerel komut motoru
            offline_reply = try_offline_command(
                text,
                run_macro_fn=run_macro,
                lock_fn=self._lock_fn,
                sleep_fn=self._sleep_fn,
                timer_fn=self.ui.start_timer_from_tool,
            )
            if offline_reply:
                self.ui.write_log(f"VORION (Çevrimdışı): {offline_reply}")
                self._mascot_say(offline_reply, duration_ms=4500)
                return
            if self._reply_via_rest_fallback(text):
                return
            # 3. Çevrimdışı Yerel LLM (Ollama + Mini RAG)
            try:
                from services import ollama_client
                ol = ollama_client.ask_ollama_with_rag(text)
                if ol.get("ok") and ol.get("reply"):
                    cites = ol.get("citations") or []
                    suffix = f"\n\n📚 Kaynaklar: {', '.join(cites)}" if cites else ""
                    self.ui.write_log(f"VORION (Yerel Ollama · {ol.get('model', 'local')}): {ol['reply']}{suffix}")
                    self._mascot_say(ol["reply"][:140], duration_ms=4500)
                    return
            except Exception:
                pass
            self.ui.write_log("ERR: Gemini API anahtarı eksik veya bağlantı kurulamadı (Ayarlar'dan API anahtarını kontrol et).")
            return

        sent_at = time.monotonic()
        try:
            fut = asyncio.run_coroutine_threadsafe(
                self.session.send_client_content(
                    turns={"role": "user", "parts": [{"text": text}]},
                    turn_complete=True,
                ),
                self._loop,
            )
            fut.result(timeout=4.0)
        except Exception:
            if self._reply_via_rest_fallback(text):
                return
            self.ui.write_log("ERR: Gemini bağlantısı yanıt vermedi — internetini ve API anahtarını kontrol et.")
            return

        # Yanıt bekçisi: Canlı ses oturumu 3.0 saniye içinde yanıt üretmezse hızlı REST yedeği anında devreye girer
        def _reply_watchdog():
            time.sleep(3.0)
            if self._paused:
                return
            if self._last_ai_turn_ts < sent_at:
                self._reply_via_rest_fallback(text, speak_via_live=True)
        threading.Thread(target=_reply_watchdog, daemon=True, name="vorion-reply-watchdog").start()

    def _reply_via_rest_fallback(self, text: str, speak_via_live: bool = False) -> bool:
        """Gemini Live sessiz kaldığında veya kapalıyken soruyu REST Gemini ile kesin yanıtlar ve seslendirir."""
        try:
            from services import gemini_extended
            if not get_api_key():
                return False
            g_res = gemini_extended.gemini_chat_extended(
                text,
                system_instruction=load_system_prompt(),
            )
            if g_res.get("ok") and g_res.get("reply"):
                reply_txt = str(g_res["reply"]).strip()
                self._last_ai_turn_ts = time.monotonic()
                self.ui.write_log(f"VORION: {reply_txt}")
                self._mascot_say(reply_txt[:140], duration_ms=5500)
                spoken = False
                if speak_via_live:
                    spoken = self.speak_as_vorion(reply_txt)
                if not spoken:
                    try:
                        from actions import tts as local_tts
                        if hasattr(local_tts, "speak_async"):
                            local_tts.speak_async(reply_txt)
                        elif hasattr(local_tts, "speak"):
                            threading.Thread(target=local_tts.speak, args=(reply_txt,), daemon=True).start()
                    except Exception:
                        pass
                return True
        except Exception:
            pass
        return False

    def _stop_music(self):
        proc = self._music_proc
        if proc and proc.poll() is None:
            try:
                proc.terminate()
            except Exception:
                pass
        self._music_proc = None

    def set_speaking(self, value: bool):
        with self._speaking_lock:
            self._is_speaking = value
        if value:
            self._set_ui_and_mascot_state("SPEAKING")
        else:
            self._set_ui_and_mascot_state("LISTENING")

    def speak_error(self, tool_name: str, error: str):
        short = str(error)[:120]
        self.ui.write_log(f"ERR: {tool_name} — {short}")
        self.ui.write_debug(f"{tool_name}: {short}", level="ERROR")
        self._set_ui_and_mascot_state("ERROR", f"Hata: {tool_name}")

    @staticmethod
    def _result_looks_like_error(result) -> bool:
        text = str(result or "").strip().lower()
        if not text:
            return False
        if text.startswith("[aktif pencere:"):
            return False
        error_markers = (
            "hata:", "error:", "alinamadi", "alınamadı", "bulunamadi", "bulunamadı",
            "acilamadi", "açılamadı", "tamamlanamadi", "tamamlanamadı",
            "gecersiz", "geçersiz", "izin gerekiyor", "izin gerekli",
            "gerekli.", "başarısız oldu", "basarisiz oldu",
        )
        return any(marker in text for marker in error_markers)

    @staticmethod
    def _should_play_success_sfx(tool_name: str, args: dict, result) -> bool:
        if tool_name in {"open_app", "add_calendar_event", "add_reminder", "delete_calendar_event", "remove_calendar_event", "set_timer"}:
            return True
        if tool_name == "send_whatsapp_message":
            text = str(result or "").lower()
            if bool(args.get("send_now", False)):
                return "gönderildi" in text or "gonderildi" in text
        return False

    @staticmethod
    def _clean_transcript_text(text: str) -> tuple[str, bool]:
        raw = str(text or "")
        had_noise = False
        if CONTROL_TOKEN_RE.search(raw):
            had_noise = True
            raw = CONTROL_TOKEN_RE.sub(" ", raw)
        cleaned = [ch for ch in raw if ch in "\n\r\t" or ord(ch) >= 32]
        if len(cleaned) != len(raw):
            had_noise = True
        return " ".join("".join(cleaned).split()).strip(), had_noise

    @staticmethod
    def _build_input_transcription_config():
        # NOT: language_codes parametresi yalnizca Enterprise Agent Platform
        # modunda destekleniyor. API anahtariyla (Gemini Developer API)
        # baglanirken sunucu bunu reddeder ve "bağlanamıyor" hatasi verir.
        # Dil otomatik algilanir; Turkce icin sistem promptu yeterli.
        return types.AudioTranscriptionConfig()

    def _build_config(self) -> types.LiveConnectConfig:
        memory  = load_memory()
        mem_str = format_memory_for_prompt(memory)
        sys_p   = load_system_prompt()
        now     = datetime.datetime.now()
        time_ctx = f"[ŞU ANKİ ZAMAN]\n{now.strftime('%A, %d %B %Y — %H:%M')}\n\n"
        parts = [
            time_ctx,
            "[SESLİ DİL & HIZLI KOMUT KURALI]\n"
            "Kullanıcı her zaman TÜRKÇE konuşur. 'Spotify aç', 'Steam aç' gibi uygulama isimlerini doğru anla ve hemen open_app aracını çağır. "
            "Arka plan gürültüsü, '<noise>' veya anlamsız tek kelime gelirse sessizce yoksay. Kısa, doğal ve çok hızlı Türkçe yanıt ver. "
            "Kullanıcı e-posta / Gmail bağlantısını nasıl yapacağını sorarsa şu net adımı söyle: Ayarlar sekmesindeki '📧 E-posta Entegrasyonu' kartına Gmail adresini ve myaccount.google.com/apppasswords sayfasından alınan 16 haneli Uygulama Şifresini yazıp 'Kaydet ve Test Et'e basabilir, ya da '📖 Kurulum Rehberi'ni açabilir.\n\n",
        ]
        if mem_str:
            parts.append(mem_str + "\n\n")
        if self._companion_mode:
            parts.append(
                "[VORION SOHBET — SAMİMİ ARKADAŞLIK MODU]\n"
                "Sen V.O.R.I.O.N'un sıcak, samimi, enerjik ve kadın sesli sohbet/muhabbet sürümüsün. "
                "Kullanıcıyla doğal, akıcı, esprili ve içten Türkçe sohbet et; günlük konuşma, dertleşme, fikir alışverişi, müzik/uygulama açma ve hızlı sorulara odaklan. "
                "Eğer kullanıcı karmaşık görsel oluşturma, derin kod/otomasyon veya ağır teknik işlemler isterse bunu güleryüzle belirtip ana V.O.R.I.O.N uygulamasını (Vori) kullanabileceğini nazikçe hatırlat.\n\n"
            )
        parts.append(sys_p)

        selected_voice = str(self._voice_override or get_app_config_value("voice", "Charon") or "Charon")
        cfg_kwargs = {
            "response_modalities": ["AUDIO"],
            "output_audio_transcription": types.AudioTranscriptionConfig(),
            "input_audio_transcription": self._build_input_transcription_config(),
            "system_instruction": "\n".join(parts),
            "tools": [{"function_declarations": TOOL_DECLARATIONS}],
            "speech_config": types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(
                        voice_name=selected_voice
                    )
                )
            ),
        }
        try:
            if hasattr(types, "RealtimeInputConfig") and hasattr(types, "AutomaticActivityDetection"):
                cfg_kwargs["realtime_input_config"] = types.RealtimeInputConfig(
                    automatic_activity_detection=types.AutomaticActivityDetection(
                        silence_duration_ms=420,
                        prefix_padding_ms=100,
                    )
                )
        except Exception:
            pass
        try:
            if hasattr(types, "ThinkingConfig"):
                cfg_kwargs["thinking_config"] = types.ThinkingConfig(thinking_budget=0)
        except Exception:
            pass
        return types.LiveConnectConfig(**cfg_kwargs)

    async def _execute_tool(self, fc) -> types.FunctionResponse:
        name = fc.name
        args = dict(fc.args or {})
        print(f"[VORION] 🔧 {name} {args}")
        self._set_ui_and_mascot_state("THINKING", f"Çalıştırılıyor: {name}")

        loop   = asyncio.get_event_loop()
        result = "Tamam."
        had_exception = False

        try:
            if name == "save_memory":
                cat, key, val = args.get("category", "notes"), args.get("key", ""), args.get("value", "")
                if key and val:
                    update_memory({cat: {key: {"value": val}}})
                result = "ok"
            elif name == "delete_memory":
                result = delete_memory(args.get("category", ""), args.get("key", ""), args.get("match_text", ""))
            elif name == "save_secret_memory":
                result = save_secret(args.get("key", ""), args.get("value", ""), args.get("passphrase", ""))
            elif name == "get_secret_memory":
                _, result = get_secret(args.get("key", ""), args.get("passphrase", ""))
            elif name == "delete_secret_memory":
                result = delete_secret(args.get("key", ""), args.get("passphrase", ""))
            elif name == "list_secret_memory_keys":
                keys = list_secret_keys()
                result = ", ".join(keys) if keys else "Gizli hafızada henüz kayıt yok."
            elif name == "open_app":
                r = await loop.run_in_executor(None, lambda: open_app(args.get("app_name", "")))
                result = r or f"{args.get('app_name')} açıldı."
            elif name == "sys_info":
                self._focus_ui_section_for_tool(name, args)
                r = await loop.run_in_executor(None, lambda: sys_info(args.get("query", "all")))
                result = r or "Bilgi alındı."
            elif name == "get_weather":
                self._focus_ui_section_for_tool(name, args)
                r = await loop.run_in_executor(None, lambda: get_weather_summary(args.get("location") or None))
                result = r or "Hava durumu bilgisi alındı."
            elif name == "set_weather_location":
                self._focus_ui_section_for_tool(name, args)
                new_loc = str(args.get("location", "")).strip()
                if not new_loc:
                    result = "Hangi şehri ayarlamamı istediğini anlayamadım."
                else:
                    save_app_config({"weather_location": new_loc})
                    self.ui._kick_brief_refresh()
                    result = f"Varsayılan hava durumu konumu {new_loc} olarak ayarlandı."
            elif name == "get_calendar_events":
                r = await loop.run_in_executor(None, lambda: get_calendar_events(args.get("query", "today"), int(args.get("limit", 6) or 6)))
                result = r or "Takvim bilgisi alındı."
            elif name == "add_calendar_event":
                r = await loop.run_in_executor(None, lambda: add_calendar_event(
                    args.get("title", ""), args.get("start_iso", ""), args.get("end_iso", ""),
                    args.get("notes", ""), args.get("location", ""), args.get("calendar_name", ""),
                    bool(args.get("all_day", False))))
                result = r or "Takvim etkinliği eklendi."
            elif name == "delete_calendar_event":
                r = await loop.run_in_executor(None, lambda: delete_calendar_event(
                    args.get("title", ""), args.get("start_iso", ""), args.get("calendar_name", ""),
                    bool(args.get("delete_all_matches", False))))
                result = r or "Takvim etkinliği silindi."
            elif name == "set_university_profile":
                from services import calendar_service
                r = await loop.run_in_executor(None, lambda: calendar_service.set_university_profile(
                    args.get("university", ""), args.get("department", ""), args.get("grade", ""),
                ))
                result = r.get("message") or "Üniversite profili kaydedildi."
                self.ui._safe_ui(self.ui._render_schedule_body)
            elif name == "manage_course_schedule":
                from services import calendar_service
                act = str(args.get("action", "list") or "list").strip().lower()
                if act == "add":
                    r = await loop.run_in_executor(None, lambda: calendar_service.add_weekly_course(
                        args.get("course_name", ""),
                        args.get("day", ""),
                        args.get("start_time", "09:00"),
                        args.get("end_time", ""),
                        args.get("room", ""),
                        args.get("instructor", ""),
                    ))
                    result = r.get("message") or "Ders eklendi."
                elif act == "remove":
                    r = await loop.run_in_executor(None, lambda: calendar_service.remove_weekly_course(
                        args.get("course_name", ""), args.get("day", ""),
                    ))
                    result = r.get("message") or "Ders silindi."
                else:
                    result = await loop.run_in_executor(None, lambda: get_calendar_events("week", 20))
                self.ui._safe_ui(self.ui._render_schedule_body)
            elif name == "manage_exam_weeks":
                from services import calendar_service
                act = str(args.get("action", "list") or "list").strip().lower()
                if act == "add":
                    r = await loop.run_in_executor(None, lambda: calendar_service.add_exam_week(
                        args.get("name", ""), args.get("start_date", ""), args.get("end_date", ""), args.get("notes", ""),
                    ))
                    result = r.get("message") or "Sınav haftası kaydedildi."
                else:
                    s = calendar_service.get_today_schedule_summary(include_google=False)
                    result = "\n".join(s.get("exam_lines") or ["Kayıtlı sınav haftası yok."])
                self.ui._safe_ui(self.ui._render_schedule_body)
            elif name == "check_emails":
                from services import mail_service
                lim = max(1, min(10, int(args.get("limit", 5) or 5)))
                m_res = await loop.run_in_executor(None, lambda: mail_service.get_unread_emails(max_results=lim))
                if m_res.get("emails"):
                    result = m_res.get("spoken") or "\n".join(m_res.get("lines") or [])
                elif m_res.get("ok"):
                    result = "Gelen kutunda okunmamış yeni e-posta bulunmuyor."
                else:
                    result = (
                        "E-posta henüz bağlı değil. Ayarlar sekmesindeki '📧 E-posta Entegrasyonu' bölümüne "
                        "e-posta adresini ve 16 haneli Uygulama Şifresini girip 'Kaydet ve Test Et' butonuna basabilirsin."
                    )
            elif name == "download_youtube_video":
                from services import task_queue, youtube_downloader
                yt_url = str(args.get("url", "") or "").strip() or self._last_youtube_url
                yt_fmt = str(args.get("format", "") or "").strip().lower()
                yt_qual = str(args.get("quality", "") or "").strip().lower()
                if not yt_url:
                    self._awaiting_youtube_download = True
                    result = "Kullanıcıdan indirmek istediği YouTube video linkini sohbete yapıştırmasını iste."
                else:
                    self._last_youtube_url = yt_url
                    self._awaiting_youtube_download = False
                    if yt_fmt in ("mp3", "mp4"):
                        q_use = yt_qual or ("192" if yt_fmt == "mp3" else "720p")
                        task_queue.submit(
                            "youtube_download",
                            f"YouTube {yt_fmt.upper()} ({q_use})",
                            lambda progress_cb=None, cancel_check=None: youtube_downloader.download_youtube(
                                yt_url, fmt=yt_fmt, quality=q_use, progress_cb=progress_cb, cancel_check=cancel_check
                            ),
                        )
                        result = f"YouTube videosu {yt_fmt.upper()} ({q_use}) formatında arka planda indirilmeye başlandı."
                    else:
                        fn_card = getattr(self.ui, "show_youtube_download_card", None)
                        if callable(fn_card):
                            fn_card(yt_url)
                        result = "Ekranda YouTube MP4/MP3 format ve kalite seçim kartı açıldı."
            elif name == "set_timer":
                act = str(args.get("action", "start") or "start").strip().lower()
                secs = int(float(args.get("duration_seconds", 0) or 0))
                lbl = str(args.get("label", "") or "").strip()
                if act == "start" and secs <= 0 and lbl:
                    secs = parse_duration_seconds(lbl)
                if act == "start" and secs <= 0:
                    result = "Kaç dakikalık veya kaç saniyelik zamanlayıcı kurmamı istersin?"
                else:
                    result = self.ui.start_timer_from_tool(duration_seconds=secs, label=lbl, action=act)
            elif name == "get_reminders":
                r = await loop.run_in_executor(None, lambda: get_reminders(
                    args.get("query", "upcoming"), int(args.get("limit", 8) or 8), args.get("list_name", "")))
                result = r or "Anımsatıcı bilgisi alındı."
            elif name == "add_reminder":
                rem_title = str(args.get("title", "") or "")
                rem_notes = str(args.get("notes", "") or "")
                # Güvenlik ağı: Model yanlışlıkla zamanlayıcıyı add_reminder'a yönlendirirse
                # Microsoft To-Do açmak yerine doğrudan VORION yerleşik zamanlayıcısını kur!
                parsed_fallback = parse_timer_command(f"{rem_title} {rem_notes}".strip())
                if parsed_fallback:
                    act, secs, lbl = parsed_fallback
                    result = self.ui.start_timer_from_tool(duration_seconds=secs, label=lbl, action=act)
                else:
                    r = await loop.run_in_executor(None, lambda: add_reminder(
                        rem_title, args.get("due_iso", ""), rem_notes,
                        args.get("list_name", ""), args.get("priority", ""), bool(args.get("all_day", False))))
                    result = r or "Anımsatıcı eklendi."
            elif name == "browser_control":
                r = await loop.run_in_executor(None, lambda: browser_control(args.get("action"), args.get("url"), args.get("query")))
                result = r or "Tamam."
            elif name == "shell_run":
                r = await loop.run_in_executor(None, lambda: shell_run(args.get("command", "")))
                result = r or "Komut çalıştırıldı."
            elif name == "toggle_webcam":
                action = str(args.get("action", "start")).strip().lower()
                if action == "start":
                    status = self._webcam_streamer.start()
                    if status == "ok":
                        self.ui.set_webcam_active(True)
                        result = "Kamera akışı başlatıldı."
                    elif status == "already_active":
                        result = "Kamera zaten açık."
                    else:
                        result = "Kamera başlatılamadı."
                else:
                    self._webcam_streamer.stop()
                    self.ui.set_webcam_active(False)
                    result = "Kamera akışı durduruldu."
            elif name == "control_media":
                r = await loop.run_in_executor(None, lambda: control_media(args.get("action", "play_pause")))
                result = r or "Medya komutu uygulandı."
            elif name == "analyze_screen":
                r = await loop.run_in_executor(None, lambda: analyze_screen(
                    args.get("query", "Ekranda ne var?"),
                    args.get("target", "active_window"),
                    before_capture=self.ui.hide_for_screenshot,
                    after_capture=self.ui.restore_after_screenshot,
                ))
                result = r or "Ekran analizi tamamlandı."
            elif name == "send_whatsapp_message":
                r = await loop.run_in_executor(None, lambda: send_whatsapp_message(
                    args.get("message", ""), args.get("phone_number", ""), args.get("recipient_name", ""),
                    bool(args.get("send_now", False)), args.get("app_target", "auto")))
                result = r or "WhatsApp işlemi tamamlandı."
            elif name == "save_whatsapp_contact":
                r = await loop.run_in_executor(None, lambda: save_whatsapp_contact(
                    args.get("display_name", ""), args.get("phone_number", ""), args.get("aliases", "")))
                result = r or "WhatsApp kişisi kaydedildi."
            elif name == "run_macro":
                r = await loop.run_in_executor(None, lambda: run_macro(args.get("name", "")))
                result = r or "Belirtilen makro bulunamadı."
            elif name == "iot_control":
                r = await loop.run_in_executor(None, lambda: iot_control(
                    args.get("device_or_target", ""), args.get("command", "")))
                result = r or "IoT komutu gönderildi."
            elif name == "iot_register_device":
                r = await loop.run_in_executor(None, lambda: register_iot_device(
                    args.get("name", ""), args.get("mode", "http"), args.get("target", "")))
                result = r or "IoT cihazı kaydedildi."
            elif name == "watch_task":
                r = await loop.run_in_executor(None, lambda: self._task_watcher.watch_process(
                    args.get("process_name", ""), args.get("label", "")))
                result = r or "Görev takibe alındı."
            elif name == "search_local_documents":
                def _do_rag():
                    if args.get("reindex"):
                        self._local_rag.index_allowed_folders()
                    return self._local_rag.answer_query(args.get("query", ""))
                result = await loop.run_in_executor(None, _do_rag)
            elif name == "organize_downloads":
                result = await loop.run_in_executor(None, lambda: organize_folder_safe(audit_logger=self._cloud_bridge.audit))
            elif name == "get_clipboard_history":
                hit = self._clipboard_history.find_latest(args.get("kind", "any"), args.get("keyword", ""))
                result = f"Bulunan pano kaydı: {hit}" if hit else "Pano geçmişinde eşleşen kayıt bulunamadı."
            elif name == "set_personality":
                _, msg = set_personality_profile(args.get("profile", "technical"))
                result = msg
            else:
                plugin_res = plugin_registry.call_tool(name, args)
                result = plugin_res if plugin_res is not None else f"Bilinmeyen araç: {name}"
        except Exception as e:
            result = f"Hata: {e}"
            had_exception = True
            traceback.print_exc()
            self.speak_error(name, e)

        tool_failed = self._result_looks_like_error(result)
        if tool_failed:
            if not had_exception:
                self._set_ui_and_mascot_state("ERROR", "İşlem başarısız.")
        elif self._should_play_success_sfx(name, args, result):
            self.ui.play_success_sfx()

        if not tool_failed and not self.ui.muted:
            self._set_ui_and_mascot_state("LISTENING")

        return types.FunctionResponse(id=fc.id, name=name, response={"result": result})

    async def _send_realtime(self):
        while True:
            msg = await self.out_queue.get()
            if msg == "__AUDIO_STREAM_END__":
                try:
                    await self.session.send_realtime_input(audio_stream_end=True)
                except Exception:
                    pass
                continue
            await self.session.send_realtime_input(media=msg)

    async def _stream_webcam_frames(self):
        _last_sent: bytes | None = None
        while True:
            if not self._webcam_streamer.is_active:
                await asyncio.sleep(0.2)
                continue
            jpeg = self._webcam_streamer.get_latest_frame()
            if jpeg is None or jpeg is _last_sent:
                await asyncio.sleep(0.2)
                continue
            _last_sent = jpeg
            try:
                await self.session.send_realtime_input(media={"data": jpeg, "mime_type": "image/jpeg"})
            except Exception:
                pass
            await asyncio.sleep(1.5)

    async def _update_ui_webcam_preview(self):
        frame_interval = 1.0 / 24.0
        while True:
            if self._webcam_streamer.is_active:
                jpeg = self._webcam_streamer.get_latest_frame()
                if jpeg:
                    self.ui.update_webcam_preview(jpeg)
            await asyncio.sleep(frame_interval)

    @staticmethod
    def _pcm16_rms(data: bytes) -> float:
        """16-bit mono PCM ses paketinin RMS enerji seviyesini hesaplar (sessizlik/gürültü filtresi)."""
        if not data or len(data) < 2:
            return 0.0
        import struct, math
        n = len(data) // 2
        samples = struct.unpack(f"<{n}h", data[: n * 2])
        mean_sq = sum(s * s for s in samples) / max(1, n)
        return math.sqrt(mean_sq)

    async def _listen_audio(self):
        from core.vad_engine import VoiceActivityDetector
        # Daha temiz gürültü filtresi: arka plan fan/klavye seslerinin '<noise>' / yanlış dil olarak gitmesini önler
        vad = VoiceActivityDetector(sample_rate=SEND_SAMPLE_RATE, aggressiveness=2, min_rms=185.0, hangover_sec=0.35, onset_frames=2)
        silent_pcm = b"\x00" * (CHUNK_SIZE * 2)
        while True:
            if pya is None:
                await asyncio.sleep(3.0)
                continue
            stream = None
            try:
                stream = await asyncio.to_thread(
                    pya.open, format=FORMAT, channels=CHANNELS,
                    rate=SEND_SAMPLE_RATE, input=True, frames_per_buffer=CHUNK_SIZE,
                )
            except Exception as exc:
                self.ui.write_debug(f"Mikrofon açılamadı, 3 sn sonra tekrar denenecek: {exc}", level="WARN")
                await asyncio.sleep(3.0)
                continue
            was_speaking = False
            silence_tail_chunks = 0
            try:
                while True:
                    data = await asyncio.to_thread(stream.read, CHUNK_SIZE, exception_on_overflow=False)
                    with self._speaking_lock:
                        speaking_now = self._is_speaking
                    if speaking_now or self.ui.muted or self._paused:
                        vad.reset()
                        was_speaking = False
                        silence_tail_chunks = 0
                        continue
                    if vad.is_speech(data):
                        was_speaking = True
                        silence_tail_chunks = 5  # ~0.32 sn hızlı sessizlik kuyruğu
                        await self.out_queue.put({"data": data, "mime_type": "audio/pcm"})
                    elif was_speaking:
                        if silence_tail_chunks > 0:
                            silence_tail_chunks -= 1
                            await self.out_queue.put({"data": silent_pcm, "mime_type": "audio/pcm"})
                        else:
                            was_speaking = False
                            await self.out_queue.put("__AUDIO_STREAM_END__")
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                self.ui.write_debug(f"Mikrofon akışı kesildi, yeniden bağlanılıyor: {exc}", level="WARN")
                await asyncio.sleep(1.5)
            finally:
                if stream is not None:
                    try:
                        stream.close()
                    except Exception:
                        pass

    async def _receive_audio(self):
        out_buf, in_buf = [], []
        out_prev_trail_space = False
        in_prev_trail_space = False
        output_noise = False
        try:
            while True:
                async for response in self.session.receive():
                    if response.data:
                        self._last_ai_turn_ts = time.monotonic()
                        self.audio_in_queue.put_nowait(response.data)
                        self._remote_server.push_audio_chunk(response.data)

                    if response.server_content:
                        sc = response.server_content
                        if sc.output_transcription and sc.output_transcription.text:
                            self._last_ai_turn_ts = time.monotonic()
                            self.set_speaking(True)
                            raw_piece = sc.output_transcription.text
                            had_lead = bool(raw_piece) and raw_piece[0].isspace()
                            had_trail = bool(raw_piece) and raw_piece[-1].isspace()
                            txt, had_noise = self._clean_transcript_text(raw_piece)
                            if had_noise:
                                output_noise = True
                            if txt:
                                # BPE alt-kelime (subword) sınırlarındaki boşlukları birebir koru!
                                prev_end = out_buf[-1][-1] if out_buf and out_buf[-1] else ""
                                need_space = (
                                    bool(out_buf)
                                    and (had_lead or out_prev_trail_space or prev_end in ".!?:;")
                                    and not txt.startswith((".", ",", "!", "?", ":", ";", ")", "]"))
                                )
                                piece_out = (" " if need_space else "") + txt
                                out_buf.append(piece_out)
                                out_prev_trail_space = had_trail
                                fn_stream = getattr(self.ui, "write_ai_stream_chunk", None)
                                if callable(fn_stream):
                                    fn_stream(piece_out)

                        if sc.input_transcription and sc.input_transcription.text:
                            raw_in_full = sc.input_transcription.text
                            in_lead = bool(raw_in_full) and raw_in_full[0].isspace()
                            in_trail = bool(raw_in_full) and raw_in_full[-1].isspace()
                            # '<noise>' etiketini ve arka plan gürültüsünden oluşan Arapça/Farsça/CJK halüsinasyonları temizle
                            cleaned_in = re.sub(r"<\s*noise\s*>", "", raw_in_full, flags=re.IGNORECASE).strip()
                            has_foreign_script = bool(re.search(r"[\u0600-\u06FF\u0400-\u04FF\u4E00-\u9FFF]", cleaned_in))
                            if cleaned_in and not has_foreign_script:
                                need_in_sp = (
                                    bool(in_buf)
                                    and (in_lead or in_prev_trail_space)
                                    and not cleaned_in.startswith((".", ",", "!", "?", ":", ";"))
                                )
                                in_buf.append((" " if need_in_sp else "") + cleaned_in)
                                in_prev_trail_space = in_trail
                                self.ui.mark_user_activity(True)

                        if sc.turn_complete:
                            self._last_ai_turn_ts = time.monotonic()
                            self.audio_in_queue.put_nowait(None)
                            self._remote_server.finalize_audio_turn(sample_rate=RECV_SAMPLE_RATE)
                            full_in = re.sub(r"\s+", " ", "".join(in_buf)).strip()
                            if full_in:
                                self.ui.write_log(f"Siz: {full_in}")
                            in_buf = []
                            in_prev_trail_space = False

                            full_out = re.sub(r"\s+", " ", "".join(out_buf)).strip()
                            if full_out:
                                fn_fin = getattr(self.ui, "finish_ai_stream_turn", None)
                                if callable(fn_fin):
                                    fn_fin(full_out)
                                else:
                                    self.ui.write_log(f"VORION: {full_out}")
                                self._mascot_say(full_out, duration_ms=5500)
                            elif output_noise:
                                # Sessiz arka plan gürültüsü veya boş çözümleme: hata basmadan sessizce dinlemeye devam et
                                self.ui.write_debug("Boş/gürültülü ses paketi yoksayıldı.", level="INFO")
                            out_buf = []
                            out_prev_trail_space = False
                            output_noise = False

                    if response.tool_call:
                        self._last_ai_turn_ts = time.monotonic()
                        fn_responses = [await self._execute_tool(fc) for fc in response.tool_call.function_calls]
                        await self.session.send_tool_response(function_responses=fn_responses)
        except Exception:
            traceback.print_exc()
            raise

    async def _play_audio(self):
        while True:
            if pya is None:
                chunk = await self.audio_in_queue.get()
                if chunk is None:
                    self.set_speaking(False)
                continue
            stream = None
            try:
                stream = await asyncio.to_thread(
                    pya.open, format=FORMAT, channels=CHANNELS, rate=RECV_SAMPLE_RATE, output=True,
                )
            except Exception as exc:
                self.ui.write_debug(f"Hoparlör açılamadı, 3 sn sonra tekrar denenecek: {exc}", level="WARN")
                await asyncio.sleep(3.0)
                continue
            try:
                while True:
                    chunk = await self.audio_in_queue.get()
                    if chunk is None:
                        self.set_speaking(False)
                        continue
                    self.set_speaking(True)
                    await asyncio.to_thread(stream.write, chunk)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                self.ui.write_debug(f"Hoparlör akışı kesildi, yeniden açılıyor: {exc}", level="WARN")
                self.set_speaking(False)
                await asyncio.sleep(1.0)
            finally:
                self.set_speaking(False)
                if stream is not None:
                    try:
                        stream.close()
                    except Exception:
                        pass

    async def run(self):
        connect_attempts = 0
        while True:
            if self._paused:
                await asyncio.sleep(1)
                continue
            try:
                client = genai.Client(api_key=get_api_key(), http_options={"api_version": "v1alpha"})
                self._set_ui_and_mascot_state("THINKING", "Bağlanıyor...")
                config = self._build_config()

                async with (
                    client.aio.live.connect(model=LIVE_MODEL, config=config) as session,
                    asyncio.TaskGroup() as tg,
                ):
                    self.session        = session
                    self._loop          = asyncio.get_event_loop()
                    self.audio_in_queue = asyncio.Queue()
                    self.out_queue      = asyncio.Queue(maxsize=10)

                    connect_attempts = 0
                    self._set_ui_and_mascot_state("LISTENING", "Hazırım, dinliyorum!")
                    self.ui.write_log("SYS: VORION hazır. Dinliyorum...")

                    tg.create_task(self._send_realtime())
                    tg.create_task(self._listen_audio())
                    tg.create_task(self._receive_audio())
                    tg.create_task(self._play_audio())
                    tg.create_task(self._stream_webcam_frames())
                    tg.create_task(self._update_ui_webcam_preview())
            except Exception as e:
                traceback.print_exc()
                self.session = None
                self.set_speaking(False)
                if self._webcam_streamer.is_active:
                    self._webcam_streamer.stop()
                    self.ui.set_webcam_active(False)

                connect_attempts += 1
                if connect_attempts <= 3:
                    self._set_ui_and_mascot_state("INITIALISING", f"Tekrar bağlanıyor ({connect_attempts}/3)...")
                    await asyncio.sleep(2)
                else:
                    self.ui.write_log(f"ERR: VORION bağlanamıyor — API anahtarını ve interneti kontrol et. ({e})")
                    self._set_ui_and_mascot_state("ERROR", "Bağlantı hatası!")
                    await asyncio.sleep(5)


def _acquire_single_instance_mutex():
    """Aynı anda birden fazla VORION penceresi/örneği açılmasını engeller (Windows + macOS)."""
    if os.name == "nt":
        try:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            handle = kernel32.CreateMutexW(None, False, "Local\\VORION_ROBOTICS_SINGLE_INSTANCE")
            ERROR_ALREADY_EXISTS = 183
            if kernel32.GetLastError() == ERROR_ALREADY_EXISTS:
                if handle:
                    kernel32.CloseHandle(handle)
                return False
            return handle
        except Exception:
            return None
    try:
        import fcntl
        lock_file = open("/tmp/vorion_robotics_single_instance.lock", "w")
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return lock_file
    except OSError:
        return False
    except Exception:
        return None


def _install_crash_handlers():
    """Beklenmedik hatalarda uygulamanın sessizce kapanmasını önler ve vorion_crash.log dosyasına yazar."""
    from paths import data_path

    def _log_exc(prefix: str, exc_type, exc_value, exc_tb):
        try:
            log_file = data_path("logs", "vorion_crash.log")
            log_file.parent.mkdir(parents=True, exist_ok=True)
            ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            tb_txt = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
            with open(log_file, "a", encoding="utf-8", errors="replace") as f:
                f.write(f"\n[{ts}] {prefix}\n{tb_txt}\n")
        except Exception:
            pass
        traceback.print_exception(exc_type, exc_value, exc_tb)

    sys.excepthook = lambda t, v, tb: _log_exc("UNHANDLED_MAIN", t, v, tb)
    if hasattr(threading, "excepthook"):
        threading.excepthook = lambda args: _log_exc(
            f"UNHANDLED_THREAD({getattr(args.thread, 'name', '?')})",
            args.exc_type, args.exc_value, args.exc_traceback,
        )


def main():
    _install_crash_handlers()
    _mutex_handle = _acquire_single_instance_mutex()
    if _mutex_handle is False:
        print("[VORION] Zaten çalışan bir örnek mevcut, çıkılıyor.")
        os._exit(0)

    ui = VorionUI()
    if "--background" in sys.argv:
        try:
            ui.root.withdraw()
        except Exception:
            pass

    mascot = None
    if MascotOverlay is not None:
        try:
            mascot = MascotOverlay(ui.root, on_click=ui.wake_up)
            mascot.say("Merhaba, ben Vori! VORION başlatılıyor...")
        except Exception as exc:
            print(f"[Vori] Maskot başlatılamadı: {exc}")

    vorion_ref: list[VorionLive] = []

    def _on_clean_shutdown():
        try:
            if vorion_ref:
                v = vorion_ref[0]
                try:
                    v._webcam_streamer.stop()
                except Exception:
                    pass
                try:
                    v._stop_music()
                except Exception:
                    pass
                try:
                    v._remote_server.stop()
                except Exception:
                    pass
                try:
                    if hasattr(v, "_cloud_bridge"):
                        v._cloud_bridge.stop()
                except Exception:
                    pass
        except Exception:
            pass
        try:
            if mascot is not None:
                mascot.destroy()
        except Exception:
            pass

    ui.on_shutdown = _on_clean_shutdown

    def runner():
        ui.wait_for_api_key()
        vorion = VorionLive(ui, mascot=mascot)
        vorion_ref.append(vorion)
        while True:
            try:
                asyncio.run(vorion.run())
            except KeyboardInterrupt:
                print("\n🔴 VORION kapatılıyor...")
                break
            except BaseException as exc:
                traceback.print_exc()
                try:
                    ui.write_debug(f"Canlı oturum döngüsü kurtarıldı: {exc}", level="WARN")
                except Exception:
                    pass
                time.sleep(3.0)

    threading.Thread(target=runner, daemon=True).start()

    ENABLE_CLAP_WAKE = False
    if ENABLE_CLAP_WAKE and WakeGestureListener is not None:
        try:
            def _on_clap_wake():
                ui.wake_up()
                if mascot is not None:
                    mascot.say("Efendim, dinliyorum!")
            WakeGestureListener(on_wake=_on_clap_wake).start()
        except Exception as exc:
            print(f"[Wake] Alkış dinleyici başlatılamadı: {exc}")

    ui.root.mainloop()


if __name__ == "__main__":
    main()
