"""
V.O.R.I.O.N — Mobil PWA Uzaktan Kontrol Sunucusu & Cloudflare Tünel Yöneticisi

Telefonun (Android / iPhone) kilometrelerce uzaktan 4G/5G üzerinden bilgisayardaki
VORION'a güvenli (6 haneli PIN + token) bağlanmasını sağlar:
  - Yerel HTTP sunucusu (sadece Python standart kütüphanesi)
  - Otomatik Cloudflare Quick Tunnel (https://xxxx.trycloudflare.com, ücretsiz, port yönlendirme yok)
  - Doğrudan hızlı PC komutları ("İndirilenleri aç", "Masaüstünü aç", "PC Kilitle", canlı ekran görüntüsü)
  - Tüm doğal dil komutlarını VORION çekirdeğine yönlendirme
"""

from __future__ import annotations

import base64
import ctypes
import hashlib
import hmac
import io
import json
import os
import platform
import re
import secrets
import shutil
import smtplib
import socket
import ssl
import subprocess
import sys
import tarfile
import threading
import time
import urllib.request
import uuid
import wave
from collections import deque
from email.message import EmailMessage
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import psutil

from actions import study_assistant as study
from app_config import get_app_config_value, save_app_config
from paths import data_path, resource_path
from services import drive_service, expert_modes, gemini_extended, media_generation, study_briefing, url_analyzer

_CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
_CLOUDFLARED_URL = "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe"
_TRYCF_RE = re.compile(r"https://[a-z0-9\-]+\.trycloudflare\.com", re.IGNORECASE)


def _get_lan_ip() -> str:
    # Önce gerçek Wi-Fi / Ethernet IPv4 adresini bul (sanal WSL/VirtualBox/Tailscale adaptörlerini ele)
    try:
        addrs = psutil.net_if_addrs()
        stats = psutil.net_if_stats()
        preferred = ""
        fallback = ""
        for if_name, snics in addrs.items():
            st = stats.get(if_name)
            if st is not None and not st.isup:
                continue
            low_name = if_name.lower()
            is_virtual = any(k in low_name for k in ("tailscale", "vethernet", "wsl", "virtualbox", "vmware", "docker", "loopback"))
            for sn in snics:
                if sn.family != socket.AF_INET:
                    continue
                ip = sn.address.strip()
                if not ip or ip.startswith("127.") or ip.startswith("169.254.") or _is_tailscale_ipv4(ip):
                    continue
                if not is_virtual and (ip.startswith("192.168.") or ip.startswith("10.")):
                    preferred = ip
                    break
                if not fallback:
                    fallback = ip
            if preferred:
                break
        if preferred:
            return preferred
        if fallback:
            return fallback
    except Exception:
        pass
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def _get_all_lan_urls(port: int = 8765) -> list[str]:
    """Bilgisayarın erişilebilir tüm yerel IPv4 (Wi-Fi/Ethernet) URL adaylarını döndürür."""
    urls: list[str] = []
    primary = _get_lan_ip()
    if primary and primary != "127.0.0.1":
        urls.append(f"http://{primary}:{int(port)}")
    try:
        addrs = psutil.net_if_addrs()
        stats = psutil.net_if_stats()
        for if_name, snics in addrs.items():
            st = stats.get(if_name)
            if st is not None and not st.isup:
                continue
            for sn in snics:
                if sn.family != socket.AF_INET:
                    continue
                ip = sn.address.strip()
                if not ip or ip.startswith("127.") or ip.startswith("169.254.") or _is_tailscale_ipv4(ip):
                    continue
                u = f"http://{ip}:{int(port)}"
                if u not in urls:
                    urls.append(u)
    except Exception:
        pass
    return urls[:4]


def get_tailscale_cli_path() -> str:
    """Sistemde kurulu Tailscale CLI (tailscale.exe / tailscale) yolunu bulur."""
    found = shutil.which("tailscale")
    if found:
        return found
    for cand in (
        r"C:\Program Files\Tailscale\tailscale.exe",
        r"C:\Program Files (x86)\Tailscale\tailscale.exe",
        "/Applications/Tailscale.app/Contents/MacOS/Tailscale",
        "/usr/bin/tailscale",
    ):
        if Path(cand).exists():
            return cand
    return ""


def connect_tailscale_pc(port: int = 8765) -> dict:
    """Tailscale kuruluysa bağlantıyı başlatır/doğrular ve 100.x.y.z adresini döndürür."""
    ts_bin = get_tailscale_cli_path()
    if not ts_bin:
        return {
            "ok": False,
            "installed": False,
            "message": "Tailscale bu bilgisayarda kurulu değil. tailscale.com/download üzerinden kurup giriş yapabilirsin.",
            "ip": "",
            "url": "",
        }
    info = _get_tailscale_info(port)
    if info.get("active") and info.get("ip"):
        return {
            "ok": True,
            "installed": True,
            "message": f"Tailscale zaten bağlı! PC Adresi: {info['url']}",
            "ip": info["ip"],
            "url": info["url"],
        }
    try:
        subprocess.Popen([ts_bin, "up"], creationflags=_CREATE_NO_WINDOW)
        time.sleep(2.0)
        info = _get_tailscale_info(port)
        if info.get("active") and info.get("ip"):
            return {
                "ok": True,
                "installed": True,
                "message": f"Tailscale bağlandı! PC Adresi: {info['url']}",
                "ip": info["ip"],
                "url": info["url"],
            }
        return {
            "ok": False,
            "installed": True,
            "message": "Tailscale başlatıldı — açılan tarayıcı penceresinden hesabınla giriş yap, ardından tekrar kontrol et.",
            "ip": "",
            "url": "",
        }
    except Exception as exc:
        return {
            "ok": False,
            "installed": True,
            "message": f"Tailscale başlatılamadı: {exc}",
            "ip": "",
            "url": "",
        }


def ensure_windows_firewall_rule(port: int = 8765, interactive: bool = False) -> tuple[bool, str]:
    """Windows Güvenlik Duvarında VORION Uzaktan Erişim portu (TCP 8765) için kural olup olmadığını denetler."""
    if not sys.platform.startswith("win"):
        return True, "Güvenlik duvarı kuralı gerekli değil."
    rule_name = f"VORION Remote {int(port)}"
    try:
        chk = subprocess.run(
            ["netsh", "advfirewall", "firewall", "show", "rule", f"name={rule_name}"],
            capture_output=True, text=True, timeout=5,
            creationflags=_CREATE_NO_WINDOW,
        )
        if chk.returncode == 0 and rule_name.lower() in (chk.stdout or "").lower():
            return True, f"Windows Güvenlik Duvarı portu ({port}) açık."
    except Exception:
        pass
    try:
        add = subprocess.run(
            [
                "netsh", "advfirewall", "firewall", "add", "rule",
                f"name={rule_name}", "dir=in", "action=allow",
                "protocol=TCP", f"localport={int(port)}", "profile=any",
            ],
            capture_output=True, text=True, timeout=6,
            creationflags=_CREATE_NO_WINDOW,
        )
        if add.returncode == 0:
            return True, f"Windows Güvenlik Duvarı kuralı eklendi (TCP {port})."
    except Exception:
        pass
    if interactive:
        try:
            args = (
                f'advfirewall firewall add rule name="{rule_name}" '
                f'dir=in action=allow protocol=TCP localport={int(port)} profile=any'
            )
            rc = ctypes.windll.shell32.ShellExecuteW(None, "runas", "netsh.exe", args, None, 0)
            if rc > 32:
                return True, f"Güvenlik duvarı izin penceresi açıldı (TCP {port})."
        except Exception as exc:
            return False, f"Güvenlik duvarı izni açılamadı: {exc}"
    return False, f"Yerel/Tailscale bağlantı için TCP {port} güvenlik duvarı izni gerekebilir (Cloudflare tüneli izin gerektirmez)."


def _is_tailscale_ipv4(ip: str) -> bool:
    """100.64.0.0/10 (Tailscale CGNAT) aralığında mı kontrol eder."""
    try:
        parts = [int(x) for x in str(ip or "").strip().split(".")]
        return len(parts) == 4 and parts[0] == 100 and 64 <= parts[1] <= 127
    except Exception:
        return False


def _get_tailscale_info(port: int = 8765) -> dict:
    """Bilgisayarda aktif Tailscale IPv4 adresini (100.x.y.z) ve erişim URL'sini tespit eder."""
    ts_ip = ""
    try:
        addrs = psutil.net_if_addrs()
        stats = psutil.net_if_stats()
        for if_name, snics in addrs.items():
            st = stats.get(if_name)
            if st is not None and not st.isup:
                continue
            for sn in snics:
                if sn.family == socket.AF_INET and _is_tailscale_ipv4(sn.address):
                    ts_ip = sn.address.strip()
                    break
            if ts_ip:
                break
    except Exception:
        pass
    if not ts_ip:
        ts_bin = get_tailscale_cli_path()
        if ts_bin:
            try:
                res = subprocess.run(
                    [ts_bin, "ip", "-4"],
                    capture_output=True, text=True, timeout=3,
                    creationflags=_CREATE_NO_WINDOW,
                )
                cand = (res.stdout or "").strip().splitlines()[0].strip() if res.stdout else ""
                if _is_tailscale_ipv4(cand):
                    ts_ip = cand
            except Exception:
                pass
    return {
        "active": bool(ts_ip),
        "ip": ts_ip,
        "url": f"http://{ts_ip}:{int(port)}" if ts_ip else "",
        "installed": bool(get_tailscale_cli_path()),
    }


def _build_mobile_autofill_bundle(port: int = 8765) -> dict:
    """QR okutulduğunda veya giriş yapıldığında telefondaki Ayarlar & Tailscale WOL + API alanlarını otomatik dolduracak paket."""
    ts = _get_tailscale_info(port)
    lan_ip = _get_lan_ip()
    lan_url = f"http://{lan_ip}:{port}"
    relay_base = (ts["url"] or lan_url).rstrip("/")
    return {
        "pc_mac": _get_primary_mac_address(),
        "lan_broadcast": _get_lan_broadcast_ip(),
        "lan_url": lan_url,
        "tailscale_ip": ts["ip"],
        "tailscale_url": ts["url"],
        "wol_relay_url": f"{relay_base}/api/wol_relay",
        "gemini_api_key": str(get_app_config_value("gemini_api_key", "") or ""),
        "image_api_key": str(get_app_config_value("image_api_key", "") or ""),
        "video_api_key": str(get_app_config_value("video_api_key", "") or ""),
        "music_api_key": str(get_app_config_value("music_api_key", "") or ""),
    }


def _get_lan_broadcast_ip() -> str:
    """Aktif LAN arayüzünün broadcast IP'sini (ör. 192.168.1.255) döndürür (Tailscale Subnet Router WOL için)."""
    try:
        lan_ip = _get_lan_ip()
        if lan_ip and lan_ip != "127.0.0.1":
            for snics in psutil.net_if_addrs().values():
                for sn in snics:
                    if sn.family == socket.AF_INET and sn.address == lan_ip:
                        if sn.broadcast and sn.broadcast != "0.0.0.0":
                            return sn.broadcast
                        if sn.netmask:
                            import ipaddress
                            net = ipaddress.IPv4Network(f"{lan_ip}/{sn.netmask}", strict=False)
                            return str(net.broadcast_address)
            parts = lan_ip.split(".")
            if len(parts) == 4:
                return f"{parts[0]}.{parts[1]}.{parts[2]}.255"
    except Exception:
        pass
    return "255.255.255.255"


