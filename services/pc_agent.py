"""
V.O.R.I.O.N — Çok Adımlı PC Ajanı / Makro Planlayıcı (v2.5.0)
Çok adımlı görevleri planlar, kullanıcı onayına sunar ve yalnızca güvenli
allowlist eylemleriyle (Kullanıcı klasörleri içinde, silme/shell olmadan) yürütür.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import webbrowser
from pathlib import Path
from typing import Any

from services.gemini_extended import gemini_chat_extended
from services.url_analyzer import is_safe_public_url

ALLOWED_ACTIONS = {
    "list_dir",
    "move_files",
    "copy_files",
    "make_dir",
    "summarize_file",
    "open_url",
    "open_folder",
    "index_folder_rag",
}


def _allowed_roots() -> list[Path]:
    home = Path.home().resolve()
    roots = [
        (home / "Downloads").resolve(),
        (home / "Documents").resolve(),
        (home / "Desktop").resolve(),
    ]
    return roots


def _resolve_safe_path(raw_path: str, extra_roots: list[Path] | None = None) -> tuple[Path | None, str]:
    raw = str(raw_path or "").strip()
    if not raw:
        return None, "Yol boş olamaz."

    home = Path.home().resolve()
    low = raw.lower()
    alias_map = {
        "downloads": home / "Downloads",
        "indirilenler": home / "Downloads",
        "documents": home / "Documents",
        "belgeler": home / "Documents",
        "desktop": home / "Desktop",
        "masaüstü": home / "Desktop",
        "masaustu": home / "Desktop",
    }
    first_seg = re.split(r"[/\\]", raw, maxsplit=1)[0].lower()
    if first_seg in alias_map:
        rest = raw[len(first_seg):].lstrip("/\\")
        candidate = (alias_map[first_seg] / rest).resolve() if rest else alias_map[first_seg].resolve()
    else:
        p = Path(os.path.expanduser(raw))
        candidate = (p if p.is_absolute() else (home / "Downloads" / p)).resolve()

    roots = list(extra_roots or _allowed_roots())
    for root in roots:
        r = root.resolve()
        if candidate == r or r in candidate.parents:
            return candidate, ""
    return None, "Güvenlik engeli: Yalnızca İndirilenler, Belgeler ve Masaüstü içindeki yollara izin verilir."


def _heuristic_plan(goal: str) -> list[dict[str, Any]]:
    low = (goal or "").lower()
    steps: list[dict[str, Any]] = []
    idx = 1

    ext_match = re.search(r"\b(pdf|png|jpg|jpeg|docx|txt|zip|mp3|mp4)\b", low)
    pattern = f"*.{ext_match.group(1)}" if ext_match else "*"

    folder_match = re.search(r"['\"]([^'\"]{2,40})['\"]\s*klasör", goal or "", re.IGNORECASE)
    target_sub = folder_match.group(1).strip() if folder_match else "Düzenlenenler"

    if any(k in low for k in ("taşı", "tasi", "move")):
        src = "Downloads" if any(k in low for k in ("indirilen", "download")) else "Desktop"
        dst = f"Documents/{target_sub}" if "belge" in low else f"Downloads/{target_sub}"
        steps.append({
            "id": idx, "action": "make_dir", "params": {"path": dst},
            "description": f"Hedef klasörü hazırla: {dst}",
        })
        idx += 1
        steps.append({
            "id": idx, "action": "move_files", "params": {"src": src, "dst": dst, "pattern": pattern},
            "description": f"{src} içindeki '{pattern}' dosyalarını {dst} klasörüne taşı",
        })
        idx += 1

    if any(k in low for k in ("kopyala", "copy")) and not steps:
        src = "Downloads"
        dst = f"Documents/{target_sub}"
        steps.append({
            "id": idx, "action": "make_dir", "params": {"path": dst},
            "description": f"Hedef klasörü hazırla: {dst}",
        })
        idx += 1
        steps.append({
            "id": idx, "action": "copy_files", "params": {"src": src, "dst": dst, "pattern": pattern},
            "description": f"{src} içindeki '{pattern}' dosyalarını {dst} klasörüne kopyala",
        })
        idx += 1

    if any(k in low for k in ("özet", "ozet", "summarize")):
        folder = steps[-1]["params"].get("dst", "Downloads") if steps else "Downloads"
        steps.append({
            "id": idx, "action": "summarize_file", "params": {"folder": folder, "pattern": pattern, "latest": True},
            "description": f"{folder} içindeki en güncel '{pattern}' dosyasını özetle",
        })
        idx += 1

    if any(k in low for k in ("indeks", "rag", "bilgi bankası")):
        folder = steps[-1]["params"].get("dst", "Documents") if steps else "Documents"
        steps.append({
            "id": idx, "action": "index_folder_rag", "params": {"path": folder},
            "description": f"{folder} klasörünü Yerel Bilgi Bankası'na (RAG) ekle",
        })
        idx += 1

    if not steps:
        steps.append({
            "id": 1, "action": "list_dir", "params": {"path": "Downloads", "pattern": pattern},
            "description": f"İndirilenler klasöründeki '{pattern}' dosyalarını listele",
        })
    return steps


def plan(goal: str) -> dict[str, Any]:
    """Kullanıcının hedefini güvenli allowlist adımlarına böler."""
    clean = (goal or "").strip()
    if not clean:
        return {"ok": False, "steps": [], "error": "Görev hedefi boş olamaz."}

    prompt = (
        "Kullanıcının bilgisayar görevini yalnızca aşağıdaki izinli eylemlerden oluşan "
        "kısa bir JSON dizisine dönüştür. Silme veya kabuk komutu ASLA ekleme.\n"
        f"İzinli eylemler: {', '.join(sorted(ALLOWED_ACTIONS))}\n"
        'Biçim: [{"id":1,"action":"make_dir","params":{"path":"Downloads/Dersler"},"description":"..."}]\n'
        f"Görev: {clean}"
    )
    ai_res = gemini_chat_extended(prompt, search_grounding=False)
    if ai_res.get("ok") and ai_res.get("reply"):
        try:
            m = re.search(r"\[.*\]", ai_res["reply"], re.DOTALL)
            if m:
                raw_steps = json.loads(m.group(0))
                valid: list[dict[str, Any]] = []
                for i, s in enumerate(raw_steps, start=1):
                    if not isinstance(s, dict):
                        continue
                    act = str(s.get("action") or "").strip()
                    if act not in ALLOWED_ACTIONS:
                        continue
                    valid.append({
                        "id": i,
                        "action": act,
                        "params": dict(s.get("params") or {}),
                        "description": str(s.get("description") or act),
                    })
                if valid:
                    return {"ok": True, "steps": valid, "source": "ai"}
        except Exception:
            pass

    return {"ok": True, "steps": _heuristic_plan(clean), "source": "heuristic"}


def execute_step(step: dict[str, Any], extra_roots: list[Path] | None = None) -> dict[str, Any]:
    """Kullanıcı tarafından onaylanan tek bir allowlist adımını güvenli şekilde yürütür."""
    if not isinstance(step, dict):
        return {"ok": False, "output": "Geçersiz adım nesnesi."}
    action = str(step.get("action") or "").strip()
    params = dict(step.get("params") or {})

    if action not in ALLOWED_ACTIONS:
        return {"ok": False, "output": f"Güvenlik engeli: '{action}' izinli eylemler arasında değil."}

    try:
        if action == "make_dir":
            p, err = _resolve_safe_path(params.get("path", ""), extra_roots)
            if err or not p:
                return {"ok": False, "output": err}
            p.mkdir(parents=True, exist_ok=True)
            return {"ok": True, "output": f"Klasör hazırlandı: {p}"}

        if action == "list_dir":
            p, err = _resolve_safe_path(params.get("path", "Downloads"), extra_roots)
            if err or not p:
                return {"ok": False, "output": err}
            if not p.exists():
                return {"ok": False, "output": f"Klasör bulunamadı: {p}"}
            pat = str(params.get("pattern") or "*")
            files = sorted(p.glob(pat), key=lambda x: x.stat().st_mtime, reverse=True)[:30]
            names = [f.name for f in files]
            return {"ok": True, "output": f"{len(names)} öğe bulundu: {', '.join(names[:12]) or '(boş)'}"}

        if action in ("move_files", "copy_files"):
            src, err1 = _resolve_safe_path(params.get("src", "Downloads"), extra_roots)
            dst, err2 = _resolve_safe_path(params.get("dst", ""), extra_roots)
            if err1 or not src:
                return {"ok": False, "output": err1}
            if err2 or not dst:
                return {"ok": False, "output": err2}
            if not src.exists():
                return {"ok": False, "output": f"Kaynak klasör yok: {src}"}
            dst.mkdir(parents=True, exist_ok=True)
            pat = str(params.get("pattern") or "*")
            moved = 0
            for f in src.glob(pat):
                if not f.is_file():
                    continue
                target = dst / f.name
                if target.resolve() == f.resolve():
                    continue
                if target.exists():
                    target = dst / f"{f.stem}_1{f.suffix}"
                if action == "move_files":
                    shutil.move(str(f), str(target))
                else:
                    shutil.copy2(str(f), str(target))
                moved += 1
            verb = "taşındı" if action == "move_files" else "kopyalandı"
            return {"ok": True, "output": f"{moved} dosya {dst} içine {verb}."}

        if action == "open_url":
            url = str(params.get("url") or "").strip()
            safe, err = is_safe_public_url(url)
            if not safe:
                return {"ok": False, "output": err}
            webbrowser.open(url)
            return {"ok": True, "output": f"Tarayıcıda açıldı: {url}"}

        if action == "open_folder":
            p, err = _resolve_safe_path(params.get("path", "Downloads"), extra_roots)
            if err or not p:
                return {"ok": False, "output": err}
            if not p.exists():
                return {"ok": False, "output": f"Klasör bulunamadı: {p}"}
            if os.name == "nt":
                os.startfile(str(p))  # type: ignore[attr-defined]
            return {"ok": True, "output": f"Klasör açıldı: {p}"}

        if action == "index_folder_rag":
            p, err = _resolve_safe_path(params.get("path", "Documents"), extra_roots)
            if err or not p:
                return {"ok": False, "output": err}
            from services.rag_service import add_folder, reindex
            add_res = add_folder(str(p))
            if not add_res.get("ok"):
                return {"ok": False, "output": add_res.get("error", "Klasör eklenemedi.")}
            re_res = reindex()
            return {"ok": bool(re_res.get("ok")), "output": str(re_res.get("message") or "İndekslendi.")}

        if action == "summarize_file":
            raw_file = params.get("path")
            if raw_file:
                target, err = _resolve_safe_path(str(raw_file), extra_roots)
                if err or not target:
                    return {"ok": False, "output": err}
            else:
                folder, err = _resolve_safe_path(str(params.get("folder") or "Downloads"), extra_roots)
                if err or not folder or not folder.exists():
                    return {"ok": False, "output": err or "Klasör bulunamadı."}
                pat = str(params.get("pattern") or "*")
                cands = [f for f in folder.glob(pat) if f.is_file()]
                if not cands:
                    return {"ok": False, "output": f"'{pat}' ile eşleşen dosya bulunamadı."}
                target = max(cands, key=lambda x: x.stat().st_mtime)

            text = ""
            if target.suffix.lower() in (".txt", ".md", ".py", ".json", ".csv", ".log"):
                text = target.read_text(encoding="utf-8", errors="replace")[:12000]
            else:
                from core.local_rag import LocalMiniRAG
                pages = LocalMiniRAG._extract_pages(target)
                text = "\n\n".join(p[1] for p in pages)[:12000]
            if not text.strip():
                return {"ok": False, "output": f"'{target.name}' içeriği okunamadı."}
            ai_res = gemini_chat_extended(
                f"Aşağıdaki '{target.name}' belgesini Türkçe olarak maddeler halinde kısa ve net özetle:\n\n{text}",
                search_grounding=False,
            )
            if ai_res.get("ok"):
                return {"ok": True, "output": f"[{target.name}]\n{ai_res['reply']}"}
            return {"ok": True, "output": f"[{target.name}] İlk önizleme: {text[:400]}..."}

        return {"ok": False, "output": "Bilinmeyen eylem."}
    except Exception as exc:
        return {"ok": False, "output": f"Adım hatası: {exc}"}
