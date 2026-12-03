> ⚠️ **DEMO / ÖNİZLEME SÜRÜMÜ:** V.O.R.I.O.N'un **tam sürümü henüz çıkmamıştır**. Şu ana kadar yayınlanan tüm sürümler aktif geliştirme aşamasındaki **Demo (Önizleme)** sürümleridir.

## V.O.R.I.O.N v3.8 "Helium" (Demo) — Sürüm Notları

### Önceki Sürümden (v3.7) Başlıca Farklılıklar
- **Telefondan "PC sunucusuna bağlanılamadı" Hatası Kökten Çözüldü:**
  - Android WebView içindeki `https://appassets` → `http://10.x / 192.168.x / 100.x` Mixed-Content & Private Network Access engeli, yalnızca yerel ağ / Tailscale / Cloudflare adreslerine izin veren **native Android HTTP köprüsü (`nativePcFetch`)** ile tamamen aşıldı.
  - PC tarafında Cloudflare Tüneli artık **`--protocol http2`** (TCP 443) ile çalışır — Türk mobil operatör 4.5G/hotspot ve kampüs ağlarında UDP/QUIC engeline takılmadan ~1–2 saniyede HTTPS bağlantısı kurar.
  - PC'de QR penceresi açıldığında HTTPS tüneli henüz hazır değilse, hazır olduğu anda QR kodu otomatik yenilenir.
  - Mobil bildirim balonları (`toast-bar`) okunaklı dikdörtgen karta güncellendi.
- **Güçlendirilmiş Telefon V.O.R.I.O.N Güvenliği:**
  - **Donanım Destekli Kasa (`AndroidKeyStore` AES-256-GCM):** PC oturum token'ı artık düz `localStorage` yerine donanım şifreli kasada (`saveAuthTokenVault`) saklanır.
  - **Parmak İzi / Yüz / Cihaz Kilidi (`KeyguardManager`):** 4 haneli PIN ekranında tek dokunuşla biyometrik kilit açma eklendi.
  - **Brute-Force PIN Koruması & Hareketsizlik Kilidi:** 5 hatalı PIN denemesinde artan kilitleme (`30 sn → 2 dk → 10 dk`) ve 2 dakika arka planda kalınca otomatik yeniden kilitleme eklendi.
  - **Ekran Görüntüsü Koruması (`FLAG_SECURE`):** Mobil güvenlik ayarlarından tek tıkla ekran görüntüsü ve kayıt engeli açılabilir.
  - **WebView Origin Kilidi & CSP:** Harici linkler yetkili WebView içinde değil sistem tarayıcısında açılır; sunucuya `Content-Security-Policy` başlığı eklendi.
- **3×–5× Daha Hızlı PC & Telefon Yanıt Motoru:**
  - **Zero-Thinking Hızlı Mod (`thinkingBudget: 0`):** Hem PC (`gemini_extended.py`) hem Android (`SecureVault.java`) hem PWA (`vorion_modules.js`) günlük sohbetlerde Gemini 2.5 Flash'ın gizli düşünme beklemesini sıfırlayıp yanıt süresini ~4 saniyeden **<1 saniyeye** düşürür; derin kod/matematik sorularında tam akıl yürütme korunur.
  - **PC Hızlı Ses Algılama (VAD):** Konuşma sonu beklemesi (`hangover` + sessizlik kuyruğu) ~1.9 sn'den **~0.75 sn'ye** indirildi; yazılı yanıt bekçisi `3.0 sn` oldu.
  - **Mobil Doğrudan Hızlı Sohbet Hattı:** Normal sohbet soruları polling beklemeden doğrudan `/api/ai_chat` ile tek istekte anında yanıtlanır.

---

### İndirme Paketleri *(Demo)*
- **Windows:** `VORION-3.8-Windows-Setup.exe`
- **Android:** `VORION-3.8-Android.apk`
- **macOS:** `VORION-3.8-macOS.dmg`
- **Doğrulama:** `SHA256SUMS.txt`
