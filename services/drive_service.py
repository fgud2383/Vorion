"""
V.O.R.I.O.N — Google Drive Entegrasyon Servisi
OAuth erişim belirteci (Access Token) tanımlı değilse hata fırlatmaz;
temiz bir durum/uyarı objesi döndürür.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from actions import study_assistant as study
from app_config import get_app_config_value

DRIVE_API_BASE = "https://www.googleapis.com/drive/v3"


def _get_drive_token(override_token: str | None = None) -> str:
    if override_token is not None:
        return str(override_token).strip()
    return str(get_app_config_value("google_drive_access_token", "") or "").strip()


def list_drive_files(
    query: str = "",
    *,
    page_size: int = 15,
    access_token: str | None = None,
) -> dict[str, Any]:
    """Google Drive'daki son PDF, Google Docs ve metin/görsel dosyalarını listeler."""
    token = _get_drive_token(access_token)
    if not token:
        return {
            "ok": False,
            "status": "missing_config",
            "required_key": "google_drive_access_token",
            "files": [],
            "message": "Google Drive'dan dosya eklemek için Gelişmiş Ayarlar > Google Drive OAuth Token alanını yapılandırın.",
        }

    q_parts = ["trashed = false"]
    clean_q = (query or "").strip().replace("'", "\\'")
    if clean_q:
        q_parts.append(f"name contains '{clean_q}'")
    params = urllib.parse.urlencode({
        "q": " and ".join(q_parts),
        "pageSize": max(1, min(50, int(page_size or 15))),
        "fields": "files(id,name,mimeType,size,modifiedTime)",
        "orderBy": "modifiedTime desc",
    })
    url = f"{DRIVE_API_BASE}/files?{params}"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}", "User-Agent": "VORION-Drive/2.4"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return {
            "ok": True,
            "status": "ok",
            "files": data.get("files", []),
        }
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403):
            return {
                "ok": False,
                "status": "auth_expired",
                "required_key": "google_drive_access_token",
                "files": [],
                "message": "Google Drive OAuth oturumu süresi dolmuş veya yetkisiz (HTTP 401/403). Gelişmiş Ayarlar'dan token yenileyin.",
            }
        return {"ok": False, "status": "api_error", "files": [], "message": f"Google Drive HTTP {exc.code}"}
    except Exception as exc:
        return {"ok": False, "status": "network_error", "files": [], "message": f"Google Drive bağlantı hatası: {exc}"}


def import_drive_file(
    file_id: str,
    *,
    filename: str = "",
    mime_type: str = "",
    notebook_id: str = "default",
    access_token: str | None = None,
) -> dict[str, Any]:
    """Seçilen Drive dosyasını indirip VORION Ders & Kitaplık alanına aktarır."""
    token = _get_drive_token(access_token)
    if not token:
        return {
            "ok": False,
            "status": "missing_config",
            "required_key": "google_drive_access_token",
            "message": "Google Drive OAuth erişim belirteci ayarlanmamış.",
        }
    fid = (file_id or "").strip()
    if not fid:
        return {"ok": False, "status": "invalid_input", "message": "Geçerli bir Drive dosya ID'si belirtin."}

    is_gdoc = mime_type.startswith("application/vnd.google-apps.")
    if is_gdoc:
        url = f"{DRIVE_API_BASE}/files/{urllib.parse.quote(fid)}/export?mimeType=application%2Fpdf"
        out_name = (filename or f"drive_{fid[:8]}") + ("" if (filename or "").lower().endswith(".pdf") else ".pdf")
    else:
        url = f"{DRIVE_API_BASE}/files/{urllib.parse.quote(fid)}?alt=media"
        out_name = filename or f"drive_{fid[:8]}.bin"

    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}", "User-Agent": "VORION-Drive/2.4"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read()
        rec = study.save_uploaded_file(out_name, raw, notebook_id=notebook_id)
        return {"ok": True, "status": "ok", "file": rec}
    except Exception as exc:
        return {"ok": False, "status": "api_error", "message": f"Drive dosyası indirilemedi: {exc}"}
