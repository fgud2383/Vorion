# V.O.R.I.O.N v4.0 "Boron" (Demo)

> ⚠️ **DEMO / ÖNİZLEME SÜRÜMÜ:** V.O.R.I.O.N'un tam sürümü henüz çıkmamıştır. Bu sürüm aktif geliştirme aşamasındaki **Demo** sürümdür.

## 🚀 Öne Çıkan Yenilikler ve Düzeltmeler

### 1. Güncelleme Sonrası Açık Kalma & Android APK Güncelleyici Düzeltmesi
- Windows sessiz güncelleme tamamlandığında V.O.R.I.O.N artık kapanıp kalmaz; yeni sürüm kendiliğinden açılır (`vorion_installer.iss`).
- Android uygulama içi APK güncellemesindeki JSON yanıt kontrolü, Android 8+ bilinmeyen kaynak kurulum izni yönlendirmesi ve çoklu HTTPS yönlendirme desteği düzeltildi.

### 2. QR Eşleştirmede "Telefon Bağlandı" Bildirimi & Otomatik Kapanma
- Telefon QR kodu okutup PC'ye bağlandığında bilgisayarda **"✅ Telefon bağlandı!"** bildirimi gösterilir, maskot haber verir ve QR penceresi otomatik olarak kapanır.

### 3. Gerçek Zamanlı Doğru CPU Kullanımı
- PC sistem panelindeki `%0 CPU` hatası giderildi; arka planda gerçek zamanlı CPU ölçümü (`interval=0.35`) yapılır.

### 4. E-posta Bağlantısı & Günlük Özet Sesli Mail Okuma
- **Gmail (Google ile Bağlan OAuth2)** ve **IMAP (Gmail / Outlook / Yahoo / Kurumsal E-posta + Uygulama Şifresi)** desteği eklendi.
- Okunmamış gelen e-postalar **Günlük Özet** kartında listelenir ve **🎧 Dinle** butonuna basıldığında sesli okunur.

### 5. Canlı Kamera Spam Koruması & Doğal Yanıtlar
- Kamera açıldığında otomatik 5 saniyelik mesaj spam'ı kapatıldı; kullanıcı sorduğunda veya manuel tarattığında yanıt verir.
- Görüntüde yabancı yazı yoksa artık gereksiz yere *"çevrilecek yabancı yazı bulunmuyor"* cümlesi üretilmez.

### 6. Günlük Özet Tam Görünüm & "🎧 Dinle" Butonu
- Telefonda yarım kesilen Günlük Özet kartı tam görünür hale getirildi.
- **"30sn Dinle"** etiketi hem bilgisayarda hem telefonda sade **"🎧 Dinle"** olarak güncellendi.

## 📦 Kurulum Paketleri
- **Windows:** `VORION-4.0-Windows-Setup.exe`
- **Android:** `VORION-4.0-Android.apk`
- **macOS:** `VORION-4.0-macOS.dmg`
- **Bütünlük Doğrulama:** `SHA256SUMS.txt`
