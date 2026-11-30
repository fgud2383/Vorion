"""
V.O.R.I.O.N — Kişisel Bilgi Bankası (Yerel RAG / Notebook) Servisi (v2.5.0)
core/local_rag.py üzerine temiz, kaynakçalı API sarmalayıcısı; hem masaüstünden
hem PC bağlıyken mobilden (/api/rag_query) sorgulanabilir.
"""

from __future__ import annotations

from typing import Any

from core.local_rag import LocalMiniRAG
from services.gemini_extended import gemini_chat_extended

_RAG_SINGLETON: LocalMiniRAG | None = None


def _rag() -> LocalMiniRAG:
    global _RAG_SINGLETON
    if _RAG_SINGLETON is None:
        _RAG_SINGLETON = LocalMiniRAG()
    return _RAG_SINGLETON


def list_folders() -> list[str]:
    rag = _rag()
    return [str(p) for p in rag.allowed_folders]


def add_folder(path: str) -> dict[str, Any]:
    rag = _rag()
    ok, msg = rag.add_allowed_folder(path)
    if ok:
        rag.index_allowed_folders()
    return {"ok": ok, "message": msg, "folders": list_folders()}


def reindex() -> dict[str, Any]:
    try:
        rag = _rag()
        summary = rag.index_allowed_folders()
        return {"ok": True, "message": summary, "folders": list_folders()}
    except Exception as exc:
        return {"ok": False, "message": str(exc), "error": str(exc)}


def query(question: str, top_k: int = 4) -> dict[str, Any]:
    q = (question or "").strip()
    if not q:
        return {"ok": False, "answer": "", "citations": [], "error": "Soru boş olamaz."}
    try:
        rag = _rag()
        hits = rag.search(q, top_k=top_k)
        if not hits:
            rag.index_allowed_folders()
            hits = rag.search(q, top_k=top_k)
        if not hits:
            return {
                "ok": True,
                "answer": "Yerel Bilgi Bankası'nda bu soruyla eşleşen bir ders notu/belge bulunamadı. Ayarlardan klasör ekleyip indeksleyebilirsin.",
                "citations": [],
            }

        citations = [
            {
                "file": str(h.get("file") or ""),
                "page": str(h.get("page") or ""),
                "snippet": str(h.get("snippet") or "")[:280],
            }
            for h in hits
        ]
        context = "\n\n".join(
            f"[Kaynak {i+1}: {c['file']} ({c['page']})]\n{c['snippet']}"
            for i, c in enumerate(citations)
        )
        ai_res = gemini_chat_extended(
            f"Aşağıdaki yerel belge parçalarına dayanarak kullanıcının sorusunu Türkçe yanıtla ve her bilginin yanına [Kaynak N] referansı ekle:\n\n"
            f"SORU: {q}\n\nBELGELER:\n{context}",
            search_grounding=False,
        )
        if ai_res.get("ok") and ai_res.get("reply"):
            answer = ai_res["reply"]
        else:
            answer = rag.answer_query(q)
        return {"ok": True, "answer": answer, "citations": citations}
    except Exception as exc:
        return {"ok": False, "answer": "", "citations": [], "error": str(exc)}
