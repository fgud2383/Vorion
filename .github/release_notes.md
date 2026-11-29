## V.O.R.I.O.N v1.0.0 — Windows + Android Sürümü

**Vorion Robotics** tarafından geliştirilen, Gemini Live API tabanlı gerçek zamanlı sesli yapay zeka asistanı, etkileşimli masaüstü maskotu (**Vori**), ders/not çalışma platformu ve linksiz 4G/5G Android uzaktan kontrol ekosistemi.

### Öne Çıkan Özellikler
- **6 Sekmeli Obsidian & Amber Arayüz:** Ana Ekran, Ders & Notlar, Hafıza & Kasa, Araçlar, Mobil Erişim ve Ayarlar.
- **Linksiz Mobil Uzaktan Erişim (Android APK):** Link girmeden kullanıcı adı + şifre ile 4G/5G üzerinden canlı PC kontrolü, dosya yükleme, rehber senkronizasyonu ve akıllı WhatsApp mesajı hazırlama.
- **Ders & Not Defteri Asistanı:** PDF, fotoğraf, Word (.docx) ve metin yükleme; istendiğinde Özet Çıkar, Ders Anlat ve Quiz Üret.
- **Spotify & Medya Kontrolü:** Bilgisayarda ve telefonda şarkı başlatma, duraklatma, parça değiştirme.

### Güvenlik Güncellemesi
- API anahtarları diskte **Windows DPAPI** ile şifreli saklanır (yalnızca senin Windows hesabın çözebilir).
- Mobil girişte **kaba kuvvet koruması**: 5 hatalı denemede IP adresi 5 dakika engellenir.
- **PBKDF2-SHA256 (210.000 iterasyon)** parola özeti, 256-bit oturum anahtarı ve 24 saatlik oturum süresi.
- Güvenlik HTTP başlıkları ve tehlikeli komut engelleme listesi genişletildi.
- **Düzeltme:** Kapattıktan sonra kendi kendine açılıp kapanma sorunu giderildi (tekil örnek kilidi + temiz kapanış).

### İndirme ve Kurulum
1. **Windows:** `VORION-1.0.0-Windows-Setup.exe` dosyasını indirip kurun (Python gerekmez).
2. **macOS:** `VORION-1.0.0-macOS.dmg` dosyasını indirip `VORION.app`'ı Applications klasörüne sürükleyin (ilk açılışta sağ tık → Aç). API anahtarı Apple Keychain ile şifrelenir.
3. **Android:** `VORION-1.0.0-Android.apk` dosyasını telefona kurup bilgisayardaki **Mobil Erişim** sekmesinde belirlediğiniz kullanıcı adı ve şifreyle giriş yapın.
4. **iOS (iPhone / iPad):** Safari üzerinden V.O.R.I.O.N mobil arayüzünü açıp **Paylaş → Ana Ekrana Ekle** ile tam ekran uygulama olarak kurun.
