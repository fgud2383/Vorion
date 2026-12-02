## V.O.R.I.O.N v3.0 — Büyük Sürüm Notları

### Sistem Tepsisi & Arka Planda Çalışma
- **Görev Çubuğu Sistem Tepsisi Simgesi (`pystray`):** Pencereyi gizlediğinizde veya kapattığınızda V.O.R.I.O.N görev çubuğundaki tepsi simgesinde çalışmaya devam eder (Göster / Hızlı Komut / Mikrofon / Tamamen Çıkış menüsü).

### Öncelikli Düzeltmeler ve Güvenlik İyileştirmeleri
- **`yt-dlp` Otomatik Güncelleyici:** YouTube algoritma/HTTP 403 hatasında otomatik `yt-dlp` güncellemesi + indirme kartında tek tıkla **↻ yt-dlp Güncelle** butonu.
- **Taranmış PDF'ler İçin OCR Desteği (`pypdfium2` + Yerel OCR / Gemini Vision):** Metin katmanı olmayan fotoğraf/tarama PDF'ler otomatik olarak sayfalar halinde görsele çevrilip okunur.
- **Gerçek VAD (Ses Aktivite Algılama):** Klavye tıklaması, fan sesi ve kapı çarpmasını eleyen insan konuşma spektrumu (300–3400 Hz) + ZCR + uyarlamalı gürültü tabanı filtresi.
- **4 Haneli PIN Brute-Force Kilidi & Windows Hello:** 5 yanlış denemeden sonra artan bekleme süresi (`30 sn → 2 dk → 10 dk`) ve Windows Hello (Parmak İzi / Yüz Tanıma) ile kilit açma.
- **Google Drive Tek Tıkla OAuth2 + PKCE:** Tarayıcıda **Google ile Bağlan** akışı ve süresi dolan belirteçleri `refresh_token` ile otomatik yenileme.
- **60 Saniyelik Tek Kullanımlık QR Eşleştirme:** QR kod yalnızca 60 saniye geçerli ve tek kullanımlıktır; süre dolduğunda otomatik geçersiz olur.

### Yeni Yüksek Etkili Özellikler
- **Ders & Toplantı Kaydedici:** Canlı ses kaydı sonrası otomatik **Konuşmacı Bazlı Özet**, **Yapılacaklar Listesi** ve **Sınavda Çıkabilecek Kritik Noktalar** çıkarımı.
- **Aralıklı Tekrar (SM-2 / Anki Mantığı):** Bilgi kartlarında `🔴 Zor` / `🟡 Orta` / `🟢 Kolay` puanlama ve zamanı gelen kartların ertesi günkü Proaktif Günlük Özet kartında otomatik hatırlatılması.
- **Tıklanabilir İptal Edilebilir İşlem Kuyruğu:** Sağ üstteki `⏳ Kuyruk` panelinden aktif indirmeler ve Derin Araştırma görevleri canlı `%` ilerlemeyle izlenip iptal edilebilir.
- **Global Hızlı Komut Paleti (`Alt + Space`):** Hangi uygulamada olursan ol ekranın ortasında açılan tek satırlık hızlı komut çubuğu (`not:`, zamanlayıcı, `pano`, uygulama başlatma).
- **Çevrimdışı Yerel LLM (Ollama) Desteği:** İnternet tamamen kesildiğinde sohbet ve yerel belge (Mini RAG) sorularını bilgisayardaki Ollama üzerinden sürdürme.

---

### İndirme Paketleri
- **Windows:** `VORION-3.0-Windows-Setup.exe`
- **Android:** `VORION-3.0-Android.apk`
- **macOS:** `VORION-3.0-macOS.dmg`
- **Doğrulama:** `SHA256SUMS.txt`
