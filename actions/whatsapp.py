"""
WhatsApp mesaj gönderme — Windows için WhatsApp Desktop URI scheme veya Web.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
import unicodedata
import urllib.parse
import webbrowser
from pathlib import Path

from memory.memory_manager import load_memory, update_memory
from paths import data_path

try:
    import pyperclip
    HAS_PYPERCLIP = True
except ImportError:
    HAS_PYPERCLIP = False

try:
    import pyautogui
    HAS_PYAUTOGUI = True
except ImportError:
    HAS_PYAUTOGUI = False


AUTO_SEND_DELAY_SECONDS = 2.4
# WhatsApp penceresinin açılıp sohbetin yüklenmesi için bekleme süreleri.
# Cold start (uygulama kapalıyken ilk açılış) uzun sürdüğü için cömert tutuldu.
DESKTOP_LOAD_DELAY = 4.5
WEB_LOAD_DELAY = 6.5
PHONEBOOK_FILE = data_path("memory", "phone_book.json")
PREFERRED_BROWSERS = ["chrome", "msedge", "firefox"]


def _normalize_phone(phone_number: str) -> str:
    digits = re.sub(r"\D+", "", phone_number or "")
    if len(digits) == 11 and digits.startswith("0"):
        digits = "90" + digits[1:]
    elif len(digits) == 10:
        digits = "90" + digits
    if len(digits) < 8 or len(digits) > 15:
        raise ValueError(
            "Telefon numarası uluslararası formatta olmalı. "
            "Örn: +905551112233"
        )
    return digits


def _normalize_lookup(text: str) -> str:
    text = (text or "").strip().casefold()
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.replace("ı", "i")
    text = re.sub(r"\s+", " ", text)
    return text


def _strip_tags_and_punct(text: str) -> str:
    """'(G)AGALAR', '[İş] Ahmet', '~Burak' gibi kayıtlı adlardaki ön ek/etiket ve sembolleri temizler."""
    s = _normalize_lookup(text)
    # Başındaki (g), [g], (iş), (siz) gibi parantez etiketlerini kaldır
    s = re.sub(r"^(?:\([^)]{1,12}\)|\[[^\]]{1,12}\])\s*", "", s)
    s = re.sub(r"\((?:siz|you)\)\s*$", "", s)
    s = re.sub(r"[^a-z0-9çğıöşü\s]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _turkish_name_stems(raw_name: str) -> list[str]:
    """
    'Agalara', 'Efeye', 'Kaana', 'Burağa', 'Efe kişisine', 'Agalar grubuna' gibi
    Türkçe yönelme/iyelik ekli veya tamamlayıcı ifadelerden yalın kişi/grup adı adayları üretir.
    """
    cleaned = (raw_name or "").strip()
    cleaned = re.sub(
        r"\s+(?:kişisine|kisisine|kişiye|kisiye|grubuna|gruba|numarasına|numarasina|adlı kişiye|adli kisiye)$",
        "",
        cleaned,
        flags=re.IGNORECASE,
    ).strip()
    base = _normalize_lookup(cleaned)
    core = _strip_tags_and_punct(cleaned)
    stems: list[str] = []
    for seed in (base, core):
        if seed and seed not in stems:
            stems.append(seed)
    if not core:
        return stems

    # Türkçe yönelme ekleri: -ya/-ye, -na/-ne, -a/-e ve ünsüz yumuşaması (ğ->k, d->t, c->ç, b->p)
    for suf in ("ya", "ye", "a", "e"):
        if len(core) > len(suf) + 2 and core.endswith(suf):
            cand = core[: -len(suf)]
            if cand not in stems:
                stems.append(cand)
            # Yumuşama geri alma: burağ -> burak, ahmed -> ahmet
            soft_map = {"g": "k", "d": "t", "c": "c", "b": "p"}
            if cand and cand[-1] in soft_map:
                hard = cand[:-1] + soft_map[cand[-1]]
                if hard not in stems:
                    stems.append(hard)
    return stems


def _contact_key(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", _normalize_lookup(name)).strip("_") or "contact"


def _load_contacts() -> dict:
    memory = load_memory()
    contacts = memory.get("whatsapp_contacts", {})
    return contacts if isinstance(contacts, dict) else {}


def _load_phone_book() -> dict:
    try:
        if PHONEBOOK_FILE.exists():
            return json.loads(PHONEBOOK_FILE.read_text(encoding="utf-8"))
    except Exception:
        pass
    return {}


def _save_phone_book(phone_book: dict):
    PHONEBOOK_FILE.parent.mkdir(parents=True, exist_ok=True)
    PHONEBOOK_FILE.write_text(
        json.dumps(phone_book, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def sync_phone_contacts(contacts: list[dict]) -> int:
    """Android telefon rehberini PC'deki phone_book.json ile senkronize eder."""
    if not isinstance(contacts, list):
        return 0
    pb = _load_phone_book()
    added = 0
    for item in contacts[:800]:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name", "") or "").strip()
        raw_phone = str(item.get("phone", "") or "").strip()
        if not name or not raw_phone:
            continue
        try:
            norm_phone = _normalize_phone(raw_phone)
        except ValueError:
            continue
        k = _contact_key(name)
        words = [w for w in _strip_tags_and_punct(name).split() if len(w) >= 3]
        aliases = [name]
        stripped_full = _strip_tags_and_punct(name)
        if stripped_full and stripped_full != _normalize_lookup(name):
            aliases.append(stripped_full)
        if words and words[0] != _normalize_lookup(name):
            aliases.append(words[0])
        pb[k] = {
            "display_name": name,
            "phone": norm_phone,
            "value": f"+{norm_phone}",
            "aliases": aliases,
        }
        added += 1
    if added > 0:
        _save_phone_book(pb)
    return added


