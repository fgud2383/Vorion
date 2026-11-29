<div align="center">

<img src="Icon/vorion.png" alt="V.O.R.I.O.N Logo" width="110" />

# V.O.R.I.O.N v2.0

**Hibrit (Windows + macOS + Android + iOS) Zero-Trust Yapay Zeka Asistanı & Kişisel Ekosistem**

[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Android%20%7C%20iOS-F59E0B?style=for-the-badge)](https://github.com/fgud2383/Vorion/releases/tag/v2.0.0)
[![AI](https://img.shields.io/badge/Powered%20by-Google%20Gemini%20Live%20API-1E293B?style=for-the-badge&logo=google&logoColor=F59E0B)](https://aistudio.google.com/apikey)
[![Security](https://img.shields.io/badge/Zero--Trust-HMAC--SHA256%20%7C%20Keystore%20%7C%20DPAPI-10B981?style=for-the-badge)](#-zero-trust-siber-güvenlik-mimarisi)
[![Release](https://img.shields.io/badge/Sürüm-v2.0.0-F59E0B?style=for-the-badge)](https://github.com/fgud2383/Vorion/releases/tag/v2.0.0)

<br />

[**Windows Setup v2.0 (.exe)**](https://github.com/fgud2383/Vorion/releases/download/v2.0.0/VORION-2.0.0-Windows-Setup.exe) &nbsp;•&nbsp;
[**macOS Kurulum v2.0 (.dmg)**](https://github.com/fgud2383/Vorion/releases/download/v2.0.0/VORION-2.0.0-macOS.dmg) &nbsp;•&nbsp;
[**Android v2.0 (.apk)**](https://github.com/fgud2383/Vorion/releases/download/v2.0.0/VORION-2.0.0-Android.apk) &nbsp;•&nbsp;
[**iOS (iPhone / iPad)**](#-ios-iphone--ipad)

</div>

---

**V.O.R.I.O.N v2.0**, [Vorion Robotics](https://www.instagram.com/vorionrobotics/) tarafından geliştirilen; **PC kapalıyken bile bağımsız çalışan Android uygulaması**, **PC açıldığında otomatik senkronizasyon ve bekleyen görev (`pending_on_boot`) yürütme**, **Zero-Trust HMAC-SHA256 komut doğrulaması**, **Yerel Belge Asistanı (Mini RAG)**, **etkileşimli Vori masaüstü maskotu** ve **Arduino/ESP32 donanım köprüsü** sunan kapsamlı yapay zeka ekosistemidir.

---

## Hibrit Sistem Mimarisi (v2.0)

```mermaid
flowchart LR
    subgraph Mobile ["Android / iOS Uygulamasi"]
        UI["Hardened WebView + CSP"]
        Vault["AndroidKeyStore AES-256-GCM<br/>HMAC-SHA256 Signer + Standalone AI"]
        WoL["Wake-on-LAN / Widget / QS Tile"]
    end

    subgraph Cloud ["Zero-Trust Firebase RTDB (OWNER_UID Lock)"]
        Status["device_status<br/>pc_online + last_seen"]
        CmdQ["commands<br/>live / pending_on_boot"]
        Mem["memory<br/>Ortak Not & Hafiza"]
    end

    subgraph Desktop ["Windows / macOS Masaüstü"]
        Bridge["HybridCloudBridge<br/>Exponential Backoff"]
        Guard["CommandSecurityGuard<br/>HMAC + Nonce + 30s + 15/dk"]
        Allow["Strict Allowlist Dispatcher<br/>No Raw Shell RCE"]
        Core["Gemini Live + Mini RAG + Vori + IoT"]
    end

    UI <--> Vault
    Vault -- "PC Kapali: Direkt HTTPS Gemini" --> AI[(Google Gemini API)]
    Vault -- "HMAC Imzali Komutlar" --> CmdQ
    Vault <--> Status
    Vault <--> Mem
    WoL -. "LAN Magic Packet" .-> Desktop
    Bridge <--> Cloud
    Bridge --> Guard --> Allow --> Core
```

---

## Ekran Görüntüleri

### Masaüstü Arayüzü (Obsidian & Amber HUD + Vori Maskotu)

| Ana Ekran & Canlı HUD | Ders, Not Defterleri & Özet Asistanı |
| :---: | :---: |
| ![V.O.R.I.O.N Ana Ekran](docs/screenshots/desktop-home.png) | ![V.O.R.I.O.N Ders ve Notlar](docs/screenshots/desktop-study.png) |

| Kalıcı Hafıza & Şifreli Gizli Kasa | Linksiz Mobil Uzaktan Erişim (4G/5G + Gmail OTP) |
| :---: | :---: |
| ![V.O.R.I.O.N Hafıza ve Kasa](docs/screenshots/desktop-vault.png) | ![V.O.R.I.O.N Mobil Erişim](docs/screenshots/desktop-remote.png) |

### Android Uygulaması (Hibrit Mod + Canlı PC Kontrolü)

<div align="center">
  <img src="docs/screenshots/mobile-home.jpg" alt="V.O.R.I.O.N Android Ana Ekran" width="290" />
  &nbsp;&nbsp;&nbsp;&nbsp;
  <img src="docs/screenshots/mobile-menu.jpg" alt="V.O.R.I.O.N Android Menü ve Not Defterleri" width="290" />
</div>

---

## v2.0 Yenilikleri ve Öne Çıkan Özellikler

### 1. Hibrit Ekosistem, Bulut Köprüsü & Wake-on-LAN
- **PC Kapalıyken Bağımsız Mobil Mod:** Android uygulaması doğrudan Gemini API'sine HTTPS üzerinden bağlanır; masaüstü komutlarını HMAC-SHA256 ile imzalayıp `pending_on_boot` olarak kuyruğa alır.
- **PC Açıldığında Otomatik Senkronizasyon:** Windows/Mac uygulaması arka planda (`--background`) başlar, önce bekleyen görevleri sırayla çalıştırır, sonra canlı dinlemeye geçer.
- **Wake-on-LAN (⚡ PC Uyandır):** Aynı Wi-Fi ağında kapalı PC'yi tek dokunuşla uyandırır.
- **Gmail 6 Haneli Kodla "Şifremi Unuttum" & Pano Paylaşımı:** Mobil giriş şifresi sıfırlama, tek dokunuşla telefon ↔ PC pano aktarımı, PC Uyut/Kilitle ve medya kontrolü.

### 2. Görsel Zeka (Screen Vision) & Yerel Belge Asistanı (Mini RAG)
- **Tek Tuşla Ekran Analizi (`F7` / `Ctrl+Shift+V`):** Aktif penceredeki kod hatalarını, şemaları veya yabancı dildeki uyarıları anında açıklar.
- **Yerel Mini RAG:** Yalnızca izinli klasörlerdeki PDF, TXT, MD ve datasheet belgelerini indeksler; sorulara `[Dosya Adı • Sayfa/Bölüm]` kaynak göstererek yanıt verir.

### 3. Dinamik Vori Maskotu, Ses Kişilikleri & Temalar
- **Canlı Masaüstü Maskotu:** Fare imlecini gözleriyle takip eder, 50 dakikalık kesintisiz oturumda su/mola hatırlatması yapar; Oyun Modunda (`GAMING`) bildirimleri susturur, kod/ders sırasında Odak Moduna (`FOCUS`) geçer.
- **Doğal Seslendirme & Karakter Profilleri:** **Edge-TTS** + çevrimdışı **Piper TTS** desteği; *Ciddi/Teknik*, *Esprili/Samimi* ve *Kısa/Özet* modları.
- **JSON Tema Paketleri:** `themes/` altında Obsidian Amber, Siberpunk Neon, Minimal Karanlık ve Retro Terminal.

### 4. Akıllı Dosya Düzenleyici, Pano Geçmişi, Android Widget & IoT
- **Akıllı Dosya Düzenleyici:** İndirilenleri PDF, Görsel, Arşiv, 3D Model (`.stl`, `.3mf`, `.step`), Kod ve Medya klasörlerine güvenli taşır.
- **Hassas Veri Filtreli Pano Geçmişi:** Son 20 kopyalanan metni/linki tutar; API anahtarlarını, JWT tokenları ve şifreleri otomatik hariç tutar.
- **Android Pratik Özellikler:** Ana Ekran **Widget**'ı, Bildirim Paneli **Quick Settings Tile**, izinli uygulamalar (WhatsApp/Gmail/Telegram) için OTP filtreli Bildirim Köprüsü ve titreşim/pil/bildirim native arayüzü.
- **Atölye & Donanım Entegrasyonu:** Arduino/ESP32 USB Seri Port + yerel Wi-Fi HTTP kontrolü, Özel Makrolar, Çevrimdışı Komut Motoru, Eklenti Mimarisi (`plugins/`), Uzun Görev Takipçisi ve Otomatik Güncelleyici.

---

## Zero-Trust Siber Güvenlik Mimarisi

- **No Raw RCE (Strict Allowlist):** Buluttan gelen hiçbir metin asla `shell=True` veya `cmd.exe` içine verilmez; yalnızca sabit `action_id` beyaz listesi ve tip/sınır doğrulamalı parametreler çalışır.
- **HMAC-SHA256 + UUID v4 Nonce + Replay Koruması:** Her bulut komutu `DEVICE_SHARED_SECRET` ile kanonik JSON üzerinden imzalanır; `live` komutlarda 30 sn zaman penceresi, `pending_on_boot` komutlarda tek kullanımlık disk önbellekli `nonce` zorunludur.
- **Rate Limiting & Denetim Günlüğü:** Dakikada maks. 15 komut (aşımında 120 sn otomatik kilit); tüm kabul/red kararları `security_audit.log` dosyasına yazılır.
- **Donanım & İşletim Sistemi Kasa Şifrelemesi:** Windows'ta **DPAPI**, macOS'ta **Apple Keychain**, Android'de donanım tabanlı **AndroidKeyStore (AES-256-GCM)**; açıkta sabitlenmiş hiçbir anahtar bulunmaz.
- **Sertleştirilmiş Android WebView:** `allowFileAccess=false`, `allowUniversalAccessFromFileURLs=false`, `cleartextTrafficPermitted=false` (yalnızca HTTPS/WSS) ve katı **CSP**.
- **Path Traversal Koruması:** Mini RAG ve Dosya Düzenleyici yalnızca açıkça izin verilmiş kök klasörler içinde çalışır; `../` kaçışları engellenir.

---

## Hızlı Kurulum (v2.0.0)

### Windows
1. [**VORION-2.0.0-Windows-Setup.exe**](https://github.com/fgud2383/Vorion/releases/download/v2.0.0/VORION-2.0.0-Windows-Setup.exe) dosyasını indirip kurun *(Python gerekmez)*.
2. [Google AI Studio](https://aistudio.google.com/apikey) üzerinden ücretsiz **Gemini API Anahtarı** alıp ilk açılışta kaydedin.
3. Hibrit Firebase bulut senkronizasyonu için `.env.example` dosyasını inceleyip `firebase/database.rules.json` kurallarını kendi `OWNER_UID` değerinizle Firebase projenize yükleyin.

### macOS (Apple Silicon & Intel)
1. [**VORION-2.0.0-macOS.dmg**](https://github.com/fgud2383/Vorion/releases/download/v2.0.0/VORION-2.0.0-macOS.dmg) dosyasını indirip `VORION.app` uygulamasını **Applications** klasörüne sürükleyin.
2. İlk açılışta `VORION.app` üzerine **sağ tık → Aç (Open)** yapın. API anahtarınız **Apple Keychain** ile şifrelenir.

### Android
1. [**VORION-2.0.0-Android.apk**](https://github.com/fgud2383/Vorion/releases/download/v2.0.0/VORION-2.0.0-Android.apk) dosyasını kurun.
2. Bilgisayardaki **Mobil Erişim** sekmesinden kullanıcı adı + şifre (+ isteğe bağlı Gmail) belirleyip giriş yapın.

### iOS (iPhone / iPad)
1. Safari'den V.O.R.I.O.N mobil arayüzünü açıp **Paylaş (⬆) → Ana Ekrana Ekle** ile tam ekran uygulama olarak kurun.

---

## Klavye Kısayolları

| Kısayol | İşlev |
| :--- | :--- |
| `F4` / `Ctrl+M` | Mikrofonu sustur / aç |
| `F5` | Asistanı duraklat / devam et |
| `F6` | Webcam canlı akışını aç / kapat |
| `F7` / `Ctrl+Shift+V` | Hızlı Ekran Analizi (Screen Vision) |
| `F11` / `Ctrl+F` | Tam ekran aç / kapat |
| `ESC` | Tam ekrandan çık |

---

<div align="center">

**Vorion Robotics** tarafından geliştirilmiştir.  
Instagram: [@vorionrobotics](https://www.instagram.com/vorionrobotics/)

</div>
