# Değişiklik Günlüğü (Changelog)

> ⚠️ **Not:** V.O.R.I.O.N'un tam sürümü henüz yayınlanmamıştır. Aşağıda listelenen tüm sürümler geliştirme aşamasındaki **Demo / Önizleme** sürümleridir.

## [v4.4 "Rhodium" (Demo)] — 2026-12-06 (Tam Pencere Açılış Giriş Ekranı, Gerçekçi 3B Kitap Okuyan Vori, WhatsApp Kayıtlı Kişi & Grup Algılama, Pomodoro Odak Kalkanı, Mobil PC Kapatma + QR Otomatik Doldurma + Modern Üretim Stüdyosu & YouTube İndirme Düzeltmesi)
- **Tam Pencere Açılış Giriş Ekranı & Sekme Düzeni (`ui.py`, `mobile_ui/index.html`):** Açılışta sohbet ekranını tamamen gizleyen, telefon uygulamasıyla birebir uyumlu tam pencere **🔐 Giriş Yap (sol) / ✨ Hesap Oluştur (sağ)** ekranı eklendi; bilgiler doğrulandığında sohbet ekranı açılır.
- **Gerçekçi 3B Kitap Okuyan Vori & Odak Kilidi (`mascot_overlay.py`, `main.py`):** Vori'nin kitap okuma animasyonunun arka plan durum geçişleriyle kendi kendine kapanmasını önleyen `set_focus_lock` eklendi; 3B deri cilt, sayfa destesi kalınlığı, kırmızı kurdele ayraç, satır satır göz takibi vurgusu ve kavisli sayfa çevirme animasyonu tasarlandı.
- **WhatsApp Kişi & Grup Algılama (`actions/whatsapp.py`, `tool_defs.py`):** Senkronize telefon rehberindeki `phone`/`value` okuma hatası ve tek harfli yanlış eşleşme düzeltildi; Türkçe yönelme ekleri (`Agalara` → `Agalar`) ve etiketler (`(G)AGALAR`) çözümlenir; numarası olmayan WhatsApp grupları ve kişiler doğrudan WhatsApp Desktop arama çubuğunda kayıtlı adıyla bulunup açılır.
- **Pomodoro Odak Kalkanı (`services/focus_guard.py`, `ui.py`, `main.py`):** Seçilen dakika boyunca Spotify, YouTube/tarayıcı videoları ve medya oynatıcılar `APPCOMMAND_MEDIA_PAUSE` + ses tepe ölçümüyle duraklatılır (duran müziği başlatmaz), bilgisayar sesleri ve Windows/V.O.R.I.O.N bildirimleri süre bitene kadar sessize alınır ve süre sonunda otomatik geri yüklenir.
- **Mobil PC Kapatma, QR Otomatik Doldurma & Modern Üretim Stüdyosu (`mobile_ui/index.html`, `mobile_ui/vorion_modules.js`, `remote_server.py`):** `window.pcIsOnline`/`window.token` senkronizasyonu ve `pcApiFetch` köprüsüyle telefondan PC kapatmadaki `"PC bağlı değil"` hatası çözüldü; QR kod okutulduğunda **Ayarlar & Tailscale WOL** içindeki tüm ağ, MAC, Broadcast IP, WOL Relay ve API alanları otomatik dolar; tüm gri `window.prompt()` pencereleri kaldırılarak modern **V.O.R.I.O.N Üretim Stüdyosu** eklendi.
- **YouTube İndirme & Gelişmiş API Rehber Linkleri (`services/youtube_downloader.py`, `ui.py`, `VORION.spec`):** Hem Komuta hem Ana Ekran modunda canlı ilerlemeli ve klasör açma butonlu YouTube indirme kartı, `&list=...` temizleme, iOS/Android çoklu istemci yedeği, `download_youtube_video` sesli aracı ve PyInstaller `collect_submodules("yt_dlp")` eklendi; PC **Gelişmiş Ayarlar** penceresindeki her API alanına adım adım açıklama ve tek tıkla açılan doğrudan linkler eklendi; canlı konuşma BPE kelime arası boşluk kaybı düzeltildi.