def _contact_candidates() -> list[dict]:
    candidates = []
    for source_name, source in (("whatsapp", _load_contacts()), ("phone_book", _load_phone_book())):
        if not isinstance(source, dict):
            continue
        for key, entry in source.items():
            if not isinstance(entry, dict):
                continue
            item = dict(entry)
            item.setdefault("display_name", key)
            item["_source"] = source_name
            item["_key"] = key
            candidates.append(item)
    return candidates


def _extract_entry_phone(entry: dict) -> str:
    """Hem 'value' hem 'phone' hem de 'numbers' alanlarından telefon numarasını güvenle okur."""
    for field in ("value", "phone"):
        val = str(entry.get(field, "") or "").strip()
        if val:
            return val
    nums = entry.get("numbers")
    if isinstance(nums, list) and nums:
        return str(nums[0] or "").strip()
    return ""


def _match_score(needle: str, candidate: str) -> int:
    if not needle:
        return 0
    cand_raw = _normalize_lookup(candidate)
    cand_clean = _strip_tags_and_punct(candidate)
    if not cand_raw and not cand_clean:
        return 0

    best = 0
    for c_norm in (cand_raw, cand_clean):
        if not c_norm:
            continue
        if c_norm == needle:
            best = max(best, 320)
            continue
        c_words = c_norm.split()
        # Tam kelime eşleşmesi (ör. "(G)AGALAR" -> "agalar", "Efe Yıldız" -> "efe")
        if needle in c_words:
            best = max(best, 285)
            continue
        # Anlamlı önek eşleşmesi — tek/iki harfli kısaltmaların ("E") yanlış eşleşmesini engelle!
        if len(needle) >= 3 and c_norm.startswith(needle):
            best = max(best, 230)
            continue
        if len(c_norm) >= 4 and needle.startswith(c_norm):
            best = max(best, 210)
            continue
        if len(needle) >= 3 and any(w.startswith(needle) for w in c_words):
            best = max(best, 195)
            continue
        if len(needle) >= 4 and needle in c_norm:
            best = max(best, 155)
            continue
        needle_parts = [p for p in needle.split() if len(p) >= 2]
        if len(needle_parts) >= 2 and all(part in c_norm for part in needle_parts):
            best = max(best, 140)
    return best


