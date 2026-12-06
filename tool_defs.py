"""
VORION — Gemini Live araç (tool) tanımları
Windows masaüstü çekirdeği (main.py) kullanır.
"""

from __future__ import annotations

TOOL_DECLARATIONS = [
    {
        "name": "open_app",
        "description": "Windows'ta herhangi bir uygulamayı açar. Spotify, Chrome, Terminal, Dosya Gezgini, VS Code vb.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "app_name": {
                    "type": "STRING",
                    "description": "Uygulama adı (örn. 'Spotify', 'Chrome', 'Terminal')"
                }
            },
            "required": ["app_name"]
        }
    },
    {
        "name": "sys_info",
        "description": "Sistem bilgisi alır: pil durumu, CPU, RAM, disk, saat, tarih, ağ bağlantısı.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "query": {
                    "type": "STRING",
                    "description": "battery | cpu | ram | disk | time | date | network | all"
                }
            },
            "required": ["query"]
        }
    },
    {
        "name": "get_weather",
        "description": (
            "Anlik hava durumunu ve bugun, yarin ile obur gunun hava tahminini "
            "tarayici acmadan arka planda sessizce getirir. Kullanici bugun, yarin veya "
            "gelecek gunlerin hava durumunu, sicakligini ya da yagmur ihtimalini sordugunda "
            "asla tarayici acma, her zaman bu araci kullan."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "location": {
                    "type": "STRING",
                    "description": "Sehir veya konum. Bos birakilirsa kullanicinin varsayilan konumu kullanilir."
                }
            }
        }
    },
    {
        "name": "set_weather_location",
        "description": (
            "Kullanicinin varsayilan hava durumu konumunu KALICI olarak degistirir "
            "(ekrandaki hava durumu kartinda hep bu sehir gosterilir). "
            "Kullanici 'hava durumunu X yap', 'hava durumu konumumu X olarak ayarla', "
            "'bundan sonra X'in hava durumunu goster' gibi bir sey soyledigi zaman kullan. "
            "Sadece o an icin tek seferlik hava durumu sormak istiyorsa bunun yerine "
            "get_weather kullan."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "location": {
                    "type": "STRING",
                    "description": "Varsayilan olarak ayarlanacak sehir/konum, orn. 'Istanbul'."
                }
            },
            "required": ["location"]
        }
    },
    {
        "name": "get_calendar_events",
        "description": (
            "Takvim (Google Calendar) etkinliklerini okur. "
            "Bugun, yarin, siradaki etkinlik veya yaklasan ajandayi ozetler. "
            "Kullanici toplanti, takvim, ajanda, etkinlik veya gunluk programini sordugunda kullan."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "query": {
                    "type": "STRING",
                    "description": (
                        "today | tomorrow | next | agenda | week veya dogal dilde "
                        "'onumuzdeki 30 gun', '2 hafta', 'bu ay', 'gelecek ay'"
                    )
                },
                "limit": {
                    "type": "NUMBER",
                    "description": "Maksimum etkinlik sayisi"
                }
            },
            "required": ["query"]
        }
    },
    {
        "name": "add_calendar_event",
        "description": (
            "Takvim (Google Calendar) servisine yeni etkinlik ekler. "
            "Kullanici toplanti, randevu, takvime ekleme veya etkinlik olusturma isterse kullan. "
            "Baslangic tarihini gercek tarih/saat olarak ver; bitis verilmezse varsayilan sure kullanilir."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "title": {
                    "type": "STRING",
                    "description": "Etkinlik basligi. Ornek: 'Disci Randevusu'"
                },
                "start_iso": {
                    "type": "STRING",
                    "description": "Baslangic tarih/saat. ISO veya yyyy-MM-dd HH:mm formatinda."
                },
                "end_iso": {
                    "type": "STRING",
                    "description": "Bitis tarih/saat. Opsiyonel."
                },
                "location": {
                    "type": "STRING",
                    "description": "Etkinlik konumu. Opsiyonel."
                },
                "notes": {
                    "type": "STRING",
                    "description": "Etkinlik notlari. Opsiyonel."
                },
                "calendar_name": {
                    "type": "STRING",
                    "description": "Eklenecek takvim adi. Opsiyonel."
                },
                "all_day": {
                    "type": "BOOLEAN",
                    "description": "true ise tum gun etkinligi olusturur."
                }
            },
            "required": ["title", "start_iso"]
        }
    },
    {
        "name": "delete_calendar_event",
        "description": (
            "Takvim (Google Calendar) servisinden etkinlik siler. "
            "Kullanici bir toplantiyi, randevuyu veya takvim kaydini silmek istediginde kullan. "
            "Ayni ada birden fazla etkinlik varsa dogru kaydi bulmak icin baslangic tarihini gercek tarih/saat olarak ver."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "title": {
                    "type": "STRING",
                    "description": "Silinecek etkinlik basligi. Ornek: 'Disci Randevusu'"
                },
                "start_iso": {
                    "type": "STRING",
                    "description": "Opsiyonel tarih/saat. Ayni isimli birden fazla etkinligi ayirt etmek icin kullan."
                },
                "calendar_name": {
                    "type": "STRING",
                    "description": "Opsiyonel takvim adi"
                },
                "delete_all_matches": {
                    "type": "BOOLEAN",
                    "description": "true ise eslesen tum etkinlikleri siler"
                }
            },
            "required": ["title"]
        }
    },
    {
        "name": "get_reminders",
        "description": (
            "Hatırlatıcılar (Microsoft To-Do) listesini okur. "
            "Bugunku, yaklasan, geciken veya tum acik animsaticilari ozetler. "
            "Kullanici hatirlatma, animsatici, reminder veya yapilacaklar listesini sordugunda kullan."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "query": {
                    "type": "STRING",
                    "description": "today | upcoming | overdue | all | next"
                },
                "limit": {
                    "type": "NUMBER",
                    "description": "Maksimum animsatici sayisi"
                },
                "list_name": {
                    "type": "STRING",
                    "description": "Istenirse belirli bir animsatici listesi adi"
                }
            },
            "required": ["query"]
        }
    },
    {
        "name": "set_timer",
        "description": (
            "VORION'un kendi arayüzündeki yerleşik geri sayım zamanlayıcısını veya kronometresini kontrol eder. "
            "Süre dolduğunda VORION kendi alarm sesini ('süre bitti') çalar. "
            "Kullanıcı '2 dakikalık zamanlayıcı kur', '30 saniye geri sayım başlat', '5 dk say', "
            "'25 dk pomodoro başlat', 'zamanlayıcıyı iptal et/durdur/sıfırla' veya 'kronometre başlat' "
            "dediğinde HER ZAMAN bu aracı kullan. Zamanlayıcı için ASLA add_reminder veya Microsoft To-Do kullanma!"
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "duration_seconds": {
                    "type": "NUMBER",
                    "description": "Geri sayım süresi (saniye cinsinden). Örn: 2 dakika = 120, 5 dakika = 300, 30 saniye = 30."
                },
                "label": {
                    "type": "STRING",
                    "description": "Opsiyonel zamanlayıcı etiketi (örn. 'Yumurta', 'Pomodoro', 'Mola')."
                },
                "action": {
                    "type": "STRING",
                    "description": "start (varsayılan, geri sayım başlat) | stop (durdur/sıfırla) | stopwatch (kronometre başlat)"
                }
            }
        }
    },
    {
        "name": "add_reminder",
        "description": (
            "Hatırlatıcılar (Microsoft To-Do) uygulamasina yeni bir yapılacak/hatırlatıcı ekler. "
            "Kullanici 'yarın sabah dişçiyi hatırlat', 'alışveriş listesine süt ekle' gibi görevler istediğinde kullan. "
            "DİKKAT: '2 dakikalık zamanlayıcı kur', '5 dk say', 'geri sayım' gibi zamanlayıcı istekleri için "
            "ASLA add_reminder kullanma — bunun yerine mutlaka set_timer aracını kullan! "
            "Goreli zaman ifadelerini bugunku tarih baglamina gore due_iso alanina ISO formatinda cevir."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "title": {
                    "type": "STRING",
                    "description": "Animsatici basligi"
                },
                "due_iso": {
                    "type": "STRING",
                    "description": "Opsiyonel tarih/saat. Ornek: 2026-04-13T09:00 veya tum gun icin 2026-04-13"
                },
                "notes": {
                    "type": "STRING",
                    "description": "Opsiyonel not"
                },
                "list_name": {
                    "type": "STRING",
                    "description": "Opsiyonel animsatici listesi"
                },
                "priority": {
                    "type": "STRING",
                    "description": "low | medium | high"
                },
                "all_day": {
                    "type": "BOOLEAN",
                    "description": "Tum gun animsatici ise true"
                }
            },
            "required": ["title"]
        }
    },
    {
        "name": "browser_control",
        "description": "Tarayıcıda URL açar, Google'da arama yapar veya YouTube'da ilk sonucu doğrudan oynatır.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action": {"type": "STRING", "description": "open_url | search | play_youtube"},
                "url":    {"type": "STRING", "description": "Açılacak URL (open_url için)"},
                "query":  {"type": "STRING", "description": "Arama sorgusu (search veya play_youtube için)"}
            },
            "required": ["action"]
        }
    },
    {
        "name": "shell_run",
        "description": "Windows komut satırı (cmd.exe) komutu çalıştırır. Dosya işlemleri, sistem yönetimi.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "command": {
                    "type": "STRING",
                    "description": "Çalıştırılacak komut"
                }
            },
            "required": ["command"]
        }
    },
    {
        "name": "toggle_webcam",
        "description": (
            "Gerçek zamanlı webcam akışını başlatır veya durdurur. "
            "Akış aktifken model sürekli kamera görüntüsü alır — 'bak', 'gör', 'göster', "
            "'kameraya bak', 'önümdekileri anlat', 'ne görüyorsun' gibi komutlarda 'start' kullan. "
            "'kamerayı kapat', 'artık bakma' gibi durumlarda 'stop' kullan."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action": {
                    "type": "STRING",
                    "description": "start — akışı başlat  |  stop — akışı durdur"
                }
            },
            "required": ["action"]
        }
    },
    {
        "name": "control_media",
        "description": (
            "Spotify, YouTube veya sistemde çalan şarkıyı duraklatır, başlatır/devam ettirir, "
            "sonraki/önceki şarkıya geçer veya sesi ayarlar. Kullanıcı 'Spotify durdur', 'şarkıyı durdur', "
            "'şarkıyı başlat', 'devam ettir', 'sonraki şarkı', 'önceki şarkı' dediğinde kullan."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action": {
                    "type": "STRING",
                    "description": "play_pause | pause | play | next | prev | stop | volume_up | volume_down | mute"
                }
            },
            "required": ["action"]
        }
    },
    {
        "name": "analyze_screen",
        "description": (
            "Aktif pencerenin ekran goruntusunu alip Gemini vision ile analiz eder. "
            "Kullanici ekranda ne oldugunu, bir hatayi, gorunen metni, butonlari veya pencere icerigini sordugunda kullan. "
            "Bu surum yalnizca aktif pencereyi destekler."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "query": {
                    "type": "STRING",
                    "description": "Kullanicinin ekranla ilgili sorusu. Ornek: 'Bu hatayi oku', 'Ekranda ne var?'"
                },
                "target": {
                    "type": "STRING",
                    "description": "Su an sadece active_window desteklenir."
                }
            },
            "required": ["query"]
        }
    },
    {
        "name": "save_memory",
        "description": "Kullanıcı hakkında önemli bilgiyi kalıcı belleğe kaydeder. İsim, tercihler, projeler vb. duyunca sessizce çağır.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "category": {
                    "type": "STRING",
                    "description": "identity | preferences | projects | notes"
                },
                "key":   {"type": "STRING", "description": "Kısa anahtar (örn. 'name')"},
                "value": {"type": "STRING", "description": "Değer (İngilizce)"}
            },
            "required": ["category", "key", "value"]
        }
    },
    {
        "name": "delete_memory",
        "description": (
            "Kalici hafizadaki bir kaydi siler. "
            "Kullanici 'bunu hafizandan kaldir', 'unut', 'sil' gibi bir sey derse kullan. "
            "Mumkunse category ve key ile sil; emin degilsen match_text ile ilgili kaydi bulup kaldir."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "category": {
                    "type": "STRING",
                    "description": "Kaydin kategorisi. Ornek: notes | identity | preferences | projects"
                },
                "key": {
                    "type": "STRING",
                    "description": "Silinecek anahtar. Ornek: claude_limit_refresh"
                },
                "match_text": {
                    "type": "STRING",
                    "description": "Kaydi bulmak icin kullanilacak dogal dil parcasi. Ornek: 'claude ai limit yenilenmesi'"
                }
            }
        }
    },
    {
        "name": "save_secret_memory",
        "description": (
            "Kullanicinin 'bunu gizli tut', 'sadece bana soyle', 'sifreyle kaydet' "
            "dedigi HASSAS bilgiyi (parola, PIN, kart bilgisi, ozel not vb.) ayri, "
            "sifreli bir depoya kaydeder. Normal save_memory'den FARKLIDIR: buraya "
            "kaydedilen hicbir sey konusma icine otomatik olarak enjekte edilmez, "
            "yalnizca dogru sifre ile tekrar istendiginde okunabilir. Kullanicidan "
            "mutlaka bir sifre/pin belirlemesini iste (en az 4 karakter)."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "key": {
                    "type": "STRING",
                    "description": "Kaydin kisa basligi. Ornek: 'wifi_sifresi', 'banka_pin'"
                },
                "value": {
                    "type": "STRING",
                    "description": "Sifrelenecek gizli bilginin kendisi."
                },
                "passphrase": {
                    "type": "STRING",
                    "description": "Kullanicinin belirledigi sifre/pin (en az 4 karakter)."
                }
            },
            "required": ["key", "value", "passphrase"]
        }
    },
    {
        "name": "get_secret_memory",
        "description": (
            "Daha once save_secret_memory ile sifreli olarak kaydedilmis bir bilgiyi "
            "geri getirir. Kullanicinin dogru sifreyi/pin'i soylemesi gerekir; sifre "
            "yanlissa veya verilmemisse icerik ASLA aciklanmaz, tahmin edilmez."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "key": {
                    "type": "STRING",
                    "description": "Getirilecek gizli kaydin basligi."
                },
                "passphrase": {
                    "type": "STRING",
                    "description": "Kullanicinin soyledigi sifre/pin."
                }
            },
            "required": ["key", "passphrase"]
        }
    },
    {
        "name": "delete_secret_memory",
        "description": "Sifreli gizli hafizadaki bir kaydi kalici olarak siler. Dogru sifre gerekir.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "key": {"type": "STRING", "description": "Silinecek gizli kaydin basligi."},
                "passphrase": {"type": "STRING", "description": "Kullanicinin soyledigi sifre/pin."}
            },
            "required": ["key", "passphrase"]
        }
    },
    {
        "name": "list_secret_memory_keys",
        "description": (
            "Sifreli gizli hafizada hangi basliklarin kayitli oldugunu listeler "
            "(icerikleri GOSTERMEZ, sifre gerekmez). Kullanici 'gizli hafizamda neler var' "
            "gibi bir sey sorarsa kullan."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {}
        }
    },
    {
        "name": "send_whatsapp_message",
        "description": (
            "WhatsApp Desktop veya WhatsApp Web üzerinden kişilere VEYA WhatsApp gruplarına mesaj gönderir. "
            "Kişi/grup adı WhatsApp'ta nasıl kayıtlıysa ('(G)AGALAR', 'Agalar', 'Efe' vb.) doğrudan algılar: "
            "önce senkronize telefon rehberine bakar, numara yoksa WhatsApp Desktop arama çubuğunda kayıtlı adıyla bulup açar. "
            "ASLA kullanıcıdan telefon numarası istemeden önce bu aracı çağırmamazlık yapma — her zaman recipient_name ile hemen çağır! "
            "Kullanıcı 'gönder', 'yolla', 'mesaj at' diyorsa ekstra onay istemeden send_now=true kullan."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "recipient_name": {
                    "type": "STRING",
                    "description": "Kişi adı. Örn: 'Anne', 'Ahmet', 'Ece'"
                },
                "phone_number": {
                    "type": "STRING",
                    "description": "Uluslararası telefon numarası. Örn: +905551112233"
                },
                "message": {
                    "type": "STRING",
                    "description": "Gönderilecek mesaj içeriği"
                },
                "app_target": {
                    "type": "STRING",
                    "description": "desktop | web | auto. Varsayılan auto, tercihen desktop."
                },
                "send_now": {
                    "type": "BOOLEAN",
                    "description": "true ise sohbet açıldıktan sonra mesajı otomatik gönderir"
                }
            },
            "required": ["message"]
        }
    },
    {
        "name": "save_whatsapp_contact",
        "description": (
            "Sık kullanılan bir WhatsApp kişisini adı ve telefon numarasıyla kalıcı belleğe kaydeder. "
            "Kullanıcı bir kişiyi 'annem', 'Ahmet', 'iş ortağım' gibi tekrar kullanılacak şekilde tanımladığında kullan."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "display_name": {
                    "type": "STRING",
                    "description": "Kaydedilecek kişi adı. Örn: 'Annem', 'Ahmet'"
                },
                "phone_number": {
                    "type": "STRING",
                    "description": "Uluslararası telefon numarası. Örn: +905551112233"
                },
                "aliases": {
                    "type": "STRING",
                    "description": "Virgülle ayrılmış alternatif hitaplar. Örn: 'anne, annem, mom'"
                }
            },
            "required": ["display_name", "phone_number"]
        }
    },
    {
        "name": "run_macro",
        "description": "Özel bir makro/rutin çalıştırır (örn. 'çalışma modu', 'oyun modu', 'günaydın'). Tek komutla birden fazla uygulama, sayfa ve medya aksiyonu başlatır.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "name": {"type": "STRING", "description": "Makro adı veya komutu (örn. 'çalışma modu')"}
            },
            "required": ["name"]
        }
    },
    {
        "name": "iot_control",
        "description": "Arduino, ESP32 (USB seri port veya yerel Wi-Fi HTTP) üzerinden fiziksel cihazları (masa lambası, röle, sensör) kontrol eder veya veri okur.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "device_or_target": {"type": "STRING", "description": "Kayıtlı cihaz adı (örn. 'masa lambası'), COM portu (COM3) veya http://IP"},
                "command": {"type": "STRING", "description": "Gönderilecek komut (örn. 'ON', 'OFF', 'TEMP', 'lamp/on')"}
            },
            "required": ["device_or_target", "command"]
        }
    },
    {
        "name": "iot_register_device",
        "description": "Yeni bir Arduino/ESP32 cihazını kalıcı olarak kaydeder.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "name": {"type": "STRING", "description": "Cihaz adı (örn. 'masa lambası')"},
                "mode": {"type": "STRING", "description": "serial veya http"},
                "target": {"type": "STRING", "description": "COM3 veya http://192.168.1.50"}
            },
            "required": ["name", "mode", "target"]
        }
    },
    {
        "name": "watch_task",
        "description": "Arka planda çalışan uzun bir işlemi (render, derleme, ffmpeg, blender vb.) takip eder ve bittiğinde masaüstü ile Android bildiriminde haber verir.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "process_name": {"type": "STRING", "description": "Takip edilecek işlem adı (örn. 'blender', 'ffmpeg', 'python')"},
                "label": {"type": "STRING", "description": "Bildirimde görünecek okunabilir ad"}
            },
            "required": ["process_name"]
        }
    },
    {
        "name": "search_local_documents",
        "description": "Kullanıcının izin verdiği yerel klasördeki PDF, TXT, MD ve datasheet belgelerinde arama yapar (Mini RAG); kaynak dosya ve sayfa/bölüm numarasıyla yanıt verir.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "query": {"type": "STRING", "description": "Aranacak soru veya anahtar kavram"},
                "reindex": {"type": "BOOLEAN", "description": "true ise arama öncesi izinli klasörleri yeniden indeksler"}
            },
            "required": ["query"]
        }
    },
    {
        "name": "organize_downloads",
        "description": "İndirilenler klasöründeki dosyaları uzantılarına göre (PDF, görsel, arşiv, 3D model, kod vb.) güvenli alt klasörlere düzenler.",
        "parameters": {"type": "OBJECT", "properties": {}}
    },
    {
        "name": "get_clipboard_history",
        "description": "Son 20 kopyalanan metin veya link geçmişinde arama yapar (hassas şifre/API anahtarları filtrelenmiştir). 'Az önce kopyaladığım linki aç' gibi isteklerde kullan.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "kind": {"type": "STRING", "description": "any | url"},
                "keyword": {"type": "STRING", "description": "İsteğe bağlı anahtar kelime"}
            }
        }
    },
    {
        "name": "set_personality",
        "description": "VORION konuşma kişiliğini değiştirir: technical (Ciddi/Teknik), witty (Esprili/Samimi), concise (Kısa/Özet).",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "profile": {"type": "STRING", "description": "technical | witty | concise"}
            },
            "required": ["profile"]
        }
    },
    {
        "name": "set_university_profile",
        "description": (
            "Kullanıcının okuduğu üniversite, bölüm ve sınıf bilgisini kaydeder. "
            "Kullanıcı nerede okuduğunu söylediğinde (örn. 'Dokuz Eylül Üniversitesi Makine Mühendisliği 2. sınıf') "
            "bu aracı çağır ve ardından ders programını veya sınav haftalarını bilmiyorsan sor."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "university": {"type": "STRING", "description": "Üniversite / okul adı"},
                "department": {"type": "STRING", "description": "Bölüm adı (opsiyonel)"},
                "grade": {"type": "STRING", "description": "Sınıf veya dönem (opsiyonel)"}
            },
            "required": ["university"]
        }
    },
    {
        "name": "manage_course_schedule",
        "description": (
            "Haftalık tekrarlayan üniversite ders programını yönetir ve Google Takvim ile paralel senkronize eder. "
            "Kullanıcı 'Her Pazartesi saat 10:00 M-204 sınıfında Mukavemet dersim var' dediğinde action='add' ile ekle. "
            "Derslik/sınıf bilgisini mutlaka room alanına yaz."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action": {"type": "STRING", "description": "add | list | remove"},
                "course_name": {"type": "STRING", "description": "Ders adı (örn. Mukavemet)"},
                "day": {"type": "STRING", "description": "Gün adı (Pazartesi, Salı, Çarşamba, Perşembe, Cuma, Cumartesi, Pazar)"},
                "start_time": {"type": "STRING", "description": "Başlangıç saati HH:MM (örn. 10:00)"},
                "end_time": {"type": "STRING", "description": "Bitiş saati HH:MM (opsiyonel, boşsa +90 dk)"},
                "room": {"type": "STRING", "description": "Derslik / Sınıf adı (örn. M-204, Amfi-2)"},
                "instructor": {"type": "STRING", "description": "Öğretim üyesi (opsiyonel)"}
            },
            "required": ["action"]
        }
    },
    {
        "name": "manage_exam_weeks",
        "description": (
            "Üniversite sınav haftalarını (Vize Haftası, Final Haftası, Bütünleme veya tekil sınav tarihi) kaydeder "
            "ve Google Takvim + Günlük Özet ile paralel takip eder."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action": {"type": "STRING", "description": "add | list"},
                "name": {"type": "STRING", "description": "Sınav haftası veya sınav adı (örn. 'Güz Vize Haftası', 'Mukavemet Vizesi')"},
                "start_date": {"type": "STRING", "description": "Başlangıç tarihi YYYY-AA-GG (örn. 2026-11-09)"},
                "end_date": {"type": "STRING", "description": "Bitiş tarihi YYYY-AA-GG (opsiyonel)"},
                "notes": {"type": "STRING", "description": "Sınav salonu / derslik / ek not (opsiyonel)"}
            },
            "required": ["action"]
        }
    },
    {
        "name": "check_emails",
        "description": (
            "Kullanıcının bağlı e-posta hesabındaki (Gmail OAuth2 veya IMAP) okunmamış yeni e-postaları okur ve özetler. "
            "'Gelen maillerimi oku', 'Yeni e-posta var mı?', 'Mail kutumu kontrol et' gibi isteklerde hemen çağır."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "limit": {"type": "INTEGER", "description": "Getirilecek en fazla okunmamış e-posta sayısı (varsayılan 5)"}
            }
        }
    },
    {
        "name": "download_youtube_video",
        "description": (
            "Verilen YouTube video bağlantısını (veya sohbette paylaşılan son YouTube videosunu) MP4 video ya da MP3/M4A ses olarak indirir. "
            "Kullanıcı 'YouTube videosu indir', 'bu videoyu indir', 'MP3 olarak indir' dediğinde veya link yapıştırdığında kullan. "
            "Eğer henüz link yoksa url='' bırakarak indirme kartını/link istemini tetikle."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "url": {"type": "STRING", "description": "YouTube video URL'si (boşsa son paylaşılan YouTube linki kullanılır)"},
                "format": {"type": "STRING", "description": "mp4 | mp3 (varsayılan: kullanıcının seçmesi için boş veya 'card')"},
                "quality": {"type": "STRING", "description": "1080p | 720p | 480p | 320 | 192 (varsayılan 720p)"}
            }
        }
    }
]