def send_wake_on_lan_packet(mac_str: str, broadcast_ip: str = "") -> tuple[bool, str]:
    """Yerel ağdaki veya Tailscale alt ağındaki hedef MAC adresine Wake-on-LAN Magic Packet gönderir."""
    clean = str(mac_str or "").strip().replace("-", ":").upper()
    if not re.match(r"^([0-9A-F]{2}:){5}[0-9A-F]{2}$", clean):
        return False, "Geçersiz MAC adresi formatı (ör. AA:BB:CC:DD:EE:FF)."
    mac_bytes = bytes(int(h, 16) for h in clean.split(":"))
    payload = b"\xff" * 6 + mac_bytes * 16
    targets = []
    if broadcast_ip and str(broadcast_ip).strip():
        targets.append(str(broadcast_ip).strip())
    lan_bc = _get_lan_broadcast_ip()
    if lan_bc and lan_bc not in targets:
        targets.append(lan_bc)
    if "255.255.255.255" not in targets:
        targets.append("255.255.255.255")

    sent = 0
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            for _ in range(3):
                for tgt in targets:
                    for port in (9, 7):
                        try:
                            sock.sendto(payload, (tgt, port))
                            sent += 1
                        except Exception:
                            pass
    except Exception as exc:
        return False, f"WOL gönderim hatası: {exc}"
    if sent == 0:
        return False, "WOL paketi gönderilemedi."
    return True, f"WOL Magic Packet gönderildi ({clean}, {sent} paket → {', '.join(targets)})."


def _get_primary_mac_address() -> str:
    """Aktif fiziksel ağ bağdaştırıcısının gerçek MAC adresini (AA:BB:CC:DD:EE:FF) döndürür."""
    try:
        lan_ip = _get_lan_ip()
        addrs = psutil.net_if_addrs()
        stats = psutil.net_if_stats()
        af_link = getattr(psutil, "AF_LINK", -1)

        def _extract_mac(if_name: str) -> str:
            for snic in addrs.get(if_name, []):
                if snic.family == af_link and snic.address:
                    mac = snic.address.strip().replace("-", ":").upper()
                    if re.match(r"^([0-9A-F]{2}:){5}[0-9A-F]{2}$", mac) and mac != "00:00:00:00:00:00":
                        return mac
            return ""

        # 1. Öncelik: aktif LAN IP'sine sahip arayüz
        if lan_ip and lan_ip != "127.0.0.1":
            for if_name, snics in addrs.items():
                if any(sn.family == socket.AF_INET and sn.address == lan_ip for sn in snics):
                    mac = _extract_mac(if_name)
                    if mac:
                        return mac

        # 2. Öncelik: ayakta (isup) olan ilk fiziksel Ethernet/Wi-Fi arayüzü
        for if_name, st in stats.items():
            low = if_name.lower()
            if not st.isup or any(skip in low for skip in ("loopback", "vethernet", "virtual", "vmware", "vbox", "tailscale", "zerotier", "bluetooth")):
                continue
            mac = _extract_mac(if_name)
            if mac:
                return mac
    except Exception:
        pass
    try:
        node = uuid.getnode()
        if (node >> 40) % 2 == 0 and node != 0:
            return ":".join(f"{(node >> shift) & 0xff:02X}" for shift in range(40, -1, -8))
    except Exception:
        pass
    return ""


_BLOCKED_TRANSFER_EXTS = {
    ".exe", ".bat", ".cmd", ".ps1", ".vbs", ".vbe", ".js", ".jse",
    ".msi", ".msp", ".scr", ".com", ".pif", ".reg", ".hta", ".cpl",
    ".dll", ".sys", ".lnk", ".jar", ".sh",
}
_MAX_TRANSFER_BYTES = 32 * 1024 * 1024  # 32 MB


def _get_transfers_dir() -> Path:
    base = Path.home() / "Downloads"
    if not base.exists():
        one = os.environ.get("OneDrive") or os.environ.get("OneDriveConsumer")
        if one and (Path(one) / "Downloads").exists():
            base = Path(one) / "Downloads"
    target = base / "VORION_Gelen"
    target.mkdir(parents=True, exist_ok=True)
    return target


def _sanitize_transfer_filename(filename: str) -> str:
    raw = os.path.basename(str(filename or "").replace("\\", "/")).strip()
    raw = re.sub(r"[\x00-\x1f<>:\"/\\|?*]+", "_", raw).strip(". ")
    if not raw:
        raw = f"dosya_{int(time.time())}.bin"
    if len(raw) > 140:
        stem, ext = os.path.splitext(raw)
        raw = stem[:120] + ext[:18]
    return raw


def save_transferred_file(filename: str, raw_bytes: bytes, *, open_after: bool = False) -> tuple[bool, dict]:
    """Telefondan gelen resim, PDF veya belgeyi güvenli biçimde Downloads/VORION_Gelen içine kaydeder."""
    if not raw_bytes:
        return False, {"error": "Dosya içeriği boş."}
    if len(raw_bytes) > _MAX_TRANSFER_BYTES:
        return False, {"error": f"Dosya çok büyük (en fazla {_MAX_TRANSFER_BYTES // (1024 * 1024)} MB)."}

    safe_name = _sanitize_transfer_filename(filename)
    ext = Path(safe_name).suffix.lower()
    if ext in _BLOCKED_TRANSFER_EXTS:
        return False, {"error": f"Güvenlik nedeniyle '{ext}' uzantılı çalıştırılabilir dosyalar engellendi."}

    out_dir = _get_transfers_dir().resolve()
    dest = (out_dir / safe_name).resolve()
    if out_dir not in dest.parents:
        return False, {"error": "Geçersiz dosya yolu (Path Traversal engellendi)."}

    # Aynı isimli dosya varsa üzerine yazma, (1), (2)... ekle
    if dest.exists():
        stem = dest.stem
        suffix = dest.suffix
        for idx in range(1, 500):
            cand = (out_dir / f"{stem} ({idx}){suffix}").resolve()
            if not cand.exists() and out_dir in cand.parents:
                dest = cand
                break

    dest.write_bytes(raw_bytes)
    if open_after:
        try:
            if sys.platform.startswith("win"):
                os.startfile(str(dest))
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(dest)])
            else:
                subprocess.Popen(["xdg-open", str(dest)])
        except Exception:
            pass

    return True, {
        "filename": dest.name,
        "size": len(raw_bytes),
        "saved_path": str(dest),
        "folder": str(out_dir),
    }


def list_transferred_files(limit: int = 20) -> list[dict]:
    out_dir = _get_transfers_dir()
    items = []
    try:
        files = sorted(
            [p for p in out_dir.iterdir() if p.is_file()],
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        for p in files[:limit]:
            st = p.stat()
            items.append({
                "filename": p.name,
                "size": st.st_size,
                "modified": time.strftime("%d.%m %H:%M", time.localtime(st.st_mtime)),
            })
    except Exception:
        pass
    return items


def _get_active_window_title() -> str:
    try:
        if sys.platform == "darwin":
            res = subprocess.run(
                ["osascript", "-e", 'tell application "System Events" to get name of first application process whose frontmost is true'],
                capture_output=True, text=True, timeout=2,
            )
            return res.stdout.strip()
        if not sys.platform.startswith("win"):
            return ""
        hwnd = ctypes.windll.user32.GetForegroundWindow()
        length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return ""
        buf = ctypes.create_unicode_buffer(length + 1)
        ctypes.windll.user32.GetWindowTextW(hwnd, buf, length + 1)
        return buf.value.strip()
    except Exception:
        return ""


def _lock_workstation() -> tuple[bool, str]:
    try:
        if sys.platform.startswith("win"):
            ctypes.windll.user32.LockWorkStation()
            return True, "Bilgisayar kilitlendi."
        if sys.platform == "darwin":
            subprocess.Popen(["pmset", "displaysleepnow"])
            return True, "Mac ekranı kilitlendi."
        return False, "Bu platformda kilitleme desteklenmiyor."
    except Exception as exc:
        return False, f"Kilitlenemedi: {exc}"


def _sleep_workstation() -> tuple[bool, str]:
    try:
        if sys.platform.startswith("win"):
            ctypes.windll.powrprof.SetSuspendState(0, 1, 0)
            return True, "Bilgisayar uyku moduna alınıyor."
        if sys.platform == "darwin":
            subprocess.Popen(["pmset", "sleepnow"])
            return True, "Mac uyku moduna alınıyor."
        return False, "Bu platformda uyku modu desteklenmiyor."
    except Exception as exc:
        return False, f"Uyku modu hatası: {exc}"


def _shutdown_workstation() -> tuple[bool, str]:
    try:
        if sys.platform.startswith("win"):
            subprocess.Popen(["shutdown", "/s", "/t", "5"], creationflags=_CREATE_NO_WINDOW)
            return True, "Bilgisayar 5 saniye içinde kapatılacak."
        if sys.platform == "darwin":
            subprocess.Popen(["osascript", "-e", 'tell app "System Events" to shut down'])
            return True, "Mac kapatılıyor."
        return False, "Bu platformda kapatma desteklenmiyor."
    except Exception as exc:
        return False, f"Kapatma hatası: {exc}"


_SHARED_NOTES_PATH = data_path("memory", "shared_notes.json")


def load_shared_notes() -> list[dict]:
    try:
        if _SHARED_NOTES_PATH.exists():
            data = json.loads(_SHARED_NOTES_PATH.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return data
    except Exception:
        pass
    return []


def add_shared_note(text: str, source: str = "pc") -> list[dict]:
    clean = (text or "").strip()
    notes = load_shared_notes()
    if clean:
        notes.insert(0, {
            "id": secrets.token_hex(4),
            "text": clean,
            "source": source,
            "ts": time.strftime("%d.%m %H:%M"),
        })
        notes = notes[:60]
        _SHARED_NOTES_PATH.parent.mkdir(parents=True, exist_ok=True)
        _SHARED_NOTES_PATH.write_text(json.dumps(notes, indent=2, ensure_ascii=False), encoding="utf-8")
    return notes


def delete_shared_note(note_id: str) -> list[dict]:
    notes = [n for n in load_shared_notes() if n.get("id") != note_id]
    _SHARED_NOTES_PATH.parent.mkdir(parents=True, exist_ok=True)
    _SHARED_NOTES_PATH.write_text(json.dumps(notes, indent=2, ensure_ascii=False), encoding="utf-8")
    return notes


def _capture_jpeg_bytes(max_w: int = 1280, quality: int = 72) -> bytes | None:
    try:
        from PIL import Image

        img = None
        try:
            import mss
            with mss.mss() as sct:
                mon = sct.monitors[1]
                shot = sct.grab(mon)
                img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
        except Exception:
            from PIL import ImageGrab
            img = ImageGrab.grab().convert("RGB")
        if img is None:
            return None
        if img.width > max_w:
            ratio = max_w / img.width
            img = img.resize((max_w, int(img.height * ratio)), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=quality, optimize=True)
        return buf.getvalue()
    except Exception:
        return None


def _open_known_folder(folder_key: str) -> tuple[bool, str]:
    home = Path.home()
    mapping = {
        "downloads": (home / "Downloads", "İndirilenler klasörü bilgisayarda açıldı."),
        "transfers": (_get_transfers_dir(), "VORION Gelen Dosyalar klasörü bilgisayarda açıldı."),
        "desktop":   (home / "Desktop",   "Masaüstü klasörü bilgisayarda açıldı."),
        "documents": (home / "Documents", "Belgeler klasörü bilgisayarda açıldı."),
        "pictures":  (home / "Pictures",  "Resimler klasörü bilgisayarda açıldı."),
    }
    target, ok_msg = mapping.get(folder_key, (home, "Kullanıcı klasörü açıldı."))
    if not target.exists():
        # OneDrive masaüstü/belgeler fallback
        one = os.environ.get("OneDrive") or os.environ.get("OneDriveConsumer")
        if one:
            alt = Path(one) / target.name
            if alt.exists():
                target = alt
    try:
        if sys.platform.startswith("win"):
            os.startfile(str(target))
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(target)])
        else:
            subprocess.Popen(["xdg-open", str(target)])
        return True, ok_msg
    except Exception as exc:
        return False, f"Klasör açılamadı: {exc}"


