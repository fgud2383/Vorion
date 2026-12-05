"""
V.O.R.I.O.N — LaTeX-to-Unicode Matematiksel Formül Dönüştürücü
Tkinter metin alanlarında ham `$...$`, `$$...$$`, `\\frac{a}{b}`, `\\text{...}`,
`\\pm`, `\\times`, `\\le`, `\\rightarrow`, üs (`^n`) ve alt indis (`_0`) ifadelerini
okunaklı, temiz Unicode matematiğine dönüştürür.
"""

from __future__ import annotations

import re

_SUPERSCRIPTS = str.maketrans(
    "0123456789+-=()ni",
    "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿⁱ",
)
_SUBSCRIPTS = str.maketrans(
    "0123456789+-=()aehijklmnoprstuvx",
    "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑₕᵢⱼₖₗₘₙₒₚᵣₛₜᵤᵥₓ",
)

_SYMBOLS: list[tuple[str, str]] = [
    (r"\\Leftrightarrow", "⇔"),
    (r"\\Rightarrow", "⇒"),
    (r"\\Leftarrow", "⇐"),
    (r"\\leftrightarrow", "↔"),
    (r"\\rightarrow", "→"),
    (r"\\leftarrow", "←"),
    (r"\\to\b", "→"),
    (r"\\implies\b", "⇒"),
    (r"\\pm\b", "±"),
    (r"\\mp\b", "∓"),
    (r"\\times\b", "×"),
    (r"\\cdot\b", "·"),
    (r"\\div\b", "÷"),
    (r"\\leq\b", "≤"),
    (r"\\le\b", "≤"),
    (r"\\geq\b", "≥"),
    (r"\\ge\b", "≥"),
    (r"\\neq\b", "≠"),
    (r"\\ne\b", "≠"),
    (r"\\approx\b", "≈"),
    (r"\\equiv\b", "≡"),
    (r"\\propto\b", "∝"),
    (r"\\infty\b", "∞"),
    (r"\\sum\b", "∑"),
    (r"\\prod\b", "∏"),
    (r"\\int\b", "∫"),
    (r"\\partial\b", "∂"),
    (r"\\nabla\b", "∇"),
    (r"\\degree\b", "°"),
    (r"\\circ\b", "°"),
    (r"\\angle\b", "∠"),
    (r"\\perp\b", "⊥"),
    (r"\\parallel\b", "∥"),
    (r"\\in\b", "∈"),
    (r"\\notin\b", "∉"),
    (r"\\subset\b", "⊂"),
    (r"\\cup\b", "∪"),
    (r"\\cap\b", "∩"),
    (r"\\forall\b", "∀"),
    (r"\\exists\b", "∃"),
    (r"\\alpha\b", "α"),
    (r"\\beta\b", "β"),
    (r"\\gamma\b", "γ"),
    (r"\\Gamma\b", "Γ"),
    (r"\\delta\b", "δ"),
    (r"\\Delta\b", "Δ"),
    (r"\\epsilon\b", "ε"),
    (r"\\varepsilon\b", "ε"),
    (r"\\zeta\b", "ζ"),
    (r"\\eta\b", "η"),
    (r"\\theta\b", "θ"),
    (r"\\Theta\b", "Θ"),
    (r"\\lambda\b", "λ"),
    (r"\\Lambda\b", "Λ"),
    (r"\\mu\b", "μ"),
    (r"\\nu\b", "ν"),
    (r"\\pi\b", "π"),
    (r"\\Pi\b", "Π"),
    (r"\\rho\b", "ρ"),
    (r"\\sigma\b", "σ"),
    (r"\\Sigma\b", "Σ"),
    (r"\\tau\b", "τ"),
    (r"\\phi\b", "φ"),
    (r"\\varphi\b", "φ"),
    (r"\\Phi\b", "Φ"),
    (r"\\psi\b", "ψ"),
    (r"\\omega\b", "ω"),
    (r"\\Omega\b", "Ω"),
    (r"\\%", "%"),
    (r"\\,", " "),
    (r"\\;", " "),
    (r"\\:", " "),
    (r"\\!", ""),
    (r"\\quad\b", "  "),
    (r"\\qquad\b", "    "),
    (r"\\left\s*([(\[|{.|])", r"\1"),
    (r"\\right\s*([)\]}|.])", r"\1"),
]


def _extract_brace_arg(s: str, start: int) -> tuple[str, int] | None:
    if start >= len(s) or s[start] != "{":
        return None
    depth = 0
    for i in range(start, len(s)):
        ch = s[i]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return s[start + 1 : i], i + 1
    return None


