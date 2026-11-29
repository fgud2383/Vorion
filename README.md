<div align="center">

<img src="Icon/vorion.png" alt="V.O.R.I.O.N Logo" width="110" />

# V.O.R.I.O.N v2.3.1

**Hibrit (Windows • macOS • Android • iOS) Zero-Trust Yapay Zeka Asistanı, Bağımsız Mobil AI, Astra AI Ders Stüdyosu & Dosya Transferi**

[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Android%20%7C%20iOS-F59E0B?style=for-the-badge)](https://github.com/fgud2383/Vorion/releases/tag/v2.3.1)
[![AI](https://img.shields.io/badge/AI-Gemini%20Live%20%2B%20Ollama%20%2F%20LM%20Studio-1E293B?style=for-the-badge&logo=google&logoColor=F59E0B)](https://aistudio.google.com/apikey)
[![Security](https://img.shields.io/badge/Zero--Trust-HMAC%20%7C%20SHA256SUMS%20%7C%20Keystore%20%7C%20Watchdog-10B981?style=for-the-badge)](#-zero-trust-siber-güvenlik-mimarisi)
[![Release](https://img.shields.io/badge/Sürüm-v2.3.1-F59E0B?style=for-the-badge)](https://github.com/fgud2383/Vorion/releases/tag/v2.3.1)

<br />

[**Windows Setup v2.3.1 (.exe)**](https://github.com/fgud2383/Vorion/releases/download/v2.3.1/VORION-2.3.1-Windows-Setup.exe) &nbsp;•&nbsp;
[**macOS Kurulum v2.3.1 (.dmg)**](https://github.com/fgud2383/Vorion/releases/download/v2.3.1/VORION-2.3.1-macOS.dmg) &nbsp;•&nbsp;
[**Android v2.3.1 (.apk)**](https://github.com/fgud2383/Vorion/releases/download/v2.3.1/VORION-2.3.1-Android.apk) &nbsp;•&nbsp;
[**SHA256SUMS.txt**](https://github.com/fgud2383/Vorion/releases/download/v2.3.1/SHA256SUMS.txt) &nbsp;•&nbsp;
[**İlk Kurulum Rehberi**](docs/SETUP_GUIDE_v2.1.md)

</div>

---

**V.O.R.I.O.N v2.3.1**, [Vorion Robotics](https://www.instagram.com/vorionrobotics/) tarafından geliştirilen; **PC kapalıyken bile telefondan sesli/yazılı bağımsız AI sohbet**, **girişsiz Wake-on-LAN PC uyandırma**, **telefondan PC'ye resim/PDF/belge transferi**, **Astra AI etkileşimli Ders/Quiz/Ezber Kartı Stüdyosu**, **yenilenmiş Hafıza & Şifreli Gizli Kasa**, **yerleşik alarm sesli zamanlayıcı (`set_timer`)** ve **Zero-Trust bulut güvenliği** sunan yeni nesil yapay zeka asistanıdır.

---

## Hibrit Sistem Mimarisi (v2.3.1)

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

## v2.3.0 Yenilikleri

- **PC Kapalıyken Bağımsız Mobil AI & Türkçe Sesli Konuşma:** Bilgisayarınız kapalıyken giriş ekranından tek dokunuşla **Bağımsız Mod**a geçin; Android yerel Türkçe ses tanıma + `TextToSpeech` ve AndroidKeyStore şifreli Gemini API ile PC olmadan konuşun.
- **Girişsiz Wake-on-LAN & Otomatik MAC Senkronizasyonu:** PC açıkken 1 kez bağlandığınızda MAC adresiniz ve API anahtarınız telefona otomatik senkronize edilir; PC kapalıyken giriş ekranından bile **`⚡ PC'yi Uyandır`** ile bilgisayarınızı açabilirsiniz.
- **Telefondan PC'ye Resim, PDF & Çoklu Dosya Transferi (`📤 PC'ye Dosya`):** Fotoğraf, PDF, belge ve arşivleri (32 MB'a kadar) doğrudan bilgisayarınızın `İndirilenler\VORION_Gelen` klasörüne gönderin (zararlı `.exe`/`.bat`/`.ps1` ve Path Traversal korumalı).
- **Astra AI Ders & Notlar Stüdyosu (Masaüstü + Android + iOS PWA):** Zengin Markdown motoru, Feynman & Sokratik ders anlatımı, tıklanabilir A/B/C/D şıklı İnteraktif Quiz ve çevrilebilir Ezber Kartları (Flashcards).
- **Yerleşik Zamanlayıcı (`set_timer`) & "Süre Bitti" Alarm Sesi:** Sesli/yazılı zamanlayıcı komutları To-Do açmadan doğrudan VORION arayüzünde çalışır ve süre bitince 3 tonlu alarm çalar.
- **ClearType / High-DPI Tipografi & Zero-Trust Güvenlik:** `Segoe UI` net yazı tipi, `SHA256SUMS.txt` Auto-Updater, kalıcı Release Keystore, Screen Vision gizlilik filtresi, Watchdog Güvenli Mod, QR eşleştirme ve Ollama/LM Studio Hibrit AI Router.

---

## Hızlı Kurulum (v2.3.1)

> Detaylı Firebase, Gmail OTP, Release Keystore (`keytool`) ve Ollama ayarları için [**İlk Kurulum Rehberi**](docs/SETUP_GUIDE_v2.1.md) belgesine bakın.

### Windows
1. [**VORION-2.3.1-Windows-Setup.exe**](https://github.com/fgud2383/Vorion/releases/download/v2.3.1/VORION-2.3.1-Windows-Setup.exe) dosyasını indirip kurun *(Python gerekmez)*.
2. **SmartScreen Notu:** Windows Defender uyarısı çıkarsa **"Ek bilgi" → "Yine de çalıştır"** seçeneğine tıklayın.
3. [Google AI Studio](https://aistudio.google.com/apikey) üzerinden ücretsiz **Gemini API Anahtarı** alıp ilk açılışta kaydedin.

### macOS (Apple Silicon & Intel)
1. [**VORION-2.3.1-macOS.dmg**](https://github.com/fgud2383/Vorion/releases/download/v2.3.1/VORION-2.3.1-macOS.dmg) dosyasını indirip `VORION.app` uygulamasını **Applications** klasörüne sürükleyin.
2. İlk açılışta `VORION.app` üzerine **sağ tık → Aç (Open)** yapın.

### Android
1. [**VORION-2.3.1-Android.apk**](https://github.com/fgud2383/Vorion/releases/download/v2.3.1/VORION-2.3.1-Android.apk) dosyasını telefonunuza kurun *(Kalıcı v1+v2+v3 imzalı ve Play Protect uyumludur; eski debug sürüm yüklüyse yalnızca ilk geçişte kaldırıp kurun)*.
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
