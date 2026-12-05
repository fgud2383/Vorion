# V.O.R.I.O.N v4.3 "Platinum" (Demo)

> ⚠️ **DEMO / ÖNİZLEME BİLDİRİMİ:** V.O.R.I.O.N'un tam sürümü henüz çıkmamıştır. Bu sürüm aktif geliştirme aşamasındaki bir **Demo (Önizleme)** sürümüdür.

## Öne Çıkan Yenilikler ve Düzeltmeler

### 🤖 Vori Maskot Aç/Kapat Düzeltmesi (`mascot_overlay.py`)
- Ayarlar'daki **Vori Maskotu: AÇIK / KAPALI** düğmesinin çalışmamasına yol açan dahili durum (`_alive` → `_closed`) ve konuşma balonu (`_hide_bubble` → `_clear_bubble`) hataları tamamen giderildi.
- Maskot kapatıldığında pencere anında gizlenir, animasyon döngüsü boşa çalışmaz ve açıldığında her zaman en üstte temiz biçimde geri gelir.

### 📐 Matematik & Fizik Formül Motoru (`services/math_formatter.py`, `ui.py`)
- Ders & Notlar ve Ana Ekran sohbetinde ham `$$...$$`, `\frac`, `\text`, `\pm`, `\times`, `\le`, `\rightarrow`, `^n`, `\sqrt` LaTeX kodlarının düz yazı olarak görünmesi sorunu çözüldü.
- Tüm formüller anında okunaklı Unicode matematik gösterimine (`% Bağıl Hata = ((Mutlak Belirsizlik) / (Ölçülen Değer)) × 100`, `a × 10ⁿ (1 ≤ a < 10)`, `± 0.5 cm`, `√(x² + y²)`) dönüştürülür.

### 🎨 Modern Görsel Tema Seçici & Klasik v4.1 Ana Ekran (`ui.py`)
- Sol üst `0,0` konumunda açılan klasik tema menüsü, 🎨 butonunun hemen altında açılan **4 renkli modern görsel kart seçici** ile değiştirildi.
- `v4.1` sürümünün sade ve ortalanmış klasik üst bar + Ana Ekran tasarımı geri getirildi (resim/PDF ekleme, `Ctrl+V` yapıştırma, mesaj düzenleme ve yanıt aksiyonları korunarak).
- Tam ekran modunda **Ana Ekran** sekmesine basıldığında oluşan çökme giderildi.

### 📚 Ders & Notlar Sohbet Bazlı Dosya İzolasyonu (`actions/study_assistant.py`, `ui.py`)
- Yüklenen PDF, not ve resimler artık yalnızca yüklendikleri sohbete bağlanır; başka bir sohbete geçildiğinde diğer sohbetin dosyaları karışmaz. (Tüm dosyalara yine sol menüdeki **Kitaplık** ve **Resimler** sekmelerinden erişilebilir.)

### 📱 Yenilenmiş Modern Mobil Erişim & Otomatik Açılış Hesap Ekranı (`ui.py`)
- **Mobil Erişim** sekmesi sıfırdan sadeleştirildi: çift QR düğmeleri ve etiketsiz "Sol kutu / Sağ kutu" alanları kaldırıldı; sol sütunda tek net QR/bağlantı kontrolü, sağ sütunda sekmeli (**Hesap / Şifre Değiştir / Şifremi Unuttum**) modern form düzeni eklendi.
- Çıkış yapıldığında veya hesap yokken açılışta **Hesap & Giriş** penceresinin otomatik ve hatasız açılması geri getirildi.

## İndirme Paketleri
- **Windows:** `VORION-4.3-Windows-Setup.exe`
- **Android:** `VORION-4.3-Android.apk`
- **macOS:** `VORION-4.3-macOS.dmg`
- **Doğrulama:** `SHA256SUMS.txt`
