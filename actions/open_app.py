"""
Uygulama açma — Windows için os.startfile / start komutu ile çalışır.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys

MAC_APP_ALIASES = {
    "safari":           "Safari",
    "chrome":           "Google Chrome",
    "google chrome":    "Google Chrome",
    "firefox":          "Firefox",
    "terminal":         "Terminal",
    "finder":           "Finder",
    "dosya gezgini":    "Finder",
    "spotify":          "Spotify",
    "vscode":           "Visual Studio Code",
    "vs code":          "Visual Studio Code",
    "code":             "Visual Studio Code",
    "discord":          "Discord",
    "slack":            "Slack",
    "whatsapp":         "WhatsApp",
    "telegram":         "Telegram",
    "zoom":             "zoom.us",
    "notes":            "Notes",
    "notlar":           "Notes",
    "not defteri":      "Notes",
    "calculator":       "Calculator",
    "hesap makinesi":   "Calculator",
    "settings":         "System Settings",
    "ayarlar":          "System Settings",
    "photos":           "Photos",
    "fotoğraflar":      "Photos",
    "maps":             "Maps",
    "haritalar":        "Maps",
    "mail":             "Mail",
    "calendar":         "Calendar",
    "takvim":           "Calendar",
    "music":            "Music",
    "müzik":            "Music",
    "notion":           "Notion",
}


APP_ALIASES = {
    "edge":              "msedge",
    "microsoft edge":    "msedge",
    "chrome":            "chrome",
    "google chrome":     "chrome",
    "firefox":           "firefox",
    "terminal":          "cmd",
    "cmd":               "cmd",
    "powershell":        "powershell",
    "explorer":          "explorer",
    "dosya gezgini":     "explorer",
    "file explorer":     "explorer",
    "spotify":           "Spotify",
    "spotifay":          "Spotify",
    "spotifi":           "Spotify",
    "vscode":            "code",
    "vs code":           "code",
    "code":              "code",
    "discord":           "Discord",
    "slack":             "Slack",
    "whatsapp":          "WhatsApp",
    "telegram":          "Telegram",
    "zoom":              "Zoom",
    "notepad":           "notepad",
    "notlar":            "notepad",
    "not defteri":       "notepad",
    "word":              "winword",
    "excel":             "excel",
    "powerpoint":        "powerpnt",
    "calculator":        "calc",
    "hesap makinesi":    "calc",
    "task manager":      "taskmgr",
    "görev yöneticisi":  "taskmgr",
    "settings":          "ms-settings:",
    "ayarlar":           "ms-settings:",
    "paint":             "mspaint",
    "wordpad":           "wordpad",
    "snipping tool":     "SnippingTool",
    "ekran alıntısı":    "SnippingTool",
    "photos":            "ms-photos:",
    "fotoğraflar":       "ms-photos:",
    "maps":              "bingmaps:",
    "haritalar":         "bingmaps:",
    "mail":              "outlookmail:",
    "calendar":          "outlookcal:",
    "takvim":            "outlookcal:",
    "store":             "ms-windows-store:",
    "mağaza":            "ms-windows-store:",
    "music":             "mswindowsmusic:",
    "müzik":             "mswindowsmusic:",
    "notion":            "Notion",
    "steam":             "steam",
    "stim":              "steam",
    "sitim":             "steam",
    "istim":             "steam",
    "epic games":        "EpicGamesLauncher",
    "valorant":          "RiotClientServices",
    "lol":               "RiotClientServices",
    "league of legends": "RiotClientServices",
    "obs":               "obs64",
}

URI_SCHEMES = {
    "ms-settings:", "ms-photos:", "bingmaps:", "outlookmail:",
    "outlookcal:", "ms-windows-store:", "mswindowsmusic:", "steam:", "spotify:",
}


def _strip_turkish_accusative(raw: str) -> str:
    """Türkçe belirtme eklerini ('Steami', 'Steam'i', 'Steam ı', 'Discordu', 'Chrome'u') temizler."""
    import re
    s = (raw or "").strip().lower()
    if not s:
        return ""
    if s in APP_ALIASES or s in MAC_APP_ALIASES:
        return s
    # "steam'i", "steam’ı", "steam ı", "steam i"
    s2 = re.sub(r"(?:['’]\s*|\s+)(yi|yı|yu|yü|i|ı|u|ü)$", "", s).strip()
    if s2 in APP_ALIASES or s2 in MAC_APP_ALIASES:
        return s2
    # Bitişik ek: "steami", "discordu", "chromu", "spotifyi"
    for suf in ("yi", "yı", "yu", "yü", "i", "ı", "u", "ü"):
        if len(s) > len(suf) + 2 and s.endswith(suf):
            stem = s[:-len(suf)]
            if stem in APP_ALIASES or stem in MAC_APP_ALIASES:
                return stem
    return s2 or s


def _launch_steam_windows() -> tuple[bool, str]:
    """Steam'i Windows Kayıt Defteri, standart kurulum yolları veya steam:// protokolü ile gerçekten başlatır."""
    from pathlib import Path
    candidates: list[Path] = []
    # 1) Windows Registry (HKCU\Software\Valve\Steam)
    try:
        import winreg
        for hive, sub in (
            (winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Valve\Steam"),
        ):
            try:
                with winreg.OpenKey(hive, sub) as k:
                    for val_name in ("SteamExe", "InstallPath", "SteamPath"):
                        try:
                            val, _ = winreg.QueryValueEx(k, val_name)
                            if val:
                                p = Path(str(val).replace("/", "\\"))
                                if p.is_dir():
                                    p = p / "steam.exe"
                                candidates.append(p)
                        except OSError:
                            pass
            except OSError:
                pass
    except Exception:
        pass

    # 2) Standart kurulum yolları
    for p_str in (
        r"C:\Program Files (x86)\Steam\steam.exe",
        r"C:\Program Files\Steam\steam.exe",
        r"D:\Steam\steam.exe",
        r"E:\Steam\steam.exe",
    ):
        candidates.append(Path(p_str))

    seen: set[str] = set()
    for exe in candidates:
        key = str(exe).lower()
        if key in seen:
            continue
        seen.add(key)
        if exe.is_file():
            try:
                subprocess.Popen([str(exe)], shell=False)
                return True, f"Steam başlatıldı ({exe})."
            except Exception:
                pass

    # 3) steam:// protokolü
    try:
        os.startfile("steam://open/main")
        return True, "Steam başlatıldı (steam://open/main)."
    except Exception as exc:
        return False, f"Steam bulunamadı veya açılamadı: {exc}"


def _launch_windows_uwp_by_name(query: str) -> tuple[bool, str]:
    """Windows Microsoft Store / Başlat Menüsü uygulamalarını (Spotify, WhatsApp vb.) AppID ile başlatır."""
    clean = "".join(ch for ch in str(query or "") if ch.isalnum() or ch in " ._-").strip()
    if not clean:
        return False, ""
    try:
        ps_cmd = (
            f"$a = Get-StartApps | Where-Object {{ $_.Name -like '*{clean}*' }} | Select-Object -First 1; "
            "if ($a) { Write-Output $a.AppID }"
        )
        res = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_cmd],
            capture_output=True, text=True, timeout=6,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        app_id = (res.stdout or "").strip().splitlines()[0].strip() if res.stdout else ""
        if app_id:
            subprocess.Popen(["explorer.exe", f"shell:AppsFolder\\{app_id}"], shell=False)
            return True, f"{query} başlatıldı."
    except Exception:
        pass
    return False, ""


