"""
V.O.R.I.O.N — Google Drive OAuth2 + PKCE + Refresh Token Servisi
- Tarayıcıda tek tıkla "Google ile Bağlan" (Authorization Code + PKCE + Localhost Callback) akışı.
- Süresi dolan 1 saatlik Access Token'ları `refresh_token` ile arka planda otomatik yeniler.
- Yapılandırılmamışsa hata fırlatmaz; temiz bir durum/uyarı objesi döndürür.
"""

from __future__ import annotations

import base64
import hashlib
import http.server
import json
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from typing import Any

from actions import study_assistant as study
from app_config import get_app_config_value, save_app_config

DRIVE_API_BASE = "https://www.googleapis.com/drive/v3"
GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
DRIVE_SCOPE = (
    "https://www.googleapis.com/auth/drive.readonly "
    "https://www.googleapis.com/auth/calendar "
    "https://www.googleapis.com/auth/gmail.readonly"
)


def _make_pkce_pair() -> tuple[str, str]:
    verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).rstrip(b"=").decode("ascii")
    challenge = base64.urlsafe_b64encode(
        hashlib.sha256(verifier.encode("ascii")).digest()
    ).rstrip(b"=").decode("ascii")
    return verifier, challenge


def refresh_access_token() -> dict[str, Any]:
    """Kayıtlı `google_drive_refresh_token` kullanarak yeni Access Token alır."""
    client_id = str(get_app_config_value("google_drive_client_id", "") or "").strip()
    client_secret = str(get_app_config_value("google_drive_client_secret", "") or "").strip()
    refresh_tok = str(get_app_config_value("google_drive_refresh_token", "") or "").strip()
    if not client_id or not refresh_tok:
        return {"ok": False, "status": "missing_refresh", "message": "Google Drive yenileme belirteci bulunamadı."}

    body = {
        "client_id": client_id,
        "refresh_token": refresh_tok,
        "grant_type": "refresh_token",
    }
    if client_secret:
        body["client_secret"] = client_secret
    data = urllib.parse.urlencode(body).encode("utf-8")
    req = urllib.request.Request(
        GOOGLE_TOKEN_URL,
        data=data,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            tok = json.loads(resp.read().decode("utf-8"))
        acc = str(tok.get("access_token") or "").strip()
        exp = int(time.time()) + int(tok.get("expires_in") or 3500) - 60
        if acc:
            save_app_config({
                "google_drive_access_token": acc,
                "google_drive_token_expires_at": exp,
            })
            return {"ok": True, "access_token": acc, "expires_at": exp}
        return {"ok": False, "message": "Google token yanıtında access_token yok."}
    except Exception as exc:
        return {"ok": False, "message": f"Token yenilenemedi: {exc}"}


def start_oauth_flow(
    client_id: str | None = None,
    client_secret: str | None = None,
    timeout_sec: int = 120,
) -> dict[str, Any]:
    """
    Tarayıcıda "Google ile Bağlan" OAuth2 + PKCE akışını başlatır.
    Localhost'ta geçici bir callback sunucusu dinler, gelen kodu Access + Refresh Token'a çevirir.
    """
    cid = (client_id if client_id is not None else str(get_app_config_value("google_drive_client_id", "") or "")).strip()
    csec = (client_secret if client_secret is not None else str(get_app_config_value("google_drive_client_secret", "") or "")).strip()
    if not cid:
        return {
            "ok": False,
            "status": "missing_client_id",
            "message": "Tek tıkla Google ile Bağlan için Gelişmiş Ayarlar'a Google OAuth Client ID girin.",
        }

    verifier, challenge = _make_pkce_pair()
    state = secrets.token_urlsafe(16)
    result_box: dict[str, Any] = {"code": "", "error": ""}
    done_ev = threading.Event()

    class _CallbackHandler(http.server.BaseHTTPRequestHandler):
        def log_message(self, format, *args):  # noqa: A002
            return

        def do_GET(self):
            parsed = urllib.parse.urlparse(self.path)
            qs = urllib.parse.parse_qs(parsed.query)
            if qs.get("state", [""])[0] != state:
                result_box["error"] = "OAuth state doğrulaması başarısız."
            elif "error" in qs:
                result_box["error"] = qs["error"][0]
            else:
                result_box["code"] = qs.get("code", [""])[0]
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            html = (
                "<html><body style='background:#0B0F17;color:#F3F4F6;font-family:sans-serif;text-align:center;padding:48px;'>"
                "<h2 style='color:#F59E0B;'>V.O.R.I.O.N · Google Drive</h2>"
                "<p>Bağlantı tamamlandı. Bu sekmeyi kapatıp V.O.R.I.O.N uygulamasına dönebilirsiniz.</p>"
                "</body></html>"
            )
            self.wfile.write(html.encode("utf-8"))
            done_ev.set()

    server = http.server.HTTPServer(("127.0.0.1", 0), _CallbackHandler)
    port = server.server_address[1]
    redirect_uri = f"http://127.0.0.1:{port}/callback"

    srv_thread = threading.Thread(target=server.handle_request, daemon=True)
    srv_thread.start()

    auth_params = urllib.parse.urlencode({
        "client_id": cid,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": DRIVE_SCOPE,
        "access_type": "offline",
        "prompt": "consent",
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "state": state,
    })
    webbrowser.open(f"{GOOGLE_AUTH_URL}?{auth_params}")

    done_ev.wait(timeout=max(10, int(timeout_sec)))
    try:
        server.server_close()
    except Exception:
        pass

    if result_box["error"]:
        return {"ok": False, "message": f"Google yetkilendirme iptal edildi: {result_box['error']}"}
    if not result_box["code"]:
        return {"ok": False, "message": "Google Drive yetkilendirme zaman aşımına uğradı."}

    token_body = {
        "client_id": cid,
        "code": result_box["code"],
        "code_verifier": verifier,
        "grant_type": "authorization_code",
        "redirect_uri": redirect_uri,
    }
    if csec:
        token_body["client_secret"] = csec

    req = urllib.request.Request(
        GOOGLE_TOKEN_URL,
        data=urllib.parse.urlencode(token_body).encode("utf-8"),
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            tok = json.loads(resp.read().decode("utf-8"))
        acc = str(tok.get("access_token") or "").strip()
        ref = str(tok.get("refresh_token") or "").strip()
        exp = int(time.time()) + int(tok.get("expires_in") or 3500) - 60
        if not acc:
            return {"ok": False, "message": "Google token değişimi başarısız oldu."}
        updates: dict[str, Any] = {
            "google_drive_client_id": cid,
            "google_drive_access_token": acc,
            "google_drive_token_expires_at": exp,
        }
        if csec:
            updates["google_drive_client_secret"] = csec
        if ref:
            updates["google_drive_refresh_token"] = ref
        save_app_config(updates)
        return {"ok": True, "message": "✅ Google Drive bağlantısı kuruldu (otomatik yenileme aktif)."}
    except Exception as exc:
        return {"ok": False, "message": f"Google token alınamadı: {exc}"}


def _get_drive_token(override_token: str | None = None) -> str:
    if override_token is not None:
        return str(override_token).strip()
    token = str(get_app_config_value("google_drive_access_token", "") or "").strip()
    exp = int(get_app_config_value("google_drive_token_expires_at", 0) or 0)
    if (not token or (exp > 0 and time.time() >= exp)) and get_app_config_value("google_drive_refresh_token", ""):
        ref = refresh_access_token()
        if ref.get("ok") and ref.get("access_token"):
            return str(ref["access_token"])
    return token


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
            "message": "Google Drive'a bağlanmak için Gelişmiş Ayarlar > 'Google ile Bağlan' butonunu kullanın.",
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
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}", "User-Agent": "VORION-Drive/3.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return {"ok": True, "status": "ok", "files": data.get("files", [])}
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403):
            ref = refresh_access_token()
            if ref.get("ok") and ref.get("access_token") and access_token is None:
                return list_drive_files(query, page_size=page_size, access_token=ref["access_token"])
            return {
                "ok": False,
                "status": "auth_expired",
                "required_key": "google_drive_access_token",
                "files": [],
                "message": "Google Drive oturumu süresi dolmuş. Gelişmiş Ayarlar'dan 'Google ile Bağlan'a tıklayın.",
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
            "message": "Google Drive bağlantısı kurulmamış.",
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

    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}", "User-Agent": "VORION-Drive/3.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read()
        rec = study.save_uploaded_file(out_name, raw, notebook_id=notebook_id)
        return {"ok": True, "status": "ok", "file": rec}
    except Exception as exc:
        return {"ok": False, "status": "api_error", "message": f"Drive dosyası indirilemedi: {exc}"}
