"""
V.O.R.I.O.N — Uzun Süren İşlem ve Görev Takipçisi
Belirli bir işlem (render, derleme, ffmpeg vb.) veya dosya indirmesi bittiğinde
hem masaüstünde hem Android bildiriminde haber verir.
"""

from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import Callable, Optional

import psutil


class TaskWatcher:
    def __init__(self, on_complete: Optional[Callable[[str, str], None]] = None):
        self._on_complete = on_complete
        self._watches: list[dict] = []
        self._lock = threading.Lock()
        self._running = False

    def start(self):
        if self._running:
            return
        self._running = True
        threading.Thread(target=self._loop, daemon=True, name="TaskWatcher").start()

    def stop(self):
        self._running = False

    def watch_process(self, process_name: str, label: str = "") -> str:
        target = (process_name or "").strip().lower()
        if not target:
            return "Takip edilecek işlem adı belirtilmedi."
        found = any(target in (p.info.get("name") or "").lower() for p in psutil.process_iter(["name"]))
        if not found:
            return f"'{process_name}' şu an çalışıyor görünmüyor."
        with self._lock:
            self._watches.append({"kind": "process", "target": target, "label": label or process_name})
        self.start()
        return f"'{label or process_name}' işlemi takibe alındı; bittiğinde haber vereceğim."

    def watch_file(self, file_path: str, label: str = "") -> str:
        p = Path(file_path)
        if not p.exists():
            return f"Dosya bulunamadı: {file_path}"
        with self._lock:
            self._watches.append({
                "kind": "file",
                "path": p,
                "last_size": p.stat().st_size,
                "stable_ticks": 0,
                "label": label or p.name,
            })
        self.start()
        return f"'{label or p.name}' indirme/yazma takibine alındı; bittiğinde bildireceğim."

    def list_watches(self) -> list[str]:
        with self._lock:
            return [w["label"] for w in self._watches]

    def _loop(self):
        while self._running:
            done_items = []
            with self._lock:
                remaining = []
                for w in self._watches:
                    if w["kind"] == "process":
                        alive = any(
                            w["target"] in (p.info.get("name") or "").lower()
                            for p in psutil.process_iter(["name"])
                        )
                        if not alive:
                            done_items.append((f"Görev Tamamlandı: {w['label']}", f"'{w['label']}' işlemi sona erdi."))
                        else:
                            remaining.append(w)
                    elif w["kind"] == "file":
                        p: Path = w["path"]
                        if not p.exists():
                            done_items.append((f"Dosya Tamamlandı: {w['label']}", f"'{w['label']}' taşındı veya tamamlandı."))
                        else:
                            sz = p.stat().st_size
                            if sz == w["last_size"] and sz > 0:
                                w["stable_ticks"] += 1
                            else:
                                w["last_size"] = sz
                                w["stable_ticks"] = 0
                            if w["stable_ticks"] >= 3:
                                done_items.append((f"İndirme Tamamlandı: {w['label']}", f"'{w['label']}' yazımı tamamlandı."))
                            else:
                                remaining.append(w)
                self._watches = remaining

            for title, body in done_items:
                if self._on_complete:
                    try:
                        self._on_complete(title, body)
                    except Exception:
                        pass
            time.sleep(3.0)
