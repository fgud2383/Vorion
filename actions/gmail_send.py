"""
V.O.R.I.O.N — Şifresiz / Keychain'siz Hızlı Gmail Mesaj Gönderici
Kullanıcıdan Uygulama Şifresi veya Keychain parolası istemeden,
tarayıcıda zaten açık olan Gmail hesabında Alıcı, Konu ve Mesaj metni
önceden doldurulmuş şekilde yeni e-posta ekranını tek tıkla açar.
"""

from __future__ import annotations

import urllib.parse
import webbrowser
from typing import Any


def build_gmail_compose_url(to: str = "", subject: str = "", body: str = "") -> str:
    params: dict[str, str] = {"view": "cm", "fs": "1"}
    if to.strip():
        params["to"] = to.strip()
    if subject.strip():
        params["su"] = subject.strip()
    if body.strip():
        params["body"] = body.strip()
    return "https://mail.google.com/mail/?" + urllib.parse.urlencode(params)


def open_gmail_compose(to: str = "", subject: str = "", body: str = "") -> dict[str, Any]:
    """Keychain/şifre istemeden tarayıcıda hazır Gmail mesaj taslağı açar."""
    url = build_gmail_compose_url(to=to, subject=subject, body=body)
    try:
        webbrowser.open(url)
        target = to.strip() or "yeni alıcı"
        return {
            "ok": True,
            "url": url,
            "message": f"📧 Gmail mesaj ekranı şifresiz olarak açıldı (Alıcı: {target}). 'Gönder'e tıklaman yeterli!",
        }
    except Exception as exc:
        return {"ok": False, "message": f"Gmail açılamadı: {exc}"}
