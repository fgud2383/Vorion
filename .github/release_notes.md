# V.O.R.I.O.N v3.9 "Beryllium" (Demo)

> ⚠️ **DEMO / ÖNİZLEME SÜRÜMÜ:** V.O.R.I.O.N'un tam sürümü henüz çıkmamıştır. Bu sürüm aktif geliştirme aşamasındaki **Demo** sürümdür.

## 🚀 Öne Çıkan Yenilikler ve Düzeltmeler

### 1. Hızlı & Doğru Türkçe Sesli Yanıt Motoru (`main.py`)
- Arka plan gürültüsünün `<noise>` veya yabancı dil metni (`mente`, `much`, Farsça vb.) olarak algılanıp oturumu kilitlemesi engellendi (`min_rms=185`, `onset_frames=2`, gürültü ve yabancı alfabe filtresi).
- Gemini Live tarafında hızlı sunucu VAD (`silence_duration_ms=420`) ve `ThinkingConfig(thinking_budget=0)` ile sesli yanıt gecikmesi büyük ölçüde düşürüldü.

### 2. Spotify & Steam Başlatma Düzeltmesi (`actions/open_app.py`)
- Windows'ta Microsoft Store / WindowsApps ve `%APPDATA%\Spotify\Spotify.exe` kurulumları için çok katmanlı Spotify başlatıcı, UWP `shell:AppsFolder` ve `spotify:` URI desteği eklendi.
- Türkçe sesli telaffuz varyasyonları (`spotifay`, `spotifi`, `stim`, `sitim`, `istim`) doğrudan uygulamaya yönlendirilir.

### 3. Animasyonlu Mobil Vori & Odaklanma Modunda Kitap Okuyan Vori
- Telefon ana ekranındaki Vori maskotu masaüstündeki gibi göz kırpar, reaktör halkasını döndürür ve konuşurken hareket eder.
- **Odaklanma Modu** açıldığında Vori hem bilgisayarda hem telefonda elinde kitap tutup sayfa çevirerek okur. İstenirse Ayarlar'dan **📖 Odaklanmada Vori Kitap Okusun** seçeneğiyle açılıp kapatılabilir.

### 4. PC Kapatma İkonu, Özel Süre & Temiz Bağlantı Kesme
- Android'de bozuk kutu olarak görünen `⏻` simgesi yerine her cihazda net görünen SVG güç simgesi kullanıldı.
- Kapatma penceresine kullanıcının istediği süreyi dakika cinsinden yazabileceği özel zamanlayıcı (`1–1440 dk`) eklendi.
- PC anında kapatılırken sunucu ve tünel temiz şekilde kapanır; telefon uygulaması anında **PC Bağlı değil / Bağımsız Mod** durumuna geçer.

### 5. Android v3.9 Temalı Bildirimler & V.O.R.I.O.N Logosu
- Kalıcı arka plan bildirimi **`V.O.R.I.O.N v3.9 Aktif`** olarak güncellendi.
- Tüm Android bildirimleri (arka plan servisi, anlık bildirimler ve zamanlanmış hatırlatmalar) V.O.R.I.O.N simgesini (`setLargeIcon`) ve kullanıcının seçtiği **aktif tema rengini** (`setColor`) otomatik uygular.

## 📦 Kurulum Paketleri
- **Windows:** `VORION-3.9-Windows-Setup.exe`
- **Android:** `VORION-3.9-Android.apk`
- **macOS:** `VORION-3.9-macOS.dmg`
- **Bütünlük Doğrulama:** `SHA256SUMS.txt`
