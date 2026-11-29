# Değişiklik Günlüğü (Changelog)

## [v2.1.0] — 2026-11-29
### Güvenlik & CI/CD
- Kalıcı Android Release Keystore imzalama desteği (`KEYSTORE_BASE64`, `KEYSTORE_PASSWORD`, `KEY_ALIAS`, `KEY_PASSWORD`) + yerel fallback.
- GitHub Actions üzerinde tüm derlemeler için otomatik `SHA256SUMS.txt` üretimi ve Auto-Updater SHA-256 / Ed25519 bütünlük doğrulaması.
- Android `network_security_config.xml`: dış ağlarda `cleartextTrafficPermitted="false"`, yerel mDNS/loopback (`localhost`, `vorion.local`, `esp32.local`) kontrollü istisnası.
- Acil Cihaz İptali ve 256-bit Anahtar Döndürme (Key Rotation).
- Screen Vision (`F7`) gizlilik kara listesi (şifre yöneticileri, banka sekmeleri, `.env`/`secret` pencereleri) ve çoklu monitör desteği.
- Eklenti (`plugins/`) izin manifestosu (`manifest.json`) ve ardışık 2 açılış çökmesinde otomatik Watchdog Güvenli Mod.

### Yeni Özellikler & Deneyim
- Tek kullanımlık 5 dk geçerli AES-256-GCM **QR Kod Eşleştirme**.
- Aynı odada **Çift Uyanma (Dual Wake-Word) Önleyici** (`pc_active_recently`).
- **Hibrit AI Router** (gizli Mini RAG/pano için yerel **Ollama / LM Studio** + bulut kotası/çevrimdışı auto-fallback).
- **`Alt + Space` Hızlı Komut Paleti** (`/makro`, `/rag`, `/pano`, `/iot`, `/saglik`).
- **Sistem Sağlığı Paneli** ve parola korumalı AES-256-GCM `.vorionbackup` **Dışa/İçe Aktar**.
- **Rolling Memory Sıkıştırma**, günlük/aylık **Token & Maliyet Sayacı**, Android **Doze Koruması** (`VorionForegroundService`) ve **iOS PWA Service Worker** (`/sw.js`).

---

## [v2.0.0] — 2026-11-29
- Zero-Trust Hibrit Mimari (Firebase RTDB `OWNER_UID` kilidi, HMAC-SHA256, `pending_on_boot`, Strict Allowlist Dispatcher).
- Android donanım **AndroidKeyStore (AES-256-GCM)**, bağımsız mobil AI modu, Wake-on-LAN, Ana Ekran Widget'ı, Quick Settings Tile ve OTP filtreli Bildirim Köprüsü.
- Path-Traversal korumalı **Yerel Belge Asistanı (Mini RAG)** ve **Akıllı Dosya Düzenleyici**.
- Hassas veri filtreli **Akıllı Pano Geçmişi** (son 20 kayıt), fare takip eden dinamik Vori maskotu, Edge-TTS/Piper ses profilleri ve JSON tema paketleri.

---

## [v1.0.0] — 2026-11-28
- 6 sekmeli Obsidian & Amber HUD, Vori masaüstü maskotu, Gemini Live API Türkçe sesli sohbet.
- Linksiz 4G/5G Android uzaktan erişim, canlı PC kontrolü, rehber senkronizasyonu, akıllı WhatsApp mesaj hazırlama, Spotify/medya kontrolü, Gmail OTP şifre sıfırlama.
- Windows `.exe`, macOS `.dmg`, Android `.apk` ve iOS PWA ilk sürümü.