## [v4.3 "Platinum" (Demo)] — 2026-12-05 (Vori Maskot Düzeltmesi, Unicode Matematik Formül Motoru, Modern Görsel Tema Seçici, Ders & Notlar Sohbet Bazlı Dosya İzolasyonu, Yenilenmiş Mobil Erişim & Klasik v4.1 Ana Ekran)
- **Vori Maskot Aç/Kapat Düzeltmesi (`mascot_overlay.py`):** `set_visible()` içindeki `_alive` → `_closed` ve `_hide_bubble()` → `_clear_bubble()` hataları giderildi; başlangıç görünürlüğü `mascot_enabled` ayarından okunur, gizliyken animasyon ve baloncuk çağrıları atlanır.
- **Unicode Matematik & Fizik Formül Dönüştürücü (`services/math_formatter.py`, `ui.py`):** `$$...$$`, `$...$`, `\frac`, `\text`, `\left/\right`, `\pm`, `\times`, `\le`, `\ge`, `\rightarrow`, `\sqrt`, Yunan harfleri, üs (`^n`, `^2` → `ⁿ`, `²`) ve alt indisler hem **Ders & Notlar** hem de **Ana Ekran** sohbetinde otomatik olarak okunaklı Unicode formüllere çevrilir.
- **Modern Görsel Tema Seçici (`ui.py`):** Klasik `tk.Menu` kaldırılarak `🎨` butonunun altında açılan, renk önizleme kartlı ve ekran sınırına uyumlu modern tema seçici penceresi eklendi.
- **Klasik v4.1 Ana Ekran + Tam Ekran Çökme Düzeltmesi (`ui.py`):** `v4.2`'deki sol kenar çubuğu ve kesilen üst sağ şerit kaldırılarak `v4.1`'in sade ortalanmış Ana Ekran + üst bar düzeni geri getirildi (resim/PDF ekleme, `Ctrl+V` yapıştırma, mesaj düzenleme ve yanıt butonları korunarak); `_switch_nav` güçlendirilerek tam ekranda **Ana Ekran** geçiş çökmesi giderildi.
- **Sohbet Bazlı Dosya İzolasyonu (`actions/study_assistant.py`, `ui.py`):** Ders & Notlar'da her sohbet kendi `file_ids` listesini tutar; bir sohbete yüklenen PDF/resim diğer sohbetlere taşınmaz.
- **Modern Sekmeli Mobil Erişim & Otomatik Açılış Hesap Ekranı (`ui.py`):** Çift QR butonları ve "Sol kutu / Sağ kutu" karmaşası kaldırılarak sekmeli (`Hesap` | `Şifre Değiştir` | `Şifremi Unuttum`) sade arayüz tasarlandı; açılışta otomatik **Hesap & Giriş** akışı yeniden etkinleştirildi.

## [v4.2 "Titanium" (Demo)] — 2026-12-04 (Siyah Pencere & Açılış Kilidi Düzeltmesi, Sıfır Sürtünmeli Tek Adım API Kurulumu, Kusursuz PC+Android Otomatik Güncelleyici, Asenkron Sıfır-Donma Mobil Köprüsü & Sade Gemini Arayüzü)
- **Açılış Siyah Pencere Çökmesi & Zorunlu Hesap Duvarı Düzeltmesi (`ui.py`):** `v4.1` sürümünde açılışta `resource_path` eksikliği nedeniyle siyah kilitli kalan `Hesap & Giriş` penceresi giderildi; zorunlu hesap duvarı kaldırılarak yalnızca tek adımda **Gemini API Anahtarı** ile anında başlangıç sağlandı.
- **Kusursuz Otomatik Güncelleyici — PC & Android (`core/auto_updater.py`, `services/update_checker.py`, `MainActivity.java`, `vorion_modules.js`, `file_paths.xml`):** GitHub API 60/saat hız sınırına (`HTTP 403`) takılmayan `releases.atom` XML yedeği, kurulum dosyası hazır olmadan erken bildirim vermeyi önleyen varlık doğrulaması, Windows'ta `VORION.exe` kapandıktan sonra devreye giren ayrık (detached) PowerShell kurulum köprüsü ve Android/Xiaomi HyperOS'ta izin sonrası otomatik devam eden `FileProvider` APK kurulumu eklendi.
- **Mobil Donma & Kasma Çözümü (`MainActivity.java`, `mobile_ui/index.html`, `mobile_ui/vorion_modules.js`):** WebView arayüzünü kilitleyen tüm senkron `@JavascriptInterface` ağ çağrıları (`nativePcFetchAsync`, `callStandaloneAIAsync`, `callStandaloneVisionAsync`, `getAllContactsAsync`) 4 iş parçacıklı arka plan `ExecutorService` havuzuna taşındı; boşta çalışan 8 SVG alt-düğüm animasyonu ve `backdrop-filter` yükü kaldırıldı; uyarlanabilir (adaptive backoff) PC yoklama zamanlayıcısı eklendi.
- **Sadeleştirilmiş Gemini Tarzı Masaüstü Sohbet Deneyimi (`ui.py`, `main.py`, `services/chat_sessions.py`, `services/gemini_extended.py`):** Sol geçmiş kenar çubuğu, sadeleştirilmiş üst bar ve sağ üst `⋮` menüsü, sohbete resim/PDF ekleme ve analiz, `Ctrl+V` metin/ekran görüntüsü yapıştırma, mesaj düzenleme (`✏️`), `👍 👎 ↻ 📋 🔊 •••` yanıt aksiyonları, Dinamik V.O.R.I.O.N Yörünge Çekirdeği ve `ic_stat_vorion` vektör Android bildirim ikonu eklendi.

