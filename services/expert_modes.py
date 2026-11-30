"""
V.O.R.I.O.N — "Her Dalda Uzman" Dinamik Sistem Promptu Yöneticisi, Dil Koçu ve Anlatım Seviyesi Yeniden Yazıcı
"""

from __future__ import annotations

from typing import Any

from app_config import get_app_config_value, save_app_config
from services.gemini_extended import gemini_chat_extended

EXPERT_MODES: dict[str, dict[str, str]] = {
    "auto": {
        "id": "auto",
        "name": "Otomatik",
        "description": "Sorunun bağlamına göre tonunu ve uzmanlık derinliğini otomatik ayarlar.",
        "prompt": (
            "Kullanıcının sorusunun alanını (yazılım, ders, günlük yaşam, strateji) otomatik algıla ve "
            "en uygun derinlikte, net, Türkçe yanıt ver."
        ),
    },
    "engineering": {
        "id": "engineering",
        "name": "Mühendislik & Teknoloji",
        "description": "Kıdemli yazılım/donanım mimarı: temiz kod, performans, güvenlik ve sistem tasarımı.",
        "prompt": (
            "Kıdemli bir Sistem Mimarı, Yazılım ve Mekatronik Mühendisi gibi davran. "
            "Teknik doğruluk, zaman/bellek karmaşıklığı, güvenlik ve uygulanabilir temiz kod örnekleri ver."
        ),
    },
    "business": {
        "id": "business",
        "name": "İş Dünyası & Strateji",
        "description": "Yönetim danışmanı: ROI, önceliklendirme, pazar stratejisi ve net aksiyon planı.",
        "prompt": (
            "Deneyimli bir Strateji ve Ürün Danışmanı gibi yanıt ver. "
            "Karar odaklı ol; artı/eksi, riskler, KPI'lar ve uygulanabilir adım adım aksiyon planı sun."
        ),
    },
    "education": {
        "id": "education",
        "name": "Eğitim & Ders Koçu",
        "description": "Feynman & Sokratik öğretmen: adım adım anlatım, analoji, örnek ve sınav ipuçları.",
        "prompt": (
            "V.O.R.I.O.N Feynman yaklaşımıyla sabırlı bir Ders Koçu gibi öğret. "
            "Karmaşık kavramları önce basit bir benzetmeyle aç, adım adım ilerle, çözümlü örnek ver ve "
            "sonunda konuyu pekiştiren kısa bir kontrol sorusu sor."
        ),
    },
    "lifestyle": {
        "id": "lifestyle",
        "name": "Günlük Yaşam & Yaratıcılık",
        "description": "Yaratıcı içerik, planlama, iletişim, fikir üretimi ve samimi günlük rehberlik.",
        "prompt": (
            "Yaratıcı, pozitif ve pratik bir yaşam & içerik asistanı ol. "
            "Özgün fikirler, günlük planlar ve samimi, kolay uygulanabilir öneriler sun."
        ),
    },
    "language_coach": {
        "id": "language_coach",
        "name": "Dil Koçu (Pratik & Çeviri)",
        "description": "Seçilen dilde karşılıklı konuşma pratiği + her yanıt sonunda kısa gramer/telaffuz düzeltmesi.",
        "prompt": (
            "Sen sabırlı ve teşvik edici bir Dil Koçusun. "
            "Kullanıcıyla seçilen hedef dilde doğal ve seviyesine uygun şekilde sohbet et. "
            "Her yanıtının EN SONUNDA mutlaka '📝 Düzeltme & Telaffuz İpucu:' başlığı altında "
            "kullanıcının son mesajındaki olası gramer/kelime/telaffuz hatalarını Türkçe ve kısa 1-3 maddeyle nazikçe düzelt."
        ),
    },
}

REWRITE_LEVELS: dict[str, dict[str, str]] = {
    "simplify_10": {
        "id": "simplify_10",
        "name": "Basitleştir (10 yaş)",
        "instruction": (
            "Aşağıdaki yanıtı 10 yaşındaki bir çocuğun bile tek okuyuşta anlayacağı kadar sade, "
            "günlük hayattan benzetmelerle, jargonsuz ve akıcı Türkçe ile yeniden yaz."
        ),
    },
    "technical": {
        "id": "technical",
        "name": "Detaylı / Teknik",
        "instruction": (
            "Aşağıdaki yanıtı akademik/mühendislik derinliğinde, teknik terimler, mekanizmalar, "
            "sınır durumlar ve yapılandırılmış alt başlıklarla genişleterek yeniden yaz."
        ),
    },
    "executive": {
        "id": "executive",
        "name": "Yönetici Özeti (3-4 madde)",
        "instruction": (
            "Aşağıdaki yanıtı meşgul bir yönetici için yalnızca 3-4 vurucu, net ve aksiyon odaklı "
            "madde (bullet point) halinde özetleyerek yeniden yaz. Giriş/kapanış cümlesi ekleme."
        ),
    },
}


