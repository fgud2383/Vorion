"""
V.O.R.I.O.N — Ders Anlatma, Özet Çıkarma, Dosya Kitaplığı, Not Defterleri ve Sohbet Geçmişi

Hem bilgisayardan hem telefondan yüklenen PDF, fotoğraf (el yazısı/kitap),
.docx, .txt, .md ve kod dosyalarını Gemini 2.5 Flash ile analiz eder:
  - Özet Çıkar (yapılandırılmış sınav odaklı Türkçe özet)
  - Ders Anlat (adım adım öğretmen modu + çözümlü örnek)
  - Quiz / Test Üret (5 soruluk cevap anahtarlı deneme)
  - Belge Hakkında Soru-Cevap
"""

from __future__ import annotations

import json
import mimetypes
import time
import uuid
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from google import genai
from google.genai import types

from app_config import get_app_config_value
from paths import data_path

STUDY_DIR = data_path("study")
FILES_DIR = STUDY_DIR / "files"
META_FILE = STUDY_DIR / "library.json"
CHATS_FILE = STUDY_DIR / "chats.json"

STUDY_MODELS = (
    "models/gemini-2.5-flash",
    "models/gemini-2.5-flash-lite",
)

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
TEXT_EXTS = {
    ".txt", ".md", ".py", ".js", ".ts", ".html", ".css",
    ".json", ".csv", ".c", ".cpp", ".h", ".java", ".sql", ".log",
}
MAX_UPLOAD_BYTES = 18 * 1024 * 1024  # 18 MB


def _ensure_dirs():
    STUDY_DIR.mkdir(parents=True, exist_ok=True)
    FILES_DIR.mkdir(parents=True, exist_ok=True)


