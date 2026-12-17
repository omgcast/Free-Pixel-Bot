import tkinter as tk
from tkinter import filedialog, ttk
import webbrowser
import mss
import numpy as np
import time
import random
import threading
import keyboard
import ctypes
import json
import os

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

KEYS_LIST = [
    "1", "2", "3", "4", "5", "6", "7", "8", "9", "0",
    "q", "w", "e", "r", "t", "y", "u", "i", "o", "p",
    "a", "s", "d", "f", "g", "h", "j", "k", "l",
    "z", "x", "c", "v", "b", "n", "m",
    "f1", "f2", "f3", "f4", "f5", "f6", "f7", "f8", "f9",
    "-", "=", "`",
    "[", "]", ";", "'", ",", ".", "/", "\\", "f10", "f11", "f12"
]
KEYS_MAP = {i: v for i, v in enumerate(KEYS_LIST, 1)}

MODS_MAP = {
    1: "shift",
    2: "ctrl",
    3: "alt",
    4: ["shift", "ctrl"],
    5: ["shift", "alt"],
    6: ["ctrl", "alt"],
}

user32 = ctypes.WinDLL("user32", use_last_error=True)


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


def PressKey(key_name):
    try:
        keyboard.press(key_name)
    except Exception:
        pass


def ReleaseKey(key_name):
    try:
        keyboard.release(key_name)
    except Exception:
        pass


PROFILES_DIR = "profiles"

THEMES = {
    "dark": {
        "bg": "#0b0d10",
        "panel_bg": "#14171c",
        "card_border": "#262c36",
        "accent": "#1f6feb",
        "accent_hover": "#388bfd",
        "entry_bg": "#1a1e24",
        "border": "#30363d",
        "text": "#e6edf3",
        "muted": "#7d8590",
        "hotkey": "#79c0ff",
        "status_off": "#f85149",
        "status_on": "#3fb950",
    },
    "light": {
        "bg": "#eef2f6",
        "panel_bg": "#ffffff",
        "card_border": "#cbd5e1",
        "accent": "#2563eb",
        "accent_hover": "#1d4ed8",
        "entry_bg": "#ffffff",
        "border": "#cbd5e1",
        "text": "#0f172a",
        "muted": "#64748b",
        "hotkey": "#2563eb",
        "status_off": "#dc2626",
        "status_on": "#16a34a",
    },
    "pink": {
        "bg": "#181215",
        "panel_bg": "#231b1f",
        "card_border": "#4a353f",
        "accent": "#df6288",
        "accent_hover": "#c45476",
        "entry_bg": "#2e2328",
        "border": "#5c414d",
        "text": "#ffffff",
        "muted": "#a88b97",
        "hotkey": "#83c5e5",
        "status_off": "#f05656",
        "status_on": "#56f068",
    },
}

LOCALES = {
    "RU": {
        "title": "Nekit Pixel Bot",
        "sec_capture": "1. ЗАХВАТ ЭКРАНА",
        "sec_control": "2. УПРАВЛЕНИЕ",
        "sec_timings": "3. ТАЙМИНГИ (СЕК)",
        "lbl_hotkey": "HOTKEY",
        "lbl_reaction": "Реакция",
        "lbl_press": "Нажатие",
        "lbl_gcd": "ГКД",
        "lbl_safety": "Защита",
        "btn_save": "СОХРАНИТЬ КАК...",
        "status_off": "BOT STOPPED",
        "status_on": "BOT ACTIVE",
        "wait_key": "[...]",
        "h_cap": "Координаты пикселя (X, Y) относительно клиентской области окна WoW.",
        "h_ctrl": "Клавиша запуска и остановки цикла.",
        "h_react": "Задержка перед нажатием клавиши.",
        "h_pr": "Время удержания клавиши.",
        "h_g": "Пауза между срабатываниями (ГКД).",
        "h_sf": "Буфер защиты / компенсация пинга (мс).",
    },
    "EN": {
        "title": "Nekit Pixel Bot",
        "sec_capture": "1. SCREEN CAPTURE",
        "sec_control": "2. CONTROL",
        "sec_timings": "3. TIMINGS (SEC)",
        "lbl_hotkey": "HOTKEY",
        "lbl_reaction": "Reaction",
        "lbl_press": "Press",
        "lbl_gcd": "GCD",
        "lbl_safety": "Safety",
        "btn_save": "SAVE AS...",
        "status_off": "BOT STOPPED",
        "status_on": "BOT ACTIVE",
        "wait_key": "[...]",
        "h_cap": "X, Y coordinates relative to WoW window.",
        "h_ctrl": "Start/Stop toggle hotkey.",
        "h_react": "Delay before pressing the key.",
        "h_pr": "Key hold duration.",
        "h_g": "Pause between actions (GCD).",
        "h_sf": "Safety / ping buffer (ms).",
    },
}