def _find_contact(recipient_name: str) -> dict | None:
    stems = _turkish_name_stems(recipient_name)
    if not stems:
        return None

    best_match = None
    best_score = 0
    for entry in _contact_candidates():
        # Numarası olmayan bozuk kayıtları ele
        if not _extract_entry_phone(entry):
            continue
        names = [entry.get("display_name", ""), entry.get("_key", "")]
        aliases = entry.get("aliases", [])
        if isinstance(aliases, list):
            names.extend(str(alias) for alias in aliases if len(str(alias).strip()) >= 3)
        elif aliases and len(str(aliases).strip()) >= 3:
            names.append(str(aliases))

        for idx, stem in enumerate(stems):
            # Orijinal forma çok küçük öncelik ver (+5), ek kırpılmış gövde de tam eşleşebilsin
            bonus = 5 if idx == 0 else 0
            for name in names:
                score = _match_score(stem, name)
                if score > 0:
                    total = score + bonus
                    if total > best_score:
                        best_score = total
                        best_match = entry

    # Zayıf/alakasız eşleşmeleri reddet
    return best_match if best_score >= 140 else None


def save_whatsapp_contact(display_name: str, phone_number: str, aliases: str = "") -> str:
    if not display_name or not display_name.strip():
        return "Kişi adı boş olamaz."

    try:
        normalized_phone = _normalize_phone(phone_number)
    except ValueError as exc:
        return str(exc)

    alias_list = []
    if aliases and aliases.strip():
        alias_list = [part.strip() for part in aliases.split(",") if part.strip()]

    key = _contact_key(display_name)
    update_memory(
        {
            "whatsapp_contacts": {
                key: {
                    "value": f"+{normalized_phone}",
                    "display_name": display_name.strip(),
                    "aliases": alias_list,
                }
            }
        }
    )

    if alias_list:
        return f"{display_name.strip()} WhatsApp kişilerine kaydedildi. Takma adlar: {', '.join(alias_list)}"
    return f"{display_name.strip()} WhatsApp kişilerine kaydedildi."


def _copy_to_clipboard(text: str) -> None:
    if HAS_PYPERCLIP:
        pyperclip.copy(text)
        return
    # PowerShell fallback
    safe = text.replace("'", "`'")
    subprocess.run(
        ["powershell", "-Command", f"Set-Clipboard -Value '{safe}'"],
        check=True, timeout=5,
    )


def _open_url(url: str) -> None:
    webbrowser.open(url)


def _open_whatsapp_desktop_via_scheme(phone_number: str, message: str, include_text: bool = True) -> tuple[bool, str]:
    if include_text and message.strip():
        url = f"whatsapp://send?phone={phone_number}&text={urllib.parse.quote(message.strip())}"
    else:
        url = f"whatsapp://send?phone={phone_number}"
    try:
        if os.name == "nt":
            os.startfile(url)  # type: ignore[attr-defined]
        else:
            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", url])
    except Exception:
        try:
            if os.name == "nt":
                subprocess.run(["cmd", "/c", "start", "", url], timeout=10)
            else:
                webbrowser.open(url)
        except Exception as exc:
            return False, f"WhatsApp Desktop açılamadı: {exc}"
    return True, "WhatsApp Desktop sohbeti açıldı."


def _open_whatsapp_web(phone_number: str, message: str, include_text: bool = True) -> tuple[bool, str]:
    if include_text and message.strip():
        url = f"https://web.whatsapp.com/send?phone={phone_number}&text={urllib.parse.quote(message.strip())}"
    else:
        url = f"https://web.whatsapp.com/send?phone={phone_number}"
    try:
        _open_url(url)
    except Exception as exc:
        return False, f"WhatsApp Web açılamadı: {exc}"
    return True, "web tarayıcı"


def _focus_whatsapp_window() -> None:
    """WhatsApp Desktop penceresini öne getirmeye çalışır (best-effort, pygetwindow)."""
    try:
        import pygetwindow as gw  # pyautogui ile birlikte gelir
    except Exception:
        return
    try:
        for win in gw.getAllWindows():
            if "whatsapp" in (win.title or "").lower():
                try:
                    if win.isMinimized:
                        win.restore()
                except Exception:
                    pass
                try:
                    win.activate()
                except Exception:
                    pass
                break
    except Exception:
        pass


