"""
V.O.R.I.O.N — Derin Araştırma (Deep Research) Motoru (v2.5.0)
Karmaşık konularda alt araştırma soruları planlar, her biri için Google Search
Grounding ve varsa yüklenen PDF/not metinleriyle bilgi toplar, ardından
başlıklandırılmış, karşılaştırma tablolu ve kaynakçalı kapsamlı rapor sentezler.
"""

from __future__ import annotations

import json
import re
from typing import Any, Callable

from app_config import get_app_config_value
from services.gemini_extended import gemini_chat_extended
from services.model_router import FAST_MODEL, REASONING_MODEL


def _parse_sub_questions(raw: str, topic: str, limit: int) -> list[str]:
    text = (raw or "").strip()
    try:
        m = re.search(r"\[.*\]", text, re.DOTALL)
        if m:
            arr = json.loads(m.group(0))
            if isinstance(arr, list):
                cleaned = [str(x).strip() for x in arr if str(x).strip()]
                if cleaned:
                    return cleaned[:limit]
    except Exception:
        pass

    lines = []
    for ln in text.splitlines():
        item = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", ln).strip()
        if len(item) > 8:
            lines.append(item)
    if lines:
        return lines[:limit]
    return [
        f"{topic} nedir ve temel bileşenleri nelerdir?",
        f"{topic} alanındaki güncel gelişmeler, artılar ve eksiler nelerdir?",
        f"{topic} için pratik uygulama örnekleri ve öneriler nelerdir?",
    ][:limit]


def run_deep_research(
    topic: str,
    file_texts: list[str] | None = None,
    max_sources: int = 6,
    progress_cb: Callable[[int, str], None] | None = None,
) -> dict[str, Any]:
    """Çok adımlı derin araştırma raporu üretir."""
    clean_topic = (topic or "").strip()
    if not clean_topic:
        return {"ok": False, "report_markdown": "", "sources": [], "error": "Araştırma konusu boş olamaz."}

    key = str(get_app_config_value("gemini_api_key", "") or "").strip()
    if not key:
        return {"ok": False, "report_markdown": "", "sources": [], "error": "Gemini API anahtarı gerekli"}

    def _prog(pct: int, msg: str) -> None:
        if callable(progress_cb):
            try:
                progress_cb(pct, msg)
            except Exception:
                pass

    n_steps = max(2, min(4, int(max_sources or 6) // 2 + 1))
    _prog(10, "Araştırma planı ve alt sorular oluşturuluyor...")

    plan_res = gemini_chat_extended(
        f"Aşağıdaki konu için derin araştırma yapılacak {n_steps} adet birbirini tamamlayan, net Türkçe alt soru üret. "
        f"Sadece JSON string dizisi döndür.\nKonu: {clean_topic}",
        search_grounding=False,
        models=(f"models/{FAST_MODEL}",),
    )
    if not plan_res.get("ok"):
        return {
            "ok": False,
            "report_markdown": "",
            "sources": [],
            "error": plan_res.get("error") or "Araştırma planı oluşturulamadı.",
        }

    sub_questions = _parse_sub_questions(plan_res.get("reply", ""), clean_topic, n_steps)
    findings: list[str] = []
    sources: list[dict[str, str]] = []
    seen_urls: set[str] = set()

    for idx, q in enumerate(sub_questions, start=1):
        pct = 15 + int((idx / (len(sub_questions) + 1)) * 60)
        _prog(pct, f"Kaynak taraması ({idx}/{len(sub_questions)}): {q[:48]}...")
        res = gemini_chat_extended(
            f"Aşağıdaki alt soruyu güncel ve doğrulanabilir bilgilerle Türkçe olarak ayrıntılı yanıtla:\n{q}",
            search_grounding=True,
            models=(f"models/{FAST_MODEL}",),
        )
        if res.get("ok") and res.get("reply"):
            findings.append(f"### Alt Soru {idx}: {q}\n{res['reply']}")
            for src in res.get("sources") or []:
                u = src.get("url", "")
                if u and u not in seen_urls and len(sources) < max(3, int(max_sources or 6)):
                    seen_urls.add(u)
                    sources.append({"title": src.get("title") or u, "url": u})

    doc_context = ""
    if file_texts:
        joined = "\n\n---\n\n".join(str(t)[:6000] for t in file_texts if str(t).strip())
        if joined:
            doc_context = f"\n\nKULLANICI BELGELERİ (PDF / NOTLAR):\n{joined[:18000]}"

    _prog(82, "Kapsamlı rapor, karşılaştırma tablosu ve kaynakça sentezleniyor...")
    src_lines = "\n".join(f"[{i+1}] {s['title']} — {s['url']}" for i, s in enumerate(sources))
    synth_prompt = (
        f"Aşağıdaki araştırma bulgularını ve varsa kullanıcı belgelerini birleştirerek "
        f"'{clean_topic}' hakkında kapsamlı, profesyonel, Türkçe bir **Derin Araştırma Raporu** yaz.\n\n"
        f"Kurallar:\n"
        f"1. Ana başlık (`#`), yönetici özeti, alt başlıklar (`##`) kullan.\n"
        f"2. En az bir adet Markdown karşılaştırma/özet tablosu (`| ... |`) ekle.\n"
        f"3. Son bölümde `## Kaynakça` başlığı altında numaralı kaynak listesi ver.\n"
        f"4. Net, nesnel ve doğrudan uygulanabilir çıkarımlar sun.\n\n"
        f"ARAŞTIRMA BULGULARI:\n" + "\n\n".join(findings)
        + doc_context
        + (f"\n\nTOPLANAN WEB KAYNAKLARI:\n{src_lines}" if src_lines else "")
    )

    final_res = gemini_chat_extended(
        synth_prompt,
        search_grounding=False,
        models=(f"models/{REASONING_MODEL}", f"models/{FAST_MODEL}"),
    )
    if not final_res.get("ok"):
        return {
            "ok": False,
            "report_markdown": "",
            "sources": sources,
            "error": final_res.get("error") or "Rapor sentezlenemedi.",
        }

    report = final_res.get("reply", "").strip()
    if sources and "kaynakça" not in report.lower():
        report += "\n\n## Kaynakça\n" + "\n".join(
            f"{i+1}. [{s['title']}]({s['url']})" for i, s in enumerate(sources)
        )

    _prog(100, "Derin Araştırma raporu hazır.")
    return {
        "ok": True,
        "report_markdown": report,
        "sources": sources,
        "error": "",
    }
