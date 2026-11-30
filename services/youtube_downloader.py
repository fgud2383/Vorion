"""
V.O.R.I.O.N — YouTube Video & Ses İndirici (yt-dlp, v2.5.1)
MP4 (1080p / 720p / 480p / En İyi) ve MP3 (320kbps / 192kbps / 128kbps)
formatlarında arka plan ilerleme raporlamalı indirme yapar.
"""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any, Callable

from services.url_analyzer import classify_url

VIDEO_QUALITIES = ("1080p", "720p", "480p", "best")
AUDIO_QUALITIES = ("320", "192", "128")


def get_downloads_dir() -> Path:
    d = Path.home() / "Downloads" / "VORION_Indirilenler"
    d.mkdir(parents=True, exist_ok=True)
    return d


def download_youtube(
    url: str,
    fmt: str = "mp4",
    quality: str = "720p",
    progress_cb: Callable[[int, str], None] | None = None,
) -> dict[str, Any]:
    """
    yt-dlp kullanarak YouTube videosunu MP4 veya MP3 olarak indirir.
    fmt: 'mp4' | 'mp3'
    quality: video için '1080p'|'720p'|'480p'|'best', ses için '320'|'192'|'128'
    """
    info = classify_url(url)
    if info.get("kind") != "youtube":
        return {"ok": False, "error": "Geçerli bir YouTube bağlantısı değil."}

    try:
        import yt_dlp
    except Exception:
        return {"ok": False, "error": "yt-dlp paketi kurulu değil (pip install yt-dlp)."}

    def _prog(pct: int, msg: str) -> None:
        if callable(progress_cb):
            try:
                progress_cb(pct, msg)
            except Exception:
                pass

    out_dir = get_downloads_dir()
    fmt_clean = "mp3" if str(fmt or "").strip().lower() == "mp3" else "mp4"
    q_clean = str(quality or ("192" if fmt_clean == "mp3" else "720p")).strip().lower().replace("kbps", "")
    has_ffmpeg = bool(shutil.which("ffmpeg"))

    saved_files: list[str] = []

    def _hook(d: dict[str, Any]) -> None:
        st = d.get("status")
        if st == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            dl = d.get("downloaded_bytes") or 0
            pct = int(min(95, (dl / total) * 90)) if total else 35
            _prog(pct, f"İndiriliyor... %{pct}")
        elif st == "finished":
            fn = d.get("filename")
            if fn:
                saved_files.append(str(fn))
            _prog(96, "Dosya işleniyor...")

    ydl_opts: dict[str, Any] = {
        "outtmpl": str(out_dir / "%(title).90s [%(id)s].%(ext)s"),
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "progress_hooks": [_hook],
        "restrictfilenames": False,
    }

    if fmt_clean == "mp3":
        bitrate = q_clean if q_clean in AUDIO_QUALITIES else "192"
        ydl_opts["format"] = "bestaudio/best"
        if has_ffmpeg:
            ydl_opts["postprocessors"] = [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": bitrate,
            }]
    else:
        height_map = {"1080p": 1080, "720p": 720, "480p": 480}
        h = height_map.get(q_clean)
        if has_ffmpeg:
            ydl_opts["format"] = (
                f"bestvideo[height<={h}][ext=mp4]+bestaudio[ext=m4a]/best[height<={h}][ext=mp4]/best[height<={h}]/best"
                if h else "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best"
            )
            ydl_opts["merge_output_format"] = "mp4"
        else:
            ydl_opts["format"] = (
                f"best[height<={h}][ext=mp4]/best[height<={h}]/best[ext=mp4]/best"
                if h else "best[ext=mp4]/best"
            )

    _prog(8, "YouTube video bilgisi alınıyor...")
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            meta = ydl.extract_info(info["url"], download=True)
            title = str((meta or {}).get("title") or info["video_id"])
            final_path = ""
            if saved_files:
                cand = Path(saved_files[-1])
                if fmt_clean == "mp3" and has_ffmpeg and cand.with_suffix(".mp3").exists():
                    final_path = str(cand.with_suffix(".mp3"))
                else:
                    final_path = str(cand)
            if not final_path:
                prepared = ydl.prepare_filename(meta) if meta else ""
                final_path = str(prepared)
        _prog(100, "İndirme tamamlandı!")
        return {
            "ok": True,
            "title": title,
            "format": fmt_clean,
            "quality": q_clean,
            "file_path": final_path,
            "folder": str(out_dir),
            "message": f"✅ '{title}' ({fmt_clean.upper()} / {q_clean}) indirildi → {final_path or out_dir}",
        }
    except Exception as exc:
        return {"ok": False, "error": f"YouTube indirme hatası: {exc}", "folder": str(out_dir)}
