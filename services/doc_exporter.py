"""
V.O.R.I.O.N — Tek Tıkla Belge & Sunum Dışa Aktarıcı (PDF, Word .docx, PowerPoint .pptx)
Deep Research raporlarını ve Ders Stüdyosu özetlerini harici kütüphane zorunluluğu
olmadan, Türkçe UTF-8 uyumlu biçimlendirilmiş PDF, DOCX ve PPTX dosyalarına dönüştürür.
"""

from __future__ import annotations

import textwrap
import time
import zipfile
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape as _xml_esc

from paths import data_path


def get_exports_dir() -> Path:
    d = data_path("exports")
    d.mkdir(parents=True, exist_ok=True)
    return d


def _safe_stem(title: str) -> str:
    clean = "".join(c if c.isalnum() or c in "-_ " else "_" for c in (title or "VORION_Belge")).strip()
    clean = "_".join(clean.split())[:48] or "VORION_Belge"
    return f"{clean}_{time.strftime('%Y%m%d_%H%M%S')}"


def _parse_markdown_sections(markdown_text: str, default_title: str = "V.O.R.I.O.N Raporu") -> list[tuple[str, list[str]]]:
    sections: list[tuple[str, list[str]]] = []
    cur_title = default_title
    cur_lines: list[str] = []
    for raw in str(markdown_text or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#"):
            if cur_lines:
                sections.append((cur_title, cur_lines))
                cur_lines = []
            cur_title = line.lstrip("# ").strip() or default_title
        else:
            clean = line.replace("**", "").replace("`", "")
            cur_lines.append(clean)
    if cur_lines or not sections:
        sections.append((cur_title, cur_lines or [default_title]))
    return sections


def export_docx(markdown_text: str, title: str = "V.O.R.I.O.N Özeti", output_path: Path | None = None) -> dict[str, Any]:
    """Geçerli OOXML Word (.docx) belgesi üretir."""
    out = Path(output_path) if output_path else get_exports_dir() / f"{_safe_stem(title)}.docx"
    out.parent.mkdir(parents=True, exist_ok=True)
    sections = _parse_markdown_sections(markdown_text, default_title=title)

    p_xml = [
        f'<w:p><w:pPr><w:pStyle w:val="Title"/></w:pPr><w:r><w:rPr><w:b/><w:sz w:val="36"/></w:rPr><w:t>{_xml_esc(title)}</w:t></w:r></w:p>'
    ]
    for sec_title, lines in sections:
        p_xml.append(
            f'<w:p><w:r><w:rPr><w:b/><w:sz w:val="28"/></w:rPr><w:t>{_xml_esc(sec_title)}</w:t></w:r></w:p>'
        )
        for ln in lines:
            p_xml.append(f'<w:p><w:r><w:t xml:space="preserve">{_xml_esc(ln)}</w:t></w:r></w:p>')

    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f'<w:body>{"".join(p_xml)}<w:sectPr/></w:body></w:document>'
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '</Types>'
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        '</Relationships>'
    )
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("word/document.xml", doc_xml)
    return {"ok": True, "format": "docx", "path": str(out), "message": f"Word belgesi oluşturuldu → {out.name}"}