## [v4.1 "Carbon" (Demo)] — 2026-12-04 (Hesap Oluşturma & Giriş Ekranı, Konuşurken Eşzamanlı Yazma, Sol Üst Sürüm Rozeti, Vori Maskotu Aç/Kapat, Üst Bar Kuyruk Düzeltmesi & Kapsamlı E-posta Kurulum Rehberi)
- **Açılış Hesap Oluşturma & Giriş Yapma Ekranı (`ui.py`, `mobile_ui/index.html`):** İlk açılışta modern karanlık/altın **✨ Hesap Oluştur** ve **🔐 Giriş Yap** ekranı açılır (PBKDF2-SHA256 güvenli şifre özeti, "Beni Hatırla" otomatik giriş ve telefon erişim hesabıyla otomatik senkronizasyon).
- **Konuşurken Eşzamanlı Canlı Yazma (`main.py`, `ui.py`):** V.O.R.I.O.N sesli cevap verirken artık konuşmanın bitmesini beklemez; `write_ai_stream_chunk` / `finish_ai_stream_turn` ile sözcükler konuşmayla aynı anda ekrana akar.
- **Sol Üst Sürüm Rozeti & "Kuyruk" Kesilme Düzeltmesi (`ui.py`, `mobile_ui/index.html`):** Hem PC hem mobil arayüzün sol üstünde `v4.1` sürüm rozeti gösterilir; üst menü çakışması giderilerek `⏳ Kuyruk` butonunun `rruk` şeklinde kesilmesi tamamen düzeltildi.
- **Vori Maskotu Aç/Kapat Ayarı (`mascot_overlay.py`, `ui.py`, `mobile_ui/index.html`):** Kullanıcılar artık Ayarlar'dan **🤖 Vori Maskotu: AÇIK / KAPALI** seçeneğiyle maskotu tamamen açıp kapatabilir.
- **Gelişmiş E-posta Entegrasyonu, Canlı Test & Adım Adım Rehber (`services/mail_service.py`, `tool_defs.py`, `main.py`, `ui.py`):** Ayarlar'a özel **📧 E-posta Kurulum & Test** penceresi, tek tıkla Gmail Uygulama Şifresi sayfası, canlı bağlantı testi, adım adım Türkçe kurulum rehberi ve sesli `check_emails` aracı eklendi.

## [v4.0 "Boron" (Demo)] — 2026-12-04 (Güncelleme Sonrası Açık Kalma, Android APK Güncelleyici Düzeltmesi, Gerçek CPU Ölçümü, QR Otomatik Kapanma, E-posta Günlük Özet Entegrasyonu & Kamera / Günlük Özet UI Düzeltmeleri)
- **Güncelleme Sonrası Açık Kalma (`installer/vorion_installer.iss`):** Sessiz güncelleme sonrası V.O.R.I.O.N'un kapanıp tekrar açılmamasına yol açan `skipifsilent` bayrağı kaldırıldı (`nowait postinstall runasoriginaluser`); güncelleme biter bitmez yeni sürüm otomatik açılır.
- **Android APK Güncelleyici Düzeltmesi (`MainActivity.java`, `mobile_ui/index.html`):** JS tarafındaki JSON yanıt hatası giderildi; Android 8+ bilinmeyen kaynak kurulum izni kontrolü (`canRequestPackageInstalls`) ve 6 katmana kadar HTTPS yönlendirme takibi eklendi.
- **QR Eşleştirme Bildirimi & Otomatik Kapanma (`remote_server.py`, `main.py`, `ui.py`):** Telefon QR kodunu okutup bağlandığında PC'de **"✅ Telefon bağlandı!"** bildirimi gösterilir ve QR penceresi 1.3 saniye içinde kendiliğinden kapanır.
- **Doğru CPU Kullanımı (`ui.py`):** Arka plan telemetri iş parçacığında `psutil.cpu_percent(interval=0.35)` kullanılarak `%0` gösteren CPU ölçüm hatası giderildi.
- **E-posta Entegrasyonu & Günlük Özet Dinleme (`services/mail_service.py`, `services/drive_service.py`, `services/morning_brief.py`):** Gmail OAuth2 (`gmail.readonly`) ve genel IMAP (Gmail/Outlook/Yahoo/kurumsal) desteği eklendi; okunmamış gelen e-postalar Günlük Özet kartında gösterilir ve **🎧 Dinle** denildiğinde sesli okunur.
- **Canlı Kamera Spam & Çeviri Düzeltmesi (`mobile_ui/index.html`, `vorion_modules.js`, `SecureVault.java`, `services/live_vision.py`):** Otomatik 5 saniyelik tarama varsayılan olarak kapatıldı; karanlık kare koruması eklendi; kamera artık yabancı yazı olmayan görüntülerde gereksiz yere *"çevrilecek yazı bulunmuyor"* demez.
- **Günlük Özet Tam Görünüm & "Dinle" Etiketi (`mobile_ui/index.html`, `ui.py`):** Telefonda flex sıkışması nedeniyle yarım görünen Günlük Özet kartı tam görünür hale getirildi (`flex-shrink: 0; overflow: visible`); **"30sn Dinle"** etiketi hem PC hem telefonda **"🎧 Dinle"** yapıldı.