def _replace_cmd_1arg(s: str, cmd: str, transform) -> str:
    token = "\\" + cmd
    out = []
    i = 0
    n = len(s)
    while i < n:
        idx = s.find(token, i)
        if idx < 0:
            out.append(s[i:])
            break
        after = idx + len(token)
        if after < n and s[after].isalpha():
            out.append(s[i:after])
            i = after
            continue
        j = after
        while j < n and s[j] == " ":
            j += 1
        arg = _extract_brace_arg(s, j)
        if arg is None:
            out.append(s[i:after])
            i = after
            continue
        inner, end_pos = arg
        out.append(s[i:idx])
        out.append(transform(inner))
        i = end_pos
    return "".join(out)


def _replace_frac(s: str) -> str:
    for cmd in ("\\dfrac", "\\tfrac", "\\frac"):
        while cmd in s:
            idx = s.find(cmd)
            j = idx + len(cmd)
            while j < len(s) and s[j] == " ":
                j += 1
            a1 = _extract_brace_arg(s, j)
            if a1 is None:
                break
            num, pos1 = a1
            while pos1 < len(s) and s[pos1] == " ":
                pos1 += 1
            a2 = _extract_brace_arg(s, pos1)
            if a2 is None:
                break
            den, pos2 = a2
            num_c = format_latex_expr(num).strip()
            den_c = format_latex_expr(den).strip()
            if " " in num_c or "+" in num_c or "-" in num_c:
                num_c = f"({num_c})"
            if " " in den_c or "+" in den_c or "-" in den_c:
                den_c = f"({den_c})"
            s = s[:idx] + f"{num_c} / {den_c}" + s[pos2:]
    return s


def _to_sup(val: str) -> str:
    v = val.strip()
    if all(ch in "0123456789+-=()ni" for ch in v):
        return v.translate(_SUPERSCRIPTS)
    return f"^({v})"


def _to_sub(val: str) -> str:
    v = val.strip()
    if all(ch in "0123456789+-=()aehijklmnoprstuvx" for ch in v):
        return v.translate(_SUBSCRIPTS)
    return f"_({v})"


def format_latex_expr(expr: str) -> str:
    """Tek bir LaTeX matematik ifadesini temiz Unicode metne dönüştürür."""
    s = str(expr or "").strip()
    if not s:
        return ""
    for wrapper in ("text", "mathrm", "mathbf", "mathit", "textbf", "operatorname", "mbox"):
        s = _replace_cmd_1arg(s, wrapper, lambda inner: inner)
    s = _replace_frac(s)
    s = _replace_cmd_1arg(s, "sqrt", lambda inner: f"√({format_latex_expr(inner)})")
    s = _replace_cmd_1arg(s, "vec", lambda inner: f"{inner}⃗")
    s = _replace_cmd_1arg(s, "bar", lambda inner: f"{inner}̄")
    s = _replace_cmd_1arg(s, "hat", lambda inner: f"{inner}̂")
    for pat, rep in _SYMBOLS:
        s = re.sub(pat, rep, s)
    # Üsler: ^{...} ve ^x
    s = re.sub(r"\^\{([^{}]+)\}", lambda m: _to_sup(m.group(1)), s)
    s = re.sub(r"\^([0-9n])", lambda m: _to_sup(m.group(1)), s)
    # Alt indisler: _{...} ve _x
    s = re.sub(r"_\{([^{}]+)\}", lambda m: _to_sub(m.group(1)), s)
    s = re.sub(r"_([0-9a-z])", lambda m: _to_sub(m.group(1)), s)
    # Kalan süslü parantez kalıntıları ve fazla boşluklar
    s = s.replace("{", "").replace("}", "")
    s = re.sub(r"\s{2,}", " ", s).strip()
    return s


def format_math_in_text(text: str) -> str:
    """Metin içindeki tüm `$$...$$`, `$...$`, `\\[...\\]`, `\\(...\\)` LaTeX bloklarını temiz Unicode'a çevirir."""
    if not text or ("$" not in text and "\\" not in text):
        return text or ""
    s = str(text)
    s = re.sub(r"\$\$([\s\S]*?)\$\$", lambda m: format_latex_expr(m.group(1)), s)
    s = re.sub(r"\\\[([\s\S]*?)\\\]", lambda m: format_latex_expr(m.group(1)), s)
    s = re.sub(r"\\\(([\s\S]*?)\\\)", lambda m: format_latex_expr(m.group(1)), s)
    s = re.sub(r"(?<!\$)\$(?!\$)([^\n$]+?)(?<!\$)\$(?!\$)", lambda m: format_latex_expr(m.group(1)), s)
    return s