state = {
    "running": False,
    "hotkey": "f6",
    "unlock_time": 0.0,
    "last_key": None,
    "lang": "EN",
    "theme": "dark",
    "current_profile": "Profile",
}


def get_wow_coords():
    try:
        hwnd = user32.GetForegroundWindow()
        length = user32.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return None
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        if "Warcraft" not in buf.value:
            return None
        pt = POINT(0, 0)
        user32.ClientToScreen(hwnd, ctypes.byref(pt))
        return pt.x, pt.y
    except Exception:
        return None


def safe_float(val, default):
    try:
        return float(str(val).replace(",", "."))
    except ValueError:
        return default


def safe_int(val, default):
    try:
        return int(float(str(val).replace(",", ".")))
    except ValueError:
        return default


def bot_loop():
    with mss.mss() as sct:
        while True:
            if not state["running"]:
                time.sleep(0.05)
                continue

            origin = get_wow_coords()
            if not origin:
                time.sleep(0.05)
                continue

            now = time.perf_counter()
            if now < state["unlock_time"]:
                time.sleep(0.005)
                continue

            try:
                dx = safe_int(x_entry.get(), 1)
                dy = safe_int(y_entry.get(), 1)
                abs_x = origin[0] + dx
                abs_y = origin[1] + dy
                mon = {"top": abs_y, "left": abs_x, "width": 1, "height": 1}
                img = np.array(sct.grab(mon))
                _, g, r = img[0, 0][:3]
            except Exception:
                time.sleep(0.005)
                continue

            r_val = int(r)
            g_val = int(g)

            if r_val == 0 or r_val > len(KEYS_LIST):
                time.sleep(0.005)
                continue

            key_name = KEYS_MAP.get(r_val)
            if not key_name:
                time.sleep(0.005)
                continue

            r_lo = safe_float(r_min_entry.get(), 0.14)
            r_hi = safe_float(r_max_entry.get(), 0.24)
            if r_hi < r_lo:
                r_hi = r_lo
            time.sleep(max(0.0, random.uniform(r_lo, r_hi)))

            if not state["running"]:
                continue

            mods = MODS_MAP.get(g_val, [])
            m_list = mods if isinstance(mods, list) else ([mods] if mods else [])

            for m in m_list:
                PressKey(m)

            PressKey(key_name)
            p_lo = safe_float(p_min_entry.get(), 0.06)
            p_hi = safe_float(p_max_entry.get(), 0.11)
            if p_hi < p_lo:
                p_hi = p_lo
            time.sleep(max(0.005, random.uniform(p_lo, p_hi)))
            ReleaseKey(key_name)

            for m in reversed(m_list):
                ReleaseKey(m)

            g_lo = safe_float(g_min_entry.get(), 0.65)
            g_hi = safe_float(g_max_entry.get(), 0.85)
            if g_hi < g_lo:
                g_hi = g_lo
            safety_sec = max(0.0, safe_float(safety_entry.get(), 75.0) / 1000.0)

            state["last_key"] = key_name
            state["unlock_time"] = time.perf_counter() + max(0.0, random.uniform(g_lo, g_hi)) + safety_sec


def update_status_ui():
    t = THEMES[state["theme"]]
    l = LOCALES[state["lang"]]
    if state["running"]:
        status_label.config(text=l["status_on"], fg=t["status_on"])
    else:
        status_label.config(text=l["status_off"], fg=t["status_off"])


