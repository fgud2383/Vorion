<div align="center">

<img src="Icon/vorion.png" alt="V.O.R.I.O.N" width="128" />

# V.O.R.I.O.N *(Demo / Önizleme)*
### Yerel Öncelikli, Çok Platformlu Yapay Zekâ Asistanı ve Komuta Merkezi

[![Demo Sürüm](https://img.shields.io/badge/Durum-DEMO%20%2F%20%C3%96nizleme-EF4444?style=for-the-badge)](https://github.com/fgud2383/Vorion/releases)
[![Windows](https://img.shields.io/badge/Windows-Setup.exe-0078D6?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/fgud2383/Vorion/releases)
[![Android](https://img.shields.io/badge/Android-APK-3DDC84?style=for-the-badge&logo=android&logoColor=black)](https://github.com/fgud2383/Vorion/releases)
[![macOS](https://img.shields.io/badge/macOS-DMG-000000?style=for-the-badge&logo=apple&logoColor=white)](https://github.com/fgud2383/Vorion/releases)
[![V.E.R.A Yoldaş](https://img.shields.io/badge/Sohbet%20Yolda%C5%9F%C4%B1-V.E.R.A-F5A623?style=for-the-badge)](https://github.com/fgud2383/VORION-Sohbet)

**Sesli Gemini Live asistan · 3B Kitap Okuyan Vori Maskotu & Pomodoro Odak Kalkanı · Canlı Kamera & Görüntülü Sohbet · Tailscale & Wake-on-LAN · WhatsApp Grup Algılama · Ders & Üretim Stüdyosu · Çevrimdışı Ollama**

[📥 İndir (Demo Releases)](https://github.com/fgud2383/Vorion/releases) · [📱💻 Telefon vs Bilgisayar Özellikleri](#-telefonda-ve-bilgisayarda-hangi-özellikler-kullanılabilir) · [🔑 Ücretsiz Gemini API Anahtarı](#-başlangıçta-ücretsiz-gemini-api-anahtarı-nasıl-alınır) · [🌐 Tailscale & WOL](#-tailscale-ile-uzaktan-bağlantı--her-zaman-wake-on-lan) · [📸 Arayüz Galerisi](#-arayüz-galerisi)

</div>

> ⚠️ **DEMO / ÖNİZLEME BİLDİRİMİ:** V.O.R.I.O.N'un **tam sürümü henüz çıkmamıştır**. Şu ana kadar GitHub Releases üzerinde paylaşılan **tüm sürümler (v4.4 dahil)** aktif geliştirme aşamasındaki **Demo (Önizleme)** sürümleridir. Özellikler hızla geliştirilmeye ve test edilmeye devam etmektedir.

---

## 📱💻 Telefonda ve Bilgisayarda Hangi Özellikler Kullanılabilir?

Aşağıdaki tabloda **Telefonda (Android APK / PWA)** ve **Bilgisayarda (Windows / macOS)** tam olarak hangi özelliklerin kullanılabildiği net şekilde özetlenmiştir:

| Özellik | 📱 Telefon (Bağımsız Mod — PC Kapalı) | 📱 Telefon (PC'ye / Tailscale'e Bağlı) | 💻 Bilgisayar (Windows / macOS) |
| :--- | :---: | :---: | :---: |
| **Sesli & Yazılı AI Sohbet (Türkçe TTS)** | ✅ | ✅ | ✅ *(Gerçek Zamanlı Gemini Live)* |
| **Vorion Maskot (Vori) & 3B Odak Modu** | ✅ *(Ana ekranda canlı SVG maskot)* | ✅ | ✅ *(3B kitap okuyan maskot + Pomodoro Odak Kalkanı)* |
| **Konuşurken/Mikrofonda Medya Duraklatma** | ✅ *(Spotify & YouTube otomatik duraklar)* | ✅ | ✅ *(Sesli oturumda otomatik kontrol)* |
| **Canlı Kamera ile Görüntülü Sohbet** | ✅ *(Ön/Arka kamera + sesli soru)* | ✅ | ✅ *(Webcam canlı akış · `F6`)* |
| **Canlı Kamera Nesne Tanıma & Anlık Çeviri** | ✅ *(Otomatik & tek dokunuş)* | ✅ | ✅ *(Webcam + Ekran analizi)* |
| **Akıllı Rutinler (Eve Gelince PC Aç & Günlük Özet)** | ✅ *(GPS + saat bildirimi)* | ✅ | ✅ *(Zamanlanmış rutinler & pil modu)* |
| **Tailscale ile Uzaktan Aynı Ağ Bağlantısı** | ✅ *(Ayarlar'da kayıtlı)* | ✅ *(100.x.y.z doğrudan)* | ✅ *(Otomatik Tailscale IP algılama)* |
| **Wake-on-LAN (Kapalı PC'yi Uzaktan Uyandır)** | ✅ *(Wi-Fi / Tailscale Subnet & Relay)* | ✅ | ✅ *(WOL Relay sunucusu olarak çalışır)* |
| **Canlı PC Ekran Kontrolü (AnyDesk tarzı)** | ❌ *(PC açık olmalı)* | ✅ *(Dokunmatik fare + klavye)* | ✅ *(Sunucu)* |
| **PC'yi Kilitle / Uyut / Zamanlı Kapat (`30dk / 1s`)** | ❌ | ✅ | ✅ |
| **Telefon ↔ PC Ortak Pano & Dosya Transferi** | ❌ | ✅ *(32 MB'a kadar)* | ✅ |
| **Sesli Not → PC'ye Dağıt (Voice-to-Action)** | ⚠️ *(Çevrimdışı nota kaydeder)* | ✅ *(Takvim/Hatırlatıcı/Not)* | ✅ |
| **Ders Stüdyosu (PDF/Fotoğraf, Özet, Quiz, 3D Kartlar)** | ✅ *(Temel özet & 3D kartlar)* | ✅ *(Tam kitaplık & OCR)* | ✅ *(Taranmış PDF OCR + SM-2)* |
| **Ders & Toplantı Canlı Kaydedici** | ❌ | ❌ | ✅ |
| **PDF / Word (`.docx`) / PowerPoint (`.pptx`) Dışa Aktar** | ❌ | ❌ | ✅ |
| **YouTube MP4 / MP3 İndirici (`yt-dlp`)** | ❌ *(Video özetleme var)* | ✅ *(PC'ye indirir)* | ✅ |
| **Yerel Belge Bilgi Bankası (Mini RAG)** | ❌ | ✅ *(PC belgelerini sorgular)* | ✅ |
| **Çevrimdışı Yerel LLM (Ollama / LM Studio)** | ❌ | ❌ | ✅ |
| **Uygulama / Steam / Discord Aç & Güncelle, Makrolar, Shell** | ❌ | ✅ *(PC komutuyla)* | ✅ |
| **Yerel Telefon İşlemleri (Rehber, Arama, WhatsApp Kişi/Grup, Spotify)** | ✅ *(Android APK)* | ✅ *(Android APK)* | ✅ *(WhatsApp Desktop Kişi & Grup)* |
| **Araba / Kulaklık Eller Serbest Modu** | ✅ | ✅ | ❌ |
| **Komuta Paneli (CPU / RAM / Disk / Pil / Hava / Zamanlayıcı)** | ❌ *(Telefon sade tutulur)* | ❌ | ✅ *(Sürükle-bırak HUD)* |
| **Global Hızlı Komut Paleti (`Alt + Space`) & Sistem Tepsisi** | ❌ | ❌ | ✅ |
| **Şifreli Gizli Kasa, Finans Takibi & 4 Haneli PIN Kilidi** | ✅ *(PIN + AndroidKeyStore)* | ✅ | ✅ *(PBKDF2 + AES + Windows Hello)* |
| **4 Tema (Koyu Altın, AMOLED, Açık, Sepya)** | ✅ | ✅ | ✅ |

---

## 🔑 Başlangıçta Ücretsiz Gemini API Anahtarı Nasıl Alınır?

V.O.R.I.O.N'a **ilk kez giriş yaptığında** hem telefonda hem bilgisayarda adım adım rehber otomatik olarak karşına çıkar. İstediğin zaman aşağıdaki 3 adımla **1 dakikada ücretsiz** anahtarını alabilirsin:

1. **[Google AI Studio (aistudio.google.com/apikey)](https://aistudio.google.com/apikey)** sayfasını aç.
2. Google hesabınla giriş yap ve **"Create API Key"** (API Anahtarı Oluştur) butonuna tıkla.
3. **`AIza...`** ile başlayan anahtarı kopyala ve V.O.R.I.O.N ilk açılış ekranına (veya *Ayarlar → API Anahtarı*) yapıştır.

> 🔒 **Gizlilik:** Ücretsiz Gemini katmanı temel tüm sesli sohbet, kamera ve ders özellikleri için yeterlidir. Anahtarın yalnızca kendi cihazında yerel/donanım kasasında şifreli olarak saklanır.

---

## 🌐 Tailscale ile Uzaktan Bağlantı & Her Zaman Wake-on-LAN

Tailscale, telefonunu ve bilgisayarlarını kilometrelerce uzaktan **aynı yerel ağdaymış gibi** şifreli (WireGuard) tek bir sanal ağda birleştirir:

1. Hem bilgisayarına hem telefonuna ücretsiz **[Tailscale](https://tailscale.com/)** kur ve aynı hesapla giriş yap.
2. Bilgisayarda **V.O.R.I.O.N → Mobil Erişim → Uzaktan Erişimi Başlat** dediğinde Tailscale adresin (`http://100.x.y.z:8765`), PC MAC adresin ve ev ağı Broadcast IP'si otomatik algılanır.
3. Telefonda **QR Kod ile Bağlan** veya **Ayarlar → Tailscale PC Adresi** üzerinden bağlandığında tüm ayarlar otomatik kaydedilir.
4. **Her Zaman Çalışan Uzaktan WOL İçin:**
   - Ev ağındaki bir cihazda (Raspberry Pi, ikinci bir PC veya Tailscale destekli router) Tailscale **Subnet Router** (`--advertise-routes=192.168.1.0/24`) veya **VORION WOL Relay (`/api/wol_relay`)** aktif olduğunda, telefon mobil verideyken bile **⚡ PC Uyandır** veya **Akıllı Rutinler (Eve Gelince PC'yi Aç)** ile kapalı bilgisayarını her yerden açabilirsin.
   - Aynı Wi-Fi'deyken ek bir ara cihaza gerek kalmadan doğrudan UDP Magic Packet gönderilir.

---

## 📸 Arayüz Galerisi

| Sade Zen Sohbet & Proaktif Günlük Özet | Serbest Sürükle-Bırak Komuta Paneli (HUD) |
| :---: | :---: |
| ![Zen Sohbet](assets/screenshots/01_zen_sohbet.png) | ![Komuta Paneli](assets/screenshots/02_komuta_paneli.png) |

| Ders & Çalışma Stüdyosu (PDF OCR, Quiz, SM-2 Kartlar) | Kalıcı Hafıza & PBKDF2 + AES Şifreli Gizli Kasa |
| :---: | :---: |
| ![Ders Stüdyosu](assets/screenshots/03_ders_studyosu.png) | ![Hafıza ve Kasa](assets/screenshots/04_hafiza_ve_kasa.png) |

| Otomasyon & Araç Kataloğu | Mobil Uzaktan Erişim (Tailscale, 4G/5G & 60 sn QR) |
| :---: | :---: |
| ![Otomasyon ve Araçlar](assets/screenshots/05_otomasyon_araclar.png) | ![Mobil Erişim](assets/screenshots/06_mobil_uzaktan_erisim.png) |

| Sistem Ayarları, Ses Profilleri & Şifreli Yedek | 4 Seçilebilir Masaüstü Teması |
| :---: | :---: |
| ![Sistem Ayarları](assets/screenshots/07_ayarlar.png) | ![Temalar](assets/screenshots/08_temalar.png) |

---

## 🔑 Şeffaflık Notu — Ekstra Anahtar Gerektiren Özellikler

V.O.R.I.O.N'un **temel tüm özellikleri** yalnızca **ücretsiz Google Gemini API anahtarı** ile kutudan çıktığı gibi çalışır. Aşağıdaki opsiyonel entegrasyonları kullanmak istersen **Ayarlar → Gelişmiş API & Drive** bölümünden kendi anahtarını/sunucunu girebilirsin:

| Özellik | Gereken Anahtar / Kurulum | Nasıl Alınır? |
| :--- | :--- | :--- |
| **Temel AI, Ses, Canlı Kamera, Ders, PDF OCR** *(Zorunlu)* | **Google Gemini API Key** *(Ücretsiz katman yeterli)* | 1. [Google AI Studio](https://aistudio.google.com/apikey) adresine gir.<br>2. **"Create API Key"** butonuna tıkla ve anahtarı kopyala.<br>3. V.O.R.I.O.N ilk açılışında veya *Ayarlar → API Anahtarı* ekranına yapıştır. |
| **🎬 Video Oluştur** *(Opsiyonel)* | **Veo / Runway / Luma API Key** | [Runway Developer](https://dev.runwayml.com/) veya [Luma Dream Machine API](https://lumalabs.ai/dream-machine/api) panelinden hesap açıp API anahtarı oluştur ve *Gelişmiş Ayarlar → Video API Anahtarı* alanına gir. |
| **🎵 Müzik Oluştur** *(Opsiyonel)* | **Suno / Udio API Key** | Kullandığın Suno/Udio API sağlayıcısının panelinden anahtarını oluşturup *Gelişmiş Ayarlar → Müzik API Anahtarı* alanına yapıştır. |
| **☁ Google Drive'dan Ekle** *(Opsiyonel)* | **Google OAuth2 Client ID** *(Tek tıkla "Google ile Bağlan")* | [Google Cloud Console](https://console.cloud.google.com/apis/credentials) → Google Drive API etkinleştir → Desktop App OAuth Client ID oluşturup *Gelişmiş Ayarlar*'a yapıştır. |
| **🔌 MCP Araçları** *(Opsiyonel)* | **Harici MCP Sunucusu** | *Ayarlar → MCP Sunucuları* (`config/mcp_servers.json`) içinden yerel veya uzak MCP sunucu komutunu ekle. |
| **🏠 Akıllı Ev (IoT)** *(Opsiyonel)* | **Home Assistant Token / Webhook URL** | Home Assistant profilinden **Long-Lived Access Token** oluşturup yerel IP adresinle birlikte IoT cihazı olarak kaydet. |
| **🧠 Çevrimdışı Yerel LLM** *(Opsiyonel)* | **Ollama** veya **LM Studio** | [ollama.com](https://ollama.com/) kurup terminalde `ollama pull qwen2.5` çalıştır; internet kesildiğinde V.O.R.I.O.N otomatik bağlanır. |

---

## 📦 Kurulum (Demo Sürümler)

### Hazır Paketler (Önerilen — Python Gerektirmez)
[GitHub Releases](https://github.com/fgud2383/Vorion/releases) sayfasından cihazına uygun **Demo** paketi indirip tek tıkla kurabilirsin (Python veya ek kurulum gerektirmez):
- **Windows:** `VORION-4.4-Windows-Setup.exe`
- **Android:** `VORION-4.4-Android.apk`
- **macOS:** `VORION-4.4-macOS.dmg`

> 💛 **Sohbet & Günlük Yoldaş Sürümü mü Arıyorsun?** Karmaşık teknik görevler yerine samimi sohbet, kadın ses profilleri (`Aoede`) ve canlı anime HUD arıyorsan kardeş projemiz **[V.E.R.A](https://github.com/fgud2383/VORION-Sohbet)**'ya göz atabilirsin!

### Geliştiriciler İçin Kaynak Koddan Çalıştırma (Opsiyonel)
```powershell
git clone https://github.com/fgud2383/Vorion.git
cd Vorion
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

---

## ⌨️ Masaüstü Kısayollar

| Kısayol | İşlev |
| :--- | :--- |
| `Alt + Space` | Global Hızlı Komut Paleti (her uygulamadan) |
| `F4` | Mikrofonu Aç / Kapat |
| `F5` | Asistanı Duraklat / Devam Ettir |
| `F6` | Kamera Akışını Aç / Kapat |
| `ESC` | Sunum / Odak Modundan Çık |

---

<div align="center">
<b>Vorion Robotics</b> tarafından geliştirilmektedir · Tüm sürümler şimdilik <b>Demo / Önizleme</b> aşamasındadır · Sürüm geçmişi: <a href="CHANGELOG.md">CHANGELOG.md</a>
</div>
