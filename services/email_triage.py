"""
V.O.R.I.O.N — Akıllı E-posta Triyajı (Salt-Okunur / Read-Only)
Gmail gelen kutusunu yalnızca salt-okunur yetkiyle (IMAP READONLY) tarar;
reklam ve bültenleri otomatik eler, yalnızca önemli e-postaları (sınav, fatura,
proje, onay, ödeme) Proaktif Günlük Özet'e aktarır ve yanıt taslağı üretir.
"""

from __future__ import annotations

import email
import imaplib
from email.header import decode_header
from typing import Any

from app_config import get_app_config_value

IMPORTANT_KEYWORDS = (
    "sınav", "sinav", "exam", "fatura", "invoice", "ödeme", "odeme", "proje",
    "project", "onay", "approval", "teslim", "deadline", "randevu", "mülakat", "interview",
)
SPAM_PROMO_HINTS = (
    "unsubscribe", "abonelikten çık", "kampanya", "indirim", "fırsat", "newsletter", "bülten", "noreply",
)


def _decode_mime(val: str) -> str:
    parts = decode_header(val or "")
    out = []
    for chunk, enc in parts:
        if isinstance(chunk, bytes):
            out.append(chunk.decode(enc or "utf-8", errors="replace"))
        else:
            out.append(str(chunk))
    return " ".join(out).strip()


def classify_email_importance(subject: str, sender: str = "", snippet: str = "") -> bool:
    """Reklam/bültenleri eleyip yalnızca kritik e-postalar için True döndürür."""
    hay = f"{subject} {sender} {snippet}".lower()
    has_important = any(k in hay for k in IMPORTANT_KEYWORDS)
    is_promo = any(p in hay for p in SPAM_PROMO_HINTS)
    return has_important and not is_promo


def fetch_important_emails(limit: int = 8) -> dict[str, Any]:
    """Gmail IMAP üzerinden salt-okunur (readonly=True) önemli e-posta triyajı yapar."""
    addr = str(get_app_config_value("remote_gmail_addr", "") or "").strip()
    app_pass = str(get_app_config_value("remote_gmail_app_pass", "") or "").strip()
    if not addr or not app_pass:
        return {
            "ok": False,
            "status": "missing_config",
            "emails": [],
            "message": "E-posta triyajı için Mobil Erişim/Ayarlar bölümünde Gmail adresi ve 16 haneli Uygulama Şifresi tanımlayın.",
        }
    try:
        imap = imaplib.IMAP4_SSL("imap.gmail.com", 993, timeout=12)
        imap.login(addr, app_pass)
        imap.select("INBOX", readonly=True)
        _, nums = imap.search(None, "UNSEEN")
        ids = (nums[0].split() if nums and nums[0] else [])[-25:]
        important: list[dict[str, str]] = []
        for mid in reversed(ids):
            _, msg_data = imap.fetch(mid, "(BODY.PEEK[HEADER.FIELDS (SUBJECT FROM DATE)])")
            raw_hdr = msg_data[0][1] if msg_data and isinstance(msg_data[0], tuple) else b""
            msg = email.message_from_bytes(raw_hdr)
            subj = _decode_mime(msg.get("Subject", ""))
            frm = _decode_mime(msg.get("From", ""))
            if classify_email_importance(subj, frm):
                important.append({"subject": subj, "from": frm, "date": str(msg.get("Date", ""))})
                if len(important) >= limit:
                    break
        imap.logout()
        return {"ok": True, "emails": important}
    except Exception as exc:
        return {"ok": False, "status": "imap_error", "emails": [], "message": f"Gmail salt-okunur bağlantı hatası: {exc}"}


def draft_reply(subject: str, sender: str, context: str = "") -> str:
    """Önemli bir e-posta için nazik Türkçe yanıt taslağı hazırlar."""
    name = (sender.split("<")[0] or "Sayın Yetkili").strip().strip('"') or "Sayın Yetkili"
    return (
        f"Merhaba {name},\n\n"
        f"'{subject}' konulu e-postanız için teşekkür ederim. "
        f"{context or 'İlgili detayları inceledim ve en kısa sürede geri dönüş yapacağım.'}\n\n"
        "İyi çalışmalar dilerim."
    )
