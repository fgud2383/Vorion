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
        "messages": [],
    }
    chats.insert(0, c)
    _save_chats(chats)
    return c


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


def _build_content_parts(file_rec: dict, file_path: Path) -> list:
    ext = file_rec.get("ext", "").lower()
    raw = file_path.read_bytes()
    if ext == ".pdf":
        return [types.Part.from_bytes(data=raw, mime_type="application/pdf")]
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
    header = f"Dosya/Not: {filename}\n" if filename else ""
    if mode == "summarize":
        return (
            "Sen V.O.R.I.O.N'un uzman Türkçe ders ve özet asistanısın.\n"
            f"{header}"
            "Görev: Aşağıdaki notu / belgeyi öğrenciler için son derece net, düzenli ve akılda kalıcı şekilde ÖZETLE.\n"
            "Şu başlıkları kullan:\n"
            "📌 ANA FİKİR (2-3 cümle)\n"
            "📝 ÖNEMLİ KAVRAMLAR & MADDELER (en kritik bilgiler, madde madde)\n"
            "📐 FORMÜLLER / KURALLAR (varsa açıkla)\n"
            "🎯 SINAVDA ÇIKABİLECEK 3 KRİTİK NOKTA\n"
            "Gereksiz uzatma yapma, Türkçe ve anlaşılır yaz."
        )
    if mode == "teach":
        return (
            "Sen V.O.R.I.O.N'un sabırlı, anlaşılır ve etkili Türkçe öğretmenisin.\n"
            f"{header}"
            "Görev: Bu konuyu hiç bilmeyen bir öğrenciye öğretir gibi ADIM ADIM DERS ANLAT.\n"
            "Şu yapıyı izle:\n"
            "1️⃣ Basit Giriş & Günlük Hayattan Benzetme\n"
            "2️⃣ Adım Adım Konu Anlatımı (alt başlıklarla)\n"
            "3️⃣ Çözümlü Örnek Soru\n"
            "4️⃣ Kendini Dene (1 kısa pekiştirme sorusu)\n"
            "Açık, akıcı ve motive edici Türkçe kullan."
        )
    if mode == "quiz":
        return (
            "Sen V.O.R.I.O.N'un sınav hazırlık asistanısın.\n"
            f"{header}"
            "Görev: Bu içeriğe göre 5 adet çoktan seçmeli (A-B-C-D) sınav sorusu hazırla.\n"
            "Soruların en altında '✅ CEVAP ANAHTARI VE KISA AÇIKLAMALAR' bölümünü ekle.\n"
            "Tamamen Türkçe ve net yaz."
        )
    q = (question or "Bu belgeyi açıkla ve özetle.").strip()
    return (
        "Sen V.O.R.I.O.N'un uzman ders ve belge analiz asistanısın.\n"
        f"{header}"
        f"Kullanıcının sorusu: {q}\n"
        "Cevabı belgedeki/nottaki bilgilere dayanarak net, öğretici ve Türkçe ver."
    )


def _call_gemini_study(contents: list) -> str:
    api_key = str(get_app_config_value("gemini_api_key", "") or "").strip()
    if not api_key:
        return "Gemini API anahtarı eksik — önce Ayarlar'dan API anahtarını gir."
    client = genai.Client(api_key=api_key)
    last_exc = None
    for model in STUDY_MODELS:
        try:
            resp = client.models.generate_content(
                model=model,
                contents=contents,
                config=types.GenerateContentConfig(temperature=0.3),
            )
            txt = str(getattr(resp, "text", "") or "").strip()
            if txt:
                return txt
        except Exception as exc:
            last_exc = exc
            continue
    return f"Analiz tamamlanamadı: {last_exc}"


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
