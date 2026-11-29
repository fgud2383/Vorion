"""
V.O.R.I.O.N v2.0 — Akıllı Dosya Düzenleyici (Zero-Trust Allowlist + Path-Traversal Korumalı)
Yalnızca kullanıcının izin verdiği klasörde (varsayılan: İndirilenler) dosyaları uzantılarına göre
güvenli alt klasörlere taşır; sistem klasörlerine veya `../` yollarına asla dokunmaz.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from core.security_crypto import AuditLogger

EXTENSION_CATEGORIES = {
    "PDF_Belgeler": {".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx"},
    "Gorseller": {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".svg", ".heic"},
    "Arsivler": {".zip", ".rar", ".7z", ".tar", ".gz", ".bz2"},
    "3D_Modeller": {".stl", ".obj", ".3mf", ".step", ".stp", ".f3d", ".blend", ".gcode"},
    "Kod_ve_Metin": {".py", ".js", ".ts", ".html", ".css", ".json", ".md", ".txt", ".csv", ".ino", ".cpp"},
    "Kurulumlar": {".exe", ".msi", ".dmg", ".apk", ".pkg"},
    "Medya": {".mp4", ".mkv", ".mov", ".avi", ".mp3", ".wav", ".flac", ".ogg"},
}


def _category_for_ext(ext: str) -> str:
    low = (ext or "").lower()
    for cat, exts in EXTENSION_CATEGORIES.items():
        if low in exts:
            return cat
    return "Diger"


def organize_folder_safe(
    target_folder: Path | None = None,
    allowed_roots: list[Path] | None = None,
    audit_logger: AuditLogger | None = None,
) -> str:
    """Sadece izinli klasör içindeki üst seviye dosyaları kategorilere ayırır."""
    downloads = (Path.home() / "Downloads").resolve()
    roots = [Path(r).resolve() for r in (allowed_roots or [downloads])]
    target = (Path(target_folder) if target_folder else downloads).resolve()

    if not any(target == r or r in target.parents for r in roots):
        if audit_logger:
            audit_logger.write("ORG_DENY", action_id="ORGANIZE_DOWNLOADS", status="REJECTED", detail=str(target))
        raise ValueError(f"Güvenlik: '{target}' izinli düzenleme klasörleri dışında (Path Traversal engellendi).")

    if not target.exists() or not target.is_dir():
        return f"Klasör bulunamadı: {target}"

    moved = 0
    summary: dict[str, int] = {}
    for entry in list(target.iterdir()):
        if not entry.is_file() or entry.is_symlink():
            continue
        if entry.name.startswith(".") or entry.suffix.lower() in (".crdownload", ".part", ".tmp"):
            continue
        cat = _category_for_ext(entry.suffix)
        dest_dir = target / cat
        dest_dir.mkdir(exist_ok=True)
        dest = dest_dir / entry.name
        idx = 1
        while dest.exists():
            dest = dest_dir / f"{entry.stem}_{idx}{entry.suffix}"
            idx += 1
        # Kesin hedef yolu doğrulaması
        if target not in dest.resolve().parents:
            continue
        shutil.move(str(entry), str(dest))
        moved += 1
        summary[cat] = summary.get(cat, 0) + 1

    if audit_logger:
        audit_logger.write("ORGANIZE_OK", action_id="ORGANIZE_DOWNLOADS", status="EXECUTED", detail=f"moved={moved} dir={target.name}")

    if moved == 0:
        return f"'{target.name}' klasöründe düzenlenecek yeni dosya bulunamadı."
    parts = ", ".join(f"{k}: {v}" for k, v in sorted(summary.items()))
    return f"'{target.name}' klasöründe {moved} dosya düzenlendi ({parts})."
