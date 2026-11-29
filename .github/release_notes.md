## V.O.R.I.O.N v2.2.0 — Astra AI Ders Stüdyosu, Yerleşik Zamanlayıcı & Net Tipografi

**Vorion Robotics** tarafından geliştirilen **V.O.R.I.O.N v2.2.0**; Astra AI tarzı tamamen yenilenmiş **Ders & Notlar Stüdyosu**, Microsoft To-Do açmadan doğrudan arayüzde çalışan **yerleşik zamanlayıcı (`set_timer`) + "Süre Bitti" alarm sesi**, **ClearType & High-DPI net arayüz tipografisi (`Segoe UI`)** ve Zero-Trust Hibrit Ekosistem altyapısını tek sürümde birleştirir.

### Öne Çıkan v2.2.0 Yenilikleri
- **Astra AI Ders & Notlar Stüdyosu (Masaüstü + Android + iOS PWA):**
  - Ham Markdown (`###`, `**`, `---`) tamamen kaldırıldı; temiz başlıklar, kalın vurgular, kod blokları ve uyarı kutularıyla zengin tipografi render motoru eklendi.
  - **Feynman & Sokratik Ders Anlatımı** ve **Sınav Odaklı Özet** motoru.
  - **Gerçek Tıklanabilir İnteraktif Quiz:** A/B/C/D şıkları, ilerleme çubuğu, anlık doğru/yanlış geri bildirimi, adım adım açıklama, ipucu ve *"Yanlışlarımı Tekrar Anlat"* özelliği.
  - **Etkileşimli Ezber Kartları (Flashcards):** Tıklayarak ön/arka yüzü çevrilen kartlar ve hızlı devam çipleri.
- **Yerleşik Zamanlayıcı (`set_timer`) & "Süre Bitti" Alarm Sesi:**
  - *"2 dakikalık zamanlayıcı kur"*, *"30 saniye geri sayım"*, *"25 dk pomodoro"* veya *"kronometre başlat"* komutları artık Microsoft To-Do açmak yerine doğrudan VORION'un kendi zamanlayıcısını başlatır (STT bölünmelerine ve yanlış yönlendirmelere karşı akıllı koruma dahildir).
  - Süre dolduğunda özel oluşturulan 3 tonlu yüksek netlikli alarm melodisi (`SFX/TimerAlarm.wav`) çalar, zamanlayıcı halkası **"BİTTİ!"** uyarısıyla yanıp söner, Vori maskotu ve mobil cihaza bildirim gider ve canlı oturumda sesli *"Süre bitti!"* uyarısı verilir.
- **Net Arayüz Tipografisi & High-DPI Desteği:**
  - `Grift` fontu kaldırılarak Windows'ta net ClearType destekli **Segoe UI / Segoe UI Semibold** (macOS'ta **SF Pro**) tipografisine geçildi; High-DPI desteği ve okunaklı minimum yazı boyutları eklendi.
- **Tüm v2.1.0 Zero-Trust & Ekosistem Özellikleri Dahil:**
  - `SHA256SUMS.txt` + Ed25519 bütünlük doğrulamalı Auto-Updater, kalıcı Android Release Keystore, Acil Cihaz İptali/Anahtar Döndürme, Screen Vision (`F7`) gizlilik kara listesi, eklenti izin manifestosu + Watchdog Güvenli Mod, şifreli QR eşleştirme, Hibrit AI Router (Ollama/LM Studio), `Alt+Space` Komut Paleti ve iOS PWA Service Worker (`/sw.js`).

### İndirme ve Kurulum
> **Detaylı Kurulum Rehberi (Firebase, Gmail OTP, Release Keystore, Ollama):** [docs/SETUP_GUIDE_v2.1.md](https://github.com/fgud2383/Vorion/blob/main/docs/SETUP_GUIDE_v2.1.md)

1. **Windows:** `VORION-2.2.0-Windows-Setup.exe` *(SmartScreen uyarısı çıkarsa **Ek bilgi → Yine de çalıştır**)*
2. **macOS:** `VORION-2.2.0-macOS.dmg` *(`VORION.app` → Applications; ilk açılışta **sağ tık → Aç**)*
3. **Android:** `VORION-2.2.0-Android.apk` *(Play Protect uyumlu, Astra AI Ders/Quiz/Kartlar, sade giriş + gizli "Şifremi unuttum", AndroidKeyStore AES-256-GCM, Widget, Quick Settings Tile, Wake-on-LAN)*
4. **iOS (iPhone / iPad):** Safari'de `https://fgud2383.github.io/Vorion/` (GitHub Pages `/docs`) veya bilgisayar tüneli üzerinden açıp **Paylaş (⬆) → Ana Ekrana Ekle** ile tam ekran PWA olarak kurun *(Dynamic Island/çentik uyumlu, çevrimdışı Service Worker `/sw.js`, iPhone derin bağlantıları)*.
5. **Doğrulama:** İndirdiğiniz dosyanın SHA-256 özetini `SHA256SUMS.txt` ile doğrulayabilirsiniz.
