"""
V.O.R.I.O.N v2.1.0 — Otomatik Hafıza Sıkıştırma (Rolling Summary) ve Token / Maliyet Sayacı
- Uzun sohbet geçmişi eşiği aştığında eski mesajları kısa kalıcı özetlere sıkıştırır
- Günlük ve aylık API token kullanımını + tahmini USD maliyetini izler, limite yaklaşınca uyarır
"""

from __future__ import annotations

import datetime
import json
from pathlib import Path
from typing import Any, Callable, Optional

from paths import data_path

# Gemini 2.5 Flash referans birim maliyetleri (USD / 1M token)
INPUT_USD_PER_M = 0.15
OUTPUT_USD_PER_M = 0.60


def compress_rolling_memory(
    entries: list[dict[str, Any]],
    *,
    max_entries: int = 12,
    keep_recent: int = 6,
    summarizer_fn: Optional[Callable[[str], str]] = None,
) -> list[dict[str, Any]]:
    """
    `entries` uzunluğu `max_entries`'i aşarsa eski kayıtları tek bir kalıcı rolling özetine sıkıştırır.
    """
    if not isinstance(entries, list) or len(entries) <= max_entries:
        return list(entries or [])

    older = entries[:-keep_recent]
    recent = entries[-keep_recent:]

    joined = "\n".join(
        f"- {e.get('role', 'user')}: {str(e.get('text') or e.get('summary') or '')[:200]}"
        for e in older
    )
    if summarizer_fn is not None:
        try:
            summary_text = (summarizer_fn(joined) or "").strip()
        except Exception:
            summary_text = ""
    else:
        summary_text = ""

    if not summary_text:
        # Çevrimdışı / yerel deterministik sıkıştırma
        snippets = [str(e.get("text") or e.get("summary") or "").strip()[:90] for e in older]
        snippets = [s for s in snippets if s]
        summary_text = "Önceki oturum özeti: " + " | ".join(snippets[:6])

    rolling_node = {
        "role": "rolling_summary",
        "compressed_count": len(older),
        "summary": summary_text[:800],
        "ts": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    return [rolling_node] + recent


class TokenCostTracker:
    def __init__(
        self,
        storage_path: Path | None = None,
        daily_token_limit: int = 250_000,
        monthly_token_limit: int = 3_000_000,
    ):
        self.path = storage_path or data_path("memory", "token_usage.json")
        self.daily_limit = int(daily_token_limit)
        self.monthly_limit = int(monthly_token_limit)

    def _load(self) -> dict[str, Any]:
        try:
            if self.path.exists():
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    return raw
        except Exception:
            pass
        return {"days": {}, "months": {}}

    def _save(self, data: dict[str, Any]):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    @staticmethod
    def estimate_cost_usd(input_tokens: int, output_tokens: int) -> float:
        return round((input_tokens / 1_000_000.0) * INPUT_USD_PER_M + (output_tokens / 1_000_000.0) * OUTPUT_USD_PER_M, 6)

    def record_usage(self, input_tokens: int, output_tokens: int) -> dict[str, Any]:
        inp = max(0, int(input_tokens))
        out = max(0, int(output_tokens))
        now = datetime.datetime.now(datetime.timezone.utc)
        day_k = now.strftime("%Y-%m-%d")
        mon_k = now.strftime("%Y-%m")

        data = self._load()
        d_rec = data["days"].get(day_k, {"in": 0, "out": 0})
        m_rec = data["months"].get(mon_k, {"in": 0, "out": 0})
        d_rec["in"] += inp
        d_rec["out"] += out
        m_rec["in"] += inp
        m_rec["out"] += out
        data["days"][day_k] = d_rec
        data["months"][mon_k] = m_rec
        self._save(data)

        day_total = d_rec["in"] + d_rec["out"]
        mon_total = m_rec["in"] + m_rec["out"]
        warning = ""
        if day_total >= self.daily_limit:
            warning = f"⚠️ Günlük token limitine ulaşıldı ({day_total:,}/{self.daily_limit:,})."
        elif day_total >= int(self.daily_limit * 0.8):
            warning = f"⚠️ Günlük token limitinin %80'ine yaklaşıldı ({day_total:,}/{self.daily_limit:,})."
        elif mon_total >= int(self.monthly_limit * 0.8):
            warning = f"⚠️ Aylık token limitinin %80'ine yaklaşıldı ({mon_total:,}/{self.monthly_limit:,})."

        return {
            "day_tokens": day_total,
            "month_tokens": mon_total,
            "day_cost_usd": self.estimate_cost_usd(d_rec["in"], d_rec["out"]),
            "month_cost_usd": self.estimate_cost_usd(m_rec["in"], m_rec["out"]),
            "warning": warning,
        }
