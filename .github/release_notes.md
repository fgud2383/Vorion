# V.O.R.I.O.N v4.2 "Titanium" (Demo)

> ⚠️ **DEMO / ÖNİZLEME SÜRÜMÜ:** V.O.R.I.O.N'un tam sürümü henüz çıkmamıştır. Bu sürüm aktif geliştirme aşamasındaki **Demo** sürümdür.

## 🚀 Öne Çıkan Yenilikler ve Kritik Düzeltmeler

### 1. Sıfır Sürtünmeli Başlangıç & Siyah Pencere Çökme Düzeltmesi
- Masaüstünde açılışta zorunlu çıkan ve siyah ekranda kilitlenen **Hesap & Giriş** duvarı kaldırıldı (`resource_path` çökmesi giderildi).
- **Yükle → Ücretsiz Gemini API Anahtarını Yapıştır → Başla!** Panoda `AIza...` anahtarı varsa tek tıkla otomatik algılanır.

### 2. Kusursuz Otomatik Güncelleme Motoru (PC + Android)
- **Limitsiz Atom XML Yedeği (`releases.atom`):** GitHub API saatlik 60 istek limitine (`HTTP 403`) takılsa bile hem PC hem telefon yeni sürümü kesintisiz bulur ve indirir.
- **Yarış Koruması & Ayrık Windows Kurulum Köprüsü:** Kurulum paketi (`.exe`/`.apk`) yayına girmeden erken bildirim çıkmaz; Windows'ta `VORION.exe` tüm dosya kilitlerini bırakıp kapandıktan sonra devreye giren ayrık kurulum köprüsüyle yeni sürüm sorunsuz kurulur ve otomatik açılır.
- **Xiaomi HyperOS / Android APK İzin & Otomatik Devam:** Bilinmeyen uygulama izni verildiğinde uygulamaya döner dönmez APK indirmesi otomatik başlar.

### 3. Telefonda %100 Akıcı Performans (Sıfır Donma)
- Android WebView ana iş parçacığını kilitleyen senkron Java çağrıları (`nativePcFetch`, `callStandaloneAI`, `callStandaloneVision`, `getAllContacts`) **tamamen asenkron arka plan havuzuna (`ExecutorService`)** taşındı.
- Boşta çalışan 8 ayrı SVG alt-düğüm animasyonu ve ağır `backdrop-filter` bulanıklık katmanları optimize edildi; uyarlanabilir (adaptive backoff) durum kontrolü ile pil ve işlemci yükü sıfıra indirildi.

### 4. Sadeleştirilmiş Gemini Tarzı Modern Masaüstü Arayüzü
- Sol tarafta açılır/kapanır **Geçmiş Sohbetler**, **Yeni Sohbet**, **Resimler Galerisi**, **Not Defteri** ve **Planlandı** menüsü.
- Sohbete **`📎` Resim / PDF / Belge ekleme**, **`Ctrl+V` ile metin ve ekran görüntüsü yapıştırma**, gönderilen mesajları **`✏️` düzenleme**, **`👍 👎 ↻ 📋 🔊 •••`** yanıt aksiyonları, **Dinamik V.O.R.I.O.N Yörünge Çekirdeği** ve sadeleştirilmiş sağ üst **`⋮` üç nokta menüsü**.
- Android durum çubuğunda şeffaf vektör **V.O.R.I.O.N sembolü (`ic_stat_vorion`)** ve `v4.2` bildirimi.

## 📦 Kurulum Paketleri
- **Windows:** `VORION-4.2-Windows-Setup.exe`
- **Android:** `VORION-4.2-Android.apk`
- **macOS:** `VORION-4.2-macOS.dmg`
- **Bütünlük Doğrulama:** `SHA256SUMS.txt`
