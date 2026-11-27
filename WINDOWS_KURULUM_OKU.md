# VORION — Tek Dosyalık Windows Kurulum Paketi

## Yeni eklenen: Şifreli Gizli Hafıza

Artık VORION'a "bunu gizli tut", "sadece bana söyle", "şifreyle kaydet" gibi
bir şey söylediğinde, o bilgiyi normal hafızadan tamamen ayrı, **parola
korumalı** bir depoya kaydediyor:

- Kaydederken VORION senden bir şifre/PIN belirlemeni ister (en az 4 karakter).
- Bu depodaki hiçbir şey konuşma sırasında otomatik olarak VORION'un aklına
  gelmez — normal hafızadan (`memory.json`) farklı olarak sistem promptuna
  hiç enjekte edilmez.
- Bilgiyi geri isteyince doğru şifreyi söylemen gerekir; yanlış şifre veya
  şifresiz istek durumunda VORION içeriği asla açıklamaz, tahmin etmez.
- Arka planda PBKDF2 (390.000 iterasyon) + Fernet/AES ile şifrelenir, her
  kayıt kendi rastgele salt'ına sahiptir.
- "Gizli hafızamda neler var?" diye sorarsan, şifre girmeden sadece
  başlıkları (içerik değil) listeler.

Örnek kullanım:
> "Wifi şifremi gizlice kaydet, parolam 1234 olsun: EvWifi2024"
> ...sonra... "Wifi şifremi söyle, parolam 1234"

## Tek Dosyalık Kurulum Paketi (VORION Setup) Nasıl Üretilir?

Ben bu kodu Windows olmayan bir ortamda hazırladığım ve internet erişimim
kapalı olduğu için gerçek `.exe`'yi burada üretemiyorum. Ama tüm build
script'lerini hazırladım — aşağıdaki adımları bir Windows bilgisayarda
**bir kere** uyguladığında, paylaşabileceğin tek bir `VORION-1.0.0-Windows-Setup.exe`
dosyası elde edeceksin.

### 1) Python'u kur
https://www.python.org/downloads/ adresinden **Python 3.11 veya 3.12** indir.
Kurulum ekranında **"Add python.exe to PATH"** kutucuğunu mutlaka işaretle.

### 2) Zip'i tamamen çıkar
Bu zip dosyasına sağ tıkla → **"Tümünü Ayıkla / Extract All"** ile gerçek bir
klasöre çıkar. (Zip'in içinden doğrudan çift tıklayarak script çalıştırma —
çalışmaz, çünkü diğer dosyalara erişemez.)

### 3) Gemini API anahtarını hazırla
https://aistudio.google.com/apikey adresinden ücretsiz bir anahtar al.
Programı ilk açtığında ayarlar panelinden gireceksin.

### 4) .exe dosyasını derle
Çıkardığın **"VORION"** klasörünün içinde **`build_windows.bat`**
dosyasına çift tıkla. Bu script otomatik olarak:
- Sanal Python ortamı kurar
- Tüm paketleri indirir (`opencv` ilk seferde biraz sürebilir)
- Uygulama ikonunu üretir
- `dist\VORION.exe` dosyasını oluşturur

> Not: `pyaudio` bazı Windows kurulumlarında derleyici isteyebilir. Hata
> alırsan: `pip install pipwin` sonra `pipwin install pyaudio` komutlarını
> çalıştırıp script'i tekrar dene.

### 5) Tek-dosya kurulum paketini oluştur (Inno Setup)
İlk kez [Inno Setup](https://jrsoftware.org/isdl.php) programını indir ve kur
(ücretsiz, varsayılan ayarlarla "İleri, İleri, Kur" yeterli).

Sonra `installer` klasörü içindeki **`build_installer.bat`** dosyasına çift
tıkla. Bu, `dist\VORION.exe`'yi ve Grift fontlarını alıp tek bir kurulum
dosyası üretir:

```
installer\Output\VORION-1.0.0-Windows-Setup.exe
```

**İşte paylaşacağın tek dosya bu!** Bu dosyayı istediğin Windows
bilgisayara kopyalayıp çift tıklayarak kurabilirsin. Kurulum sırasında
fontlar otomatik kurulur, masaüstüne ve Başlat menüsüne kısayol eklenir,
istersen Windows açılışında otomatik başlatma seçeneğini de işaretleyebilirsin.

## Kurulumdan sonra

- İlk açılışta karşına çıkan kurulum ekranından Gemini API anahtarını girip
  kaydedersin.
- Bu anahtar, normal hafızan ve şifreli gizli kayıtların bilgisayarındaki
  `%LOCALAPPDATA%\VORION` klasöründe saklanır — uygulamayı güncellesen veya
  yeniden kursan bile silinmez.
- Uygulamayı kaldırmak istersen Denetim Masası → Programlar üzerinden
  kaldırabilirsin; hafızan/şifreli kayıtların o klasörde kalmaya devam eder.

## Kısayollar (aynı kalıyor)

```
F4    → Mikrofonu sustur / aç        (Ctrl+M de çalışır)
F5    → Duraklat / devam et
F6    → Webcam'i aç / kapat
F11   → Tam ekran                     (Ctrl+F de çalışır)
ESC   → Tam ekrandan çık / pencere
```
