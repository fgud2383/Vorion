> ⚠️ **DEMO / ÖNİZLEME SÜRÜMÜ:** V.O.R.I.O.N'un **tam sürümü henüz çıkmamıştır**. Şu ana kadar yayınlanan tüm sürümler aktif geliştirme aşamasındaki **Demo (Önizleme)** sürümleridir.

## V.O.R.I.O.N v3.5 "Krypton" (Demo) — Sürüm Notları

### Öne Çıkan Yenilikler ve Kritik Düzeltmeler
- **Sohbet & Sesli Yanıt Vermeme Hatası Giderildi:**
  - `main.py` içinde her mesajda sessizce çöken `_re` hatası düzeltildi; canlı oturum bağlanırken dahi Gemini REST yedeğiyle sorular anında yanıtlanır.
  - Masaüstü ses algılama (VAD) eşiği daha hassas hale getirildi.
  - Android 11+ için `TTS_SERVICE` ve `RecognitionService` izin sorguları eklendi; Türkçe ses verisi eksik olsa bile varsayılan TTS + tarayıcı konuşma yedeğiyle V.O.R.I.O.N artık her zaman sesli yanıt verir.
  - Mobil modüllerde (`vorion_modules.js` & `index.html`) eksik fonksiyon referansları (`isPcOnline`, `addChat`, `carModeListen`) tamamen düzeltildi.
- **Canlı Kamera & Görüntülü Sohbet + Anlık Nesne Tanıma & Çeviri:**
  - Telefondaki kamera bölümü artık canlı olarak ön/arka kameraya bağlanır.
  - **Görüntülü Sohbet** modu ile kameradaki nesneleri göstererek sesli/yazılı çok turlu sohbet edebilir, **Canlı Nesne & Çeviri** modu ile nesneleri ve yabancı yazıları anlık Türkçeye çevirebilirsin.
- **Sadeleşen Telefon Arayüzü & Canlı Vorion Maskotu:**
  - Telefon ana ekranındaki kalabalık mod çubukları (*Mühendislik, İş & Strateji, Ders Koçu, Yaşam, Dil Koçu*) tamamen kaldırıldı.
  - Mikrofon ikonu yerine durum tepkili canlı **V.O.R.I.O.N maskotu (Vori)** eklendi (dinlerken, düşünürken ve konuşurken animasyonlu).
- **Akıllı Rutinler (Eski: Konum & Saat Otomasyonu):**
  - İsim **Akıllı Rutinler** olarak sadeleştirildi; Android konum izinleri (`ACCESS_FINE_LOCATION`), WebView geolocation onayı, Haversine mesafe tabanlı eve varış WOL tetikleyicisi ve günlük saat hatırlatma motoru baştan çalışır hale getirildi.
- **Tailscale & Her Zaman Wake-on-LAN (WOL) Desteği:**
  - Bilgisayar ve Android tarafında Tailscale IP (`100.x.y.z`) otomatik algılanır; telefon ve bilgisayar uzaktan aynı ağdaymış gibi doğrudan bağlanır.
  - Tailscale Subnet Router Broadcast + WOL Relay (`/api/wol_relay`) desteğiyle kapalı PC'yi uzaktan uyandırma altyapısı eklendi.
- **İlk Açılışta Ücretsiz Gemini API Anahtarı Rehberi:**
  - Hem telefonda hem bilgisayarda ilk girişte Google AI Studio üzerinden 1 dakikada ücretsiz Gemini API anahtarının nasıl alınacağını anlatan adım adım rehber eklendi.

---

### İndirme Paketleri *(Demo)*
- **Windows:** `VORION-3.5-Windows-Setup.exe`
- **Android:** `VORION-3.5-Android.apk`
- **macOS:** `VORION-3.5-macOS.dmg`
- **Doğrulama:** `SHA256SUMS.txt`
