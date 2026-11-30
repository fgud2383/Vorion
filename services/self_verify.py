"""
V.O.R.I.O.N — Otonom Doğrulama (Self-Verification, v2.5.0)
AI yanıtındaki ```python kod bloklarını AST güvenlik filtresinden geçirip
izole Python subprocess içinde çalıştırarak ve temel aritmetik iddiaları
güvenli AST hesaplayıcıyla test ederek doğrular.
"""

from __future__ import annotations

import ast
import operator
import re
import subprocess
import sys
import tempfile
from typing import Any

_PY_BLOCK_RE = re.compile(r"```python\s*\n(.*?)```", re.IGNORECASE | re.DOTALL)
_MATH_CLAIM_RE = re.compile(
    r"(?<![\w.])(-?\d+(?:\.\d+)?)\s*([+\-*/^])\s*(-?\d+(?:\.\d+)?)\s*=\s*(-?\d+(?:\.\d+)?)(?![\w.])"
)

_FORBIDDEN_IMPORTS = {
    "os", "sys", "subprocess", "socket", "shutil", "pathlib", "requests",
    "urllib", "http", "ctypes", "importlib", "pickle", "marshal", "builtins",
    "pty", "fcntl", "resource", "signal", "webbrowser", "winreg", "multiprocessing",
}
_FORBIDDEN_CALLS = {"open", "eval", "exec", "compile", "__import__", "input", "breakpoint", "globals", "locals"}
_FORBIDDEN_ATTRS = {"__subclasses__", "__globals__", "__builtins__", "__import__", "__code__", "__class__"}

_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _check_python_ast_safe(code: str) -> tuple[bool, str]:
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return False, f"Sözdizimi hatası: {exc.msg} (satır {exc.lineno})"

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root_mod = alias.name.split(".")[0]
                if root_mod in _FORBIDDEN_IMPORTS:
                    return False, f"Güvenlik kısıtı: '{root_mod}' modülü sandbox içinde yasak."
        elif isinstance(node, ast.ImportFrom):
            root_mod = (node.module or "").split(".")[0]
            if root_mod in _FORBIDDEN_IMPORTS:
                return False, f"Güvenlik kısıtı: '{root_mod}' modülü sandbox içinde yasak."
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in _FORBIDDEN_CALLS:
                return False, f"Güvenlik kısıtı: '{node.func.id}()' çağrısı sandbox içinde yasak."
        elif isinstance(node, ast.Attribute):
            if node.attr in _FORBIDDEN_ATTRS:
                return False, f"Güvenlik kısıtı: '{node.attr}' erişimi yasak."
    return True, ""


def _safe_eval_expr(expr: str) -> float:
    node = ast.parse(expr, mode="eval").body

    def _ev(n: ast.AST) -> float:
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return float(n.value)
        if isinstance(n, ast.UnaryOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](_ev(n.operand))
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
            left, right = _ev(n.left), _ev(n.right)
            if isinstance(n.op, ast.Pow) and abs(right) > 100:
                raise ValueError("Üs çok büyük")
            return _OPS[type(n.op)](left, right)
        raise ValueError("Desteklenmeyen ifade")

    return _ev(node)


def _run_python_sandbox(code: str, timeout: float = 5.0) -> dict[str, Any]:
    safe, reason = _check_python_ast_safe(code)
    if not safe:
        return {"kind": "python", "ok": False, "detail": reason, "blocked": "Güvenlik kısıtı" in reason}

    try:
        with tempfile.TemporaryDirectory(prefix="vorion_verify_") as td:
            creation = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            proc = subprocess.run(
                [sys.executable, "-I", "-c", code],
                cwd=td,
                input="",
                capture_output=True,
                text=True,
                timeout=max(0.5, float(timeout)),
                creationflags=creation,
            )
            stdout = (proc.stdout or "").strip()[:300]
            stderr = (proc.stderr or "").strip()[:300]
            if proc.returncode == 0:
                detail = f"Başarıyla çalıştı{(': ' + stdout) if stdout else '.'}"
                return {"kind": "python", "ok": True, "detail": detail}
            return {"kind": "python", "ok": False, "detail": stderr or f"Çıkış kodu: {proc.returncode}"}
    except subprocess.TimeoutExpired:
        return {"kind": "python", "ok": False, "detail": f"Zaman aşımı ({timeout:.1f}s)"}
    except Exception as exc:
        return {"kind": "python", "ok": False, "detail": str(exc)}


def verify_reply(text: str, timeout: float = 5.0) -> dict[str, Any]:
    """
    AI yanıtındaki Python kod bloklarını ve basit aritmetik eşitlikleri doğrular.
    Kontrol edilecek kod/matematik yoksa verified=None döndürür.
    """
    raw = str(text or "")
    checks: list[dict[str, Any]] = []

    for block in _PY_BLOCK_RE.findall(raw)[:3]:
        if block.strip():
            checks.append(_run_python_sandbox(block, timeout=timeout))

    for a, op, b, claimed in _MATH_CLAIM_RE.findall(raw)[:6]:
        py_op = "**" if op == "^" else op
        expr = f"{a} {py_op} {b}"
        try:
            actual = _safe_eval_expr(expr)
            expected = float(claimed)
            tol = max(1e-6, abs(actual) * 1e-4)
            ok = abs(actual - expected) <= tol
            if ok:
                checks.append({"kind": "math", "ok": True, "detail": f"{a} {op} {b} = {claimed} doğru."})
            else:
                checks.append({
                    "kind": "math",
                    "ok": False,
                    "detail": f"{a} {op} {b} = {claimed} hatalı (gerçek: {actual:g}).",
                })
        except Exception:
            pass

    if not checks:
        return {"verified": None, "checks": [], "summary": ""}

    all_ok = all(c["ok"] for c in checks)
    passed = sum(1 for c in checks if c["ok"])
    summary = (
        f"✓ Otonom doğrulama geçti ({passed}/{len(checks)})"
        if all_ok
        else f"⚠ Otonom doğrulama uyarısı ({passed}/{len(checks)} geçti)"
    )
    return {"verified": all_ok, "checks": checks, "summary": summary}