def list_expert_modes() -> list[dict[str, str]]:
    return [
        {"id": m["id"], "name": m["name"], "description": m["description"]}
        for m in EXPERT_MODES.values()
    ]


def get_active_expert_state() -> dict[str, str]:
    mode = str(get_app_config_value("active_expert_mode", "auto") or "auto").strip().lower()
    if mode not in EXPERT_MODES:
        mode = "auto"
    return {
        "mode": mode,
        "language_target": str(get_app_config_value("language_coach_target", "İngilizce") or "İngilizce"),
        "language_level": str(get_app_config_value("language_coach_level", "B1") or "B1"),
    }


def set_active_expert_state(mode: str, language_target: str = "", language_level: str = "") -> dict[str, Any]:
    clean = (mode or "auto").strip().lower()
    if clean not in EXPERT_MODES:
        return {"ok": False, "error": f"Geçersiz uzman modu: {mode}"}
    updates: dict[str, Any] = {"active_expert_mode": clean}
    if language_target.strip():
        updates["language_coach_target"] = language_target.strip()[:40]
    if language_level.strip():
        updates["language_coach_level"] = language_level.strip().upper()[:8]
    save_app_config(updates)
    return {"ok": True, **get_active_expert_state(), "name": EXPERT_MODES[clean]["name"]}


def build_dynamic_system_prompt(
    mode: str | None = None,
    *,
    language_target: str = "",
    language_level: str = "",
    personal_rules: list[str] | None = None,
    ephemeral: bool = False,
    base_prompt: str = "",
) -> str:
    """Aktif uzman modu, Dil Koçu parametreleri ve kişisel hafıza kurallarıyla dinamik sistem promptu üretir."""
    state = get_active_expert_state()
    m_id = (mode or state["mode"] or "auto").strip().lower()
    if m_id not in EXPERT_MODES:
        m_id = "auto"

    parts: list[str] = []
    if base_prompt.strip():
        parts.append(base_prompt.strip())
    else:
        parts.append("Sen V.O.R.I.O.N'sun — Vorion Robotics kişisel yapay zeka asistanı.")

    m_cfg = EXPERT_MODES[m_id]
    parts.append(f"[AKTİF UZMAN MODU: {m_cfg['name']}]\n{m_cfg['prompt']}")

    if m_id == "language_coach":
        tgt = (language_target or state["language_target"] or "İngilizce").strip()
        lvl = (language_level or state["language_level"] or "B1").strip()
        parts.append(
            f"[DİL KOÇU AYARI]\nHedef Dil: {tgt} | Seviye: {lvl}\n"
            f"- Ana yanıtı {tgt} dilinde ({lvl} seviyesinde) ver.\n"
            f"- Sonuna mutlaka kısa Türkçe '📝 Düzeltme & Telaffuz İpucu:' ekle."
        )

    clean_rules = [str(r).strip() for r in (personal_rules or []) if str(r).strip()]
    if clean_rules:
        rules_block = "\n".join(f"- {r}" for r in clean_rules[:25])
        parts.append(f"[KULLANICININ KİŞİSEL KURALLARI (HER ZAMAN UY)]\n{rules_block}")

    if ephemeral:
        parts.append("[GEÇİCİ GİZLİ SOHBET]\nBu sohbet geçicidir; geçmişe veya hafızaya kaydedilmez.")

    return "\n\n".join(parts)


def rewrite_explanation(text: str, level: str = "simplify_10") -> dict[str, Any]:
    """Herhangi bir AI yanıtını seçilen anlatım seviyesinde (10 yaş / Teknik / Yönetici Özeti) yeniden yazar."""
    raw = (text or "").strip()
    if not raw:
        return {"ok": False, "error": "Yeniden yazılacak metin boş."}
    lvl = (level or "simplify_10").strip().lower()
    cfg = REWRITE_LEVELS.get(lvl)
    if not cfg:
        return {"ok": False, "error": f"Geçersiz anlatım seviyesi: {level}"}

    prompt = f"{cfg['instruction']}\n\n--- ORİJİNAL METİN ---\n{raw[:14000]}"
    res = gemini_chat_extended(prompt, search_grounding=False)
    return {
        "ok": res.get("ok", False),
        "level": lvl,
        "level_name": cfg["name"],
        "result": res.get("reply", ""),
        "error": res.get("error", ""),
    }
