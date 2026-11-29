#!/usr/bin/env python3
"""
VORI - Vorion Robotics Masaüstü Maskotu (Tkinter Overlay)
Yarısı beyin, yarısı devre kartı olan robot. Ekranın sağ alt köşesinde şeffaf
arka planla yaşar.

    MascotOverlay(root, on_click=...)
    .set_state(state, message="")   # thread-safe
    .say(text, duration_ms=4500)    # thread-safe
    .destroy()

Durumlar: INITIALISING, IDLE, LISTENING, THINKING, SPEAKING, ERROR
"""

from __future__ import annotations

import math
import time
import tkinter as tk
from typing import Callable, Optional


TRANSPARENT_KEY = "#010101"

# Marka paleti (Vorion)
ORANGE = "#F5A11C"
GRAY = "#4A4A4A"
WHITE = "#FFFFFF"
DARK = "#0B0B0B"
BODY = "#151515"
LIMB = "#2A2A2A"
CIRCUIT_BG = "#1A1208"

# Beyin yarısını oluşturan daireler (x, y, r) — tasarım koordinatları
BRAIN_CIRCLES = [
    (66, 52, 20), (48, 76, 20), (46, 104, 18), (68, 122, 20),
    (88, 44, 16), (88, 126, 16), (62, 88, 24),
]
BRAIN_FOLDS = [
    [(58, 46), (66, 52), (60, 60)],
    [(40, 70), (48, 74), (46, 82)],
    [(42, 108), (51, 104), (54, 112)],
    [(70, 118), (76, 110), (84, 114)],
    [(84, 40), (88, 46), (84, 50)],
]
BRAIN_DOTS = [(72, 66), (52, 92), (80, 112), (60, 58)]
BRAIN_SCALE = 0.75

# Devre yolları (sağ yarı)
TRACES = [
    [(104, 50), (124, 50), (124, 60), (134, 60)],
    [(104, 60), (116, 60)],
    [(104, 120), (122, 120), (122, 112), (132, 112)],
    [(104, 112), (112, 112)],
    [(118, 50), (118, 45)],
]
TRACE_DOTS = [(104, 50), (104, 60), (134, 60), (104, 120), (104, 112), (132, 112)]

HAPPY_SECONDS = 1.2


