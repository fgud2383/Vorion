## V.O.R.I.O.N v2.3.1 — Yenilenmiş Hafıza & Kasa Arayüzü + Kalıcı Android Release İmzalama

**Vorion Robotics** tarafından geliştirilen **V.O.R.I.O.N v2.3.1**; tamamen yenilenmiş **Kalıcı Hafıza & Şifreli Gizli Kasa** arayüzünü (kısa *"Ne için? & Nasıl kullanılır?"* rehberleriyle birlikte) ve Android'deki *"Paket geçersiz göründüğünden yüklenemedi"* hatasını çözen **kalıcı v1+v2+v3 Release imzalama** yükseltmesini getirir.

### Öne Çıkan v2.3.1 Yenilikleri
- **Android Kalıcı Release İmzalama (v1 + v2 + v3 + `apksigner` Doğrulaması):**
  - Artık GitHub Actions her derlemede rastgele değişen `Android Debug` anahtarı yerine **kalıcı Vorion Robotics Release Keystore** (GitHub Secret veya önbellekli kalıcı CI keystore) ile `v1 + v2 + v3` imzalama yapar ve `apksigner verify` ile doğrular.
  - **Önemli Tek Seferlik Not:** Telefonunuzda eski debug anahtarlı bir VORION sürümü yüklüyse yalnızca bu seferliğine eski uygulamayı kaldırıp `VORION-2.3.1-Android.apk` dosyasını kurun; bundan sonraki tüm güncellemeler silmeden doğrudan üzerine kurulabilecektir.
- **Yenilenmiş Kalıcı Hafıza & Şifreli Gizli Kasa Arayüzü:**
  - Her iki bölüm için kısa, anlaşılır **"Ne için kullanılır? / Nasıl kullanılır?"** rehber kutuları eklendi.
  - Hızlı kategori çipleri (`Kimlik`, `Tercihler`, `Projeler`, `Notlar`), anlık arama/filtreleme, canlı kayıt sayaçları, parola Göster/Gizle düğmesi ve çözülen gizli kayıtlar için **Kopyala / Gizle** çubuğu eklendi.
- **Tüm v2.3.0 Özellikleri Dahil:** PC kapalıyken bağımsız mobil AI sohbet + Android Türkçe ses tanıma & TTS, giriş ekranından Wake-on-LAN + otomatik MAC senkronizasyonu, telefondan PC'ye çoklu resim/PDF/belge gönderme (`İndirilenler\VORION_Gelen`), Astra AI Ders Stüdyosu ve yerleşik alarm sesli zamanlayıcı.

### İndirme ve Kurulum
> **Detaylı Kurulum Rehberi:** [docs/SETUP_GUIDE_v2.1.md](https://github.com/fgud2383/Vorion/blob/main/docs/SETUP_GUIDE_v2.1.md)

1. **Windows:** `VORION-2.3.1-Windows-Setup.exe` *(SmartScreen uyarısı çıkarsa **Ek bilgi → Yine de çalıştır**)*
2. **macOS:** `VORION-2.3.1-macOS.dmg` *(`VORION.app` → Applications; ilk açılışta **sağ tık → Aç**)*
3. **Android:** `VORION-2.3.1-Android.apk` *(Kalıcı v1+v2+v3 imzalı, Play Protect uyumlu)*
4. **iOS (iPhone / iPad):** Safari'de `https://fgud2383.github.io/Vorion/` → **Paylaş (⬆) → Ana Ekrana Ekle**.
5. **Doğrulama:** İndirdiğiniz dosyanın SHA-256 özetini `SHA256SUMS.txt` ile doğrulayabilirsiniz.
