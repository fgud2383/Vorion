# Güvenlik Politikası (Security Policy)

V.O.R.I.O.N, **Zero-Trust (Sıfır Güven)** mimarisiyle tasarlanmıştır.

## Uygulanan Güvenlik Katmanları (v2.1.0)
- **No Raw RCE (Strict Allowlist):** Bulut komutları asla `shell=True` veya `cmd.exe` içine verilmez; yalnızca kodda sabitlenmiş `action_id` beyaz listesi ve tip/sınır doğrulamalı parametreler çalışır (`core/command_dispatcher.py`).
- **Kriptografik Komut İmzalama & Replay Koruması:** Tüm bulut komutları kanonik JSON üzerinden `DEVICE_SHARED_SECRET` ile **HMAC-SHA256** imzalanır; UUID v4 tek kullanımlık `nonce` önbelleği, canlı modda 30 sn zaman penceresi ve dakikada maks. 15 komut hız sınırı uygulanır (`core/security_crypto.py`).
- **Donanım & İşletim Sistemi Kasa Şifrelemesi:** Windows **DPAPI**, macOS **Apple Keychain**, Android **AndroidKeyStore (AES-256-GCM)**; kaynak kodda sabitlenmiş hiçbir gizli anahtar bulunmaz.
- **Release Bütünlüğü:** Her sürümde otomatik `SHA256SUMS.txt` üretilir ve Auto-Updater kurulum öncesi SHA-256 doğrulaması yapar; uyumsuz dosya anında silinir ve `security_audit.log` dosyasına yazılır.
- **Acil Cihaz İptali (Key Rotation):** Tek butonla yeni 256-bit `DEVICE_SHARED_SECRET` üretilerek tüm eski cihaz oturumları anında kesilir.
- **Screen Vision Gizlilik Kara Listesi:** Şifre yöneticileri (Bitwarden, KeePass, 1Password), banka sekmeleri ve `.env` / `secret` pencereleri açıkken ekran yakalama otomatik engellenir.
- **Eklenti İzin Manifestosu & Watchdog:** Her eklenti `manifest.json` içinde açık `permissions` beyan etmelidir; ardışık 2 açılış çökmesinde otomatik eklentisiz Güvenli Mod devreye girer.

## Güvenlik Açığı Bildirimi
Bir güvenlik açığı tespit ederseniz lütfen herkese açık Issue açmak yerine doğrudan [Vorion Robotics](https://www.instagram.com/vorionrobotics/) veya GitHub Security Advisories üzerinden iletişime geçin.