def _execute_remote_input(payload: dict) -> tuple[bool, str]:
    """AnyDesk benzeri uzaktan fare, kaydırma, tuş ve Türkçe metin kontrolü."""
    kind = str(payload.get("type", "") or "").strip().lower()
    try:
        import pyautogui
        pyautogui.FAILSAFE = False
    except Exception as exc:
        return False, f"pyautogui kullanılamıyor: {exc}"

    try:
        sw, sh = pyautogui.size()
        if kind in ("click", "dblclick", "rightclick", "move"):
            nx = max(0.0, min(1.0, float(payload.get("x", 0.5))))
            ny = max(0.0, min(1.0, float(payload.get("y", 0.5))))
            px = int(nx * max(1, sw - 1))
            py = int(ny * max(1, sh - 1))
            if kind == "move":
                pyautogui.moveTo(px, py)
            elif kind == "click":
                pyautogui.click(px, py)
            elif kind == "dblclick":
                pyautogui.doubleClick(px, py)
            elif kind == "rightclick":
                pyautogui.rightClick(px, py)
            return True, f"{kind} ({px}, {py})"

        if kind == "scroll":
            dy = int(payload.get("dy", -360))
            pyautogui.scroll(dy)
            return True, f"scroll {dy}"

        if kind == "key":
            raw_key = str(payload.get("key", "") or "").strip().lower()
            if not raw_key:
                return False, "Boş tuş"
            if "+" in raw_key:
                parts = [p.strip() for p in raw_key.split("+") if p.strip()]
                pyautogui.hotkey(*parts)
            else:
                pyautogui.press(raw_key)
            return True, f"key {raw_key}"

        if kind == "text":
            txt = str(payload.get("text", "") or "")
            if not txt:
                return False, "Boş metin"
            # Türkçe karakterlerin (ğüşıöç) bozulmaması için pano üzerinden yapıştır
            try:
                import pyperclip
                prev = ""
                try:
                    prev = pyperclip.paste()
                except Exception:
                    pass
                pyperclip.copy(txt)
                time.sleep(0.04)
                pyautogui.hotkey("command" if sys.platform == "darwin" else "ctrl", "v")
                time.sleep(0.04)
                if payload.get("enter"):
                    pyautogui.press("enter")
                try:
                    if prev:
                        pyperclip.copy(prev)
                except Exception:
                    pass
            except Exception:
                pyautogui.write(txt, interval=0.02)
                if payload.get("enter"):
                    pyautogui.press("enter")
            return True, "Metin yazıldı"

        return False, f"Bilinmeyen giriş türü: {kind}"
    except Exception as exc:
        return False, f"Giriş hatası: {exc}"


