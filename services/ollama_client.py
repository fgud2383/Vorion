"""
V.O.R.I.O.N — Çevrimdışı Yerel LLM (Ollama) İstemcisi
İnternet kesildiğinde veya kullanıcı Yerel LLM modunu seçtiğinde bilgisayardaki
Ollama sunucusuna (http://127.0.0.1:11434) bağlanarak:
  - Genel Türkçe sohbet
  - Yerel belge (Mini RAG) soru-cevap
işlemlerini tamamen çevrimdışı sürdürür.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

from app_config import get_app_config_value

DEFAULT_OLLAMA_URL = "http://127.0.0.1:11434"
DEFAULT_LMSTUDIO_URL = "http://127.0.0.1:1234/v1"


def _try_lmstudio_reply(prompt: str, system: str, timeout: float = 40.0) -> dict[str, Any]:
    """Ollama kapalıysa LM Studio OpenAI-uyumlu yerel API'sini (127.0.0.1:1234/v1) dener."""
    base = str(get_app_config_value("lmstudio_base_url", DEFAULT_LMSTUDIO_URL) or DEFAULT_LMSTUDIO_URL).strip().rstrip("/")
    try:
        req_m = urllib.request.Request(f"{base}/models", headers={"User-Agent": "VORION-LocalLLM/3.1"})
        with urllib.request.urlopen(req_m, timeout=1.5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        models = [m.get("id", "") for m in (data.get("data") or []) if m.get("id")]
        mdl = models[0] if models else "local-model"
        payload = json.dumps({
            "model": mdl,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": str(prompt or "").strip()},
            ],
            "temperature": 0.4,
        }).encode("utf-8")
        req = urllib.request.Request(
            f"{base}/chat/completions",
            data=payload,
            headers={"Content-Type": "application/json", "User-Agent": "VORION-LocalLLM/3.1"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            out = json.loads(resp.read().decode("utf-8"))
        msg = (((out.get("choices") or [{}])[0].get("message") or {}).get("content") or "").strip()
        if msg:
            return {"ok": True, "model": f"LMStudio:{mdl}", "reply": msg}
    except Exception:
        pass
    return {"ok": False, "error": "Yerel Ollama veya LM Studio sunucusuna ulaşılamıyor."}


def get_ollama_base_url() -> str:
    raw = str(get_app_config_value("ollama_base_url", DEFAULT_OLLAMA_URL) or DEFAULT_OLLAMA_URL).strip()
    return raw.rstrip("/") or DEFAULT_OLLAMA_URL


def list_models(timeout: float = 2.0) -> dict[str, Any]:
    """Yerel Ollama sunucusunun ayakta olup olmadığını ve kurulu modelleri kontrol eder."""
    url = f"{get_ollama_base_url()}/api/tags"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "VORION-Ollama/3.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        names = [str(m.get("name") or "") for m in (data.get("models") or []) if m.get("name")]
        return {"ok": True, "available": True, "models": names}
    except Exception as exc:
        return {"ok": False, "available": False, "models": [], "error": str(exc)}


def pick_model(preferred: str = "") -> str:
    pref = (preferred or str(get_app_config_value("ollama_model", "") or "")).strip()
    info = list_models(timeout=1.8)
    models = info.get("models") or []
    if pref and (not models or pref in models or any(m.startswith(pref) for m in models)):
        return pref
    if models:
        for fav in ("qwen2.5", "llama3.2", "llama3.1", "gemma2", "mistral"):
            for m in models:
                if m.lower().startswith(fav):
                    return m
        return models[0]
    return pref or "llama3.2"


def generate_reply(
    prompt: str,
    *,
    system: str = "Sen V.O.R.I.O.N yerel yapay zekâ asistanısın. Kısa, net ve doğru Türkçe yanıt ver.",
    model: str = "",
    timeout: float = 45.0,
) -> dict[str, Any]:
    """Ollama /api/chat üzerinden çevrimdışı yanıt üretir."""
    info = list_models(timeout=1.5)
    if not info.get("available"):
        lms = _try_lmstudio_reply(prompt, system, timeout=timeout)
        if lms.get("ok"):
            return lms
        return {
            "ok": False,
            "error": "Yerel Ollama (11434) veya LM Studio (1234) sunucusuna ulaşılamıyor.",
        }
    mdl = pick_model(model)
    payload = json.dumps({
        "model": mdl,
        "stream": False,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": str(prompt or "").strip()},
        ],
    }).encode("utf-8")
    req = urllib.request.Request(
        f"{get_ollama_base_url()}/api/chat",
        data=payload,
        headers={"Content-Type": "application/json", "User-Agent": "VORION-Ollama/3.0"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        msg = ((data.get("message") or {}).get("content") or data.get("response") or "").strip()
        if not msg:
            return {"ok": False, "error": "Ollama boş yanıt döndürdü."}
        return {"ok": True, "model": mdl, "reply": msg}
    except Exception as exc:
        return {"ok": False, "error": f"Ollama yanıt hatası: {exc}"}


def ask_ollama_with_rag(question: str, model: str = "") -> dict[str, Any]:
    """Yerel Mini RAG belgelerinden ilgili parçaları çekip tamamen çevrimdışı Ollama ile yanıtlar."""
    context_txt = ""
    citations: list[str] = []
    try:
        from core import local_rag
        hits = local_rag.search_documents(question, top_k=4)
        if hits:
            parts = []
            for h in hits:
                src = h.get("source") or h.get("filename") or "Belge"
                txt = h.get("text") or h.get("snippet") or ""
                if txt:
                    parts.append(f"[{src}]\n{txt}")
                    if src not in citations:
                        citations.append(src)
            context_txt = "\n\n".join(parts)[:6000]
    except Exception:
        pass

    full_prompt = (
        f"Aşağıdaki yerel belge parçalarına dayanarak soruyu Türkçe yanıtla:\n\n{context_txt}\n\nSoru: {question}"
        if context_txt
        else question
    )
    res = generate_reply(full_prompt, model=model)
    if res.get("ok"):
        res["citations"] = citations
    return res
