import colorsys
import json
import math
import os
import random
import sys
import threading
import time
import tkinter as tk
from collections import deque
from ctypes import cast, POINTER
from tkinter import filedialog

import hid
import customtkinter as ctk
from PIL import Image, ImageDraw, ImageFilter, ImageTk
from comtypes import CLSCTX_ALL, CoInitialize, CoUninitialize
from pycaw.pycaw import AudioUtilities, IAudioMeterInformation
from pynput import keyboard as pynput_kb

try:
    import pystray
    HAS_TRAY = True
except ImportError:
    HAS_TRAY = False

BASE_DIR = os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else os.path.dirname(os.path.abspath(__file__))
SAVE_FILE = os.path.join(BASE_DIR, "animasyonlar_v4.json")
THEME_FILE = os.path.join(BASE_DIR, "tema_ayarlari.json")
PROFILE_FILE = os.path.join(BASE_DIR, "profiller_v5.json")

VID = 0x1A2C
PID = 0x6B5A
PKT_ON  = [7, 1, 4, 4, 255, 0, 0, 0]
PKT_OFF = [7, 0, 0, 0, 0, 0, 0, 0]
SILENCE_FLOOR = 0.0002

FONT_MAIN = "Trebuchet MS"
FONT_SIDEBAR = "Georgia"
SIDEBAR_PURPLE = "#b366ff"
SIDEBAR_OUTLINE = "#000000"

MORSE_MAP = {
    'A': '.-', 'B': '-...', 'C': '-.-.', 'D': '-..', 'E': '.', 'F': '..-.',
    'G': '--.', 'H': '....', 'I': '..', 'J': '.---', 'K': '-.-', 'L': '.-..',
    'M': '--', 'N': '-.', 'O': '---', 'P': '.--.', 'Q': '--.-', 'R': '.-.',
    'S': '...', 'T': '-', 'U': '..-', 'V': '...-', 'W': '.--', 'X': '-..-',
    'Y': '-.--', 'Z': '--..', '0': '-----', '1': '.----', '2': '..---',
    '3': '...--', '4': '....-', '5': '.....', '6': '-....', '7': '--...',
    '8': '---..', '9': '----.', ' ': ' '
}

DEFAULT_THEME = {
    "sidebar_color": "#111217",
    "accent_color":  "#3a86ff",
    "panel_color":   "#161820",
    "text_color":    "#f5f7fa",
    "outline_color": "#000000",
    "bg_image":      "",
    "window_alpha":  1.0,
    "card_opacity":  0.55,
    "rgb_ui":        False,
    "tray_on_close": True,
    "idle_enabled":  False,
    "idle_minutes":  5,
    "target_app":    "spotify.exe",
    "use_target_app": False
}

DYNAMIC_MODES = [
    "Sinematik Nefes (Ultra Akıcı Soft-PWM)",
    "Kuzey Işıkları (Aurora Dalgalanma)",
    "Neon Pulse & Fade (Seksi Kulüp)",
    "Ateş Böceği / Mum Işığı (Organik Akış)",
    "Sniper Nefesi (Odaklanma)",
    "Yağmur Damlası (Yumuşak Parıltı)",
    "Süpernova (Yavaş Parlama + Patlama)",
    "Matrix Yağmuru (Dijital Damlama)",
    "Kalp Atışı (Derin Çift Vuruş)",
    "F1 Start Işıkları (5 Kırmızı -> Sön)",
    "C4 Bomba Sayacı (Hızlanan)",
    "Şimşek Fırtınası (Doğal Çakma)",
    "Turbo Devir (Akıcı Hızlanma)",
    "Cyberpunk Glitch (Kısa Devre)",
    "Polis Çakar (Agresif)",
    "Minigun (Ağır Tarama + Soğuma)",
    "Geiger Sayacı (Radyasyon)",
    "SOS (Mors Sinyali)",
]

MUSIC_SUBMODES = [
    "Net Bass (Anlık Vuruş)",
    "Vokal (Orta Frekans Zarfı)",
    "Net Tiz (Hızlı Kıvrım)",
    "Ritim + Parlaklık (Sese Göre)",
    "Saf Ritim (Sesten Bağımsız)",
    "Canlı Dalga (Müzik Nefesi)",
    "Manuel Eşik (Klasik)",
]

ROWS_60 = [
    ["ESC", "1", "2", "3", "4", "5", "6", "7", "8", "9", "0", "-", "=", "BKSP"],
    ["TAB", "Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P", "[", "]", "\\"],
    ["CAPS", "A", "S", "D", "F", "G", "H", "J", "K", "L", ";", "'", "ENTER"],
    ["SHIFT", "Z", "X", "C", "V", "B", "N", "M", ",", ".", "/", "RSHIFT"],
    ["CTRL", "WIN", "ALT", "SPACE", "RALT", "FN", "MENU", "RCTRL"]
]

def hex_to_rgb(hex_col: str):
    h = hex_col.lstrip("#")
    if len(h) != 6:
        return (22, 24, 32)
    try:
        return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
    except ValueError:
        return (22, 24, 32)

def rgb_to_hex(r, g, b):
    return f"#{int(r):02x}{int(g):02x}{int(b):02x}"

def lighten_hex(hex_col: str, factor: float = 0.25):
    r, g, b = hex_to_rgb(hex_col)
    r = min(255, int(r + (255 - r) * factor))
    g = min(255, int(g + (255 - g) * factor))
    b = min(255, int(b + (255 - b) * factor))
    return rgb_to_hex(r, g, b)

