<div align="center">

<img src="Icon/vorion.png" alt="V.O.R.I.O.N" width="128" />

# V.O.R.I.O.N
### Yerel Öncelikli, Çok Platformlu Yapay Zekâ Asistanı ve Komuta Merkezi

[![Windows](https://img.shields.io/badge/Windows-Setup.exe-0078D6?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/fgud2383/Vorion/releases/latest)
[![Android](https://img.shields.io/badge/Android-APK-3DDC84?style=for-the-badge&logo=android&logoColor=black)](https://github.com/fgud2383/Vorion/releases/latest)
[![macOS](https://img.shields.io/badge/macOS-DMG-000000?style=for-the-badge&logo=apple&logoColor=white)](https://github.com/fgud2383/Vorion/releases/latest)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Latest Release](https://img.shields.io/github/v/release/fgud2383/Vorion?style=for-the-badge&color=F59E0B)](https://github.com/fgud2383/Vorion/releases/latest)

**Sesli Gemini Live asistan · Claude/Gemini ilhamlı Zen arayüz · Sürükle-bırak Komuta Paneli · Ders & Toplantı Stüdyosu · YouTube MP4/MP3 İndirici · Çevrimdışı Ollama · Uzaktan Mobil Kontrol**

[📥 İndir (Releases)](https://github.com/fgud2383/Vorion/releases/latest) · [📸 Ekran Görüntüleri](#-arayüz-galerisi) · [🚀 Özellikler](#-öne-çıkan-özellikler) · [🔑 API Anahtarları & Şeffaflık](#-şeffaflık-notu--ekstra-anahtar-gerektiren-özellikler)

</div>

---

## 📸 Arayüz Galerisi

| Sade Zen Sohbet & Proaktif Günlük Özet | Serbest Sürükle-Bırak Komuta Paneli (HUD) |
| :---: | :---: |
| ![Zen Sohbet](assets/screenshots/01_zen_sohbet.png) | ![Komuta Paneli](assets/screenshots/02_komuta_paneli.png) |

| Ders & Çalışma Stüdyosu (PDF OCR, Quiz, SM-2 Kartlar) | Kalıcı Hafıza & PBKDF2 + AES Şifreli Gizli Kasa |
| :---: | :---: |
| ![Ders Stüdyosu](assets/screenshots/03_ders_studyosu.png) | ![Hafıza ve Kasa](assets/screenshots/04_hafiza_ve_kasa.png) |

| Otomasyon & Araç Kataloğu | Mobil Uzaktan Erişim (Linksiz 4G/5G & 60 sn QR) |
| :---: | :---: |
| ![Otomasyon ve Araçlar](assets/screenshots/05_otomasyon_araclar.png) | ![Mobil Erişim](assets/screenshots/06_mobil_uzaktan_erisim.png) |

| Sistem Ayarları, Ses Profilleri & Şifreli Yedek | 4 Seçilebilir Masaüstü Teması |
| :---: | :---: |
| ![Sistem Ayarları](assets/screenshots/07_ayarlar.png) | ![Temalar](assets/screenshots/08_temalar.png) |

---

## 🚀 Öne Çıkan Özellikler

### 🎙️ Sesli Etkileşim & Yapay Zekâ
- **Gerçek Zamanlı Gemini Live:** V.O.R.I.O.N'un kendi orijinal sesiyle Türkçe sesli sohbet, `F4` mikrofon, `F5` duraklatma, `F6` canlı kamera akışı.
- **Gerçek Ses Aktivite Algılama (VAD):** Klavye tıklaması, fan sesi ve kapı çarpmasını eleyen insan konuşma spektrumu (300–3400 Hz) filtresi.
- **Global Hızlı Komut Paleti (`Alt + Space`):** Hangi uygulamada olursan ol ekranın ortasında açılan tek satırlık hızlı arama/komut çubuğu.
- **Sistem Tepsisi & Arka Planda Çalışma:** Pencereyi gizlediğinde görev çubuğundaki tepsi simgesinde çalışmaya devam eder.
- **Çevrimdışı Yerel LLM (Ollama / LM Studio):** İnternet kesildiğinde sohbet ve yerel belge (Mini RAG) sorularını bilgisayardaki yerel model üzerinden sürdürür.

### 🎓 Ders, Toplantı & Üretkenlik Stüdyosu
- **Ders & Çalışma Stüdyosu + Taranmış PDF OCR (`pypdf` + `pypdfium2`):** Metin veya taranmış fotoğraf PDF'lerden özet, adım adım anlatım, tıklanabilir Quiz ve 3D bilgi kartları.
- **Aralıklı Tekrar (SM-2 / Anki Mantığı):** Bilgi kartlarında `Zor / Orta / Kolay` puanlama ve ertesi günkü Proaktif Günlük Özet kartında otomatik hatırlatma.
- **Ders & Toplantı Kaydedici:** Canlı ses kaydı sonrası Konuşmacı Bazlı Özet, Yapılacaklar Listesi ve Sınavda Çıkabilecek Noktalar.
- **Tek Tıkla Dışa Aktarma:** Rapor ve özetleri biçimlendirilmiş **PDF, Word (`.docx`) ve PowerPoint (`.pptx`)** olarak dışa aktarma.
- **YouTube Video & Ses İndirici (`yt-dlp` + Otomatik Güncelleyici):** Sohbet içinden MP4 (1080p/720p/480p/En İyi) veya MP3 (320/192/128 kbps) indirme.
- **Sohbet İçi Dosya Dönüştürücü & Voice-to-Action:** Görsellerden tek PDF, video sıkıştırma, ses temizleme ve dağınık sesli notu Takvim/Hatırlatıcı/Notlar'a otomatik dağıtma.
- **Çalışma Alanları (Workspaces) & Pencere Yerleşimi:** *Okul*, *Proje/Atölye*, *Kişisel* profilleri ve akıllı pencere düzenleme.

### 🔒 Güvenlik, Otomatik Güncelleme & Mobil
- **Akıllı Yerinde Otomatik Güncelleme:** GitHub'da yeni sürüm yayınlandığında *"Güncelleyeyim mi?"* diye sorar; SHA-256 doğrulamasıyla eskisini yenisiyle değiştirirken **tüm API anahtarlarını, şifrelerini, hafızanı ve gizli kasanı %100 korur**.
- **4 Haneli PIN Brute-Force Kilidi & Windows Hello:** 5 yanlış denemeden sonra artan bekleme süresi (`30 sn → 2 dk → 10 dk`) ve parmak izi/yüz tanıma desteği.
- **60 Saniyelik Tek Kullanımlık QR Eşleştirme:** Android uygulaması ile anında güvenli bağlantı, PC kapalıyken mobil sohbet, Wake-on-LAN ve dosya transferi.
- **Geliştirici & Finans Araçları:** GitHub Actions/Issue takibi, `git diff` özeti, zamanlanmış rutinler, şifreli harcama/abonelik takibi ve salt-okunur Gmail triyajı.

---

## 🔑 Şeffaflık Notu — Ekstra Anahtar Gerektiren Özellikler

V.O.R.I.O.N'un **temel tüm özellikleri** yalnızca **ücretsiz Google Gemini API anahtarı** ile kutudan çıktığı gibi çalışır. Aşağıdaki opsiyonel entegrasyonların altyapısı projede hazırdır; kullanmak istersen **Ayarlar → Gelişmiş API & Drive** bölümünden kendi anahtarını/sunucunu girmen gerekir:

| Özellik | Gereken Anahtar / Kurulum | Nasıl Alınır? |
| :--- | :--- | :--- |
| **Temel AI, Ses, Görüş, Ders, PDF OCR** *(Zorunlu)* | **Google Gemini API Key** *(Ücretsiz katman yeterli)* | 1. [Google AI Studio](https://aistudio.google.com/apikey) adresine gir.<br>2. **"Create API Key"** butonuna tıkla ve anahtarı kopyala.<br>3. V.O.R.I.O.N ilk açılışında veya *Ayarlar → API Anahtarı* ekranına yapıştır. |
| **🎬 Video Oluştur** *(Opsiyonel)* | **Veo / Runway / Luma API Key** | [Runway Developer](https://dev.runwayml.com/) veya [Luma Dream Machine API](https://lumalabs.ai/dream-machine/api) panelinden hesap açıp API anahtarı oluştur ve *Gelişmiş Ayarlar → Video API Anahtarı* alanına gir. |
| **🎵 Müzik Oluştur** *(Opsiyonel)* | **Suno / Udio API Key** | Kullandığın Suno/Udio API sağlayıcısının panelinden anahtarını oluşturup *Gelişmiş Ayarlar → Müzik API Anahtarı* alanına yapıştır. |
| **☁ Google Drive'dan Ekle** *(Opsiyonel)* | **Google OAuth2 Client ID** *(Tek tıkla "Google ile Bağlan" + otomatik yenileme)* | 1. [Google Cloud Console](https://console.cloud.google.com/apis/credentials) → Proje oluştur → **Google Drive API**'yi etkinleştir.<br>2. **OAuth consent screen** (External) oluştur, kendi Gmail'ini Test User ekle.<br>3. **Credentials → Create OAuth Client ID → Desktop App** seç.<br>4. Client ID'yi *Gelişmiş Ayarlar*'a yapıştırıp **"🔗 Google ile Bağlan"** butonuna bas. |
| **🔌 MCP Araçları** *(Opsiyonel)* | **Harici MCP Sunucusu** | *Ayarlar → MCP Sunucuları* (`config/mcp_servers.json`) içinden yerel veya uzak MCP sunucu komutunu (`npx`, `python` vb.) ekle. |
| **🏠 Akıllı Ev (IoT)** *(Opsiyonel)* | **Home Assistant Token / Webhook URL** | Home Assistant profilinden **Long-Lived Access Token** oluşturup yerel IP adresinle birlikte IoT cihazı olarak kaydet. |
| **🧠 Çevrimdışı Yerel LLM** *(Opsiyonel)* | **Ollama** veya **LM Studio** | [ollama.com](https://ollama.com/) kurup terminalde `ollama pull qwen2.5` çalıştır; internet kesildiğinde V.O.R.I.O.N otomatik bağlanır. |

---

## 📦 Kurulum

### Hazır Paketler (Önerilen — Python Gerektirmez)
[GitHub Releases](https://github.com/fgud2383/Vorion/releases/latest) sayfasından cihazına uygun paketi indir:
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

---

## ⌨️ Kısayollar

| Kısayol | İşlev |
| :--- | :--- |
| `Alt + Space` | Global Hızlı Komut Paleti (her uygulamadan) |
| `F4` | Mikrofonu Aç / Kapat |
| `F5` | Asistanı Duraklat / Devam Ettir |
| `F6` | Kamera Akışını Aç / Kapat |
| `ESC` | Sunum / Odak Modundan Çık |

---

<div align="center">
<b>Vorion Robotics</b> tarafından geliştirilmiştir · Sürüm geçmişi için <a href="CHANGELOG.md">CHANGELOG.md</a>
</div>