def toggle_bot():
    state["running"] = not state["running"]
    state["last_key"] = None
    state["unlock_time"] = 0.0
    root.after(0, update_status_ui)


def apply_hotkey():
    keyboard.unhook_all()
    try:
        keyboard.add_hotkey(state["hotkey"], toggle_bot)
    except Exception:
        pass


def record_hotkey():
    l = LOCALES[state["lang"]]
    hotkey_btn.config(text=f"{l['lbl_hotkey']}: {l['wait_key']}")

    def wait_for_key():
        event = keyboard.read_event(suppress=True)
        while event.event_type != "down":
            event = keyboard.read_event(suppress=True)
        key_name = event.name
        time.sleep(0.15)
        state["hotkey"] = key_name
        root.after(0, lambda: hotkey_btn.config(text=f"{l['lbl_hotkey']}: [{key_name.upper()}]"))
        root.after(0, apply_hotkey)

    threading.Thread(target=wait_for_key, daemon=True).start()


def set_entry_value(entry, val):
    entry.delete(0, tk.END)
    entry.insert(0, str(val))


def save_profile_dialog():
    os.makedirs(PROFILES_DIR, exist_ok=True)
    initial_file = f"{state['current_profile']}.json" if state["current_profile"] != "Profile" else "profile.json"
    file_path = filedialog.asksaveasfilename(
        initialdir=PROFILES_DIR,
        initialfile=initial_file,
        defaultextension=".json",
        filetypes=[("Profile JSON", "*.json")],
    )
    if not file_path:
        return

    data = {
        "hotkey": state["hotkey"],
        "lang": state["lang"],
        "theme": state["theme"],
        "cfg": {
            "x": x_entry.get(),
            "y": y_entry.get(),
            "r_min": r_min_entry.get(),
            "r_max": r_max_entry.get(),
            "p_min": p_min_entry.get(),
            "p_max": p_max_entry.get(),
            "g_min": g_min_entry.get(),
            "g_max": g_max_entry.get(),
            "safety": safety_entry.get(),
        },
    }
    try:
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
        state["current_profile"] = os.path.splitext(os.path.basename(file_path))[0]
        refresh_profile_combo()
    except Exception:
        pass


def apply_profile_data(data, profile_name=None):
    state["hotkey"] = data.get("hotkey", "f6")
    state["lang"] = data.get("lang", state["lang"])
    state["theme"] = data.get("theme", state["theme"])
    if profile_name:
        state["current_profile"] = profile_name

    cfg = data.get("cfg", {})
    set_entry_value(x_entry, cfg.get("x", "1"))
    set_entry_value(y_entry, cfg.get("y", "1"))
    set_entry_value(r_min_entry, cfg.get("r_min", "0.14"))
    set_entry_value(r_max_entry, cfg.get("r_max", "0.24"))
    set_entry_value(p_min_entry, cfg.get("p_min", "0.06"))
    set_entry_value(p_max_entry, cfg.get("p_max", "0.11"))
    set_entry_value(g_min_entry, cfg.get("g_min", "0.65"))
    set_entry_value(g_max_entry, cfg.get("g_max", "0.85"))
    set_entry_value(safety_entry, cfg.get("safety", "75"))

    apply_hotkey()
    apply_theme_and_lang()


def load_profile_dialog():
    os.makedirs(PROFILES_DIR, exist_ok=True)
    file_path = filedialog.askopenfilename(
        initialdir=PROFILES_DIR,
        filetypes=[("Profile JSON", "*.json")],
    )
    if not file_path:
        return
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        name = os.path.splitext(os.path.basename(file_path))[0]
        apply_profile_data(data, name)
        refresh_profile_combo()
    except Exception:
        pass


def on_combo_select(event=None):
    name = profile_combo.get().strip()
    if not name or name == "Profile":
        return
    path = os.path.join(PROFILES_DIR, f"{name}.json")
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            apply_profile_data(data, name)
        except Exception:
            pass