class MascotOverlay:
    """Sağ alt köşede duran, sürüklenebilir, durum tabanlı vektörel maskot (Vori)."""

    STATE_COLORS = {
        "INITIALISING": "#F59E0B",
        "IDLE":         ORANGE,
        "LISTENING":    "#00E5FF",
        "THINKING":     "#A855F7",
        "SPEAKING":     "#22C55E",
        "FOCUS":        "#6366F1",
        "GAMING":       "#14B8A6",
        "OVERLOAD":     "#F97316",
        "ERROR":        "#EF4444",
    }

    def __init__(
        self,
        root: tk.Tk,
        on_click: Optional[Callable[[], None]] = None,
        width: int = 220,
        height: int = 300,
    ):
        self.root = root
        self.on_click = on_click
        self.width = width
        self.height = height

        self.state = "INITIALISING"
        self.phase = 0.0
        self.blink_counter = 0
        self.is_blinking = False
        self._bubble_text = ""
        self._bubble_after_id: Optional[str] = None
        self._drag_start_x = 0
        self._drag_start_y = 0
        self._was_dragged = False
        self._closed = False
        self._happy_until = 0.0
        self._fy = 0.0
        self._ox = width / 2
        self._oy = 62
        self._session_start = time.monotonic()
        self._last_break_remind = self._session_start
        self._pointer_dx = 0.0
        self._pointer_dy = 0.0

        self.win = tk.Toplevel(root)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.configure(bg=TRANSPARENT_KEY)
        try:
            self.win.attributes("-transparentcolor", TRANSPARENT_KEY)
        except tk.TclError:
            pass

        screen_w = self.win.winfo_screenwidth()
        screen_h = self.win.winfo_screenheight()
        pos_x = max(0, screen_w - self.width - 24)
        pos_y = max(0, screen_h - self.height - 64)
        self.win.geometry(f"{self.width}x{self.height}+{pos_x}+{pos_y}")

        self.canvas = tk.Canvas(
            self.win,
            width=self.width,
            height=self.height,
            bg=TRANSPARENT_KEY,
            highlightthickness=0,
            bd=0,
        )
        self.canvas.pack(fill="both", expand=True)

        self.canvas.bind("<ButtonPress-1>", self._on_mouse_down)
        self.canvas.bind("<B1-Motion>", self._on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_mouse_up)

        self._animate()

    def set_state(self, new_state: str, message: str = ""):
        if self._closed:
            return
        state_up = str(new_state or "IDLE").upper()
        try:
            self.root.after(0, lambda: self._apply_state(state_up, message))
        except Exception:
            pass

    def say(self, text: str, duration_ms: int = 4500):
        if self._closed or not text:
            return
        short_text = str(text).strip()
        if len(short_text) > 95:
            short_text = short_text[:92] + "..."
        try:
            self.root.after(0, lambda: self._apply_say(short_text, duration_ms))
        except Exception:
            pass

    def destroy(self):
        self._closed = True
        try:
            self.win.destroy()
        except Exception:
            pass

    def _apply_state(self, state_up: str, message: str):
        if self._closed:
            return
        self.state = state_up
        if message:
            self._apply_say(message, 4000)

    def _apply_say(self, text: str, duration_ms: int):
        if self._closed:
            return
        self._bubble_text = text
        if self._bubble_after_id is not None:
            try:
                self.win.after_cancel(self._bubble_after_id)
            except Exception:
                pass
        self._bubble_after_id = self.win.after(duration_ms, self._clear_bubble)

    def _clear_bubble(self):
        self._bubble_text = ""
        self._bubble_after_id = None

    def _on_mouse_down(self, event):
        self._drag_start_x = event.x
        self._drag_start_y = event.y
        self._was_dragged = False

    def _on_mouse_drag(self, event):
        dx = event.x - self._drag_start_x
        dy = event.y - self._drag_start_y
        if abs(dx) > 3 or abs(dy) > 3:
            self._was_dragged = True
        new_x = self.win.winfo_x() + dx
        new_y = self.win.winfo_y() + dy
        self.win.geometry(f"+{new_x}+{new_y}")

    def _on_mouse_up(self, _event):
        if not self._was_dragged:
            self._happy_until = time.monotonic() + HAPPY_SECONDS
            if callable(self.on_click):
                try:
                    self.on_click()
                except Exception:
                    pass

    def _p(self, x: float, y: float):
        return self._ox + (x - 100), self._oy + y + self._fy

    def _flat(self, pts):
        out = []
        for x, y in pts:
            px, py = self._p(x, y)
            out += [px, py]
        return out

    def _circle(self, x, y, r, **kw):
        px, py = self._p(x, y)
        return self.canvas.create_oval(px - r, py - r, px + r, py + r, **kw)

    def _rrect(self, x1, y1, x2, y2, r, **kwargs):
        a, b = self._p(x1, y1)
        c, d = self._p(x2, y2)
        return self._draw_rounded_rect(a, b, c, d, r, **kwargs)

    def _draw_rounded_rect(self, x1, y1, x2, y2, r, **kwargs):
        r = max(0.0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
        points = [
            x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
            x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
            x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
        ]
        return self.canvas.create_polygon(points, smooth=True, **kwargs)

    @staticmethod
    def _bt(x, y):
        return 100 + BRAIN_SCALE * (x - 100), 84 + BRAIN_SCALE * (y - 85)

    def _animate(self):
        if self._closed:
            return
        self.phase += 0.12
        self.blink_counter += 1
        if self.blink_counter > 105:
            self.is_blinking = True
        if self.blink_counter > 110:
            self.is_blinking = False
            self.blink_counter = 0
        self._render()
        self.win.after(33, self._animate)

    def _arm_angles(self, happy: bool):
        ph = self.phase
        if happy:
            return 150 + 10 * math.sin(ph * 8), -150 - 10 * math.sin(ph * 8)
        st = self.state
        if st == "INITIALISING":
            return 125 + 20 * math.sin(ph * 5), -4 - 4 * math.sin(ph * 0.8)
        if st == "LISTENING":
            return 120 + 3 * math.sin(ph * 1.2), -6 - 4 * math.sin(ph * 0.8 + 1)
        if st == "THINKING":
            return 4 + 3 * math.sin(ph * 0.8), -150 + 3 * math.sin(ph * 1.5)
        if st == "SPEAKING":
            return 25 + 22 * math.sin(ph * 2.0), -25 + 22 * math.sin(ph * 2.0 + 1.6)
        if st == "ERROR":
            return 45 + 4 * math.sin(ph * 3), -45 - 4 * math.sin(ph * 3)
        return 4 + 5 * math.sin(ph * 0.8), -4 - 5 * math.sin(ph * 0.8 + 1)

    def _arm(self, sx, sy, base, deg, limb_color, hand_color):
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        bx, by = base
        dx, dy = bx * ca - by * sa, bx * sa + by * ca
        x1, y1 = self._p(sx, sy)
        x2, y2 = self._p(sx + dx, sy + dy)
        self.canvas.create_line(x1, y1, x2, y2, fill=limb_color, width=9, capstyle="round")
        hx, hy = self._p(sx + dx * 1.06, sy + dy * 1.06)
        self.canvas.create_oval(hx - 8, hy - 8, hx + 8, hy + 8, fill=hand_color, outline="")

    def _render(self):
        c = self.canvas
        c.delete("all")

        now = time.monotonic()
        happy = now < self._happy_until
        if happy:
            p = 1 - (self._happy_until - now) / HAPPY_SECONDS
            lift = abs(math.sin(p * math.pi * 2)) * 30
            self._fy = -lift
        else:
            lift = 0.0
            self._fy = math.sin(self.phase * 0.7) * 4.0

        accent = self.STATE_COLORS.get(self.state, ORANGE)
        cx = self._ox

        if self._bubble_text:
            self._draw_rounded_rect(
                8, 4, self.width - 8, 68, 14,
                fill="#12161E", outline=accent, width=2,
            )
            c.create_text(
                cx, 36, text=self._bubble_text, fill=accent,
                width=self.width - 36, font=("Segoe UI", 9, "bold"), justify="center",
            )

        shadow_r = 38 - lift * 0.45 - self._fy * 0.4
        sy = self._oy + 224
        c.create_oval(cx - shadow_r, sy - 6, cx + shadow_r, sy + 6, fill="#1A1D24", outline="")

        if self.state in ("LISTENING", "THINKING", "INITIALISING"):
            pulse = (math.sin(self.phase * 2.2) + 1) / 2
            ring_r = 64 + pulse * 8
            hx, hy = self._p(100, 84)
            c.create_oval(hx - ring_r, hy - ring_r, hx + ring_r, hy + ring_r,
                          outline=accent, width=2)

        for lx in (82, 104):
            self._rrect(lx, 190, lx + 14, 212, 5, fill=LIMB, outline=ORANGE, width=2)
        self._rrect(77, 207, 101, 217, 5, fill=ORANGE, outline="")
        self._rrect(99, 207, 123, 217, 5, fill=ORANGE, outline="")

        self._rrect(70, 140, 130, 195, 16, fill=BODY, outline=ORANGE, width=3)
        c.create_line(*self._flat([(78, 178), (92, 178)]), fill=ORANGE, width=2, capstyle="round")
        c.create_line(*self._flat([(108, 178), (122, 178)]), fill=ORANGE, width=2, capstyle="round")
        c.create_line(*self._flat([(100, 184), (100, 192)]), fill=ORANGE, width=2, capstyle="round")
        speed = 6.0 if self.state in ("THINKING", "SPEAKING") else 2.6
        core_r = 8 + math.sin(self.phase * speed) * 1.8
        self._circle(100, 162, core_r, fill=accent, outline="")
        self._circle(100, 162, 3.5, fill=WHITE, outline="")

        self._rrect(90, 128, 110, 142, 4, fill=LIMB, outline=ORANGE, width=2)

        for (x, y, r) in BRAIN_CIRCLES:
            bx, by = self._bt(x, y)
            self._circle(bx, by, r * BRAIN_SCALE + 3.4, fill=WHITE, outline="")
        for (x, y, r) in BRAIN_CIRCLES:
            bx, by = self._bt(x, y)
            self._circle(bx, by, r * BRAIN_SCALE, fill=GRAY, outline="")
        for fold in BRAIN_FOLDS:
            pts = [self._bt(x, y) for x, y in fold]
            c.create_line(*self._flat(pts), fill=WHITE, width=1.6, smooth=True, capstyle="round")
        for (x, y) in BRAIN_DOTS:
            bx, by = self._bt(x, y)
            self._circle(bx, by, 1.2, fill="#D9D9D9", outline="")

        a1x, a1y = self._p(53, 37)
        a2x, a2y = self._p(147, 131)
        c.create_arc(a1x, a1y, a2x, a2y, start=-90, extent=180, style="pieslice",
                     fill=CIRCUIT_BG, outline=ORANGE, width=3)
        for trace in TRACES:
            c.create_line(*self._flat(trace), fill=ORANGE, width=2, capstyle="round", joinstyle="round")
        for (x, y) in TRACE_DOTS:
            self._circle(x, y, 2.4, fill=ORANGE, outline="")
        self._rrect(139, 80, 145, 96, 2, fill=ORANGE, outline="")

        self._rrect(58, 70, 138, 112, 20, fill=DARK, outline=ORANGE, width=2.5)

        e = 0.1 if self.is_blinking else 1.0
        if happy:
            e = 0.5
        if self.state == "THINKING":
            px, py = math.sin(self.phase * 1.6) * 4, -2.0
        elif self.state == "ERROR":
            px, py = 0.0, 1.0
        else:
            # Fare imlecini yumuşak şekilde gözlerle takip et
            try:
                mx, my = self.win.winfo_pointerxy()
                cx = self.win.winfo_rootx() + self.width / 2
                cy = self.win.winfo_rooty() + 120
                dx, dy = mx - cx, my - cy
                dist = math.hypot(dx, dy) or 1.0
                px = max(-3.5, min(3.5, (dx / dist) * 3.2))
                py = max(-2.5, min(2.5, (dy / dist) * 2.2))
            except Exception:
                px, py = math.sin(self.phase * 0.5) * 1.5, 0.0

        # 50 dakika kesintisiz oturumda su/mola hatırlatması (Oyun Modunda sessiz)
        now_m = time.monotonic()
        if self.state not in ("GAMING", "ERROR") and (now_m - self._last_break_remind) >= 3000.0:
            self._last_break_remind = now_m
            self.say("💧 50 dakikadır ekrandasın — biraz su içip gözlerini dinlendir!", duration_ms=6500)

        lx1, ly1 = self._p(70, 91 - 12 * e)
        lx2, ly2 = self._p(94, 91 + 12 * e)
        c.create_oval(lx1, ly1, lx2, ly2, fill=WHITE, outline="")
        eye_color = accent if self.state != "IDLE" else ORANGE
        self._rrect(108, 91 - 12 * e, 132, 91 + 12 * e, 7 * e, fill=eye_color, outline="")
        if e > 0.4:
            self._circle(83 + px, 91 + py, 6 * e, fill=DARK, outline="")
            self._rrect(115 + px, 86 + py * 0.5, 125 + px, 96 + py * 0.5, 3, fill=DARK, outline="")
            self._circle(85 + px, 88 + py, 2, fill=WHITE, outline="")

        if self.state == "SPEAKING":
            bar_h = 3 + abs(math.sin(self.phase * 3.2)) * 8
            self._rrect(94, 106 - bar_h / 2, 108, 106 + bar_h / 2, 3, fill=accent, outline="")
        elif self.state == "ERROR":
            c.create_line(*self._flat([(92, 108), (101, 104), (110, 108)]),
                          fill=accent, width=2.5, smooth=True, capstyle="round")
        else:
            c.create_line(*self._flat([(92, 104), (101, 108), (110, 104)]),
                          fill=ORANGE, width=2.5, smooth=True, capstyle="round")

        if happy:
            self._circle(68, 103, 3.5, fill=ORANGE, outline="")
            self._circle(134 - 4, 103, 3.5, fill=ORANGE, outline="")

        ang_l, ang_r = self._arm_angles(happy)
        self._arm(72, 150, (-24, 26), ang_l, "#8A8A8A", WHITE)
        self._arm(128, 150, (24, 26), ang_r, ORANGE, ORANGE)

        if self.state == "THINKING":
            for i, (x, y, r) in enumerate([(158, 40, 3), (168, 30, 4), (180, 18, 5)]):
                lit = math.sin(self.phase * 2.5 - i * 0.9) > 0
                self._circle(x, y, r, fill=accent if lit else "#3A2A55", outline="")


if __name__ == "__main__":
    demo_root = tk.Tk()
    demo_root.withdraw()
    m = MascotOverlay(demo_root, on_click=lambda: m.say("Bana tıkladın!"))
    m.set_state("INITIALISING", "Merhaba, ben Vori!")
    demo_root.after(2500, lambda: m.set_state("LISTENING", "Dinliyorum..."))
    demo_root.after(5000, lambda: m.set_state("THINKING", "Düşünüyorum..."))
    demo_root.after(8000, lambda: m.set_state("SPEAKING", "Tüm sistemler aktif!"))
    demo_root.after(11000, lambda: m.set_state("ERROR", "Bir şeyler ters gitti."))
    demo_root.after(14000, lambda: m.set_state("IDLE"))
    demo_root.mainloop()
