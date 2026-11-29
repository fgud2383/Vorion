## V.O.R.I.O.N v2.0.0 — Hibrit Zero-Trust Ekosistem (Windows, macOS, Android & iOS)

**Vorion Robotics** tarafından geliştirilen V.O.R.I.O.N v2.0.0; **PC kapalıyken bile bağımsız çalışabilen Android uygulaması**, **Zero-Trust HMAC-SHA256 bulut komut güvenliği**, **Yerel Mini RAG**, **akıllı dosya düzenleyici**, **dinamik Vori maskotu** ve **Arduino/ESP32 donanım köprüsü** ile tam bir kişisel yapay zeka ekosistemine dönüştü.

### Öne Çıkan v2.0 Yenilikleri
- **Zero-Trust Güvenlik Mimarisi:** Strict Allowlist Command Dispatcher (ham shell RCE yok), kanonik JSON HMAC-SHA256 imzalama, UUID v4 tek kullanımlık nonce replay koruması, 30 sn canlı pencere, 15/dk hız sınırı, `security_audit.log`, Windows DPAPI / macOS Keychain / AndroidKeyStore AES-256-GCM ve `cleartextTrafficPermitted="false"` + CSP sertleştirilmiş Android WebView.
- **Hibrit Bulut Köprüsü & Wake-on-LAN:** PC kapalıyken bağımsız Android AI + `pending_on_boot` imzalı görev kuyruğu, PC açılışında otomatik senkronizasyon + LAN Magic Packet PC uyandırma.
- **Gmail 6 Haneli Kodla "Şifremi Unuttum" & Pano Paylaşımı:** Masaüstü ve mobilde Gmail OTP ile şifre sıfırlama, mevcut şifre değiştirme, tek dokunuşla telefon ↔ PC pano paylaşımı ve PC Uyut/Kilitle.
- **Görsel Zeka (`F7`) & Yerel Belge Asistanı (Mini RAG):** Path-Traversal korumalı izinli klasörlerde PDF/TXT/MD/datasheet indeksleme ve kaynak dosya + sayfa/bölüm gösterimli yanıtlar.
- **Dinamik Maskot, Ses Kişilikleri & Temalar:** Fare imleci takip eden Vori gözleri, 50 dk mola hatırlatması, Oyun/Odak modu farkındalığı, Edge-TTS/Piper profilleri (*Ciddi/Teknik*, *Esprili*, *Kısa*) ve JSON temalar.
- **Akıllı Dosya Düzenleyici, Hassas Filtreli Pano Geçmişi & Android Widget/Tile:** İndirilenleri otomatik kategorize etme, API anahtarı/parola filtreli son 20 pano geçmişi, Android Ana Ekran Widget'ı, Quick Settings Tile ve OTP filtreli Bildirim Köprüsü.
- **Atölye & Otomasyon:** Arduino/ESP32 USB Seri Port & Wi-Fi köprüsü, Özel Makrolar, Çevrimdışı Komut Motoru, Eklenti Mimarisi (`plugins/`), Görev Takipçisi ve GitHub Auto-Updater.

### İndirme ve Kurulum
1. **Windows:** `VORION-2.0.0-Windows-Setup.exe` (Python gerekmez)
2. **macOS:** `VORION-2.0.0-macOS.dmg` (`VORION.app` -> Applications; ilk açılışta sağ tık -> Aç)
3. **Android:** `VORION-2.0.0-Android.apk`
4. **iOS:** Safari üzerinden açıp **Paylaş -> Ana Ekrana Ekle**