## [v3.9 "Beryllium" (Demo)] — 2026-12-04 (Hızlı & Doğru Türkçe Ses Motoru, Spotify/Steam Başlatma Düzeltmesi, Odak Modunda Kitap Okuyan Vori, Özel PC Kapatma Süresi & Temalı v3.9 Android Bildirimleri)
- **Sesli Yanıt Hızı & Doğru Türkçe Algılama (`main.py`):** Mikrofon VAD eşiği optimize edildi (`min_rms=185`, `onset_frames=2`, `hangover_sec=0.35`), Gemini Live sunucu VAD (`silence_duration_ms=420`) ve `ThinkingConfig(thinking_budget=0)` eklendi; `<noise>` ve Farsça/Rusça/Çince arka plan gürültü halüsinasyonları filtrelenerek *"Steam'i aç"* gibi komutların doğru ve gecikmesiz çalışması sağlandı.
- **Spotify & Steam Başlatma Düzeltmesi (`actions/open_app.py`):** Windows Microsoft Store / `%APPDATA%\Spotify\Spotify.exe` / UWP `shell:AppsFolder` ve `spotify:` protokolü desteği eklendi; Türkçe telaffuz varyasyonları (`spotifay`, `stim`, `istim`) doğrudan eşleştirildi.
- **Animasyonlu Mobil Vori & Odaklanmada Kitap Okuyan Vori (PC + Mobil):** Mobil Vori maskotuna göz kırpma, dönen reaktör halkası, kafa hareketi ve konuşma jestleri eklendi; **Odaklanma Modu** açıldığında Vori hem masaüstünde hem telefonda elinde kitap açıp sayfa çevirerek okur (Ayarlar'dan istenirse açılıp kapatılabilir).
- **PC Kapatma İyileştirmeleri (`remote_server.py`, `mobile_ui/index.html`):** Android'de bozuk kutu olarak görünen `⏻` simgesi net SVG güç ikonuyla değiştirildi; kullanıcı artık istediği dakikayı (1–1440 dk) elle yazabilir; PC anında kapatılırken telefon bağlantısı temiz biçimde kesilip `Bağımsız Mod`a geçer.
- **Android v3.9 Temalı Bildirimler & V.O.R.I.O.N Logosu (`VorionForegroundService.java`, `MainActivity.java`):** Kalıcı arka plan bildirimi `V.O.R.I.O.N v3.9 Aktif` olarak güncellendi; tüm Android bildirimlerine büyük V.O.R.I.O.N logosu (`setLargeIcon`) ve kullanıcının seçtiği aktif tema vurgu rengi (`setColor`) eklendi.

## [v3.8 "Helium" (Demo)] — 2026-12-03 (Hotspot/LAN/4.5G Bağlantı Düzeltmesi, Güçlendirilmiş Android Güvenliği & 3×–5× Hızlı Yanıt Motoru)
- **Telefon ↔ PC Bağlantı Düzeltmesi:** Android `MainActivity.java` içine Mixed-Content/PNA engelini aşan sıkı allowlist'li `nativePcFetch` eklendi; `remote_server.py` Cloudflare tüneli `--protocol http2` moduna alındı; QR penceresi HTTPS tünel hazır olunca otomatik yenilenir.
- **Güçlendirilmiş Mobil Güvenlik:** PC oturum token'ı `AndroidKeyStore` (AES-256-GCM) kasasına taşındı; Parmak İzi / Yüz / Cihaz Kilidi (`authenticateDevice`), `FLAG_SECURE` ekran görüntüsü koruması, 5 deneme brute-force PIN kilidi (`30s→2m→10m`), 2 dk hareketsizlikte yeniden kilitleme, WebView harici origin kilidi ve sunucu CSP eklendi.
- **3×–5× Daha Hızlı Cevap Verme:** PC (`gemini_extended.py`), Android (`SecureVault.java`) ve Mobil (`vorion_modules.js`) günlük sohbetlerde `thinkingBudget: 0` + client önbelleği kullanır; PC VAD bitiş gecikmesi ~1.1 sn azaltıldı (`hangover_sec=0.38`, 6 tail chunk); mobil sohbet doğrudan `/api/ai_chat` hızlı hattını kullanır.

## [v3.7 "Argon" (Demo)] — 2026-12-03 (Kapanma Düzeltmesi, Çoklu-Adres QR & Tailscale, Google Takvim + Üniversite Ders Programı, Modern %25 Küçük Maskot, 81 İl Hava Durumu & Türkçe Ses Profilleri)
- **Kendi Kendine Kapanma Düzeltmeleri:** `ESC` tuşunun uygulamayı kapatması kaldırıldı; thread-safe UI kuyruğu (`_safe_ui`), global çökme yakalayıcı (`vorion_crash.log`), dayanıklı PyAudio ve canlı oturum yeniden başlatma eklendi.
- **QR & Telefon Bağlantı Düzeltmeleri:** QR kod ve `ntfy` keşfi artık Cloudflare HTTPS Tüneli + Tailscale + Wi-Fi LAN adaylarının tamamını içerir; telefon erişilebilen ilk yoldan bağlanır ve ağ değişiminde otomatik geçiş yapar. Uzaktan erişim PC açılışında otomatik başlar; tek tık `⚡ Tailscale Bağla`, `🛡 Port 8765 İzni` ve Tailscale kurulum rehberi eklendi.
- **Google Takvim Paralel Senkronizasyon & Üniversite Asistanı (`services/calendar_service.py`):** Google Drive + Calendar OAuth2 paralel çalışır; üniversite/bölüm profili, haftalık tekrarlayan dersler + derslik/sınıf bilgisi ve sınav haftaları Günlük Özete entegre edildi.
- **Hava Durumu (81 İl + Serbest Şehir) & Sadeleştirme:** Sağdaki mükerrer şehir kutusu ve "Konum" yazısı kaldırıldı; şehir sadece sol tarafta görünür ve tıklanınca 81 il + herhangi bir şehir seçilebilir.
- **Modern Vori Maskotu (%25 Daha Küçük):** Orijinal yüz korundu; katmanlı zırhlı gövde, 2 segmentli yaylı eklemli kollar, dönen reaktör ve hover iticileriyle PC (`165x225`) ve Mobil (`81x96`) maskot güncellendi.
- **Türkçe Ses Profilleri & API Rehberi:** Ses profilleri *Kerem, Emre, Selin, Defne, Demir, Ece, Kaan, Deniz* olarak güncellendi; Gelişmiş Ayarlar'a tüm harici API'ler + Google OAuth + Ollama için adım adım rehber eklendi.

## [v3.6 "Xenon" (Demo)] — 2026-12-03 (Kesintisiz Soru-Cevap Motoru, GitHub Otomatik Güncelleme Bildirimi & Güncelleme Sonrası Farklılık Özeti)
- **Kesintisiz Soru-Cevap & Sesli Yanıt Motoru (PC + Mobil):**
  - `main.py` içinde ses bitiminde trailing sessizlik + `audio_stream_end=True` gönderimi eklendi; *"Günaydın"* ve tüm sesli soruların Gemini Live tarafından anında algılanması sağlandı.
  - Yazılı sorularda `role: "user"` düzeltmesi, kopuk oturum sıfırlaması ve **5.5 saniyelik REST + TTS yedek bekçisi** eklendi.
  - Mobil arayüzde PC'ye gönderilen sorular için **6 saniyelik otomatik `/api/ai_chat` / Bağımsız AI yedek hattı** eklendi; Android `SecureVault.java` ve `vorion_modules.js` tarafında HTTP 400 Search Grounding otomatik kurtarması eklendi.
- **GitHub Yeni Sürüm Bildirimi & Otomatik Güncelleme:**
  - Demo (pre-release) sürümleri algılayan `/releases?per_page=10` denetimi PC ve Mobilde 30 dakikada bir çalışır.
  - Yeni sürüm geldiğinde kullanıcıya bildirim gönderip *"Yeni sürümü güncelleyelim mi?"* diye sorar; **Evet** denildiğinde Windows/macOS kurucusunu veya Android APK'yı (`FileProvider` + paket yükleyici) otomatik indirip kurar.
- **Güncelleme Sonrası "Önceki Sürümden Farklılıklar" Özeti:**
  - Güncelleme sonrası yeni sürüm ilk kez açıldığında hem masaüstünde hem telefonda önceki sürümden farklılıklar madde madde gösterilir ve V.O.R.I.O.N tarafından sesli anlatılır.

## [v3.5 "Krypton" (Demo)] — 2026-12-03 (Canlı Görüntülü Sohbet, Vorion Maskot Mobil, Tailscale + WOL, Akıllı Rutinler & Kritik Ses/Yanıt Düzeltmeleri)
- **Kritik Yanıt & Ses Düzeltmeleri:** `main.py` içindeki `_re` `UnboundLocalError` çökmesi giderildi, canlı oturum yokken Gemini REST yedeği eklendi, VAD eşiği iyileştirildi; Android 11+ `<queries>` (TTS & Speech Recognition), TTS fallback ve `vorion_modules.js` (`isPcOnline`, `getApiUrl`, `getAuthToken`) / `index.html` (`addChat`, `carModeListen`) hataları düzeltildi.
- **Canlı Kamera & Görüntülü Sohbet:** Mobil kamera bölümü canlı ön/arka kamera akışına, çok turlu sesli/yazılı görüntülü sohbete ve otomatik nesne tanıma + yabancı yazı çevirisine yükseltildi.
- **Sade Mobil Arayüz & Vorion Maskot:** `Mühendislik`, `İş & Strateji` vb. mod kalabalığı telefondan kaldırıldı; mikrofon yerine durum tepkili canlı **V.O.R.I.O.N maskotu** yerleştirildi.
- **Akıllı Rutinler:** "Konum & Saat Otomasyonu" adı **Akıllı Rutinler** oldu; Android konum izinleri, WebView geolocation, Haversine eve varış WOL ve günlük hatırlatma motoru düzeltildi.
- **Tailscale & Her Zaman WOL:** PC (`remote_server.py`, `ui.py`) ve Android (`SecureVault.java`, `MainActivity.java`, `index.html`) tarafında Tailscale IP (`100.x.y.z`) algılama, Tailscale HTTP izni, Subnet Router broadcast ve `/api/wol_relay` eklendi.
- **İlk Açılış Gemini API Anahtarı Rehberi:** Hem mobil hem masaüstü ilk açılışta ücretsiz Google Gemini API anahtarı alma adımları eklendi.
- **README Platform Karşılaştırması & Demo Bildirimi:** Telefon ve Bilgisayar özellik tablosu ile tam sürümün henüz çıkmadığına dair Demo uyarıları eklendi.

## [v3.0] — 2026-12-02 (Büyük Sürüm: Sistem Tepsisi, Gerçek VAD, OCR, OAuth2, SM-2, Alt+Space & Ollama)
- **Sistem Tepsisi & Arka Planda Çalışma (`pystray`):** Pencere gizlenince veya kapatılınca görev çubuğundaki tepsi simgesinde arka planda çalışmaya devam eder.
- **`yt-dlp` Otomatik Güncelleyici:** Algoritma/HTTP 403 hatasında otomatik güncelleme + tek tıkla `↻ yt-dlp Güncelle`.
- **Taranmış PDF'ler İçin OCR Desteği (`pypdfium2`):** Metin katmansız PDF'ler sayfa görüntülerine çevrilip yerel OCR veya Gemini Vision ile okunur.
- **Gerçek VAD (`core/vad_engine.py`):** 300–3400 Hz insan konuşma spektrumu + ZCR + uyarlamalı gürültü tabanı filtresi (klavye, fan ve kapı seslerini eler).
- **4 Haneli PIN Brute-Force Kilidi & Windows Hello (`core/pin_security.py`):** 5 yanlış denemeden sonra artan kilit (`30 sn → 2 dk → 10 dk`) ve Windows Hello doğrulaması.
- **Google Drive Tek Tıkla OAuth2 + PKCE (`services/drive_service.py`):** Tarayıcıda Google ile Bağlan akışı ve `refresh_token` ile otomatik yenileme.
- **60 Saniyelik Tek Kullanımlık QR Eşleştirme:** Süre 60 saniyeye indirildi; süre dolunca otomatik geçersiz olur.
- **Ders & Toplantı Kaydedici (`services/meeting_recorder.py`):** Canlı ses kaydı → Konuşmacı Bazlı Özet, Yapılacaklar Listesi ve Sınavda Çıkabilecek Noktalar.
- **Aralıklı Tekrar (SM-2 · `services/spaced_repetition.py`):** Bilgi kartlarında Zor/Orta/Kolay puanlama ve Proaktif Günlük Özet entegrasyonu.
- **İptal Edilebilir İşlem Kuyruğu Paneli:** Sağ üstte canlı `%` ilerleme ve `İptal` butonlu görev kuyruğu.
- **Global Hızlı Komut Paleti (`Alt + Space`):** Hangi uygulamada olunursa olunsun ekran ortasında açılan tek satırlık hızlı komut çubuğu.
- **Çevrimdışı Yerel LLM (Ollama · `services/ollama_client.py`):** İnternet kesildiğinde sohbet ve yerel belge (Mini RAG) sorularını Ollama üzerinden yanıtlar.
- **Sürüm Numaralandırma Politikası:** Geçmiş sürümler `v2.1`'den başlayarak ondalık (`v2.1`–`v2.9`) düzenlendi; büyük güncellemelerde tam sayı (`v3.0`) artar.

## [v2.5.1] — 2026-11-30 (Ses Tekilleştirme, YouTube İndirici & 11 Kararlılık Güncellemesi)
- **Tekilleştirilmiş V.O.R.I.O.N Sesi & Türkçe Günlük Özet:** Günlük Özet ve sohbet *"Dinle"* butonları V.O.R.I.O.N'un kendi orijinal Gemini Live sesini kullanır; çevrimdışında Türkçe SAPI sesine düşer.
- **Akıllı Gürültü Filtresi (STT):** RMS eşiği ile sessiz ortamlarda tekrar eden *"Ses çözümleme hatası"* giderildi.
- **Sohbet İçi Araç Akışı:** Tüm beyaz Tkinter `simpledialog` pencereleri kaldırıldı; `+` araçları sohbet üzerinden yazılı ve sesli çalışır.
- **YouTube İndirici (`yt-dlp`):** MP4 (1080p/720p/480p/En İyi) ve MP3 (320/192/128 kbps) sohbet içi indirme kartı eklendi.
- **Görüntü Üretimi & Sohbet İçi Önizleme:** Güncel Imagen/Gemini görsel modelleri + ücretsiz yedek motor + sohbet içi önizleme ve kaydetme kartı.
- **Hızlı PDF Analizi (`pypdf`):** Ders & Özet bölümünde PDF metin çıkarımı ve yükleniyor göstergesi.
- **Tam Esnek Pomodoro:** Masaüstü, mobil ve doğal dil komutlarında özel dakika desteği.
- **Kararlı Canlı Ekran Rehberi:** Hızlı kare sıkıştırma (`800px`, `q=58`) ve çakışma kilidi.
- **Türkçe Uygulama Başlatıcı:** *"Steam'i aç"*, *"Steami aç"* gibi ekli komutlar Registry ve standart yollarla doğrudan başlatılır.
- **Serbest 2 Sütunlu Sürükle-Bırak Komuta Paneli:** 7 HUD kartı sola, sağa, yukarı veya aşağı serbestçe taşınabilir ve sıfırlanabilir.
- **Marka & Dokümantasyon Temizliği:** Tüm harici marka ifadeleri temizlenip yalnızca **V.O.R.I.O.N** kimliği korundu; `README.md` ve sürüm notları sadeleştirildi.

## [v2.5.0] — 2026-11-30 (Claude/Gemini Sade Tasarım, Masaüstü & Mobil Büyük Yükseltme)
### Tasarım Dili & Ortak Özellikler (Masaüstü + Mobil)
- **Claude & Gemini İlhamlı Sade ve Ferah Tasarım:** Hem Windows Masaüstü (`ui.py`) hem Android/iOS Mobil (`mobile_ui/index.html`) ilk açılışta ortalanmış ferah sohbet akışı, geniş boşluklar ve pill-shaped `+` menülü giriş çubuğuyla **Sade Görünüm (Zen)** olarak açılır.
- **Derin Araştırma (Deep Research) & Arka Plan Görev Kuyruğu (`services/deep_research.py`, `services/task_queue.py`):** Çoklu web kaynağı ve belgelerle tablolu, kaynakçalı kapsamlı rapor üretimi; asenkron görev kuyruğu, üst bar ilerleme göstergesi (`⏳`) ve tamamlanınca toast + sistem bildirimi.
- **Sessiz Otomatik Güncelleme Kontrolcüsü (`services/update_checker.py`):** GitHub Releases API üzerinden yeni sürüm kontrolü ve ince üst bildirim şeridi.
- **Akıllı Altyapı (`services/model_router.py`, `services/live_vision.py`, `services/self_verify.py`):** Hızlı (`gemini-2.5-flash`) ↔ akıl yürütme (`gemini-2.5-pro`) dinamik model yönlendirmesi, Canlı Kamera/Ekran Rehberi ve sandboxed Python/JS/matematik Otonom Doğrulama.
- **Proaktif Günlük Özet (`services/morning_brief.py`):** Günün ilk açılışında sınav geri sayımları, görevler ve önemli notlar için ~30 sn sesli/yazılı özet kartı.
- **4 Canlı Tema (Masaüstü + Mobil), `+` Popover, URL Önizleme Kartları, Uzmanlık Çubuğu, Yeniden Yazıcı, Sesli Özet (1x–2x), Kişisel Hafıza, Geçici Sohbet & 4 Haneli PIN Kilidi.**

### Sadece Mobil (Android & iOS PWA)
- **QR Kod ile Tek Tıkla Eşleştirme (`BarcodeDetector` + WebView `CAMERA` izni):** Masaüstündeki QR kodu okutarak sunucu adresi, MAC ve API senkronizasyonu.
- **PC Sağlığı (CPU/RAM/Disk/Pil) mobilden tamamen kaldırıldı** (yalnızca masaüstü Komuta Merkezi'nde).
- **Zamanlanmış PC Kapatma (`⏻ PC'yi Kapat`):** Şimdi / 30 dk / 1 saat / İptal Et onay penceresi (`/api/pc_shutdown`).
- **Tek Tıkla `🖥 Bilgisayarda Aç` (`/api/open_url`)** ve **Çevrimdışı (Offline) IndexedDB + Service Worker Not Önbelleği**.

### Sadece Masaüstü (Windows & macOS)
- **QR Kod Eşleştirme Üreticisi (`qrcode`)**, **MCP (Model Context Protocol) JSON istemcisi (`services/mcp_client.py`)**, **Çok Adımlı PC Ajanı (`services/pc_agent.py`)**, **Yerel Bilgi Bankası RAG (`services/rag_service.py`)**, **Sürükle-Bırak Komuta Merkezi Widget Sıralama**, **Tam Ekran Ders Anlatım / Sunum Modu (`⛶`)**.

---

## [v2.4.0] — 2026-11-30 (Büyük Güncelleme)
### 5 Yeni Çekirdek Modül (Altyapı & API)
- **Gemini API Genişletmeleri & Modüler Üretim Servisleri (`services/gemini_extended.py`, `services/media_generation.py`, `services/drive_service.py`):** Açılıp kapatılabilir **Google'da Ara (Search Grounding)** desteği, `Görüntü oluştur`, `Video oluştur`, `Müzik oluştur` ve `Drive'dan ekle` servisleri ile eksik anahtarda hata fırlatmayan temiz uyarı altyapısı.
- **YouTube Video & Web/Makale URL Analiz Motoru (`services/url_analyzer.py`):** `youtube.com` / `youtu.be` ve haber/makale linklerini otomatik algılama, bağımsız mobil/PC analiz desteği ve 5 hazır aksiyon (`Özetle`, `Ders Notu Çıkar`, `Zaman Damgalı Bölümler`, `Bilgi Kartı / Test`, `Sesli Dinle`).
- **"Her Dalda Uzman" Sistemi, Dil Koçu & Anlatım Yeniden Yazıcı (`services/expert_modes.py`):** 6 dinamik uzmanlık modu, sesli konuşma pratiği + gramer/telaffuz düzeltmeli **Dil Koçu** ve her AI yanıtında tek tıkla `Basitleştir`, `Detaylı`, `Yönetici Özeti` yeniden yazıcı.
- **Sesli Özet, Markdown/Kod/LaTeX, Pomodoro & 3D Bilgi Kartları (`services/study_briefing.py`, `mobile_ui/vorion_modules.js`):** 1x–1.5x–2x hız kontrollü kompakt Sesli Özet oynatıcı, syntax highlighting + matematik formül desteği, ders bazlı `localStorage` Pomodoro ve **3D çevirme (flip)** animasyonlu Bilgi Kartları.
- **Kişisel Hafıza, Geçici (Gizli) Sohbet & 4 Haneli PIN Kilidi:** Her sohbete otomatik enjekte edilen kişisel kurallar, kayıt tutmayan Geçici Sohbet anahtarı ve modern 4 haneli PIN tuş takımı.

### Arayüz (UI/UX), Temalar & Mobil İyileştirmeler
- **Sade Giriş & Tekil "PC Uyandır":** Giriş ekranı sadeleştirilip `PC'yi Uyandır` butonu kaldırıldı; uzaktan komutlardaki tekrar eden kart silinerek `⚡ PC Uyandır` yalnızca PC kapalıyken üst durum çubuğunda (ve `⚙ Gelişmiş Ayarlar`'da) tekilleştirildi.
- **Modern `+` Açılır Menüsü & URL Önizleme Kartları:** İki bölümlü animasyonlu `+` popover menüsü (`Yükle & Ekle` + `Araçlar & Üretim`) ve sohbet içinde kapak görselli YouTube/Web önizleme kartları eklendi.
- **Sade (Zen) ↔ Komuta Merkezi & Sürükle-Bırak Widget'lar:** Tek tık görünüm geçişi, `localStorage` kalıcılıklı sürükle-bırak widget sıralama + `↺ Düzeni Sıfırla`.
- **4 Seçilebilir Tema & Mobil Alt Bar Düzeltmesi:** `V.O.R.I.O.N Koyu Altın`, `AMOLED Saf Siyah`, `Açık / Light`, `Sıcak Sepya / Okuma Modu`; mobilde taşan `Gönder` butonu flexbox düzeltmesiyle tüm ekranlarda tam hizalandı.

---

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
### Ders & Notlar Stüdyosu
- Masaüstü (`ui.py`), Android ve iOS PWA (`mobile_ui/index.html`, `docs/index.html`) için **3 sekmeli V.O.R.I.O.N Ders Stüdyosu**: `💬 Eğitmen & Özet`, `🎯 İnteraktif Quiz`, `🃏 Ezber Kartları (Flashcards)`.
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