def refresh_profile_combo():
    os.makedirs(PROFILES_DIR, exist_ok=True)
    files = sorted(
        os.path.splitext(f)[0]
        for f in os.listdir(PROFILES_DIR)
        if f.lower().endswith(".json")
    )
    profile_combo["values"] = files
    if state["current_profile"] in files:
        profile_combo.set(state["current_profile"])
    elif files:
        state["current_profile"] = files[0]
        profile_combo.set(files[0])
    else:
        state["current_profile"] = "Profile"
        profile_combo.set("Profile")


def toggle_lang():
    state["lang"] = "EN" if state["lang"] == "RU" else "RU"
    apply_theme_and_lang()


def set_theme(theme_name):
    if theme_name in THEMES:
        state["theme"] = theme_name
        apply_theme_and_lang()


tooltip_win = None
tooltip_frame = None
tooltip_lbl = None
_tooltip_after = None
_tooltip_hide_after = None


def init_tooltip():
    global tooltip_win, tooltip_frame, tooltip_lbl
    tooltip_win = tk.Toplevel(root)
    tooltip_win.withdraw()
    tooltip_win.overrideredirect(True)
    try:
        tooltip_win.attributes("-topmost", True)
    except Exception:
        pass

    tooltip_frame = tk.Frame(tooltip_win, highlightthickness=1)
    tooltip_frame.pack(fill=tk.BOTH, expand=True)

    tooltip_lbl = tk.Label(
        tooltip_frame,
        text="",
        font=("Arial", 8),
        wraplength=250,
        justify="left",
        padx=8,
        pady=5,
    )
    tooltip_lbl.pack(fill=tk.BOTH, expand=True)


def hide_tooltip():
    global _tooltip_after, _tooltip_hide_after
    if _tooltip_after:
        try:
            root.after_cancel(_tooltip_after)
        except Exception:
            pass
        _tooltip_after = None
    if _tooltip_hide_after:
        try:
            root.after_cancel(_tooltip_hide_after)
        except Exception:
            pass
        _tooltip_hide_after = None
    if tooltip_win:
        tooltip_win.withdraw()


def show_tooltip(text):
    global _tooltip_after, _tooltip_hide_after
    if not tooltip_win or not text:
        return
    if _tooltip_after:
        try:
            root.after_cancel(_tooltip_after)
        except Exception:
            pass
        _tooltip_after = None
    if _tooltip_hide_after:
        try:
            root.after_cancel(_tooltip_hide_after)
        except Exception:
            pass
        _tooltip_hide_after = None

    t = THEMES[state["theme"]]
    tooltip_frame.configure(bg=t["entry_bg"], highlightbackground=t["border"])
    tooltip_lbl.configure(
        text=text,
        bg=t["entry_bg"],
        fg=t["text"],
    )

    tooltip_win.update_idletasks()
    tw = max(60, tooltip_win.winfo_reqwidth())
    th = max(24, tooltip_win.winfo_reqheight())

    px = root.winfo_pointerx()
    py = root.winfo_pointery()
    sw = root.winfo_screenwidth()
    sh = root.winfo_screenheight()

    tx = px - tw // 2
    ty = py - th - 16

    tx = max(8, min(tx, sw - tw - 8))
    if ty < 8:
        ty = py + 20
        if ty + th > sh - 8:
            ty = max(8, sh - th - 8)

    tooltip_win.geometry(f"+{int(tx)}+{int(ty)}")
    tooltip_win.deiconify()
    tooltip_win.lift()

    _tooltip_after = root.after(3500, hide_tooltip)


def schedule_hide_tooltip():
    global _tooltip_hide_after
    if _tooltip_hide_after:
        try:
            root.after_cancel(_tooltip_hide_after)
        except Exception:
            pass
    _tooltip_hide_after = root.after(180, hide_tooltip)