def _type_and_send(message: str, load_delay: float) -> tuple[bool, str]:
    """
    Sohbet açıldıktan sonra mesajı panodan yapıştırıp gönderir.
    URL ön-doldurmasına güvenmez: pencereyi öne getirir, metni Ctrl+V ile yazar,
    sonra Enter'a basar. Bu yüzden çağırmadan önce sohbet 'text' olmadan açılmalı.
    """
    if not HAS_PYAUTOGUI:
        return False, "pyautogui kurulu değil — otomatik gönderim yapılamadı."
    try:
        time.sleep(load_delay)          # pencere + sohbet yüklensin
        _focus_whatsapp_window()
        time.sleep(0.6)
        _copy_to_clipboard(message.strip())
        time.sleep(0.3)
        pyautogui.hotkey("ctrl", "v")   # mesajı mesaj kutusuna yapıştır
        time.sleep(0.5)
        pyautogui.press("enter")        # gönder
        return True, "ok"
    except Exception as exc:
        return False, str(exc)


def _search_and_send_whatsapp_desktop_by_name(
    recipient_query: str,
    message: str,
    send_now: bool = False,
) -> tuple[bool, str]:
    """
    Telefon rehberinde numarası bulunmayan ancak WhatsApp içinde kayıtlı olan kişi veya
    grupları ('(G)AGALAR', 'M Mekmühder Sohbet' vb.) doğrudan WhatsApp Desktop arama
    kutusunda ('Aratın veya yeni sohbet başlatın') aratarak açar ve mesajı yazar/gönderir.
    """
    if not HAS_PYAUTOGUI:
        return False, "pyautogui kurulu olmadığı için WhatsApp içi isim araması yapılamadı."

    stems = _turkish_name_stems(recipient_query)
    # Aramada en temiz gövdeyi kullan (ör. 'Agalara' -> 'agalar', '(G)AGALAR' -> '(G)AGALAR')
    raw_clean = re.sub(
        r"\s+(?:kişisine|kisisine|kişiye|kisiye|grubuna|gruba)$",
        "",
        (recipient_query or "").strip(),
        flags=re.IGNORECASE,
    ).strip()
    # Eğer kullanıcı ekli söylediyse ('Agalara') kök halini ('Agalar') arat ki '(G)AGALAR' anında çıksın
    search_term = raw_clean
    if len(stems) >= 2 and _normalize_lookup(raw_clean) == stems[0] and len(stems[1]) >= 3:
        search_term = stems[1]

    if not search_term:
        return False, "Aranacak kişi/grup adı boş."

    # WhatsApp Desktop'un zaten açık olup olmadığını kontrol et (açıksa bekleme çok daha kısa)
    already_open = False
    try:
        import pygetwindow as gw
        already_open = any("whatsapp" in (w.title or "").lower() for w in gw.getAllWindows())
    except Exception:
        pass

    try:
        if os.name == "nt":
            os.startfile("whatsapp://")  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", "whatsapp://"])
        else:
            subprocess.Popen(["xdg-open", "whatsapp://"])
    except Exception as exc:
        return False, f"WhatsApp Desktop başlatılamadı: {exc}"

    try:
        time.sleep(1.6 if already_open else DESKTOP_LOAD_DELAY)
        _focus_whatsapp_window()
        time.sleep(0.45)

        # WhatsApp Desktop arama çubuğuna odaklan (Ctrl+F), eski aramayı temizle ve kayıtlı adı yapıştır
        pyautogui.hotkey("ctrl", "f")
        time.sleep(0.35)
        pyautogui.hotkey("ctrl", "a")
        time.sleep(0.1)
        pyautogui.press("backspace")
        time.sleep(0.15)
        _copy_to_clipboard(search_term)
        time.sleep(0.15)
        pyautogui.hotkey("ctrl", "v")
        time.sleep(1.05)  # Arama sonuçlarının filtrelenmesini bekle

        # İlk eşleşen kişi/grubu seçip sohbeti aç
        pyautogui.press("down")
        time.sleep(0.25)
        pyautogui.press("enter")
        time.sleep(0.65)

        # Mesajı sohbet kutusuna yapıştır
        _copy_to_clipboard(message.strip())
        time.sleep(0.2)
        pyautogui.hotkey("ctrl", "v")
        time.sleep(0.35)
        if send_now:
            pyautogui.press("enter")
            return True, f"WhatsApp'ta '{search_term}' aratılıp eşleşen sohbete mesaj gönderildi."
        return True, f"WhatsApp'ta '{search_term}' sohbeti açıldı ve mesaj kutusuna yazıldı (göndermek için Enter'a basabilirsin)."
    except Exception as exc:
        return False, f"WhatsApp içi arama sırasında hata oluştu: {exc}"


