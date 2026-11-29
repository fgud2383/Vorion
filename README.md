<div align="center">

<img src="Icon/vorion.png" alt="V.O.R.I.O.N Logo" width="110" />

# V.O.R.I.O.N v2.1.0

**Hibrit (Windows • macOS • Android • iOS) Zero-Trust Yapay Zeka Asistanı, Yerel LLM Router & Kişisel Ekosistem**

[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Android%20%7C%20iOS-F59E0B?style=for-the-badge)](https://github.com/fgud2383/Vorion/releases/tag/v2.1.0)
[![AI](https://img.shields.io/badge/AI-Gemini%20Live%20%2B%20Ollama%20%2F%20LM%20Studio-1E293B?style=for-the-badge&logo=google&logoColor=F59E0B)](https://aistudio.google.com/apikey)
[![Security](https://img.shields.io/badge/Zero--Trust-HMAC%20%7C%20SHA256SUMS%20%7C%20Keystore%20%7C%20Watchdog-10B981?style=for-the-badge)](#-zero-trust-siber-güvenlik-mimarisi)
[![Release](https://img.shields.io/badge/Sürüm-v2.1.0-F59E0B?style=for-the-badge)](https://github.com/fgud2383/Vorion/releases/tag/v2.1.0)

<br />

[**Windows Setup v2.1.0 (.exe)**](https://github.com/fgud2383/Vorion/releases/download/v2.1.0/VORION-2.1.0-Windows-Setup.exe) &nbsp;•&nbsp;
[**macOS Kurulum v2.1.0 (.dmg)**](https://github.com/fgud2383/Vorion/releases/download/v2.1.0/VORION-2.1.0-macOS.dmg) &nbsp;•&nbsp;
[**Android v2.1.0 (.apk)**](https://github.com/fgud2383/Vorion/releases/download/v2.1.0/VORION-2.1.0-Android.apk) &nbsp;•&nbsp;
[**SHA256SUMS.txt**](https://github.com/fgud2383/Vorion/releases/download/v2.1.0/SHA256SUMS.txt) &nbsp;•&nbsp;
[**İlk Kurulum Rehberi**](docs/SETUP_GUIDE_v2.1.md)

</div>

---

**V.O.R.I.O.N v2.1.0**, [Vorion Robotics](https://www.instagram.com/vorionrobotics/) tarafından geliştirilen; **Zero-Trust bulut güvenliği**, **SHA-256 doğrulamalı Auto-Updater**, **Hibrit AI Router (Gemini + yerel Ollama/LM Studio)**, **`Alt+Space` Komut Paleti**, **eklenti izin manifestosu + Watchdog Güvenli Mod**, **tek kullanımlık şifreli QR eşleştirme**, **Screen Vision gizlilik kara listesi** ve **Android Doze korumalı hibrit ekosistem** sunan yeni nesil yapay zeka asistanıdır.

---

## Hibrit Sistem Mimarisi (v2.1.0)

```mermaid
flowchart LR
    subgraph Mobile ["Android / iOS PWA (SW + Web Push)"]
        UI["Hardened WebView + CSP + Dual-Wake Guard"]
        Vault["AndroidKeyStore AES-256-GCM<br/>HMAC-SHA256 + QR Pairing + Standalone AI"]
        BG["Foreground Service (Doze Guard) + Widget + QS Tile"]
    end

    subgraph Cloud ["Zero-Trust Firebase RTDB (OWNER_UID Lock)"]
        Status["device_status<br/>pc_online + pc_active_recently"]
        CmdQ["commands<br/>live / pending_on_boot"]
        Mem["memory (Rolling Summary)"]
    end

    subgraph Desktop ["Windows / macOS Masaüstü (Watchdog Safe Mode)"]
        Bridge["HybridCloudBridge + Key Rotation"]
        Guard["CommandSecurityGuard + Audit Log"]
        Router["Hybrid AI Router<br/>Gemini Cloud <-> Local Ollama / LM Studio"]
        Tools["Alt+Space Palette + Vision Privacy Filter + Mini RAG + IoT"]
    end

    UI <--> Vault
    Vault -- "PC Kapali: Direkt HTTPS Gemini" --> AI[(Google Gemini API)]
    Vault -- "HMAC Imzali Komutlar" --> CmdQ
    Bridge <--> Cloud
    Bridge --> Guard --> Router --> Tools
```

---

## Ekran Görüntüleri

| Ana Ekran & Canlı HUD | Ders, Not Defterleri & Mini RAG |
| :---: | :---: |
| ![V.O.R.I.O.N Ana Ekran](docs/screenshots/desktop-home.png) | ![V.O.R.I.O.N Ders ve Notlar](docs/screenshots/desktop-study.png) |

| Kalıcı Hafıza & Şifreli Gizli Kasa | Mobil Erişim, QR Eşleştirme & Gmail OTP |
| :---: | :---: |
| ![V.O.R.I.O.N Hafıza ve Kasa](docs/screenshots/desktop-vault.png) | ![V.O.R.I.O.N Mobil Erişim](docs/screenshots/desktop-remote.png) |

<div align="center">
  <img src="docs/screenshots/mobile-home.jpg" alt="V.O.R.I.O.N Android Ana Ekran" width="290" />
  &nbsp;&nbsp;&nbsp;&nbsp;
  <img src="docs/screenshots/mobile-menu.jpg" alt="V.O.R.I.O.N Android Menü ve Not Defterleri" width="290" />
</div>

---

## v2.1.0 Yenilikleri

- **CI/CD & Release Bütünlüğü:** Kalıcı Android Release Keystore desteği (`KEYSTORE_BASE64`), otomatik `SHA256SUMS.txt` üretimi ve kurulum öncesi sabit zamanlı **SHA-256 / Ed25519 bütünlük doğrulamalı Auto-Updater** (hash uyuşmazsa dosya silinir ve `security_audit.log`'a yazılır).
- **Acil Cihaz İptali & Anahtar Döndürme:** Mobil Erişim sekmesindeki tek butonla yeni 256-bit `DEVICE_SHARED_SECRET` üretilir, eski telefon oturumları ve bekleyen bulut komutları anında iptal edilir.
- **Screen Vision (`F7`) Gizlilik Kara Listesi & Çoklu Monitör:** Bitwarden/KeePass/1Password, banka sekmeleri ve `.env`/`secret` pencereleri açıkken ekran yakalamayı otomatik engeller; çoklu monitörde aktif pencerenin bulunduğu monitörü seçer.
- **Eklenti İzin Manifestosu & Watchdog Güvenli Mod:** Her eklenti `manifest.json` içinde `permissions` beyan etmek zorundadır; ardışık 2 açılış çökmesinde otomatik eklentisiz **Güvenli Mod** devreye girer.
- **Tek Kullanımlık Şifreli QR Eşleştirme & Çift Uyanma Önleyici:** 5 dk geçerli PIN korumalı AES-256-GCM QR eşleştirme paketi; PC son 2 dakikada aktifse Android sesli uyandırmayı otomatik pasife alır.
- **Sistem Sağlığı Paneli & AES-256-GCM Yedekleme:** Tek bakışta Firebase/HMAC/Seri Port/AI/Audit durumu + parola korumalı `.vorionbackup` Dışa/İçe Aktar.
- **Hibrit AI Router (Ollama / LM Studio):** Gizli Mini RAG ve pano özetlerini buluta çıkarmadan yerel LLM'e yönlendirir; internet/kota sorununda otomatik yerel modele düşer.
- **`Alt + Space` Hızlı Komut Paleti:** Spotlight/Raycast tarzı klavye odaklı komut çubuğu (`/makro`, `/rag`, `/pano`, `/iot`, `/saglik`).
- **Hafıza Sıkıştırma (Rolling Summary), Token/Maliyet Sayacı & iOS PWA Service Worker:** Eski sohbetleri otomatik özetler, günlük/aylık API maliyet uyarısı verir ve `/sw.js` ile iOS Safari çevrimdışı önbellek + Web Push altyapısı sunar.

---

## Hızlı Kurulum (v2.1.0)

> Detaylı Firebase, Gmail OTP, Release Keystore (`keytool`) ve Ollama ayarları için [**İlk Kurulum Rehberi (v2.1.0)**](docs/SETUP_GUIDE_v2.1.md) belgesine bakın.

### Windows
1. [**VORION-2.1.0-Windows-Setup.exe**](https://github.com/fgud2383/Vorion/releases/download/v2.1.0/VORION-2.1.0-Windows-Setup.exe) dosyasını indirip kurun *(Python gerekmez)*.
2. **SmartScreen Notu:** Windows Defender uyarısı çıkarsa **"Ek bilgi" → "Yine de çalıştır"** seçeneğine tıklayın.
3. [Google AI Studio](https://aistudio.google.com/apikey) üzerinden ücretsiz **Gemini API Anahtarı** alıp ilk açılışta kaydedin.

### macOS (Apple Silicon & Intel)
1. [**VORION-2.1.0-macOS.dmg**](https://github.com/fgud2383/Vorion/releases/download/v2.1.0/VORION-2.1.0-macOS.dmg) dosyasını indirip `VORION.app` uygulamasını **Applications** klasörüne sürükleyin.
2. İlk açılışta `VORION.app` üzerine **sağ tık → Aç (Open)** yapın.

### Android
1. [**VORION-2.1.0-Android.apk**](https://github.com/fgud2383/Vorion/releases/download/v2.1.0/VORION-2.1.0-Android.apk) dosyasını telefonunuza kurun *(Play Protect uyumludur; "Bilinmeyen kaynak / Yine de yükle" onayı yeterlidir)*.
2. Uygulama açıldığında yalnızca **Kullanıcı Adı** ve **Şifre** ile giriş yapın *(şifrenizi unutursanız alttaki küçük **"Şifremi unuttum"** bağlantısıyla Gmail'e 6 haneli kod isteyebilirsiniz)*.
3. Bilgisayardaki **Mobil Erişim** sekmesinden hesabınızı kaydedip **Uzaktan Erişimi Başlat**'a bastığınızda Android uygulamanız link girmeden otomatik bağlanır.

### iOS (iPhone / iPad — Tam Ekran PWA + Service Worker)
1. iPhone veya iPad'de **Safari** üzerinden V.O.R.I.O.N mobil arayüzünü açın:
   - GitHub Pages etkinse doğrudan: `https://fgud2383.github.io/Vorion/` *(Depo Ayarları → Pages → Branch: `main`, Folder: `/docs`)*
   - veya bilgisayardaki V.O.R.I.O.N **Mobil Erişim** açıkken tarayıcıdan erişin.
2. Safari alt çubuğundan **Paylaş (⬆) → Ana Ekrana Ekle** seçeneğine dokunun *(App Store veya Apple Geliştirici hesabı gerekmez)*.
3. Ana ekrandaki **V.O.R.I.O.N** simgesinden Dynamic Island / çentik uyumlu tam ekran uygulama olarak açıp kullanıcı adı + şifrenizle giriş yapın.

---

## Klavye Kısayolları

| Kısayol | İşlev |
| :--- | :--- |
| `Alt + Space` | Hızlı Komut Paleti (Spotlight / Raycast tarzı) |
| `F4` / `Ctrl+M` | Mikrofonu sustur / aç |
| `F5` | Asistanı duraklat / devam et |
| `F6` | Webcam canlı akışını aç / kapat |
| `F7` / `Ctrl+Shift+V` | Gizlilik Korumalı Hızlı Ekran Analizi (Screen Vision) |
| `F11` / `Ctrl+F` | Tam ekran aç / kapat |
| `ESC` | Tam ekrandan çık |

---

<div align="center">

**Vorion Robotics** tarafından geliştirilmiştir.  
Instagram: [@vorionrobotics](https://www.instagram.com/vorionrobotics/)

</div>
