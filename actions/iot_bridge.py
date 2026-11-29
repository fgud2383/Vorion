"""
V.O.R.I.O.N — Donanım & Atölye Köprüsü (Arduino / ESP32 USB Seri Port & Wi-Fi HTTP)
Masa lambası, röle, sıcaklık/nem sensörü gibi fiziksel cihazları sesle veya yazılı kontrol eder.
"""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path

from paths import data_path

IOT_PATH = data_path("config", "iot_devices.json")


def load_iot_devices() -> dict:
    try:
        if IOT_PATH.exists():
            data = json.loads(IOT_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return {}


def register_iot_device(name: str, mode: str, target: str, baudrate: int = 115200) -> str:
    """
    Cihaz kaydeder.
    mode='serial' -> target='COM3' (Arduino/ESP32 USB)
    mode='http'   -> target='http://192.168.1.50' (ESP32 Wi-Fi sunucusu)
    """
    key = (name or "").strip().lower()
    if not key or not target:
        return "Cihaz adı ve hedef (COM portu veya IP adresi) gereklidir."
    devices = load_iot_devices()
    devices[key] = {
        "mode": (mode or "http").strip().lower(),
        "target": target.strip(),
        "baudrate": int(baudrate or 115200),
    }
    IOT_PATH.parent.mkdir(parents=True, exist_ok=True)
    IOT_PATH.write_text(json.dumps(devices, indent=2, ensure_ascii=False), encoding="utf-8")
    return f"IoT cihazı kaydedildi: '{name}' ({mode}: {target})."


def list_serial_ports() -> str:
    try:
        import serial.tools.list_ports  # type: ignore[import-not-found]
        ports = list(serial.tools.list_ports.comports())
        if not ports:
            return "Bağlı USB seri port (Arduino/ESP32) bulunamadı."
        return "Bağlı seri portlar:\n" + "\n".join(f"- {p.device}: {p.description}" for p in ports)
    except ImportError:
        return "Seri port desteği için `pip install pyserial` kurulmalıdır (Wi-Fi ESP32 HTTP cihazları ek kurulum olmadan çalışır)."


def send_serial_command(port: str, command: str, baudrate: int = 115200) -> str:
    try:
        import serial  # type: ignore[import-not-found]
    except ImportError:
        return "USB seri port için `pyserial` yüklü değil (`pip install pyserial`)."
    try:
        with serial.Serial(port, baudrate=int(baudrate), timeout=2.5) as ser:
            ser.write((command.strip() + "\n").encode("utf-8"))
            ser.flush()
            reply = ser.readline().decode("utf-8", errors="replace").strip()
            return f"Seri port ({port}) yanıtı: {reply or 'Komut iletildi.'}"
    except Exception as exc:
        return f"Seri port hatası ({port}): {exc}"


def send_http_iot_command(base_url: str, command: str) -> str:
    cmd = (command or "").strip().lstrip("/")
    url = base_url.rstrip("/") + "/" + cmd if cmd else base_url
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "VORION-IoT/1.0"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            body = resp.read().decode("utf-8", errors="replace").strip()
            return f"Cihaz yanıtı: {body[:200] or 'OK'}"
    except Exception as exc:
        return f"Wi-Fi IoT bağlantı hatası ({url}): {exc}"


def iot_control(device_or_target: str, command: str) -> str:
    """Kayıtlı bir IoT cihazına, doğrudan COM portuna veya yerel HTTP adresine komut gönderir."""
    target_in = (device_or_target or "").strip()
    if not target_in:
        return "Cihaz adı, COM portu veya IP adresi belirtilmedi."
    devices = load_iot_devices()
    low = target_in.lower()
    if low in devices:
        dev = devices[low]
        if dev["mode"] == "serial":
            return send_serial_command(dev["target"], command, dev.get("baudrate", 115200))
        return send_http_iot_command(dev["target"], command)
    if target_in.upper().startswith("COM") or target_in.startswith("/dev/"):
        return send_serial_command(target_in, command)
    if target_in.startswith("http://") or target_in.startswith("https://"):
        return send_http_iot_command(target_in, command)
    return f"'{device_or_target}' kayıtlı bir IoT cihazı değil. Önce cihazı kaydedin veya COM portu / http://IP verin."