class VorionRemoteServer:
    def __init__(self, port: int = 8765):
        self.port = int(port)
        self._httpd: ThreadingHTTPServer | None = None
        self._server_thread: threading.Thread | None = None
        self._tunnel_proc: subprocess.Popen | None = None
        self._tunnel_thread: threading.Thread | None = None
        self._running = False
        self._public_url = ""
        self._tunnel_status = "Kapalı"
        self._lock = threading.Lock()

        self._tokens: dict[str, float] = {}   # token -> expires_at (monotonic)
        self._token_ttl_sec = 24 * 3600       # 24 saat oturum ömrü
        self._failed_auth: dict[str, list[float]] = {}  # ip -> fail timestamps
        self._locked_ips: dict[str, float] = {}         # ip -> unlock_at (monotonic)
        self._logs: deque[dict] = deque(maxlen=120)
        self._log_seq = 0
        self._notifications: deque[dict] = deque(maxlen=30)
        self._notif_seq = 0
        self._reset_otp_hash = ""
        self._reset_otp_expires = 0.0
        self._reset_otp_attempts = 0
        self._pair_codes: dict[str, float] = {}     # one-time QR pair code -> unix expires_at
        self._shutdown_scheduled_at: float = 0.0    # unix timestamp if PC shutdown timer active

        # Telefona gerçek Gemini Live ses aktarımı (24 kHz PCM -> WAV)
        self._pcm_chunks: list[bytes] = []
        self._pcm_bytes = 0
        self._audio_seq = 0
        self._latest_wav: bytes = b""

        # Callbacks wired by main.py / ui.py
        self.on_command = None          # fn(text: str)
        self.on_status_change = None    # fn(info: dict)
        self.get_ui_state = None        # fn() -> str
        self.on_notes_changed = None    # fn(notes: list[dict])
        self.on_file_received = None    # fn(info: dict)
        self.username, self._pass_salt, self._pass_hash, self._sync_topic, self.gmail = self._load_credentials()

    def get_candidate_urls(self) -> list[str]:
        """Telefonun deneyebileceği tüm erişilebilir PC adreslerini öncelik sırasıyla döndürür."""
        ts = _get_tailscale_info(self.port)
        raw_list = [
            self._public_url.rstrip("/") if self._public_url else "",
            ts["url"].rstrip("/") if ts.get("url") else "",
            *_get_all_lan_urls(self.port),
        ]
        out: list[str] = []
        for u in raw_list:
            if u and u not in out:
                out.append(u)
        return out

    def create_pair_uri(self, ttl_sec: int = 180) -> dict:
        """Tek kullanımlık çoklu-adres (Cloudflare HTTPS + Tailscale + Wi-Fi LAN) QR eşleştirme URI'si üretir."""
        # Tünel yeni başladıysa Cloudflare HTTPS URL'sinin hazır olması için kısa bekle
        if self._running and not self._public_url and self._tunnel_thread and self._tunnel_thread.is_alive():
            for _ in range(15):
                if self._public_url:
                    break
                time.sleep(0.2)
        code = secrets.token_urlsafe(24)
        exp = int(time.time()) + max(60, int(ttl_sec))
        with self._lock:
            now = time.time()
            self._pair_codes = {k: v for k, v in self._pair_codes.items() if v > now}
            self._pair_codes[code] = float(exp)
        ts = _get_tailscale_info(self.port)
        lan_url = f"http://{_get_lan_ip()}:{self.port}"
        relay_base = (ts["url"] or lan_url).rstrip("/")
        candidates = self.get_candidate_urls()
        base_url = (candidates[0] if candidates else lan_url).rstrip("/")
        payload = {
            "v": 2,
            "server": base_url,
            "public_url": self._public_url.rstrip("/") if self._public_url else "",
            "tailscale_url": ts["url"],
            "lan_url": lan_url,
            "wol_relay_url": f"{relay_base}/api/wol_relay",
            "candidates": candidates,
            "lan_broadcast": _get_lan_broadcast_ip(),
            "mac": _get_primary_mac_address(),
            "code": code,
            "exp": exp,
        }
        raw = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        encoded = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
        return {
            "ok": True,
            "uri": f"vorion://pair?d={encoded}",
            "expires_at": exp,
            "server": base_url,
            "public_url": self._public_url,
            "tailscale_url": ts["url"],
            "candidates": candidates,
            "code": code,
        }

    def claim_pair_code(self, code: str) -> bool:
        clean = str(code or "").strip()
        if not clean:
            return False
        now = time.time()
        with self._lock:
            exp = self._pair_codes.pop(clean, None)
            if exp is None or exp < now:
                return False
            return True

    def get_shutdown_status(self) -> dict:
        now = time.time()
        active = self._shutdown_scheduled_at > now
        if not active:
            self._shutdown_scheduled_at = 0.0
        return {
            "ok": True,
            "active": active,
            "scheduled_at": int(self._shutdown_scheduled_at) if active else 0,
            "remaining_sec": int(self._shutdown_scheduled_at - now) if active else 0,
        }

    def schedule_pc_shutdown(self, action: str, minutes: int | None = None) -> dict:
        act = str(action or "").strip().lower()
        mapping = {"now": 0, "30m": 1800, "60m": 3600}
        if act == "cancel":
            try:
                if sys.platform.startswith("win"):
                    subprocess.run(["shutdown", "/a"], capture_output=True, timeout=5)
                elif sys.platform == "darwin":
                    subprocess.run(["killall", "shutdown"], capture_output=True, timeout=5)
                else:
                    subprocess.run(["shutdown", "-c"], capture_output=True, timeout=5)
                self._shutdown_scheduled_at = 0.0
                self.push_log("SYS: Zamanlanmış bilgisayar kapatma iptal edildi.")
                return {"ok": True, "message": "Zamanlanmış PC kapatma iptal edildi.", "scheduled_at": 0}
            except Exception as exc:
                return {"ok": False, "message": f"İptal edilemedi: {exc}", "scheduled_at": 0}

        sec: int | None = None
        if minutes is not None and str(minutes).strip() != "":
            try:
                m_val = max(0, min(1440, int(float(minutes))))
                sec = m_val * 60
            except Exception:
                sec = None
        elif act in mapping:
            sec = mapping[act]
        elif act.endswith("m") and act[:-1].isdigit():
            sec = max(0, min(1440, int(act[:-1]))) * 60
        elif act.isdigit():
            sec = max(0, min(1440, int(act))) * 60

        if sec is None:
            return {"ok": False, "message": "Geçersiz kapatma süresi (now, 30m, 60m, custom dakika veya cancel).", "scheduled_at": 0}

        try:
            if sys.platform.startswith("win"):
                subprocess.run(["shutdown", "/s", "/t", str(sec)], capture_output=True, timeout=5, check=False)
            elif sys.platform == "darwin":
                mins = max(1, sec // 60) if sec > 0 else "now"
                subprocess.Popen(["shutdown", "-h", f"+{mins}" if isinstance(mins, int) else "now"])
            else:
                mins = max(1, sec // 60) if sec > 0 else "now"
                subprocess.Popen(["shutdown", "-h", f"+{mins}" if isinstance(mins, int) else "now"])

            scheduled_at = int(time.time()) + sec if sec > 0 else int(time.time())
            self._shutdown_scheduled_at = float(scheduled_at) if sec > 0 else 0.0
            label = "şimdi" if sec == 0 else (f"{sec // 60} dakika sonra")
            msg = f"Bilgisayar {label} kapanacak şekilde ayarlandı."
            self.push_log(f"SYS: PC Kapatma: {msg}")
            # Hemen kapatılıyorsa istemci yanıtı aldıktan 0.65 sn sonra uzaktan sunucuyu kapat ki telefondaki bağlantı temizce kopsun
            if sec == 0:
                threading.Timer(0.65, self.stop).start()
            return {"ok": True, "message": msg, "scheduled_at": scheduled_at, "disconnect_now": sec == 0}
        except Exception as exc:
            return {"ok": False, "message": f"Kapatma komutu çalıştırılamadı: {exc}", "scheduled_at": 0}

    def _load_credentials(self) -> tuple[str, str, str, str, str]:
        u = str(get_app_config_value("remote_username", "") or "").strip()
        s = str(get_app_config_value("remote_pass_salt", "") or "").strip()
        h = str(get_app_config_value("remote_pass_hash", "") or "").strip()
        t = str(get_app_config_value("remote_sync_topic", "") or "").strip()
        g = str(get_app_config_value("remote_gmail", "") or "").strip()
        return u, s, h, t, g

    def has_credentials(self) -> bool:
        return bool(self.username and self._pass_salt and self._pass_hash)

    @staticmethod
    def _derive_sync_topic(username: str, password: str) -> str:
        raw = f"vorion_sync_v1:{username.strip().lower()}:{password.strip()}".encode("utf-8")
        return "vorion-sync-" + hashlib.sha256(raw).hexdigest()[:28]

    @staticmethod
    def _hash_password(password: str, salt_b64: str, iterations: int = 210_000) -> str:
        salt = base64.b64decode(salt_b64.encode("ascii"))
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
        return base64.b64encode(dk).decode("ascii")

    def set_credentials(
        self,
        username: str,
        password: str,
        gmail: str = "",
        gmail_app_pass: str = "",
    ) -> tuple[bool, str]:
        u = (username or "").strip()
        p = (password or "").strip()
        g = (gmail or "").strip()
        gap = (gmail_app_pass or "").strip().replace(" ", "")
        if len(u) < 2:
            return False, "Kullanıcı adı en az 2 karakter olmalıdır."
        if len(p) < 4:
            return False, "Şifre en az 4 karakter olmalıdır."
        if g and "@" not in g:
            return False, "Geçerli bir Gmail adresi girin."
        salt_b64 = base64.b64encode(os.urandom(16)).decode("ascii")
        iters = 210_000
        pass_hash = self._hash_password(p, salt_b64, iterations=iters)
        sync_topic = self._derive_sync_topic(u, p)
        updates = {
            "remote_username": u,
            "remote_pass_salt": salt_b64,
            "remote_pass_hash": pass_hash,
            "remote_pass_iters": iters,
            "remote_sync_topic": sync_topic,
        }
        if g:
            updates["remote_gmail"] = g
            self.gmail = g
        if gap:
            updates["remote_gmail_app_pass"] = gap
        save_app_config(updates)
        self.username = u
        self._pass_salt = salt_b64
        self._pass_hash = pass_hash
        self._sync_topic = sync_topic
        with self._lock:
            self._tokens.clear()
            self._failed_auth.clear()
            self._locked_ips.clear()
        if self._running and self._public_url:
            threading.Thread(target=self._publish_discovery_url, args=(self._public_url,), daemon=True).start()
        self._notify_status()
        return True, f"Hesap kaydedildi ({u})."

    def change_current_password(self, current_password: str, new_password: str) -> tuple[bool, str]:
        if not self.has_credentials():
            return False, "Henüz kayıtlı bir hesap yok."
        if not self.verify_credentials(self.username, current_password):
            return False, "Mevcut şifre hatalı."
        return self.set_credentials(self.username, new_password, gmail=self.gmail)

    def request_password_reset(self, gmail_input: str = "") -> tuple[bool, str]:
        saved_gmail = (self.gmail or str(get_app_config_value("remote_gmail", "") or "")).strip()
        app_pass = str(get_app_config_value("remote_gmail_app_pass", "") or "").strip()
        if not saved_gmail:
            return False, "Kayıtlı Gmail adresi bulunamadı. Önce Mobil Erişim sekmesinden Gmail adresinizi kaydedin."
        if gmail_input and gmail_input.strip().lower() != saved_gmail.lower():
            return False, "Girilen Gmail adresi kayıtlı adresle eşleşmiyor."
        if not app_pass:
            return False, "Gmail Uygulama Şifresi ayarlanmamış. Google Hesabı → Güvenlik → Uygulama Şifreleri bölümünden alıp Mobil Erişim'e girin."

        code = f"{secrets.randbelow(900000) + 100000}"
        code_hash = hashlib.sha256(code.encode("utf-8")).hexdigest()
        with self._lock:
            self._reset_otp_hash = code_hash
            self._reset_otp_expires = time.monotonic() + 600.0  # 10 dakika geçerli
            self._reset_otp_attempts = 0

        try:
            msg = EmailMessage()
            msg["Subject"] = "V.O.R.I.O.N — Şifre Sıfırlama Doğrulama Kodu"
            msg["From"] = saved_gmail
            msg["To"] = saved_gmail
            msg.set_content(
                f"Merhaba {self.username or 'VORION Kullanıcısı'},\n\n"
                f"V.O.R.I.O.N şifre sıfırlama kodunuz: {code}\n\n"
                "Bu kod 10 dakika boyunca geçerlidir. Bu isteği siz yapmadıysanız bu e-postayı dikkate almayın.\n"
                "— Vorion Robotics"
            )
            ctx = ssl.create_default_context()
            try:
                with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15, context=ctx) as smtp:
                    smtp.login(saved_gmail, app_pass)
                    smtp.send_message(msg)
            except ssl.SSLError:
                with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15, context=ssl._create_unverified_context()) as smtp:
                    smtp.login(saved_gmail, app_pass)
                    smtp.send_message(msg)
            masked = saved_gmail[:2] + "***@" + saved_gmail.split("@")[-1]
            self.push_log(f"SYS: Şifre sıfırlama kodu {masked} adresine gönderildi.")
            return True, f"6 haneli doğrulama kodu {masked} adresine gönderildi (10 dk geçerli)."
        except Exception as exc:
            return False, f"Gmail gönderim hatası: {exc}"

    def verify_reset_and_change_password(self, code: str, new_password: str) -> tuple[bool, str]:
        clean_code = "".join(ch for ch in (code or "") if ch.isdigit())
        new_p = (new_password or "").strip()
        if len(clean_code) != 6:
            return False, "Lütfen 6 haneli doğrulama kodunu eksiksiz girin."
        if len(new_p) < 4:
            return False, "Yeni şifre en az 4 karakter olmalıdır."
        now = time.monotonic()
        with self._lock:
            if not self._reset_otp_hash or now > self._reset_otp_expires:
                self._reset_otp_hash = ""
                return False, "Doğrulama kodunun süresi dolmuş veya kod oluşturulmamış."
            self._reset_otp_attempts += 1
            if self._reset_otp_attempts > 5:
                self._reset_otp_hash = ""
                return False, "Çok fazla hatalı kod denemesi. Yeni kod isteyin."
            cand_hash = hashlib.sha256(clean_code.encode("utf-8")).hexdigest()
            if not hmac.compare_digest(cand_hash, self._reset_otp_hash):
                return False, "Doğrulama kodu hatalı."
            self._reset_otp_hash = ""
            self._reset_otp_expires = 0.0
        ok, msg = self.set_credentials(self.username, new_p, gmail=self.gmail)
        if ok:
            return True, "Şifreniz başarıyla değiştirildi! Yeni şifrenizle giriş yapabilirsiniz."
        return False, msg

    def push_notification(self, title: str, body: str):
        with self._lock:
            self._notif_seq += 1
            self._notifications.append({
                "id": self._notif_seq,
                "title": str(title or "V.O.R.I.O.N"),
                "body": str(body or ""),
                "ts": time.strftime("%H:%M"),
            })
        self.push_log(f"SYS: 🔔 {title} — {body}")

    def _publish_discovery_url(self, url: str) -> bool:
        if not self._sync_topic or not url:
            return False
        endpoint = f"https://ntfy.sh/{self._sync_topic}"
        data = url.encode("utf-8")
        for ctx in (None, ssl._create_unverified_context()):
            try:
                req = urllib.request.Request(
                    endpoint,
                    data=data,
                    method="POST",
                    headers={"User-Agent": "VORION-Sync/1.0"},
                )
                urllib.request.urlopen(req, timeout=12, context=ctx).read()
                return True
            except Exception:
                continue
        return False

    def verify_credentials(self, username: str, password: str) -> bool:
        if not self.has_credentials():
            return False
        u = (username or "").strip().lower()
        if not hmac.compare_digest(u, self.username.lower()):
            return False
        try:
            stored_iters = int(get_app_config_value("remote_pass_iters", 120_000) or 120_000)
            cand = self._hash_password((password or "").strip(), self._pass_salt, iterations=stored_iters)
            return hmac.compare_digest(cand, self._pass_hash)
        except Exception:
            return False

    def _check_rate_limit(self, ip: str) -> tuple[bool, int]:
        now = time.monotonic()
        with self._lock:
            unlock_at = self._locked_ips.get(ip, 0.0)
            if unlock_at > now:
                return False, int(unlock_at - now) + 1
            if unlock_at:
                self._locked_ips.pop(ip, None)
            return True, 0

    def _record_auth_failure(self, ip: str):
        now = time.monotonic()
        locked = False
        with self._lock:
            hist = [t for t in self._failed_auth.get(ip, []) if now - t < 600.0]
            hist.append(now)
            self._failed_auth[ip] = hist
            if len(hist) >= 5:
                self._locked_ips[ip] = now + 300.0  # 5 dakika kilit
                self._failed_auth[ip] = []
                locked = True
        if locked:
            # push_log kendi kilidini alır; deadlock olmaması için kilit dışında çağrılır
            self.push_log(f"SYS: ⚠️ Güvenlik: {ip} adresinden 5 hatalı giriş denemesi — 5 dk engellendi.")

    def _clear_auth_failures(self, ip: str):
        with self._lock:
            self._failed_auth.pop(ip, None)
            self._locked_ips.pop(ip, None)

    def push_audio_chunk(self, pcm_bytes: bytes):
        if not pcm_bytes or not self._running:
            return
        with self._lock:
            # Maksimum ~4.5 MB (~95 saniye 24kHz mono 16-bit PCM)
            if self._pcm_bytes < 4_500_000:
                self._pcm_chunks.append(pcm_bytes)
                self._pcm_bytes += len(pcm_bytes)

    def finalize_audio_turn(self, sample_rate: int = 24000):
        with self._lock:
            if not self._pcm_chunks:
                return
            pcm = b"".join(self._pcm_chunks)
            self._pcm_chunks.clear()
            self._pcm_bytes = 0
        try:
            buf = io.BytesIO()
            with wave.open(buf, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(sample_rate)
                wf.writeframes(pcm)
            wav_bytes = buf.getvalue()
            with self._lock:
                self._audio_seq += 1
                self._latest_wav = wav_bytes
        except Exception:
            pass

    def push_log(self, text: str):
        clean = str(text or "").strip()
        if not clean:
            return
        with self._lock:
            self._log_seq += 1
            self._logs.append({"id": self._log_seq, "text": clean, "ts": time.strftime("%H:%M")})

    def get_info(self) -> dict:
        ts = _get_tailscale_info(self.port)
        return {
            "running": self._running,
            "local_url": f"http://{_get_lan_ip()}:{self.port}" if self._running else "",
            "public_url": self._public_url,
            "tailscale_active": ts["active"],
            "tailscale_ip": ts["ip"],
            "tailscale_url": ts["url"],
            "pc_mac": _get_primary_mac_address(),
            "lan_broadcast": _get_lan_broadcast_ip(),
            "tunnel_status": self._tunnel_status,
            "username": self.username,
            "gmail": self.gmail,
            "has_account": self.has_credentials(),
        }

    def _notify_status(self):
        if self.on_status_change:
            try:
                self.on_status_change(self.get_info())
            except Exception:
                pass

    def _verify_token_str(self, tok: str) -> bool:
        tok = (tok or "").strip()
        if not tok:
            return False
        now = time.monotonic()
        with self._lock:
            # Süresi dolmuş tokenları temizle
            expired = [k for k, exp in self._tokens.items() if exp <= now]
            for k in expired:
                self._tokens.pop(k, None)
            for valid_tok in self._tokens:
                if hmac.compare_digest(tok, valid_tok):
                    return True
            return False

    def _revoke_token(self, tok: str):
        tok = (tok or "").strip()
        if not tok:
            return
        with self._lock:
            self._tokens.pop(tok, None)

    def _verify_auth(self, headers) -> bool:
        auth = (headers.get("Authorization") or "").strip()
        if auth.lower().startswith("bearer "):
            if self._verify_token_str(auth[7:].strip()):
                return True
        return False

    def _handle_natural_command(self, text: str) -> str:
        low = text.lower()
        self.push_log(f"Mobil: {text}")

        # Hızlı doğrudan Windows klasör/sistem komutları (anında çalışır)
        if any(k in low for k in ("indirilenler", "downloads")) and any(v in low for v in ("aç", "ac", "göster", "goster")):
            _, msg = _open_known_folder("downloads")
            self.push_log(f"VORION: {msg}")
            return msg
        if any(k in low for k in ("masaüstü", "masaustu", "desktop")) and any(v in low for v in ("aç", "ac", "göster", "goster")):
            _, msg = _open_known_folder("desktop")
            self.push_log(f"VORION: {msg}")
            return msg
        if any(k in low for k in ("belgeler", "documents")) and any(v in low for v in ("aç", "ac", "göster", "goster")):
            _, msg = _open_known_folder("documents")
            self.push_log(f"VORION: {msg}")
            return msg
        if any(k in low for k in ("bilgisayarı kilitle", "ekranı kilitle", "pc kilitle", "kilitle")):
            _, msg = _lock_workstation()
            self.push_log(f"VORION: {msg}")
            return msg

        # Diğer tüm komutları doğrudan VORION'un ana yapay zeka akışına ilet
        if self.on_command:
            threading.Thread(target=self.on_command, args=(text,), daemon=True).start()
            return "Komut bilgisayardaki VORION'a iletildi."
        return "VORION oturumu şu an aktif değil."

    def _handle_quick_action(self, action: str) -> str:
        if action == "open_downloads":
            _, msg = _open_known_folder("downloads")
            return msg
        if action == "open_desktop":
            _, msg = _open_known_folder("desktop")
            return msg
        if action == "open_documents":
            _, msg = _open_known_folder("documents")
            return msg
        if action == "lock_pc":
            _, msg = _lock_workstation()
            return msg
        if action == "sleep_pc":
            _, msg = _sleep_workstation()
            return msg
        if action == "shutdown_pc":
            _, msg = _shutdown_workstation()
            return msg
        if action in ("media_play_pause", "media_next", "media_prev"):
            from actions.media import control_media
            m_map = {"media_play_pause": "play_pause", "media_next": "next", "media_prev": "prev"}
            return control_media(m_map[action])
        if action == "analyze_screen":
            if self.on_command:
                threading.Thread(
                    target=self.on_command,
                    args=("Ekranımı analiz et, şu an ekranda ne görüyorsun?",),
                    daemon=True,
                ).start()
                return "Ekran analizi başlatıldı, sonuç sohbete düşecek."
            return "VORION oturumu hazır değil."
        return f"Bilinmeyen işlem: {action}"

    # ── HTTP Server ──────────────────────────────────────────────────────────
    def start(self, with_tunnel: bool = True) -> dict:
        if self._running:
            if with_tunnel and not self._public_url and not self._tunnel_proc:
                self._start_tunnel_async()
            return self.get_info()

        server_ref = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                pass  # Sessiz HTTP logu

            def _cors_headers(self):
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
                self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("X-Frame-Options", "DENY")
                self.send_header("Referrer-Policy", "no-referrer")
                self.send_header("Content-Security-Policy", "default-src 'self' 'unsafe-inline' data: blob: https: http:; frame-ancestors 'none'")
                self.send_header("Permissions-Policy", "geolocation=(self), camera=(self), microphone=(self), payment=(), usb=()")

            def _client_ip(self) -> str:
                cf_ip = (self.headers.get("CF-Connecting-IP") or "").strip()
                if cf_ip:
                    return cf_ip
                xff = (self.headers.get("X-Forwarded-For") or "").split(",")[0].strip()
                if xff:
                    return xff
                return str(self.client_address[0] if self.client_address else "unknown")

            def do_OPTIONS(self):
                self.send_response(204)
                self._cors_headers()
                self.end_headers()

            def _send_json(self, code: int, payload: dict):
                raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                self.send_response(code)
                self._cors_headers()
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(raw)

            def _read_json(self) -> dict:
                length = int(self.headers.get("Content-Length", "0") or 0)
                if length <= 0 or length > 45_000_000:
                    return {}
                try:
                    return json.loads(self.rfile.read(length).decode("utf-8"))
                except Exception:
                    return {}

            def do_GET(self):
                parsed = urlparse(self.path)
                path = parsed.path

                if path in ("/", "/index.html"):
                    html_file = resource_path("mobile_ui", "index.html")
                    if not html_file.exists():
                        self._send_json(404, {"error": "mobile_ui/index.html bulunamadı"})
                        return
                    raw = html_file.read_bytes()
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                    return

                if path == "/manifest.json":
                    manifest = {
                        "name": "V.O.R.I.O.N Mobil",
                        "short_name": "VORION",
                        "start_url": "/",
                        "display": "standalone",
                        "background_color": "#050608",
                        "theme_color": "#050608",
                        "icons": [{"src": "/icon.png", "sizes": "512x512", "type": "image/png"}],
                    }
                    self._send_json(200, manifest)
                    return

                if path == "/sw.js":
                    sw_file = resource_path("mobile_ui", "sw.js")
                    if sw_file.exists():
                        raw = sw_file.read_bytes()
                        self.send_response(200)
                        self.send_header("Content-Type", "application/javascript; charset=utf-8")
                        self.send_header("Service-Worker-Allowed", "/")
                        self.send_header("Cache-Control", "no-cache")
                        self.send_header("Content-Length", str(len(raw)))
                        self.end_headers()
                        self.wfile.write(raw)
                        return
                    self.send_response(404)
                    self.end_headers()
                    return

                if path == "/vorion_modules.js":
                    mod_file = resource_path("mobile_ui", "vorion_modules.js")
                    if mod_file.exists():
                        raw = mod_file.read_bytes()
                        self.send_response(200)
                        self.send_header("Content-Type", "application/javascript; charset=utf-8")
                        self.send_header("Cache-Control", "no-store")
                        self.send_header("Content-Length", str(len(raw)))
                        self.end_headers()
                        self.wfile.write(raw)
                        return
                    self.send_response(404)
                    self.end_headers()
                    return

                if path == "/icon.png":
                    icon_file = resource_path("Icon", "vorion.png")
                    if icon_file.exists():
                        raw = icon_file.read_bytes()
                        self.send_response(200)
                        self.send_header("Content-Type", "image/png")
                        self.send_header("Content-Length", str(len(raw)))
                        self.end_headers()
                        self.wfile.write(raw)
                        return
                    self.send_response(404)
                    self.end_headers()
                    return

                if path == "/api/auth_info":
                    self._send_json(200, {"configured": server_ref.has_credentials()})
                    return

                if path == "/api/stream":
                    qs = parse_qs(parsed.query)
                    tok = (qs.get("token") or [""])[0]
                    if not (server_ref._verify_auth(self.headers) or server_ref._verify_token_str(tok)):
                        self._send_json(401, {"error": "Yetkisiz erişim"})
                        return
                    try:
                        fps = max(1, min(8, int((qs.get("fps") or ["4"])[0])))
                    except ValueError:
                        fps = 4
                    try:
                        quality = max(30, min(85, int((qs.get("q") or ["55"])[0])))
                    except ValueError:
                        quality = 55
                    try:
                        max_w = max(640, min(1440, int((qs.get("w") or ["1024"])[0])))
                    except ValueError:
                        max_w = 1024

                    self.send_response(200)
                    self._cors_headers()
                    self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
                    self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
                    self.send_header("Pragma", "no-cache")
                    self.end_headers()

                    interval = 1.0 / fps
                    while server_ref._running:
                        t0 = time.time()
                        jpg = _capture_jpeg_bytes(max_w=max_w, quality=quality)
                        if jpg:
                            try:
                                header = (
                                    b"--frame\r\n"
                                    b"Content-Type: image/jpeg\r\n"
                                    + f"Content-Length: {len(jpg)}\r\n\r\n".encode("ascii")
                                )
                                self.wfile.write(header + jpg + b"\r\n")
                                self.wfile.flush()
                            except Exception:
                                break
                        elapsed = time.time() - t0
                        if elapsed < interval:
                            time.sleep(interval - elapsed)
                    return

                if path == "/api/audio":
                    qs = parse_qs(parsed.query)
                    tok = (qs.get("token") or [""])[0]
                    if not (server_ref._verify_auth(self.headers) or server_ref._verify_token_str(tok)):
                        self._send_json(401, {"error": "Yetkisiz erişim"})
                        return
                    with server_ref._lock:
                        wav_data = server_ref._latest_wav
                    if not wav_data:
                        self.send_response(204)
                        self.end_headers()
                        return
                    self.send_response(200)
                    self._cors_headers()
                    self.send_header("Content-Type", "audio/wav")
                    self.send_header("Content-Length", str(len(wav_data)))
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    self.wfile.write(wav_data)
                    return

                if path == "/api/file":
                    qs = parse_qs(parsed.query)
                    tok = (qs.get("token") or [""])[0]
                    fid = (qs.get("id") or [""])[0]
                    if not (server_ref._verify_auth(self.headers) or server_ref._verify_token_str(tok)):
                        self._send_json(401, {"error": "Yetkisiz erişim"})
                        return
                    rec, fpath = study.get_file_record(fid)
                    if not rec or not fpath:
                        self._send_json(404, {"error": "Dosya bulunamadı"})
                        return
                    raw = fpath.read_bytes()
                    self.send_response(200)
                    self._cors_headers()
                    self.send_header("Content-Type", rec.get("mime") or "application/octet-stream")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                    return

                if not server_ref._verify_auth(self.headers):
                    self._send_json(401, {"error": "Yetkisiz erişim"})
                    return

                if path == "/api/library":
                    self._send_json(200, {
                        "notebooks": study.list_notebooks(),
                        "files": study.list_files(),
                        "chats": study.list_chats(),
                    })
                    return

                if path == "/api/chat":
                    qs = parse_qs(parsed.query)
                    cid = (qs.get("id") or [""])[0]
                    ch = study.get_chat(cid)
                    self._send_json(200 if ch else 404, ch or {"error": "Sohbet bulunamadı"})
                    return

                if path == "/api/clipboard":
                    try:
                        import pyperclip
                        txt = pyperclip.paste() or ""
                    except Exception:
                        txt = ""
                    self._send_json(200, {"ok": True, "text": txt})
                    return

                if path == "/api/notes":
                    self._send_json(200, {"ok": True, "notes": load_shared_notes()})
                    return

                if path == "/api/mobile_bootstrap":
                    self._send_json(200, {
                        "ok": True,
                        **_build_mobile_autofill_bundle(server_ref.port),
                        "transfers_folder": str(_get_transfers_dir()),
                    })
                    return

                if path == "/api/transfers":
                    self._send_json(200, {
                        "ok": True,
                        "folder": str(_get_transfers_dir()),
                        "files": list_transferred_files(limit=25),
                    })
                    return

                if path == "/api/advanced_settings":
                    self._send_json(200, {
                        "ok": True,
                        "services": media_generation.get_advanced_services_status(),
                        "expert": expert_modes.get_active_expert_state(),
                        "expert_modes": expert_modes.list_expert_modes(),
                    })
                    return

                if path == "/api/expert_modes":
                    self._send_json(200, {
                        "ok": True,
                        "active": expert_modes.get_active_expert_state(),
                        "modes": expert_modes.list_expert_modes(),
                        "rewrite_levels": list(expert_modes.REWRITE_LEVELS.values()),
                    })
                    return

                if path == "/api/drive/files":
                    qs = parse_qs(parsed.query)
                    q = (qs.get("q") or [""])[0]
                    res = drive_service.list_drive_files(query=q)
                    self._send_json(200, res)
                    return

                if path == "/api/status":
                    since = 0
                    since_notif = 0
                    qs = parse_qs(parsed.query)
                    try:
                        since = int((qs.get("since") or ["0"])[0])
                    except ValueError:
                        since = 0
                    try:
                        since_notif = int((qs.get("since_notif") or ["0"])[0])
                    except ValueError:
                        since_notif = 0
                    with server_ref._lock:
                        logs = [x for x in server_ref._logs if x["id"] > since]
                        notifs = [n for n in server_ref._notifications if n["id"] > since_notif]
                        audio_id = server_ref._audio_seq
                    batt = psutil.sensors_battery()
                    disk_root = (os.environ.get("SystemDrive", "C:") + "\\") if sys.platform.startswith("win") else "/"
                    st = server_ref.get_ui_state() if server_ref.get_ui_state else "AKTİF"
                    try:
                        from core.dual_wake_guard import is_pc_actively_used
                        pc_active_recently = is_pc_actively_used(120.0)
                    except Exception:
                        pc_active_recently = False
                    self._send_json(200, {
                        "state": st,
                        "username": server_ref.username,
                        "cpu": psutil.cpu_percent(),
                        "ram": psutil.virtual_memory().percent,
                        "disk": psutil.disk_usage(disk_root).percent,
                        "battery": batt.percent if batt else 100.0,
                        "active_window": _get_active_window_title(),
                        "pc_active_recently": pc_active_recently,
                        "latest_audio_id": audio_id,
                        "logs": logs,
                        "notifications": notifs,
                    })
                    return

                if path == "/api/pc_shutdown":
                    self._send_json(200, server_ref.get_shutdown_status())
                    return

                if path == "/api/tasks":
                    from services import task_queue
                    self._send_json(200, {"ok": True, "tasks": task_queue.list_tasks(25)})
                    return

                if path == "/api/task":
                    from services import task_queue
                    qs = parse_qs(parsed.query)
                    tid = (qs.get("id") or [""])[0]
                    res = task_queue.get(tid)
                    self._send_json(200 if res.get("ok") else 404, res)
                    return

                if path == "/api/update_check":
                    from services import update_checker
                    from core.auto_updater import CURRENT_VERSION
                    self._send_json(200, update_checker.check_latest(CURRENT_VERSION))
                    return

                if path == "/api/morning_brief":
                    from services import morning_brief
                    self._send_json(200, morning_brief.build_morning_brief())
                    return

                if path == "/api/mail_summary":
                    from services import mail_service
                    self._send_json(200, mail_service.get_unread_emails(max_results=5))
                    return

                if path == "/api/clipboard":
                    try:
                        import pyperclip
                        txt = str(pyperclip.paste() or "")
                        self._send_json(200, {"ok": True, "text": txt[:8000]})
                    except Exception as exc:
                        self._send_json(500, {"ok": False, "error": f"PC panosu okunamadı: {exc}"})
                    return

                if path == "/api/screenshot":
                    jpg = _capture_jpeg_bytes()
                    if not jpg:
                        self._send_json(500, {"error": "Ekran görüntüsü alınamadı"})
                        return
                    self.send_response(200)
                    self.send_header("Content-Type", "image/jpeg")
                    self.send_header("Content-Length", str(len(jpg)))
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    self.wfile.write(jpg)
                    return

                self._send_json(404, {"error": "Bulunamadı"})

            def do_POST(self):
                path = urlparse(self.path).path
                body = self._read_json()

                if path == "/api/auth":
                    client_ip = self._client_ip()
                    allowed, wait_sec = server_ref._check_rate_limit(client_ip)
                    if not allowed:
                        self._send_json(429, {"ok": False, "error": f"Çok fazla hatalı deneme. {wait_sec} saniye sonra tekrar deneyin."})
                        return
                    if not server_ref.has_credentials():
                        self._send_json(403, {"ok": False, "error": "Önce bilgisayardaki VORION Mobil Erişim sekmesinden kullanıcı adı ve şifre oluşturun."})
                        return
                    u_in = str(body.get("username", "")).strip()
                    p_in = str(body.get("password", "")).strip()
                    if server_ref.verify_credentials(u_in, p_in):
                        server_ref._clear_auth_failures(client_ip)
                        tok = secrets.token_urlsafe(32)
                        with server_ref._lock:
                            server_ref._tokens[tok] = time.monotonic() + server_ref._token_ttl_sec
                        self._send_json(200, {
                            "ok": True,
                            "token": tok,
                            "username": server_ref.username,
                            **_build_mobile_autofill_bundle(server_ref.port),
                        })
                    else:
                        server_ref._record_auth_failure(client_ip)
                        self._send_json(401, {"ok": False, "error": "Kullanıcı adı veya şifre hatalı."})
                    return

                if path == "/api/forgot_password":
                    client_ip = self._client_ip()
                    allowed, wait_sec = server_ref._check_rate_limit(client_ip)
                    if not allowed:
                        self._send_json(429, {"ok": False, "error": f"Çok fazla deneme. {wait_sec} sn sonra tekrar deneyin."})
                        return
                    ok, msg = server_ref.request_password_reset(str(body.get("gmail", "")))
                    if not ok:
                        server_ref._record_auth_failure(client_ip)
                    self._send_json(200 if ok else 400, {"ok": ok, "message": msg, "error": "" if ok else msg})
                    return

                if path == "/api/reset_password":
                    client_ip = self._client_ip()
                    allowed, wait_sec = server_ref._check_rate_limit(client_ip)
                    if not allowed:
                        self._send_json(429, {"ok": False, "error": f"Çok fazla deneme. {wait_sec} sn sonra tekrar deneyin."})
                        return
                    ok, msg = server_ref.verify_reset_and_change_password(
                        str(body.get("code", "")),
                        str(body.get("new_password", "")),
                    )
                    if ok:
                        server_ref._clear_auth_failures(client_ip)
                    else:
                        server_ref._record_auth_failure(client_ip)
                    self._send_json(200 if ok else 400, {"ok": ok, "message": msg, "error": "" if ok else msg})
                    return

                if path == "/api/pair_claim":
                    client_ip = self._client_ip()
                    allowed, wait_sec = server_ref._check_rate_limit(client_ip)
                    if not allowed:
                        self._send_json(429, {"ok": False, "error": f"Çok fazla deneme. {wait_sec} sn sonra tekrar deneyin."})
                        return
                    code_in = str(body.get("code", "") or "").strip()
                    if server_ref.claim_pair_code(code_in):
                        server_ref._clear_auth_failures(client_ip)
                        tok = secrets.token_urlsafe(32)
                        with server_ref._lock:
                            server_ref._tokens[tok] = time.monotonic() + server_ref._token_ttl_sec
                        cb_paired = getattr(server_ref, "on_pair_claimed", None)
                        if callable(cb_paired):
                            try:
                                cb_paired({"ip": client_ip, "ts": time.time()})
                            except Exception:
                                pass
                        self._send_json(200, {
                            "ok": True,
                            "token": tok,
                            "username": server_ref.username or "vorion",
                            **_build_mobile_autofill_bundle(server_ref.port),
                        })
                    else:
                        server_ref._record_auth_failure(client_ip)
                        self._send_json(401, {"ok": False, "error": "Eşleştirme kodu geçersiz veya süresi dolmuş."})
                    return

                if path == "/api/logout":
                    auth = (self.headers.get("Authorization") or "").strip()
                    if auth.lower().startswith("bearer "):
                        server_ref._revoke_token(auth[7:].strip())
                    self._send_json(200, {"ok": True})
                    return

                if path == "/api/wol_relay":
                    # Tailscale (100.64.0.0/10) veya yerel ağdan gelen WOL Relay isteği
                    cip = self._client_ip()
                    is_private_or_ts = (
                        _is_tailscale_ipv4(cip)
                        or cip in ("127.0.0.1", "::1")
                        or cip.startswith(("192.168.", "10.", "172."))
                        or server_ref._verify_auth(self.headers)
                    )
                    if not is_private_or_ts:
                        self._send_json(403, {"ok": False, "error": "WOL Relay yalnızca Tailscale veya yerel ağdan kullanılabilir."})
                        return
                    ok_w, msg_w = send_wake_on_lan_packet(
                        str(body.get("mac", "") or ""),
                        str(body.get("broadcast", "") or ""),
                    )
                    if ok_w:
                        server_ref.push_log(f"SYS: ⚡ Tailscale WOL Relay → {msg_w}")
                    self._send_json(200 if ok_w else 400, {"ok": ok_w, "message": msg_w})
                    return

                if not server_ref._verify_auth(self.headers):
                    self._send_json(401, {"error": "Yetkisiz erişim"})
                    return

                if path == "/api/change_password":
                    ok, msg = server_ref.change_current_password(
                        str(body.get("current_password", "")),
                        str(body.get("new_password", "")),
                    )
                    self._send_json(200 if ok else 400, {"ok": ok, "message": msg, "error": "" if ok else msg})
                    return

                if path == "/api/clipboard":
                    txt = str(body.get("text", "") or "")
                    if not txt:
                        self._send_json(400, {"ok": False, "error": "Boş pano metni."})
                        return
                    try:
                        import pyperclip
                        pyperclip.copy(txt)
                        server_ref.push_log(f"SYS: 📋 Telefondan PC panosuna kopyalandı ({len(txt)} karakter).")
                        self._send_json(200, {"ok": True, "message": "PC panosuna kopyalandı."})
                    except Exception as exc:
                        self._send_json(500, {"ok": False, "error": f"Pano hatası: {exc}"})
                    return

                if path == "/api/notes":
                    action = str(body.get("action", "add") or "add").lower()
                    if action == "delete":
                        notes = delete_shared_note(str(body.get("id", "")))
                    else:
                        notes = add_shared_note(str(body.get("text", "")), source="mobile")
                    if server_ref.on_notes_changed:
                        try:
                            server_ref.on_notes_changed(notes)
                        except Exception:
                            pass
                    self._send_json(200, {"ok": True, "notes": notes})
                    return

                if path == "/api/command":
                    text = str(body.get("text", "")).strip()
                    if not text:
                        self._send_json(400, {"error": "Boş komut"})
                        return
                    reply = server_ref._handle_natural_command(text)
                    self._send_json(200, {"ok": True, "reply": reply})
                    return

                if path == "/api/quick_action":
                    action = str(body.get("action", "")).strip()
                    msg = server_ref._handle_quick_action(action)
                    self._send_json(200, {"ok": True, "message": msg})
                    return

                if path == "/api/input":
                    ok, msg = _execute_remote_input(body)
                    self._send_json(200 if ok else 400, {"ok": ok, "message": msg})
                    return

                if path == "/api/notebooks":
                    nb = study.create_notebook(str(body.get("title", "")))
                    self._send_json(200, {"ok": True, "notebook": nb})
                    return

                if path == "/api/chats":
                    ch = study.create_chat(str(body.get("title", "Yeni Sohbet")))
                    self._send_json(200, {"ok": True, "chat": ch})
                    return

                if path == "/api/transfer_file":
                    fname = str(body.get("filename", "") or "")
                    b64 = str(body.get("content_b64", "") or "")
                    open_after = bool(body.get("open_after", False))
                    if not b64:
                        self._send_json(400, {"ok": False, "error": "Dosya içeriği boş."})
                        return
                    try:
                        raw = base64.b64decode(b64)
                    except Exception:
                        self._send_json(400, {"ok": False, "error": "Geçersiz Base64 dosya verisi."})
                        return
                    ok, info = save_transferred_file(fname, raw, open_after=open_after)
                    if not ok:
                        self._send_json(400, {"ok": False, "error": info.get("error", "Dosya kaydedilemedi.")})
                        return
                    kb = max(1, info["size"] // 1024)
                    size_str = f"{kb / 1024:.1f} MB" if kb >= 1024 else f"{kb} KB"
                    server_ref.push_log(f"SYS: 📁 Telefondan PC'ye dosya alındı: {info['filename']} ({size_str}) → İndirilenler\\VORION_Gelen")
                    if server_ref.on_file_received:
                        try:
                            server_ref.on_file_received(info)
                        except Exception:
                            pass
                    self._send_json(200, {"ok": True, **info, "size_label": size_str})
                    return

                if path == "/api/open_transfers_folder":
                    ok, msg = _open_known_folder("transfers")
                    self._send_json(200 if ok else 500, {"ok": ok, "message": msg})
                    return

                if path == "/api/advanced_settings":
                    allowed_keys = {
                        "google_search_grounding",
                        "image_api_provider", "image_api_key",
                        "video_api_provider", "video_api_key",
                        "music_api_provider", "music_api_key",
                        "google_drive_client_id", "google_drive_client_secret", "google_drive_access_token",
                        "active_expert_mode", "language_coach_target", "language_coach_level",
                    }
                    updates = {k: v for k, v in body.items() if k in allowed_keys}
                    if updates:
                        save_app_config(updates)
                    self._send_json(200, {
                        "ok": True,
                        "services": media_generation.get_advanced_services_status(),
                        "expert": expert_modes.get_active_expert_state(),
                    })
                    return

                if path == "/api/expert_mode":
                    res = expert_modes.set_active_expert_state(
                        str(body.get("mode", "auto")),
                        str(body.get("language_target", "") or ""),
                        str(body.get("language_level", "") or ""),
                    )
                    self._send_json(200 if res.get("ok") else 400, res)
                    return

                if path == "/api/ai_chat":
                    from services import model_router, self_verify
                    prompt = str(body.get("prompt", "") or "").strip()
                    if not prompt:
                        self._send_json(400, {"ok": False, "error": "Boş mesaj."})
                        return
                    ephemeral = bool(body.get("ephemeral", False))
                    route = model_router.choose_model(prompt, has_attachments=bool(body.get("has_attachments")))
                    chosen_model = f"models/{route['model']}"
                    model_chain = (chosen_model, "models/gemini-2.5-flash") if chosen_model != "models/gemini-2.5-flash" else ("models/gemini-2.5-flash", "models/gemini-2.5-flash-lite")
                    sys_prompt = expert_modes.build_dynamic_system_prompt(
                        mode=body.get("expert_mode"),
                        language_target=str(body.get("language_target", "") or ""),
                        language_level=str(body.get("language_level", "") or ""),
                        personal_rules=body.get("personal_rules") or [],
                        ephemeral=ephemeral,
                    )
                    res = gemini_extended.gemini_chat_extended(
                        prompt,
                        history=body.get("history") or [],
                        system_instruction=sys_prompt,
                        search_grounding=body.get("search_grounding"),
                        models=model_chain,
                        fast_mode=(route["tier"] == "fast"),
                    )
                    res["model_used"] = res.get("model") or route["model"]
                    res["model_tier"] = route["tier"]
                    res["model_reason"] = route["reason"]
                    do_verify = body.get("verify")
                    if do_verify is None:
                        do_verify = bool(get_app_config_value("self_verify_enabled", True))
                    if res.get("ok") and do_verify and res.get("reply"):
                        ver = self_verify.verify_reply(res["reply"], timeout=4.0)
                        if ver.get("checks"):
                            res["verification"] = ver
                    chat_id = str(body.get("chat_id", "") or "").strip()
                    if res.get("ok") and chat_id and not ephemeral:
                        try:
                            study.append_chat_message(chat_id, "user", prompt)
                            study.append_chat_message(chat_id, "vorion", res.get("reply", ""))
                        except Exception:
                            pass
                    self._send_json(200, res)
                    return

                if path == "/api/pair_create":
                    self._send_json(200, server_ref.create_pair_uri())
                    return

                if path == "/api/pc_shutdown":
                    res = server_ref.schedule_pc_shutdown(
                        str(body.get("action", "") or ""),
                        minutes=body.get("minutes"),
                    )
                    self._send_json(200 if res.get("ok") else 400, res)
                    return

                if path == "/api/open_url":
                    import webbrowser
                    url = str(body.get("url", "") or "").strip()
                    if not url or len(url) > 2048:
                        self._send_json(400, {"ok": False, "error": "Geçersiz URL uzunluğu."})
                        return
                    parsed_u = urlparse(url)
                    if parsed_u.scheme not in ("http", "https") or not parsed_u.netloc:
                        self._send_json(400, {"ok": False, "error": "Yalnızca http veya https bağlantıları açılabilir."})
                        return
                    try:
                        webbrowser.open(url)
                        server_ref.push_log(f"SYS: 🖥 Telefondan gönderilen link tarayıcıda açıldı: {url[:80]}")
                        self._send_json(200, {"ok": True, "message": "Bağlantı bilgisayar tarayıcısında açıldı."})
                    except Exception as exc:
                        self._send_json(500, {"ok": False, "error": str(exc)})
                    return

                if path == "/api/clipboard":
                    txt = str(body.get("text", "") or "")
                    if not txt.strip():
                        self._send_json(400, {"ok": False, "error": "Panoya yazılacak metin boş."})
                        return
                    try:
                        import pyperclip
                        pyperclip.copy(txt[:8000])
                        self._send_json(200, {"ok": True, "message": "Metin PC panosuna kopyalandı."})
                    except Exception as exc:
                        self._send_json(500, {"ok": False, "error": f"PC panosuna yazılamadı: {exc}"})
                    return

                if path == "/api/voice_note_to_pc":
                    txt = str(body.get("text", "") or "").strip()
                    if not txt:
                        self._send_json(400, {"ok": False, "error": "Sesli not metni boş."})
                        return
                    try:
                        from services import voice_to_action
                        res = voice_to_action.parse_and_distribute(txt, use_ai=True)
                        self._send_json(200, res)
                    except Exception as exc:
                        self._send_json(500, {"ok": False, "error": str(exc)})
                    return

                if path == "/api/youtube_download":
                    from services import task_queue, youtube_downloader
                    url = str(body.get("url", "") or "").strip()
                    fmt = str(body.get("format", "mp4") or "mp4").strip().lower()
                    quality = str(body.get("quality", "720p") or "720p").strip()
                    if not url:
                        self._send_json(400, {"ok": False, "error": "YouTube URL boş."})
                        return
                    tid = task_queue.submit(
                        "youtube_download",
                        f"YouTube İndir ({fmt.upper()} / {quality})",
                        youtube_downloader.download_youtube,
                        url,
                        fmt,
                        quality,
                    )
                    self._send_json(200, {"ok": True, "task_id": tid})
                    return

                if path == "/api/youtube_transcript":
                    url = str(body.get("url", "") or "").strip()
                    vid = url_analyzer.extract_youtube_video_id(url) or url
                    yt = url_analyzer.fetch_youtube_transcript(vid)
                    text = yt.get("transcript", "")
                    segs = [ln for ln in text.splitlines() if ln.strip()]
                    self._send_json(200, {
                        "ok": bool(yt.get("ok") or text),
                        "title": yt.get("title", ""),
                        "text": text,
                        "segments": segs,
                        "has_transcript": bool(yt.get("has_transcript")),
                    })
                    return

                if path == "/api/tasks/submit":
                    from services import task_queue, deep_research
                    kind = str(body.get("kind", "") or "").strip()
                    if kind == "deep_research":
                        topic = str(body.get("topic", "") or "").strip()
                        if not topic:
                            self._send_json(400, {"ok": False, "error": "Araştırma konusu boş."})
                            return
                        tid = task_queue.submit(
                            "deep_research",
                            f"Derin Araştırma: {topic[:42]}",
                            deep_research.run_deep_research,
                            topic,
                            body.get("file_texts") or None,
                            int(body.get("max_sources") or get_app_config_value("deep_research_max_sources", 6) or 6),
                        )
                        self._send_json(200, {"ok": True, "task_id": tid})
                        return
                    if kind == "analyze_url":
                        url = str(body.get("url", "") or "").strip()
                        action = str(body.get("action", "summarize") or "summarize").strip()
                        if not url:
                            self._send_json(400, {"ok": False, "error": "URL boş."})
                            return
                        tid = task_queue.submit(
                            "analyze_url",
                            f"URL Analizi: {url[:42]}",
                            url_analyzer.analyze_url,
                            url,
                            action,
                            str(body.get("question", "") or ""),
                        )
                        self._send_json(200, {"ok": True, "task_id": tid})
                        return
                    if kind == "study_summary":
                        txt = str(body.get("text", "") or "").strip()
                        if not txt:
                            self._send_json(400, {"ok": False, "error": "Metin boş."})
                            return
                        tid = task_queue.submit(
                            "study_summary",
                            "Ders Özeti",
                            lambda t: {"ok": True, "result": study.teach_or_summarize_text(t, mode="summarize")},
                            txt,
                        )
                        self._send_json(200, {"ok": True, "task_id": tid})
                        return
                    self._send_json(400, {"ok": False, "error": f"Bilinmeyen görev türü: {kind}"})
                    return

                if path == "/api/model_route":
                    from services import model_router
                    res = model_router.choose_model(
                        str(body.get("prompt", "") or ""),
                        has_attachments=bool(body.get("has_attachments")),
                    )
                    self._send_json(200, res)
                    return

                if path == "/api/self_verify":
                    from services import self_verify
                    res = self_verify.verify_reply(str(body.get("text", "") or ""), timeout=4.0)
                    self._send_json(200, res)
                    return

                if path == "/api/live_vision":
                    from services import live_vision
                    b64 = str(body.get("image_b64", "") or "").strip()
                    if not b64:
                        self._send_json(400, {"ok": False, "error": "Görüntü boş."})
                        return
                    try:
                        img_bytes = base64.b64decode(b64)
                    except Exception:
                        self._send_json(400, {"ok": False, "error": "Geçersiz base64 görüntü."})
                        return
                    res = live_vision.analyze_frame(
                        img_bytes,
                        question=str(body.get("question", "") or ""),
                        mime=str(body.get("mime", "image/jpeg") or "image/jpeg"),
                        mode=str(body.get("mode", "chat") or "chat"),
                        history=body.get("history") if isinstance(body.get("history"), list) else None,
                    )
                    self._send_json(200, res)
                    return

                if path == "/api/rag_query":
                    from services import rag_service
                    res = rag_service.query(str(body.get("question", "") or ""))
                    self._send_json(200 if res.get("ok") else 400, res)
                    return

                if path == "/api/rewrite":
                    res = expert_modes.rewrite_explanation(
                        str(body.get("text", "") or ""),
                        str(body.get("level", "simplify_10") or "simplify_10"),
                    )
                    self._send_json(200 if res.get("ok") else 400, res)
                    return

                if path == "/api/analyze_url":
                    url = str(body.get("url", "") or "").strip()
                    action = str(body.get("action", "summarize") or "summarize").strip()
                    question = str(body.get("question", "") or "").strip()
                    sys_prompt = expert_modes.build_dynamic_system_prompt(
                        mode=body.get("expert_mode"),
                        personal_rules=body.get("personal_rules") or [],
                        ephemeral=bool(body.get("ephemeral", False)),
                    )
                    res = url_analyzer.analyze_url(
                        url,
                        action=action,
                        question=question,
                        search_grounding=bool(body.get("search_grounding", True)),
                        system_instruction=sys_prompt,
                    )
                    self._send_json(200, res)
                    return

                if path == "/api/audio_briefing":
                    res = study_briefing.generate_audio_briefing(
                        str(body.get("text", "") or ""),
                        source_title=str(body.get("title", "") or ""),
                        use_ai_polish=bool(body.get("polish", True)),
                    )
                    self._send_json(200 if res.get("ok") else 400, res)
                    return

                if path == "/api/generate_image":
                    res = media_generation.generate_image(
                        str(body.get("prompt", "") or ""),
                        aspect_ratio=str(body.get("aspect_ratio", "1:1") or "1:1"),
                        style=str(body.get("style", "") or ""),
                    )
                    self._send_json(200, res)
                    return

                if path == "/api/generate_video":
                    res = media_generation.generate_video(
                        str(body.get("prompt", "") or ""),
                        duration_sec=int(body.get("duration_sec", 5) or 5),
                        aspect_ratio=str(body.get("aspect_ratio", "16:9") or "16:9"),
                    )
                    self._send_json(200, res)
                    return

                if path == "/api/generate_music":
                    res = media_generation.generate_music(
                        str(body.get("prompt", "") or ""),
                        duration_sec=int(body.get("duration_sec", 30) or 30),
                        instrumental=bool(body.get("instrumental", False)),
                    )
                    self._send_json(200, res)
                    return

                if path == "/api/drive/import":
                    res = drive_service.import_drive_file(
                        str(body.get("file_id", "") or ""),
                        filename=str(body.get("filename", "") or ""),
                        mime_type=str(body.get("mime_type", "") or ""),
                        notebook_id=str(body.get("notebook_id", "default") or "default"),
                    )
                    self._send_json(200, res)
                    return

                if path == "/api/upload":
                    fname = str(body.get("filename", "not.txt"))
                    b64 = str(body.get("content_b64", ""))
                    nb_id = str(body.get("notebook_id", "default"))
                    auto_mode = str(body.get("auto_mode", "")).strip()
                    if not b64:
                        self._send_json(400, {"ok": False, "error": "Dosya içeriği boş."})
                        return
                    try:
                        raw = base64.b64decode(b64)
                        rec = study.save_uploaded_file(fname, raw, notebook_id=nb_id)
                        analysis = ""
                        if auto_mode in ("summarize", "teach", "quiz"):
                            analysis = study.analyze_study_file(rec["id"], mode=auto_mode)
                        self._send_json(200, {"ok": True, "file": rec, "analysis": analysis})
                    except Exception as exc:
                        self._send_json(400, {"ok": False, "error": str(exc)})
                    return

                if path == "/api/study":
                    mode = str(body.get("mode", "summarize")).strip()
                    fid = str(body.get("file_id", "")).strip()
                    question = str(body.get("question", "")).strip()
                    text = str(body.get("text", "")).strip()
                    chat_id = str(body.get("chat_id", "")).strip()
                    if fid:
                        result = study.analyze_study_file(fid, mode=mode, question=question)
                    else:
                        result = study.teach_or_summarize_text(text or question, mode=mode)
                    if chat_id:
                        study.append_chat_message(chat_id, "user", question or f"[{mode.upper()}] {text[:80]}")
                        study.append_chat_message(chat_id, "vorion", result)
                    self._send_json(200, {"ok": True, "result": result})
                    return

                if path == "/api/study_quiz":
                    fid = str(body.get("file_id", "")).strip()
                    text = str(body.get("text", "")).strip()
                    count = int(body.get("count", 8) or 8)
                    diff = str(body.get("difficulty", "orta") or "orta")
                    res = study.generate_interactive_quiz(file_id=fid, text=text, count=count, difficulty=diff)
                    self._send_json(200 if res.get("ok") else 400, res)
                    return

                if path == "/api/study_flashcards":
                    fid = str(body.get("file_id", "")).strip()
                    text = str(body.get("text", "")).strip()
                    count = int(body.get("count", 8) or 8)
                    res = study.generate_flashcards(file_id=fid, text=text, count=count)
                    self._send_json(200 if res.get("ok") else 400, res)
                    return

                if path == "/api/delete_file":
                    ok = study.delete_file(str(body.get("file_id", "")))
                    self._send_json(200, {"ok": ok})
                    return

                if path == "/api/sync_contacts":
                    from actions.whatsapp import sync_phone_contacts
                    cnt = sync_phone_contacts(body.get("contacts") or [])
                    if cnt > 0:
                        server_ref.push_log(f"SYS: Telefon rehberinden {cnt} kişi PC ile senkronize edildi.")
                    self._send_json(200, {"ok": True, "synced": cnt})
                    return

                if path == "/api/compose_whatsapp":
                    recipient = str(body.get("recipient", "") or "").strip()
                    instruction = str(body.get("instruction", "") or "").strip()
                    prompt = (
                        f"Kullanıcı '{recipient}' adlı kişiye WhatsApp mesajı göndermek istiyor.\n"
                        f"İstek: {instruction}\n"
                        "SADECE gönderilecek WhatsApp mesajının kendisini doğal, samimi ve özlü Türkçe olarak yaz. "
                        "Başına veya sonuna açıklama, tırnak işareti veya 'İşte mesaj:' gibi ekler KOYMA."
                    )
                    composed = study.teach_or_summarize_text(prompt, mode="ask")
                    composed = composed.strip().strip('"').strip("'")
                    self._send_json(200, {"ok": True, "message": composed or instruction})
                    return

                self._send_json(404, {"error": "Bulunamadı"})

        try:
            self._httpd = ThreadingHTTPServer(("0.0.0.0", self.port), Handler)
            self._running = True
            # Arka planda güvenlik duvarı kuralını dene (sessiz)
            threading.Thread(target=ensure_windows_firewall_rule, args=(self.port, False), daemon=True).start()
            ts = _get_tailscale_info(self.port)
            if ts["active"] and ts["url"]:
                self._tunnel_status = f"🌐 Tailscale Hazır ({ts['url']}) · İnternet tüneli açılıyor..."
            else:
                self._tunnel_status = "Yerel Ağ Aktif · İnternet tüneli açılıyor..."
            if self._sync_topic:
                cands = self.get_candidate_urls()
                if cands:
                    threading.Thread(
                        target=self._publish_discovery_url,
                        args=(json.dumps({"urls": cands, "tailscale_url": ts.get("url", ""), "local_url": f"http://{_get_lan_ip()}:{self.port}"}),),
                        daemon=True,
                    ).start()
            self._server_thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
            self._server_thread.start()
            if with_tunnel:
                self._start_tunnel_async()
            self._notify_status()
        except Exception as exc:
            self._running = False
            self._tunnel_status = f"Başlatılamadı: {exc}"
            self._notify_status()
        return self.get_info()

    # ── Cloudflare Quick Tunnel ──────────────────────────────────────────────
    def _find_or_download_cloudflared(self) -> Path | None:
        found = shutil.which("cloudflared")
        if found:
            return Path(found)
        is_mac = (sys.platform == "darwin")
        bin_name = "cloudflared" if is_mac else "cloudflared.exe"
        local_bin = data_path("bin", bin_name)
        if local_bin.exists() and local_bin.stat().st_size > 1_000_000:
            return local_bin
        self._tunnel_status = "Cloudflare tüneli indiriliyor (~35 MB)..."
        self._notify_status()
        try:
            local_bin.parent.mkdir(parents=True, exist_ok=True)
            if is_mac:
                arch = "arm64" if platform.machine().lower() in ("arm64", "aarch64") else "amd64"
                url = f"https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-darwin-{arch}.tgz"
                tgz_path = local_bin.with_suffix(".tgz")
                req = urllib.request.Request(url, headers={"User-Agent": "VORION-Remote/1.0"})
                with urllib.request.urlopen(req, timeout=60) as resp, open(tgz_path, "wb") as out:
                    shutil.copyfileobj(resp, out)
                with tarfile.open(tgz_path, "r:gz") as tf:
                    member = next((m for m in tf.getmembers() if m.name.endswith("cloudflared")), None)
                    if not member:
                        raise RuntimeError("cloudflared arşivi geçersiz")
                    fsrc = tf.extractfile(member)
                    if fsrc is None:
                        raise RuntimeError("cloudflared çıkarılamadı")
                    with open(local_bin, "wb") as dst:
                        shutil.copyfileobj(fsrc, dst)
                os.chmod(local_bin, 0o755)
                tgz_path.unlink(missing_ok=True)
                return local_bin
            tmp = local_bin.with_suffix(".tmp")
            req = urllib.request.Request(_CLOUDFLARED_URL, headers={"User-Agent": "VORION-Remote/1.0"})
            with urllib.request.urlopen(req, timeout=60) as resp, open(tmp, "wb") as out:
                shutil.copyfileobj(resp, out)
            tmp.replace(local_bin)
            return local_bin
        except Exception as exc:
            self._tunnel_status = f"Tünel indirilemedi (Yerel Wi-Fi açık): {exc}"
            self._notify_status()
            return None

    def _start_tunnel_async(self):
        self._tunnel_thread = threading.Thread(target=self._run_tunnel, daemon=True)
        self._tunnel_thread.start()

    def _run_tunnel(self):
        cf_bin = self._find_or_download_cloudflared()
        if not cf_bin:
            return
        self._tunnel_status = "Uzaktan tünel bağlanıyor..."
        self._notify_status()
        try:
            proc = subprocess.Popen(
                [
                    str(cf_bin), "tunnel",
                    "--url", f"http://127.0.0.1:{self.port}",
                    "--protocol", "http2",
                    "--no-autoupdate",
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                creationflags=_CREATE_NO_WINDOW,
            )
            self._tunnel_proc = proc
            if proc.stdout:
                for line in proc.stdout:
                    if not self._running:
                        break
                    m = _TRYCF_RE.search(line)
                    if m and not self._public_url:
                        self._public_url = m.group(0)
                        cands = self.get_candidate_urls()
                        bundle = json.dumps({
                            "urls": cands,
                            "public_url": self._public_url,
                            "tailscale_url": _get_tailscale_info(self.port).get("url", ""),
                            "local_url": f"http://{_get_lan_ip()}:{self.port}",
                        })
                        published = self._publish_discovery_url(bundle)
                        self._tunnel_status = (
                            "🌐 Hazır (4G/5G + Tailscale + Wi-Fi) — Telefondan QR veya Giriş ile Bağlan"
                            if published
                            else "🌐 Uzaktan İnternet Tüneli Aktif"
                        )
                        self._notify_status()
                        threading.Thread(target=self._heartbeat_discovery, daemon=True).start()
        except Exception as exc:
            self._tunnel_status = f"Tünel hatası: {exc}"
            self._notify_status()

    def _heartbeat_discovery(self):
        while self._running and self._public_url:
            for _ in range(900):  # 15 dakikada bir ntfy önbelleğini tazele
                if not self._running:
                    return
                time.sleep(1)
            if self._running and self._public_url:
                bundle = json.dumps({
                    "urls": self.get_candidate_urls(),
                    "public_url": self._public_url,
                    "tailscale_url": _get_tailscale_info(self.port).get("url", ""),
                    "local_url": f"http://{_get_lan_ip()}:{self.port}",
                })
                self._publish_discovery_url(bundle)

    def stop(self):
        self._running = False
        self._public_url = ""
        self._tunnel_status = "Kapalı"
        proc = self._tunnel_proc
        self._tunnel_proc = None
        if proc and proc.poll() is None:
            try:
                proc.terminate()
                proc.wait(timeout=2)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
        httpd = self._httpd
        self._httpd = None
        if httpd:
            try:
                httpd.shutdown()
                httpd.server_close()
            except Exception:
                pass
        self._notify_status()