def apply_theme_and_lang():
    t = THEMES[state["theme"]]
    l = LOCALES[state["lang"]]

    root.title(l["title"])
    root.configure(bg=t["bg"])
    card_frame.configure(bg=t["panel_bg"], highlightbackground=t["card_border"])
    content_frame.configure(bg=t["panel_bg"])
    bottom_frame.configure(bg=t["bg"])
    status_label.configure(bg=t["bg"])

    lang_btn.configure(
        text="RU" if state["lang"] == "EN" else "EN",
        bg=t["panel_bg"],
        fg=t["hotkey"],
        activebackground=t["panel_bg"],
        activeforeground=t["accent"],
    )

    dot_specs = [
        ("dark", "#14171c", "#8b949e"),
        ("light", "#ffffff", "#8b949e"),
        ("pink", "#df6288", "#8b949e"),
    ]
    for mode, fill_col, out_col in dot_specs:
        cv = theme_canvases[mode]
        cv.configure(bg=t["panel_bg"], highlightbackground=t["panel_bg"])
        cv.delete("all")
        is_active = (state["theme"] == mode)
        outline = t["text"] if is_active else out_col
        width = 2 if is_active else 1
        cv.create_oval(3, 3, 15, 15, fill=fill_col, outline=outline, width=width)

    for lbl in section_labels:
        lbl.configure(bg=t["panel_bg"], fg=t["hotkey"])
    for lbl in text_labels:
        lbl.configure(bg=t["panel_bg"], fg=t["text"])
    for lbl in muted_labels:
        lbl.configure(bg=t["panel_bg"], fg=t["muted"])
    for frm in bg_frames:
        frm.configure(bg=t["panel_bg"])
    for sep in separators:
        sep.configure(bg=t["card_border"])

    for wrap, box, ent, flbl in float_entries:
        wrap.configure(bg=t["panel_bg"])
        box.configure(bg=t["entry_bg"], highlightbackground=t["border"])
        ent.configure(bg=t["entry_bg"], fg=t["text"], insertbackground=t["text"])
        flbl.configure(bg=t["panel_bg"], fg=t["muted"])

    for h_btn in help_buttons:
        h_btn.configure(
            bg=t["panel_bg"],
            fg=t["muted"],
            activebackground=t["panel_bg"],
            activeforeground=t["hotkey"],
        )

    hotkey_brd.configure(bg=t["border"])
    hotkey_btn.configure(
        text=f"{l['lbl_hotkey']}: [{state['hotkey'].upper()}]",
        bg=t["entry_bg"],
        fg=t["hotkey"],
        activebackground=t["entry_bg"],
        activeforeground=t["accent"],
    )

    refresh_canvas.configure(bg=t["panel_bg"], highlightbackground=t["panel_bg"])
    draw_refresh_icon(t["hotkey"])

    btn_save.configure(
        text=f"💾  {l['btn_save']}",
        bg=t["accent"],
        fg="#ffffff",
        activebackground=t["accent_hover"],
    )

    sec_capture_lbl.config(text=l["sec_capture"])
    sec_control_lbl.config(text=l["sec_control"])
    sec_timings_lbl.config(text=l["sec_timings"])

    react_lbl.config(text=l["lbl_reaction"])
    press_lbl.config(text=l["lbl_press"])
    gcd_lbl.config(text=l["lbl_gcd"])
    safety_lbl.config(text=l["lbl_safety"])

    credits_btn.configure(
        bg=t["bg"],
        fg=t["muted"],
        activebackground=t["bg"],
        activeforeground=t["text"],
    )

    root.option_add("*TCombobox*Listbox.background", t["entry_bg"])
    root.option_add("*TCombobox*Listbox.foreground", t["text"])
    root.option_add("*TCombobox*Listbox.selectBackground", t["accent"])
    root.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")

    style.configure(
        "Bot.TCombobox",
        fieldbackground=t["entry_bg"],
        background=t["entry_bg"],
        foreground=t["text"],
        arrowcolor=t["text"],
        bordercolor=t["border"],
        lightcolor=t["entry_bg"],
        darkcolor=t["entry_bg"],
        selectbackground=t["entry_bg"],
        selectforeground=t["text"],
        padding=(8, 6),
    )
    style.map(
        "Bot.TCombobox",
        fieldbackground=[("readonly", t["entry_bg"]), ("disabled", t["entry_bg"])],
        foreground=[("readonly", t["text"]), ("disabled", t["muted"])],
        selectbackground=[("readonly", t["entry_bg"])],
        selectforeground=[("readonly", t["text"])],
        background=[("active", t["entry_bg"]), ("readonly", t["entry_bg"])],
        arrowcolor=[("active", t["accent"]), ("readonly", t["text"])],
        bordercolor=[("focus", t["accent"]), ("!focus", t["border"])],
        lightcolor=[("readonly", t["entry_bg"])],
        darkcolor=[("readonly", t["entry_bg"])],
    )

    update_status_ui()


