## V.O.R.I.O.N v2.1.0 — Zero-Trust Güvenlik, Hibrit AI Router & Hızlı Komut Paleti

**Vorion Robotics** tarafından geliştirilen V.O.R.I.O.N v2.1.0; CI/CD bütünlük güvenliği (`SHA256SUMS.txt` + kalıcı Android Release Keystore), yerel LLM desteği (**Ollama / LM Studio**), **`Alt+Space` Hızlı Komut Paleti**, **Screen Vision gizlilik kara listesi**, **eklenti izin manifestosu + Watchdog Güvenli Mod** ve **iOS PWA Service Worker** yükseltmelerini getirir.

### Öne Çıkan v2.1.0 Yenilikleri
- **Release Bütünlüğü & Kalıcı Android İmzalama:** Otomatik `SHA256SUMS.txt` üretimi, Auto-Updater tarafında kurulum öncesi SHA-256 / Ed25519 bütünlük doğrulaması ve GitHub Secrets destekli kalıcı `release.keystore` imzalaması.
- **Acil Cihaz İptali & Anahtar Döndürme:** Tek tıkla yeni 256-bit `DEVICE_SHARED_SECRET` üretip tüm eski cihaz oturumlarını anında kesme.
- **Screen Vision (`F7`) Gizlilik Koruması:** Şifre yöneticileri (Bitwarden/KeePass/1Password), banka sekmeleri ve `.env`/`secret` pencereleri açıkken ekran yakalamayı otomatik engeller; çoklu monitörde aktif pencere monitörünü yakalar.
- **Eklenti İzin Manifestosu & Watchdog Güvenli Mod:** `manifest.json` tabanlı izin denetimi ve ardışık 2 çökmede otomatik eklentisiz Güvenli Mod.
- **QR Eşleştirme, Çift Uyanma Önleyici & Android Doze Koruması:** 5 dk geçerli AES-256-GCM tek kullanımlık QR eşleştirme, PC aktifken Android uyandırma bastırma ve hafif `VorionForegroundService`.
- **Sistem Sağlığı & Şifreli Yedekleme:** Tek bakışta sistem sağlığı raporu + PBKDF2-SHA256 + AES-256-GCM `.vorionbackup` Dışa/İçe Aktar.
- **Hibrit AI Router (Ollama / LM Studio) & `Alt+Space` Komut Paleti:** Gizli Mini RAG sorguları yerel LLM'de kalır; bulut kotası/internet sorununda otomatik yerel modele geçer.
- **Rolling Memory Sıkıştırma, Token/Maliyet Sayacı & iOS PWA Service Worker (`/sw.js`).**

### İndirme ve Kurulum
> **Detaylı Kurulum Rehberi (Firebase, Gmail OTP, Release Keystore, Ollama):** [docs/SETUP_GUIDE_v2.1.md](https://github.com/fgud2383/Vorion/blob/main/docs/SETUP_GUIDE_v2.1.md)

1. **Windows:** `VORION-2.1.0-Windows-Setup.exe` *(SmartScreen uyarısı çıkarsa **Ek bilgi → Yine de çalıştır**)*
2. **macOS:** `VORION-2.1.0-macOS.dmg` *(`VORION.app` → Applications; ilk açılışta **sağ tık → Aç**)*
3. **Android:** `VORION-2.1.0-Android.apk` *(Play Protect uyumlu, sade giriş + gizli "Şifremi unuttum", AndroidKeyStore AES-256-GCM, Widget, Quick Settings Tile, Wake-on-LAN)*
4. **iOS (iPhone / iPad):** Safari'de `https://fgud2383.github.io/Vorion/` (GitHub Pages `/docs`) veya bilgisayar tüneli üzerinden açıp **Paylaş (⬆) → Ana Ekrana Ekle** ile tam ekran PWA olarak kurun *(Dynamic Island/çentik uyumlu, çevrimdışı Service Worker `/sw.js`, iPhone derin bağlantıları)*.
5. **Doğrulama:** İndirdiğiniz dosyanın SHA-256 özetini `SHA256SUMS.txt` ile doğrulayabilirsiniz.
