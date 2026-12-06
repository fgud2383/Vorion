#!/usr/bin/env python3
"""
VORI - Vorion Robotics Masaüstü Maskotu (Tkinter Overlay · v3.7 Modern Gövde)
Yarısı beyin, yarısı devre kartı olan yüz korunur; katmanlı modern robotik gövde,
eklemli kollar/bacaklar, itici hover ayakları ve akıcı yaylı animasyonlarla
%25 daha kompakt boyutta (165x225) sağ alt köşede yaşar.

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
ORANGE_SOFT = "#FFB84D"
ORANGE_DARK = "#8C5408"
GRAY = "#4A4A4A"
WHITE = "#FFFFFF"
DARK = "#0B0B0B"
BODY = "#161B24"
BODY_INNER = "#0E121A"
BODY_HIGHLIGHT = "#283142"
LIMB = "#252C38"
LIMB_HI = "#3A4456"
CIRCUIT_BG = "#1A1208"

# Beyin yarısını oluşturan daireler (x, y, r) — yüz aynı kalır!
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

# Devre yolları (sağ yarı — yüz aynı kalır!)
TRACES = [
    [(104, 50), (124, 50), (124, 60), (134, 60)],
    [(104, 60), (116, 60)],
    [(104, 120), (122, 120), (122, 112), (132, 112)],
    [(104, 112), (112, 112)],
    [(118, 50), (118, 45)],
]
TRACE_DOTS = [(104, 50), (104, 60), (134, 60), (104, 120), (104, 112), (132, 112)]

HAPPY_SECONDS = 1.25
MASCOT_SCALE = 0.75  # Önceki boyuta göre %25 daha kompakt (220x300 -> 165x225)


class MascotOverlay:
    """Sağ alt köşede duran, sürüklenebilir, %25 daha kompakt, modern gövdeli maskot (Vori)."""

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
        width: int = 165,
        height: int = 225,
    ):
        self.root = root
        self.on_click = on_click
        self.width = int(width)
        self.height = int(height)
        self.scale = MASCOT_SCALE * (self.width / 165.0)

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
        self._head_dy = 0.0
        self._ox = self.width / 2.0
        self._oy = 46.0 * (self.height / 225.0)
        self._session_start = time.monotonic()
        self._last_break_remind = self._session_start

        # Yumuşak yaylı (spring-damped) eklem açıları
        self._cur_sh_l = 8.0
        self._cur_sh_r = -8.0
        self._cur_el_l = -18.0
        self._cur_el_r = 18.0
        self._focus_locked = False
        self._topmost_tick = 0
        self._read_cycle = 0.0
        try:
            from app_config import get_app_config_value
            self.focus_reading_enabled = bool(get_app_config_value("mascot_focus_reading", True))
            self._visible = bool(get_app_config_value("mascot_enabled", True))
        except Exception:
            self.focus_reading_enabled = True
            self._visible = True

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
        pos_x = max(0, screen_w - self.width - 20)
        pos_y = max(0, screen_h - self.height - 58)
        self.win.geometry(f"{self.width}x{self.height}+{pos_x}+{pos_y}")
        if not self._visible:
            self.win.withdraw()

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

    def set_focus_reading_enabled(self, enabled: bool):
        self.focus_reading_enabled = bool(enabled)

    def set_focus_lock(self, locked: bool, message: str = ""):
        """
        Odak Modu veya Pomodoro aktifken Vori'nin kitap okuma durumunun
        arka plan pencere/mikrofon güncellemeleriyle kendi kendine kapanmasını önler.
        """
        self._focus_locked = bool(locked)
        if self._closed:
            return
        target = "FOCUS" if self._focus_locked else "LISTENING"
        try:
            self.root.after(0, lambda: self._apply_state(target, message))
        except Exception:
            self._apply_state(target, message)

    def set_visible(self, visible: bool):
        """Kullanıcının Vori maskotunu masaüstünde anında açıp kapatmasını sağlar."""
        self._visible = bool(visible)
        if self._closed:
            return

        def _do():
            if self._closed or not self.win.winfo_exists():
                return
            if self._visible:
                self.win.deiconify()
                try:
                    self.win.attributes("-topmost", True)
                    self.win.lift()
                except Exception:
                    pass
                self._render()
            else:
                self._clear_bubble()
                self.win.withdraw()

        try:
            self.root.after(0, _do)
        except Exception:
            try:
                _do()
            except Exception:
                pass

    def set_state(self, new_state: str, message: str = ""):
        if self._closed:
            return
        state_up = str(new_state or "IDLE").upper()
        try:
            self.root.after(0, lambda: self._apply_state(state_up, message))
        except Exception:
            pass

    def say(self, text: str, duration_ms: int = 4500):
        if self._closed or not self._visible or not text:
            return
        short_text = str(text).strip()
        if len(short_text) > 85:
            short_text = short_text[:82] + "..."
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
        if self._focus_locked and state_up in ("IDLE", "LISTENING", "INITIALISING"):
            state_up = "FOCUS"
        self.state = state_up
        if message:
            self._apply_say(message, 4000)

    def _apply_say(self, text: str, duration_ms: int):
        if self._closed or not self._visible:
            return
        self._bubble_text = text
        if self._bubble_after_id is not None:
            try:
                self.win.after_cancel(self._bubble_after_id)
            except Exception:
                pass
        try:
            self._bubble_after_id = self.win.after(duration_ms, self._clear_bubble)
        except Exception:
            self._bubble_after_id = None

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

    def _p(self, x: float, y: float, extra_dy: float = 0.0):
        s = self.scale
        return self._ox + (x - 100.0) * s, self._oy + (y + self._fy + extra_dy) * s

    def _flat(self, pts, extra_dy: float = 0.0):
        out = []
        for x, y in pts:
            px, py = self._p(x, y, extra_dy=extra_dy)
            out += [px, py]
        return out

    def _circle(self, x, y, r, extra_dy: float = 0.0, **kw):
        px, py = self._p(x, y, extra_dy=extra_dy)
        sr = max(0.8, r * self.scale)
        return self.canvas.create_oval(px - sr, py - sr, px + sr, py + sr, **kw)

    def _rrect(self, x1, y1, x2, y2, r, extra_dy: float = 0.0, **kwargs):
        a, b = self._p(x1, y1, extra_dy=extra_dy)
        c, d = self._p(x2, y2, extra_dy=extra_dy)
        return self._draw_rounded_rect(a, b, c, d, r * self.scale, **kwargs)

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
        try:
            if not self.win.winfo_exists():
                self._closed = True
                return
            if not self._visible:
                self.win.after(180, self._animate)
                return
            self.phase += 0.115
            self._read_cycle = (self._read_cycle + 0.0042) % 1.0
            self._topmost_tick += 1
            if self._topmost_tick >= 95:
                self._topmost_tick = 0
                try:
                    self.win.attributes("-topmost", True)
                except Exception:
                    pass
            self.blink_counter += 1
            if self.blink_counter > 108:
                self.is_blinking = True
            if self.blink_counter > 113:
                self.is_blinking = False
                self.blink_counter = 0
            self._render()
            self.win.after(32, self._animate)
        except Exception:
            if not self._closed:
                try:
                    self.win.after(60, self._animate)
                except Exception:
                    pass

    def _target_arm_pose(self, happy: bool):
        """Duruma göre omuz ve dirsek hedef açıları (sol/sağ) döndürür."""
        ph = self.phase
        if happy:
            w = 18 * math.sin(ph * 6.5)
            return 142 + w, -142 - w, 22, -22
        st = self.state
        is_reading = (st == "FOCUS" or self._focus_locked) and self.focus_reading_enabled
        if is_reading:
            # İki kolla önde kitabı doğal açıyla kavrama + sayfa çevirme anında sağ elin sayfayı çevirmesi
            cyc = self._read_cycle
            if cyc >= 0.80:
                t_f = (cyc - 0.80) / 0.20  # 0 -> 1
                arc = math.sin(t_f * math.pi)
                # Sağ kol sayfayı sağdan sola kavisle çevirip yerine döner
                return -26.0 + 1.5 * math.sin(ph * 0.9), 26.0 - arc * 22.0, 54.0, -54.0 - arc * 18.0
            breath_arm = 1.6 * math.sin(ph * 0.85)
            return -26.0 + breath_arm, 26.0 - breath_arm, 54.0, -54.0
        if st == "INITIALISING":
            return 118 + 22 * math.sin(ph * 4.5), -14 - 5 * math.sin(ph * 0.9), 26, 20
        if st == "LISTENING":
            return 108 + 5 * math.sin(ph * 1.4), -12 - 5 * math.sin(ph * 1.1 + 1.0), 34, 18
        if st == "THINKING":
            return 10 + 4 * math.sin(ph * 0.8), -132 + 6 * math.sin(ph * 1.6), -22, -42
        if st == "SPEAKING":
            g = 24 * math.sin(ph * 2.3)
            return 34 + g, -34 + 24 * math.sin(ph * 2.3 + 1.5), -32 + g * 0.4, 32 - g * 0.4
        if st == "ERROR":
            sh = 6 * math.sin(ph * 4.2)
            return 48 + sh, -48 - sh, -28, 28
        # IDLE — doğal hafif nefes ve el sallanması
        return 10 + 5 * math.sin(ph * 0.75), -10 - 5 * math.sin(ph * 0.75 + 0.9), -18 - 4 * math.sin(ph * 0.75), 18 + 4 * math.sin(ph * 0.75 + 0.9)

    def _draw_articulated_arm(self, sx, sy, side: int, sh_deg: float, el_deg: float, accent: str):
        """Gerçekçi 2 segmentli robotik kol (omuz pauldronu + üst kol + dirsek eklemi + ön kol + ışıklı bilek + el)."""
        c = self.canvas
        s = self.scale
        # Omuz zırhı (pauldron)
        self._circle(sx, sy, 8.2, fill=BODY_HIGHLIGHT, outline=ORANGE, width=max(1.2, 1.8 * s))
        self._circle(sx, sy, 3.6, fill=LIMB, outline="")

        # Üst kol vektörü
        a1 = math.radians(sh_deg)
        u_bx, u_by = side * 12.0, 18.0
        ux = u_bx * math.cos(a1) - u_by * math.sin(a1)
        uy = u_bx * math.sin(a1) + u_by * math.cos(a1)
        ex, ey = sx + ux, sy + uy

        # Ön kol vektörü (omuz + dirsek açısı)
        a2 = math.radians(sh_deg + el_deg)
        f_bx, f_by = side * 9.0, 17.0
        fx = f_bx * math.cos(a2) - f_by * math.sin(a2)
        fy = f_bx * math.sin(a2) + f_by * math.cos(a2)
        wx, wy = ex + fx, ey + fy

        p_sh = self._p(sx, sy)
        p_el = self._p(ex, ey)
        p_wr = self._p(wx, wy)

        # Üst kol (gölgeli katman + metalik parıltı)
        c.create_line(*p_sh, *p_el, fill=LIMB, width=max(5.5, 8.5 * s), capstyle="round")
        c.create_line(*p_sh, *p_el, fill=LIMB_HI, width=max(2.2, 3.2 * s), capstyle="round")

        # Dirsek servo eklemi
        self._circle(ex, ey, 5.2, fill=BODY, outline=ORANGE if side > 0 else "#94A3B8", width=max(1.0, 1.5 * s))
        self._circle(ex, ey, 2.0, fill=accent if side > 0 else WHITE, outline="")

        # Ön kol
        c.create_line(*p_el, *p_wr, fill=BODY_HIGHLIGHT if side < 0 else "#3B2B15", width=max(4.8, 7.2 * s), capstyle="round")
        c.create_line(*p_el, *p_wr, fill="#7C8798" if side < 0 else ORANGE, width=max(1.8, 2.6 * s), capstyle="round")

        # Işıklı bilek halkası & modern robotik el
        hx, hy = ex + fx * 1.12, ey + fy * 1.12
        self._circle(wx, wy, 4.2, fill=BODY, outline=accent, width=max(1.0, 1.4 * s))
        hand_fill = WHITE if side < 0 else ORANGE_SOFT
        self._circle(hx, hy, 5.8, fill=hand_fill, outline=BODY, width=max(1.0, 1.4 * s))
        self._circle(hx - side * 1.2, hy - 1.2, 1.8, fill=WHITE, outline="")

    def _draw_modern_legs_and_thrusters(self, accent: str, lift: float):
        """Eklemli modern robotik bacaklar + hover-thruster itici alevi."""
        c = self.canvas
        s = self.scale
        sway = math.sin(self.phase * 0.75) * 1.6
        thrust = 1.0 + 0.35 * math.sin(self.phase * 5.2) + (0.45 if self.state in ("SPEAKING", "THINKING") or lift > 2 else 0.0)

        for idx, lx in enumerate((83.5, 116.5)):
            sign = -1 if idx == 0 else 1
            hip_x, hip_y = lx, 191.0
            knee_x, knee_y = lx + sign * 1.5 + sway * 0.4, 203.0
            foot_x, foot_y = lx + sign * 2.0 + sway * 0.6, 214.0

            # Hover itici plazma alevi (botların altında yumuşak parıltı)
            flame_len = 8.5 * thrust
            p_f1 = self._p(foot_x - 5.5, foot_y + 4)
            p_f2 = self._p(foot_x + 5.5, foot_y + 4)
            p_tip = self._p(foot_x, foot_y + 4 + flame_len)
            c.create_polygon(*p_f1, *p_f2, *p_tip, fill=accent, outline="", smooth=True)
            p_in1 = self._p(foot_x - 2.6, foot_y + 4)
            p_in2 = self._p(foot_x + 2.6, foot_y + 4)
            p_itip = self._p(foot_x, foot_y + 4 + flame_len * 0.55)
            c.create_polygon(*p_in1, *p_in2, *p_itip, fill=WHITE, outline="", smooth=True)

            # Üst & alt bacak segmentleri
            p_hip = self._p(hip_x, hip_y)
            p_kn = self._p(knee_x, knee_y)
            p_ft = self._p(foot_x, foot_y)
            c.create_line(*p_hip, *p_kn, fill=LIMB, width=max(5.5, 8.2 * s), capstyle="round")
            c.create_line(*p_kn, *p_ft, fill=BODY_HIGHLIGHT, width=max(5.0, 7.2 * s), capstyle="round")
            # Diz eklemi
            self._circle(knee_x, knee_y, 4.2, fill=BODY, outline=ORANGE, width=max(1.0, 1.4 * s))
            # Modern hover bot
            self._rrect(foot_x - 9.5, foot_y - 3, foot_x + 9.5, foot_y + 5.5, 4.5, fill=BODY_HIGHLIGHT, outline=ORANGE, width=max(1.1, 1.6 * s))
            self._rrect(foot_x - 6.5, foot_y + 2.2, foot_x + 6.5, foot_y + 5.0, 2.0, fill=accent, outline="")

    def _draw_modern_torso(self, accent: str, breath: float):
        """Katmanlı, zırhlı, ışıklı reaktör çekirdekli modern robotik gövde."""
        c = self.canvas
        s = self.scale

        # Bel eklemi (pelvis servo)
        self._rrect(80, 183, 120, 195, 7, fill=LIMB, outline=ORANGE_DARK, width=max(1.0, 1.5 * s))
        self._rrect(92, 186, 108, 192, 3, fill=accent, outline="")

        # Ana gövde dış zırhı (omuzları geniş, beli daralan modern siluet)
        torso_pts = [
            (72, 141 - breath * 0.4),
            (128, 141 - breath * 0.4),
            (132, 157),
            (124, 185),
            (76, 185),
            (68, 157),
        ]
        c.create_polygon(*self._flat(torso_pts), fill=BODY, outline=ORANGE, width=max(1.6, 2.4 * s), smooth=True)

        # Üst göğüs metalik parıltı katmanı
        chest_pts = [
            (77, 144 - breath * 0.3),
            (123, 144 - breath * 0.3),
            (125, 160),
            (117, 174),
            (83, 174),
            (75, 160),
        ]
        c.create_polygon(*self._flat(chest_pts), fill=BODY_INNER, outline=BODY_HIGHLIGHT, width=max(1.0, 1.4 * s), smooth=True)

        # Yan havalandırma çizgileri (modern robotik kaburga detayı)
        for vy in (166, 172, 178):
            c.create_line(*self._flat([(74, vy), (84, vy)]), fill=ORANGE_DARK, width=max(1.1, 1.6 * s), capstyle="round")
            c.create_line(*self._flat([(116, vy), (126, vy)]), fill=ORANGE_DARK, width=max(1.1, 1.6 * s), capstyle="round")

        # Göğüs Reaktör Çekirdeği (dönen halka + nabızlı ışık)
        speed = 5.5 if self.state in ("THINKING", "SPEAKING") else 2.4
        core_r = 10.2 + math.sin(self.phase * speed) * 1.6
        self._circle(100, 159, 13.5, fill=DARK, outline=BODY_HIGHLIGHT, width=max(1.0, 1.5 * s))
        px, py = self._p(100, 159)
        arc_r = 12.0 * s
        ang_deg = (self.phase * (55 if self.state == "THINKING" else 22)) % 360
        c.create_arc(px - arc_r, py - arc_r, px + arc_r, py + arc_r, start=ang_deg, extent=110, outline=accent, width=max(1.3, 2.0 * s), style="arc")
        c.create_arc(px - arc_r, py - arc_r, px + arc_r, py + arc_r, start=(ang_deg + 180) % 360, extent=80, outline=ORANGE_SOFT, width=max(1.0, 1.4 * s), style="arc")
        self._circle(100, 159, core_r * 0.72, fill=accent, outline="")
        self._circle(100, 159, 3.6, fill=WHITE, outline="")

        # Konuşurken göğüste canlı ekolayzer çubukları
        if self.state == "SPEAKING":
            for i, bx in enumerate((80, 84, 116, 120)):
                bh = 3.0 + abs(math.sin(self.phase * 4.2 + i * 1.1)) * 7.5
                c.create_line(*self._flat([(bx, 159 - bh), (bx, 159 + bh)]), fill=accent, width=max(1.4, 2.0 * s), capstyle="round")

        # Boyun servo halkası (yaka detayı)
        self._rrect(88, 127, 112, 142, 5, fill=LIMB, outline=ORANGE, width=max(1.2, 1.8 * s))
        c.create_line(*self._flat([(91, 134), (109, 134)]), fill=BODY_HIGHLIGHT, width=max(1.2, 1.8 * s), capstyle="round")

    def _render(self):
        c = self.canvas
        c.delete("all")
        s = self.scale

        now = time.monotonic()
        happy = now < self._happy_until
        if happy:
            p = 1 - (self._happy_until - now) / HAPPY_SECONDS
            lift = abs(math.sin(p * math.pi * 2)) * 26.0
            self._fy = -lift
        else:
            lift = 0.0
            self._fy = math.sin(self.phase * 0.72) * 4.5

        # Nefes alma ve hafif gecikmeli kafa salınımı (canlı Pixar/robotik his)
        is_reading = (self.state == "FOCUS" or self._focus_locked) and self.focus_reading_enabled
        breath = math.sin(self.phase * 1.35) * 1.4
        self._head_dy = math.sin(self.phase * 0.72 - 0.55) * (1.0 if is_reading else 1.6) + (2.4 if is_reading else 0.0)

        # Yaylı (smooth lerp) kol eklemi geçişi
        t_sh_l, t_sh_r, t_el_l, t_el_r = self._target_arm_pose(happy)
        self._cur_sh_l += (t_sh_l - self._cur_sh_l) * 0.22
        self._cur_sh_r += (t_sh_r - self._cur_sh_r) * 0.22
        self._cur_el_l += (t_el_l - self._cur_el_l) * 0.22
        self._cur_el_r += (t_el_r - self._cur_el_r) * 0.22

        accent = self.STATE_COLORS.get(self.state, ORANGE)
        cx = self._ox

        # Konuşma balonu (kompakt %25 küçük pencereye uyumlu)
        if self._bubble_text:
            self._draw_rounded_rect(
                6, 3, self.width - 6, 52, 11,
                fill="#12161E", outline=accent, width=1.6,
            )
            c.create_text(
                cx, 27, text=self._bubble_text, fill=accent,
                width=self.width - 22, font=("Segoe UI", 8, "bold"), justify="center",
            )

        # Dinamik zemin gölgesi
        shadow_r = max(14.0, (36.0 - lift * 0.45 - self._fy * 0.4) * s)
        sy = self._oy + 228.0 * s
        c.create_oval(cx - shadow_r, sy - 4.5 * s, cx + shadow_r, sy + 4.5 * s, fill="#161A22", outline="")

        # Dinleme / Düşünme / Başlatma durum halkası
        if self.state in ("LISTENING", "THINKING", "INITIALISING"):
            pulse = (math.sin(self.phase * 2.3) + 1.0) / 2.0
            ring_r = (62.0 + pulse * 8.0) * s
            hx, hy = self._p(100, 84, extra_dy=self._head_dy)
            c.create_oval(hx - ring_r, hy - ring_r, hx + ring_r, hy + ring_r, outline=accent, width=max(1.2, 1.8 * s))

        # 1. Modern Hover Bacaklar + İtici Alevi
        self._draw_modern_legs_and_thrusters(accent, lift)

        # 2. Katmanlı Modern Gövde + Reaktör Çekirdeği
        self._draw_modern_torso(accent, breath)

        # 3. KAFA & YÜZ (ORİJİNAL YÜZ BİREBİR KORUNUR!)
        hdy = self._head_dy
        for (x, y, r) in BRAIN_CIRCLES:
            bx, by = self._bt(x, y)
            self._circle(bx, by, r * BRAIN_SCALE + 3.4, extra_dy=hdy, fill=WHITE, outline="")
        for (x, y, r) in BRAIN_CIRCLES:
            bx, by = self._bt(x, y)
            self._circle(bx, by, r * BRAIN_SCALE, extra_dy=hdy, fill=GRAY, outline="")
        for fold in BRAIN_FOLDS:
            pts = [self._bt(x, y) for x, y in fold]
            c.create_line(*self._flat(pts, extra_dy=hdy), fill=WHITE, width=max(1.1, 1.6 * s), smooth=True, capstyle="round")
        for (x, y) in BRAIN_DOTS:
            bx, by = self._bt(x, y)
            self._circle(bx, by, 1.2, extra_dy=hdy, fill="#D9D9D9", outline="")

        a1x, a1y = self._p(53, 37, extra_dy=hdy)
        a2x, a2y = self._p(147, 131, extra_dy=hdy)
        c.create_arc(a1x, a1y, a2x, a2y, start=-90, extent=180, style="pieslice",
                     fill=CIRCUIT_BG, outline=ORANGE, width=max(1.8, 3.0 * s))
        for trace in TRACES:
            c.create_line(*self._flat(trace, extra_dy=hdy), fill=ORANGE, width=max(1.3, 2.0 * s), capstyle="round", joinstyle="round")
        for (x, y) in TRACE_DOTS:
            self._circle(x, y, 2.4, extra_dy=hdy, fill=ORANGE, outline="")
        self._rrect(139, 80, 145, 96, 2, extra_dy=hdy, fill=ORANGE, outline="")

        # Vizör
        self._rrect(58, 70, 138, 112, 20, extra_dy=hdy, fill=DARK, outline=ORANGE, width=max(1.6, 2.5 * s))

        e = 0.1 if self.is_blinking else 1.0
        if happy:
            e = 0.5
        if self.state == "THINKING":
            px, py = math.sin(self.phase * 1.6) * 4, -2.0
        elif is_reading:
            # Gerçekçi satır satır okuma (sol sayfa 4 satır -> sağ sayfa 4 satır -> sayfa çevirme takibi)
            cyc = self._read_cycle
            if cyc < 0.80:
                read_prog = cyc / 0.80  # 0..1 boyunca 8 satır (4 sol, 4 sağ)
                page_half = 0 if read_prog < 0.5 else 1
                half_prog = (read_prog * 2.0) % 1.0
                line_idx = int(half_prog * 4.0)
                line_pos = (half_prog * 4.0) % 1.0
                # Hızlı satır başı dönüşü (saccade) + akıcı satır takibi
                smooth_x = line_pos / 0.88 if line_pos < 0.88 else 1.0 - ((line_pos - 0.88) / 0.12)
                if page_half == 0:
                    px = -3.4 + smooth_x * 2.6
                else:
                    px = 0.6 + smooth_x * 2.8
                py = 1.8 + (line_idx / 3.0) * 1.9
            else:
                # Sayfa çevrilirken göz sağdan tekrar sol üst satır başına döner
                t_f = (cyc - 0.80) / 0.20
                px = 3.2 - t_f * 6.6
                py = 3.6 - t_f * 1.8
        elif self.state == "ERROR":
            px, py = 0.0, 1.0
        else:
            try:
                mx, my = self.win.winfo_pointerxy()
                wcx = self.win.winfo_rootx() + self.width / 2
                wcy = self.win.winfo_rooty() + int(90 * s)
                dx, dy = mx - wcx, my - wcy
                dist = math.hypot(dx, dy) or 1.0
                px = max(-3.5, min(3.5, (dx / dist) * 3.2))
                py = max(-2.5, min(2.5, (dy / dist) * 2.2))
            except Exception:
                px, py = math.sin(self.phase * 0.5) * 1.5, 0.0

        # 50 dakika kesintisiz oturumda su/mola hatırlatması
        now_m = time.monotonic()
        if self.state not in ("GAMING", "ERROR") and (now_m - self._last_break_remind) >= 3000.0:
            self._last_break_remind = now_m
            self.say("💧 50 dakikadır ekrandasın — biraz su içip gözlerini dinlendir!", duration_ms=6500)

        lx1, ly1 = self._p(70, 91 - 12 * e, extra_dy=hdy)
        lx2, ly2 = self._p(94, 91 + 12 * e, extra_dy=hdy)
        c.create_oval(lx1, ly1, lx2, ly2, fill=WHITE, outline="")
        eye_color = accent if self.state != "IDLE" else ORANGE
        self._rrect(108, 91 - 12 * e, 132, 91 + 12 * e, 7 * e, extra_dy=hdy, fill=eye_color, outline="")
        if e > 0.4:
            self._circle(83 + px, 91 + py, 6 * e, extra_dy=hdy, fill=DARK, outline="")
            self._rrect(115 + px, 86 + py * 0.5, 125 + px, 96 + py * 0.5, 3, extra_dy=hdy, fill=DARK, outline="")
            self._circle(85 + px, 88 + py, 2, extra_dy=hdy, fill=WHITE, outline="")

        if self.state == "SPEAKING":
            bar_h = 3 + abs(math.sin(self.phase * 3.2)) * 8
            self._rrect(94, 106 - bar_h / 2, 108, 106 + bar_h / 2, 3, extra_dy=hdy, fill=accent, outline="")
        elif self.state == "ERROR":
            c.create_line(*self._flat([(92, 108), (101, 104), (110, 108)], extra_dy=hdy),
                          fill=accent, width=max(1.6, 2.5 * s), smooth=True, capstyle="round")
        else:
            c.create_line(*self._flat([(92, 104), (101, 108), (110, 104)], extra_dy=hdy),
                          fill=ORANGE, width=max(1.6, 2.5 * s), smooth=True, capstyle="round")

        if happy:
            self._circle(68, 103, 3.5, extra_dy=hdy, fill=ORANGE, outline="")
            self._circle(130, 103, 3.5, extra_dy=hdy, fill=ORANGE, outline="")

        # 4. Eklemli 2-Segmentli Modern Kollar & Kitap Okuma Katmanlaması
        if is_reading:
            # Önce üst kollar, üstüne 3B gerçekçi açık kitap, en üste kitabı yanlardan tutan eller!
            self._draw_articulated_arm(69, 148, -1, self._cur_sh_l, self._cur_el_l, accent)
            self._draw_articulated_arm(131, 148, 1, self._cur_sh_r, self._cur_el_r, accent)
            self._draw_reading_book(accent)
        else:
            self._draw_articulated_arm(69, 148, -1, self._cur_sh_l, self._cur_el_l, accent)
            self._draw_articulated_arm(131, 148, 1, self._cur_sh_r, self._cur_el_r, accent)

        if self.state == "THINKING":
            for i, (x, y, r) in enumerate([(154, 42, 3), (164, 31, 4), (175, 20, 5)]):
                lit = math.sin(self.phase * 2.5 - i * 0.9) > 0
                self._circle(x, y, r, extra_dy=hdy, fill=accent if lit else "#3A2A55", outline="")


    def _draw_reading_book(self, accent: str):
        """
        Odaklanma ve Pomodoro modunda Vori'nin elinde tuttuğu gerçekçi 3B ciltli kitap,
        sayfa kalınlığı katmanları, satır takibi vurgusu, kurdele ayraç ve kavisli sayfa çevirme animasyonu.
        """
        c = self.canvas
        s = self.scale
        by = 156.5 + math.sin(self.phase * 1.05) * 1.1
        cyc = self._read_cycle

        # 1) Sayfalardan Vori'nin yüzüne vuran sıcak okuma ışığı hüzmesi
        glow_pts = [(66, by + 2), (134, by + 2), (124, by - 16), (76, by - 16)]
        c.create_polygon(*self._flat(glow_pts), fill="#261F14", outline="", stipple="gray25")

        # 2) Alt gölge & sert deri cilt kapağı (perspektifli 3B açılım)
        sh_pts = [(57, by + 31), (100, by + 39), (143, by + 31), (100, by + 36)]
        c.create_polygon(*self._flat(sh_pts), fill="#0B0E14", outline="", smooth=True)

        cover_l = [(56, by + 3), (99, by + 10), (99, by + 37), (54, by + 30)]
        cover_r = [(101, by + 10), (144, by + 3), (146, by + 30), (101, by + 37)]
        c.create_polygon(*self._flat(cover_l), fill="#5C2808", outline="#B45309", width=max(1.2, 1.8 * s))
        c.create_polygon(*self._flat(cover_r), fill="#5C2808", outline="#B45309", width=max(1.2, 1.8 * s))

        # Altın köşe işlemeleri
        c.create_line(*self._flat([(56, by + 6), (61, by + 4)]), fill=ORANGE_SOFT, width=max(1.0, 1.5 * s))
        c.create_line(*self._flat([(139, by + 4), (144, by + 6)]), fill=ORANGE_SOFT, width=max(1.0, 1.5 * s))

        # 3) Sayfa destesi kalınlığı (sol ve sağ dış blok katmanları)
        stack_l = [(58, by + 1), (62, by - 1), (61, by + 26), (57, by + 28)]
        stack_r = [(142, by + 1), (138, by - 1), (139, by + 26), (143, by + 28)]
        c.create_polygon(*self._flat(stack_l), fill="#D6CFC2", outline="#B8B0A0", width=max(0.7, 1.0 * s))
        c.create_polygon(*self._flat(stack_r), fill="#D6CFC2", outline="#B8B0A0", width=max(0.7, 1.0 * s))

        # 4) Kavisli krem rengi sol ve sağ açık sayfalar
        page_l = [
            (61, by - 1.5), (80, by - 3.2), (99, by + 7.5),
            (99, by + 33.5), (79, by + 24.5), (59, by + 26.0),
        ]
        page_r = [
            (101, by + 7.5), (120, by - 3.2), (139, by - 1.5),
            (141, by + 26.0), (121, by + 24.5), (101, by + 33.5),
        ]
        c.create_polygon(*self._flat(page_l), fill="#F6F1E3", outline="#D4CBB8", width=max(0.8, 1.1 * s))
        c.create_polygon(*self._flat(page_r), fill="#FCF9F0", outline="#D4CBB8", width=max(0.8, 1.1 * s))

        # Orta cilt oluğu (gutter gölgesi + dikişli sırt + sarkan kırmızı ayraç kurdele)
        c.create_line(*self._flat([(99, by + 7.5), (99, by + 34)]), fill="#CFC5B0", width=max(1.0, 1.5 * s))
        c.create_line(*self._flat([(101, by + 7.5), (101, by + 34)]), fill="#E2D9C5", width=max(1.0, 1.5 * s))
        self._rrect(97.8, by + 7.5, 102.2, by + 37.5, 1.5, fill="#3B1704", outline=ORANGE_DARK, width=max(0.8, 1.0 * s))
        rib_sway = math.sin(self.phase * 0.9) * 1.2
        ribbon_pts = [
            (99.2, by + 35), (101.2, by + 35),
            (101.8 + rib_sway, by + 44.5), (100.2 + rib_sway, by + 42.5), (98.6 + rib_sway, by + 44.5),
        ]
        c.create_polygon(*self._flat(ribbon_pts), fill="#DC2626", outline="#991B1B", width=max(0.6, 0.8 * s))

        # 5) Gerçekçi bölüm başlığı, paragraf satırları ve Vori'nin okuduğu aktif satır vurgusu
        active_half = -1
        active_row = -1
        if cyc < 0.80:
            rp = cyc / 0.80
            active_half = 0 if rp < 0.5 else 1
            active_row = int(((rp * 2.0) % 1.0) * 4.0)

        # Sol sayfa başlık + 4 metin satırı
        c.create_line(*self._flat([(66, by + 2.5), (84, by + 3.8)]), fill="#B45309", width=max(1.2, 1.7 * s), capstyle="round")
        left_widths = (27.0, 25.0, 28.0, 19.0)
        for row_i, lw in enumerate(left_widths):
            ry = by + 7.2 + row_i * 4.7
            is_act = (active_half == 0 and active_row == row_i)
            col = ORANGE if is_act else "#78716C"
            w_line = max(1.1, 1.6 * s) if is_act else max(0.8, 1.1 * s)
            c.create_line(*self._flat([(65.5, ry), (65.5 + lw, ry + 3.6 * (lw / 28.0))]), fill=col, width=w_line, capstyle="round")

        # Sağ sayfa mini diyagram kutusu + 4 metin satırı
        right_widths = (27.0, 28.0, 24.0, 21.0)
        for row_i, rw in enumerate(right_widths):
            ry = by + 5.8 + row_i * 5.0
            is_act = (active_half == 1 and active_row == row_i)
            col = ORANGE if is_act else "#78716C"
            w_line = max(1.1, 1.6 * s) if is_act else max(0.8, 1.1 * s)
            x_start = 105.5
            x_end = x_start + rw
            y_start = ry + 3.4
            y_end = ry + 3.4 - 3.4 * (rw / 28.0)
            c.create_line(*self._flat([(x_start, y_start), (x_end, y_end)]), fill=col, width=w_line, capstyle="round")

        # 6) 3B Kavisli Sayfa Çevirme Animasyonu (sağdan sola gerçekçi yaprak kalkışı ve gölgesi)
        if cyc >= 0.80:
            t_f = (cyc - 0.80) / 0.20  # 0.0 -> 1.0
            ang = t_f * math.pi
            cos_a = math.cos(ang)
            sin_a = math.sin(ang)
            edge_x = 100.0 + cos_a * 37.5
            lift_y = sin_a * 13.5
            mid_x = 100.0 + cos_a * 19.0

            # Sayfanın altındaki hareketli gölge
            sh_x = 100.0 + cos_a * 33.0
            sh_leaf = [(100, by + 8.0), (sh_x, by + 2.0), (sh_x, by + 27.5), (100, by + 33.0)]
            c.create_polygon(*self._flat(sh_leaf), fill="#DFD6C3", outline="")

            # Kavisli dönen yaprak
            leaf_pts = [
                (100.0, by + 7.5),
                (mid_x, by - 2.0 - lift_y * 1.05),
                (edge_x, by - 0.5 - lift_y * 0.72),
                (edge_x, by + 25.0 - lift_y * 0.55),
                (mid_x, by + 26.0 - lift_y * 0.82),
                (100.0, by + 33.5),
            ]
            leaf_fill = "#FFFDF8" if cos_a >= 0 else "#F2EBD9"
            c.create_polygon(*self._flat(leaf_pts), fill=leaf_fill, outline="#C8BFA8", width=max(0.8, 1.15 * s), smooth=True)
            # Çevrilen sayfa üzerindeki hafif yazı izleri
            for k in range(3):
                ly1 = by + 11.0 + k * 5.2
                ly2 = (by + 4.0 - lift_y * 0.65) + k * 5.2
                lx_end = 100.0 + cos_a * 29.0
                if abs(lx_end - 100.0) > 5.0:
                    c.create_line(*self._flat([(100.0 + cos_a * 5.0, ly1), (lx_end, ly2)]), fill="#B6AEA0", width=max(0.7, 0.95 * s))

        # 7) Kitabı iki yandan kavrayan robotik parmak uçları (kitabın üst kenarına oturan başparmaklar)
        self._rrect(54.5, by + 10.0, 61.5, by + 18.0, 3.2, fill=WHITE, outline=BODY, width=max(0.9, 1.2 * s))
        r_thumb_x = 138.5 if cyc < 0.80 else (138.5 - math.sin(((cyc - 0.80) / 0.20) * math.pi) * 18.0)
        r_thumb_y = (by + 10.0) if cyc < 0.80 else (by + 10.0 - math.sin(((cyc - 0.80) / 0.20) * math.pi) * 9.0)
        self._rrect(r_thumb_x, r_thumb_y, r_thumb_x + 7.0, r_thumb_y + 8.0, 3.2, fill=ORANGE_SOFT, outline=BODY, width=max(0.9, 1.2 * s))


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
