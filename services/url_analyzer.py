"""
V.O.R.I.O.N — YouTube Video & Web/Makale URL Analiz Motoru
Otomatik URL algılama, SSRF korumalı makale metin çıkarıcı, YouTube altyazı/meta çekici
ve 5 hazır aksiyon: Özetle, Ders Notu Çıkar, Zaman Damgalı Bölümler, Bilgi Kartı/Test, Sesli Dinle.
"""

from __future__ import annotations

import html
import ipaddress
import json
import re
import socket
import ssl
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from typing import Any

from services.gemini_extended import gemini_chat_extended

URL_RE = re.compile(r"https?://[^\s<>'\"()]+", re.IGNORECASE)
YT_PATTERNS = (
    re.compile(r"(?:youtube\.com/watch\?.*?v=)([A-Za-z0-9_-]{11})", re.IGNORECASE),
    re.compile(r"(?:youtu\.be/)([A-Za-z0-9_-]{11})", re.IGNORECASE),
    re.compile(r"(?:youtube\.com/(?:shorts|live|embed)/)([A-Za-z0-9_-]{11})", re.IGNORECASE),
)

READY_URL_ACTIONS = {
    "summarize": "Özetle",
    "study_notes": "Ders Notu Çıkar",
    "timestamps": "Zaman Damgalı Bölümler",
    "flashcards_quiz": "Bilgi Kartı / Test Oluştur",
    "audio_briefing": "Sesli Dinle",
    "ask": "İçerik Üzerinden Soru Sor",
}


def extract_youtube_video_id(url: str) -> str:
    raw = (url or "").strip()
    for pat in YT_PATTERNS:
        m = pat.search(raw)
        if m:
            return m.group(1)
    return ""


def classify_url(url: str) -> dict[str, str]:
    clean = (url or "").strip().rstrip(".,;:!?")
    vid = extract_youtube_video_id(clean)
    if vid:
        return {"url": clean, "kind": "youtube", "video_id": vid}
    return {"url": clean, "kind": "web", "video_id": ""}


def detect_urls(text: str) -> list[dict[str, str]]:
    """Metin içindeki tüm YouTube ve web URL'lerini sırayla ve tekilleştirerek döndürür."""
    seen: set[str] = set()
    found: list[dict[str, str]] = []
    for m in URL_RE.finditer(text or ""):
        clean = m.group(0).rstrip(".,;:!?")
        if clean not in seen:
            seen.add(clean)
            found.append(classify_url(clean))
    return found


def is_safe_public_url(url: str) -> tuple[bool, str]:
    """SSRF koruması: yalnızca kamuya açık http/https adreslerine izin verir."""
    try:
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme not in ("http", "https"):
            return False, "Yalnızca http ve https adresleri desteklenir."
        host = (parsed.hostname or "").strip().lower()
        if not host or host in ("localhost", "ip6-localhost") or host.endswith(".local"):
            return False, "Yerel ağ adreslerine erişim güvenlik nedeniyle engellendi."
        try:
            ip = ipaddress.ip_address(host)
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
                return False, "Özel/yerel IP adreslerine erişim engellendi."
            return True, ""
        except ValueError:
            pass
        # DNS çözümü (çevrimdışıysa hata vermeden hostname kontrolü)
        try:
            infos = socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)
            for info in infos:
                ip = ipaddress.ip_address(info[4][0])
                if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
                    return False, "URL yerel bir IP adresine çözümlendi (SSRF koruması)."
        except socket.gaierror:
            pass
        return True, ""
    except Exception as exc:
        return False, f"Geçersiz URL: {exc}"


class _ArticleHTMLParser(HTMLParser):
    _SKIP_TAGS = {"script", "style", "noscript", "svg", "nav", "footer", "header", "aside", "iframe"}

    def __init__(self):
        super().__init__()
        self._skip_depth = 0
        self._in_title = False
        self.title_parts: list[str] = []
        self.text_parts: list[str] = []

    def handle_starttag(self, tag, attrs):
        t = tag.lower()
        if t in self._SKIP_TAGS:
            self._skip_depth += 1
        elif t == "title":
            self._in_title = True
        elif t in ("p", "div", "br", "li", "h1", "h2", "h3", "h4", "article", "section") and self._skip_depth == 0:
            self.text_parts.append("\n")

    def handle_endtag(self, tag):
        t = tag.lower()
        if t in self._SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
        elif t == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._skip_depth > 0:
            return
        clean = " ".join(data.split())
        if not clean:
            return
        if self._in_title:
            self.title_parts.append(clean)
        else:
            self.text_parts.append(clean + " ")


