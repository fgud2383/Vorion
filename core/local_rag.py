"""
V.O.R.I.O.N v2.0 — Yerel Belge Asistanı (Mini RAG — Zero-Trust Path-Traversal Korumalı)
Yalnızca kullanıcının açıkça izin verdiği klasörlerdeki PDF, TXT, MD ve datasheet belgelerini
indeksler; sorulara kaynak dosya adı ve sayfa/bölüm numarası belirterek yanıt verir.
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any

from paths import data_path

RAG_CONFIG_PATH = data_path("config", "rag_folders.json")
RAG_INDEX_PATH = data_path("memory", "local_rag_index.json")

SUPPORTED_EXTS = frozenset({".pdf", ".txt", ".md", ".csv", ".json", ".py", ".c", ".cpp", ".h", ".ino"})
_WORD_RE = re.compile(r"[a-zA-ZçğıöşüÇĞİÖŞÜ0-9_]{2,}")


def _tokenize(text: str) -> list[str]:
    return [w.lower() for w in _WORD_RE.findall(text or "")]


def _is_within_allowed(target: Path, allowed_roots: list[Path]) -> bool:
    """Path Traversal (`../`, symlink escape) saldırılarına karşı kesin yol doğrulaması."""
    try:
        resolved = target.resolve(strict=False)
        for root in allowed_roots:
            root_res = root.resolve(strict=False)
            if resolved == root_res or root_res in resolved.parents:
                return True
    except Exception:
        return False
    return False


class LocalMiniRAG:
    def __init__(self, allowed_folders: list[Path] | None = None, index_path: Path | None = None):
        self._index_path = index_path or RAG_INDEX_PATH
        self._allowed: list[Path] = [Path(p).resolve() for p in (allowed_folders or self._load_allowed_folders())]
        self._chunks: list[dict[str, Any]] = self._load_index()

    @staticmethod
    def _load_allowed_folders() -> list[Path]:
        try:
            if RAG_CONFIG_PATH.exists():
                raw = json.loads(RAG_CONFIG_PATH.read_text(encoding="utf-8"))
                if isinstance(raw, list):
                    return [Path(p) for p in raw if p]
        except Exception:
            pass
        default_docs = data_path("study")
        default_docs.mkdir(parents=True, exist_ok=True)
        return [default_docs]

    def add_allowed_folder(self, folder: str | Path) -> tuple[bool, str]:
        p = Path(folder).expanduser().resolve()
        if not p.exists() or not p.is_dir():
            return False, f"Klasör bulunamadı: {folder}"
        if p not in self._allowed:
            self._allowed.append(p)
            RAG_CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
            RAG_CONFIG_PATH.write_text(
                json.dumps([str(x) for x in self._allowed], indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
        return True, f"Belge klasörü izinli listeye eklendi: {p}"

    def _load_index(self) -> list[dict[str, Any]]:
        try:
            if self._index_path.exists():
                raw = json.loads(self._index_path.read_text(encoding="utf-8"))
                if isinstance(raw, list):
                    return raw
        except Exception:
            pass
        return []

    def _save_index(self):
        self._index_path.parent.mkdir(parents=True, exist_ok=True)
        self._index_path.write_text(json.dumps(self._chunks, ensure_ascii=False), encoding="utf-8")

    @staticmethod
    def _extract_pages(fpath: Path) -> list[tuple[str, str]]:
        """Dönüş: [(location_label, text), ...]"""
        ext = fpath.suffix.lower()
        if ext == ".pdf":
            try:
                from pypdf import PdfReader  # type: ignore[import-not-found]
                reader = PdfReader(str(fpath))
                out = []
                for idx, page in enumerate(reader.pages, 1):
                    txt = (page.extract_text() or "").strip()
                    if txt:
                        out.append((f"Sayfa {idx}", txt))
                return out
            except Exception:
                return []
        try:
            text = fpath.read_text(encoding="utf-8", errors="replace").strip()
            if not text:
                return []
            # 900 karakterlik bölümlere ayır
            chunks = []
            step = 900
            for i in range(0, len(text), step):
                part = text[i:i + step].strip()
                if part:
                    chunks.append((f"Bölüm {i // step + 1}", part))
            return chunks
        except Exception:
            return []

    def index_file(self, file_path: str | Path) -> tuple[bool, str]:
        p = Path(file_path)
        if not _is_within_allowed(p, self._allowed):
            return False, f"Güvenlik: '{file_path}' izin verilen belge klasörleri dışında (Path Traversal engellendi)."
        resolved = p.resolve()
        if not resolved.exists() or not resolved.is_file():
            return False, f"Dosya bulunamadı: {file_path}"
        if resolved.suffix.lower() not in SUPPORTED_EXTS:
            return False, f"Desteklenmeyen dosya türü: {resolved.suffix}"

        pages = self._extract_pages(resolved)
        self._chunks = [c for c in self._chunks if c.get("path") != str(resolved)]
        for loc, text in pages:
            self._chunks.append({
                "file": resolved.name,
                "path": str(resolved),
                "location": loc,
                "text": text,
                "tokens": _tokenize(text),
            })
        self._save_index()
        return True, f"'{resolved.name}' indekslendi ({len(pages)} bölüm)."

    def index_allowed_folders(self) -> str:
        count_files = 0
        count_chunks = 0
        new_chunks: list[dict[str, Any]] = []
        for root in self._allowed:
            if not root.exists():
                continue
            for fpath in root.rglob("*"):
                if not fpath.is_file() or fpath.suffix.lower() not in SUPPORTED_EXTS:
                    continue
                if not _is_within_allowed(fpath, self._allowed):
                    continue
                pages = self._extract_pages(fpath)
                if pages:
                    count_files += 1
                    for loc, text in pages:
                        new_chunks.append({
                            "file": fpath.name,
                            "path": str(fpath.resolve()),
                            "location": loc,
                            "text": text,
                            "tokens": _tokenize(text),
                        })
                        count_chunks += 1
        self._chunks = new_chunks
        self._save_index()
        return f"Yerel RAG indeksi güncellendi: {count_files} belge, {count_chunks} bölüm."

    def search(self, query: str, top_k: int = 3) -> list[dict[str, Any]]:
        q_tokens = _tokenize(query)
        if not q_tokens or not self._chunks:
            return []
        q_set = set(q_tokens)
        n_docs = len(self._chunks)
        df: dict[str, int] = {}
        for c in self._chunks:
            cset = set(c.get("tokens") or [])
            for qt in q_set:
                if qt in cset:
                    df[qt] = df.get(qt, 0) + 1

        scored = []
        for c in self._chunks:
            toks = c.get("tokens") or []
            if not toks:
                continue
            score = 0.0
            for qt in q_tokens:
                tf = toks.count(qt)
                if tf > 0:
                    idf = math.log((n_docs + 1) / (df.get(qt, 0) + 1)) + 1.0
                    score += (1.0 + math.log(tf)) * idf
            if score > 0:
                scored.append((score, c))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [
            {
                "file": c["file"],
                "location": c["location"],
                "excerpt": c["text"][:360].strip(),
                "score": round(sc, 3),
            }
            for sc, c in scored[:top_k]
        ]

    def answer_query(self, query: str) -> str:
        hits = self.search(query, top_k=3)
        if not hits:
            return "İzinli yerel belgeler içinde bu soruya uygun bir kayıt bulunamadı."
        lines = ["Yerel belgelerde bulunan ilgili bölümler:"]
        for h in hits:
            lines.append(f"- [{h['file']} • {h['location']}]: {h['excerpt']}")
        return "\n".join(lines)
