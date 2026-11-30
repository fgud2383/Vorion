<div align="center">

<img src="Icon/vorion.png" alt="V.O.R.I.O.N Logo" width="110" />

# V.O.R.I.O.N v2.5.0

**Claude & Gemini İlhamlı Sade ve Ferah Tasarım · Hibrit (Windows • macOS • Android • iOS) Yapay Zeka Asistanı · Derin Araştırma · QR Eşleştirme · MCP · Yerel RAG · Çok Adımlı PC Ajanı**

[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Android%20%7C%20iOS-F59E0B?style=for-the-badge)](https://github.com/fgud2383/Vorion/releases/tag/v2.5.0)
[![AI](https://img.shields.io/badge/AI-Gemini%20Router%20%2B%20Deep%20Research%20%2B%20MCP%20%2B%20RAG-1E293B?style=for-the-badge&logo=google&logoColor=F59E0B)](https://aistudio.google.com/apikey)
[![Security](https://img.shields.io/badge/Zero--Trust-QR%20Pair%20%7C%20PIN%20%7C%20Sandbox%20Verify%20%7C%20Keystore-10B981?style=for-the-badge)](#-ortak-özellikler-hem-telefon-hem-bilgisayar)
[![Release](https://img.shields.io/badge/Sürüm-v2.5.0-F59E0B?style=for-the-badge)](https://github.com/fgud2383/Vorion/releases/tag/v2.5.0)

<br />

[**Windows Setup v2.5.0 (.exe)**](https://github.com/fgud2383/Vorion/releases/download/v2.5.0/VORION-2.5.0-Windows-Setup.exe) &nbsp;•&nbsp;
[**macOS Kurulum v2.5.0 (.dmg)**](https://github.com/fgud2383/Vorion/releases/download/v2.5.0/VORION-2.5.0-macOS.dmg) &nbsp;•&nbsp;
[**Android v2.5.0 (.apk)**](https://github.com/fgud2383/Vorion/releases/download/v2.5.0/VORION-2.5.0-Android.apk) &nbsp;•&nbsp;
[**SHA256SUMS.txt**](https://github.com/fgud2383/Vorion/releases/download/v2.5.0/SHA256SUMS.txt) &nbsp;•&nbsp;
[**İlk Kurulum Rehberi**](docs/SETUP_GUIDE_v2.1.md)

</div>

---

**V.O.R.I.O.N v2.5.0**, [Vorion Robotics](https://www.instagram.com/vorionrobotics/) tarafından geliştirilen; **Claude & Gemini ilhamlı sade, ferah (Zen) arayüzü**, **Sade ↔ Komuta Merkezi görünüm geçişini**, **tek tıkla QR Kod PC–Telefon eşleştirmeyi**, **Derin Araştırma (Deep Research)** ve **Arka Plan Görev Kuyruğunu**, **Otomatik Güncelleme Kontrolcüsünü**, **Dinamik Model Yönlendirmeyi**, **Canlı Kamera & Ekran Rehberini**, **Otonom Kod/Matematik Doğrulamayı**, **MCP eklenti desteğini**, **Yerel Bilgi Bankasını (RAG)** ve **Çok Adımlı PC Ajanını** tek platformda birleştiren yeni nesil yapay zeka asistanıdır.

---

## Tasarım Felsefesi: Claude & Gemini İlhamlı Sade ve Ferah Arayüz
- İlk açılışta hem **Windows Masaüstü** hem **Android / iOS Mobil** doğrudan tertemiz **Sade Görünüm (Zen)** ile açılır: geniş boşluklar (whitespace), ortalanmış sohbet akışı, yumuşak köşeli (pill-shaped) **`+`** menülü giriş çubuğu, yatay Uzmanlık Çubuğu ve hızlı öneri çipleri.
- Karmaşık teknik ayarlar (`MAC Adresi`, `Wake-on-LAN`, harici API anahtarları) ana ekrandan kaldırılıp **⚙ Gelişmiş Ayarlar** altında toplanmıştır.
- Üst menüdeki **`✨ Sade` ↔ `🎛 Komuta`** anahtarıyla tek tıkla tam panele geçiş yapılabilir; **4 seçilebilir tema** (`V.O.R.I.O.N Koyu Altın`, `AMOLED Saf Siyah`, `Açık / Light`, `Sıcak Sepya / Okuma Modu`) kalıcı olarak saklanır.

---

## Ortak Özellikler (Hem Telefon Hem Bilgisayar)

- **Modern `+` (Yükleme & Üretim) Açılır Menüsü:**
  - *Üst Bölüm (Yükleme):* `Dosya yükleyin` (PDF, resim, metin), `Drive'dan ekle`, `YouTube linki`, `Web / Makale linki`, `Canlı Kamera / Ekran Rehberi`.
  - *Alt Bölüm (Üretim & Araçlar):* `Google'da Ara` (Gemini Search Grounding toggle), `Derin Araştırma (Deep Research)`, `Görüntü / Video / Müzik oluştur`, `Ders Özeti`, `Bilgi Kartı & Pomodoro`, `Dil Koçu`.
- **YouTube Video, Web/Makale Analizi & Derin Araştırma (Deep Research):**
  - Yapıştırılan YouTube ve web linkleri otomatik algılanıp kapak görselli önizleme kartına dönüşür: `Özetle`, `Ders Notu Çıkar`, `Zaman Damgalı Bölümler` (YouTube), `Bilgi Kartı / Test`, `Sesli Dinle` (ve mobilde `🖥 Bilgisayarda Aç`).
  - **Derin Araştırma:** Karmaşık konularda alt sorular planlar, çoklu web kaynağı ve belgeleri tarar, başlıklandırılmış, karşılaştırma tablolu ve kaynakçalı kapsamlı rapor üretir.
- **Arka Plan Görev Kuyruğu, Bildirimler & Otomatik Güncelleme Kontrolcüsü:**
  - Uzun araştırmalar ve analizler asenkron kuyrukta çalışır; üst barda ilerleme göstergesi (`⏳ %...`) görünür ve tamamlanınca sistem/uygulama içi toast ile *"Raporun hazır"* uyarısı verir.
  - Açılışta GitHub Releases API üzerinden yeni sürüm sessizce kontrol edilir; yeni sürüm varsa ince bir üst bildirim çubuğu ile tek tık indirme sunulur.
- **"Her Dalda Uzman", Dil Koçu & Anlatım Seviyesi Yeniden Yazıcı:**
  - 6 uzmanlık modu (`Otomatik`, `Mühendislik & Teknoloji`, `İş Dünyası & Strateji`, `Eğitim & Ders Koçu`, `Günlük Yaşam & Yaratıcılık`, `Dil Koçu`) + her AI cevabının altında `Basitleştir (10 yaş)`, `Detaylı / Teknik`, `Yönetici Özeti` ve `🎧 Dinle` kısayolları.
- **Akıllı Altyapı (Dinamik Model Yönlendirme · Canlı Vision · Otonom Doğrulama):**
  - Basit komutlarda hızlı model (`gemini-2.5-flash`), karmaşık kod/matematik/analizde otomatik akıl yürütme modeli (`gemini-2.5-pro`).
  - **Canlı Rehber:** Mobilde kamera, masaüstünde ekran görüntüsü üzerinden periyodik adım adım Türkçe rehberlik.
  - **Otonom Doğrulama:** Üretilen Python/JS kodları ve matematik eşitlikleri güvenli sandbox (izole Python subprocess / Web Worker) içinde doğrulanarak sunulur.
- **Proaktif Günlük Özet, Sesli Özet (1x–2x), Markdown/Kod/LaTeX, Pomodoro, 3D Kartlar, Kişisel Hafıza, Geçici Sohbet & 4 Haneli PIN Kilidi.**

---

## Sadece Telefon / Mobil (Android & iOS PWA) Özellikleri

- **📷 QR Kod ile Tek Tıkla PC–Telefon Eşleştirme:** Giriş ekranından veya Gelişmiş Ayarlar'dan masaüstündeki QR kodu okutarak PC adresi, MAC adresi ve API senkronizasyonunu tek seferde tamamlayın.
- **PC Sağlığı Paneli Kaldırıldı:** Mobil ekranı sadeleştirmek için CPU/RAM/Disk/Pil göstergesi mobilden tamamen kaldırıldı.
- **⏻ Zamanlanmış PC Kapatma (Uyku Zamanlayıcısı):** Uzaktan PC Komutları altından `Şimdi Kapat`, `30 dk sonra kapat`, `1 saat sonra kapat` veya `Zamanlayıcıyı İptal Et`.
- **🖥 Tek Tıkla "Bilgisayarda Aç":** Telefonda yapıştırılan veya analiz edilen herhangi bir YouTube/makale linkini tek dokunuşla PC tarayıcısında açın.
- **📥 Çevrimdışı (Offline) Not & Özet Önbelleği:** IndexedDB + Service Worker (`vorion-pwa-v2.5.0`) sayesinde internet veya PC bağlantısı yokken bile not, özet ve raporları okuyun; bağlantı gelince otomatik senkronize olur.
- **Tekil `⚡ PC Uyandır` & Taşmasız Mobil Alt Bar:** `PC Uyandır` yalnızca PC kapalıyken üst durum çubuğunda (ve Gelişmiş Ayarlar'da) görünür; pill-shaped sohbet giriş çubuğu tüm telefon ekranlarına (`320px–430px`) taşmadan sığar.

---

## Sadece Bilgisayar / Masaüstü (Windows & macOS) Özellikleri

- **📱 QR Kod Eşleştirme Üreticisi:** Mobil Erişim sekmesinden tek tıkla 5 dakika geçerli, tek kullanımlık güvenli eşleştirme QR kodu üretin.
- **🔌 MCP (Model Context Protocol) Eklenti Desteği:** Ayarlar üzerinden harici MCP sunucularını (`config/mcp_servers.json`) JSON yapılandırmasıyla bağlayın ve araçlarını listeleyin.
- **🤖 Çok Adımlı PC Ajanı (Makro Planlayıcı):** *"İndirilenlerdeki PDF'leri 'Dersler' klasörüne taşı ve en yenisini özetle"* gibi çok adımlı görevleri planlayıp kullanıcı onayıyla güvenli klasörler içinde adım adım yürütün.
- **📚 Kişisel Bilgi Bankası (Yerel RAG / Notebook):** Seçtiğiniz ders klasörlerini/PDF'lerini yerel olarak indeksleyip kaynak göstererek sorgulayın (PC bağlıyken mobilden de sorgulanabilir).
- **📊 Sistem Durumu (PC Sağlığı) & Sürükle-Bırak Widget Düzeni:** CPU, RAM, Disk, Pil ve Ağ izleme yalnızca masaüstü Komuta Merkezi'nde yer alır; widget'lar sürükle-bırak / `▲▼` ile sıralanır ve `↺ Düzeni Sıfırla` ile sıfırlanır.
- **⛶ Tam Ekran Ders Anlatım / Sunum Modu:** Ders & Notlar sekmesinde üst ve yan menüyü gizleyip çalışma alanını tek tıkla tam ekran yapın (`ESC` ile çıkın).
- **Arka Plan Dinleyici & Uzaktan Komut Yürütücü:** Mobilden gelen zamanlanmış PC kapatma (`shutdown /s /t` & `shutdown /a`), `open_url`, `sleep_pc`, `lock_pc`, çoklu dosya transferi, pano senkronizasyonu ve YouTube transkript çekme isteklerini güvenle yürütür.

---

## Sistem Mimarisi (v2.5.0)

```mermaid
flowchart LR
    subgraph Mobile ["Android / iOS PWA (Sade Zen • QR Tarayıcı • IndexedDB Offline)"]
        MUI["Pill '+' Menü • 4 Tema • Canlı Kamera • PC Kapat • Bilgisayarda Aç"]
        MMod["VorionModules: Model Router • Web Worker Verify • Task Queue • Offline DB"]
        MVault["AndroidKeyStore AES-256-GCM • Standalone AI • Wake-on-LAN"]
    end

    subgraph Desktop ["Windows / macOS Masaüstü (Sade Zen ↔ Komuta Merkezi)"]
        DUI["ui.py: 4 Tema • Sürükle-Bırak HUD • QR Üretici • Sunum Modu • PIN"]
        Srv["remote_server.py: /api/pair_claim • /api/pc_shutdown • /api/open_url • /api/tasks/*"]
        Svc["services/: deep_research • task_queue • model_router • self_verify • mcp_client • pc_agent • rag_service • live_vision"]
    end

    subgraph Cloud ["Gemini API & Harici Servisler"]
        AI["Gemini 2.5 Flash / Pro + Google Search Grounding"]
        GH["GitHub Releases API (Otomatik Güncelleme)"]
    end

    MUI <--> MMod <--> MVault
    MMod -- "QR / HTTPS" --> Srv --> Svc --> AI
    DUI <--> Svc
    MVault -- "PC Kapalı: Bağımsız Mod" --> AI
    DUI -.-> GH
    MMod -.-> GH
```

---

## Arayüz Önizlemeleri

| Masaüstü Ana Ekran & Komuta Merkezi | Ders, Not Defterleri & Sunum Modu |
| :---: | :---: |
| ![V.O.R.I.O.N Masaüstü](docs/screenshots/desktop-home.png) | ![V.O.R.I.O.N Ders ve Notlar](docs/screenshots/desktop-study.png) |

| Kalıcı Hafıza & Şifreli Gizli Kasa | Mobil Erişim & QR Kod Eşleştirme |
| :---: | :---: |
| ![V.O.R.I.O.N Hafıza ve Kasa](docs/screenshots/desktop-vault.png) | ![V.O.R.I.O.N Mobil Erişim](docs/screenshots/desktop-remote.png) |

<div align="center">
  <img src="docs/screenshots/mobile-home.jpg" alt="V.O.R.I.O.N Mobil Sade & Komuta Görünümü" width="280" />
  &nbsp;&nbsp;&nbsp;&nbsp;
  <img src="docs/screenshots/mobile-menu.jpg" alt="V.O.R.I.O.N Mobil Yan Menü, Temalar ve Çevrimdışı Notlar" width="280" />
</div>

---

## Hızlı Kurulum (v2.5.0)

> Detaylı kurulum ve yapılandırma için [**İlk Kurulum Rehberi**](docs/SETUP_GUIDE_v2.1.md) belgesine bakın.

### Windows
1. [**VORION-2.5.0-Windows-Setup.exe**](https://github.com/fgud2383/Vorion/releases/download/v2.5.0/VORION-2.5.0-Windows-Setup.exe) dosyasını indirip kurun *(Python gerekmez)*.
2. **SmartScreen Notu:** Uyarı çıkarsa **"Ek bilgi" → "Yine de çalıştır"** seçeneğine tıklayın.
3. [Google AI Studio](https://aistudio.google.com/apikey) üzerinden ücretsiz **Gemini API Anahtarı** alıp ilk açılışta kaydedin.

### macOS (Apple Silicon & Intel)
1. [**VORION-2.5.0-macOS.dmg**](https://github.com/fgud2383/Vorion/releases/download/v2.5.0/VORION-2.5.0-macOS.dmg) dosyasını indirip `VORION.app` uygulamasını **Applications** klasörüne sürükleyin.
2. İlk açılışta `VORION.app` üzerine **sağ tık → Aç (Open)** yapın.

### Android
1. [**VORION-2.5.0-Android.apk**](https://github.com/fgud2383/Vorion/releases/download/v2.5.0/VORION-2.5.0-Android.apk) dosyasını telefonunuza kurun *(Kalıcı v1+v2+v3 Vorion Robotics Release imzalı)*.
2. Masaüstündeki **Mobil Erişim → 📱 QR Kod ile Eşleştir** kodunu telefonun giriş ekranındaki **`📷 QR Kod ile Bağlan`** butonuyla okutup anında bağlanın (veya PC kapalıysa **Bağımsız Mod** ile devam edin).

### iOS (iPhone / iPad — Tam Ekran PWA + Çevrimdışı Önbellek)
1. iPhone/iPad'de **Safari** üzerinden `https://fgud2383.github.io/Vorion/` (veya PC yerel ağ adresini) açın.
2. **Paylaş (⬆) → Ana Ekrana Ekle** ile tam ekran uygulama olarak kullanın.

---

## Klavye Kısayolları (Masaüstü)

| Kısayol | İşlev |
| :--- | :--- |
| `Alt + Space` | Hızlı Komut Paleti (Spotlight / Raycast tarzı) |
| `F4` / `Ctrl+M` | Mikrofonu sustur / aç |
| `F5` | Asistanı duraklat / devam et |
| `F6` | Webcam canlı akışını aç / kapat |
| `F7` / `Ctrl+Shift+V` | Gizlilik Korumalı Hızlı Ekran Analizi |
| `F11` / `Ctrl+F` | Tam ekran aç / kapat |
| `ESC` | Sunum/Odak modundan veya tam ekrandan çık |

---

<div align="center">

**Vorion Robotics** tarafından geliştirilmiştir.  
Instagram: [@vorionrobotics](https://www.instagram.com/vorionrobotics/)

</div>