def draw_refresh_icon(color):
    refresh_canvas.delete("all")
    refresh_canvas.create_arc(
        4, 4, 18, 18,
        start=45,
        extent=280,
        style=tk.ARC,
        outline=color,
        width=2,
    )
    refresh_canvas.create_polygon(
        16, 3, 20, 7, 14, 8,
        fill=color,
        outline=color,
    )


def create_float_entry(parent, float_label, default_val, width=6):
    wrap = tk.Frame(parent, bg=THEMES["dark"]["panel_bg"])

    box = tk.Frame(
        wrap,
        bg=THEMES["dark"]["entry_bg"],
        highlightthickness=1,
        highlightbackground=THEMES["dark"]["border"],
    )
    box.pack(fill=tk.BOTH, expand=True, pady=(10, 0))

    ent = tk.Entry(
        box,
        width=width,
        bg=THEMES["dark"]["entry_bg"],
        fg=THEMES["dark"]["text"],
        insertbackground=THEMES["dark"]["text"],
        borderwidth=0,
        highlightthickness=0,
        font=("Arial", 9),
        justify="left",
    )
    ent.insert(0, str(default_val))
    ent.pack(fill=tk.BOTH, expand=True, padx=8, pady=(5, 4))

    flbl = tk.Label(
        wrap,
        text=float_label,
        font=("Arial", 7),
        bg=THEMES["dark"]["panel_bg"],
        fg=THEMES["dark"]["muted"],
    )
    flbl.place(x=8, y=0)

    def on_focus_in(event=None):
        t = THEMES[state["theme"]]
        box.configure(highlightbackground=t["accent"])

    def on_focus_out(event=None):
        t = THEMES[state["theme"]]
        box.configure(highlightbackground=t["border"])

    ent.bind("<FocusIn>", on_focus_in)
    ent.bind("<FocusOut>", on_focus_out)

    box.lift()
    flbl.lift()
    float_entries.append((wrap, box, ent, flbl))
    return wrap, ent


def create_help_btn(parent, hint_key):
    btn = tk.Button(
        parent,
        text="?",
        font=("Arial", 8, "bold"),
        width=2,
        borderwidth=0,
        highlightthickness=0,
        cursor="hand2",
    )
    btn.configure(command=lambda k=hint_key: show_tooltip(LOCALES[state["lang"]][k]))
    btn.bind("<Enter>", lambda e, k=hint_key: show_tooltip(LOCALES[state["lang"]][k]))
    btn.bind("<Leave>", lambda e: schedule_hide_tooltip())
    help_buttons.append(btn)
    return btn


root = tk.Tk()
root.title("Nekit Pixel Bot")
root.geometry("390x680")
root.minsize(350, 620)
root.configure(bg=THEMES["dark"]["bg"])
root.resizable(True, True)

style = ttk.Style(root)
style.theme_use("clam")

section_labels = []
text_labels = []
muted_labels = []
bg_frames = []
separators = []
float_entries = []
help_buttons = []
theme_canvases = {}

card_frame = tk.Frame(
    root,
    bg=THEMES["dark"]["panel_bg"],
    highlightthickness=1,
    highlightbackground=THEMES["dark"]["card_border"],
)
card_frame.pack(fill=tk.BOTH, expand=True, padx=14, pady=(12, 4))

content_frame = tk.Frame(card_frame, bg=THEMES["dark"]["panel_bg"])
content_frame.pack(fill=tk.BOTH, expand=True, padx=18, pady=14)

top_bar = tk.Frame(content_frame, bg=THEMES["dark"]["panel_bg"])
top_bar.pack(fill=tk.X, pady=(0, 10))
bg_frames.append(top_bar)
top_bar.grid_columnconfigure(0, weight=1)

dots_frame = tk.Frame(top_bar, bg=THEMES["dark"]["panel_bg"])
dots_frame.grid(row=0, column=0, sticky="w")
bg_frames.append(dots_frame)

