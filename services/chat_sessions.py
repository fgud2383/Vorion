"""
V.O.R.I.O.N — Sohbet Oturumları & Medya Geçmişi Yöneticisi
- Sol kenar çubuğunda geçmiş sohbetleri listeler, sabitler, yeniden adlandırır, siler
- Sohbete eklenen görselleri ve üretilen resimleri "Resimler" galerisinde toplar
- Mesaj düzenleme ve beğenme/beğenmeme (👍/👎) geri bildirimlerini kalıcı saklar
"""

from __future__ import annotations

import json
import threading
import time
import uuid
from pathlib import Path
from typing import Any

from paths import data_path

_LOCK = threading.Lock()
_MAX_SESSIONS = 60
_MAX_MSGS_PER_SESSION = 160


def _sessions_file() -> Path:
    p = data_path("memory", "chat_sessions.json")
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def _load_all() -> list[dict[str, Any]]:
    fp = _sessions_file()
    if not fp.exists():
        return []
    try:
        raw = json.loads(fp.read_text(encoding="utf-8", errors="replace"))
        if isinstance(raw, list):
            return [s for s in raw if isinstance(s, dict) and s.get("id")]
    except Exception:
        pass
    return []


def _save_all(sessions: list[dict[str, Any]]) -> None:
    fp = _sessions_file()
    try:
        fp.parent.mkdir(parents=True, exist_ok=True)
        # Sabitlenenler üstte, ardından en son güncellenenler
        ordered = sorted(
            sessions[:_MAX_SESSIONS],
            key=lambda s: (bool(s.get("pinned")), float(s.get("updated_at") or 0.0)),
            reverse=True,
        )
        tmp = fp.with_suffix(".tmp")
        tmp.write_text(json.dumps(ordered, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(fp)
    except Exception:
        pass


def _auto_title(text: str, attachments: list[dict[str, Any]] | None = None) -> str:
    clean = " ".join(str(text or "").strip().split())
    if clean:
        return (clean[:40] + "…") if len(clean) > 40 else clean
    if attachments:
        name = str(attachments[0].get("name") or "Dosya Analizi")
        return (name[:38] + "…") if len(name) > 38 else name
    return "Yeni Sohbet"


def list_sessions(query: str = "") -> list[dict[str, Any]]:
    with _LOCK:
        sessions = _load_all()
    q = (query or "").strip().lower()
    if q:
        out = []
        for s in sessions:
            if q in str(s.get("title") or "").lower():
                out.append(s)
                continue
            if any(q in str(m.get("text") or "").lower() for m in (s.get("messages") or [])):
                out.append(s)
        sessions = out
    sessions.sort(key=lambda s: (bool(s.get("pinned")), float(s.get("updated_at") or 0.0)), reverse=True)
    return sessions


def create_session(title: str = "Yeni Sohbet") -> dict[str, Any]:
    now = time.time()
    sess: dict[str, Any] = {
        "id": uuid.uuid4().hex[:12],
        "title": (title or "Yeni Sohbet").strip()[:60],
        "pinned": False,
        "created_at": now,
        "updated_at": now,
        "messages": [],
    }
    with _LOCK:
        sessions = _load_all()
        sessions.insert(0, sess)
        _save_all(sessions)
    return sess


def get_session(session_id: str) -> dict[str, Any] | None:
    if not session_id:
        return None
    with _LOCK:
        for s in _load_all():
            if s.get("id") == session_id:
                return s
    return None


def append_message(
    session_id: str,
    role: str,
    text: str,
    *,
    attachments: list[dict[str, Any]] | None = None,
    msg_id: str = "",
) -> dict[str, Any]:
    now = time.time()
    mid = msg_id or uuid.uuid4().hex[:10]
    att_clean = [
        {
            "path": str(a.get("path") or ""),
            "name": str(a.get("name") or Path(str(a.get("path") or "dosya")).name),
            "kind": str(a.get("kind") or "file"),
        }
        for a in (attachments or [])
        if a.get("path")
    ]
    msg = {
        "id": mid,
        "role": role,
        "text": str(text or ""),
        "attachments": att_clean,
        "ts": time.strftime("%H:%M", time.localtime(now)),
        "feedback": "",
    }
    with _LOCK:
        sessions = _load_all()
        target = None
        for s in sessions:
            if s.get("id") == session_id:
                target = s
                break
        if target is None:
            target = {
                "id": session_id or uuid.uuid4().hex[:12],
                "title": "Yeni Sohbet",
                "pinned": False,
                "created_at": now,
                "updated_at": now,
                "messages": [],
            }
            sessions.insert(0, target)
        msgs = target.setdefault("messages", [])
        msgs.append(msg)
        if len(msgs) > _MAX_MSGS_PER_SESSION:
            target["messages"] = msgs[-_MAX_MSGS_PER_SESSION:]
        if role == "you" and (not target.get("title") or target.get("title") == "Yeni Sohbet"):
            target["title"] = _auto_title(text, att_clean)
        target["updated_at"] = now
        _save_all(sessions)
    return msg


def update_message(session_id: str, msg_id: str, new_text: str) -> bool:
    with _LOCK:
        sessions = _load_all()
        for s in sessions:
            if s.get("id") == session_id:
                for m in s.get("messages") or []:
                    if m.get("id") == msg_id:
                        m["text"] = str(new_text or "")
                        m["edited"] = True
                        s["updated_at"] = time.time()
                        _save_all(sessions)
                        return True
    return False


def set_feedback(session_id: str, msg_id: str, feedback: str) -> bool:
    fb = feedback if feedback in ("up", "down", "") else ""
    with _LOCK:
        sessions = _load_all()
        for s in sessions:
            if s.get("id") == session_id:
                for m in s.get("messages") or []:
                    if m.get("id") == msg_id:
                        m["feedback"] = fb
                        _save_all(sessions)
                        return True
    return False


def rename_session(session_id: str, new_title: str) -> bool:
    clean = (new_title or "").strip()[:64]
    if not clean:
        return False
    with _LOCK:
        sessions = _load_all()
        for s in sessions:
            if s.get("id") == session_id:
                s["title"] = clean
                s["updated_at"] = time.time()
                _save_all(sessions)
                return True
    return False


def toggle_pin(session_id: str) -> bool:
    with _LOCK:
        sessions = _load_all()
        for s in sessions:
            if s.get("id") == session_id:
                s["pinned"] = not bool(s.get("pinned"))
                _save_all(sessions)
                return bool(s["pinned"])
    return False


def delete_session(session_id: str) -> bool:
    with _LOCK:
        sessions = _load_all()
        new_list = [s for s in sessions if s.get("id") != session_id]
        if len(new_list) != len(sessions):
            _save_all(new_list)
            return True
    return False


def format_session_markdown(session: dict[str, Any]) -> str:
    title = session.get("title") or "V.O.R.I.O.N Sohbeti"
    lines = [f"# {title}", ""]
    for m in session.get("messages") or []:
        role = m.get("role")
        ts = m.get("ts") or ""
        txt = (m.get("text") or "").strip()
        atts = m.get("attachments") or []
        if role == "you":
            lines.append(f"## Siz ({ts})")
            if atts:
                lines.append("Ekler: " + ", ".join(a.get("name", "") for a in atts))
            lines.append(txt)
            lines.append("")
        elif role == "ai":
            lines.append(f"## V.O.R.I.O.N ({ts})")
            lines.append(txt)
            lines.append("")
    return "\n".join(lines).strip()


def list_gallery_images(limit: int = 40) -> list[dict[str, str]]:
    """Sohbete eklenen veya V.O.R.I.O.N tarafından üretilen tüm görselleri listeler."""
    exts = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
    found: list[tuple[float, dict[str, str]]] = []
    seen: set[str] = set()

    # 1. Sohbet ekleri
    for s in list_sessions():
        for m in s.get("messages") or []:
            for a in m.get("attachments") or []:
                p_str = str(a.get("path") or "")
                if not p_str or p_str in seen:
                    continue
                p = Path(p_str)
                if p.exists() and p.suffix.lower() in exts:
                    seen.add(p_str)
                    try:
                        mt = p.stat().st_mtime
                    except OSError:
                        mt = 0.0
                    found.append((mt, {"path": str(p), "name": p.name, "source": s.get("title") or "Sohbet"}))

    # 2. Üretilen veya yapıştırılan medya klasörleri
    for sub in ("media", "generated_images", "screenshots"):
        d = data_path(sub)
        if d.exists() and d.is_dir():
            for p in d.iterdir():
                if p.is_file() and p.suffix.lower() in exts and str(p) not in seen:
                    seen.add(str(p))
                    try:
                        mt = p.stat().st_mtime
                    except OSError:
                        mt = 0.0
                    found.append((mt, {"path": str(p), "name": p.name, "source": sub}))

    found.sort(key=lambda x: x[0], reverse=True)
    return [item for _, item in found[:limit]]
