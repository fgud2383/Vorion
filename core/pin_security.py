"""
V.O.R.I.O.N — 4 Haneli PIN Brute-Force Koruması & Windows Hello Desteği
- 5 yanlış denemeden sonra artan bekleme süresi: 30 sn -> 2 dk -> 10 dk.
- Kilit durumu kalıcı olarak config dosyasında tutulur (uygulama kapatılıp açılsa da aşamaz).
- Windows'ta isteğe bağlı Windows Hello (Parmak İzi / Yüz Tanıma / Windows PIN) doğrulaması sunar.
"""

from __future__ import annotations

import hashlib
import subprocess
import sys
import time
from typing import Any

from app_config import get_app_config_value, save_app_config

MAX_FREE_ATTEMPTS = 5
# 5., 6., 7.+ yanlış deneme eşiklerine karşılık gelen kilit süreleri (saniye)
LOCKOUT_STAGES_SEC = (30, 120, 600)


def hash_pin(pin: str, salt: str) -> str:
    return hashlib.sha256((salt + ":" + pin).encode("utf-8")).hexdigest()


def is_pin_enabled() -> bool:
    return bool(get_app_config_value("desktop_pin_hash", ""))


def get_lockout_remaining(now: float | None = None) -> int:
    """Aktif bekleme süresi (saniye) varsa döndürür; yoksa 0."""
    ts = time.time() if now is None else float(now)
    until = float(get_app_config_value("desktop_pin_lock_until", 0) or 0)
    rem = int(round(until - ts))
    return max(0, rem)


def get_failed_attempts() -> int:
    return int(get_app_config_value("desktop_pin_failed_attempts", 0) or 0)


def reset_pin_lockout() -> None:
    save_app_config({
        "desktop_pin_failed_attempts": 0,
        "desktop_pin_lock_stage": 0,
        "desktop_pin_lock_until": 0,
    })


def verify_pin_with_lockout(pin: str, now: float | None = None) -> dict[str, Any]:
    """
    PIN'i brute-force korumasıyla doğrular.
    Dönüş:
      {"ok": True}
      veya {"ok": False, "locked": True, "remaining_sec": N, "message": "..."}
      veya {"ok": False, "locked": False, "attempts": k, "remaining_tries": r, "message": "..."}
    """
    ts = time.time() if now is None else float(now)
    stored_hash = str(get_app_config_value("desktop_pin_hash", "") or "")
    stored_salt = str(get_app_config_value("desktop_pin_salt", "") or "")
    if not stored_hash or not stored_salt:
        return {"ok": True, "locked": False, "message": "PIN kilidi kapalı."}

    rem = get_lockout_remaining(now=ts)
    if rem > 0:
        return {
            "ok": False,
            "locked": True,
            "remaining_sec": rem,
            "message": f"Çok fazla hatalı deneme! Lütfen {rem} saniye bekleyin.",
        }

    if hash_pin(str(pin or "").strip(), stored_salt) == stored_hash:
        reset_pin_lockout()
        return {"ok": True, "locked": False, "message": "PIN doğrulandı."}

    attempts = get_failed_attempts() + 1
    stage = int(get_app_config_value("desktop_pin_lock_stage", 0) or 0)

    if attempts >= MAX_FREE_ATTEMPTS:
        lock_sec = LOCKOUT_STAGES_SEC[min(stage, len(LOCKOUT_STAGES_SEC) - 1)]
        next_stage = min(stage + 1, len(LOCKOUT_STAGES_SEC) - 1)
        save_app_config({
            "desktop_pin_failed_attempts": 0,
            "desktop_pin_lock_stage": next_stage,
            "desktop_pin_lock_until": ts + lock_sec,
        })
        label = f"{lock_sec} saniye" if lock_sec < 60 else f"{lock_sec // 60} dakika"
        return {
            "ok": False,
            "locked": True,
            "remaining_sec": lock_sec,
            "stage": next_stage,
            "message": f"5 kez hatalı PIN girildi. Güvenlik kilidi: {label} bekleyin.",
        }

    save_app_config({"desktop_pin_failed_attempts": attempts})
    left = MAX_FREE_ATTEMPTS - attempts
    return {
        "ok": False,
        "locked": False,
        "attempts": attempts,
        "remaining_tries": left,
        "message": f"Hatalı PIN! Kalan deneme hakkı: {left}",
    }


def verify_windows_hello(prompt: str = "V.O.R.I.O.N kilidini açmak için kimliğinizi doğrulayın") -> dict[str, Any]:
    """
    Windows 10/11 üzerinde Windows Hello (Parmak İzi / Yüz Tanıma / Cihaz PIN)
    doğrulaması ister. Başka işletim sistemlerinde temiz hata döndürür.
    """
    if not sys.platform.startswith("win"):
        return {"ok": False, "message": "Windows Hello yalnızca Windows cihazlarda desteklenir."}

    safe_prompt = str(prompt).replace("'", " ").replace('"', " ")
    ps_script = (
        "$ErrorActionPreference = 'Stop'; "
        "[Windows.Security.Credentials.UI.UserConsentVerifier,Windows.Security.Credentials.UI,ContentType=WindowsRuntime] | Out-Null; "
        "$availOp = [Windows.Security.Credentials.UI.UserConsentVerifier]::CheckAvailabilityAsync(); "
        "$t0 = [DateTime]::Now; "
        "while ($availOp.Status -eq 'Started' -and ([DateTime]::Now - $t0).TotalSeconds -lt 10) { Start-Sleep -Milliseconds 100 }; "
        "$avail = $availOp.GetResults().ToString(); "
        "if ($avail -ne 'Available') { Write-Output ('UNAVAILABLE:' + $avail); exit 0 }; "
        f"$op = [Windows.Security.Credentials.UI.UserConsentVerifier]::RequestVerificationAsync('{safe_prompt}'); "
        "$t1 = [DateTime]::Now; "
        "while ($op.Status -eq 'Started' -and ([DateTime]::Now - $t1).TotalSeconds -lt 60) { Start-Sleep -Milliseconds 150 }; "
        "Write-Output $op.GetResults().ToString()"
    )
    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_script],
            capture_output=True,
            text=True,
            timeout=65,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        out = (res.stdout or "").strip()
        if "Verified" in out:
            reset_pin_lockout()
            return {"ok": True, "message": "Windows Hello doğrulandı."}
        if out.startswith("UNAVAILABLE:"):
            return {"ok": False, "message": "Bu cihazda Windows Hello yapılandırılmamış."}
        return {"ok": False, "message": f"Windows Hello doğrulaması iptal edildi veya başarısız ({out or 'iptal'})."}
    except Exception as exc:
        return {"ok": False, "message": f"Windows Hello başlatılamadı: {exc}"}
