# V.O.R.I.O.N v2.5.1 — Windows Kurulum ve Derleme Kılavuzu

## Hazır Kurulum Paketi (Önerilen)

Python kurmanıza gerek kalmadan doğrudan kurulum yapmak için:
1. [Releases (v2.5.1)](https://github.com/fgud2383/Vorion/releases/tag/v2.5.1) sayfasından **`VORION-2.5.1-Windows-Setup.exe`** dosyasını indirin.
2. İsteğe bağlı bütünlük kontrolü için PowerShell'de:
   ```powershell
   Get-FileHash VORION-2.5.1-Windows-Setup.exe -Algorithm SHA256
   ```
   çıktısını Release sayfasındaki **`SHA256SUMS.txt`** ile karşılaştırın.
3. Kurulumu çalıştırın *(Windows SmartScreen uyarısı çıkarsa **"Ek bilgi" → "Yine de çalıştır"** deyin)*.
4. İlk açılışta [Google AI Studio](https://aistudio.google.com/apikey) üzerinden aldığınız ücretsiz Gemini API anahtarını girin.

> **Gizlilik ve Şifreleme:** API anahtarınız ve hassas bulut anahtarlarınız Windows **DPAPI** ile yalnızca sizin Windows hesabınıza kilitli olarak `%LOCALAPPDATA%\VORION\config\api_keys.json` dosyasında saklanır. Parola korumalı gizli kasa kayıtları ise **PBKDF2-SHA256 + AES (Fernet)** ile ayrı şifrelenir.

---

## Kaynak Koddan Windows Kurulum Paketi Derleme

Gereksinimler: **Python 3.11 / 3.12** *(PATH'e ekli)* ve **[Inno Setup 6](https://jrsoftware.org/isdl.php)**

1. Depoyu indirin veya klonlayın:
   ```powershell
   git clone https://github.com/fgud2383/Vorion.git
   cd Vorion
   ```
2. Sanal ortamı ve bağımlılıkları kurun (`.\setup.bat`).
3. Tek tıkla derlemek için `.\build_windows.bat` dosyasını çalıştırın veya manuel olarak:
   ```powershell
   venv\Scripts\python.exe -m PyInstaller --noconfirm --clean vorion.spec
   & "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer\vorion_installer.iss
   ```
4. Çıktı: `installer\Output\VORION-2.5.1-Windows-Setup.exe`

---

## Klavye Kısayolları

| Kısayol | İşlev |
| :--- | :--- |
| `Alt + Space` | Hızlı Komut Paleti (`/makro`, `/rag`, `/pano`, `/iot`, `/saglik`) |
| `F4` / `Ctrl+M` | Mikrofonu sustur / aç |
| `F5` | Asistanı duraklat / devam et |
| `F6` | Webcam canlı akışını aç / kapat |
| `F7` / `Ctrl+Shift+V` | Gizlilik Korumalı Hızlı Ekran Analizi (Screen Vision) |
| `F11` / `Ctrl+F` | Tam ekran aç / kapat |
| `ESC` | Tam ekrandan çık |
