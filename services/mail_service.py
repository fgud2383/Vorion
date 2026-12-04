"""
V.O.R.I.O.N — E-posta (Gmail OAuth2 + IMAP) Servisi (v4.0)
- Google ile Bağlan (OAuth2) üzerinden Gmail gelen kutusundaki okunmamış e-postaları okur.
- Alternatif olarak herhangi bir e-posta (Gmail, Outlook, Yahoo, kurumsal) için IMAP + Uygulama Şifresi destekler.
- Günlük Özet (Morning Brief) dinleme modunda gelen e-postaları sesli olarak bildirir.
"""

from __future__ import annotations

import email
from email.header import decode_header
import imaplib
import json
import urllib.parse
import urllib.request
from typing import Any

from app_config import get_app_config_value, save_app_config

GMAIL_API_BASE = "https://gmail.googleapis.com/gmail/v1/users/me"


def _decode_mime_header(val: str) -> str:
    if not val:
        return ""
    parts = []
    for chunk, enc in decode_header(val):
        if isinstance(chunk, bytes):
            try:
                parts.append(chunk.decode(enc or "utf-8", errors="replace"))
            except Exception:
                parts.append(chunk.decode("utf-8", errors="replace"))
        else:
            parts.append(str(chunk))
    return "".join(parts).strip()


def _clean_sender(raw: str) -> str:
    s = _decode_mime_header(raw)
    if "<" in s:
        name = s.split("<", 1)[0].strip().strip('"').strip("'")
        if name:
            return name[:36]
        return s.split("<", 1)[1].rstrip(">").strip()[:36]
    return s[:36]


def infer_imap_host(email_addr: str) -> str:
    low = (email_addr or "").strip().lower()
    if "@" not in low:
        return ""
    domain = low.split("@", 1)[1]
    if domain in ("gmail.com", "googlemail.com"):
        return "imap.gmail.com"
    if domain in ("outlook.com", "hotmail.com", "live.com", "msn.com", "windowslive.com"):
        return "outlook.office365.com"
    if domain in ("yahoo.com", "yahoo.com.tr"):
        return "imap.mail.yahoo.com"
    if domain in ("yandex.com", "yandex.com.tr", "yandex.ru"):
        return "imap.yandex.com"
    if domain in ("icloud.com", "me.com"):
        return "imap.mail.me.com"
    return f"imap.{domain}"


def save_mail_imap_config(email_addr: str, app_password: str, imap_host: str = "") -> dict[str, Any]:
    em = (email_addr or "").strip()
    pw = (app_password or "").strip()
    host = (imap_host or "").strip() or infer_imap_host(em)
    save_app_config({
        "mail_email": em,
        "mail_app_password": pw,
        "mail_imap_host": host,
    })
    return {"ok": True, "email": em, "imap_host": host}


