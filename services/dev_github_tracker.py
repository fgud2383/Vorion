"""
V.O.R.I.O.N — Geliştirici & GitHub Takip Modülü
- İzlenen GitHub repolarında Actions derleme hatası veya yeni Issue/PR kontrolü.
- Yerel proje klasöründe "Bugün ne değiştirdim?" komutuyla `git diff` özetleme
  ve temiz commit mesajı önerme (`subprocess(..., shell=False)`).
"""

from __future__ import annotations

import json
import subprocess
import urllib.request
from pathlib import Path
from typing import Any

from app_config import get_app_config_value


def check_repo_alerts(repo: str = "fgud2383/Vorion", timeout: float = 8.0) -> dict[str, Any]:
    """GitHub REST API ile son Actions koşusunu ve açık Issue/PR'ları kontrol eder."""
    clean_repo = str(repo or "").strip().strip("/")
    if "/" not in clean_repo:
        return {"ok": False, "error": "Geçerli repo formatı: sahip/repo"}
    headers = {"User-Agent": "VORION-DevTracker/3.1", "Accept": "application/vnd.github+json"}
    gh_token = str(get_app_config_value("github_token", "") or "").strip()
    if gh_token:
        headers["Authorization"] = f"Bearer {gh_token}"

    alerts: list[str] = []
    try:
        req = urllib.request.Request(f"https://api.github.com/repos/{clean_repo}/actions/runs?per_page=5", headers=headers)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            runs = (json.loads(resp.read().decode("utf-8")) or {}).get("workflow_runs") or []
        for r in runs[:3]:
            if r.get("conclusion") == "failure":
                alerts.append(f"❌ Actions Hatası: {r.get('name', 'Workflow')} ({str(r.get('head_sha', ''))[:7]})")
    except Exception as exc:
        return {"ok": False, "error": f"GitHub Actions sorgulanamadı: {exc}", "alerts": []}

    try:
        req2 = urllib.request.Request(f"https://api.github.com/repos/{clean_repo}/issues?state=open&per_page=5", headers=headers)
        with urllib.request.urlopen(req2, timeout=timeout) as resp:
            issues = json.loads(resp.read().decode("utf-8")) or []
        for iss in issues[:3]:
            kind = "PR" if "pull_request" in iss else "Issue"
            alerts.append(f"📌 Açık {kind} #{iss.get('number')}: {str(iss.get('title') or '')[:60]}")
    except Exception:
        pass

    return {"ok": True, "repo": clean_repo, "alerts": alerts}


def summarize_local_git_diff(repo_dir: str | Path = ".") -> dict[str, Any]:
    """Yerel git deposundaki değişiklikleri özetler ve temiz commit mesajı önerir (shell=False)."""
    cwd = Path(repo_dir).resolve()
    creation = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        stat = subprocess.run(
            ["git", "status", "--short"], cwd=str(cwd), capture_output=True, text=True,
            timeout=10, shell=False, creationflags=creation,
        )
        diff = subprocess.run(
            ["git", "diff", "--stat"], cwd=str(cwd), capture_output=True, text=True,
            timeout=10, shell=False, creationflags=creation,
        )
    except Exception as exc:
        return {"ok": False, "error": f"git çalıştırılamadı: {exc}"}

    changed_lines = [ln.strip() for ln in (stat.stdout or "").splitlines() if ln.strip()]
    if not changed_lines:
        return {"ok": True, "changed_files": 0, "summary": "Çalışma ağacı temiz — bekleyen değişiklik yok.", "suggested_commit": ""}

    files = [ln.split()[-1] for ln in changed_lines]
    top_files = ", ".join(Path(f).name for f in files[:5])
    extra = f" (+{len(files) - 5} dosya)" if len(files) > 5 else ""
    suggested = f"chore: update {top_files}{extra}"
    if any("test_" in f for f in files):
        suggested = f"feat: update {top_files} and tests"
    elif any("README" in f or ".md" in f for f in files) and len(files) <= 2:
        suggested = f"docs: update {top_files}"

    return {
        "ok": True,
        "changed_files": len(files),
        "files": files,
        "diff_stat": (diff.stdout or "").strip(),
        "summary": f"{len(files)} dosyada değişiklik var: {top_files}{extra}",
        "suggested_commit": suggested,
    }