def _http_get_text(url: str, timeout: int = 12, max_bytes: int = 1_500_000) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 VORION/2.4",
            "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
        },
    )
    ctx = ssl._create_unverified_context()
    with urllib.request.urlopen(req, context=ctx, timeout=timeout) as resp:
        raw = resp.read(max_bytes)
        charset = resp.headers.get_content_charset() or "utf-8"
        return raw.decode(charset, errors="replace")


def fetch_web_article(url: str) -> dict[str, Any]:
    """Haber, blog veya dokümantasyon sayfasının başlığını ve ana metnini çeker."""
    safe, err = is_safe_public_url(url)
    if not safe:
        return {"ok": False, "error": err, "title": "", "text": "", "url": url}
    try:
        raw_html = _http_get_text(url)
        parser = _ArticleHTMLParser()
        parser.feed(raw_html)
        title = " ".join(parser.title_parts).strip()[:160]
        raw_txt = "".join(parser.text_parts)
        lines = [ln.strip() for ln in raw_txt.splitlines() if len(ln.strip()) > 2]
        text = "\n".join(lines)[:32000]
        if not text:
            return {"ok": False, "error": "Sayfadan okunabilir metin çıkarılamadı.", "title": title, "text": "", "url": url}
        return {"ok": True, "title": title or url, "text": text, "url": url}
    except Exception as exc:
        return {"ok": False, "error": f"Web sayfası okunamadı: {str(exc)[:140]}", "title": "", "text": "", "url": url}


def _fmt_ts(sec: float) -> str:
    total = max(0, int(sec))
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def fetch_youtube_transcript(video_id: str) -> dict[str, Any]:
    """
    PC tarafında YouTube video başlığını ve mümkünse zaman damgalı transkripti çeker.
    youtube_transcript_api varsa onu, yoksa stdlib watch-page captionTracks / oEmbed kullanır.
    """
    vid = (video_id or "").strip()
    if not vid:
        return {"ok": False, "title": "", "author": "", "transcript": "", "has_transcript": False}

    title, author = "", ""
    try:
        oembed_raw = _http_get_text(
            f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={vid}&format=json",
            timeout=8,
        )
        oe = json.loads(oembed_raw)
        title = str(oe.get("title", "") or "")
        author = str(oe.get("author_name", "") or "")
    except Exception:
        pass

    # 1) Opsiyonel youtube_transcript_api
    try:
        from youtube_transcript_api import YouTubeTranscriptApi  # type: ignore
        segs = YouTubeTranscriptApi.get_transcript(vid, languages=["tr", "en", "de"])
        lines = [f"[{_fmt_ts(s.get('start', 0))}] {s.get('text', '').strip()}" for s in segs if s.get("text")]
        if lines:
            return {
                "ok": True,
                "title": title,
                "author": author,
                "transcript": "\n".join(lines)[:32000],
                "has_transcript": True,
            }
    except Exception:
        pass

    # 2) Stdlib captionTracks ayrıştırıcı
    try:
        watch_html = _http_get_text(f"https://www.youtube.com/watch?v={vid}", timeout=10)
        m = re.search(r'"captionTracks":(\[.*?\])', watch_html)
        if m:
            tracks = json.loads(m.group(1))
            chosen = None
            for lang in ("tr", "en"):
                for trk in tracks:
                    if str(trk.get("languageCode", "")).lower().startswith(lang):
                        chosen = trk
                        break
                if chosen:
                    break
            if not chosen and tracks:
                chosen = tracks[0]
            base_url = chosen.get("baseUrl", "") if chosen else ""
            if base_url:
                xml_txt = _http_get_text(base_url, timeout=10)
                root = ET.fromstring(xml_txt)
                lines = []
                for node in root.findall(".//text"):
                    st = float(node.attrib.get("start", "0") or 0)
                    txt = html.unescape((node.text or "").replace("\n", " ")).strip()
                    if txt:
                        lines.append(f"[{_fmt_ts(st)}] {txt}")
                if lines:
                    return {
                        "ok": True,
                        "title": title,
                        "author": author,
                        "transcript": "\n".join(lines)[:32000],
                        "has_transcript": True,
                    }
    except Exception:
        pass

    return {
        "ok": bool(title),
        "title": title,
        "author": author,
        "transcript": "",
        "has_transcript": False,
    }


