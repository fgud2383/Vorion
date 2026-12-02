"""
V.O.R.I.O.N — Sohbet İçi "İsviçre Çakısı" Dosya Dönüştürücü
Güvenlik:
  - Yalnızca izinli kullanıcı dizinlerinde (Downloads, Desktop, Documents, Pictures, VORION data, temp) çalışır.
  - Path Traversal (.. / sistem klasörleri) kesinlikle engellenir.
  - Harici araçlar (ffmpeg) yalnızca `shell=False` ve katı argüman listesiyle çağrılır.
Desteklenen işlemler:
  - Görsellerden tek PDF oluşturma (`images_to_pdf`)
  - Arka plan silme (`remove_background`: varsa rembg, yoksa akıllı köşe renk eşikleme)
  - Video sıkıştırma (`compress_video`: ffmpeg)
  - Ses gürültüsü temizleme (`denoise_audio`: ffmpeg afftdn)
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

from paths import data_path


def _allowed_roots() -> list[Path]:
    home = Path.home()
    roots = [
        home / "Downloads",
        home / "Desktop",
        home / "Documents",
        home / "Pictures",
        home / "Videos",
        home / "Music",
        data_path(),
        Path(tempfile.gettempdir()),
    ]
    out = []
    for r in roots:
        try:
            out.append(r.resolve())
        except Exception:
            continue
    return out


def is_path_allowed(target: str | Path) -> bool:
    try:
        resolved = Path(target).resolve()
    except Exception:
        return False
    for root in _allowed_roots():
        try:
            resolved.relative_to(root)
            return True
        except ValueError:
            continue
    return False


def _ensure_safe(path: str | Path) -> Path:
    p = Path(path).resolve()
    if not is_path_allowed(p):
        raise PermissionError(f"Güvenlik: İzinli kullanıcı dizini dışındaki yola erişim reddedildi: {p}")
    return p


def _out_dir() -> Path:
    d = data_path("converted")
    d.mkdir(parents=True, exist_ok=True)
    return d


def images_to_pdf(image_paths: list[str | Path], output_path: Path | None = None) -> dict[str, Any]:
    """Birden fazla görseli tek bir PDF dosyasında birleştirir."""
    from PIL import Image

    if not image_paths:
        return {"ok": False, "error": "En az bir görsel yolu belirtin."}
    pil_imgs: list[Image.Image] = []
    for raw in image_paths:
        p = _ensure_safe(raw)
        if not p.exists():
            return {"ok": False, "error": f"Dosya bulunamadı: {p.name}"}
        pil_imgs.append(Image.open(p).convert("RGB"))

    out = _ensure_safe(output_path) if output_path else _out_dir() / f"vorion_merged_{int(time.time())}.pdf"
    out.parent.mkdir(parents=True, exist_ok=True)
    pil_imgs[0].save(str(out), "PDF", save_all=True, append_images=pil_imgs[1:])
    return {"ok": True, "path": str(out), "pages": len(pil_imgs), "message": f"✓ {len(pil_imgs)} görsel tek PDF'de birleştirildi → {out.name}"}


def remove_background(image_path: str | Path, output_path: Path | None = None) -> dict[str, Any]:
    """Görselin arka planını kaldırıp şeffaf PNG üretir (varsa rembg, yoksa hafif köşe renk eşikleme)."""
    from PIL import Image

    src = _ensure_safe(image_path)
    if not src.exists():
        return {"ok": False, "error": f"Dosya bulunamadı: {src.name}"}
    out = _ensure_safe(output_path) if output_path else _out_dir() / f"{src.stem}_nobg_{int(time.time())}.png"
    out.parent.mkdir(parents=True, exist_ok=True)

    try:
        from rembg import remove as _rembg_remove  # type: ignore
        out.write_bytes(_rembg_remove(src.read_bytes()))
        return {"ok": True, "engine": "rembg", "path": str(out), "message": f"✓ Arka plan kaldırıldı (rembg) → {out.name}"}
    except Exception:
        pass

    # Yerleşik hafif yedek: köşe rengine yakın pikselleri şeffaf yap
    im = Image.open(src).convert("RGBA")
    px = im.load()
    w, h = im.size
    bg_r, bg_g, bg_b, _ = px[0, 0]
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if abs(r - bg_r) + abs(g - bg_g) + abs(b - bg_b) < 42:
                px[x, y] = (r, g, b, 0)
    im.save(str(out), "PNG")
    return {"ok": True, "engine": "pillow_chroma", "path": str(out), "message": f"✓ Arka plan temizlendi → {out.name}"}


def compress_video(video_path: str | Path, crf: int = 28, output_path: Path | None = None) -> dict[str, Any]:
    """FFmpeg ile videoyu kalite kaybını en aza indirerek sıkıştırır (shell=False)."""
    src = _ensure_safe(video_path)
    if not src.exists():
        return {"ok": False, "error": f"Video bulunamadı: {src.name}"}
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return {"ok": False, "error": "Video sıkıştırma için sistemde ffmpeg kurulu olmalıdır."}
    out = _ensure_safe(output_path) if output_path else _out_dir() / f"{src.stem}_compressed_{int(time.time())}.mp4"
    crf_val = str(max(18, min(36, int(crf))))
    r = subprocess.run(
        [ffmpeg, "-y", "-i", str(src), "-vcodec", "libx264", "-crf", crf_val, "-preset", "veryfast", "-acodec", "aac", str(out)],
        capture_output=True, text=True, timeout=300, shell=False,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if r.returncode != 0:
        return {"ok": False, "error": f"FFmpeg hata verdi: {(r.stderr or '')[:160]}"}
    return {"ok": True, "path": str(out), "message": f"✓ Video sıkıştırıldı → {out.name}"}


def denoise_audio(audio_path: str | Path, output_path: Path | None = None) -> dict[str, Any]:
    """FFmpeg afftdn filtresi ile ses dosyasındaki dip gürültüyü temizler (shell=False)."""
    src = _ensure_safe(audio_path)
    if not src.exists():
        return {"ok": False, "error": f"Ses dosyası bulunamadı: {src.name}"}
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return {"ok": False, "error": "Ses temizleme için sistemde ffmpeg kurulu olmalıdır."}
    out = _ensure_safe(output_path) if output_path else _out_dir() / f"{src.stem}_clean_{int(time.time())}.wav"
    r = subprocess.run(
        [ffmpeg, "-y", "-i", str(src), "-af", "afftdn=nf=-25", str(out)],
        capture_output=True, text=True, timeout=180, shell=False,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if r.returncode != 0:
        return {"ok": False, "error": f"Ses temizleme hatası: {(r.stderr or '')[:160]}"}
    return {"ok": True, "path": str(out), "message": f"✓ Ses gürültüsü temizlendi → {out.name}"}
