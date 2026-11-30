"""
V.O.R.I.O.N — Dinamik Model Yönlendirici (Model Router, v2.5.0)
Basit/hızlı komutlarda hızlı ve düşük maliyetli modeli (gemini-2.5-flash),
karmaşık kodlama, matematik, mimari veya derin analiz sorularında akıl yürütme
modelini (gemini-2.5-pro) otomatik seçer.
"""

from __future__ import annotations

import re
from typing import Any

FAST_MODEL = "gemini-2.5-flash"
REASONING_MODEL = "gemini-2.5-pro"

_REASONING_KEYWORDS = (
    "kanıtla",
    "ispatla",
    "ispat",
    "türev",
    "integral",
    "diferansiyel",
    "matris",
    "algoritma",
    "karmaşıklık",
    "big-o",
    "optimize",
    "optimizasyon",
    "refactor",
    "mimari",
    "derin analiz",
    "derin araştırma",
    "karşılaştır",
    "adım adım çöz",
    "debug",
    "hata ayıkla",
    "güvenlik denetimi",
    "sql",
    "regex",
    "kubernetes",
    "theorem",
    "prove",
    "architecture",
    "deep research",
)

_CODE_OR_MATH_RE = re.compile(
    r"(```|def\s+\w+\(|class\s+\w+|function\s+\w+|SELECT\s+.+\s+FROM|\\frac|\\sum|\\int|\d+\s*[\^*/+-]\s*\d+\s*=)",
    re.IGNORECASE,
)


def choose_model(prompt: str, has_attachments: bool = False) -> dict[str, Any]:
    """İstem karmaşıklığına göre en uygun Gemini modelini ve gerekçesini döndürür."""
    text = (prompt or "").strip()
    low = text.lower()

    reasons: list[str] = []
    score = 0

    if len(text) > 600:
        score += 2
        reasons.append("uzun bağlam")
    elif len(text) > 320:
        score += 1

    if _CODE_OR_MATH_RE.search(text):
        score += 2
        reasons.append("kod/matematik ifadesi")

    matched_kw = [kw for kw in _REASONING_KEYWORDS if kw in low]
    if matched_kw:
        score += 2 if len(matched_kw) >= 2 else 1
        reasons.append(f"analitik anahtar ({matched_kw[0]})")

    if has_attachments and len(text) > 120:
        score += 1
        reasons.append("dosya destekli analiz")

    if score >= 2:
        return {
            "model": REASONING_MODEL,
            "tier": "reasoning",
            "reason": ", ".join(reasons) or "karmaşık akıl yürütme",
        }

    return {
        "model": FAST_MODEL,
        "tier": "fast",
        "reason": "hızlı genel yanıt",
    }