def _build_url_action_prompt(kind: str, action: str, url: str, title: str, content: str, question: str = "") -> str:
    act = (action or "summarize").strip().lower()
    header = f"Kaynak ({'YouTube Videosu' if kind == 'youtube' else 'Web Makalesi'}): {url}\n"
    if title:
        header += f"Başlık: {title}\n"

    instructions = {
        "summarize": (
            "Bu içeriği Türkçe olarak net, akıcı ve yapılandırılmış şekilde özetle: "
            "1) Tek cümlede ana fikir, 2) 5-7 maddede kilit noktalar, 3) Çıkarılacak sonuçlar."
        ),
        "study_notes": (
            "Bu içerikten sınav/öğrenme odaklı düzenli Türkçe DERS NOTU çıkar: "
            "Temel Kavramlar, Adım Adım Açıklamalar, Formüller/Kurallar ve Dikkat Edilmesi Gerekenler."
        ),
        "timestamps": (
            "Bu YouTube videosu için zaman damgalı (MM:SS) bölüm haritası çıkar. "
            "Her bölüm için zaman damgası, başlık ve 1-2 cümlelik özet ver. "
            "Transkriptte kesin zaman damgası yoksa videonun ana akış bölümlerini sırala."
        ),
        "flashcards_quiz": (
            "Bu içerikten 5 adet Soru-Cevap Bilgi Kartı (Flashcard) ve ardından 3 adet 4 şıklı (A/B/C/D) "
            "kısa değerlendirme sorusu + cevap anahtarı üret."
        ),
        "audio_briefing": (
            "Bu içeriği sesli okunmaya (TTS) uygun, akıcı, doğal bir Türkçe sesli özet (Audio Briefing) metnine dönüştür. "
            "Markdown işaretleri (###, **, *) veya URL kullanma; doğrudan kulakla dinlenecek kısa paragraflar halinde yaz."
        ),
        "ask": f"Kullanıcının bu içerik hakkındaki sorusunu kaynak metne dayanarak net ve Türkçe yanıtla:\nSoru: {question or 'Ana fikir nedir?'}",
    }
    instr = instructions.get(act, instructions["summarize"])
    if content:
        return f"{header}\n{instr}\n\n--- İÇERİK ---\n{content}"
    return f"{header}\n{instr}\n(Not: Ham metin alınamadıysa URL ve web araması bilgisini kullanarak analiz et.)"


def analyze_url(
    url: str,
    action: str = "summarize",
    question: str = "",
    *,
    search_grounding: bool = True,
    system_instruction: str = "",
) -> dict[str, Any]:
    """YouTube videosu veya herhangi bir web/makale URL'sini seçilen aksiyonla analiz eder."""
    info = classify_url(url)
    kind = info["kind"]
    title = ""
    content = ""
    has_transcript = False

    if kind == "youtube":
        yt = fetch_youtube_transcript(info["video_id"])
        title = yt.get("title", "")
        content = yt.get("transcript", "")
        has_transcript = bool(yt.get("has_transcript"))
    else:
        art = fetch_web_article(info["url"])
        if not art.get("ok") and not search_grounding:
            return {"ok": False, "kind": kind, "url": info["url"], "error": art.get("error", "Sayfa okunamadı.")}
        title = art.get("title", "")
        content = art.get("text", "")

    prompt = _build_url_action_prompt(kind, action, info["url"], title, content, question=question)
    res = gemini_chat_extended(
        prompt,
        system_instruction=system_instruction,
        search_grounding=bool(search_grounding or not content),
    )
    return {
        "ok": res.get("ok", False),
        "kind": kind,
        "url": info["url"],
        "video_id": info["video_id"],
        "title": title or info["url"],
        "action": action,
        "has_transcript": has_transcript,
        "result": res.get("reply", ""),
        "sources": res.get("sources", []),
        "error": res.get("error", ""),
    }