def send_whatsapp_message(
    message: str,
    phone_number: str = "",
    recipient_name: str = "",
    send_now: bool = False,
    app_target: str = "auto",
) -> str:
    if not message or not message.strip():
        return "Mesaj boş olamaz."

    app_target = (app_target or "auto").strip().lower()
    if app_target not in {"auto", "desktop", "web"}:
        app_target = "auto"

    normalized_phone = ""
    if phone_number and phone_number.strip():
        try:
            normalized_phone = _normalize_phone(phone_number)
        except ValueError as exc:
            return str(exc)

    resolved_name = recipient_name.strip() if recipient_name else ""
    contact = _find_contact(resolved_name) if (resolved_name and not normalized_phone) else None

    if contact and not normalized_phone:
        stored_phone = _extract_entry_phone(contact)
        try:
            normalized_phone = _normalize_phone(stored_phone)
        except ValueError:
            normalized_phone = ""
        resolved_name = str(contact.get("display_name", resolved_name)).strip() or resolved_name
        contact_source = contact.get("_source", "")
    else:
        contact_source = ""

    # Numara rehberde yoksa bile (örn. '(G)AGALAR' gibi WhatsApp grubu veya yalnızca WhatsApp'ta kayıtlı kişi)
    # doğrudan WhatsApp Desktop arama çubuğundan kayıtlı adıyla bulup gönder!
    if not normalized_phone and resolved_name and app_target in {"auto", "desktop"}:
        ok_search, detail_search = _search_and_send_whatsapp_desktop_by_name(
            resolved_name, message, send_now=send_now
        )
        if ok_search:
            return detail_search

    if app_target in {"auto", "desktop"}:
        if normalized_phone:
            source_note = " (rehberden bulundu)" if contact_source == "phone_book" else ""
            label = resolved_name or f"+{normalized_phone}"
            # send_now + pyautogui varsa: metni biz panodan yazıp göndereceğiz,
            # bu yüzden URL'ye 'text' koyma (çift metin olmasın). Aksi halde URL ile ön-doldur.
            include_text = not (send_now and HAS_PYAUTOGUI)
            ok, detail = _open_whatsapp_desktop_via_scheme(
                normalized_phone, message, include_text=include_text
            )
            if ok:
                if not send_now:
                    return f"WhatsApp Desktop içinde {label}{source_note} için taslak mesaj açıldı."
                ok_send, send_detail = _type_and_send(message, DESKTOP_LOAD_DELAY)
                if ok_send:
                    return f"WhatsApp Desktop üzerinden {label}{source_note} kişisine mesaj gönderildi."
                return (
                    f"WhatsApp Desktop sohbeti açıldı ama otomatik gönderim yapılamadı: {send_detail}. "
                    "Mesaj kutusuna gelip Enter'a basman yeterli."
                )
            if app_target == "desktop":
                return f"WhatsApp Desktop açılırken hata oldu: {detail}"

    if not normalized_phone:
        if resolved_name:
            return (
                f"'{resolved_name}' için kayıtlı bir telefon numarası bulamadım. "
                "İstersen önce kişiyi numarasıyla kaydet."
            )
        return "WhatsApp mesajı için kişi adı veya telefon numarası gerekli."

    source_note = " (rehberden bulundu)" if contact_source == "phone_book" else ""
    label = resolved_name or f"+{normalized_phone}"

    # Web'de metni URL ön-doldurması güvenilir taşır; gönderim için sadece Enter gerekir.
    ok, detail = _open_whatsapp_web(normalized_phone, message, include_text=True)
    if not ok:
        return detail

    if not send_now:
        return (
            f"WhatsApp Web {label}{source_note} için tarayıcıda açıldı. "
            "Göndermek için Enter'a bas."
        )

    if not HAS_PYAUTOGUI:
        return (
            f"WhatsApp Web {label}{source_note} için açıldı ve mesaj hazır. "
            "Otomatik gönderim için pyautogui gerekli; Enter'a basarak gönderebilirsin."
        )

    try:
        time.sleep(WEB_LOAD_DELAY)   # sayfa + sohbet yüklensin (giriş yapılmış olmalı)
        pyautogui.press("enter")
        return f"WhatsApp Web üzerinden {label}{source_note} kişisine mesaj gönderildi."
    except Exception as exc:
        return (
            f"WhatsApp Web açıldı ama otomatik gönderim yapılamadı: {exc}. "
            "Enter'a basarak gönderebilirsin."
        )