def _fetch_unread_gmail_oauth(max_results: int = 4) -> list[dict[str, str]]:
    from services import drive_service
    tok = drive_service.get_valid_access_token()
    if not tok:
        return []
    q = urllib.parse.urlencode({"q": "is:unread in:inbox", "maxResults": max(1, min(10, int(max_results)))})
    req = urllib.request.Request(
        f"{GMAIL_API_BASE}/messages?{q}",
        headers={"Authorization": f"Bearer {tok}", "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=6) as resp:
        data = json.loads(resp.read().decode("utf-8", errors="replace"))
    msgs = data.get("messages") or []
    out: list[dict[str, str]] = []
    for m in msgs[:max_results]:
        mid = str(m.get("id") or "").strip()
        if not mid:
            continue
        mreq = urllib.request.Request(
            f"{GMAIL_API_BASE}/messages/{mid}?format=metadata&metadataHeaders=From&metadataHeaders=Subject&metadataHeaders=Date",
            headers={"Authorization": f"Bearer {tok}", "Accept": "application/json"},
        )
        try:
            with urllib.request.urlopen(mreq, timeout=5) as mresp:
                md = json.loads(mresp.read().decode("utf-8", errors="replace"))
            hdrs = {
                str(h.get("name", "")).lower(): str(h.get("value", ""))
                for h in ((md.get("payload") or {}).get("headers") or [])
            }
            out.append({
                "sender": _clean_sender(hdrs.get("from", "Bilinmeyen")),
                "subject": _decode_mime_header(hdrs.get("subject", "(Konusuz)"))[:90],
                "date": hdrs.get("date", "")[:32],
            })
        except Exception:
            continue
    return out


def _fetch_unread_imap(max_results: int = 4) -> list[dict[str, str]]:
    em = str(get_app_config_value("mail_email", "") or "").strip()
    pw = str(get_app_config_value("mail_app_password", "") or "").strip()
    host = str(get_app_config_value("mail_imap_host", "") or "").strip() or infer_imap_host(em)
    if not em or not pw or not host:
        return []
    out: list[dict[str, str]] = []
    conn = None
    try:
        conn = imaplib.IMAP4_SSL(host, 993, timeout=6)
        conn.login(em, pw)
        conn.select("INBOX", readonly=True)
        typ, data = conn.search(None, "UNSEEN")
        if typ != "OK" or not data or not data[0]:
            return []
        ids = data[0].split()[-max(1, min(10, int(max_results))):]
        for msg_id in reversed(ids):
            t2, raw_parts = conn.fetch(msg_id, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")
            if t2 != "OK" or not raw_parts:
                continue
            raw_hdr = b""
            for part in raw_parts:
                if isinstance(part, tuple) and len(part) >= 2 and isinstance(part[1], (bytes, bytearray)):
                    raw_hdr = bytes(part[1])
                    break
            if not raw_hdr:
                continue
            parsed = email.message_from_bytes(raw_hdr)
            out.append({
                "sender": _clean_sender(str(parsed.get("From", "Bilinmeyen"))),
                "subject": _decode_mime_header(str(parsed.get("Subject", "(Konusuz)")))[:90],
                "date": str(parsed.get("Date", ""))[:32],
            })
    finally:
        if conn is not None:
            try:
                conn.logout()
            except Exception:
                pass
    return out


def is_mail_configured() -> bool:
    if str(get_app_config_value("mail_email", "") or "").strip() and str(get_app_config_value("mail_app_password", "") or "").strip():
        return True
    if str(get_app_config_value("google_drive_access_token", "") or "").strip() or str(get_app_config_value("google_drive_refresh_token", "") or "").strip():
        return True
    return False


def get_unread_emails(max_results: int = 4) -> dict[str, Any]:
    """
    Okunmamış e-postaları (önce IMAP, sonra Gmail OAuth2) güvenli şekilde getirir.
    Günlük Özet ve sesli komutlar için hem satır listesi hem konuşma metni döndürür.
    """
    emails: list[dict[str, str]] = []
    source = ""
    err = ""

    # 1. IMAP yapılandırılmışsa önce IMAP'ı dene
    if str(get_app_config_value("mail_email", "") or "").strip() and str(get_app_config_value("mail_app_password", "") or "").strip():
        try:
            emails = _fetch_unread_imap(max_results=max_results)
            source = "imap"
        except Exception as exc:
            err = str(exc)

    # 2. IMAP yoksa veya sonuç yoksa Gmail OAuth2 dene
    if not source:
        try:
            emails = _fetch_unread_gmail_oauth(max_results=max_results)
            if emails or str(get_app_config_value("google_drive_access_token", "") or "").strip():
                source = "gmail_oauth"
        except Exception as exc:
            if not err:
                err = str(exc)

    lines = [f"📧 {m['sender']}: {m['subject']}" for m in emails]
    spoken = ""
    if emails:
        brief_list = "; ".join(f"{m['sender']} kişisinden {m['subject']}" for m in emails[:3])
        spoken = f"Gelen kutunda okunmamış {len(emails)} yeni e-postan var: {brief_list}."
    return {
        "ok": bool(source),
        "configured": is_mail_configured(),
        "source": source,
        "unread_count": len(emails),
        "emails": emails,
        "lines": lines,
        "spoken": spoken,
        "error": err,
    }


MAIL_SETUP_GUIDE_TR = """📧 V.O.R.I.O.N E-posta Entegrasyonu — Adım Adım Kurulum Rehberi

V.O.R.I.O.N gelen kutundaki okunmamış e-postaları yalnızca OKUMA (read-only) yetkisiyle kontrol eder ve Günlük Özet dinlemesinde veya "Maillerimi oku" dediğinde sesli özetler.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
YÖNTEM 1 (ÖNERİLEN — 1 DAKİKADA GMAIL KURULUMU)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. Tarayıcıda https://myaccount.google.com/security adresine git.
2. "Google'da oturum açma" altında "2 Adımlı Doğrulama"yı AÇIK hale getir.
3. Ardından https://myaccount.google.com/apppasswords sayfasını aç.
4. Uygulama adı kutusuna  VORION  yaz ve "Oluştur" butonuna bas.
5. Ekranda çıkan 16 haneli şifreyi (ör. abcd efgh ijkl mnop) kopyala.
6. V.O.R.I.O.N → Ayarlar → "📧 E-posta Entegrasyonu" bölümüne:
   • E-posta adresini (ör. adin@gmail.com)
   • 16 haneli Uygulama Şifresini yapıştır (boşluklar otomatik temizlenir).
7. "✓ Kaydet ve Test Et" butonuna bas — "✅ Bağlandı!" mesajını göreceksin.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
YÖNTEM 2 (OUTLOOK / HOTMAIL / YAHOO / KURUMSAL)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• Outlook / Hotmail: account.microsoft.com/security → İki aşamalı doğrulama → Uygulama parolası oluştur → aynı kutuya yaz (IMAP sunucusu otomatik outlook.office365.com seçilir).
• Yahoo: login.yahoo.com → Hesap Güvenliği → Uygulama şifresi oluştur.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
YÖNTEM 3 (GOOGLE İLE BAĞLAN — TEK TIKLA OAUTH2)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• Ayarlar → "⚙ Gelişmiş API & Drive" bölümünden Google Client ID girip
  "🔗 Google ile Bağlan" butonuna basarsan Drive + Takvim + Gmail birlikte bağlanır.

💡 İPUCU: Bağladıktan sonra "Gelen maillerimi oku" diyebilir veya Günlük Özet'te "🎧 Dinle" butonuna basabilirsin!
"""


def test_mail_connection(email_addr: str = "", app_password: str = "", imap_host: str = "") -> dict[str, Any]:
    """E-posta bağlantısını (IMAP veya Gmail OAuth2) canlı test eder ve anlaşılır Türkçe sonuç döndürür."""
    em = (email_addr or str(get_app_config_value("mail_email", "") or "")).strip()
    pw = (app_password or str(get_app_config_value("mail_app_password", "") or "")).replace(" ", "").strip()
    host = (imap_host or str(get_app_config_value("mail_imap_host", "") or "")).strip() or infer_imap_host(em)

    if em and pw:
        save_mail_imap_config(em, pw, host)
        try:
            emails = _fetch_unread_imap(max_results=5)
            cnt = len(emails)
            preview = f" (Son: {emails[0]['sender']} — {emails[0]['subject'][:45]})" if emails else ""
            return {
                "ok": True,
                "source": "imap",
                "unread_count": cnt,
                "message": f"✅ {em} bağlandı! {cnt} okunmamış e-posta bulundu.{preview}",
            }
        except Exception as exc:
            low = str(exc).lower()
            if "auth" in low or "invalid" in low or "application-specific" in low or "login" in low:
                return {
                    "ok": False,
                    "message": "❌ Giriş reddedildi. Gmail/Outlook normal şifresi yerine 16 haneli 'Uygulama Şifresi' kullanmalısın (📖 Kurulum Rehberi'ne bak).",
                }
            return {"ok": False, "message": f"❌ IMAP bağlantı hatası ({host}): {exc}"}

    # IMAP bilgileri yoksa Google OAuth2 kontrol et
    try:
        emails = _fetch_unread_gmail_oauth(max_results=5)
        if str(get_app_config_value("google_drive_access_token", "") or "").strip():
            return {
                "ok": True,
                "source": "gmail_oauth",
                "unread_count": len(emails),
                "message": f"✅ Gmail (Google OAuth2) bağlandı! {len(emails)} okunmamış e-posta var.",
            }
    except Exception as exc:
        return {"ok": False, "message": f"❌ Google OAuth2 Gmail hatası: {exc}"}

    return {
        "ok": False,
        "message": "E-posta ve 16 haneli Uygulama Şifresi girin (veya Gelişmiş Ayarlar'dan 'Google ile Bağlan' yapın).",
    }