for mode in ("dark", "light", "pink"):
    cv = tk.Canvas(
        dots_frame,
        width=18,
        height=18,
        bg=THEMES["dark"]["panel_bg"],
        highlightthickness=0,
        cursor="hand2",
    )
    cv.pack(side=tk.LEFT, padx=(0, 5))
    cv.bind("<Button-1>", lambda e, m=mode: set_theme(m))
    theme_canvases[mode] = cv

lang_btn = tk.Button(
    top_bar,
    text="RU",
    font=("Arial", 9, "bold"),
    borderwidth=0,
    highlightthickness=0,
    cursor="hand2",
    command=toggle_lang,
)
lang_btn.grid(row=0, column=1, sticky="e")

prof_row = tk.Frame(content_frame, bg=THEMES["dark"]["panel_bg"])
prof_row.pack(fill=tk.X, pady=(0, 10))
bg_frames.append(prof_row)
prof_row.grid_columnconfigure(0, weight=1)

profile_combo = ttk.Combobox(prof_row, style="Bot.TCombobox", state="readonly", font=("Arial", 9))
profile_combo.grid(row=0, column=0, sticky="ew")
profile_combo.bind("<<ComboboxSelected>>", on_combo_select)

refresh_canvas = tk.Canvas(
    prof_row,
    width=24,
    height=24,
    bg=THEMES["dark"]["panel_bg"],
    highlightthickness=0,
    cursor="hand2",
)
refresh_canvas.grid(row=0, column=1, padx=(10, 0))
refresh_canvas.bind("<Button-1>", lambda e: refresh_profile_combo())

sep1 = tk.Frame(content_frame, height=1, bg=THEMES["dark"]["card_border"])
sep1.pack(fill=tk.X, pady=(0, 12))
separators.append(sep1)

cap_hdr = tk.Frame(content_frame, bg=THEMES["dark"]["panel_bg"])
cap_hdr.pack(fill=tk.X, pady=(0, 4))
bg_frames.append(cap_hdr)

sec_capture_lbl = tk.Label(cap_hdr, text="1. SCREEN CAPTURE", font=("Arial", 9, "bold"))
sec_capture_lbl.pack(side=tk.LEFT)
section_labels.append(sec_capture_lbl)
create_help_btn(cap_hdr, "h_cap").pack(side=tk.LEFT, padx=(6, 0))

xy_row = tk.Frame(content_frame, bg=THEMES["dark"]["panel_bg"])
xy_row.pack(fill=tk.X, pady=(0, 10))
bg_frames.append(xy_row)
xy_row.grid_columnconfigure(0, weight=1, uniform="xy")
xy_row.grid_columnconfigure(1, weight=1, uniform="xy")

x_wrap, x_entry = create_float_entry(xy_row, "X", "1", width=6)
x_wrap.grid(row=0, column=0, sticky="ew", padx=(0, 8))

y_wrap, y_entry = create_float_entry(xy_row, "Y", "1", width=6)
y_wrap.grid(row=0, column=1, sticky="ew", padx=(8, 0))

ctrl_hdr = tk.Frame(content_frame, bg=THEMES["dark"]["panel_bg"])
ctrl_hdr.pack(fill=tk.X, pady=(0, 6))
bg_frames.append(ctrl_hdr)

sec_control_lbl = tk.Label(ctrl_hdr, text="2. CONTROL", font=("Arial", 9, "bold"))
sec_control_lbl.pack(side=tk.LEFT)
section_labels.append(sec_control_lbl)
create_help_btn(ctrl_hdr, "h_ctrl").pack(side=tk.LEFT, padx=(6, 0))

hk_row = tk.Frame(content_frame, bg=THEMES["dark"]["panel_bg"])
hk_row.pack(fill=tk.X, pady=(0, 12))
bg_frames.append(hk_row)

hotkey_brd = tk.Frame(hk_row, bg=THEMES["dark"]["border"], padx=1, pady=1)
hotkey_brd.pack(side=tk.LEFT)

