"""
V.O.R.I.O.N v2.1.0 — Hibrit AI Router ve Yerel LLM (Ollama / LM Studio) Otomatik Yedekleme
- Gizli yerel belge (Mini RAG), pano özeti ve basit yerel görevleri buluta çıkarmadan
  yerel Ollama (127.0.0.1:11434) veya LM Studio (127.0.0.1:1234) sunucusuna yönlendirir.
- İnternet koptuğunda veya bulut API kotası dolduğunda hata vermek yerine otomatik yerel modele düşer.
"""

from __future__ import annotations

import json
import urllib.request
from typing import Callable, Optional

from app_config import get_app_config_value

PRIVATE_LOCAL_CATEGORIES = frozenset({"private_rag", "clipboard_summary", "simple_local"})


class HybridAIRouter:
    def __init__(
        self,
        *,
        ollama_url: str = "",
        ollama_model: str = "",
        lmstudio_url: str = "",
        cloud_fn: Optional[Callable[[str], str]] = None,
        local_fn: Optional[Callable[[str], str]] = None,
    ):
        self.ollama_url = (ollama_url or str(get_app_config_value("ollama_url", "http://127.0.0.1:11434") or "")).rstrip("/")
        self.ollama_model = ollama_model or str(get_app_config_value("ollama_model", "llama3.2") or "llama3.2")
        self.lmstudio_url = (lmstudio_url or str(get_app_config_value("lmstudio_url", "http://127.0.0.1:1234") or "")).rstrip("/")
        self._cloud_fn = cloud_fn
        self._local_fn = local_fn
        self.last_backend = "gemini_cloud"

    def status_summary(self) -> str:
        return f"Hibrit Router (Son: {self.last_backend} | Yerel: {self.ollama_model})"

    def _call_ollama(self, prompt: str, timeout: int = 20) -> Optional[str]:
        try:
            body = json.dumps({
                "model": self.ollama_model,
                "prompt": prompt,
                "stream": False,
            }).encode("utf-8")
            req = urllib.request.Request(
                f"{self.ollama_url}/api/generate",
                data=body,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                txt = str(data.get("response") or "").strip()
                if txt:
                    self.last_backend = f"ollama:{self.ollama_model}"
                    return txt
        except Exception:
            return None
        return None

    def _call_lmstudio(self, prompt: str, timeout: int = 20) -> Optional[str]:
        try:
            body = json.dumps({
                "model": "local-model",
                "messages": [
                    {"role": "system", "content": "Sen V.O.R.I.O.N yerel asistanısın. Kısa ve net Türkçe yanıt ver."},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.3,
            }).encode("utf-8")
            req = urllib.request.Request(
                f"{self.lmstudio_url}/v1/chat/completions",
                data=body,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                txt = str(data["choices"][0]["message"]["content"] or "").strip()
                if txt:
                    self.last_backend = "lmstudio:local"
                    return txt
        except Exception:
            return None
        return None

    def _call_local(self, prompt: str) -> Optional[str]:
        if self._local_fn is not None:
            res = self._local_fn(prompt)
            if res:
                self.last_backend = "local_llm"
                return res
        return self._call_ollama(prompt) or self._call_lmstudio(prompt)

    def route(self, prompt: str, category: str = "general_cloud") -> tuple[str, str]:
        """
        Dönüş: (backend_used, response_text)
        - private_rag / clipboard_summary / simple_local -> Önce yerel LLM (buluta çıkmaz)
        - general_cloud -> Önce bulut AI; hata/kota/çevrimdışı durumunda otomatik yerel LLM'e düşer
        """
        cat = (category or "general_cloud").strip().lower()
        if cat in PRIVATE_LOCAL_CATEGORIES:
            local_ans = self._call_local(prompt)
            if local_ans:
                return self.last_backend, local_ans
            if cat == "private_rag":
                return "local_only_unavailable", (
                    "Gizlilik Koruması: Yerel belge sorgusu buluta gönderilmedi. "
                    "Lütfen Ollama veya LM Studio'yu başlatın."
                )

        # Bulut öncelikli yol + otomatik yerel yedek (auto-fallback)
        if self._cloud_fn is not None:
            try:
                cloud_ans = self._cloud_fn(prompt)
                if cloud_ans:
                    self.last_backend = "gemini_cloud"
                    return "gemini_cloud", cloud_ans
            except Exception:
                pass

        local_fallback = self._call_local(prompt)
        if local_fallback:
            return self.last_backend, local_fallback

        return "none", "Bulut ve yerel LLM şu an erişilemiyor; çevrimdışı temel komutlar kullanılabilir."
