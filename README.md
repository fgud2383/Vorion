# V.O.R.I.O.N — Windows AI Sesli Asistanı

**V.O.R.I.O.N**, Google Gemini Live API ile çalışan, gerçek zamanlı sesli ve görsel kişisel Windows yapay zeka asistanıdır.  
**Vorion Robotics** tarafından geliştirilmiştir.

---

## İndirme ve Kurulum (Önerilen)

1. **[Releases](https://github.com/fgud2383/Vorion/releases)** sayfasından güncel **`VORION-1.0.0-Windows-Setup.exe`** dosyasını indirin ve kurun.
2. [Google AI Studio](https://aistudio.google.com/apikey) üzerinden ücretsiz bir **Gemini API Anahtarı** alın.
3. VORION'u ilk kez açtığınızda karşınıza çıkan **VORION'A HOŞ GELDİN** ekranına API anahtarınızı ve hava durumu konumunuzu girip **Kaydet ve Başla** butonuna tıklayın.

> **Gizlilik Notu:** API anahtarınız, hafıza kayıtlarınız ve şifreli verileriniz yalnızca kendi bilgisayarınızda `%LOCALAPPDATA%\VORION` klasöründe saklanır; dışarıya paylaşılmaz.

---

## Özellikler

- **Gerçek Zamanlı Sesli Sohbet:** Gemini Live API ile kesintisiz Türkçe sesli iletişim ve yazılı komut desteği.
- **Ekran ve Webcam Analizi:** Aktif ekranı veya canlı kamera görüntüsünü analiz eder.
- **Şifreli Gizli Hafıza:** Parola korumalı kişisel kasa (PBKDF2 + Fernet/AES şifreleme). Normal hafızadan tamamen ayrı tutulur ve doğru şifre olmadan asla paylaşılmaz.
- **Kalıcı Hafıza:** Önemli bilgilerinizi ve tercihlerinizi hatırlar.
- **Sistem & Otomasyon:** Uygulama açma, sistem bilgisi (CPU, RAM, pil, disk), komut çalıştırma, hava durumu, takvim ve hatırlatıcılar.
- **Medya & İletişim:** YouTube / Spotify medya kontrolü, YouTube kanal istatistikleri ve WhatsApp mesaj otomasyonu.
- **Alkışla Uyandırma:** İki kez alkışlayarak pencereyi öne getirme.

---

## Klavye Kısayolları

| Kısayol | İşlev |
| --- | --- |
| `F4` / `Ctrl+M` | Mikrofonu sustur / aç |
| `F5` | Duraklat / devam et |
| `F6` | Webcam canlı akışını aç / kapat |
| `F11` / `Ctrl+F` | Tam ekran aç / kapat |
| `ESC` | Tam ekrandan çık / pencere |

---

## Kaynak Koddan Çalıştırma (Geliştiriciler İçin)

Gereksinim: **Python 3.11 / 3.12** *(kurulumda "Add Python to PATH" işaretli olmalı)*

1. Depoyu klonlayın veya ZIP olarak indirip klasöre çıkarın.
2. İlk kurulum için **`setup.bat`** dosyasına çift tıklayın.
3. Uygulamayı başlatmak için **`BASLAT.bat`** dosyasına çift tıklayın.

### Windows Kurulum Dosyası (Setup.exe) Oluşturma
[Inno Setup 6](https://jrsoftware.org/isdl.php) kuruluysa, ana klasördeki **`build_windows.bat`** dosyasını çalıştırarak `installer\Output\VORION-1.0.0-Windows-Setup.exe` dosyasını otomatik üretebilirsiniz.

---

## İletişim

- Instagram: [@vorionrobotics](https://www.instagram.com/vorionrobotics/)
