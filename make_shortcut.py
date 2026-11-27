"""
VORION kısayol yardımcıları — Windows sürümü.

macOS sürümü .app/.command ve LaunchAgent plist üretiyordu; Windows'ta
bunların karşılığı .lnk kısayollarıdır:
  - Masaüstü kısayolu  → Desktop\\VORION.lnk
  - Açılışta başlat     → Başlangıç klasörü\\VORION.lnk

PowerShell WScript.Shell kullanılır, ek bağımlılık gerekmez.
Kısayollar pythonw.exe ile main.py'yi konsolsuz başlatır.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from paths import resource_dir

BASE_DIR = resource_dir()
_CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _desktop_dir() -> Path:
    """OneDrive masaüstü veya klasik masaüstünü bulur."""
    candidates = []
    one = os.environ.get("OneDrive") or os.environ.get("OneDriveConsumer")
    if one:
        candidates.append(Path(one) / "Desktop")
    candidates.append(Path(os.environ.get("USERPROFILE", str(Path.home()))) / "Desktop")
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return candidates[-1]


def _startup_dir() -> Path:
    """Windows Başlangıç klasörü (açılışta otomatik çalışanlar)."""
    return (
        Path(os.environ.get("APPDATA", str(Path.home())))
        / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
    )


def _pythonw() -> str:
    """Konsolsuz başlatma için pythonw.exe, yoksa python.exe."""
    exe = Path(sys.executable)
    pyw = exe.with_name("pythonw.exe")
    return str(pyw if pyw.exists() else exe)


def _write_shortcut(link_path: Path) -> Path:
    """Verilen yola VORION .lnk kısayolu yazar."""
    link_path.parent.mkdir(parents=True, exist_ok=True)

    if getattr(sys, "frozen", False):
        # PyInstaller ile paketlenmiş .exe içinden çalışıyor: kısayol
        # doğrudan bu .exe'yi hedeflemeli, pythonw/main.py'ye gerek yok.
        target = sys.executable
        arguments = ""
        icon_line = f"$s.IconLocation = '{target}'; "
        working_dir = Path(sys.executable).resolve().parent
    else:
        target = _pythonw()
        main_py = BASE_DIR / "main.py"
        arguments = f"$s.Arguments = '\"{main_py}\"'; "
        icon_line = ""
        ico_candidate = BASE_DIR / "Icon" / "vorion.ico"
        if ico_candidate.exists():
            icon_line = f"$s.IconLocation = '{ico_candidate}'; "
        working_dir = BASE_DIR

    ps_script = (
        "$ws = New-Object -ComObject WScript.Shell; "
        f"$s = $ws.CreateShortcut('{link_path}'); "
        f"$s.TargetPath = '{target}'; "
        f"{arguments}"
        f"$s.WorkingDirectory = '{working_dir}'; "
        f"$s.Description = 'VORION'; "
        f"{icon_line}"
        "$s.Save()"
    )

    result = subprocess.run(
        ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps_script],
        capture_output=True,
        text=True,
        timeout=20,
        creationflags=_CREATE_NO_WINDOW,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip()
        raise RuntimeError(detail or "Kısayol oluşturulamadı.")
    return link_path


# ── Masaüstü kısayolu ────────────────────────────────────────────────────────
def desktop_shortcut_path() -> Path:
    return _desktop_dir() / "VORION.lnk"


def create_desktop_shortcut() -> Path:
    _remove_legacy_shortcuts()
    return _write_shortcut(desktop_shortcut_path())


# ── Açılışta başlat (Başlangıç klasörü) ──────────────────────────────────────
def startup_shortcut_path() -> Path:
    return _startup_dir() / "VORION.lnk"


def _remove_legacy_shortcuts() -> None:
    """Eski sürümden kalan JARVIS.lnk kısayollarını temizler."""
    for legacy in (_desktop_dir() / "JARVIS.lnk", _startup_dir() / "JARVIS.lnk"):
        try:
            if legacy.exists():
                legacy.unlink()
        except Exception:
            pass


def create_startup_shortcut() -> Path:
    _remove_legacy_shortcuts()
    return _write_shortcut(startup_shortcut_path())


def remove_startup_shortcut() -> None:
    path = startup_shortcut_path()
    if path.exists():
        path.unlink()


if __name__ == "__main__":
    created = create_desktop_shortcut()
    print(f"Masaüstü kısayolu oluşturuldu: {created}")
