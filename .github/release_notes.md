> ⚠️ **DEMO / ÖNİZLEME SÜRÜMÜ:** V.O.R.I.O.N'un **tam sürümü henüz çıkmamıştır**. Şu ana kadar yayınlanan tüm sürümler aktif geliştirme aşamasındaki **Demo (Önizleme)** sürümleridir.

## V.O.R.I.O.N v3.7 "Argon" (Demo) — Sürüm Notları

### Önceki Sürümden (v3.6) Başlıca Farklılıklar
- **Kendi Kendine Kapanma Sorunu Giderildi:**
  - `ESC` tuşunun uygulamayı zorla kapatma hatası kaldırıldı; sistem tepsisi ve `Alt+Space` global kısayolları thread-safe UI kuyruğuna alındı.
  - Mikrofon/hoparlör cihaz değişiminde veya beklenmedik oturum hatalarında `main.py` artık çökmeden kendini kurtarır ve hata günlüklerini `vorion_crash.log` dosyasına yazar.
- **QR Eşleştirme & Telefondan Her Yerden PC Kontrolü (İnternet + Tailscale + WOL):**
  - QR eşleştirme artık tek bir adres yerine **Cloudflare HTTPS Tüneli + Tailscale (`100.x.y.z`) + Wi-Fi LAN** aday adreslerinin tümünü taşır; telefon ilk erişilebilen adresten anında bağlanır (`PC sunucusuna bağlanılamadı` hatası giderildi).
  - PC açıldığında uzaktan erişim sunucusu otomatik başlar; internet olduğu sürece telefondan canlı ekran kontrolü, PC kapatma/uyutma ve Tailscale/LAN Wake-on-LAN ile açma kesintisiz çalışır.
  - Uygulama içine tek tık **⚡ Tailscale Bağla**, **🛡 Port 8765 Güvenlik Duvarı İzni** ve adım adım **Tailscale Kurulum Rehberi** eklendi.
- **Google Takvim Paralel Senkronizasyon & Üniversite Ders / Sınav Programı:**
  - Google OAuth2 artık hem **Google Drive** hem **Google Takvim** izinleriyle paralel çalışır.
  - Sesli veya görsel panelden üniversite/bölüm bilgisini, haftalık tekrarlayan derslerini + dersliklerini (ör. *"Her Pazartesi 10:00 M-204 Mukavemet"*) ve sınav haftalarını (Vize/Final) kaydedebilirsin; **Günlük Özet** her sabah bugünkü derslerini, saatlerini, sınıfını ve sınav geri sayımını otomatik söyler.
- **Hava Durumu (81 İl + Serbest Şehir Seçici) & Sade Görünüm:**
  - Hava durumu kartındaki gereksiz sağ şehir kutusu ve *"Konum"* yazısı kaldırıldı — şehir yalnızca sol tarafta görünür; tıklandığında **81 ilin tamamı + dünyadaki her şehir** aranıp seçilebilir.
- **Modern Vori Maskotu (%25 Daha Kompakt):**
  - Maskotun karakteristik yüzü birebir korundu; katmanlı modern robotik gövde, 2 segmentli eklemli kollar, dönen reaktör çekirdeği, hover itici alevi ve akıcı yaylı animasyonlarla hem PC hem mobilde **%25 küçültüldü**.
- **Türkçe Ses Profili İsimleri & Tüm API Alma Rehberleri:**
  - Ses profilleri Türkçe isimlere güncellendi: **Kerem, Emre, Selin, Defne, Demir, Ece, Kaan, Deniz**.
  - Gelişmiş Ayarlar'a Görüntü, Video (Veo/Runway/Luma), Müzik (Suno/Udio), Google Drive+Takvim OAuth ve Yerel Ollama için adım adım **Nasıl & Nereden Alınır?** rehberi eklendi.

---

### İndirme Paketleri *(Demo)*
- **Windows:** `VORION-3.7-Windows-Setup.exe`
- **Android:** `VORION-3.7-Android.apk`
- **macOS:** `VORION-3.7-macOS.dmg`
- **Doğrulama:** `SHA256SUMS.txt`