hotkey_btn = tk.Button(
    hotkey_brd,
    text="HOTKEY: [F6]",
    font=("Arial", 9, "bold"),
    padx=18,
    pady=5,
    borderwidth=0,
    highlightthickness=0,
    cursor="hand2",
    command=record_hotkey,
)
hotkey_btn.pack()

tim_hdr = tk.Frame(content_frame, bg=THEMES["dark"]["panel_bg"])
tim_hdr.pack(fill=tk.X, pady=(0, 6))
bg_frames.append(tim_hdr)

sec_timings_lbl = tk.Label(tim_hdr, text="3. TIMINGS (SEC)", font=("Arial", 9, "bold"))
sec_timings_lbl.pack(side=tk.LEFT)
section_labels.append(sec_timings_lbl)

timings_frame = tk.Frame(content_frame, bg=THEMES["dark"]["panel_bg"])
timings_frame.pack(fill=tk.X, pady=(0, 6))
bg_frames.append(timings_frame)
timings_frame.grid_columnconfigure(1, weight=1, uniform="tim")
timings_frame.grid_columnconfigure(2, weight=1, uniform="tim")


def add_timing_row(parent, row_idx, title_text, v_min, v_max, hint_key):
    lbl = tk.Label(parent, text=title_text, font=("Arial", 9), anchor="w")
    lbl.grid(row=row_idx, column=0, sticky="w", padx=(0, 6), pady=(0, 6))
    text_labels.append(lbl)

    b1, e1 = create_float_entry(parent, "Min", v_min, width=6)
    b1.grid(row=row_idx, column=1, sticky="ew", padx=(0, 6), pady=(0, 6))

    b2, e2 = create_float_entry(parent, "Max", v_max, width=6)
    b2.grid(row=row_idx, column=2, sticky="ew", padx=(0, 4), pady=(0, 6))

    h_btn = create_help_btn(parent, hint_key)
    h_btn.grid(row=row_idx, column=3, sticky="e", pady=(4, 6))
    return lbl, e1, e2


react_lbl, r_min_entry, r_max_entry = add_timing_row(
    timings_frame, 0, "Reaction", "0.14", "0.24", "h_react"
)
press_lbl, p_min_entry, p_max_entry = add_timing_row(
    timings_frame, 1, "Press", "0.06", "0.11", "h_pr"
)
gcd_lbl, g_min_entry, g_max_entry = add_timing_row(
    timings_frame, 2, "GCD", "0.65", "0.85", "h_g"
)

safety_lbl = tk.Label(timings_frame, text="Safety", font=("Arial", 9), anchor="w")
safety_lbl.grid(row=3, column=0, sticky="w", padx=(0, 6))
text_labels.append(safety_lbl)

sf_wrap, safety_entry = create_float_entry(timings_frame, "Safety", "75", width=10)
sf_wrap.grid(row=3, column=1, columnspan=2, sticky="ew", padx=(0, 4))

create_help_btn(timings_frame, "h_sf").grid(row=3, column=3, sticky="e", pady=(4, 0))

btn_save = tk.Button(
    content_frame,
    text="💾  SAVE AS...",
    font=("Arial", 9, "bold"),
    borderwidth=0,
    highlightthickness=0,
    cursor="hand2",
    pady=8,
    command=save_profile_dialog,
)
btn_save.pack(side=tk.BOTTOM, fill=tk.X, pady=(10, 0))

bottom_frame = tk.Frame(root, bg=THEMES["dark"]["bg"])
bottom_frame.pack(fill=tk.X, pady=(2, 8))

status_label = tk.Label(
    bottom_frame,
    text="BOT STOPPED",
    bg=THEMES["dark"]["bg"],
    fg=THEMES["dark"]["status_off"],
    font=("Arial", 14, "bold"),
)
status_label.pack(pady=(2, 4))

credits_btn = tk.Button(
    bottom_frame,
    text="Dev: omgcast",
    font=("Arial", 8),
    borderwidth=0,
    highlightthickness=0,
    cursor="hand2",
    command=lambda: webbrowser.open("https://github.com/omgcast"),
)
credits_btn.pack()

init_tooltip()
refresh_profile_combo()
apply_theme_and_lang()
apply_hotkey()
threading.Thread(target=bot_loop, daemon=True).start()
root.mainloop()