def _launch_spotify_windows() -> tuple[bool, str]:
    """Spotify'ı masaüstü exe, WindowsApps (Microsoft Store), spotify: protokolü veya UWP AppID ile kesin açar."""
    from pathlib import Path
    appdata = os.environ.get("APPDATA", "")
    localapp = os.environ.get("LOCALAPPDATA", "")
    candidates = [
        Path(appdata) / "Spotify" / "Spotify.exe" if appdata else None,
        Path(localapp) / "Microsoft" / "WindowsApps" / "Spotify.exe" if localapp else None,
        Path(localapp) / "Spotify" / "Spotify.exe" if localapp else None,
        Path(r"C:\Program Files\Spotify\Spotify.exe"),
    ]
    for exe in candidates:
        if exe and exe.is_file():
            try:
                subprocess.Popen([str(exe)], shell=False)
                return True, f"Spotify açıldı ({exe.name})."
            except Exception:
                pass

    # Microsoft Store / UWP AppID
    ok_uwp, msg_uwp = _launch_windows_uwp_by_name("Spotify")
    if ok_uwp:
        return True, msg_uwp

    # spotify: URI protokolü (Windows Store Spotify için en güvenilir yol)
    try:
        os.startfile("spotify:")
        return True, "Spotify açıldı."
    except Exception as exc:
        return False, f"Spotify masaüstü uygulaması bulunamadı ({exc})."


