#!/usr/bin/env python3
"""
VORION için Windows .ico dosyasi uretir: maskot Vori'nin tatli yuzu.
Calistir: python make_windows_icon.py
Cikti: Icon/vorion.ico (+ Icon/vorion.png onizleme)
build_windows.bat bunu PyInstaller ikonu olarak kullanir.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

BASE_DIR = Path(__file__).resolve().parent
OUT_DIR = BASE_DIR / "Icon"
OUT_ICO = OUT_DIR / "vorion.ico"
OUT_PNG = OUT_DIR / "vorion.png"

ORANGE = (245, 161, 28, 255)
GRAY = (74, 74, 74, 255)
WHITE = (255, 255, 255, 255)
DARK = (11, 11, 11, 255)
BG = (13, 13, 13, 255)
CIRCUIT_BG = (26, 18, 8, 255)

SIZES = [16, 24, 32, 48, 64, 128, 256]

# Vori'nin kafa geometrisi (mascot_overlay.py ile ayni koordinatlar)
BRAIN_CIRCLES = [(66, 52, 20), (48, 76, 20), (46, 104, 18), (68, 122, 20),
                 (88, 44, 16), (88, 126, 16), (62, 88, 24)]
BRAIN_FOLDS = [[(58, 46), (66, 52), (60, 60)], [(40, 70), (48, 74), (46, 82)],
               [(42, 108), (51, 104), (54, 112)], [(70, 118), (76, 110), (84, 114)]]
TRACES = [[(104, 50), (124, 50), (124, 60), (134, 60)], [(104, 60), (116, 60)],
          [(104, 120), (122, 120), (122, 112), (132, 112)], [(104, 112), (112, 112)]]
BRAIN_SCALE = 0.75


def _quad(p0, p1, p2, n=14):
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                    (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]))
    return pts


def _draw_icon(size: int) -> Image.Image:
    ss = 8 if size >= 64 else 12          # supersampling (kucuk boyda daha yumusak)
    W = size * ss
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    detail = size >= 48                    # kucuk boyutlarda ince detaylari birak

    k = W / 1024 * 7.0                     # tasarim birimi -> piksel
    ox, oy = W / 2 + 5 * k, W / 2 + 4 * k

    def mp(x, y):
        return ox + (x - 100) * k, oy + (y - 84) * k

    def bt(x, y):                          # beyin yarisini devre yarisi boyuna kucult
        return 100 + BRAIN_SCALE * (x - 100), 84 + BRAIN_SCALE * (y - 85)

    def circ(x, y, r, **kw):
        px, py = mp(x, y)
        d.ellipse([px - r * k, py - r * k, px + r * k, py + r * k], **kw)

    def line(pts, w, fill):
        P = [mp(x, y) for x, y in pts]
        d.line(P, fill=fill, width=max(1, int(w * k)), joint="curve")
        r = w * k / 2
        for x, y in (P[0], P[-1]):
            d.ellipse([x - r, y - r, x + r, y + r], fill=fill)

    # Zemin: yuvarlak kose + ince turuncu cerceve
    d.rounded_rectangle([0, 0, W - 1, W - 1], radius=int(W * 0.22), fill=BG)
    rim = max(2, int(W * 0.018))
    inset = int(W * 0.03)
    d.rounded_rectangle([inset, inset, W - 1 - inset, W - 1 - inset],
                        radius=int(W * 0.19), outline=ORANGE, width=rim)

    # Beyin (sol yari): once beyaz kontur, sonra gri dolgu
    for x, y, r in BRAIN_CIRCLES:
        bx, by = bt(x, y)
        circ(bx, by, r * BRAIN_SCALE + 3.4, fill=WHITE)
    for x, y, r in BRAIN_CIRCLES:
        bx, by = bt(x, y)
        circ(bx, by, r * BRAIN_SCALE, fill=GRAY)
    if detail:
        for fold in BRAIN_FOLDS:
            pts = _quad(bt(*fold[0]), bt(*fold[1]), bt(*fold[2]))
            line(pts, 1.8, WHITE)

    # Devre karti (sag yari, yuvarlak)
    x1, y1 = mp(53, 37)
    x2, y2 = mp(147, 131)
    d.pieslice([x1, y1, x2, y2], start=-90, end=90, fill=CIRCUIT_BG)
    d.arc([x1, y1, x2, y2], start=-90, end=90, fill=ORANGE, width=max(2, int(3.2 * k)))
    cx = (x1 + x2) / 2
    d.line([cx, y1, cx, y2], fill=ORANGE, width=max(2, int(3.2 * k)))
    if detail:
        for t in TRACES:
            line(t, 2.0, ORANGE)
        for x, y in [(104, 50), (104, 60), (134, 60), (104, 120), (132, 112)]:
            circ(x, y, 2.6, fill=ORANGE)

    # Vizor
    vx1, vy1 = mp(56, 69)
    vx2, vy2 = mp(140, 113)
    d.rounded_rectangle([vx1, vy1, vx2, vy2], radius=int(21 * k), fill=DARK,
                        outline=ORANGE, width=max(2, int(2.8 * k)))

    # Gozler: sol insan (beyaz), sag robot (turuncu kare). Tatli olsun diye iri.
    circ(82, 91, 13, fill=WHITE)
    ex1, ey1 = mp(107, 78)
    ex2, ey2 = mp(133, 104)
    d.rounded_rectangle([ex1, ey1, ex2, ey2], radius=int(8 * k), fill=ORANGE)
    circ(84, 91.5, 7, fill=DARK)
    circ(86.5, 88, 2.6, fill=WHITE)
    px1, py1 = mp(115, 86)
    px2, py2 = mp(126, 97)
    d.rounded_rectangle([px1, py1, px2, py2], radius=int(3.4 * k), fill=DARK)
    if detail:
        circ(122, 89, 1.8, fill=ORANGE)

    # Gulumseme + yanaklar
    line(_quad((91, 105), (101, 111), (111, 105)), 2.6, ORANGE)
    if detail:
        circ(65, 105, 3.6, fill=ORANGE)
        circ(136, 103, 3.0, fill=ORANGE)

    return img.resize((size, size), Image.LANCZOS)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    big = _draw_icon(256)
    big.save(OUT_PNG)
    big.save(OUT_ICO, format="ICO", sizes=[(s, s) for s in SIZES],
             append_images=[_draw_icon(s) for s in SIZES if s != 256])
    print(f"OK icon olusturuldu: {OUT_ICO}")


if __name__ == "__main__":
    main()
