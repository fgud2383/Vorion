# V.O.R.I.O.N v4.4 "Rhodium" (Demo)

> ⚠️ **DEMO / ÖNİZLEME BİLDİRİMİ:** V.O.R.I.O.N'un tam sürümü henüz çıkmamıştır. Bu sürüm aktif geliştirme aşamasındaki bir **Demo (Önizleme)** sürümüdür.

## Öne Çıkan Yenilikler ve Düzeltmeler

### 🔐 Tam Pencere Açılış Giriş Ekranı & Sekme Düzeni (`ui.py`, `mobile_ui/index.html`)
- Uygulamaya girildiğinde telefondaki gibi **yalnızca tam ekran Giriş Yap / Hesap Oluştur** ekranı açılır; arkada sohbet ekranı görünmez ve bilgiler doğru girildiğinde sohbet açılır.
- Sekme sırası hem bilgisayarda hem telefonda **solda 🔐 Giriş Yap · sağda ✨ Hesap Oluştur** olacak şekilde düzenlendi.

### 📖 Gerçekçi 3B Kitap Okuyan Vori & Kendi Kendine Kapanma Düzeltmesi (`mascot_overlay.py`, `main.py`)
- Odak Modu veya Pomodoro sırasında Vori'nin kitap okuma animasyonunun arka plan mikrofon/pencere güncellemeleriyle kendi kendine kapanması (`set_focus_lock`) tamamen giderildi.
- Deri ciltli 3B kitap, sayfa destesi kalınlığı, sarkan kırmızı ayraç kurdele, Vori'nin gözleriyle eşzamanlı satır takibi vurgusu ve kavisli sayfa çevirme animasyonu eklendi.

### 💬 WhatsApp Kayıtlı Kişi & Grup Algılama (`actions/whatsapp.py`, `tool_defs.py`)
- Telefondan senkronize edilen 255+ rehber kişisinin numara okuma hatası ve tek harfli yanlış eşleşme sorunu giderildi; Türkçe yönelme ekleri (`Agalara` → `Agalar`, `Efeye` → `Efe`) ve parantez etiketleri (`(G)AGALAR`) akıllıca çözümlenir.
- Rehberde numarası olmayan WhatsApp grupları (`(G)AGALAR` vb.) ve kişiler doğrudan WhatsApp Desktop arama çubuğunda kayıtlı adlarıyla aratılıp açılır.

### 🍅 Pomodoro Odak Kalkanı — Medya Duraklatma, Ses & Bildirim Susturma (`services/focus_guard.py`, `ui.py`)
- Pomodoro başlatıldığında seçilen dakika boyunca Spotify, YouTube/tarayıcı videoları ve medya oynatıcılar otomatik duraklatılır (duran müziği yanlışlıkla başlatmaz), bilgisayar sesleri ve Windows/V.O.R.I.O.N bildirimleri süre bitene kadar sessize alınır; süre dolduğunda otomatik eski haline döner.

### 📱 Mobil PC Kapatma, QR Otomatik Doldurma & Modern Üretim Stüdyosu (`mobile_ui/`, `remote_server.py`)
- Telefondan **PC'yi Kapat** denildiğinde çıkan `"PC bağlı değil"` hatası giderildi.
- **QR Kod** okutulduğunda **Ayarlar & Tailscale WOL** içindeki tüm ağ, MAC, Broadcast IP, WOL Relay ve API anahtarı alanları otomatik doldurulur.
- Telefondan görüntü, video ve müzik oluştururken çıkan gri sistem penceresi (`prompt()`) tamamen kaldırıldı; yerine tarz etiketli ve oran seçmeli modern **V.O.R.I.O.N Üretim Stüdyosu** eklendi.

### ⬇ YouTube İndirme & Gelişmiş API Rehber Linkleri (`services/youtube_downloader.py`, `ui.py`, `VORION.spec`)
- Hem Komuta hem Ana Ekran modunda çalışan canlı ilerlemeli YouTube MP4/MP3 indirme kartı, playlist (`&list=...`) temizleme, çoklu istemci yedeği ve tam `yt-dlp` paketlemesi eklendi.
- Bilgisayar **Gelişmiş Ayarlar (API & Google Drive + Takvim & Ollama)** penceresindeki her alana nasıl alınacağını anlatan adım adım açıklama ve tek tıkla açılan doğrudan link butonları eklendi.

## İndirme Paketleri
- **Windows:** `VORION-4.4-Windows-Setup.exe`
- **Android:** `VORION-4.4-Android.apk`
- **macOS:** `VORION-4.4-macOS.dmg`
- **Doğrulama:** `SHA256SUMS.txt`
