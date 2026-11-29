# V.O.R.I.O.N v2.1.0 — Kapsamlı İlk Kurulum Rehberi

Bu rehber; **Firebase Zero-Trust Bulut Köprüsü**, **Gmail 6 Haneli OTP**, **Android Kalıcı Release Keystore**, **Ollama / LM Studio Yerel LLM** ve **iOS PWA** kurulum adımlarını içerir.

---

## 1. Windows Kurulumu ve SmartScreen Notu
1. [v2.1.0 Release](https://github.com/fgud2383/Vorion/releases/tag/v2.1.0) sayfasından `VORION-2.1.0-Windows-Setup.exe` dosyasını indirin.
2. Dosya bireysel geliştirici derlemesi olduğu için Windows Defender SmartScreen uyarısı çıkabilir: **"Ek bilgi" → "Yine de çalıştır"** seçeneğiyle kurulumu güvenle başlatın.
3. İsteğe bağlı bütünlük doğrulaması için PowerShell'de `Get-FileHash VORION-2.1.0-Windows-Setup.exe -Algorithm SHA256` çıktısını Release üzerindeki `SHA256SUMS.txt` ile karşılaştırın.

---

## 2. Firebase Zero-Trust Kurulumu (`OWNER_UID`)
1. [Firebase Console](https://console.firebase.google.com/) üzerinde yeni bir proje oluşturup **Authentication (Email/Password)** ve **Realtime Database** hizmetlerini etkinleştirin.
2. Kendiniz için tek bir kullanıcı oluşturun ve `UID` değerini kopyalayın (`OWNER_UID`).
3. Depodaki `firebase/database.rules.json` içindeki `REPLACE_WITH_YOUR_OWNER_UID` alanını kendi `UID` değerinizle değiştirip Firebase kurallarına yapıştırın.
4. Ortak gizli anahtar üretin:
   ```powershell
   python -c "import secrets; print(secrets.token_hex(32))"
   ```
5. Değerleri `.env.example` şablonuna göre `.env` dosyasına veya uygulama içindeki Ayarlar/Mobil Erişim sekmesine kaydedin (Windows DPAPI / macOS Keychain ile otomatik şifrelenir).

---

## 3. Gmail 6 Haneli Şifre Sıfırlama (OTP)
1. Google Hesabınızda **2 Adımlı Doğrulama**yı açın.
2. **Google Hesabı → Güvenlik → Uygulama Şifreleri** bölümünden 16 haneli bir Uygulama Şifresi oluşturun.
3. V.O.R.I.O.N **Mobil Erişim** sekmesinde Gmail adresinizle birlikte bu Uygulama Şifresini kaydedin.

---

## 4. Android Kalıcı Release İmzalama (`release.keystore`)
Güncellemelerde Android `EncryptedSharedPreferences` / Keystore verilerinin korunması için tek seferlik bir Release Keystore oluşturup GitHub Secrets'a ekleyin:

```bash
keytool -genkeypair -v -keystore release.keystore -alias vorion_release -keyalg RSA -keysize 2048 -validity 10000
base64 -w 0 release.keystore > keystore.b64
```

GitHub Depo **Settings → Secrets and variables → Actions** altına şu 4 gizli değişkeni ekleyin:
- `KEYSTORE_BASE64`: `keystore.b64` dosyasının içeriği
- `KEYSTORE_PASSWORD`: Keystore parolanız
- `KEY_ALIAS`: `vorion_release`
- `KEY_PASSWORD`: Anahtar parolanız

> **Uyarı:** `release.keystore` ve `keystore.b64` dosyalarını **ASLA** Git deposuna eklemeyin!

---

## 5. Yerel LLM (Ollama / LM Studio) Kurulumu
Gizli Mini RAG belge sorgularını ve çevrimdışı yedek yanıtları buluta çıkarmadan yerel çalıştırmak için:
- **Ollama:** [ollama.com](https://ollama.com) kurup `ollama run llama3.2` çalıştırın (`http://127.0.0.1:11434` otomatik algılanır).
- **LM Studio:** Local Server'ı `http://127.0.0.1:1234` portunda başlatın.

---

## 6. iOS (iPhone / iPad) PWA Kurulumu
1. Bilgisayarda V.O.R.I.O.N **Mobil Erişim**'i başlatın (veya yerel ağda `https://` tünel / barındırılan PWA adresini iPhone Safari'de açın).
2. Safari alt menüsünden **Paylaş (⬆) → Ana Ekrana Ekle** seçeneğine dokunun.
3. Service Worker (`/sw.js`) çevrimdışı arayüz önbelleğini ve desteklenen Web Push akışlarını otomatik etkinleştirir.