# ── vCard (.vcf) rehber içe aktarma ──────────────────────────────────────────
# macOS sürümüyle aynı: telefon rehberini (.vcf) toplu olarak kalıcı belleğe alır.

def _unfold_vcf_lines(text: str) -> list[str]:
    unfolded = []
    for raw_line in text.splitlines():
        line = raw_line.rstrip("\r\n")
        if line.startswith((" ", "\t")) and unfolded:
            unfolded[-1] += line[1:]
        else:
            unfolded.append(line)
    return unfolded


def import_phone_book_from_vcf(vcf_path: str) -> str:
    source = Path(vcf_path).expanduser()
    if not source.exists():
        return f"Rehber dosyası bulunamadı: {source}"

    try:
        text = source.read_text(encoding="utf-8", errors="ignore")
    except Exception as exc:
        return f"Rehber dosyası okunamadı: {exc}"

    entries = {}
    current_lines = []
    imported = 0
    skipped = 0

    def _flush_card(lines: list[str]):
        nonlocal imported, skipped
        if not lines:
            return
        display_name = ""
        aliases = []
        numbers = []
        for line in lines:
            upper = line.upper()
            if upper.startswith("FN:"):
                display_name = line.split(":", 1)[1].strip()
            elif upper.startswith("N:") and not display_name:
                parts = [part.strip() for part in line.split(":", 1)[1].split(";") if part.strip()]
                if parts:
                    display_name = " ".join(reversed(parts[:2])).strip()
            elif "TEL" in upper and ":" in line:
                number = line.split(":", 1)[1].strip()
                if number:
                    numbers.append(number)

        if not display_name or not numbers:
            skipped += 1
            return

        normalized_numbers = []
        for raw_number in numbers:
            try:
                normalized_numbers.append("+" + _normalize_phone(raw_number))
            except ValueError:
                continue
        if not normalized_numbers:
            skipped += 1
            return

        if " " in display_name:
            aliases.extend(part for part in display_name.split() if len(part) > 1)
        key = _contact_key(display_name)
        entries[key] = {
            "display_name": display_name,
            "value": normalized_numbers[0],
            "numbers": normalized_numbers,
            "aliases": sorted({alias for alias in aliases if _normalize_lookup(alias) != _normalize_lookup(display_name)}),
            "source": "vcf_import",
        }
        imported += 1

    for line in _unfold_vcf_lines(text):
        if line.upper() == "BEGIN:VCARD":
            current_lines = []
        elif line.upper() == "END:VCARD":
            _flush_card(current_lines)
            current_lines = []
        else:
            current_lines.append(line)

    phone_book = _load_phone_book()
    phone_book.update(entries)
    _save_phone_book(phone_book)
    return f"{imported} rehber kişisi içe aktarıldı, {skipped} kayıt atlandı."
