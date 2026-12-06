"""
V.O.R.I.O.N — YouTube Video & Ses İndirici (yt-dlp + Otomatik Güncelleyici)
- MP4 (1080p / 720p / 480p / En İyi) ve MP3 (320 / 192 / 128 kbps) indirme.
- Tek tıkla veya algoritma/HTTP 403 hatasında otomatik `yt-dlp -U` / pip güncellemesi.
- İptal edilebilir arka plan görev kuyruğu (`cancel_check`) desteği.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

from services.url_analyzer import classify_url

VIDEO_QUALITIES = ("1080p", "720p", "480p", "best")
AUDIO_QUALITIES = ("320", "192", "128")

_ALGO_ERROR_HINTS = (
    "403", "forbidden", "signature", "nsig", "extractor", "unable to extract",
    "sign in to confirm", "po token", "jsinterp", "player", "http error",
)


def get_downloads_dir() -> Path:
    """
    Windows'ta OneDrive/bağlama noktası (WinError 448) hatalarını önleyerek
    güvenli ve yazılabilir indirme klasörü döndürür.
    """
    import os
    from paths import data_path

    candidates = [
        Path(os.path.expandvars(r"%USERPROFILE%\Downloads\VORION_Indirilenler")),
        data_path("downloads"),
    ]
    for d in candidates:
        try:
            d.mkdir(parents=True, exist_ok=True)
            probe = d / ".vorion_write_test"
            probe.write_bytes(b"ok")
            probe.unlink(missing_ok=True)
            return d
        except OSError:
            continue
    fallback = data_path("downloads")
    fallback.mkdir(parents=True, exist_ok=True)
    return fallback


def update_yt_dlp(progress_cb: Callable[[int, str], None] | None = None) -> dict[str, Any]:
    """
    yt-dlp ikilisini veya Python paketini en güncel sürüme yükseltir.
    - Önce varsa harici `yt-dlp -U` dener.
    - Kaynak/venv kurulumunda `python -m pip install -U yt-dlp` çalıştırır.
    """
    def _prog(pct: int, msg: str) -> None:
        if callable(progress_cb):
            try:
                progress_cb(pct, msg)
            except Exception:
                pass

    _prog(15, "yt-dlp güncelleniyor...")
    creation = getattr(subprocess, "CREATE_NO_WINDOW", 0)

    # 1. Kurulu yt-dlp CLI ikilisi varsa -U dene
    yt_bin = shutil.which("yt-dlp")
    if yt_bin and not getattr(sys, "frozen", False):
        pass  # venv içindeysek pip daha güvenilirdir

    if getattr(sys, "frozen", False):
        if yt_bin:
            try:
                r = subprocess.run([yt_bin, "-U"], capture_output=True, text=True, timeout=60, creationflags=creation)
                out = (r.stdout or r.stderr or "").strip()
                if r.returncode == 0:
                    _prog(100, "yt-dlp güncellendi.")
                    return {"ok": True, "message": f"yt-dlp güncellendi: {out[:160]}"}
            except Exception as exc:
                return {"ok": False, "error": f"yt-dlp güncellenemedi: {exc}"}
        return {"ok": False, "error": "Paketli sürümde harici yt-dlp.exe bulunamadı; yeni V.O.R.I.O.N sürümünü yükleyin."}

    try:
        r = subprocess.run(
            [sys.executable, "-m", "pip", "install", "--upgrade", "--quiet", "yt-dlp"],
            capture_output=True,
            text=True,
            timeout=90,
            creationflags=creation,
        )
        if r.returncode == 0:
            _prog(100, "yt-dlp en son sürüme güncellendi!")
            return {"ok": True, "message": "yt-dlp başarıyla en son sürüme güncellendi."}
        err = (r.stderr or r.stdout or "pip hatası").strip()
        return {"ok": False, "error": f"yt-dlp güncelleme hatası: {err[:180]}"}
    except Exception as exc:
        return {"ok": False, "error": f"yt-dlp güncellenemedi: {exc}"}


def _find_ffmpeg_binary() -> str:
    """PATH, WinGet, Scoop, Chocolatey veya imageio_ffmpeg üzerinden ffmpeg ikilisini bulur."""
    import os
    found = shutil.which("ffmpeg")
    if found:
        return found
    win_candidates = [
        os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Links\ffmpeg.exe"),
        r"C:\ffmpeg\bin\ffmpeg.exe",
        os.path.expandvars(r"%USERPROFILE%\scoop\shims\ffmpeg.exe"),
        r"C:\ProgramData\chocolatey\bin\ffmpeg.exe",
    ]
    for cand in win_candidates:
        if cand and Path(cand).is_file():
            return cand
    try:
        import imageio_ffmpeg  # type: ignore[import-not-found]
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        if exe and Path(exe).is_file():
            return exe
    except Exception:
        pass
    return ""


def _looks_like_algo_error(err_text: str) -> bool:
    low = str(err_text or "").lower()
    return any(h in low for h in _ALGO_ERROR_HINTS)


def download_youtube(
    url: str,
    fmt: str = "mp4",
    quality: str = "720p",
    progress_cb: Callable[[int, str], None] | None = None,
    cancel_check: Callable[[], bool] | None = None,
    auto_update_on_error: bool = True,
) -> dict[str, Any]:
    """
    yt-dlp kullanarak YouTube videosunu MP4 veya MP3 olarak indirir.
    Algoritma/HTTP 403 hatasında otomatik `yt-dlp` güncellemesi yapıp 1 kez yeniden dener.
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
    ffmpeg_bin = _find_ffmpeg_binary()
    has_ffmpeg = bool(ffmpeg_bin)
    # Playlist (&list=...) parametrelerinin tekil video indirmesini bozmaması için kanonik URL kullan
    target_url = f"https://www.youtube.com/watch?v={info['video_id']}" if info.get("video_id") else info["url"]

    def _attempt_download(client_profile: str = "default") -> dict[str, Any]:
        saved_files: list[str] = []

        def _hook(d: dict[str, Any]) -> None:
            if callable(cancel_check) and cancel_check():
                raise RuntimeError("Kullanıcı tarafından iptal edildi.")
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

        import tempfile as _tf
        ydl_opts: dict[str, Any] = {
            "outtmpl": "%(title).80s [%(id)s].%(ext)s",
            "paths": {"home": str(out_dir), "temp": _tf.gettempdir()},
            "cachedir": False,
            "windowsfilenames": True,
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
            "nocheckcertificate": True,
            "retries": 3,
            "fragment_retries": 3,
            "socket_timeout": 20,
            "progress_hooks": [_hook],
            "restrictfilenames": False,
        }
        if ffmpeg_bin:
            ydl_opts["ffmpeg_location"] = ffmpeg_bin

        if client_profile == "mobile_fallback":
            ydl_opts["extractor_args"] = {
                "youtube": {
                    "player_client": ["ios", "android", "tv", "web"],
                }
            }

        if fmt_clean == "mp3":
            bitrate = q_clean if q_clean in AUDIO_QUALITIES else "192"
            ydl_opts["format"] = "bestaudio[ext=m4a]/bestaudio/best"
            if has_ffmpeg:
                ydl_opts["postprocessors"] = [{
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": bitrate,
                }]
        else:
            height_map = {"1080p": 1080, "720p": 720, "480p": 480}
            h = height_map.get(q_clean)
            if has_ffmpeg and client_profile != "progressive_only":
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
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            meta = ydl.extract_info(target_url, download=True)
            if isinstance(meta, dict) and "entries" in meta and meta["entries"]:
                meta = next((e for e in meta["entries"] if e), meta)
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
                if fmt_clean == "mp3" and has_ffmpeg and prepared:
                    mp3_p = Path(prepared).with_suffix(".mp3")
                    final_path = str(mp3_p if mp3_p.exists() else prepared)
                else:
                    final_path = str(prepared)
        actual_ext = Path(final_path).suffix.lstrip(".").upper() if final_path else fmt_clean.upper()
        _prog(100, "İndirme tamamlandı!")
        return {
            "ok": True,
            "title": title,
            "format": actual_ext.lower(),
            "quality": q_clean,
            "file_path": final_path,
            "folder": str(out_dir),
            "message": f"✅ '{title}' ({actual_ext} / {q_clean}) indirildi → {final_path or out_dir}",
        }

    try:
        return _attempt_download("default")
    except Exception as exc:
        err_str = str(exc)
        if "iptal edildi" in err_str.lower():
            return {"ok": False, "cancelled": True, "error": "İndirme iptal edildi.", "folder": str(out_dir)}
        # 2. Aşama: YouTube web istemci 403 / SABR / format kısıtlamasına karşı iOS/Android istemci profiliyle hemen yeniden dene
        try:
            _prog(14, "Alternatif YouTube akış profiliyle yeniden deneniyor...")
            return _attempt_download("mobile_fallback")
        except Exception as exc_fb:
            err_str = str(exc_fb)
            if "iptal edildi" in err_str.lower():
                return {"ok": False, "cancelled": True, "error": "İndirme iptal edildi.", "folder": str(out_dir)}
        # 3. Aşama: yt-dlp güncellemesi yapıp son kez dene
        if auto_update_on_error and _looks_like_algo_error(err_str):
            _prog(18, "YouTube algoritması güncelleniyor (yt-dlp)...")
            upd = update_yt_dlp()
            if upd.get("ok"):
                try:
                    import importlib
                    importlib.reload(yt_dlp)
                    return _attempt_download("mobile_fallback")
                except Exception as exc2:
                    return {"ok": False, "error": f"yt-dlp güncellendi ancak indirme başarısız: {exc2}", "folder": str(out_dir)}
        return {"ok": False, "error": f"YouTube indirme hatası: {err_str}", "folder": str(out_dir)}