def _launch_discord_windows() -> tuple[bool, str]:
    """Discord'u Windows'ta 'bulunamıyor' hata penceresi çıkarmadan doğrudan Update.exe / app-* / Başlat Menüsü ile açar."""
    from pathlib import Path
    localapp = os.environ.get("LOCALAPPDATA", "")
    if localapp:
        discord_dir = Path(localapp) / "Discord"
        update_exe = discord_dir / "Update.exe"
        if update_exe.is_file():
            try:
                subprocess.Popen(
                    [str(update_exe), "--processStart", "Discord.exe"],
                    shell=False,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                return True, "Discord açıldı."
            except Exception:
                pass
        if discord_dir.is_dir():
            for app_dir in sorted(discord_dir.glob("app-*"), reverse=True):
                exe = app_dir / "Discord.exe"
                if exe.is_file():
                    try:
                        subprocess.Popen([str(exe)], shell=False)
                        return True, "Discord açıldı."
                    except Exception:
                        pass

    ok_uwp, msg_uwp = _launch_windows_uwp_by_name("Discord")
    if ok_uwp:
        return True, msg_uwp

    try:
        import webbrowser
        webbrowser.open("https://discord.com/app")
        return True, "Discord masaüstü uygulaması bulunamadı, tarayıcıda açıldı."
    except Exception as exc:
        return False, f"Discord açılamadı: {exc}"


def open_app(app_name: str) -> str:
    if not app_name:
        return "Uygulama adı belirtilmedi."

    normalized = _strip_turkish_accusative(app_name)
    if sys.platform == "darwin":
        mac_target = MAC_APP_ALIASES.get(normalized, app_name)
        try:
            res = subprocess.run(["open", "-a", mac_target], capture_output=True, text=True, timeout=10)
            if res.returncode == 0:
                return f"{app_name} açıldı."
        except Exception as e:
            return f"'{app_name}' açılamadı: {e}"
        return f"'{app_name}' Mac üzerinde bulunamadı."

    # Steam, Spotify & Discord özel güvenilir başlatıcılar (Windows 'bulunamıyor' uyarısını önler)
    if normalized in ("steam", "stim", "sitim", "istim"):
        ok, msg = _launch_steam_windows()
        return msg
    if normalized in ("spotify", "spotifay", "spotifi"):
        ok, msg = _launch_spotify_windows()
        return msg
    if normalized in ("discord", "diskord", "dc"):
        ok, msg = _launch_discord_windows()
        return msg

    resolved = APP_ALIASES.get(normalized, normalized or app_name)

    # URI scheme (ms-settings: vb.)
    if any(resolved.startswith(scheme) for scheme in URI_SCHEMES):
        try:
            os.startfile(resolved)
            return f"{app_name} açıldı."
        except Exception as e:
            return f"'{app_name}' açılamadı: {e}"

    # PATH'teki executable
    exe_path = shutil.which(resolved)
    if exe_path:
        try:
            subprocess.Popen([exe_path], shell=False)
            return f"{app_name} açıldı."
        except Exception as e:
            return f"'{app_name}' açılamadı: {e}"

    # start komutu (Windows shell'i aracılığıyla)
    try:
        result = subprocess.run(
            f'start "" "{resolved}"',
            shell=True,
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode == 0:
            return f"{app_name} açıldı."
    except Exception:
        pass

    # Windows Store / Başlat Menüsü (UWP) yedeği
    ok_uwp, msg_uwp = _launch_windows_uwp_by_name(resolved)
    if ok_uwp:
        return msg_uwp

    # os.startfile son çare
    try:
        os.startfile(resolved)
        return f"{app_name} açıldı."
    except Exception as e:
        return f"'{app_name}' bulunamadı veya açılamadı: {e}"
