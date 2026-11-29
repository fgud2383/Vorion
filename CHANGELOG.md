# Değişiklik Günlüğü (Changelog)

## [v2.3.1] — 2026-11-29
### Android İmzalama & Paket Geçerliliği Düzeltmesi
- Her derlemede rastgele değişen `Android Debug` anahtarı nedeniyle oluşan *"Paket geçersiz göründüğünden yüklenemedi"* hatası giderildi.
- `android_app/app/build.gradle.kts` üzerinde **v1 + v2 + v3** imzalama etkinleştirildi; GitHub Actions iş akışına kalıcı önbellekli **Vorion Robotics Release Keystore** (veya `KEYSTORE_BASE64` Secret) + **`apksigner verify`** doğrulama adımı eklendi.

### Yenilenmiş Hafıza & Şifreli Gizli Kasa Arayüzü
- `ui.py` içindeki **Kalıcı Hafıza** ve **Şifreli Gizli Kasa** ekranı baştan tasarlandı: kısa *"Ne için kullanılır? / Nasıl kullanılır?"* rehber kutuları, tıklanabilir kategori çipleri, anlık arama, kayıt sayaçları, parola Göster/Gizle ve çözülen gizli değer için tek tık Kopyala/Gizle çubuğu eklendi.

---

## [v2.3.0] — 2026-11-29
### PC Kapalıyken Bağımsız Mobil AI & Sesli Konuşma
- Giriş ekranına **`🤖 PC Kapalı — Bağımsız Modda Aç`** ve **`⚡ PC'yi Uyandır (Wake-on-LAN)`** butonları eklendi; bilgisayar kapalıyken artık uygulamaya doğrudan girilebiliyor.
- Android `MainActivity` içine yerel Türkçe **Ses Tanıma (`RecognizerIntent`)** ve Türkçe **`TextToSpeech`** eklendi; `SecureVault.callGeminiStandalone` çok turlu sohbet geçmişi ve otomatik model fallback desteğiyle güncellendi.
- PC açıkken giriş yapıldığında `pc_mac` ve `gemini_api_key` (`/api/auth` & `/api/mobile_bootstrap`) telefona otomatik senkronize edilerek AndroidKeyStore (AES-256-GCM) kasasında saklanır; ek olarak **`⚙ Bağımsız Mod & WOL Ayarları`** modalı eklendi.

### Güvenilir Wake-on-LAN (Çoklu Alt Ağ Yayını)
- `SecureVault.sendWakeOnLan` tüm aktif IPv4 alt ağ yayın adreslerine ve `255.255.255.255`'e hem UDP Port 9 hem Port 7 üzerinden çoklu paket gönderecek şekilde güçlendirildi.

### Telefondan Bilgisayara Resim, PDF & Dosya Gönderme
- Yeni `/api/transfer_file`, `/api/transfers` ve `/api/open_transfers_folder` uç noktaları (`remote_server.py`) ile telefondan seçilen tekli/çoklu resim, PDF ve belgeler güvenle **`İndirilenler\VORION_Gelen`** klasörüne kaydedilir (Path Traversal ve çalıştırılabilir `.exe`/`.bat`/`.ps1` uzantı engelli, 32 MB limitli).
- Android dosya seçici çoklu seçim (`EXTRA_ALLOW_MULTIPLE`) ve `content://` erişimiyle güncellendi; mobil arayüze **`📤 PC'ye Dosya`** hızlı aksiyonu ve sohbet çubuğu ikonu eklendi.

---

## [v2.2.0] — 2026-11-29
### Ders & Notlar Stüdyosu (Astra AI Yaklaşımı)
- Masaüstü (`ui.py`), Android ve iOS PWA (`mobile_ui/index.html`, `docs/index.html`) için **3 sekmeli Astra AI Ders Stüdyosu**: `💬 Eğitmen & Özet`, `🎯 İnteraktif Quiz`, `🃏 Ezber Kartları (Flashcards)`.
- Ham Markdown (`###`, `**`, `---`) tamamen kaldırıldı; zengin tipografik Markdown motoru, tıklanabilir A/B/C/D şıklı Quiz (skor + adım adım açıklama + *"Yanlışlarımı Tekrar Anlat"*) ve çevrilebilir Flashcard kartları eklendi.

### Yerleşik Zamanlayıcı & Alarm Sesi
- Yeni `set_timer` Gemini Live aracı ve Türkçe çevrimdışı/STT-dayanıklı süre ayrıştırıcısı (`core/offline_commands.py`) eklendi; zamanlayıcı komutları artık Microsoft To-Do açmadan doğrudan VORION arayüzünde çalışır.
- Süre dolduğunda özel oluşturulan 3 tonlu alarm melodisi (`SFX/TimerAlarm.wav`) gecikmesiz çalar, halka **"BİTTİ!"** yanıp söner, Vori maskotu + mobil bildirim ve canlı sesli *"Süre bitti!"* uyarısı verilir.

### Arayüz Tipografisi & Kararlılık
- Okunaksız `Grift` fontu kaldırılarak Windows'ta ClearType destekli **Segoe UI / Segoe UI Semibold** (macOS'ta **SF Pro**) tipografisine ve Windows **High-DPI Awareness** desteğine geçildi; küçük 7–8pt yazılar 9pt tabanına yükseltildi.
- `ui.py` ses oynatıcısındaki eksik `import sys` hatası giderildi.

---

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
