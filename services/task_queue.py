"""
V.O.R.I.O.N — Asenkron Arka Plan Görev Kuyruğu (v2.5.0)
Derin Araştırma, uzun PDF veya YouTube analizi gibi işlemleri arka planda çalıştırır,
ilerleme yüzdesi ve durum değişikliklerini dinleyicilere (UI / HTTP) aktarır.
"""

from __future__ import annotations

import inspect
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable

_LOCK = threading.RLock()
_EXECUTOR = ThreadPoolExecutor(max_workers=3, thread_name_prefix="vorion-task")
_TASKS: dict[str, dict[str, Any]] = {}
_ORDER: list[str] = []
_LISTENERS: list[Callable[[dict[str, Any]], None]] = []
_MAX_HISTORY = 100


def _snapshot(task: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": task["id"],
        "kind": task["kind"],
        "title": task["title"],
        "status": task["status"],
        "progress": task["progress"],
        "message": task["message"],
        "result": task["result"],
        "error": task["error"],
        "created_at": task["created_at"],
        "finished_at": task["finished_at"],
    }


def _notify(task_snap: dict[str, Any]) -> None:
    with _LOCK:
        cbs = list(_LISTENERS)
    for cb in cbs:
        try:
            cb(task_snap)
        except Exception:
            pass


def add_listener(cb: Callable[[dict[str, Any]], None]) -> None:
    if not callable(cb):
        return
    with _LOCK:
        if cb not in _LISTENERS:
            _LISTENERS.append(cb)


def remove_listener(cb: Callable[[dict[str, Any]], None]) -> None:
    with _LOCK:
        if cb in _LISTENERS:
            _LISTENERS.remove(cb)


def _accepts_param(func: Callable[..., Any], param_name: str) -> bool:
    try:
        sig = inspect.signature(func)
        if param_name in sig.parameters:
            return True
        for p in sig.parameters.values():
            if p.kind == inspect.Parameter.VAR_KEYWORD:
                return True
    except Exception:
        pass
    return False


def _accepts_progress_cb(func: Callable[..., Any]) -> bool:
    return _accepts_param(func, "progress_cb")


def cancel(task_id: str) -> bool:
    """Çalışan veya sıradaki bir görevi iptal olarak işaretler."""
    with _LOCK:
        t = _TASKS.get(str(task_id or ""))
        if not t or t["status"] in ("done", "error", "cancelled"):
            return False
        t["cancelled"] = True
        if t["status"] == "queued":
            t["status"] = "cancelled"
            t["message"] = "İptal edildi"
            t["finished_at"] = time.time()
        else:
            t["message"] = "İptal ediliyor..."
        snap = _snapshot(t)
    _notify(snap)
    return True


def is_cancelled(task_id: str) -> bool:
    with _LOCK:
        t = _TASKS.get(str(task_id or ""))
        return bool(t and t.get("cancelled"))


def submit(kind: str, title: str, func: Callable[..., Any], *args: Any, **kwargs: Any) -> str:
    """Arka planda çalışacak bir görevi kuyruğa ekler ve task_id döndürür."""
    tid = uuid.uuid4().hex[:12]
    now = time.time()
    rec: dict[str, Any] = {
        "id": tid,
        "kind": str(kind or "generic"),
        "title": str(title or kind or "Görev"),
        "status": "queued",
        "progress": 0,
        "message": "Sırada bekliyor...",
        "result": None,
        "error": "",
        "created_at": now,
        "finished_at": None,
    }
    with _LOCK:
        _TASKS[tid] = rec
        _ORDER.append(tid)
        while len(_ORDER) > _MAX_HISTORY:
            old = _ORDER.pop(0)
            _TASKS.pop(old, None)
        snap = _snapshot(rec)
    _notify(snap)

    def _update(pct: int, msg: str = "") -> None:
        with _LOCK:
            t = _TASKS.get(tid)
            if not t:
                return
            t["progress"] = max(0, min(100, int(pct)))
            if msg:
                t["message"] = str(msg)
            s = _snapshot(t)
        _notify(s)

    def _runner() -> None:
        with _LOCK:
            t = _TASKS.get(tid)
            if not t or t.get("cancelled"):
                return
            t["status"] = "running"
            t["progress"] = 5
            t["message"] = "Çalışıyor..."
            s = _snapshot(t)
        _notify(s)

        call_kwargs = dict(kwargs)
        if "progress_cb" not in call_kwargs and _accepts_progress_cb(func):
            call_kwargs["progress_cb"] = _update
        if "cancel_check" not in call_kwargs and _accepts_param(func, "cancel_check"):
            call_kwargs["cancel_check"] = lambda: is_cancelled(tid)

        try:
            res = func(*args, **call_kwargs)
            is_cancelled_res = is_cancelled(tid) or (isinstance(res, dict) and res.get("cancelled") is True)
            is_err = isinstance(res, dict) and res.get("ok") is False
            with _LOCK:
                t = _TASKS.get(tid)
                if t:
                    t["result"] = res
                    t["finished_at"] = time.time()
                    if is_cancelled_res:
                        t["status"] = "cancelled"
                        t["message"] = "İptal edildi"
                    elif is_err:
                        t["status"] = "error"
                        t["error"] = str(res.get("error") or res.get("message") or "İşlem başarısız.")
                        t["message"] = t["error"]
                    else:
                        t["status"] = "done"
                        t["progress"] = 100
                        t["message"] = "Hazır"
                    s = _snapshot(t)
                else:
                    s = None
            if s:
                _notify(s)
        except Exception as exc:
            with _LOCK:
                t = _TASKS.get(tid)
                if t:
                    t["status"] = "error"
                    t["error"] = str(exc)
                    t["message"] = f"Hata: {exc}"
                    t["finished_at"] = time.time()
                    s = _snapshot(t)
                else:
                    s = None
            if s:
                _notify(s)

    _EXECUTOR.submit(_runner)
    return tid


def get(task_id: str) -> dict[str, Any]:
    with _LOCK:
        t = _TASKS.get(str(task_id or ""))
        if not t:
            return {
                "ok": False,
                "id": str(task_id or ""),
                "status": "not_found",
                "error": "Görev bulunamadı.",
            }
        snap = _snapshot(t)
        snap["ok"] = True
        return snap


def list_tasks(limit: int = 20) -> list[dict[str, Any]]:
    with _LOCK:
        ids = list(reversed(_ORDER))[: max(1, int(limit))]
        return [_snapshot(_TASKS[i]) for i in ids if i in _TASKS]


def active_count() -> int:
    with _LOCK:
        return sum(1 for t in _TASKS.values() if t["status"] in ("queued", "running"))
