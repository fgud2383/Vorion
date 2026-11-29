## V.O.R.I.O.N v2.3.0 — PC Kapalıyken Bağımsız Mobil AI, Girişsiz Wake-on-LAN & Telefondan PC'ye Dosya Transferi

**Vorion Robotics** tarafından geliştirilen **V.O.R.I.O.N v2.3.0**; bilgisayarınız kapalıyken bile telefondan VORION ile **sesli ve yazılı konuşma (Bağımsız Mod)**, giriş ekranından dahi tek dokunuşla **Wake-on-LAN (PC Uyandırma)** ve telefondan bilgisayara **Resim, PDF ve belge gönderme** özelliklerini getirir.

### Öne Çıkan v2.3.0 Yenilikleri
- **PC Kapalıyken Telefondan Sesli & Yazılı AI Sohbet (Bağımsız Mod):**
  - Artık giriş ekranında takılmadan **`🤖 PC Kapalı — Bağımsız Modda Aç`** butonuyla uygulamaya girip Gemini AI ile çok turlu sohbet edebilirsiniz.
  - **Android Yerel Türkçe Ses Girişi & Sesli Yanıt (TTS):** Büyük 🎤 çekirdeğine dokunduğunuzda Android yerel Türkçe ses tanıma açılır ve VORION yanıtları Android Türkçe `TextToSpeech` ile sesli okur.
  - **Otomatik Kasa Senkronizasyonu:** Bilgisayarınız açıkken 1 kez giriş yaptığınızda Gemini API anahtarınız donanım tabanlı **AndroidKeyStore (AES-256-GCM)** kasasına otomatik senkronize edilir *(isterseniz ⚙ Bağımsız Mod Ayarları'ndan manuel de girebilirsiniz)*.
- **Giriş Ekranından & Uygulama İçinden Otomatik Wake-on-LAN:**
  - PC açıkken bağlandığınızda bilgisayarınızın gerçek **MAC adresi** telefona otomatik kaydedilir.
  - PC kapalıyken hem **Giriş Ekranı** üzerindeki **`⚡ PC'yi Uyandır (Wake-on-LAN)`** butonundan hem de Bağımsız Mod içinden *"PC'yi uyandır"* diyerek bilgisayarı açabilirsiniz (tüm aktif yerel ağlara UDP Port 9 & 7 çoklu yayın).
- **Telefondan PC'ye Resim, PDF ve Dosya Gönderme (`📤 PC'ye Dosya`):**
  - Telefon galerisinden veya dosya yöneticisinden tekli ya da **çoklu** resim (`.jpg`, `.png`, `.webp`), `.pdf`, Word/Excel/PowerPoint, `.zip`, ses/video dosyalarını (32 MB'a kadar) tek dokunuşla PC'deki **`İndirilenler\VORION_Gelen`** klasörüne gönderin.
  - Zero-Trust güvenlik gereği çalıştırılabilir zararlı uzantılar (`.exe`, `.bat`, `.ps1`, `.cmd`, `.vbs`) ve Path Traversal girişimleri sunucu tarafında otomatik engellenir.
- **Tüm v2.2.0 Yenilikleri Dahil:** Astra AI Ders & Notlar Stüdyosu (zengin Markdown, tıklanabilir Quiz, çevrilebilir Ezber Kartları), yerleşik alarm sesli zamanlayıcı (`set_timer` + `TimerAlarm.wav`) ve ClearType / High-DPI `Segoe UI` arayüz tipografisi.

### İndirme ve Kurulum
> **Detaylı Kurulum Rehberi (Firebase, Gmail OTP, Release Keystore, Ollama):** [docs/SETUP_GUIDE_v2.1.md](https://github.com/fgud2383/Vorion/blob/main/docs/SETUP_GUIDE_v2.1.md)

1. **Windows:** `VORION-2.3.0-Windows-Setup.exe` *(SmartScreen uyarısı çıkarsa **Ek bilgi → Yine de çalıştır**)*
2. **macOS:** `VORION-2.3.0-macOS.dmg` *(`VORION.app` → Applications; ilk açılışta **sağ tık → Aç**)*
3. **Android:** `VORION-2.3.0-Android.apk` *(Play Protect uyumlu, Bağımsız Mod AI + Yerel Türkçe Ses/TTS + Wake-on-LAN + Çoklu Dosya Transferi)*
4. **iOS (iPhone / iPad):** Safari'de `https://fgud2383.github.io/Vorion/` veya bilgisayar tüneli üzerinden açıp **Paylaş (⬆) → Ana Ekrana Ekle** ile tam ekran PWA olarak kurun.
5. **Doğrulama:** İndirdiğiniz dosyanın SHA-256 özetini `SHA256SUMS.txt` ile doğrulayabilirsiniz.
