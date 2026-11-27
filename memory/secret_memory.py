"""
Şifreli gizli bilgi deposu — kullanıcının "bunu gizli tut / sadece bana söyle"
dediği bilgiler için ayrı, parola korumalı bir depo.

Neden ayrı bir dosya?
- memory.json her oturum başında system prompt'a otomatik olarak enjekte
  edilir (bkz. format_memory_for_prompt). Buraya kaydedilen hiçbir şey
  otomatik olarak modele gösterilmez; yalnızca doğru parola ile açıkça
  istendiğinde okunabilir.
- Her kayıt kendi rastgele salt'ı ile PBKDF2-HMAC-SHA256 kullanılarak
  parolodan türetilen bir anahtarla (Fernet/AES) şifrelenir. Salt gizli
  değildir (şifrelemenin güvenliği parolaya dayanır), bu yüzden düz metin
  olarak saklanması sorun değildir.
- Yanlış parola ile açmaya çalışmak sessizce "yanlış" der; içerik asla
  tahmin/varsayım ile açığa çıkmaz.

Bu bir askeri sınıf güvenlik çözümü değildir — amaç, bilgiyi normal sohbet
akışından ve otomatik hafıza enjeksiyonundan izole tutmak ve parola olmadan
kimsenin (JARVIS dahil) içeriği görememesini sağlamaktır.
"""

from __future__ import annotations

import base64
import json
import os

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from paths import data_path

SECRETS_FILE = data_path("memory", "secrets.json")

PBKDF2_ITERATIONS = 390_000


def _load_store() -> dict:
    try:
        if SECRETS_FILE.exists():
            with open(SECRETS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception:
        pass
    return {}


def _write_store(store: dict) -> None:
    SECRETS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(SECRETS_FILE, "w", encoding="utf-8") as f:
        json.dump(store, f, indent=2, ensure_ascii=False)


def _derive_key(passphrase: str, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=PBKDF2_ITERATIONS,
    )
    key = kdf.derive(passphrase.encode("utf-8"))
    return base64.urlsafe_b64encode(key)


def save_secret(key: str, value: str, passphrase: str) -> str:
    key = (key or "").strip()
    passphrase = (passphrase or "").strip()
    if not key or not value:
        return "Anahtar veya değer eksik."
    if not passphrase or len(passphrase) < 4:
        return "Güvenlik için en az 4 karakterli bir şifre/pin gerekli."

    salt = os.urandom(16)
    fkey = _derive_key(passphrase, salt)
    token = Fernet(fkey).encrypt(value.encode("utf-8"))

    store = _load_store()
    store[key] = {
        "salt": base64.urlsafe_b64encode(salt).decode("ascii"),
        "token": token.decode("ascii"),
    }
    _write_store(store)
    return f"'{key}' şifrelenerek gizli hafızaya kaydedildi."


def get_secret(key: str, passphrase: str) -> tuple[bool, str]:
    """Returns (ok, message_or_value)."""
    key = (key or "").strip()
    passphrase = (passphrase or "").strip()
    store = _load_store()

    entry = store.get(key)
    if not entry:
        return False, "Bu isimde gizli bir kayıt yok."
    if not passphrase:
        return False, "Bu bilgi şifreyle korunuyor. Şifreyi söylemeden içeriği veremem."

    try:
        salt = base64.urlsafe_b64decode(entry["salt"])
        fkey = _derive_key(passphrase, salt)
        value = Fernet(fkey).decrypt(entry["token"].encode("ascii"))
        return True, value.decode("utf-8")
    except (InvalidToken, Exception):
        return False, "Şifre yanlış."


def delete_secret(key: str, passphrase: str) -> str:
    ok, result = get_secret(key, passphrase)
    if not ok:
        return result
    store = _load_store()
    store.pop(key, None)
    _write_store(store)
    return f"'{key}' gizli hafızadan silindi."


def list_secret_keys() -> list[str]:
    """Şifre gerektirmez — yalnızca hangi başlıkların saklı olduğunu döner,
    içeriklerini asla açığa çıkarmaz."""
    return sorted(_load_store().keys())
