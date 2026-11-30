# V.O.R.I.O.N

**V.O.R.I.O.N**, Windows, macOS ve Android için geliştirilmiş; sesli etkileşim, ekran/kamera analizi, ders & belge çalışması ve uzaktan PC kontrolünü tek çatı altında birleştiren yerel öncelikli yapay zekâ asistanıdır.

---

## Öne Çıkan Özellikler

- **Gerçek Zamanlı Sesli Asistan (Gemini Live):** V.O.R.I.O.N'un kendi orijinal sesiyle kesintisiz Türkçe sohbet, akıllı sessizlik/gürültü filtresi ve sohbet içi sesli okuma.
- **Claude & Gemini İlhamlı Ferah Arayüz:** Odaklı **Zen Sohbet** modu ve kartları sola, sağa, yukarı veya aşağı serbestçe sürükleyip düzenleyebileceğin **Komuta Paneli**.
- **`+` Üretim & Analiz Menüsü (Sohbet İçi):** Görsel üretimi (sohbet içinde canlı önizleme & kaydetme), Google'da Ara (Search Grounding), Derin Araştırma, YouTube/Web link analizi ve Canlı Ekran Rehberi — açılır beyaz pencere olmadan doğrudan sohbet akışında.
- **YouTube Video & Ses İndirici (`yt-dlp`):** Sohbette paylaşılan YouTube linkleri için MP4 (1080p / 720p / 480p / En İyi) veya MP3 (320 / 192 / 128 kbps) indirme kartı.
- **Ders & Çalışma Stüdyosu:** PDF, görsel ve metin dosyalarından hızlı özet çıkarma, adım adım konu anlatımı, tıklanabilir test (quiz) ve 3D bilgi kartları (flashcards).
- **Esnek Pomodoro & Zamanlayıcı:** Sabit sürelere bağlı kalmadan istediğin dakika ile odaklanma oturumu başlatma (arayüzden veya *"40 dakikalık pomodoro başlat"* gibi doğal komutlarla).
- **Uzaktan PC Kontrolü & Mobil Uygulama:** Android uygulaması ile QR kod eşleştirme, bilgisayar kapalıyken bile mobil Gemini sohbeti, Wake-on-LAN ile PC uyandırma ve telefondan PC'ye dosya aktarımı.
- **Gizlilik & Yerel Güvenlik:** Yerel RAG belge arama, kalıcı hafıza kuralları, PBKDF2 + AES şifreli kasa, 4 haneli PIN kilidi ve geçici (hayalet) sohbet modu.

---

## Kurulum

### Hazır Sürümler (Önerilen)
[GitHub Releases](https://github.com/fgud2383/Vorion/releases) sayfasından cihazına uygun paketi indir:
- **Windows:** `VORION-Setup.exe`
- **Android:** `VORION-Android.apk`
- **macOS:** `VORION-macOS.dmg`

### Kaynak Koddan Çalıştırma (Windows)
```powershell
git clone https://github.com/fgud2383/Vorion.git
cd Vorion
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

> İlk açılışta ücretsiz **Google Gemini API** anahtarını girmen yeterlidir.

---

## Kısayollar

| Kısayol | İşlev |
| :--- | :--- |
| `F4` | Mikrofonu Aç / Kapat |
| `F5` | Asistanı Duraklat / Devam Ettir |
| `F6` | Kamera Akışını Aç / Kapat |
| `ESC` | Sunum / Odak Modundan Çık |

---

## Geliştirici & Lisans

**Vorion Robotics** tarafından geliştirilmiştir. Sürüm geçmişi için [CHANGELOG.md](CHANGELOG.md) dosyasına göz atabilirsin.
