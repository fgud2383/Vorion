> ⚠️ **DEMO / ÖNİZLEME SÜRÜMÜ:** V.O.R.I.O.N'un **tam sürümü henüz çıkmamıştır**. Şu ana kadar yayınlanan tüm sürümler aktif geliştirme aşamasındaki **Demo (Önizleme)** sürümleridir.

## V.O.R.I.O.N v3.6 "Xenon" (Demo) — Sürüm Notları

### Önceki Sürümden (v3.5) Başlıca Farklılıklar
- **Sorulara Kesintisiz Yanıt Motoru (PC + Mobil):**
  - Masaüstü sesli konuşmada (`main.py`) kullanıcı cümleyi bitirdiğinde Gemini Live'a trailing sessizlik + `audio_stream_end=True` sinyali gönderilerek *"Günaydın"* ve tüm sesli soruların anında algılanıp cevaplanması sağlandı.
  - Masaüstü yazılı sohbette `turns` biçimi (`role: "user"`) düzeltildi ve **5.5 saniyelik yanıt bekçisi (watchdog)** eklendi: canlı oturum yanıt vermezse veya koparsa Gemini REST yedeği anında devreye girip hem yazıyla hem sesli cevap verir.
  - Telefonda PC'ye iletilen sorularda **6 saniyelik otomatik yedek hat** eklendi: PC canlı oturumundan yanıt gelmezse `/api/ai_chat` veya Bağımsız Mobil AI otomatik yanıt üretir.
  - Android `SecureVault.java` ve `vorion_modules.js` içinde Search Grounding HTTP 400 hatasında otomatik araçsız yeniden deneme ve model yedek zinciri (`gemini-2.5-flash` → `gemini-2.5-flash-lite` → `gemini-2.0-flash`) eklendi.
- **GitHub Yeni Sürüm Bildirimi & Otomatik Güncelleme ("Yeni sürümü güncelleyelim mi?"):**
  - Demo (pre-release) sürümleri de algılayan GitHub `/releases?per_page=10` güncelleme denetleyicisi hem PC (`services/update_checker.py`, `core/auto_updater.py`) hem Mobil (`vorion_modules.js`, `index.html`) tarafında 30 dakikada bir çalışır.
  - Yeni sürüm çıktığında masaüstü & telefonda bildirim gönderilir ve *"Yeni sürümü şimdi güncelleyelim mi?"* diye sorulur; **Evet** denildiğinde Windows/macOS kurucusu veya Android APK (`FileProvider` + paket yükleyici) otomatik indirilip kurulur.
- **Güncelleme Sonrası "Önceki Sürümden Farklılıklar" Anlatımı:**
  - Güncelleme tamamlanıp yeni sürüm ilk kez açıldığında V.O.R.I.O.N otomatik olarak **v(eski) → v(yeni) önceki sürümden farklılıkları** madde madde ekranda gösterir ve sesli olarak özetler.

---

### İndirme Paketleri *(Demo)*
- **Windows:** `VORION-3.6-Windows-Setup.exe`
- **Android:** `VORION-3.6-Android.apk`
- **macOS:** `VORION-3.6-macOS.dmg`
- **Doğrulama:** `SHA256SUMS.txt`
