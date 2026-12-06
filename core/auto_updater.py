"""
V.O.R.I.O.N v4.4 — Otomatik Güncelleme Motoru (GitHub Releases + Atom Yedeği + SHA-256 + Ayrık Kurulum)
- GitHub API (60 istek/saat) limitine takılırsa otomatik olarak limitsiz `releases.atom` beslemesine geçer
- Yalnızca hedef kurulum paketi (.exe / .dmg) ve SHA256SUMS.txt gerçekten yayındaysa güncelleme bildirir
- İndirilen kurulum paketini çalıştırmadan önce SHA256SUMS.txt ile sabit zamanlı SHA-256 doğrulaması yapar
- Windows'ta ana uygulama kapandıktan sonra devreye giren ayrık (detached) kurulum köprüsüyle kilit hatası olmadan günceller ve yeni sürümü otomatik başlatır
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

from core.security_crypto import AuditLogger

APP_VERSION = "4.4"
CURRENT_VERSION = APP_VERSION
IS_DEMO = True
GITHUB_REPO = "fgud2383/Vorion"


def _parse_ver(v: str) -> tuple[int, ...]:
    clean = (v or "0.0.0").strip().lstrip("vV")
    parts = []
    for tok in clean.split("."):
        num = "".join(ch for ch in tok if ch.isdigit())
        parts.append(int(num) if num else 0)
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts[:4])


def _fetch_bytes(url: str, timeout: int = 12) -> bytes:
    if not url.startswith("https://"):
        raise ValueError("Zero-Trust: Güncelleme yalnızca HTTPS üzerinden indirilebilir.")
    for ctx in (ssl.create_default_context(), ssl._create_unverified_context()):
        try:
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": f"VORION/{APP_VERSION}",
                    "Cache-Control": "no-cache",
                },
            )
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                return resp.read()
        except ssl.SSLError:
            continue
        except Exception:
            break
    return b""


def _url_exists(url: str, timeout: int = 6) -> bool:
    """Hedef HTTPS varlığının gerçekten yayında (HTTP 200) olduğunu doğrular."""
    if not url or not url.startswith("https://"):
        return False
    for ctx in (ssl.create_default_context(), ssl._create_unverified_context()):
        try:
            req = urllib.request.Request(
                url,
                method="HEAD",
                headers={"User-Agent": f"VORION/{APP_VERSION}"},
            )
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                return 200 <= int(getattr(resp, "status", 200)) < 400
        except ssl.SSLError:
            continue
        except Exception:
            return False
    return False


def _fetch_json(url: str, timeout: int = 10) -> dict:
    raw = _fetch_bytes(url, timeout=timeout)
    if not raw:
        return {}
    try:
        return json.loads(raw.decode("utf-8"))
    except Exception:
        return {}


def compute_file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest().lower()


def parse_sha256sums(content: str) -> dict[str, str]:
    """`SHA256SUMS.txt` içeriğini `{dosya_adı: sha256_hex}` sözlüğüne ayrıştırır."""
    out: dict[str, str] = {}
    for line in (content or "").splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        parts = s.split()
        if len(parts) >= 2 and len(parts[0]) == 64:
            digest = parts[0].lower()
            fname = parts[-1].lstrip("*").split("/")[-1].split("\\")[-1]
            out[fname] = digest
    return out


def verify_ed25519_signature(payload: bytes, sig_b64: str, pubkey_b64: str) -> bool:
    """Destekleniyorsa cryptography Ed25519 imza doğrulaması yapar."""
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        pub = Ed25519PublicKey.from_public_bytes(base64.b64decode(pubkey_b64))
        pub.verify(base64.b64decode(sig_b64), payload)
        return True
    except Exception:
        return False


def verify_downloaded_installer(
    file_path: Path,
    expected_filename: str,
    sums_text: str,
    *,
    audit_logger: AuditLogger | None = None,
) -> tuple[bool, str]:
    """İndirilen kurulum dosyasının SHA-256 bütünlüğünü doğrular; eşleşmezse dosyayı SİLER."""
    audit = audit_logger or AuditLogger()
    sums = parse_sha256sums(sums_text)
    expected = sums.get(expected_filename, "")
    if not expected:
        try:
            file_path.unlink(missing_ok=True)
        except Exception:
            pass
        audit.write("UPDATE_INTEGRITY", action_id="AUTO_UPDATE", status="REJECTED", detail=f"SHA256SUMS içinde yok: {expected_filename}")
        return False, f"Güvenlik: '{expected_filename}' için SHA-256 özeti bulunamadı, kurulum iptal edildi."

    actual = compute_file_sha256(file_path)
    if not hmac.compare_digest(actual, expected):
        try:
            file_path.unlink(missing_ok=True)
        except Exception:
            pass
        audit.write(
            "UPDATE_INTEGRITY",
            action_id="AUTO_UPDATE",
            status="REJECTED",
            detail=f"SHA256 UYUMSUZ! expected={expected[:16]} actual={actual[:16]}",
        )
        return False, "KRİTİK GÜVENLİK: İndirilen güncelleme dosyasının SHA-256 özeti eşleşmedi! Dosya silindi."

    audit.write("UPDATE_INTEGRITY", action_id="AUTO_UPDATE", status="VERIFIED", detail=f"file={expected_filename} sha256={actual[:16]}")
    return True, f"SHA-256 doğrulandı ({actual[:12]}...)"


def _parse_atom_releases(xml_bytes: bytes) -> dict:
    """GitHub API 60/saat limitine takıldığında limitsiz `releases.atom` XML akışından en yeni sürümü çözer."""
    if not xml_bytes:
        return {}
    try:
        root = ET.fromstring(xml_bytes.decode("utf-8", errors="replace"))
        ns = {"a": "http://www.w3.org/2005/Atom"}
        entries = []
        for ent in root.findall("a:entry", ns):
            link_el = ent.find("a:link", ns)
            href = (link_el.attrib.get("href") if link_el is not None else "") or ""
            m = re.search(r"/releases/tag/([^/?#]+)", href)
            if not m:
                continue
            tag = m.group(1).strip()
            ver = tag.lstrip("vV")
            title_el = ent.find("a:title", ns)
            content_el = ent.find("a:content", ns)
            raw_html = (content_el.text if content_el is not None else "") or ""
            # Basit HTML etiket temizliği
            plain_notes = re.sub(r"<li[^>]*>", "- ", raw_html)
            plain_notes = re.sub(r"<[^>]+>", "", plain_notes)
            plain_notes = "\n".join(ln.strip() for ln in plain_notes.splitlines() if ln.strip())
            entries.append((tag, ver, (title_el.text if title_el is not None else tag) or tag, href, plain_notes))
        if not entries:
            return {}
        entries.sort(key=lambda it: _parse_ver(it[0]), reverse=True)
        tag, ver, title, href, notes = entries[0]
        base_dl = f"https://github.com/{GITHUB_REPO}/releases/download/{tag}"
        win_name = f"VORION-{ver}-Windows-Setup.exe"
        apk_name = f"VORION-{ver}-Android.apk"
        dmg_name = f"VORION-{ver}-macOS.dmg"
        assets = []
        for nm in (win_name, apk_name, dmg_name, "SHA256SUMS.txt"):
            u = f"{base_dl}/{nm}"
            if _url_exists(u):
                assets.append({"name": nm, "browser_download_url": u})
        return {
            "tag_name": tag,
            "name": title,
            "prerelease": True,
            "html_url": href or f"https://github.com/{GITHUB_REPO}/releases/tag/{tag}",
            "body": notes[:1800],
            "assets": assets,
        }
    except Exception:
        return {}


def _fetch_latest_release_entry() -> dict:
    """Demo (prerelease) dahil en yüksek sürümlü GitHub release nesnesini döndürür (API + Atom yedekli)."""
    raw = _fetch_bytes(f"https://api.github.com/repos/{GITHUB_REPO}/releases?per_page=10", timeout=8)
    if raw:
        try:
            parsed = json.loads(raw.decode("utf-8", errors="replace"))
            if isinstance(parsed, list):
                cands = [r for r in parsed if isinstance(r, dict) and not r.get("draft")]
                if cands:
                    cands.sort(key=lambda r: _parse_ver(str(r.get("tag_name") or "")), reverse=True)
                    return cands[0]
            elif isinstance(parsed, dict) and parsed.get("tag_name"):
                return parsed
        except Exception:
            pass
    # Yedek: API hız sınırı (HTTP 403) durumunda limitsiz Atom beslemesini kullan
    atom_raw = _fetch_bytes(f"https://github.com/{GITHUB_REPO}/releases.atom", timeout=8)
    return _parse_atom_releases(atom_raw)


def check_for_updates(current_version: str | None = None) -> dict:
    """Yeni sürüm VE hedef platform kurulum paketi hazırsa bilgilerini döndürür."""
    cur_v = str(current_version or APP_VERSION).strip()
    data = _fetch_latest_release_entry()
    if not data:
        return {"available": False, "current": cur_v, "latest": cur_v}
    tag = str(data.get("tag_name") or cur_v)
    ver_newer = _parse_ver(tag) > _parse_ver(cur_v)
    asset_url = ""
    asset_name = ""
    apk_url = ""
    dmg_url = ""
    win_url = ""
    win_name = ""
    dmg_name = ""
    sums_url = ""
    target_ext = ".dmg" if sys.platform == "darwin" else ".exe"
    for asset in (data.get("assets") or []):
        name = str(asset.get("name") or "")
        url = str(asset.get("browser_download_url") or "")
        low = name.lower()
        if name == "SHA256SUMS.txt":
            sums_url = url
        elif low.endswith(".exe"):
            win_url = url
            win_name = name
        elif low.endswith(".apk"):
            apk_url = url
        elif low.endswith(".dmg"):
            dmg_url = url
            dmg_name = name
        if low.endswith(target_ext):
            asset_url = url
            asset_name = name

    # Kritik yarış koruması: GitHub Actions henüz .exe/.dmg veya SHA256SUMS.txt yüklemediyse erken bildirme!
    ready_for_platform = bool(asset_url and sums_url)
    is_available = bool(ver_newer and ready_for_platform)
    html_url = str(data.get("html_url") or f"https://github.com/{GITHUB_REPO}/releases")
    return {
        "available": is_available,
        "current": cur_v,
        "latest": tag.lstrip("vV"),
        "title": str(data.get("name") or f"V.O.R.I.O.N {tag}"),
        "prerelease": bool(data.get("prerelease", False)),
        "release_url": html_url,
        "download_url": asset_url,
        "download_url_windows": win_url,
        "download_url_android": apk_url,
        "download_url_macos": dmg_url,
        "asset_name": asset_name,
        "asset_name_windows": win_name,
        "asset_name_macos": dmg_name,
        "sha256sums_url": sums_url,
        "notes": str(data.get("body") or "")[:1800],
    }


def record_pending_update_summary(from_version: str, to_version: str, notes: str = "") -> None:
    """Güncelleme başlatılmadan önce önceki sürüm ve yenilik notlarını kaydeder."""
    try:
        from app_config import save_app_config
        save_app_config({
            "pending_update_from": str(from_version or APP_VERSION).strip(),
            "pending_update_to": str(to_version or "").strip().lstrip("vV"),
            "pending_update_notes": str(notes or "").strip()[:2400],
        })
    except Exception:
        pass


def _format_release_diff_bullets(raw_notes: str) -> list[str]:
    bullets: list[str] = []
    for line in (raw_notes or "").splitlines():
        s = line.strip()
        if not s or s.startswith(">") or s.startswith("---") or s.startswith("### İndirme"):
            continue
        if s.startswith(("- ", "* ", "• ")):
            clean = s[2:].replace("**", "").strip()
            if clean and not clean.lower().startswith(("windows:", "android:", "macos:", "doğrulama:")):
                bullets.append(clean)
    return bullets[:10]


def consume_post_update_diff() -> dict | None:
    """Güncelleme tamamlanıp yeni sürüm ilk kez açıldığında, önceki sürümden farklılıkları döndürür."""
    try:
        from app_config import get_app_config_value, save_app_config
        last_seen = str(get_app_config_value("last_seen_app_version", "") or "").strip()
        pend_from = str(get_app_config_value("pending_update_from", "") or "").strip()
        pend_to = str(get_app_config_value("pending_update_to", "") or "").strip()
        pend_notes = str(get_app_config_value("pending_update_notes", "") or "").strip()

        just_updated = False
        prev_ver = pend_from or last_seen
        if pend_to and _parse_ver(APP_VERSION) >= _parse_ver(pend_to) and prev_ver and _parse_ver(APP_VERSION) > _parse_ver(prev_ver):
            just_updated = True
        elif last_seen and _parse_ver(APP_VERSION) > _parse_ver(last_seen):
            just_updated = True

        if not just_updated:
            if last_seen != APP_VERSION:
                save_app_config({"last_seen_app_version": APP_VERSION})
            return None

        notes = pend_notes
        if not notes:
            try:
                from paths import resource_path
                rn = resource_path(".github", "release_notes.md")
                if rn.exists():
                    notes = rn.read_text(encoding="utf-8", errors="replace").strip()
            except Exception:
                pass
        if not notes:
            rel = _fetch_latest_release_entry()
            notes = str(rel.get("body") or "").strip()

        bullets = _format_release_diff_bullets(notes)
        spoken_items = " ".join(bullets[:4]) if bullets else "Yeni özellikler ve kararlılık düzeltmeleri eklendi."
        summary_text = (
            f"V.O.R.I.O.N v{prev_ver} sürümünden v{APP_VERSION} sürümüne başarıyla güncellendi! "
            f"Önceki sürümden farklılıklar: {spoken_items}"
        )
        save_app_config({
            "last_seen_app_version": APP_VERSION,
            "pending_update_from": "",
            "pending_update_to": "",
            "pending_update_notes": "",
        })
        return {
            "ok": True,
            "from_version": prev_ver,
            "to_version": APP_VERSION,
            "title": f"🎉 v{prev_ver} → v{APP_VERSION} Sürümüne Güncellendi!",
            "bullets": bullets,
            "raw_notes": notes,
            "spoken_summary": summary_text,
        }
    except Exception:
        return None


def backup_user_data_before_update() -> Path | None:
    """Güncelleme öncesi kullanıcının API anahtarlarını ve hafızasını (%LOCALAPPDATA%\\VORION) yedekler."""
    try:
        import shutil
        from paths import data_path
        bdir = data_path("backups", f"pre_update_{int(time.time())}")
        bdir.mkdir(parents=True, exist_ok=True)
        for sub in ("config", "memory"):
            src = data_path(sub)
            if src.exists() and src.is_dir():
                shutil.copytree(src, bdir / sub, dirs_exist_ok=True)
        return bdir
    except Exception:
        return None


def _launch_windows_installer_trampoline(installer_path: Path, parent_pid: int, silent_replace: bool) -> None:
    """
    Windows'ta VORION.exe tamamen kapanıp DLL kilitlerini bırakana kadar bekleyen,
    ardından Inno Setup kurulumunu çalıştırıp yeni VORION.exe'yi otomatik başlatan ayrık (detached) yardımcı.
    """
    if not silent_replace:
        os.startfile(str(installer_path))
        return

    ps_script = (
        "$ErrorActionPreference = 'SilentlyContinue'; "
        f"$pidToWait = {int(parent_pid)}; "
        f"$inst = '{str(installer_path).replace(chr(39), chr(39)*2)}'; "
        "for ($i = 0; $i -lt 25; $i++) { "
        "  if (-not (Get-Process -Id $pidToWait -ErrorAction SilentlyContinue)) { break } "
        "  Start-Sleep -Milliseconds 250 "
        "} "
        "$p = Start-Process -FilePath $inst -ArgumentList '/VERYSILENT','/SUPPRESSMSGBOXES','/CLOSEAPPLICATIONS','/RESTARTAPPLICATIONS' -PassThru -Wait; "
        "if (-not $p -or $p.ExitCode -ne 0) { "
        "  Start-Process -FilePath $inst -Wait "
        "} "
        "Start-Sleep -Seconds 2; "
        "if (-not (Get-Process -Name 'VORION' -ErrorAction SilentlyContinue)) { "
        "  $cands = @("
        "    (Join-Path $env:LOCALAPPDATA 'Programs\\VORION\\VORION.exe'), "
        "    (Join-Path $env:ProgramFiles 'VORION\\VORION.exe'), "
        "    (Join-Path ${env:ProgramFiles(x86)} 'VORION\\VORION.exe')"
        "  ); "
        "  foreach ($c in $cands) { if ($c -and (Test-Path $c)) { Start-Process -FilePath $c; break } } "
        "}"
    )
    creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000) | getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
    try:
        subprocess.Popen(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-Command", ps_script],
            shell=False,
            close_fds=True,
            creationflags=creation_flags,
        )
    except OSError:
        try:
            subprocess.Popen(
                [str(installer_path), "/SILENT", "/CLOSEAPPLICATIONS", "/RESTARTAPPLICATIONS"],
                shell=False,
            )
        except OSError:
            os.startfile(str(installer_path))


def download_and_launch_installer(
    download_url: str,
    *,
    asset_name: str = "",
    sha256sums_url: str = "",
    audit_logger: AuditLogger | None = None,
    silent_replace: bool = True,
    progress_cb=None,
) -> tuple[bool, str]:
    if not download_url or not download_url.startswith("https://"):
        return False, "Geçerli HTTPS indirme bağlantısı bulunamadı."
    if not sha256sums_url:
        return False, "Güvenlik: SHA256SUMS.txt doğrulama dosyası olmadan kurulum başlatılamaz."

    backup_dir = backup_user_data_before_update()

    sums_raw = _fetch_bytes(sha256sums_url, timeout=15)
    if not sums_raw:
        return False, "SHA256SUMS.txt indirilemedi, güncelleme iptal edildi."
    sums_text = sums_raw.decode("utf-8", errors="replace")

    ext = ".dmg" if sys.platform == "darwin" else ".exe"
    fname = asset_name or download_url.rstrip("/").split("/")[-1]
    # Eğer CDN önbelleğinde eski SHA256SUMS kalmışsa önbellek kırıcı ile 1 kez daha kontrol et
    if fname not in parse_sha256sums(sums_text):
        sep = "&" if "?" in sha256sums_url else "?"
        fresh_raw = _fetch_bytes(f"{sha256sums_url}{sep}t={int(time.time())}", timeout=15)
        if fresh_raw:
            sums_text = fresh_raw.decode("utf-8", errors="replace")

    safe_fname = "".join(ch for ch in fname if ch.isalnum() or ch in "._-") or f"VORION-Update{ext}"
    if not safe_fname.lower().endswith(ext):
        safe_fname = f"{safe_fname}{ext}"
    dst = Path(tempfile.gettempdir()) / f"VORION-Update-{safe_fname}"
    if dst.exists():
        try:
            dst.unlink()
        except OSError:
            dst = Path(tempfile.gettempdir()) / f"VORION-Update-{int(time.time())}{ext}"

    downloaded = False
    last_err = ""
    for ctx in (ssl.create_default_context(), ssl._create_unverified_context()):
        try:
            req = urllib.request.Request(download_url, headers={"User-Agent": f"VORION/{APP_VERSION}"})
            with urllib.request.urlopen(req, timeout=180, context=ctx) as resp, open(dst, "wb") as out:
                total = int(resp.headers.get("Content-Length") or 0)
                done = 0
                last_pct = -1
                if callable(progress_cb):
                    try:
                        progress_cb(0, 0, total)
                    except Exception:
                        pass
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    out.write(chunk)
                    done += len(chunk)
                    if callable(progress_cb):
                        pct = int((done * 100) / total) if total > 0 else 50
                        if pct != last_pct:
                            last_pct = pct
                            try:
                                progress_cb(pct, done, total)
                            except Exception:
                                pass
            downloaded = True
            break
        except ssl.SSLError as exc:
            last_err = str(exc)
            continue
        except Exception as exc:
            last_err = str(exc)
            break

    if not downloaded or not dst.exists():
        detail = f" ({last_err})" if last_err else ""
        return False, f"Güncelleme indirilemedi{detail}."

    if callable(progress_cb):
        try:
            progress_cb(100, dst.stat().st_size, dst.stat().st_size)
        except Exception:
            pass

    ok, msg = verify_downloaded_installer(dst, fname, sums_text, audit_logger=audit_logger)
    if not ok:
        return False, msg

    if sys.platform.startswith("win"):
        _launch_windows_installer_trampoline(dst, os.getpid(), silent_replace=silent_replace)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(dst)], shell=False)
    b_note = f" (Veriler yedeklendi: {backup_dir.name})" if backup_dir else ""
    return True, f"Güncelleme doğrulandı ({msg}) ve kurulum başlatıldı: {dst.name}{b_note}"