def _load_meta() -> dict:
    _ensure_dirs()
    default = {
        "notebooks": [
            {"id": "default", "title": "Genel Not Defteri", "created_at": time.strftime("%d.%m.%Y")},
        ],
        "files": [],
    }
    try:
        if META_FILE.exists():
            raw = json.loads(META_FILE.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                raw.setdefault("notebooks", default["notebooks"])
                raw.setdefault("files", [])
                if not any(n.get("id") == "default" for n in raw["notebooks"]):
                    raw["notebooks"].insert(0, default["notebooks"][0])
                return raw
    except Exception:
        pass
    return default


def _save_meta(meta: dict):
    _ensure_dirs()
    META_FILE.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")


# ── Not Defterleri ───────────────────────────────────────────────────────────
def list_notebooks() -> list[dict]:
    meta = _load_meta()
    counts: dict[str, int] = {}
    for f in meta["files"]:
        nb = f.get("notebook_id", "default")
        counts[nb] = counts.get(nb, 0) + 1
    out = []
    for nb in meta["notebooks"]:
        item = dict(nb)
        item["file_count"] = counts.get(nb["id"], 0)
        out.append(item)
    return out


def create_notebook(title: str) -> dict:
    clean = (title or "").strip()[:60]
    if not clean:
        clean = f"Not Defteri {time.strftime('%H:%M')}"
    meta = _load_meta()
    nb = {
        "id": "nb-" + uuid.uuid4().hex[:8],
        "title": clean,
        "created_at": time.strftime("%d.%m.%Y"),
    }
    meta["notebooks"].append(nb)
    _save_meta(meta)
    return nb


def delete_notebook(nb_id: str) -> bool:
    if nb_id == "default":
        return False
    meta = _load_meta()
    meta["notebooks"] = [n for n in meta["notebooks"] if n.get("id") != nb_id]
    for f in meta["files"]:
        if f.get("notebook_id") == nb_id:
            f["notebook_id"] = "default"
    _save_meta(meta)
    return True


# ── Dosya Kitaplığı ──────────────────────────────────────────────────────────
def save_uploaded_file(filename: str, raw_bytes: bytes, notebook_id: str = "default") -> dict:
    _ensure_dirs()
    if len(raw_bytes) > MAX_UPLOAD_BYTES:
        raise ValueError("Dosya boyutu 18 MB sınırını aşıyor.")
    safe_name = Path(filename or "belge.txt").name
    ext = Path(safe_name).suffix.lower() or ".bin"
    fid = "f-" + uuid.uuid4().hex[:10]
    stored_name = f"{fid}{ext}"
    dest = FILES_DIR / stored_name
    dest.write_bytes(raw_bytes)

    mime, _ = mimetypes.guess_type(safe_name)
    if not mime:
        mime = "application/pdf" if ext == ".pdf" else "text/plain"

    entry = {
        "id": fid,
        "name": safe_name,
        "stored_name": stored_name,
        "ext": ext,
        "mime": mime,
        "size": len(raw_bytes),
        "is_image": ext in IMAGE_EXTS,
        "notebook_id": notebook_id or "default",
        "uploaded_at": time.strftime("%d.%m.%Y %H:%M"),
        "last_summary": "",
    }
    meta = _load_meta()
    meta["files"].insert(0, entry)
    _save_meta(meta)
    return entry


def list_files(notebook_id: str | None = None, only_images: bool = False) -> list[dict]:
    meta = _load_meta()
    out = []
    for f in meta["files"]:
        if notebook_id and notebook_id != "all" and f.get("notebook_id") != notebook_id:
            continue
        if only_images and not f.get("is_image"):
            continue
        out.append(f)
    return out


def get_file_record(file_id: str) -> tuple[dict | None, Path | None]:
    meta = _load_meta()
    for f in meta["files"]:
        if f.get("id") == file_id:
            p = FILES_DIR / f["stored_name"]
            return f, p if p.exists() else None
    return None, None


def delete_file(file_id: str) -> bool:
    meta = _load_meta()
    target = None
    kept = []
    for f in meta["files"]:
        if f.get("id") == file_id:
            target = f
        else:
            kept.append(f)
    if not target:
        return False
    meta["files"] = kept
    _save_meta(meta)
    try:
        p = FILES_DIR / target["stored_name"]
        if p.exists():
            p.unlink()
    except Exception:
        pass
    return True


# ── Sohbet Geçmişi ───────────────────────────────────────────────────────────
def _load_chats() -> list[dict]:
    _ensure_dirs()
    try:
        if CHATS_FILE.exists():
            raw = json.loads(CHATS_FILE.read_text(encoding="utf-8"))
            if isinstance(raw, list):
                return raw
    except Exception:
        pass
    return []


def _save_chats(chats: list[dict]):
    _ensure_dirs()
    CHATS_FILE.write_text(json.dumps(chats[:40], ensure_ascii=False, indent=2), encoding="utf-8")


def list_chats() -> list[dict]:
    return [
        {"id": c["id"], "title": c["title"], "updated_at": c.get("updated_at", ""), "count": len(c.get("messages", []))}
        for c in _load_chats()
    ]


def create_chat(title: str = "Yeni Sohbet") -> dict:
    chats = _load_chats()
    c = {
        "id": "chat-" + uuid.uuid4().hex[:8],
        "title": (title or "Yeni Sohbet").strip()[:54],
        "updated_at": time.strftime("%d.%m %H:%M"),
        "file_ids": [],
        "messages": [],
    }
    chats.insert(0, c)
    _save_chats(chats)
    return c


def attach_file_to_chat(chat_id: str, file_id: str) -> bool:
    if not chat_id or not file_id:
        return False
    chats = _load_chats()
    for c in chats:
        if c.get("id") == chat_id:
            fids = list(c.get("file_ids") or [])
            if file_id not in fids:
                fids.append(file_id)
                c["file_ids"] = fids
                _save_chats(chats)
            return True
    return False


def detach_file_from_chat(chat_id: str, file_id: str) -> bool:
    if not chat_id or not file_id:
        return False
    chats = _load_chats()
    for c in chats:
        if c.get("id") == chat_id:
            fids = [x for x in (c.get("file_ids") or []) if x != file_id]
            c["file_ids"] = fids
            _save_chats(chats)
            return True
    return False


def get_chat_file_ids(chat_id: str) -> list[str]:
    ch = get_chat(chat_id)
    if not ch:
        return []
    return list(ch.get("file_ids") or [])


def get_chat(chat_id: str) -> dict | None:
    for c in _load_chats():
        if c.get("id") == chat_id:
            return c
    return None


def append_chat_message(chat_id: str, sender: str, text: str) -> dict:
    chats = _load_chats()
    target = None
    for c in chats:
        if c.get("id") == chat_id:
            target = c
            break
    if target is None:
        target = {
            "id": chat_id or ("chat-" + uuid.uuid4().hex[:8]),
            "title": (text[:44] + ("..." if len(text) > 44 else "")) if sender == "user" else "Yeni Sohbet",
            "updated_at": time.strftime("%d.%m %H:%M"),
            "messages": [],
        }
        chats.insert(0, target)
    if target["title"] == "Yeni Sohbet" and sender == "user" and text.strip():
        clean = " ".join(text.strip().split())
        target["title"] = clean[:44] + ("..." if len(clean) > 44 else "")
    target["updated_at"] = time.strftime("%d.%m %H:%M")
    target.setdefault("messages", []).append({
        "sender": sender,
        "text": text,
        "ts": time.strftime("%H:%M"),
    })
    target["messages"] = target["messages"][-80:]
    _save_chats(chats)
    return target


# ── Dosya İçeriğini Gemini Part'a Çevirme ────────────────────────────────────
def _extract_docx_text(path: Path) -> str:
    try:
        with zipfile.ZipFile(path) as zf:
            xml_bytes = zf.read("word/document.xml")
        root = ET.fromstring(xml_bytes)
        texts = [el.text for el in root.iter() if el.tag.endswith("}t") and el.text]
        return " ".join(texts)
    except Exception:
        return ""


def _extract_pdf_text(file_path: Path, max_chars: int = 45000) -> str:
    """pypdf ile PDF sayfalarından temiz metin çıkarır (uzun PDF'lerde token sınırını korur)."""
    try:
        from pypdf import PdfReader
        reader = PdfReader(str(file_path))
        chunks: list[str] = []
        total = 0
        for idx, page in enumerate(reader.pages, start=1):
            try:
                t = (page.extract_text() or "").strip()
            except Exception:
                t = ""
            if not t:
                continue
            seg = f"--- Sayfa {idx} ---\n{t}\n"
            if total + len(seg) > max_chars:
                rem = max_chars - total
                if rem > 120:
                    chunks.append(seg[:rem] + "\n[...kısaltıldı...]")
                break
            chunks.append(seg)
            total += len(seg)
        return "\n".join(chunks).strip()
    except Exception:
        return ""


def _render_scanned_pdf_pages(file_path: Path, max_pages: int = 10, max_width: int = 1400) -> list[bytes]:
    """Taranmış (görsel) PDF sayfalarını pypdfium2 ile JPEG karelerine dönüştürür."""
    images: list[bytes] = []
    try:
        import io as _io
        import pypdfium2 as pdfium  # type: ignore
        from PIL import Image
        pdf = pdfium.PdfDocument(str(file_path))
        total = min(len(pdf), max_pages)
        for i in range(total):
            page = pdf[i]
            bmp = page.render(scale=1.6)
            pil_img = bmp.to_pil()
            if pil_img.width > max_width:
                ratio = max_width / float(pil_img.width)
                pil_img = pil_img.resize((max_width, max(1, int(pil_img.height * ratio))), Image.Resampling.BILINEAR)
            buf = _io.BytesIO()
            pil_img.convert("RGB").save(buf, format="JPEG", quality=78, optimize=True)
            images.append(buf.getvalue())
            page.close()
        pdf.close()
    except Exception:
        pass
    return images


def _run_local_ocr_on_images(jpg_list: list[bytes]) -> str:
    """Varsa RapidOCR veya Tesseract ile yerel OCR çalıştırır; yoksa boş döner."""
    if not jpg_list:
        return ""
    # 1. RapidOCR (ONNX, hafif & hızlı)
    try:
        from rapidocr_onnxruntime import RapidOCR  # type: ignore
        engine = RapidOCR()
        parts: list[str] = []
        for idx, jpg in enumerate(jpg_list, start=1):
            res, _ = engine(jpg)
            if res:
                txt = "\n".join(str(item[1]) for item in res if len(item) > 1 and item[1])
                if txt.strip():
                    parts.append(f"--- Sayfa {idx} (OCR) ---\n{txt.strip()}")
        if parts:
            return "\n\n".join(parts)
    except Exception:
        pass
    # 2. Tesseract (pytesseract)
    try:
        import io as _io
        import pytesseract  # type: ignore
        from PIL import Image
        parts = []
        for idx, jpg in enumerate(jpg_list, start=1):
            im = Image.open(_io.BytesIO(jpg))
            txt = pytesseract.image_to_string(im, lang="tur+eng").strip()
            if txt:
                parts.append(f"--- Sayfa {idx} (OCR) ---\n{txt}")
        if parts:
            return "\n\n".join(parts)
    except Exception:
        pass
    return ""


def _build_content_parts(file_rec: dict, file_path: Path) -> list:
    ext = file_rec.get("ext", "").lower()
    raw = file_path.read_bytes()
    if ext == ".pdf":
        extracted = _extract_pdf_text(file_path, max_chars=45000)
        if len(extracted) >= 60:
            return [types.Part.from_text(text=f"[PDF Belgesi: {file_rec['name']}]\n{extracted}")]
        # Taranmış (metin katmansız / fotoğraf) PDF -> sayfaları JPEG'e çevirip Yerel OCR veya Gemini Vision'a gönder
        rendered = _render_scanned_pdf_pages(file_path, max_pages=10)
        if rendered:
            ocr_txt = _run_local_ocr_on_images(rendered)
            if len(ocr_txt) >= 60:
                return [types.Part.from_text(text=f"[Taranmış PDF - OCR: {file_rec['name']}]\n{ocr_txt[:45000]}")]
            # Gemini Vision OCR: her sayfayı yüksek okunabilirlikli JPEG olarak gönder
            parts: list = [
                types.Part.from_text(
                    text=f"[Taranmış PDF Belgesi: {file_rec['name']} ({len(rendered)} sayfa görsel OCR)]"
                )
            ]
            for jpg in rendered:
                parts.append(types.Part.from_bytes(data=jpg, mime_type="image/jpeg"))
            return parts
        # Yedek: doğrudan binary PDF gönder (<= 14 MB)
        if len(raw) <= 14 * 1024 * 1024:
            return [types.Part.from_bytes(data=raw, mime_type="application/pdf")]
        return [types.Part.from_text(text=f"[PDF Belgesi: {file_rec['name']}] (Görsel ağırlıklı büyük PDF; metin okunamadı.)")]
    if ext in IMAGE_EXTS:
        mime = file_rec.get("mime") or "image/png"
        return [types.Part.from_bytes(data=raw, mime_type=mime)]
    if ext == ".docx":
        txt = _extract_docx_text(file_path)
        return [types.Part.from_text(text=f"[DOCX Belgesi: {file_rec['name']}]\n{txt[:45000]}")]
    # Metin / Markdown / Kod
    try:
        txt = raw.decode("utf-8", errors="replace")
    except Exception:
        txt = ""
    return [types.Part.from_text(text=f"[Dosya: {file_rec['name']}]\n{txt[:45000]}")]


def _study_prompt(mode: str, filename: str = "", question: str = "") -> str:
    header = f"Kaynak Belge/Not: {filename}\n" if filename else ""
    if mode == "summarize":
        return (
            "Sen V.O.R.I.O.N'un Türkiye'deki üniversite ve lise müfredatına hakim uzman Türkçe ders özetleme eğitmenisin.\n"
            f"{header}"
            "KURAL: Uzun, sıkıcı metin duvarları YAZMA. Öğrencinin 2 dakikada tüm konuyu kavrayıp sınavdan tam puan alacağı net, yüksek verimli bir çalışma kağıdı üret.\n"
            "Tam olarak şu yapıyı kullan:\n"
            "## 📌 Tek Bakışta Ana Fikir\n"
            "(En fazla 2-3 cümleyle konunun kalbini özetle.)\n\n"
            "## 🔑 Kritik Kavramlar ve Tanımlar\n"
            "(Her kavramı `- **Kavram:** 1 cümlelik net açıklama` şeklinde madde madde yaz.)\n\n"
            "## 📐 Formüller, Kod Kalıpları ve Kurallar\n"
            "(Belgede formül, algoritma, sözde kod veya kural varsa temiz kod blokları veya maddelerle göster; yoksa bu bölümü kısa tut.)\n\n"
            "## ⚠️ Sınavda Çıkabilecek 5 Kritik Nokta ve Tuzak\n"
            "(Hocaların en çok sorduğu karşılaştırmaları ve öğrencilerin sık yaptığı hataları numaralı listele.)\n"
            "Dil: Akıcı, net, gereksiz dolgusuz Türkçe."
        )
    if mode == "teach":
        return (
            "Sen V.O.R.I.O.N'un üniversite düzeyinde, Feynman ve Sokratik yöntemle öğreten en iyi Türkçe özel ders hocasısın.\n"
            f"{header}"
            "KESİN KURALLAR:\n"
            "- Yüzeysel özet geçme! Yüklenen PDF/notun içindeki GERÇEK kavramları, formülleri, tabloları ve örnekleri derinlemesine ama çok akıcı öğret.\n"
            "- Karmaşık cümleler yerine kısa, temiz paragraflar, madde işaretleri ve kod/formül blokları kullan.\n"
            "Tam olarak şu 5 bölümle anlat:\n\n"
            "## 🎯 1. Büyük Resim (Konunun Özü)\n"
            "(Konuyu 3-4 cümlede günlük hayattan akılda kalıcı bir benzetmeyle sezgisel olarak kavrat.)\n\n"
            "## 📘 2. Kapsamlı ve Adım Adım Konu Anlatımı\n"
            "(PDF'teki her ana alt başlığı sırayla `###` başlıklarıyla aç; tanım, çalışma mantığı, varsa doğruluk tablosu / formül ve neden önemli olduğunu net anlat.)\n\n"
            "## ✍️ 3. Çözümlü Sınav Örneği\n"
            "(Belgedeki konudan gerçek sınav düzeyinde 1 örnek soru yaz; Adım 1, Adım 2, Adım 3 şeklinde gerekçeli çöz.)\n\n"
            "## ⚠️ 4. Sık Yapılan Hatalar & Sınav Püf Noktaları\n"
            "(Hocaların en çok puan kırdığı 3 kritik tuzak ve hızlı hatırlama kuralı.)\n\n"
            "## ✅ 5. Kendini Dene (Mini Kontrol Sorusu)\n"
            "(1 kısa kavrama sorusu sor; cevabını hemen verme, 'Cevabını aşağıya yaz, birlikte kontrol edelim!' de.)"
        )
    if mode == "quiz":
        return (
            "Sen V.O.R.I.O.N'un sınav hazırlık uzmanısın.\n"
            f"{header}"
            "Görev: Belgedeki gerçek kavramlara, karşılaştırmalara ve uygulamalara dayalı 10 adet kaliteli çoktan seçmeli (A-B-C-D) soru hazırla.\n"
            "Ezber değil kavrama ölçen çeldiriciler kullan. En sonda '## ✅ Cevap Anahtarı ve Kısa Açıklamalar' bölümünü ekle."
        )
    q = (question or "Bu belgeyi açıkla ve özetle.").strip()
    return (
        "Sen V.O.R.I.O.N'un uzman Türkçe özel ders öğretmenisin.\n"
        f"{header}"
        f"Öğrencinin sorusu / isteği: {q}\n"
        "Kurallar:\n"
        "- Belgedeki/nottaki bilgilere dayanarak net, adım adım ve öğretici Türkçe yanıt ver.\n"
        "- Gerektiğinde `##` başlıklar, maddeler, kod/formül blokları ve kısa örnekler kullan.\n"
        "- Öğrenci test/quiz isterse kavrama ölçen kaliteli sorular üret.\n"
        "- Sonunda öğrenmeyi pekiştiren kısa bir ipucu veya sonraki adım önerisi ekle."
    )


def _call_gemini_study(contents: list, json_mode: bool = False) -> str:
    api_key = str(get_app_config_value("gemini_api_key", "") or "").strip()
    if not api_key:
        return "Gemini API anahtarı eksik — önce Ayarlar'dan API anahtarını gir."
    client = genai.Client(api_key=api_key)
    last_exc = None
    cfg_kwargs = {"temperature": 0.25 if json_mode else 0.35}
    if json_mode:
        cfg_kwargs["response_mime_type"] = "application/json"
    for model in STUDY_MODELS:
        try:
            resp = client.models.generate_content(
                model=model,
                contents=contents,
                config=types.GenerateContentConfig(**cfg_kwargs),
            )
            txt = str(getattr(resp, "text", "") or "").strip()
            if txt:
                return txt
        except Exception as exc:
            last_exc = exc
            continue
    return f"Analiz tamamlanamadı: {last_exc}"


def _extract_json_block(raw: str) -> dict | None:
    s = (raw or "").strip()
    if s.startswith("```"):
        lines = s.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        s = "\n".join(lines).strip()
    try:
        obj = json.loads(s)
        return obj if isinstance(obj, dict) else None
    except Exception:
        start = s.find("{")
        end = s.rfind("}")
        if start != -1 and end > start:
            try:
                obj = json.loads(s[start:end + 1])
                return obj if isinstance(obj, dict) else None
            except Exception:
                return None
    return None


def generate_interactive_quiz(
    file_id: str = "",
    text: str = "",
    count: int = 8,
    difficulty: str = "orta",
) -> dict:
    """V.O.R.I.O.N tıklanabilir interaktif quiz için yapısal JSON soru seti üretir."""
    n = max(3, min(15, int(count or 8)))
    parts: list = []
    title_hint = "Konu"
    if file_id:
        rec, path = get_file_record(file_id)
        if rec and path:
            parts.extend(_build_content_parts(rec, path))
            title_hint = rec["name"]
    if text and text.strip():
        parts.append(types.Part.from_text(text=f"[Kullanıcı Notu/Konusu]\n{text.strip()[:40000]}"))
        if title_hint == "Konu":
            title_hint = text.strip()[:42]
    if not parts:
        return {"ok": False, "error": "Quiz üretmek için önce bir dosya yükleyin veya konu yazın."}

    prompt = (
        f"Sen V.O.R.I.O.N'un Türkçe sınav hazırlık uzmanısın.\n"
        f"Aşağıdaki materyalden zorluk seviyesi '{difficulty}' olan, ezber yerine KAVRAMA ve UYGULAMA ölçen tam {n} adet çoktan seçmeli soru üret.\n"
        "SADECE geçerli JSON döndür, başka hiçbir açıklama ekleme. Şema:\n"
        "{\n"
        '  "title": "Kısa Konu Başlığı — İnteraktif Quiz",\n'
        '  "questions": [\n'
        "    {\n"
        '      "topic": "Alt konu adı (2-4 kelime)",\n'
        '      "question": "Net, anlaşılır Türkçe soru metni",\n'
        '      "options": ["Şık 1 metni (A) öneki koyma", "Şık 2", "Şık 3", "Şık 4"],\n'
        '      "correct_index": 0,\n'
        '      "explanation": "Doğru şıkkın neden doğru olduğunu ve temel kavramı 2 cümlede açıkla."\n'
        "    }\n"
        "  ]\n"
        "}\n"
        "Kurallar: Her soruda tam 4 şık olmalı, correct_index 0..3 arası tam sayı olmalı, çeldiriciler mantıklı olmalı."
    )
    raw = _call_gemini_study([types.Part.from_text(text=prompt)] + parts, json_mode=True)
    data = _extract_json_block(raw)
    if not data or not isinstance(data.get("questions"), list):
        return {"ok": False, "error": raw[:300] or "Quiz JSON üretilemedi."}

    valid_qs = []
    for q in data["questions"]:
        if not isinstance(q, dict):
            continue
        opts = q.get("options")
        ci = q.get("correct_index")
        qtxt = str(q.get("question") or "").strip()
        if qtxt and isinstance(opts, list) and len(opts) == 4 and isinstance(ci, int) and 0 <= ci <= 3:
            valid_qs.append({
                "topic": str(q.get("topic") or title_hint).strip()[:48],
                "question": qtxt,
                "options": [str(o).strip() for o in opts],
                "correct_index": ci,
                "explanation": str(q.get("explanation") or "Doğru seçenek budur.").strip(),
            })
    if not valid_qs:
        return {"ok": False, "error": "Geçerli soru üretilemedi."}
    return {
        "ok": True,
        "title": str(data.get("title") or f"{title_hint} — İnteraktif Quiz"),
        "questions": valid_qs,
    }


def generate_flashcards(file_id: str = "", text: str = "", count: int = 8) -> dict:
    """V.O.R.I.O.N tıkla-çevir bilgi kartları üretir."""
    n = max(4, min(16, int(count or 8)))
    parts: list = []
    title_hint = "Bilgi Kartları"
    if file_id:
        rec, path = get_file_record(file_id)
        if rec and path:
            parts.extend(_build_content_parts(rec, path))
            title_hint = rec["name"]
    if text and text.strip():
        parts.append(types.Part.from_text(text=f"[Kullanıcı Notu/Konusu]\n{text.strip()[:40000]}"))
    if not parts:
        return {"ok": False, "error": "Bilgi kartı üretmek için önce bir dosya yükleyin veya konu yazın."}

    prompt = (
        f"Sen V.O.R.I.O.N'un Türkçe eğitim tasarımcısısın.\n"
        f"Verilen materyaldeki en kritik kavramlar, formüller ve sınav noktaları için tam {n} adet akılda kalıcı bilgi kartı (flashcard) oluştur.\n"
        "SADECE geçerli JSON döndür. Şema:\n"
        "{\n"
        '  "title": "Konu — Bilgi Kartları",\n'
        '  "cards": [\n'
        '    {"front": "Kavram adı veya kısa soru", "back": "Net, 1-3 cümlelik cevap/tanım", "hint": "Akılda tutma ipucu"}\n'
        "  ]\n"
        "}"
    )
    raw = _call_gemini_study([types.Part.from_text(text=prompt)] + parts, json_mode=True)
    data = _extract_json_block(raw)
    if not data or not isinstance(data.get("cards"), list):
        return {"ok": False, "error": raw[:300] or "Bilgi kartı üretilemedi."}

    valid_cards = []
    for c in data["cards"]:
        if isinstance(c, dict) and str(c.get("front") or "").strip() and str(c.get("back") or "").strip():
            valid_cards.append({
                "front": str(c["front"]).strip(),
                "back": str(c["back"]).strip(),
                "hint": str(c.get("hint") or "").strip(),
            })
    if not valid_cards:
        return {"ok": False, "error": "Geçerli bilgi kartı üretilemedi."}
    return {
        "ok": True,
        "title": str(data.get("title") or title_hint),
        "cards": valid_cards,
    }


def analyze_study_file(file_id: str, mode: str = "summarize", question: str = "") -> str:
    rec, path = get_file_record(file_id)
    if not rec or not path:
        return "Dosya bulunamadı."
    parts = _build_content_parts(rec, path)
    prompt = _study_prompt(mode, filename=rec["name"], question=question)
    result = _call_gemini_study([types.Part.from_text(text=prompt)] + parts)

    if mode == "summarize" and result and not result.startswith("Analiz tamamlanamadı"):
        meta = _load_meta()
        for f in meta["files"]:
            if f.get("id") == file_id:
                f["last_summary"] = result[:4000]
                break
        _save_meta(meta)
    return result


def teach_or_summarize_text(text: str, mode: str = "summarize") -> str:
    clean = (text or "").strip()
    if not clean:
        return "Lütfen özetlenecek veya anlatılacak bir konu/not girin."
    prompt = _study_prompt(mode, filename="Kullanıcı Notu / Konusu", question=clean)
    return _call_gemini_study([
        types.Part.from_text(text=prompt),
        types.Part.from_text(text=clean[:45000]),
    ])
