"""
V.O.R.I.O.N — Genişletilmiş Gemini API İstemcisi (Google Search Grounding + Kaynakça)
"""

from __future__ import annotations

from typing import Any

from google import genai
from google.genai import types

from app_config import get_app_config_value

DEFAULT_CHAT_MODELS = (
    "models/gemini-2.5-flash",
    "models/gemini-2.5-flash-lite",
)

_CLIENT_CACHE: dict[str, Any] = {}


def _get_cached_client(api_key: str) -> Any:
    cli = _CLIENT_CACHE.get(api_key)
    if cli is None:
        cli = genai.Client(api_key=api_key)
        _CLIENT_CACHE[api_key] = cli
    return cli


def _extract_grounding_sources(response: Any) -> list[dict[str, str]]:
    """Gemini grounding_metadata içindeki web kaynaklarını temiz liste olarak çıkarır."""
    sources: list[dict[str, str]] = []
    seen: set[str] = set()
    try:
        candidates = getattr(response, "candidates", None) or []
        for cand in candidates:
            gm = getattr(cand, "grounding_metadata", None)
            chunks = getattr(gm, "grounding_chunks", None) or []
            for ch in chunks:
                web = getattr(ch, "web", None)
                uri = str(getattr(web, "uri", "") or "").strip()
                title = str(getattr(web, "title", "") or uri).strip()
                if uri and uri not in seen:
                    seen.add(uri)
                    sources.append({"title": title[:120], "url": uri})
    except Exception:
        pass
    return sources


def gemini_chat_extended(
    prompt: str,
    *,
    history: list[dict[str, str]] | None = None,
    system_instruction: str = "",
    search_grounding: bool | None = None,
    api_key: str | None = None,
    models: tuple[str, ...] = DEFAULT_CHAT_MODELS,
    fast_mode: bool = True,
) -> dict[str, Any]:
    """
    Gemini API çağrısı yapar; opsiyonel Google Search Grounding (web araması) destekler.
    fast_mode=True iken Gemini 2.5 Flash düşünme bütçesini 0 yaparak 3-5x daha hızlı yanıt verir.
    Hata fırlatmak yerine her zaman yapılandırılmış yanıt objesi döndürür.
    """
    key = (api_key if api_key is not None else str(get_app_config_value("gemini_api_key", "") or "")).strip()
    if not key:
        return {
            "ok": False,
            "status": "missing_key",
            "required_key": "gemini_api_key",
            "error": "Gemini API anahtarı ayarlanmamış.",
            "reply": "",
            "sources": [],
            "grounding_used": False,
        }

    use_search = (
        bool(get_app_config_value("google_search_grounding", False))
        if search_grounding is None
        else bool(search_grounding)
    )

    contents: list[Any] = []
    for item in (history or [])[-10:]:
        role = "model" if str(item.get("role", "")).lower() == "model" else "user"
        txt = str(item.get("text", "") or "").strip()
        if txt:
            contents.append(types.Content(role=role, parts=[types.Part.from_text(text=txt)]))
    contents.append(types.Content(role="user", parts=[types.Part.from_text(text=str(prompt or "").strip())]))

    cfg_kwargs: dict[str, Any] = {}
    if system_instruction and system_instruction.strip():
        cfg_kwargs["system_instruction"] = system_instruction.strip()
    if use_search:
        cfg_kwargs["tools"] = [types.Tool(google_search=types.GoogleSearch())]
    if fast_mode and hasattr(types, "ThinkingConfig"):
        try:
            cfg_kwargs["thinking_config"] = types.ThinkingConfig(thinking_budget=0)
        except Exception:
            pass

    config = types.GenerateContentConfig(**cfg_kwargs) if cfg_kwargs else None
    client = _get_cached_client(key)

    last_err = "Model yanıt vermedi."
    for model in models:
        try:
            resp = client.models.generate_content(model=model, contents=contents, config=config)
            text = (getattr(resp, "text", None) or "").strip()
            sources = _extract_grounding_sources(resp) if use_search else []
            if text:
                return {
                    "ok": True,
                    "status": "ok",
                    "reply": text,
                    "sources": sources,
                    "model": model,
                    "grounding_used": use_search,
                }
        except Exception as exc:
            last_err = str(exc)
            # Search grounding veya thinking_config bazı modellerde desteklenmiyorsa sade config ile yeniden dene
            if use_search or "thinking" in last_err.lower() or "400" in last_err:
                try:
                    fallback_cfg = (
                        types.GenerateContentConfig(system_instruction=system_instruction.strip())
                        if system_instruction and system_instruction.strip()
                        else None
                    )
                    resp = client.models.generate_content(model=model, contents=contents, config=fallback_cfg)
                    text = (getattr(resp, "text", None) or "").strip()
                    if text:
                        return {
                            "ok": True,
                            "status": "ok",
                            "reply": text,
                            "sources": [],
                            "model": model,
                            "grounding_used": False,
                        }
                except Exception as exc2:
                    last_err = str(exc2)

    return {
        "ok": False,
        "status": "api_error",
        "error": f"Gemini yanıt üretemedi: {last_err[:180]}",
        "reply": "",
        "sources": [],
        "grounding_used": use_search,
    }