def export_pptx(markdown_text: str, title: str = "V.O.R.I.O.N Sunumu", output_path: Path | None = None) -> dict[str, Any]:
    """Markdown başlıklarını slaytlara bölerek geçerli OOXML PowerPoint (.pptx) sunumu üretir."""
    out = Path(output_path) if output_path else get_exports_dir() / f"{_safe_stem(title)}.pptx"
    out.parent.mkdir(parents=True, exist_ok=True)
    sections = _parse_markdown_sections(markdown_text, default_title=title)[:20]

    def _slide_xml(stitle: str, bullets: list[str]) -> str:
        body_ps = "".join(
            f'<a:p><a:r><a:rPr lang="tr-TR" sz="1800"/><a:t>{_xml_esc(b[:160])}</a:t></a:r></a:p>'
            for b in bullets[:8]
        ) or '<a:p><a:r><a:t> </a:t></a:r></a:p>'
        return (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
            'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
            '<p:cSld><p:spTree>'
            '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
            '<p:grpSpPr/>'
            '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Title"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
            '<p:spPr><a:xfrm><a:off x="457200" y="320000"/><a:ext cx="8229600" cy="900000"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>'
            f'<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr lang="tr-TR" sz="3000" b="1"/><a:t>{_xml_esc(stitle[:90])}</a:t></a:r></a:p></p:txBody></p:sp>'
            '<p:sp><p:nvSpPr><p:cNvPr id="3" name="Body"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
            '<p:spPr><a:xfrm><a:off x="457200" y="1350000"/><a:ext cx="8229600" cy="4800000"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>'
            f'<p:txBody><a:bodyPr wrap="square"/><a:lstStyle/>{body_ps}</p:txBody></p:sp>'
            '</p:spTree></p:cSld></p:sld>'
        )

    slide_overrides = []
    pres_rels = []
    sld_ids = []
    for i in range(1, len(sections) + 1):
        slide_overrides.append(
            f'<Override PartName="/ppt/slides/slide{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
        )
        pres_rels.append(
            f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide{i}.xml"/>'
        )
        sld_ids.append(f'<p:sldId id="{255 + i}" r:id="rId{i}"/>')

    content_types = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>'
        + "".join(slide_overrides)
        + '</Types>'
    )
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/>'
        '</Relationships>'
    )
    pres_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<p:presentation xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<p:sldIdLst>{"".join(sld_ids)}</p:sldIdLst>'
        '<p:sldSz cx="9144000" cy="6858000" type="screen4x3"/><p:notesSz cx="6858000" cy="9144000"/>'
        '</p:presentation>'
    )
    pres_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        + "".join(pres_rels)
        + '</Relationships>'
    )

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("ppt/presentation.xml", pres_xml)
        zf.writestr("ppt/_rels/presentation.xml.rels", pres_rels_xml)
        for idx, (st, bl) in enumerate(sections, start=1):
            zf.writestr(f"ppt/slides/slide{idx}.xml", _slide_xml(st, bl))

    return {"ok": True, "format": "pptx", "slides": len(sections), "path": str(out), "message": f"PowerPoint sunumu ({len(sections)} slayt) oluşturuldu → {out.name}"}


def export_pdf(markdown_text: str, title: str = "V.O.R.I.O.N Raporu", output_path: Path | None = None) -> dict[str, Any]:
    """Pillow ile tam Türkçe UTF-8 destekli çok sayfalı PDF belgesi üretir."""
    from PIL import Image, ImageDraw, ImageFont

    out = Path(output_path) if output_path else get_exports_dir() / f"{_safe_stem(title)}.pdf"
    out.parent.mkdir(parents=True, exist_ok=True)
    sections = _parse_markdown_sections(markdown_text, default_title=title)

    def _load_font(size: int, bold: bool = False):
        candidates = (
            ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"]
            if bold
            else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]
        )
        for fp in candidates:
            if Path(fp).exists():
                try:
                    return ImageFont.truetype(fp, size)
                except Exception:
                    pass
        return ImageFont.load_default()

    f_title = _load_font(30, bold=True)
    f_h2 = _load_font(22, bold=True)
    f_body = _load_font(16, bold=False)

    W, H = 1240, 1754  # A4 @ 150 DPI
    margin_x, margin_y = 90, 90
    pages: list[Image.Image] = []

    def _new_page():
        im = Image.new("RGB", (W, H), (255, 255, 255))
        return im, ImageDraw.Draw(im), margin_y

    im, draw, y = _new_page()
    draw.text((margin_x, y), title[:68], fill=(15, 23, 42), font=f_title)
    y += 52
    draw.line((margin_x, y, W - margin_x, y), fill=(245, 158, 11), width=3)
    y += 26

    for sec_title, lines in sections:
        if y > H - 180:
            pages.append(im)
            im, draw, y = _new_page()
        draw.text((margin_x, y), sec_title[:78], fill=(180, 83, 9), font=f_h2)
        y += 36
        for ln in lines:
            for wrapped in textwrap.wrap(ln, width=84) or [""]:
                if y > H - 110:
                    pages.append(im)
                    im, draw, y = _new_page()
                draw.text((margin_x, y), wrapped, fill=(30, 41, 59), font=f_body)
                y += 24
            y += 6
        y += 14

    pages.append(im)
    pages[0].save(str(out), "PDF", resolution=150.0, save_all=True, append_images=pages[1:])
    return {"ok": True, "format": "pdf", "pages": len(pages), "path": str(out), "message": f"PDF belgesi ({len(pages)} sayfa) oluşturuldu → {out.name}"}