class ModernColorPicker(ctk.CTkToplevel):
    SWATCHES = [
        "#ffffff", "#000000", "#111217", "#ff2a6d", "#ff6b35", "#f9c74f", "#2ecc71", "#00f5d4",
        "#1f6aa5", "#3a86ff", "#8338ec", "#b366ff", "#e74c3c", "#f39c12", "#e84393", "#95a5a6"
    ]
    _cached_wheel_img = None

    def __init__(self, parent, initial_hex="#3a86ff", title="Renk Seçici"):
        super().__init__(parent)
        self.title(title)
        self.geometry("390x540")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.configure(fg_color="#14161d")
        self.result = None

        r, g, b = hex_to_rgb(initial_hex)
        self.h, self.s, self.v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
        self.wheel_size = 190
        self.radius = self.wheel_size / 2.0

        ctk.CTkLabel(self, text=title, font=(FONT_MAIN, 16, "bold"), text_color="#ffffff").pack(pady=(14, 6))

        self.wheel_cv = tk.Canvas(self, width=self.wheel_size, height=self.wheel_size,
                                  bg="#14161d", highlightthickness=0, bd=0, cursor="crosshair")
        self.wheel_cv.pack(pady=(2, 8))

        if ModernColorPicker._cached_wheel_img is None:
            ModernColorPicker._cached_wheel_img = self._build_wheel_pil(self.wheel_size)
        self.tk_wheel = ImageTk.PhotoImage(ModernColorPicker._cached_wheel_img)
        self.wheel_cv.create_image(0, 0, anchor="nw", image=self.tk_wheel)
        self.cursor_id = self.wheel_cv.create_oval(0, 0, 12, 12, outline="#ffffff", width=2)
        self.wheel_cv.bind("<Button-1>", self.on_wheel_pick)
        self.wheel_cv.bind("<B1-Motion>", self.on_wheel_pick)

        br_row = ctk.CTkFrame(self, fg_color="transparent")
        br_row.pack(fill="x", padx=26, pady=(2, 8))
        ctk.CTkLabel(br_row, text="Parlaklık:", font=(FONT_MAIN, 12, "bold")).pack(side="left")
        self.v_slider = ctk.CTkSlider(br_row, from_=0.0, to=1.0, number_of_steps=100, command=self.on_v_change)
        self.v_slider.set(self.v)
        self.v_slider.pack(side="right", fill="x", expand=True, padx=(10, 0))

        prev_row = ctk.CTkFrame(self, fg_color="transparent")
        prev_row.pack(fill="x", padx=26, pady=(4, 10))
        self.preview = ctk.CTkFrame(prev_row, height=40, corner_radius=10, fg_color=initial_hex, border_width=2, border_color="#3a3f4b")
        self.preview.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.hex_entry = ctk.CTkEntry(prev_row, width=108, height=40, font=(FONT_MAIN, 13, "bold"), justify="center")
        self.hex_entry.insert(0, initial_hex.upper())
        self.hex_entry.pack(side="right")
        self.hex_entry.bind("<Return>", self.on_hex_enter)

        sw_frame = ctk.CTkFrame(self, fg_color="transparent")
        sw_frame.pack(padx=20, pady=4)
        for i, hx in enumerate(self.SWATCHES):
            ctk.CTkButton(
                sw_frame, text="", width=34, height=26, corner_radius=8,
                fg_color=hx, hover_color=hx, border_width=1, border_color="#3a3f4b",
                command=lambda c=hx: self.set_hex(c)
            ).grid(row=i // 8, column=i % 8, padx=4, pady=3)

        btns = ctk.CTkFrame(self, fg_color="transparent")
        btns.pack(fill="x", padx=26, pady=(14, 14))
        ctk.CTkButton(btns, text="İptal", height=38, corner_radius=10, fg_color="#2a2d36", hover_color="#383c47",
                      font=(FONT_MAIN, 13, "bold"), command=self.destroy).pack(side="left", expand=True, fill="x", padx=(0, 6))
        ctk.CTkButton(btns, text="Rengi Uygula", height=38, corner_radius=10, fg_color="#2ecc71", hover_color="#27ae60",
                      font=(FONT_MAIN, 13, "bold"), command=self.confirm).pack(side="right", expand=True, fill="x", padx=(6, 0))

        self.sync_ui()

    @staticmethod
    def _build_wheel_pil(size: int):
        rad = size / 2.0
        img = Image.new("RGB", (size, size), (20, 22, 29))
        pixels = []
        for y in range(size):
            dy = y - rad
            for x in range(size):
                dx = x - rad
                dist = math.hypot(dx, dy)
                if dist <= rad - 1:
                    hue = (math.atan2(dy, dx) / (2.0 * math.pi)) % 1.0
                    sat = dist / (rad - 1)
                    r, g, b = colorsys.hsv_to_rgb(hue, sat, 1.0)
                    pixels.append((int(r * 255), int(g * 255), int(b * 255)))
                else:
                    pixels.append((20, 22, 29))
        img.putdata(pixels)
        return img

    def on_wheel_pick(self, event):
        dx = event.x - self.radius
        dy = event.y - self.radius
        dist = min(self.radius - 1, math.hypot(dx, dy))
        self.h = (math.atan2(dy, dx) / (2.0 * math.pi)) % 1.0
        self.s = dist / (self.radius - 1)
        if self.v < 0.05:
            self.v = 1.0
            self.v_slider.set(1.0)
        self.sync_ui()

    def on_v_change(self, val):
        self.v = float(val)
        self.sync_ui()

    def set_hex(self, hx):
        r, g, b = hex_to_rgb(hx)
        self.h, self.s, self.v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
        self.v_slider.set(self.v)
        self.sync_ui()

    def on_hex_enter(self, _=None):
        hx = self.hex_entry.get().strip()
        if not hx.startswith("#"): hx = "#" + hx
        if len(hx) == 7:
            self.set_hex(hx)

    def current_hex(self):
        r, g, b = colorsys.hsv_to_rgb(self.h, self.s, self.v)
        return rgb_to_hex(r * 255, g * 255, b * 255)

    def sync_ui(self):
        hx = self.current_hex()
        self.preview.configure(fg_color=hx)
        self.hex_entry.delete(0, "end")
        self.hex_entry.insert(0, hx.upper())
        angle = self.h * 2.0 * math.pi
        dist = self.s * (self.radius - 1)
        cx = self.radius + math.cos(angle) * dist
        cy = self.radius + math.sin(angle) * dist
        self.wheel_cv.coords(self.cursor_id, cx - 6, cy - 6, cx + 6, cy + 6)
        self.wheel_cv.itemconfigure(self.cursor_id, outline="#000000" if self.v > 0.7 and self.s < 0.3 else "#ffffff")

    def confirm(self):
        self.result = self.current_hex()
        self.destroy()

class OutlinedCanvasText:
    OFFSETS = [(-2,0), (2,0), (0,-2), (0,2), (-1,-1), (1,-1), (-1,1), (1,1)]

    def __init__(self, canvas: tk.Canvas, rx: float, ry: float, text: str, size=13, bold=True, italic=False,
                 anchor="center", fill="#ffffff", outline="#000000", font_name=FONT_MAIN, tag=None):
        self.canvas = canvas
        self.rx = rx
        self.ry = ry
        self.text = text
        style = "bold italic" if (bold and italic) else ("bold" if bold else ("italic" if italic else "normal"))
        self.font = (font_name, size, style)
        self.anchor = anchor
        self.fill = fill
        self.outline = outline
        self.tag = tag
        self.outline_ids = []
        self.main_id = None
        self._create()

    def _create(self):
        kw = {"tags": (self.tag,)} if self.tag else {}
        for _ in self.OFFSETS:
            tid = self.canvas.create_text(0, 0, text=self.text, font=self.font, fill=self.outline,
                                          anchor=self.anchor, justify="center", **kw)
            self.outline_ids.append(tid)
        self.main_id = self.canvas.create_text(0, 0, text=self.text, font=self.font, fill=self.fill,
                                               anchor=self.anchor, justify="center", **kw)

    def reposition(self, w: int, h: int):
        x, y = int(self.rx * w), int(self.ry * h)
        for tid, (dx, dy) in zip(self.outline_ids, self.OFFSETS):
            self.canvas.coords(tid, x + dx, y + dy)
            self.canvas.tag_raise(tid)
        self.canvas.coords(self.main_id, x, y)
        self.canvas.tag_raise(self.main_id)

    def set_text(self, text: str):
        if text == self.text:
            return
        self.text = text
        for tid in self.outline_ids:
            self.canvas.itemconfigure(tid, text=text)
        self.canvas.itemconfigure(self.main_id, text=text)

    def set_colors(self, fill: str = None, outline: str = None):
        if fill and fill != self.fill:
            self.fill = fill
            self.canvas.itemconfigure(self.main_id, fill=fill)
        if outline and outline != self.outline:
            self.outline = outline
            for tid in self.outline_ids:
                self.canvas.itemconfigure(tid, fill=outline)

class KeyboardController:
    def __init__(self):
        self.dev = None
        self.state = None
        self.visual_level = 1.0
        self.last_connect_try = 0.0
        self.lock = threading.Lock()
        self.connect()

    def connect(self):
        now = time.monotonic()
        if now - self.last_connect_try < 1.5:
            return False
        self.last_connect_try = now
        try:
            paths = [d['path'] for d in hid.enumerate(VID, PID) if d['usage_page'] == 0xFF01]
            if paths:
                self.dev = hid.device()
                self.dev.open_path(paths[0])
                return True
        except Exception:
            self.dev = None
        return False

    def set_led(self, on: bool):
        self.visual_level = 1.0 if on else 0.0
        with self.lock:
            if self.state == on:
                return
            if not self.dev and not self.connect():
                return
            try:
                self.dev.send_feature_report(PKT_ON if on else PKT_OFF)
                self.state = on
            except Exception:
                self.dev = None
                self.state = None

    def pwm_cycle(self, duty: float, period: float = 0.016):
        duty = max(0.0, min(1.0, duty))
        self.visual_level = duty
        if duty >= 0.97:
            self.set_led(True)
            time.sleep(period)
        elif duty <= 0.03:
            self.set_led(False)
            time.sleep(period)
        else:
            on_t = period * duty
            off_t = period * (1.0 - duty)
            if on_t >= 0.002:
                self.set_led(True)
                time.sleep(on_t)
            if off_t >= 0.002:
                self.set_led(False)
                time.sleep(off_t)
        self.visual_level = duty

    def close(self):
        if self.dev:
            try:
                self.dev.send_feature_report(PKT_ON)
                self.dev.close()
            except Exception:
                pass

class AudioReader:
    def __init__(self):
        self.master_meter = None
        self.status = "Ses başlatılıyor..."
        self._app_meter_cache = {}
        self._last_cache_refresh = 0.0
        self.init_master()

    def init_master(self):
        try:
            dev = AudioUtilities.GetSpeakers()
            raw_dev = getattr(dev, "_dev", dev)
            interface = raw_dev.Activate(IAudioMeterInformation._iid_, CLSCTX_ALL, None)
            self.master_meter = cast(interface, POINTER(IAudioMeterInformation))
            self.status = "Ana Hoparlör Bağlı (Anlık)"
        except Exception:
            self.master_meter = None
            self.status = "Oturum Dinleme Modu"

    def _get_app_meter(self, target_lower: str):
        now = time.monotonic()
        if target_lower in self._app_meter_cache and (now - self._last_cache_refresh) < 2.0:
            return self._app_meter_cache[target_lower]
        self._last_cache_refresh = now
        found = None
        try:
            for s in AudioUtilities.GetAllSessions():
                if s.Process and s.Process.name():
                    pname = s.Process.name().lower()
                    if target_lower in pname:
                        found = s._ctl.QueryInterface(IAudioMeterInformation)
                        break
        except Exception:
            found = None
        self._app_meter_cache[target_lower] = found
        return found

    def get_peak(self, target_app: str = "", use_target_app: bool = False) -> float:
        if use_target_app and target_app.strip():
            t = target_app.strip().lower()
            meter = self._get_app_meter(t)
            if meter:
                try:
                    return min(1.0, max(0.0, float(meter.GetPeakValue())))
                except Exception:
                    self._app_meter_cache.pop(t, None)
            return 0.0

        peak = 0.0
        if self.master_meter:
            try:
                peak = float(self.master_meter.GetPeakValue())
            except Exception:
                self.master_meter = None
        return min(1.0, max(0.0, peak))

class RampageStudioUltra(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")

        self.title("Rampage LED Studio — Smooth Edition by Orvayn")
        self.geometry("1160x730")
        self.minsize(1020, 670)
        self.attributes("-alpha", 0.0)

        self.kb = KeyboardController()
        self.theme = self.load_json(THEME_FILE, DEFAULT_THEME)
        self.custom_patterns = self.load_json(SAVE_FILE, {})
        self.profiles = self.load_json(PROFILE_FILE, {})

        self.mode = "Sabit Açık"
        self.selected_effect = DYNAMIC_MODES[0]
        self.music_submode = MUSIC_SUBMODES[0]
        self.running = True
        self.rgb_hue = 0.0
        self.sidebar_open = True
        self.sidebar_animating = False
        self.current_page = "kontrol"

        self.morse_queue = deque()
        self.last_activity = time.time()
        self.total_keypresses = 0
        self.pressed_mods = set()
        self.tray_icon = None

        self.selected_keys = {"W", "A", "S", "D", "SPACE"}
        self.key_flash_until = 0.0
        self.editor_steps = [0] * 32

        self.accent_widgets = []
        self.panel_borders = []
        self.glass_cards = []
        self.card_top_bars = []
        self.outlined_texts = []
        self.sidebar_texts = []
        self.solid_labels = []
        self.color_swatches = {}
        self.photo_refs = []

        self.eq_bars = []
        self.eq_caps = []
        self.eq_levels = [0.05] * 16
        self.eq_peaks = [0.08] * 16
        self.eq_color = self.theme["accent_color"]

        self._bg_path_loaded = None
        self._orig_bg_pil = None
        self._resized_bg_pil = None
        self._blurred_bg_pil = None
        self._bg_size_cache = {}
        self._card_img_cache = {}
        self._resize_job = None
        self._save_job = None
        self._toast_job = None
        self._page_anim_job = None

        # SOL KENAR ÇUBUĞU
        self.sidebar = ctk.CTkFrame(self, width=236, corner_radius=0, fg_color=self.theme["sidebar_color"])
        self.sidebar.place(x=0, y=0, relheight=1)
        self.sidebar.lift()

        self.sidebar_cv = tk.Canvas(self.sidebar, bg=self.theme["sidebar_color"], highlightthickness=0, bd=0)
        self.sidebar_cv.pack(fill="both", expand=True)
        self.sidebar_cv.bind("<Configure>", lambda e: self.layout_sidebar())

        self.close_sb_btn = ctk.CTkButton(
            self.sidebar, text="◀", width=30, height=28, corner_radius=8,
            fg_color="#1d1f28", hover_color="#2d3140", text_color=SIDEBAR_PURPLE,
            font=(FONT_SIDEBAR, 12, "bold"), command=self.toggle_sidebar
        )
        self.close_sb_btn.place(relx=0.93, rely=0.02, anchor="ne")

        self.sb_title = OutlinedCanvasText(
            self.sidebar_cv, 0.5, 0.11, "RAMPAGE\nLED STUDIO",
            size=18, bold=True, fill=SIDEBAR_PURPLE, outline=SIDEBAR_OUTLINE, font_name=FONT_SIDEBAR
        )
        self.sidebar_texts.append(self.sb_title)

        self.led_halo = self.sidebar_cv.create_oval(0, 0, 0, 0, fill="", outline="#2ecc71", width=1)
        self.led_dot  = self.sidebar_cv.create_oval(0, 0, 0, 0, fill="#2ecc71", outline="")
        st_txt = "Bağlı  |  0xFF01" if self.kb.dev else "Klavye Bulunamadı"
        st_col = "#2ecc71" if self.kb.dev else "#e74c3c"
        self.sb_status = OutlinedCanvasText(
            self.sidebar_cv, 0.55, 0.20, st_txt,
            size=10, bold=True, fill=st_col, outline=SIDEBAR_OUTLINE, font_name=FONT_SIDEBAR
        )
        self.sb_div = self.sidebar_cv.create_line(22, 0, 214, 0, fill="#282b36", width=1)

        self.nav_items = {}
        for key, label, ry in [
            ("kontrol", "Kontrol & Müzik", 0.30),
            ("tuslar",  "Tuş Seçici (%60)", 0.38),
            ("tasarla", "Animasyon Tasarla", 0.46),
            ("tema",    "Tema & Arka Plan", 0.54),
            ("pro",     "Pro Araçlar",      0.62),
        ]:
            tag = f"nav_{key}"
            rect_id = self.sidebar_cv.create_rectangle(0, 0, 0, 0, fill="", outline="", tags=(tag,))
            bar_id  = self.sidebar_cv.create_rectangle(0, 0, 0, 0, fill="", outline="", tags=(tag,))
            ot = OutlinedCanvasText(
                self.sidebar_cv, 0.14, ry, label, size=12, bold=True, anchor="w",
                fill=SIDEBAR_PURPLE, outline=SIDEBAR_OUTLINE, font_name=FONT_SIDEBAR, tag=tag
            )
            self.sidebar_texts.append(ot)
            self.nav_items[key] = (rect_id, bar_id, ot, ry)
            self.sidebar_cv.tag_bind(tag, "<Button-1>", lambda e, p=key: self.show_page(p))
            self.sidebar_cv.tag_bind(tag, "<Enter>", lambda e, p=key: self._on_nav_hover(p, True))
            self.sidebar_cv.tag_bind(tag, "<Leave>", lambda e, p=key: self._on_nav_hover(p, False))

        self.sb_sign = OutlinedCanvasText(
            self.sidebar_cv, 0.5, 0.94, "-By Orvayn",
            size=13, bold=True, italic=True, fill=SIDEBAR_PURPLE, outline=SIDEBAR_OUTLINE, font_name=FONT_SIDEBAR
        )
        self.sidebar_texts.append(self.sb_sign)

        # SAĞ ANA ALAN
        sb_w = self._sb_px()
        self.content_area = tk.Canvas(self, bg="#0d0e13", highlightthickness=0, bd=0)
        self.content_area.place(x=sb_w, y=0, relwidth=1, width=-sb_w, relheight=1)
        self.main_bg_id = self.content_area.create_image(0, 0, anchor="nw")
        self.content_area.bind("<Configure>", self._on_content_resize)

        self.open_sb_btn = ctk.CTkButton(
            self.content_area, text="☰", width=36, height=34, corner_radius=9,
            fg_color="#181a22", hover_color="#2a2d3a", text_color=SIDEBAR_PURPLE,
            border_width=1, border_color=SIDEBAR_PURPLE,
            font=(FONT_SIDEBAR, 15, "bold"), command=self.toggle_sidebar
        )

        self.toast_frame = ctk.CTkFrame(self.content_area, corner_radius=12, fg_color="#181b24",
                                        border_width=2, border_color=self.theme["accent_color"])
        self.toast_lbl = ctk.CTkLabel(self.toast_frame, text="", font=(FONT_MAIN, 12, "bold"), text_color="#ffffff")
        self.toast_lbl.pack(padx=16, pady=8)

        self.splash_overlay = ctk.CTkFrame(self, fg_color="#0b0c10", corner_radius=0)
        self.splash_box = ctk.CTkFrame(self.splash_overlay, width=420, height=230, corner_radius=20,
                                       fg_color="#141620", border_width=2, border_color=SIDEBAR_PURPLE)
        self.splash_box.place(relx=0.5, rely=0.5, anchor="center")
        self.splash_box.pack_propagate(False)

        ctk.CTkLabel(self.splash_box, text="RAMPAGE LED STUDIO",
                   font=(FONT_SIDEBAR, 22, "bold"), text_color=SIDEBAR_PURPLE).pack(pady=(32, 4))
        ctk.CTkLabel(self.splash_box, text="-By Orvayn",
                   font=(FONT_SIDEBAR, 13, "bold", "italic"), text_color="#d8b4fe").pack(pady=(0, 18))
        self.splash_status = ctk.CTkLabel(self.splash_box, text="Dinamik ışık motoru optimize ediliyor...",
                                        font=(FONT_MAIN, 12), text_color="#9aa3b8")
        self.splash_status.pack(pady=(0, 10))
        self.splash_bar = ctk.CTkProgressBar(self.splash_box, width=300, height=10, corner_radius=6,
                                             progress_color=SIDEBAR_PURPLE, fg_color="#222634")
        self.splash_bar.set(0.0)
        self.splash_bar.pack()

        self.page_items = {"kontrol": [], "tuslar": [], "tasarla": [], "tema": [], "pro": []}
        self.build_kontrol_page()
        self.build_tuslar_page()
        self.build_tasarla_page()
        self.build_tema_page()
        self.build_pro_page()

        self.apply_theme()
        self.show_page("kontrol", animate=False)

        self.listener = pynput_kb.Listener(on_press=self.on_key_press, on_release=self.on_key_release)
        self.listener.start()

        self.worker = threading.Thread(target=self.loop, daemon=True)
        self.worker.start()

        self._start_boot_animation()
        self.after(200, self.rgb_tick)
        self.after(90, self.led_preview_tick)
        self.after(1000, self.stats_tick)
        self.protocol("WM_DELETE_WINDOW", self.on_window_close)

    def _start_boot_animation(self):
        self.splash_overlay.place(x=0, y=0, relwidth=1, relheight=1)
        self.splash_overlay.lift()
        self._step_boot(0, 18)

    def _step_boot(self, step, total):
        if not self.running:
            return
        t = step / float(total)
        ease = 1.0 - (1.0 - t) ** 2
        target_alpha = self.theme.get("window_alpha", 1.0)
        self.attributes("-alpha", min(target_alpha, ease * target_alpha))
        self.splash_bar.set(ease)
        self.splash_box.place(relx=0.5, rely=0.54 - 0.04 * ease, anchor="center")

        if step == 6:
            self.splash_status.configure(text="Akıcı sinüs eğrileri ve yumuşak sönümlemeler yüklendi...")
        elif step == 12:
            self.splash_status.configure(text="Arayüz hazır!")

        if step < total:
            self.after(22, lambda: self._step_boot(step + 1, total))
        else:
            self._dismiss_splash(0, 6)

    def _dismiss_splash(self, step, total):
        if not self.running:
            return
        t = step / float(total)
        self.splash_box.place(relx=0.5, rely=0.50 - 0.08 * t, anchor="center")
        if step < total:
            self.after(15, lambda: self._dismiss_splash(step + 1, total))
        else:
            self.splash_overlay.place_forget()
            self.attributes("-alpha", self.theme.get("window_alpha", 1.0))

    def show_toast(self, text: str, color: str = None):
        col = color or (self.eq_color if self.theme.get("rgb_ui", False) else self.theme["accent_color"])
        self.toast_frame.configure(border_color=col)
        self.toast_lbl.configure(text=text)
        if self._toast_job:
            self.after_cancel(self._toast_job)
        self._animate_toast(-48, 14, 0, 7, hide_after=True)

    def _animate_toast(self, start_y, end_y, step, total, hide_after=False):
        t = step / float(total)
        ease = 1.0 - (1.0 - t) ** 3
        y = int(start_y + (end_y - start_y) * ease)
        self.toast_frame.place(relx=0.98, y=y, anchor="ne")
        self.toast_frame.lift()
        if step < total:
            self.after(15, lambda: self._animate_toast(start_y, end_y, step + 1, total, hide_after))
        elif hide_after:
            self._toast_job = self.after(1900, lambda: self._animate_toast(14, -54, 0, 7, hide_after=False))
        else:
            self.toast_frame.place_forget()

    def _on_nav_hover(self, key, entering):
        self.sidebar_cv.configure(cursor="hand2" if entering else "")
        if key == self.current_page:
            return
        rect_id, _, _, _ = self.nav_items[key]
        if entering:
            self.sidebar_cv.itemconfigure(rect_id, fill="#191b24", outline="#262a38", width=1)
        else:
            self.sidebar_cv.itemconfigure(rect_id, fill="", outline="", width=0)

    def _on_card_hover(self, outer, entering):
        base = self.eq_color if self.theme.get("rgb_ui", False) else self.theme["accent_color"]
        outer.configure(border_color=lighten_hex(base, 0.35) if entering else base)

    def toggle_sidebar(self):
        if self.sidebar_animating:
            return
        if self._resize_job:
            self.after_cancel(self._resize_job)
            self._resize_job = None

        self.sidebar_animating = True
        sb_w = self._sb_px()
        full_w = max(800, self.winfo_width())

        if self.sidebar_open:
            self.content_area.place(x=0, y=0, relwidth=1, width=0, relheight=1)
            self.update_glass_cards(force_w=full_w)
            self.sidebar.lift()
            self._slide_sidebar(0, -sb_w, 0, 9, closing=True)
        else:
            self.open_sb_btn.place_forget()
            self.sidebar.place(x=-sb_w, y=0, relheight=1)
            self.sidebar.lift()
            self._slide_sidebar(-sb_w, 0, 0, 9, closing=False)

    def _slide_sidebar(self, start_x, end_x, step, total, closing):
        t = step / float(total)
        ease = 1.0 - (1.0 - t) ** 3
        cur_x = int(start_x + (end_x - start_x) * ease)
        self.sidebar.place(x=cur_x, y=0, relheight=1)
        if step < total:
            self.after(14, lambda: self._slide_sidebar(start_x, end_x, step + 1, total, closing))
        else:
            full_w = max(800, self.winfo_width())
            sb_w = self._sb_px()
            if closing:
                self.sidebar.place_forget()
                self.open_sb_btn.place(x=12, y=12)
                self.open_sb_btn.lift()
                self.sidebar_open = False
            else:
                self.sidebar.place(x=0, y=0, relheight=1)
                self.sidebar.lift()
                self.content_area.place(x=sb_w, y=0, relwidth=1, width=-sb_w, relheight=1)
                self.update_glass_cards(force_w=full_w - sb_w)
                self.sidebar_open = True
            self.sidebar_animating = False

    def led_preview_tick(self):
        if not self.running:
            return
        if self.sidebar_open and not self.sidebar_animating:
            lvl = self.kb.visual_level
            w = max(200, self.sidebar_cv.winfo_width())
            h = max(500, self.sidebar_cv.winfo_height())
            cx, cy = int(w * 0.17), int(h * 0.20)
            r_dot = 4
            r_halo = 5 + int(lvl * 4)
            col = self.eq_color if self.kb.dev else "#e74c3c"
            dot_col = col if lvl > 0.08 else "#2a2d36"
            self.sidebar_cv.coords(self.led_dot, cx - r_dot, cy - r_dot, cx + r_dot, cy + r_dot)
            self.sidebar_cv.itemconfigure(self.led_dot, fill=dot_col)
            if lvl > 0.15:
                self.sidebar_cv.coords(self.led_halo, cx - r_halo, cy - r_halo, cx + r_halo, cy + r_halo)
                self.sidebar_cv.itemconfigure(self.led_halo, outline=col)
            else:
                self.sidebar_cv.coords(self.led_halo, 0, 0, 0, 0)
        self.after(90, self.led_preview_tick)

    def _sb_px(self):
        self.update_idletasks()
        return max(236, self.sidebar.winfo_reqwidth())

    def _on_content_resize(self, _event=None):
        if self.sidebar_animating:
            return
        if self._resize_job:
            self.after_cancel(self._resize_job)
        self._resize_job = self.after(120, self.update_glass_cards)

    def _schedule_theme_save(self):
        if self._save_job:
            self.after_cancel(self._save_job)
        self._save_job = self.after(450, lambda: self.save_json(THEME_FILE, self.theme))

    def layout_sidebar(self):
        w = max(200, self.sidebar_cv.winfo_width())
        h = max(500, self.sidebar_cv.winfo_height())
        self.sb_title.reposition(w, h)
        self.sb_status.reposition(w, h)
        self.sb_sign.reposition(w, h)
        self.sidebar_cv.coords(self.sb_div, 20, int(0.24 * h), w - 20, int(0.24 * h))
        for key, (rect_id, bar_id, ot, ry) in self.nav_items.items():
            cy = int(ry * h)
            self.sidebar_cv.coords(rect_id, 14, cy - 20, w - 14, cy + 20)
            self.sidebar_cv.coords(bar_id, 14, cy - 14, 18, cy + 14)
            ot.reposition(w, h)

    def make_glass_card(self, place_kw):
        outer = ctk.CTkFrame(self.content_area, fg_color=self.theme["panel_color"], corner_radius=16,
                             border_width=2, border_color=self.theme["accent_color"])
        cv = tk.Canvas(outer, bg=self.theme["panel_color"], highlightthickness=0, bd=0)
        cv.place(relx=0, rely=0, relwidth=1, relheight=1, x=2, y=2, width=-4, height=-4)
        bg_id = cv.create_image(0, 0, anchor="nw")
        top_bar = cv.create_rectangle(0, 0, 0, 3, fill=self.theme["accent_color"], outline="")
        texts = []
        cv.bind("<Enter>", lambda e, o=outer: self._on_card_hover(o, True))
        cv.bind("<Leave>", lambda e, o=outer: self._on_card_hover(o, False))
        self.panel_borders.append((outer, cv))
        self.card_top_bars.append((cv, top_bar))
        self.glass_cards.append((outer, cv, bg_id, top_bar, place_kw, texts))
        return outer, cv, texts

    def add_text(self, cv, texts, rx, ry, text, size=13, bold=True, anchor="center", custom_fill=None):
        ot = OutlinedCanvasText(
            cv, rx, ry, text, size=size, bold=bold, anchor=anchor,
            fill=custom_fill or self.theme["text_color"],
            outline=self.theme["outline_color"],
            font_name=FONT_MAIN
        )
        texts.append(ot)
        if custom_fill is None:
            self.outlined_texts.append(ot)
        return ot

    def load_json(self, path, default):
        data = dict(default)
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data.update(json.load(f))
            except Exception:
                pass
        return data

    def save_json(self, path, data):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def all_effects(self):
        return DYNAMIC_MODES + list(self.custom_patterns.keys())

    def show_page(self, name, animate=True):
        if self._page_anim_job:
            self.after_cancel(self._page_anim_job)
            self._page_anim_job = None

        ac = self.eq_color if self.theme.get("rgb_ui", False) else self.theme["accent_color"]
        for k, items in self.page_items.items():
            rect_id, bar_id, _, _ = self.nav_items[k]
            if k == name:
                self.sidebar_cv.itemconfigure(rect_id, fill="#1d202b", outline="#2d3242", width=1)
                self.sidebar_cv.itemconfigure(bar_id, fill=ac, outline="")
            else:
                for widget, _ in items:
                    widget.place_forget()
                self.sidebar_cv.itemconfigure(rect_id, fill="", outline="", width=0)
                self.sidebar_cv.itemconfigure(bar_id, fill="", outline="")

        self.current_page = name
        items = self.page_items[name]
        if animate:
            self._animate_page_in(items, 0, 6)
        else:
            for widget, kw in items:
                widget.place(**kw)
                widget.lift()
            if not self.sidebar_open:
                self.open_sb_btn.lift()

    def _animate_page_in(self, items, step, total):
        t = step / float(total)
        ease = 1.0 - (1.0 - t) ** 3
        offset_y = int(12 * (1.0 - ease))
        for widget, kw in items:
            widget.place(**kw, y=offset_y)
            widget.lift()
        if not self.sidebar_open:
            self.open_sb_btn.lift()
        if step < total:
            self._page_anim_job = self.after(14, lambda: self._animate_page_in(items, step + 1, total))
        else:
            self._page_anim_job = None

    def build_kontrol_page(self):
        kw_top   = {"relx": 0.04, "rely": 0.04, "relwidth": 0.92, "relheight": 0.16}
        kw_left  = {"relx": 0.04, "rely": 0.23, "relwidth": 0.44, "relheight": 0.73}
        kw_right = {"relx": 0.52, "rely": 0.23, "relwidth": 0.44, "relheight": 0.73}

        top_o, top_cv, top_t = self.make_glass_card(kw_top)
        self.add_text(top_cv, top_t, 0.5, 0.23, "ÇALIŞMA MODU", size=13)
        self.mode_seg = ctk.CTkSegmentedButton(
            top_cv, values=["Sabit Açık", "Müzik Senkronu", "Dinamik Efekt", "Tepkisel Tuş", "Kapalı"],
            command=self.on_mode_change, height=36, corner_radius=10, font=(FONT_MAIN, 12, "bold")
        )
        self.mode_seg.set("Sabit Açık")
        self.mode_seg.place(relx=0.04, rely=0.47, relwidth=0.92)
        self.accent_widgets.append(self.mode_seg)

        left_o, left_cv, left_t = self.make_glass_card(kw_left)
        self.add_text(left_cv, left_t, 0.5, 0.08, "Dinamik Efektler (Smooth & Organic)", size=13)
        self.eff_menu = ctk.CTkOptionMenu(left_cv, values=self.all_effects(), command=self.on_effect_change,
                                          height=35, corner_radius=10, font=(FONT_MAIN, 12, "bold"))
        self.eff_menu.set(self.selected_effect)
        self.eff_menu.place(relx=0.08, rely=0.15, relwidth=0.84)
        self.accent_widgets.append(self.eff_menu)

        self.speed_lbl = self.add_text(left_cv, left_t, 0.5, 0.33, "Efekt Hız Çarpanı: 1.0x", size=13)
        self.speed_slider = ctk.CTkSlider(left_cv, from_=0.2, to=2.5, number_of_steps=46, command=self.update_labels)
        self.speed_slider.set(1.0)
        self.speed_slider.place(relx=0.10, rely=0.40, relwidth=0.80)
        self.accent_widgets.append(self.speed_slider)

        self.flash_lbl = self.add_text(left_cv, left_t, 0.5, 0.55, "Tepkisel Tuş Flaş Süresi: 0.12 sn", size=13)
        self.flash_slider = ctk.CTkSlider(left_cv, from_=0.04, to=0.50, number_of_steps=46, command=self.update_labels)
        self.flash_slider.set(0.12)
        self.flash_slider.place(relx=0.10, rely=0.62, relwidth=0.80)
        self.accent_widgets.append(self.flash_slider)

        self.bright_lbl = self.add_text(left_cv, left_t, 0.5, 0.77, "Klavye Parlaklığı: %100", size=13)
        self.bright_slider = ctk.CTkSlider(left_cv, from_=0.0, to=1.0, number_of_steps=100, command=self.update_labels)
        self.bright_slider.set(1.0)
        self.bright_slider.place(relx=0.10, rely=0.84, relwidth=0.80)
        self.accent_widgets.append(self.bright_slider)

        right_o, right_cv, right_t = self.make_glass_card(kw_right)
        self.right_cv = right_cv
        self.add_text(right_cv, right_t, 0.5, 0.065, "Müzik Senkronu (Bass / Vokal / Tiz)", size=14)
        self.audio_status_lbl = self.add_text(right_cv, right_t, 0.5, 0.12, "Ses kaynağı bağlanıyor...", size=10, custom_fill="#2ecc71")

        self.music_menu = ctk.CTkOptionMenu(right_cv, values=MUSIC_SUBMODES, command=self.on_music_sub_change,
                                            height=32, corner_radius=9, font=(FONT_MAIN, 11, "bold"))
        self.music_menu.set(self.music_submode)
        self.music_menu.place(relx=0.08, rely=0.17, relwidth=0.84)
        self.accent_widgets.append(self.music_menu)

        self.app_filter_switch = ctk.CTkSwitch(
            right_cv, text="Sadece Seçili Uygulama", font=(FONT_MAIN, 11, "bold"),
            command=self.on_app_filter_change
        )
        if self.theme.get("use_target_app", False):
            self.app_filter_switch.select()
        self.app_filter_switch.place(relx=0.08, rely=0.255, anchor="w")
        self.accent_widgets.append(self.app_filter_switch)

        ctk.CTkButton(
            right_cv, text="Tara", width=56, height=26, corner_radius=7,
            fg_color="#252936", hover_color="#343a4d", font=(FONT_MAIN, 11, "bold"),
            command=self.scan_audio_apps
        ).place(relx=0.92, rely=0.255, anchor="e")

        self.target_app_entry = ctk.CTkEntry(
            right_cv, placeholder_text="örn: spotify.exe", height=28, corner_radius=8,
            font=(FONT_MAIN, 11)
        )
        self.target_app_entry.insert(0, self.theme.get("target_app", "spotify.exe"))
        self.target_app_entry.place(relx=0.08, rely=0.31, relwidth=0.84)
        self.target_app_entry.bind("<KeyRelease>", self.on_target_app_edit)

        self.sens_lbl = self.add_text(right_cv, right_t, 0.5, 0.41, "Hassasiyet: %65", size=12)
        self.sens_slider = ctk.CTkSlider(right_cv, from_=0.10, to=0.95, number_of_steps=85, command=self.update_labels)
        self.sens_slider.set(0.65)
        self.sens_slider.place(relx=0.10, rely=0.47, relwidth=0.80)
        self.accent_widgets.append(self.sens_slider)

        self.invert_music = ctk.CTkSwitch(right_cv, text="Ters Mod (Vuruşta SÖNSÜN)", font=(FONT_MAIN, 11, "bold"))
        self.invert_music.place(relx=0.5, rely=0.565, anchor="center")
        self.accent_widgets.append(self.invert_music)

        self.eq_bars = []
        self.eq_caps = []
        for _ in range(16):
            bid = right_cv.create_rectangle(0, 0, 0, 0, fill=self.theme["accent_color"], outline="")
            cid = right_cv.create_rectangle(0, 0, 0, 0, fill="#ffffff", outline="")
            self.eq_bars.append(bid)
            self.eq_caps.append(cid)

        self.audio_pct = self.add_text(right_cv, right_t, 0.5, 0.92, "Anlık Ritim Hazır...", size=12)
        self.page_items["kontrol"] = [(top_o, kw_top), (left_o, kw_left), (right_o, kw_right)]

    def on_app_filter_change(self):
        enabled = bool(self.app_filter_switch.get())
        self.theme["use_target_app"] = enabled
        self.theme["target_app"] = self.target_app_entry.get().strip() or "spotify.exe"
        self._schedule_theme_save()
        if enabled:
            self.show_toast(f"Filtre: {self.theme['target_app']}", "#2ecc71")
        else:
            self.show_toast("Filtre kapalı: Tüm sistem sesi")

    def on_target_app_edit(self, _event=None):
        self.theme["target_app"] = self.target_app_entry.get().strip()
        self._schedule_theme_save()

    def scan_audio_apps(self):
        try:
            apps = AudioUtilities.GetAllSessions()
            found = []
            for s in apps:
                if s.Process and s.Process.name():
                    n = s.Process.name()
                    if n not in found:
                        found.append(n)
        except Exception:
            found = []

        if not found:
            self.show_toast("Şu an aktif ses uygulaması bulunamadı", "#e74c3c")
            return

        pick = next((a for a in found if "spotify" in a.lower()), found[0])
        self.target_app_entry.delete(0, "end")
        self.target_app_entry.insert(0, pick)
        self.theme["target_app"] = pick
        self._schedule_theme_save()
        self.show_toast(f"Bulundu: {pick} ({len(found)} uygulama)", "#3a86ff")

    def draw_eq(self, level: float):
        w = max(200, self.right_cv.winfo_width())
        h = max(200, self.right_cv.winfo_height())
        base_y = int(h * 0.86)
        max_h = int(h * 0.19)
        left_x = int(w * 0.08)
        total_w = int(w * 0.84)
        step = total_w / 16.0
        bar_w = max(4, int(step * 0.65))

        for i in range(16):
            bell = 1.0 - abs(i - 7.5) / 10.0
            target = max(0.03, min(1.0, level * bell * random.uniform(0.75, 1.25))) if level > 0.02 else 0.03
            self.eq_levels[i] = self.eq_levels[i] * 0.30 + target * 0.70
            if self.eq_levels[i] > self.eq_peaks[i]:
                self.eq_peaks[i] = self.eq_levels[i]
            else:
                self.eq_peaks[i] = max(self.eq_levels[i], self.eq_peaks[i] - 0.055)

            bh = int(max_h * self.eq_levels[i])
            ph = int(max_h * self.eq_peaks[i])
            x1 = int(left_x + i * step)

            self.right_cv.coords(self.eq_bars[i], x1, base_y - bh, x1 + bar_w, base_y)
            self.right_cv.itemconfigure(self.eq_bars[i], fill=self.eq_color)
            self.right_cv.tag_raise(self.eq_bars[i])

            cap_y = base_y - ph - 4
            self.right_cv.coords(self.eq_caps[i], x1, cap_y - 3, x1 + bar_w, cap_y)
            self.right_cv.tag_raise(self.eq_caps[i])

    def build_tuslar_page(self):
        kw = {"relx": 0.04, "rely": 0.05, "relwidth": 0.92, "relheight": 0.90}
        o, cv, t = self.make_glass_card(kw)
        self.add_text(cv, t, 0.5, 0.07, "Tepkisel Tuş Haritası (%60 Düzen)", size=17)
        self.add_text(cv, t, 0.5, 0.13, "Seçili tuşlara bastığında klavye flaş yapar (Kontrol sayfasından 'Tepkisel Tuş' seç).", size=11, bold=False)

        kb_frame = ctk.CTkFrame(cv, fg_color="#0f1117", corner_radius=14, border_width=1, border_color="#2a2e3d")
        kb_frame.place(relx=0.03, rely=0.20, relwidth=0.94, relheight=0.58)

        self.key_btns = {}
        for row in ROWS_60:
            row_f = ctk.CTkFrame(kb_frame, fg_color="transparent")
            row_f.pack(pady=4, padx=10, fill="x", expand=True)
            for k in row:
                w = 42
                if k in ("BKSP", "ENTER", "SHIFT", "RSHIFT"): w = 74
                elif k in ("TAB", "CAPS", "CTRL", "RCTRL"): w = 58
                elif k == "SPACE": w = 220
                btn = ctk.CTkButton(
                    row_f, text=k, width=w, height=44, corner_radius=8, font=(FONT_MAIN, 11, "bold"),
                    fg_color=self.theme["accent_color"] if k in self.selected_keys else "#222530",
                    hover_color="#34394a", border_width=1, border_color="#323747",
                    command=lambda key=k: self.toggle_key(key)
                )
                btn.pack(side="left", padx=2, expand=(k == "SPACE"))
                self.key_btns[k] = btn

        quick = ctk.CTkFrame(cv, fg_color="transparent")
        quick.place(relx=0.5, rely=0.87, anchor="center")
        for txt, col, cmd in [
            ("WASD + Space", "#2b3040", lambda: self.set_key_preset({"W","A","S","D","SPACE"})),
            ("FPS Seti",     "#2b3040", lambda: self.set_key_preset({"W","A","S","D","Q","E","R","F","1","2","3","4","SPACE"})),
            ("Tümünü Seç",   "#2ecc71", lambda: self.set_key_preset(set(self.key_btns.keys()))),
            ("Temizle",      "#57606f", lambda: self.set_key_preset(set())),
        ]:
            ctk.CTkButton(quick, text=txt, height=34, corner_radius=9, fg_color=col,
                          font=(FONT_MAIN, 12, "bold"), command=cmd).pack(side="left", padx=5)

        self.page_items["tuslar"] = [(o, kw)]

    def build_tasarla_page(self):
        kw = {"relx": 0.04, "rely": 0.08, "relwidth": 0.92, "relheight": 0.84}
        p = ctk.CTkFrame(self.content_area, fg_color=self.theme["panel_color"], corner_radius=16, border_width=2, border_color=self.theme["accent_color"])
        self.panel_borders.append((p, None))

        l1 = ctk.CTkLabel(p, text="32 Adımlı Ritim Tasarımcısı", font=(FONT_MAIN, 18, "bold"), text_color=self.theme["text_color"])
        l1.pack(pady=(20, 4))
        self.solid_labels.append(l1)
        ctk.CTkLabel(p, text="Kutucuklara tıklayıp kendi ritmini çiz, isim verip kaydet.", font=(FONT_MAIN, 12), text_color="#8a91a8").pack(pady=(0, 16))

        grid_f = ctk.CTkFrame(p, fg_color="#0f1117", corner_radius=14, border_width=1, border_color="#2a2e3d")
        grid_f.pack(pady=8, padx=20)
        self.step_btns = []
        for i in range(32):
            col_in_row = i % 16
            pad_l = 10 if (col_in_row % 4 == 0 and col_in_row != 0) else 3
            btn = ctk.CTkButton(
                grid_f, text=str(i + 1), width=42, height=46, corner_radius=8, font=(FONT_MAIN, 11, "bold"),
                fg_color="#222530", hover_color="#34394a", border_width=1, border_color="#323747",
                command=lambda idx=i: self.toggle_step(idx)
            )
            btn.grid(row=i // 16, column=col_in_row, padx=(pad_l, 3), pady=8)
            self.step_btns.append(btn)

        ctrl_f = ctk.CTkFrame(p, fg_color="transparent")
        ctrl_f.pack(pady=22, padx=32, fill="x")
        self.name_entry = ctk.CTkEntry(ctrl_f, placeholder_text="Animasyon adı (örn: Özel Ritmim)", height=38, corner_radius=10, font=(FONT_MAIN, 13))
        self.name_entry.pack(side="left", expand=True, fill="x", padx=(0, 10))
        ctk.CTkButton(ctrl_f, text="Kaydet ve Uygula", height=38, corner_radius=10, fg_color="#2ecc71", hover_color="#27ae60",
                      font=(FONT_MAIN, 12, "bold"), command=self.save_custom).pack(side="left", padx=4)
        ctk.CTkButton(ctrl_f, text="Temizle", height=38, corner_radius=10, fg_color="#57606f",
                      font=(FONT_MAIN, 12, "bold"), command=self.clear_seq).pack(side="left", padx=4)

        self.page_items["tasarla"] = [(p, kw)]

    def build_tema_page(self):
        kw = {"relx": 0.04, "rely": 0.04, "relwidth": 0.92, "relheight": 0.92}
        o, cv, t = self.make_glass_card(kw)

        self.add_text(cv, t, 0.5, 0.06, "Tema & Arayüz Kişiselleştirme", size=18)

        self.add_text(cv, t, 0.06, 0.14, "Arka Plan Fotoğrafı:", size=13, anchor="w")
        ctk.CTkButton(cv, text="Fotoğraf Seç...", width=130, height=32, corner_radius=9, font=(FONT_MAIN, 12, "bold"),
                      command=self.pick_bg_image).place(relx=0.77, rely=0.14, anchor="center")
        ctk.CTkButton(cv, text="Kaldır", width=86, height=32, corner_radius=9, fg_color="#c0392b", hover_color="#962d22",
                      font=(FONT_MAIN, 12, "bold"), command=self.clear_bg_image).place(relx=0.90, rely=0.14, anchor="center")

        op_pct = int((1.0 - self.theme.get("card_opacity", 0.55)) * 100)
        self.card_op_lbl = self.add_text(cv, t, 0.06, 0.22, f"Kutu Şeffaflığı (Buzlu Cam): %{op_pct}", size=13, anchor="w")
        self.card_op_slider = ctk.CTkSlider(cv, from_=0.0, to=0.85, number_of_steps=85, width=250, command=self.on_card_opacity_change)
        self.card_op_slider.set(1.0 - self.theme.get("card_opacity", 0.55))
        self.card_op_slider.place(relx=0.80, rely=0.22, anchor="center")
        self.accent_widgets.append(self.card_op_slider)

        self.alpha_lbl = self.add_text(cv, t, 0.06, 0.30, f"Tüm Pencere Opaklığı: %{int(self.theme.get('window_alpha', 1.0)*100)}", size=13, anchor="w")
        self.alpha_slider = ctk.CTkSlider(cv, from_=0.60, to=1.0, number_of_steps=40, width=250, command=self.on_alpha_change)
        self.alpha_slider.set(self.theme.get("window_alpha", 1.0))
        self.alpha_slider.place(relx=0.80, rely=0.30, anchor="center")
        self.accent_widgets.append(self.alpha_slider)

        self.add_text(cv, t, 0.06, 0.38, "Harici Arayüz RGB Modu (Çerçeve + Tüm Yazılar):", size=13, anchor="w")
        self.rgb_switch = ctk.CTkSwitch(cv, text="Aktif", font=(FONT_MAIN, 12, "bold"), command=self.on_rgb_toggle)
        if self.theme.get("rgb_ui", False):
            self.rgb_switch.select()
        self.rgb_switch.place(relx=0.87, rely=0.38, anchor="center")
        self.accent_widgets.append(self.rgb_switch)

        color_rows = [
            (0.46, "Kenar Çubuğu (Sidebar) Zemin Rengi:", "sidebar_color"),
            (0.53, "Vurgu / Buton / Çerçeve Rengi:", "accent_color"),
            (0.60, "Kart / Kutu Zemin Rengi:", "panel_color"),
            (0.67, "Ana Ekran Yazı Rengi:", "text_color"),
            (0.74, "Ana Ekran Yazı Kenarlık (Kontur) Rengi:", "outline_color"),
        ]
        for ry, label, key in color_rows:
            self.add_text(cv, t, 0.06, ry, label, size=13, anchor="w")
            sw = ctk.CTkFrame(cv, width=28, height=28, corner_radius=8, fg_color=self.theme[key], border_width=2, border_color="#555")
            sw.place(relx=0.74, rely=ry, anchor="center")
            self.color_swatches[key] = sw
            ctk.CTkButton(cv, text="Renk Seç", width=124, height=30, corner_radius=9, font=(FONT_MAIN, 12, "bold"),
                          command=lambda k=key, lbl=label: self.pick_color(k, lbl)).place(relx=0.86, rely=ry, anchor="center")

        self.add_text(cv, t, 0.5, 0.83, "Hızlı Hazır Temalar", size=14)
        presets = ctk.CTkFrame(cv, fg_color="transparent")
        presets.place(relx=0.5, rely=0.91, anchor="center")
        for name, sc, ac, pc, tc, oc in [
            ("Siyah-Beyaz", "#0d0d0d", "#ffffff", "#161616", "#ffffff", "#000000"),
            ("Cyberpunk",   "#13091f", "#9b59b6", "#1d112e", "#00f5d4", "#1a002b"),
            ("Crimson",     "#1a0b0d", "#e74c3c", "#241215", "#ffffff", "#2b0005"),
            ("Zümrüt",      "#0b1a12", "#2ecc71", "#12261b", "#eafff2", "#001a0b"),
            ("Varsayılan",  "#111217", "#3a86ff", "#161820", "#f5f7fa", "#000000"),
        ]:
            ctk.CTkButton(
                presets, text=name, width=120, height=32, corner_radius=9, font=(FONT_MAIN, 12, "bold"),
                fg_color=ac if ac != "#ffffff" else "#444444",
                command=lambda s=sc, a=ac, pn=pc, tx=tc, ot=oc: self.set_preset_theme(s, a, pn, tx, ot)
            ).pack(side="left", padx=4)

        self.page_items["tema"] = [(o, kw)]

    def build_pro_page(self):
        kw_tl = {"relx": 0.04, "rely": 0.04, "relwidth": 0.44, "relheight": 0.44}
        kw_tr = {"relx": 0.52, "rely": 0.04, "relwidth": 0.44, "relheight": 0.44}
        kw_bl = {"relx": 0.04, "rely": 0.52, "relwidth": 0.44, "relheight": 0.44}
        kw_br = {"relx": 0.52, "rely": 0.52, "relwidth": 0.44, "relheight": 0.44}

        o1, cv1, t1 = self.make_glass_card(kw_tl)
        self.add_text(cv1, t1, 0.5, 0.14, "Profil Yönetimi", size=15)
        self.prof_entry = ctk.CTkEntry(cv1, placeholder_text="Profil adı (örn: Oyun, Gece)", height=34, corner_radius=9, font=(FONT_MAIN, 12))
        self.prof_entry.place(relx=0.08, rely=0.30, relwidth=0.56)
        ctk.CTkButton(cv1, text="Kaydet", height=34, corner_radius=9, fg_color="#2ecc71", hover_color="#27ae60",
                      font=(FONT_MAIN, 12, "bold"), command=self.save_profile).place(relx=0.67, rely=0.30, relwidth=0.25)

        prof_vals = list(self.profiles.keys()) if self.profiles else ["Profil Yok"]
        self.prof_menu = ctk.CTkOptionMenu(cv1, values=prof_vals, height=34, corner_radius=9, font=(FONT_MAIN, 12, "bold"))
        self.prof_menu.set(prof_vals[0])
        self.prof_menu.place(relx=0.08, rely=0.52, relwidth=0.84)
        self.accent_widgets.append(self.prof_menu)

        ctk.CTkButton(cv1, text="Profili Yükle", height=34, corner_radius=9, font=(FONT_MAIN, 12, "bold"),
                      command=self.load_profile).place(relx=0.08, rely=0.73, relwidth=0.40)
        ctk.CTkButton(cv1, text="Sil", height=34, corner_radius=9, fg_color="#c0392b", hover_color="#962d22",
                      font=(FONT_MAIN, 12, "bold"), command=self.delete_profile).place(relx=0.52, rely=0.73, relwidth=0.40)

        o2, cv2, t2 = self.make_glass_card(kw_tr)
        self.add_text(cv2, t2, 0.5, 0.14, "Mors Alfabesi Yazdırıcı", size=15)
        self.add_text(cv2, t2, 0.5, 0.29, "Yazdığın metni klavye ışığıyla Mors sinyaline çevirir.", size=11, bold=False)
        self.morse_entry = ctk.CTkEntry(cv2, placeholder_text="Mesaj yaz (örn: ORVAYN)", height=36, corner_radius=9, font=(FONT_MAIN, 13))
        self.morse_entry.place(relx=0.08, rely=0.43, relwidth=0.84)
        ctk.CTkButton(cv2, text="Klavyede Oynat", height=36, corner_radius=9, fg_color="#9b59b6", hover_color="#8e44ad",
                      font=(FONT_MAIN, 12, "bold"), command=self.play_morse).place(relx=0.20, rely=0.66, relwidth=0.60)
        self.morse_msg = self.add_text(cv2, t2, 0.5, 0.88, "Hazır", size=11, custom_fill="#f39c12")

        o3, cv3, t3 = self.make_glass_card(kw_bl)
        self.add_text(cv3, t3, 0.5, 0.14, "Uyku Modu & Sistem Tepsisi", size=15)

        self.tray_switch = ctk.CTkSwitch(cv3, text="Kapatınca Sağ Alta (Tepsiye) Küçült", font=(FONT_MAIN, 12, "bold"),
                                         command=self.on_pro_settings_change)
        if self.theme.get("tray_on_close", True):
            self.tray_switch.select()
        self.tray_switch.place(relx=0.5, rely=0.32, anchor="center")
        self.accent_widgets.append(self.tray_switch)

        self.idle_switch = ctk.CTkSwitch(cv3, text="Otomatik Uyku Modu (Hareketsizlikte Kapat)", font=(FONT_MAIN, 12, "bold"),
                                         command=self.on_pro_settings_change)
        if self.theme.get("idle_enabled", False):
            self.idle_switch.select()
        self.idle_switch.place(relx=0.5, rely=0.49, anchor="center")
        self.accent_widgets.append(self.idle_switch)

        idle_m = int(self.theme.get("idle_minutes", 5))
        self.idle_lbl = self.add_text(cv3, t3, 0.5, 0.63, f"Uyku Süresi: {idle_m} Dakika", size=12)
        self.idle_slider = ctk.CTkSlider(cv3, from_=1, to=30, number_of_steps=29, command=self.on_idle_slider)
        self.idle_slider.set(idle_m)
        self.idle_slider.place(relx=0.12, rely=0.72, relwidth=0.76)
        self.accent_widgets.append(self.idle_slider)

        self.stats_lbl = self.add_text(cv3, t3, 0.5, 0.89, "Oturum Tuş Basımı: 0", size=12, custom_fill="#00f5d4")

        o4, cv4, t4 = self.make_glass_card(kw_br)
        self.add_text(cv4, t4, 0.5, 0.14, "Oyun İçi Kısayollar (Global)", size=15)
        self.add_text(cv4, t4, 0.5, 0.28, "Alt-Tab atmadan her yerden çalışır:", size=11, bold=False)
        shortcuts = [
            (0.42, "Ctrl + Alt + 1  →  Sabit Açık"),
            (0.52, "Ctrl + Alt + 2  →  Müzik Senkronu"),
            (0.62, "Ctrl + Alt + 3  →  Dinamik Efekt"),
            (0.72, "Ctrl + Alt + 4  →  Tepkisel Tuş"),
            (0.82, "Ctrl + Alt + 0  →  Işıkları Kapat"),
            (0.91, "Ctrl + Alt + ↑ / ↓  →  Parlaklık ±%20"),
        ]
        for ry, line in shortcuts:
            self.add_text(cv4, t4, 0.5, ry, line, size=12)

        self.page_items["pro"] = [(o1, kw_tl), (o2, kw_tr), (o3, kw_bl), (o4, kw_br)]

    def save_profile(self):
        name = self.prof_entry.get().strip()
        if not name:
            self.show_toast("Önce bir profil adı yaz!", "#e74c3c")
            return
        self.profiles[name] = {
            "mode": self.mode,
            "effect": self.selected_effect,
            "music_sub": self.music_submode,
            "speed": self.speed_slider.get(),
            "flash": self.flash_slider.get(),
            "bright": self.bright_slider.get(),
            "sens": self.sens_slider.get(),
            "theme": dict(self.theme)
        }
        self.save_json(PROFILE_FILE, self.profiles)
        vals = list(self.profiles.keys())
        self.prof_menu.configure(values=vals)
        self.prof_menu.set(name)
        self.show_toast(f"Profil kaydedildi: {name}", "#2ecc71")

    def load_profile(self):
        name = self.prof_menu.get()
        if name not in self.profiles:
            return
        p = self.profiles[name]
        self.mode = p.get("mode", "Sabit Açık")
        self.mode_seg.set(self.mode)
        eff = p.get("effect", DYNAMIC_MODES[0])
        if eff in self.all_effects():
            self.selected_effect = eff
            self.eff_menu.set(eff)
        self.music_submode = p.get("music_sub", MUSIC_SUBMODES[0])
        self.music_menu.set(self.music_submode)
        self.speed_slider.set(p.get("speed", 1.0))
        self.flash_slider.set(p.get("flash", 0.12))
        self.bright_slider.set(p.get("bright", 1.0))
        self.sens_slider.set(p.get("sens", 0.65))
        self.update_labels()
        if "theme" in p:
            self.theme.update(p["theme"])
            self.target_app_entry.delete(0, "end")
            self.target_app_entry.insert(0, self.theme.get("target_app", "spotify.exe"))
            if self.theme.get("use_target_app", False):
                self.app_filter_switch.select()
            else:
                self.app_filter_switch.deselect()
            self.save_json(THEME_FILE, self.theme)
            self.apply_theme()
        self.show_toast(f"Profil yüklendi: {name}", "#3a86ff")

    def delete_profile(self):
        name = self.prof_menu.get()
        if name in self.profiles:
            del self.profiles[name]
            self.save_json(PROFILE_FILE, self.profiles)
            vals = list(self.profiles.keys()) if self.profiles else ["Profil Yok"]
            self.prof_menu.configure(values=vals)
            self.prof_menu.set(vals[0])
            self.show_toast(f"Profil silindi: {name}", "#e74c3c")

    def play_morse(self):
        txt = self.morse_entry.get().strip().upper()
        if not txt:
            self.show_toast("Önce bir Mors mesajı yaz!", "#e74c3c")
            return
        tr_map = str.maketrans("ÇĞİÖŞÜ", "CGIOSU")
        txt = txt.translate(tr_map)
        self.morse_queue.clear()
        for ch in txt:
            code = MORSE_MAP.get(ch)
            if code:
                self.morse_queue.append(code)
        self.morse_msg.set_text(f"Oynatılıyor: {txt}")
        self.show_toast(f"Mors sinyali gönderiliyor: {txt}", "#9b59b6")

    def on_pro_settings_change(self):
        self.theme["tray_on_close"] = bool(self.tray_switch.get())
        self.theme["idle_enabled"] = bool(self.idle_switch.get())
        self._schedule_theme_save()

    def on_idle_slider(self, val):
        m = int(round(val))
        self.theme["idle_minutes"] = m
        self.idle_lbl.set_text(f"Uyku Süresi: {m} Dakika")
        self._schedule_theme_save()

    def stats_tick(self):
        if not self.running:
            return
        self.stats_lbl.set_text(f"Oturum Tuş Basımı: {self.total_keypresses:,}")
        self.after(1000, self.stats_tick)

    def _create_tray_image(self):
        img = Image.new("RGB", (64, 64), (17, 18, 23))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([6, 6, 58, 58], radius=14, fill=(179, 102, 255), outline=(255, 255, 255), width=3)
        d.text((22, 18), "R", fill=(0, 0, 0))
        return img

    def hide_to_tray(self):
        self.withdraw()
        if not HAS_TRAY or self.tray_icon is not None:
            return
        menu = pystray.Menu(
            pystray.MenuItem("Pencereyi Aç", lambda: self.after(0, self.restore_from_tray), default=True),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Sabit Açık", lambda: self.after(0, self._set_mode_from_hotkey, "Sabit Açık")),
            pystray.MenuItem("Müzik Senkronu", lambda: self.after(0, self._set_mode_from_hotkey, "Müzik Senkronu")),
            pystray.MenuItem("Dinamik Efekt", lambda: self.after(0, self._set_mode_from_hotkey, "Dinamik Efekt")),
            pystray.MenuItem("Kapalı", lambda: self.after(0, self._set_mode_from_hotkey, "Kapalı")),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Tamamen Çık", lambda: self.after(0, self.full_exit))
        )
        self.tray_icon = pystray.Icon("RampageLEDStudio", self._create_tray_image(), "Rampage LED Studio", menu)
        threading.Thread(target=self.tray_icon.run, daemon=True).start()

    def restore_from_tray(self):
        if self.tray_icon:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
            self.tray_icon = None
        self.deiconify()
        self.lift()

    def on_window_close(self):
        if HAS_TRAY and self.theme.get("tray_on_close", True):
            self.hide_to_tray()
        else:
            self.full_exit()

    def full_exit(self):
        self.running = False
        if self.tray_icon:
            try: self.tray_icon.stop()
            except Exception: pass
        try: self.listener.stop()
        except Exception: pass
        self.kb.close()
        self.destroy()

    def on_rgb_toggle(self):
        self.theme["rgb_ui"] = bool(self.rgb_switch.get())
        self.save_json(THEME_FILE, self.theme)
        if not self.theme["rgb_ui"]:
            self.apply_theme()
        self.show_toast("Arayüz RGB Modu: " + ("Açık" if self.theme["rgb_ui"] else "Kapalı"))

    def rgb_tick(self):
        if not self.running:
            return
        if self.theme.get("rgb_ui", False):
            self.rgb_hue = (self.rgb_hue + 0.028) % 1.0
            r, g, b = colorsys.hsv_to_rgb(self.rgb_hue, 0.85, 1.0)
            hx = rgb_to_hex(r * 255, g * 255, b * 255)
            self.eq_color = hx

            for ot in self.outlined_texts:
                ot.set_colors(fill=hx)
            for st in self.sidebar_texts:
                st.set_colors(fill=hx, outline=SIDEBAR_OUTLINE)
            for cv, bar_id in self.card_top_bars:
                cv.itemconfigure(bar_id, fill=hx)
            if hasattr(self, "current_page"):
                _, bar_id, _, _ = self.nav_items[self.current_page]
                self.sidebar_cv.itemconfigure(bar_id, fill=hx)
                for widget, _ in self.page_items.get(self.current_page, []):
                    widget.configure(border_color=hx)
            for lbl in self.solid_labels:
                lbl.configure(text_color=hx)
        self.after(200, self.rgb_tick)

    def apply_accent_only(self, ac: str):
        self.eq_color = ac
        for outer, _ in self.panel_borders:
            outer.configure(border_color=ac)
        for cv, bar_id in self.card_top_bars:
            cv.itemconfigure(bar_id, fill=ac)
        for w in self.accent_widgets:
            if isinstance(w, ctk.CTkSegmentedButton):
                w.configure(selected_color=ac)
            elif isinstance(w, ctk.CTkOptionMenu):
                w.configure(fg_color=ac, button_color=ac)
            elif isinstance(w, ctk.CTkSlider):
                w.configure(progress_color=ac, button_color=ac)
            elif isinstance(w, ctk.CTkSwitch):
                w.configure(progress_color=ac)
        if hasattr(self, "current_page"):
            _, bar_id, _, _ = self.nav_items[self.current_page]
            self.sidebar_cv.itemconfigure(bar_id, fill=ac)

    def on_card_opacity_change(self, transparency_val):
        opacity = round(max(0.15, 1.0 - float(transparency_val)), 2)
        self.theme["card_opacity"] = opacity
        self.card_op_lbl.set_text(f"Kutu Şeffaflığı (Buzlu Cam): %{int(float(transparency_val) * 100)}")
        self._schedule_theme_save()
        self._on_content_resize()

    def on_alpha_change(self, val):
        val = round(float(val), 2)
        self.theme["window_alpha"] = val
        self.alpha_lbl.set_text(f"Tüm Pencere Opaklığı: %{int(val * 100)}")
        self.attributes("-alpha", val)
        self._schedule_theme_save()

    def pick_bg_image(self):
        path = filedialog.askopenfilename(filetypes=[("Resim Dosyaları", "*.png *.jpg *.jpeg *.webp *.bmp")])
        if path:
            self.theme["bg_image"] = path
            self._card_img_cache.clear()
            self.save_json(THEME_FILE, self.theme)
            self.apply_theme()
            self.show_toast("Arka plan fotoğrafı güncellendi!")

    def clear_bg_image(self):
        self.theme["bg_image"] = ""
        self._bg_path_loaded = None
        self._orig_bg_pil = None
        self._bg_size_cache.clear()
        self._card_img_cache.clear()
        self.save_json(THEME_FILE, self.theme)
        self.apply_theme()
        self.show_toast("Arka plan fotoğrafı kaldırıldı.")

    def pick_color(self, key, title="Renk Seç"):
        dlg = ModernColorPicker(self, initial_hex=self.theme[key], title=title.rstrip(":"))
        self.wait_window(dlg)
        if dlg.result:
            self.theme[key] = dlg.result
            self._card_img_cache.clear()
            self.save_json(THEME_FILE, self.theme)
            self.apply_theme()

    def set_preset_theme(self, sc, ac, pc, tc, oc):
        self.theme.update({"sidebar_color": sc, "accent_color": ac, "panel_color": pc, "text_color": tc, "outline_color": oc})
        self._card_img_cache.clear()
        self.save_json(THEME_FILE, self.theme)
        self.apply_theme()
        self.show_toast("Hazır tema uygulandı!")

    def update_glass_cards(self, force_w=None):
        self._resize_job = None
        W = max(800, force_w if force_w else self.content_area.winfo_width())
        H = max(600, self.content_area.winfo_height())
        bg_path = self.theme.get("bg_image", "")

        if bg_path != self._bg_path_loaded:
            self._bg_path_loaded = bg_path
            self._orig_bg_pil = None
            self._bg_size_cache.clear()
            self._card_img_cache.clear()
            if bg_path and os.path.exists(bg_path):
                try:
                    self._orig_bg_pil = Image.open(bg_path).convert("RGB")
                except Exception:
                    self._orig_bg_pil = None

        self.photo_refs.clear()
        has_bg = self._orig_bg_pil is not None

        if has_bg:
            key = (W, H)
            if key not in self._bg_size_cache:
                if len(self._bg_size_cache) > 4:
                    self._bg_size_cache.clear()
                    self._card_img_cache.clear()
                res = self._orig_bg_pil.resize((W, H), Image.BILINEAR)
                small = res.resize((W // 2, H // 2), Image.BILINEAR).filter(ImageFilter.GaussianBlur(radius=4.5))
                blur = small.resize((W, H), Image.BILINEAR)
                self._bg_size_cache[key] = (res, blur)
            self._resized_bg_pil, self._blurred_bg_pil = self._bg_size_cache[key]
            tk_bg = ImageTk.PhotoImage(self._resized_bg_pil)
            self.photo_refs.append(tk_bg)
            self.content_area.itemconfigure(self.main_bg_id, image=tk_bg)
        else:
            self.content_area.itemconfigure(self.main_bg_id, image="")

        rgb = hex_to_rgb(self.theme["panel_color"])
        opacity = self.theme.get("card_opacity", 0.55)

        for idx_c, (outer, cv, bg_id, top_bar, kw, texts) in enumerate(self.glass_cards):
            cw = max(100, int(kw["relwidth"] * W) - 4)
            ch = max(60, int(kw["relheight"] * H) - 4)
            cv.configure(bg=self.theme["panel_color"])

            if has_bg and self._blurred_bg_pil is not None:
                cache_key = (idx_c, W, H, cw, ch, rgb, opacity)
                blended = self._card_img_cache.get(cache_key)
                if blended is None:
                    x1 = max(0, int(kw["relx"] * W) + 2)
                    y1 = max(0, int(kw["rely"] * H) + 2)
                    x2 = min(W, x1 + cw)
                    y2 = min(H, y1 + ch)
                    crop = self._blurred_bg_pil.crop((x1, y1, x2, y2))
                    if crop.size != (cw, ch):
                        crop = crop.resize((cw, ch), Image.BILINEAR)
                    overlay = Image.new("RGB", (cw, ch), rgb)
                    blended = Image.blend(crop, overlay, opacity)
                    if len(self._card_img_cache) > 32:
                        self._card_img_cache.clear()
                    self._card_img_cache[cache_key] = blended
                tk_card = ImageTk.PhotoImage(blended)
                self.photo_refs.append(tk_card)
                cv.itemconfigure(bg_id, image=tk_card)
                cv.tag_lower(bg_id)
            else:
                cv.itemconfigure(bg_id, image="")

            cv.coords(top_bar, 16, 0, max(32, cw - 16), 3)
            cv.tag_raise(top_bar)
            for ot in texts:
                ot.reposition(cw, ch)

        self.draw_eq(0.03)

    def apply_theme(self):
        sc = self.theme["sidebar_color"]
        ac = self.theme["accent_color"]
        pc = self.theme["panel_color"]
        tc = self.theme["text_color"]
        oc = self.theme["outline_color"]

        self.sidebar.configure(fg_color=sc)
        self.sidebar_cv.configure(bg=sc)

        for key, sw in self.color_swatches.items():
            sw.configure(fg_color=self.theme[key])

        for outer, cv in self.panel_borders:
            outer.configure(fg_color=pc, border_color=ac)
            if cv:
                cv.configure(bg=pc)

        for ot in self.outlined_texts:
            ot.set_colors(fill=tc, outline=oc)
        for lbl in self.solid_labels:
            lbl.configure(text_color=tc)

        if not self.theme.get("rgb_ui", False):
            for st in self.sidebar_texts:
                st.set_colors(fill=SIDEBAR_PURPLE, outline=SIDEBAR_OUTLINE)
            self.close_sb_btn.configure(text_color=SIDEBAR_PURPLE)
            self.open_sb_btn.configure(text_color=SIDEBAR_PURPLE, border_color=SIDEBAR_PURPLE)
            self.apply_accent_only(ac)

        self.update_glass_cards()

    def _set_mode_from_hotkey(self, new_mode):
        self.mode = new_mode
        self.mode_seg.set(new_mode)
        self.show_toast(f"Mod: {new_mode}")

    def _adjust_bright_from_hotkey(self, delta):
        val = max(0.0, min(1.0, self.bright_slider.get() + delta))
        self.bright_slider.set(val)
        self.update_labels()
        self.show_toast(f"Parlaklık: %{int(val * 100)}")

    def on_key_press(self, key):
        self.last_activity = time.time()
        self.total_keypresses += 1

        if key in (pynput_kb.Key.ctrl_l, pynput_kb.Key.ctrl_r):
            self.pressed_mods.add("ctrl")
        elif key in (pynput_kb.Key.alt_l, pynput_kb.Key.alt_gr):
            self.pressed_mods.add("alt")

        if "ctrl" in self.pressed_mods and "alt" in self.pressed_mods:
            ch = getattr(key, "char", None)
            vk = getattr(key, "vk", None)
            if ch == "1" or vk == 49:
                self.after(0, self._set_mode_from_hotkey, "Sabit Açık")
            elif ch == "2" or vk == 50:
                self.after(0, self._set_mode_from_hotkey, "Müzik Senkronu")
            elif ch == "3" or vk == 51:
                self.after(0, self._set_mode_from_hotkey, "Dinamik Efekt")
            elif ch == "4" or vk == 52:
                self.after(0, self._set_mode_from_hotkey, "Tepkisel Tuş")
            elif ch == "0" or vk == 48:
                self.after(0, self._set_mode_from_hotkey, "Kapalı")
            elif key == pynput_kb.Key.up:
                self.after(0, self._adjust_bright_from_hotkey, 0.20)
            elif key == pynput_kb.Key.down:
                self.after(0, self._adjust_bright_from_hotkey, -0.20)

        if self.mode != "Tepkisel Tuş":
            return
        name = None
        try:
            if hasattr(key, 'char') and key.char:
                name = key.char.upper()
            else:
                mapping = {
                    pynput_kb.Key.space: "SPACE", pynput_kb.Key.enter: "ENTER",
                    pynput_kb.Key.esc: "ESC", pynput_kb.Key.tab: "TAB",
                    pynput_kb.Key.backspace: "BKSP", pynput_kb.Key.caps_lock: "CAPS",
                    pynput_kb.Key.shift: "SHIFT", pynput_kb.Key.shift_r: "RSHIFT",
                    pynput_kb.Key.ctrl_l: "CTRL", pynput_kb.Key.ctrl_r: "RCTRL",
                    pynput_kb.Key.alt_l: "ALT", pynput_kb.Key.alt_gr: "RALT",
                }
                name = mapping.get(key)
        except Exception:
            pass
        if name and name in self.selected_keys:
            self.key_flash_until = time.time() + self.flash_slider.get()

    def on_key_release(self, key):
        if key in (pynput_kb.Key.ctrl_l, pynput_kb.Key.ctrl_r):
            self.pressed_mods.discard("ctrl")
        elif key in (pynput_kb.Key.alt_l, pynput_kb.Key.alt_gr):
            self.pressed_mods.discard("alt")

    def toggle_key(self, key):
        if key in self.selected_keys:
            self.selected_keys.remove(key)
            self.key_btns[key].configure(fg_color="#222530")
        else:
            self.selected_keys.add(key)
            self.key_btns[key].configure(fg_color=self.theme["accent_color"])

    def set_key_preset(self, keys_set):
        self.selected_keys = set(keys_set)
        for k, btn in self.key_btns.items():
            btn.configure(fg_color=self.theme["accent_color"] if k in self.selected_keys else "#222530")

    def toggle_step(self, idx):
        self.editor_steps[idx] = 1 - self.editor_steps[idx]
        self.step_btns[idx].configure(fg_color=self.theme["accent_color"] if self.editor_steps[idx] else "#222530")

    def clear_seq(self):
        self.editor_steps = [0] * 32
        for b in self.step_btns:
            b.configure(fg_color="#222530")

    def save_custom(self):
        name = self.name_entry.get().strip()
        if not name:
            self.show_toast("Önce bir animasyon adı yaz!", "#e74c3c")
            return
        self.custom_patterns[name] = list(self.editor_steps)
        self.save_json(SAVE_FILE, self.custom_patterns)
        self.eff_menu.configure(values=self.all_effects())
        self.eff_menu.set(name)
        self.selected_effect = name
        self.mode = "Dinamik Efekt"
        self.mode_seg.set("Dinamik Efekt")
        self.show_toast(f"'{name}' kaydedildi ve aktif edildi!", "#2ecc71")

    def on_mode_change(self, val): self.mode = val
    def on_effect_change(self, val):
        self.selected_effect = val
        self.mode = "Dinamik Efekt"
        self.mode_seg.set("Dinamik Efekt")
    def on_music_sub_change(self, val):
        self.music_submode = val
        self.mode = "Müzik Senkronu"
        self.mode_seg.set("Müzik Senkronu")

    def update_labels(self, _=None):
        self.speed_lbl.set_text(f"Efekt Hız Çarpanı: {self.speed_slider.get():.1f}x")
        self.sens_lbl.set_text(f"Hassasiyet: %{int(self.sens_slider.get() * 100)}")
        self.flash_lbl.set_text(f"Tepkisel Tuş Flaş Süresi: {self.flash_slider.get():.2f} sn")
        self.bright_lbl.set_text(f"Klavye Parlaklığı: %{int(self.bright_slider.get() * 100)}")

    def loop(self):
        CoInitialize()
        audio = AudioReader()
        self.after(0, self.audio_status_lbl.set_text, f"● {audio.status}")

        short_hist = deque(maxlen=6)
        long_hist  = deque(maxlen=28)
        prev_peak = 0.0
        bass_env = 0.0
        vocal_env = 0.0
        treble_env = 0.0
        beat_until = 0.0
        beat_cooldown = 0.0
        last_ui_update = 0.0
        step_idx, c4_delay, rev_phase = 0, 0.60, 0
        wave_t, aurora_t, flame_t = 0.0, 0.0, 0.0

        while self.running:
            if self.morse_queue:
                code = self.morse_queue.popleft()
                if code == " ":
                    self.kb.set_led(False)
                    time.sleep(0.45)
                else:
                    for sym in code:
                        if not self.running: break
                        self.kb.set_led(True)
                        time.sleep(0.11 if sym == "." else 0.32)
                        self.kb.set_led(False)
                        time.sleep(0.11)
                    time.sleep(0.22)
                if not self.morse_queue:
                    self.after(0, self.morse_msg.set_text, "Tamamlandı!")
                continue

            if self.theme.get("idle_enabled", False):
                idle_sec = self.theme.get("idle_minutes", 5) * 60
                if (time.time() - self.last_activity) >= idle_sec:
                    self.kb.set_led(False)
                    time.sleep(0.2)
                    continue

            m = self.mode
            spd = max(0.2, self.speed_slider.get())
            max_bright = self.bright_slider.get()

            if m == "Sabit Açık":
                self.kb.pwm_cycle(max_bright, period=0.018)

            elif m == "Kapalı":
                self.kb.set_led(False); time.sleep(0.05)

            elif m == "Tepkisel Tuş":
                if time.time() < self.key_flash_until:
                    self.kb.pwm_cycle(max_bright, period=0.012)
                else:
                    self.kb.set_led(False); time.sleep(0.008)

            elif m == "Müzik Senkronu":
                use_app = bool(self.theme.get("use_target_app", False))
                t_app = self.theme.get("target_app", "spotify.exe")
                peak = audio.get_peak(target_app=t_app, use_target_app=use_app)
                delta = max(0.0, peak - prev_peak)
                prev_peak = peak

                now = time.monotonic()
                short_hist.append(peak)
                long_hist.append(peak)
                sub = self.music_submode
                sens = self.sens_slider.get()
                gain = 0.45 + sens * 2.4
                do_ui = (now - last_ui_update) >= 0.032

                if sub == "Net Bass (Anlık Vuruş)":
                    punch = min(1.0, (peak * 1.4 + delta * 4.5) * gain)
                    if punch > bass_env:
                        bass_env = punch
                    else:
                        bass_env = max(0.0, bass_env - (0.14 - sens * 0.06))
                    duty = bass_env * max_bright
                    if self.invert_music.get():
                        duty = max(0.0, max_bright - duty)
                    if do_ui:
                        last_ui_update = now
                        self.after(0, self.draw_eq, duty)
                        self.after(0, self.audio_pct.set_text, f"Bass: %{int(duty * 100)}")
                    self.kb.pwm_cycle(duty, period=0.014)

                elif sub == "Vokal (Orta Frekans Zarfı)":
                    target = min(1.0, peak * (1.2 + sens * 1.6)) if peak > SILENCE_FLOOR else 0.0
                    vocal_env = vocal_env * 0.45 + target * 0.55
                    duty = vocal_env * max_bright
                    if self.invert_music.get():
                        duty = max(0.0, max_bright - duty)
                    if do_ui:
                        last_ui_update = now
                        self.after(0, self.draw_eq, duty)
                        self.after(0, self.audio_pct.set_text, f"Vokal: %{int(duty * 100)}")
                    self.kb.pwm_cycle(duty, period=0.015)

                elif sub == "Net Tiz (Hızlı Kıvrım)":
                    crisp = min(1.0, (delta * 6.0 + peak * 0.65) * gain)
                    treble_env = max(crisp, treble_env * 0.55)
                    duty = treble_env * max_bright
                    if self.invert_music.get():
                        duty = max(0.0, max_bright - duty)
                    if do_ui:
                        last_ui_update = now
                        self.after(0, self.draw_eq, duty)
                        self.after(0, self.audio_pct.set_text, f"Tiz: %{int(duty * 100)}")
                    self.kb.pwm_cycle(duty, period=0.012)

                elif sub == "Ritim + Parlaklık (Sese Göre)":
                    if peak <= SILENCE_FLOOR:
                        duty = 0.0
                    else:
                        avg = sum(short_hist) / max(1, len(short_hist))
                        ratio = (peak / avg) if avg > SILENCE_FLOOR else 1.0
                        vol_part = min(1.0, peak * (1.3 + sens * 1.9))
                        beat_boost = max(0.0, (ratio - 1.03) * 1.6)
                        duty = min(1.0, (vol_part * 0.65) + (beat_boost * 0.55)) * max_bright
                    if self.invert_music.get():
                        duty = max(0.0, max_bright - duty)
                    if do_ui:
                        last_ui_update = now
                        self.after(0, self.draw_eq, duty)
                        self.after(0, self.audio_pct.set_text, f"Parlaklık: %{int(duty * 100)}")
                    self.kb.pwm_cycle(duty, period=0.015)

                elif sub == "Saf Ritim (Sesten Bağımsız)":
                    avg = sum(short_hist) / max(1, len(short_hist))
                    ratio = (peak / avg) if avg > SILENCE_FLOOR else 0.0
                    trigger_ratio = 1.45 - (sens * 0.50)
                    if peak > SILENCE_FLOOR and (ratio >= trigger_ratio or delta > 0.08) and now >= beat_cooldown:
                        beat_until = now + 0.035
                        beat_cooldown = now + 0.045
                    hit = (now < beat_until)
                    if do_ui:
                        last_ui_update = now
                        bar_val = min(1.0, max(0.08, (ratio - 0.7) / 0.8)) if peak > SILENCE_FLOOR else 0.05
                        self.after(0, self.draw_eq, 1.0 if hit else bar_val * 0.5)
                        self.after(0, self.audio_pct.set_text, "● ANLIK VURUŞ!" if hit else "Dinleniyor...")
                    if self.invert_music.get(): hit = not hit
                    self.kb.set_led(hit); time.sleep(0.005)

                elif sub == "Canlı Dalga (Müzik Nefesi)":
                    min_p, max_p = min(long_hist), max(long_hist)
                    span = max(0.0005, max_p - min_p)
                    norm = max(0.0, min(1.0, (peak - min_p) / span)) if peak > SILENCE_FLOOR else 0.0
                    duty = min(1.0, norm * (0.5 + sens)) * max_bright
                    if self.invert_music.get(): duty = max(0.0, max_bright - duty)
                    if do_ui:
                        last_ui_update = now
                        self.after(0, self.draw_eq, norm)
                        self.after(0, self.audio_pct.set_text, f"Dalga: %{int(norm * 100)}")
                    self.kb.pwm_cycle(duty, period=0.016)

                else:
                    if do_ui:
                        last_ui_update = now
                        self.after(0, self.draw_eq, peak)
                        self.after(0, self.audio_pct.set_text, f"Ses: %{int(peak * 100)}")
                    hit = peak >= sens
                    if self.invert_music.get(): hit = not hit
                    self.kb.set_led(hit); time.sleep(0.008)

            elif m == "Dinamik Efekt":
                eff = self.selected_effect

                if eff == "Sinematik Nefes (Ultra Akıcı Soft-PWM)":
                    # Fizyolojik yumuşak soluma eğrisi (parabolik sinüs)
                    raw_sin = (math.sin(wave_t) + 1.0) / 2.0
                    curve = math.pow(raw_sin, 2.2)
                    duty = max(0.03, curve) * max_bright
                    self.kb.pwm_cycle(duty, period=0.018)
                    wave_t += 0.075 * spd

                elif eff == "Kuzey Işıkları (Aurora Dalgalanma)":
                    # Çok katmanlı yumuşak sinüs akışı
                    s1 = math.sin(aurora_t)
                    s2 = math.sin(aurora_t * 1.7 + 1.2) * 0.4
                    s3 = math.cos(aurora_t * 0.6) * 0.3
                    val = (s1 + s2 + s3 + 1.7) / 3.4
                    duty = max(0.04, min(1.0, val)) * max_bright
                    self.kb.pwm_cycle(duty, period=0.018)
                    aurora_t += 0.065 * spd

                elif eff == "Neon Pulse & Fade (Seksi Kulüp)":
                    # Anında parlar, ipeksi şekilde süzülerek söner
                    self.kb.pwm_cycle(max_bright, period=0.04 / spd)
                    for step in range(18, 0, -1):
                        if self.mode != "Dinamik Efekt": break
                        decay = math.pow(step / 18.0, 2.5) * max_bright
                        self.kb.pwm_cycle(decay, period=0.016 / spd)
                    time.sleep(0.18 / spd)

                elif eff == "Ateş Böceği / Mum Işığı (Organik Akış)":
                    # Rüzgarda salınan gerçek mum titremesi
                    f1 = math.sin(flame_t * 4.2) * 0.25
                    f2 = math.sin(flame_t * 8.7) * 0.15
                    f3 = math.sin(flame_t * 1.1) * 0.35
                    base = 0.55 + f1 + f2 + f3
                    duty = max(0.10, min(1.0, base)) * max_bright
                    self.kb.pwm_cycle(duty, period=0.018)
                    flame_t += 0.11 * spd

                elif eff == "Sniper Nefesi (Odaklanma)":
                    # Yavaşça ciğer doldurma, zirvede duraksama, usulca bırakma
                    for step in range(1, 22):
                        if self.mode != "Dinamik Efekt": break
                        duty = math.pow(step / 22.0, 1.8) * max_bright
                        self.kb.pwm_cycle(duty, period=0.022 / spd)
                    self.kb.pwm_cycle(max_bright, period=0.65 / spd)
                    for step in range(22, 0, -1):
                        if self.mode != "Dinamik Efekt": break
                        duty = math.pow(step / 22.0, 2.0) * max_bright
                        self.kb.pwm_cycle(duty, period=0.020 / spd)
                    time.sleep(0.35 / spd)

                elif eff == "Yağmur Damlası (Yumuşak Parıltı)":
                    self.kb.pwm_cycle(0.04 * max_bright, period=random.uniform(0.12, 0.45) / spd)
                    for step in range(14, 0, -1):
                        if self.mode != "Dinamik Efekt": break
                        decay = math.pow(step / 14.0, 1.9) * max_bright
                        self.kb.pwm_cycle(decay, period=0.018 / spd)

                elif eff == "Süpernova (Yavaş Parlama + Patlama)":
                    # Yavaşça enerji toplar, tepeye vurur, ardından söner
                    for step in range(1, 26):
                        if self.mode != "Dinamik Efekt": break
                        duty = math.pow(step / 26.0, 3.0) * max_bright
                        self.kb.pwm_cycle(duty, period=0.022 / spd)
                    self.kb.set_led(True); time.sleep(0.12 / spd)
                    for step in range(16, 0, -1):
                        if self.mode != "Dinamik Efekt": break
                        duty = (step / 16.0) * max_bright
                        self.kb.pwm_cycle(duty, period=0.015 / spd)
                    time.sleep(0.30 / spd)

                elif eff == "Matrix Yağmuru (Dijital Damlama)":
                    self.kb.set_led(True); time.sleep(random.uniform(0.015, 0.04) / spd)
                    self.kb.pwm_cycle(0.20 * max_bright, period=random.uniform(0.02, 0.12) / spd)
                    self.kb.set_led(False); time.sleep(random.uniform(0.03, 0.15) / spd)

                elif eff == "Kalp Atışı (Derin Çift Vuruş)":
                    # Yumuşak sönümlemeli organik çift atım
                    for _ in range(2):
                        if self.mode != "Dinamik Efekt": break
                        self.kb.pwm_cycle(max_bright, period=0.06 / spd)
                        for step in range(6, 0, -1):
                            self.kb.pwm_cycle((step / 6.0) * max_bright, period=0.012 / spd)
                        time.sleep(0.08 / spd)
                    self.kb.pwm_cycle(0.03 * max_bright, period=0.52 / spd)

                elif eff == "F1 Start Işıkları (5 Kırmızı -> Sön)":
                    for _ in range(5):
                        if self.mode != "Dinamik Efekt": break
                        self.kb.set_led(True); time.sleep(0.16 / spd)
                        self.kb.set_led(False); time.sleep(0.60 / spd)
                    time.sleep(random.uniform(0.5, 1.4) / spd)
                    self.kb.set_led(True); time.sleep(1.0 / spd)
                    self.kb.set_led(False); time.sleep(0.7 / spd)

                elif eff == "C4 Bomba Sayacı (Hızlanan)":
                    self.kb.set_led(True); time.sleep(0.035)
                    self.kb.set_led(False); time.sleep(max(0.03, c4_delay / spd))
                    c4_delay *= 0.88
                    if c4_delay < 0.035:
                        for _ in range(8):
                            self.kb.set_led(True); time.sleep(0.022)
                            self.kb.set_led(False); time.sleep(0.022)
                        time.sleep(0.7); c4_delay = 0.60

                elif eff == "Şimşek Fırtınası (Doğal Çakma)":
                    self.kb.set_led(False); time.sleep(random.uniform(0.3, 1.6) / spd)
                    for _ in range(random.randint(1, 4)):
                        if self.mode != "Dinamik Efekt": break
                        self.kb.set_led(True); time.sleep(random.uniform(0.02, 0.05))
                        self.kb.set_led(False); time.sleep(random.uniform(0.025, 0.08))

                elif eff == "Turbo Devir (Akıcı Hızlanma)":
                    delays = [0.20, 0.15, 0.10, 0.06, 0.035, 0.025, 0.020, 0.025, 0.035, 0.06, 0.10, 0.15, 0.20]
                    d = delays[rev_phase % len(delays)] / spd
                    self.kb.pwm_cycle(max_bright, period=d)
                    rev_phase += 1

                elif eff == "Cyberpunk Glitch (Kısa Devre)":
                    st = random.choice([True, True, False])
                    if st:
                        self.kb.pwm_cycle(random.uniform(0.4, 1.0) * max_bright, period=random.uniform(0.02, 0.09) / spd)
                    else:
                        self.kb.set_led(False); time.sleep(random.uniform(0.02, 0.08) / spd)

                elif eff == "Polis Çakar (Agresif)":
                    for _ in range(3):
                        self.kb.set_led(True); time.sleep(0.035 / spd)
                        self.kb.set_led(False); time.sleep(0.035 / spd)
                    time.sleep(0.14 / spd)

                elif eff == "Minigun (Ağır Tarama + Soğuma)":
                    for _ in range(16):
                        if self.mode != "Dinamik Efekt": break
                        self.kb.set_led(True); time.sleep(0.022 / spd)
                        self.kb.set_led(False); time.sleep(0.022 / spd)
                    for step in range(10, 0, -1):
                        self.kb.pwm_cycle((step / 10.0) * max_bright, period=0.035 / spd)
                    time.sleep(0.50 / spd)

                elif eff == "Geiger Sayacı (Radyasyon)":
                    self.kb.set_led(True); time.sleep(0.018)
                    self.kb.set_led(False); time.sleep(random.expovariate(5.0 * spd))

                elif eff == "SOS (Mors Sinyali)":
                    for dt in [0.1, 0.1, 0.1, 0.32, 0.32, 0.32, 0.1, 0.1, 0.1]:
                        if self.mode != "Dinamik Efekt": break
                        self.kb.set_led(True); time.sleep(dt / spd)
                        self.kb.set_led(False); time.sleep(0.11 / spd)
                    time.sleep(0.65 / spd)

                elif eff in self.custom_patterns:
                    seq = self.custom_patterns[eff]
                    self.kb.set_led(bool(seq[step_idx % len(seq)]))
                    step_idx = (step_idx + 1) % len(seq); time.sleep(0.12 / spd)
        CoUninitialize()

if __name__ == "__main__":
    app = RampageStudioUltra()
    app.mainloop()