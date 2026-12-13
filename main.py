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
    "pink": {
        "bg": "#2a2226",
        "panel_bg": "#211a1d",
        "accent": "#df6288",
        "accent_hover": "#c45476",
        "entry_bg": "#35292f",
        "border": "#5c414d",
        "text": "#ffffff",
        "muted": "#9f8691",
        "hotkey": "#83c5e5",
        "status_off": "#f05656",
        "status_on": "#56f068",
    },
    "dark": {
        "bg": "#121417",
        "panel_bg": "#0e1013",
        "accent": "#4ea8de",
        "accent_hover": "#3a8ec2",
        "entry_bg": "#1a1d23",
        "border": "#2d343e",
        "text": "#ffffff",
        "muted": "#8b949e",
        "hotkey": "#79c0ff",
        "status_off": "#f05656",
        "status_on": "#56f068",
    },
    "light": {
        "bg": "#eef2f5",
        "panel_bg": "#dfe5ec",
        "accent": "#2563eb",
        "accent_hover": "#1d4ed8",
        "entry_bg": "#ffffff",
        "border": "#cbd5e1",
        "text": "#0f172a",
        "muted": "#475569",
        "hotkey": "#0284c7",
        "status_off": "#dc2626",
        "status_on": "#16a34a",
    },
}

LOCALES = {
    "RU": {
        "title": "Nekit Pixel Bot",
        "sec_capture": "1. ЗАХВАТ ЭКРАНА",
        "sec_control": "2. УПРАВЛЕНИЕ",
        "sec_timings": "3. ТАЙМИНГИ (СЕК)",
        "sec_profile": "4. ПРОФИЛЬ",
        "lbl_x": "X",
        "lbl_y": "Y",
        "lbl_hotkey": "Старт/Стоп",
        "lbl_reaction": "Реакция",
        "lbl_press": "Нажатие",
        "lbl_gcd": "ГКД",
        "lbl_safety": "Защита (мс)",
        "lbl_min": "Min",
        "lbl_max": "Max",
        "btn_load": "Загрузить",
        "btn_save": "Сохранить",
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
        "sec_profile": "4. PROFILE",
        "lbl_x": "X",
        "lbl_y": "Y",
        "lbl_hotkey": "Start/Stop",
        "lbl_reaction": "Reaction",
        "lbl_press": "Press",
        "lbl_gcd": "GCD",
        "lbl_safety": "Safety (ms)",
        "lbl_min": "Min",
        "lbl_max": "Max",
        "btn_load": "Load",
        "btn_save": "Save",
        "status_off": "BOT STOPPED",
        "status_on": "BOT ACTIVE",
        "wait_key": "[...]",
        "h_cap": "Pixel coordinates (X, Y) relative to the WoW client area.",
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
    "lang": "RU",
    "theme": "pink",
    "current_profile": "default",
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

            # r == 0 или r > len(KEYS_LIST) означает отсутствие валидного кода клавиши
            if r_val == 0 or r_val > len(KEYS_LIST):
                time.sleep(0.005)
                continue

            key_name = KEYS_MAP.get(r_val)
            if not key_name:
                time.sleep(0.005)
                continue

            r_lo = safe_float(r_min_entry.get(), 0.03)
            r_hi = safe_float(r_max_entry.get(), 0.07)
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
            p_lo = safe_float(p_min_entry.get(), 0.03)
            p_hi = safe_float(p_max_entry.get(), 0.06)
            if p_hi < p_lo:
                p_hi = p_lo
            time.sleep(max(0.005, random.uniform(p_lo, p_hi)))
            ReleaseKey(key_name)

            for m in reversed(m_list):
                ReleaseKey(m)

            g_lo = safe_float(g_min_entry.get(), 0.1)
            g_hi = safe_float(g_max_entry.get(), 0.2)
            if g_hi < g_lo:
                g_hi = g_lo
            safety_sec = max(0.0, safe_float(safety_entry.get(), 50.0) / 1000.0)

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
    hotkey_btn.config(text=l["wait_key"])

    def wait_for_key():
        event = keyboard.read_event(suppress=True)
        while event.event_type != "down":
            event = keyboard.read_event(suppress=True)
        key_name = event.name
        time.sleep(0.15)
        state["hotkey"] = key_name
        root.after(0, lambda: hotkey_btn.config(text=f"[{key_name.upper()}]"))
        root.after(0, apply_hotkey)

    threading.Thread(target=wait_for_key, daemon=True).start()


def set_entry_value(entry, val):
    entry.delete(0, tk.END)
    entry.insert(0, str(val))


def save_profile_dialog():
    os.makedirs(PROFILES_DIR, exist_ok=True)
    initial_file = f"{state['current_profile']}.json"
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
    set_entry_value(r_min_entry, cfg.get("r_min", "0.03"))
    set_entry_value(r_max_entry, cfg.get("r_max", "0.07"))
    set_entry_value(p_min_entry, cfg.get("p_min", "0.03"))
    set_entry_value(p_max_entry, cfg.get("p_max", "0.06"))
    set_entry_value(g_min_entry, cfg.get("g_min", "0.1"))
    set_entry_value(g_max_entry, cfg.get("g_max", "0.2"))
    set_entry_value(safety_entry, cfg.get("safety", "50"))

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
    if not name:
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
        profile_combo.set(files[0])
    else:
        profile_combo.set("")


def toggle_lang():
    state["lang"] = "EN" if state["lang"] == "RU" else "RU"
    apply_theme_and_lang()


def set_theme(theme_name):
    if theme_name in THEMES:
        state["theme"] = theme_name
        apply_theme_and_lang()


def apply_theme_and_lang():
    t = THEMES[state["theme"]]
    l = LOCALES[state["lang"]]

    root.title(l["title"])
    root.configure(bg=t["bg"])
    left_frame.configure(bg=t["bg"])
    right_frame.configure(bg=t["bg"])
    bottom_frame.configure(bg=t["panel_bg"])
    status_label.configure(bg=t["panel_bg"])
    lang_btn.configure(text=state["lang"], bg=t["entry_bg"], fg=t["text"], activebackground=t["border"])

    for lbl in section_labels:
        lbl.configure(bg=t["bg"], fg=t["accent"])
    for lbl in text_labels:
        lbl.configure(bg=t["bg"], fg=t["text"])
    for lbl in muted_labels:
        lbl.configure(bg=t["bg"], fg=t["muted"])
    for frm in bg_frames:
        frm.configure(bg=t["bg"])
    for brd in border_frames:
        brd.configure(bg=t["border"])
    for ent in all_entries:
        ent.configure(bg=t["bg"], fg=t["text"], insertbackground=t["text"])
    for h_btn in help_buttons:
        h_btn.configure(bg=t["bg"], fg=t["muted"], activebackground=t["bg"], activeforeground=t["accent"])

    hotkey_btn.configure(
        text=f"[{state['hotkey'].upper()}]",
        bg=t["bg"],
        fg=t["hotkey"],
        activebackground=t["bg"],
        activeforeground=t["accent"],
    )
    btn_load.configure(text=l["btn_load"], bg=t["entry_bg"], fg=t["text"], activebackground=t["border"])
    btn_save.configure(text=l["btn_save"], bg=t["accent"], fg="#ffffff", activebackground=t["accent_hover"])

    sec_capture_lbl.config(text=l["sec_capture"])
    sec_control_lbl.config(text=l["sec_control"])
    sec_timings_lbl.config(text=l["sec_timings"])
    sec_profile_lbl.config(text=l["sec_profile"])

    x_lbl.config(text=l["lbl_x"])
    y_lbl.config(text=l["lbl_y"])
    hk_lbl.config(text=l["lbl_hotkey"])
    react_lbl.config(text=l["lbl_reaction"])
    press_lbl.config(text=l["lbl_press"])
    gcd_lbl.config(text=l["lbl_gcd"])
    safety_lbl.config(text=l["lbl_safety"])

    r_min_sub.config(text=l["lbl_min"])
    r_max_sub.config(text=l["lbl_max"])
    p_min_sub.config(text=l["lbl_min"])
    p_max_sub.config(text=l["lbl_max"])
    g_min_sub.config(text=l["lbl_min"])
    g_max_sub.config(text=l["lbl_max"])

    tooltip_bar.configure(bg=t["entry_bg"], fg=t["muted"])
    credits_btn.configure(bg=t["bg"], fg=t["muted"], activebackground=t["bg"], activeforeground=t["text"])

    style.configure(
        "Bot.TCombobox",
        fieldbackground=t["entry_bg"],
        background=t["entry_bg"],
        foreground=t["text"],
        bordercolor=t["border"],
        arrowcolor=t["text"],
    )
    update_status_ui()


def show_tooltip(text):
    tooltip_var.set(text)


def create_box_entry(parent, default_val, width=7, justify="left"):
    brd = tk.Frame(parent, bg=THEMES["pink"]["border"], padx=1, pady=1)
    border_frames.append(brd)
    ent = tk.Entry(
        brd,
        width=width,
        bg=THEMES["pink"]["bg"],
        fg=THEMES["pink"]["text"],
        insertbackground=THEMES["pink"]["text"],
        borderwidth=0,
        font=("Arial", 10),
        justify=justify,
    )
    ent.insert(0, str(default_val))
    ent.pack(ipady=3, ipadx=4)
    all_entries.append(ent)
    return brd, ent


def create_help_btn(parent, hint_key):
    btn = tk.Button(
        parent,
        text="?",
        font=("Arial", 8, "bold"),
        width=2,
        borderwidth=0,
        cursor="hand2",
        command=lambda k=hint_key: show_tooltip(LOCALES[state["lang"]][k]),
    )
    help_buttons.append(btn)
    return btn


root = tk.Tk()
root.title("Nekit Pixel Bot")
root.geometry("640x560")
root.configure(bg=THEMES["pink"]["bg"])
root.resizable(False, False)

style = ttk.Style(root)
style.theme_use("clam")

section_labels = []
text_labels = []
muted_labels = []
bg_frames = []
border_frames = []
all_entries = []
help_buttons = []

left_frame = tk.Frame(root, bg=THEMES["pink"]["bg"])
left_frame.place(relx=0.03, rely=0.02, relwidth=0.45, relheight=0.86)

right_frame = tk.Frame(root, bg=THEMES["pink"]["bg"])
right_frame.place(relx=0.52, rely=0.02, relwidth=0.45, relheight=0.86)

bottom_frame = tk.Frame(root, bg=THEMES["pink"]["panel_bg"])
bottom_frame.place(relx=0, rely=0.88, relwidth=1.0, relheight=0.12)

# --- Верхняя строка левой панели: темы и язык ---
top_bar = tk.Frame(left_frame, bg=THEMES["pink"]["bg"])
top_bar.pack(fill=tk.X, pady=(6, 4))
bg_frames.append(top_bar)

for mode, dot_color in [("pink", "#df6288"), ("dark", "#4ea8de"), ("light", "#cbd5e1")]:
    dot = tk.Button(
        top_bar,
        text="●",
        font=("Arial", 12),
        fg=dot_color,
        bg=THEMES["pink"]["bg"],
        activebackground=THEMES["pink"]["bg"],
        activeforeground=dot_color,
        borderwidth=0,
        cursor="hand2",
        command=lambda m=mode: set_theme(m),
    )
    dot.pack(side=tk.LEFT, padx=(0, 4))
    help_buttons.append(dot)

lang_btn = tk.Button(
    top_bar,
    text="RU",
    font=("Arial", 8, "bold"),
    width=4,
    borderwidth=1,
    relief="solid",
    cursor="hand2",
    command=toggle_lang,
)
lang_btn.pack(side=tk.RIGHT)

# --- 1. ЗАХВАТ ЭКРАНА ---
cap_hdr = tk.Frame(left_frame, bg=THEMES["pink"]["bg"])
cap_hdr.pack(fill=tk.X, pady=(6, 4))
bg_frames.append(cap_hdr)
sec_capture_lbl = tk.Label(cap_hdr, text="1. ЗАХВАТ ЭКРАНА", font=("Arial", 10, "bold"))
sec_capture_lbl.pack(side=tk.LEFT)
section_labels.append(sec_capture_lbl)
create_help_btn(cap_hdr, "h_cap").pack(side=tk.RIGHT)

xy_row = tk.Frame(left_frame, bg=THEMES["pink"]["bg"])
xy_row.pack(fill=tk.X, pady=(0, 8))
bg_frames.append(xy_row)

x_lbl = tk.Label(xy_row, text="X", font=("Arial", 9))
x_lbl.pack(side=tk.LEFT)
muted_labels.append(x_lbl)
x_brd, x_entry = create_box_entry(xy_row, 1, width=6, justify="center")
x_brd.pack(side=tk.LEFT, padx=(4, 14))

y_lbl = tk.Label(xy_row, text="Y", font=("Arial", 9))
y_lbl.pack(side=tk.LEFT)
muted_labels.append(y_lbl)
y_brd, y_entry = create_box_entry(xy_row, 1, width=6, justify="center")
y_brd.pack(side=tk.LEFT, padx=(4, 0))

# --- 2. УПРАВЛЕНИЕ ---
ctrl_hdr = tk.Frame(left_frame, bg=THEMES["pink"]["bg"])
ctrl_hdr.pack(fill=tk.X, pady=(6, 4))
bg_frames.append(ctrl_hdr)
sec_control_lbl = tk.Label(ctrl_hdr, text="2. УПРАВЛЕНИЕ", font=("Arial", 10, "bold"))
sec_control_lbl.pack(side=tk.LEFT)
section_labels.append(sec_control_lbl)
create_help_btn(ctrl_hdr, "h_ctrl").pack(side=tk.RIGHT)

hk_row = tk.Frame(left_frame, bg=THEMES["pink"]["bg"])
hk_row.pack(fill=tk.X, pady=(0, 8))
bg_frames.append(hk_row)
hk_lbl = tk.Label(hk_row, text="Старт/Стоп", font=("Arial", 10))
hk_lbl.pack(side=tk.LEFT)
text_labels.append(hk_lbl)

hk_brd = tk.Frame(hk_row, bg=THEMES["pink"]["border"], padx=1, pady=1)
hk_brd.pack(side=tk.LEFT, padx=12)
border_frames.append(hk_brd)
hotkey_btn = tk.Button(
    hk_brd,
    text="[F6]",
    font=("Arial", 9, "bold"),
    width=8,
    borderwidth=0,
    cursor="hand2",
    command=record_hotkey,
)
hotkey_btn.pack(ipady=1)

# --- 4. ПРОФИЛЬ ---
sec_profile_lbl = tk.Label(left_frame, text="4. ПРОФИЛЬ", font=("Arial", 10, "bold"))
sec_profile_lbl.pack(anchor=tk.W, pady=(8, 4))
section_labels.append(sec_profile_lbl)

profile_combo = ttk.Combobox(left_frame, style="Bot.TCombobox", state="readonly")
profile_combo.pack(fill=tk.X, pady=(0, 6))
profile_combo.bind("<<ComboboxSelected>>", on_combo_select)

prof_btns = tk.Frame(left_frame, bg=THEMES["pink"]["bg"])
prof_btns.pack(fill=tk.X)
bg_frames.append(prof_btns)

btn_load = tk.Button(
    prof_btns,
    text="Загрузить",
    borderwidth=1,
    relief="solid",
    cursor="hand2",
    command=load_profile_dialog,
)
btn_load.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4), ipady=3)

btn_save = tk.Button(
    prof_btns,
    text="Сохранить",
    borderwidth=0,
    cursor="hand2",
    command=save_profile_dialog,
)
btn_save.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=4)

# --- ПРАВАЯ ПАНЕЛЬ: 3. ТАЙМИНГИ ---
tim_hdr = tk.Frame(right_frame, bg=THEMES["pink"]["bg"])
tim_hdr.pack(fill=tk.X, pady=(6, 6))
bg_frames.append(tim_hdr)
sec_timings_lbl = tk.Label(tim_hdr, text="3. ТАЙМИНГИ (СЕК)", font=("Arial", 10, "bold"))
sec_timings_lbl.pack(side=tk.LEFT)
section_labels.append(sec_timings_lbl)


def add_min_max_row(parent, title_lbl_ref, default_title, min_sub_ref, max_sub_ref, v_min, v_max, hint_key):
    hdr = tk.Frame(parent, bg=THEMES["pink"]["bg"])
    hdr.pack(fill=tk.X, pady=(4, 2))
    bg_frames.append(hdr)
    lbl = tk.Label(hdr, text=default_title, font=("Arial", 10))
    lbl.pack(side=tk.LEFT)
    text_labels.append(lbl)
    create_help_btn(hdr, hint_key).pack(side=tk.RIGHT)

    row = tk.Frame(parent, bg=THEMES["pink"]["bg"])
    row.pack(fill=tk.X, pady=(0, 6))
    bg_frames.append(row)

    s_min = tk.Label(row, text="Min", font=("Arial", 8))
    s_min.pack(side=tk.LEFT)
    muted_labels.append(s_min)
    b1, e1 = create_box_entry(row, v_min, width=6, justify="center")
    b1.pack(side=tk.LEFT, padx=(3, 10))

    s_max = tk.Label(row, text="Max", font=("Arial", 8))
    s_max.pack(side=tk.LEFT)
    muted_labels.append(s_max)
    b2, e2 = create_box_entry(row, v_max, width=6, justify="center")
    b2.pack(side=tk.LEFT, padx=(3, 0))

    return lbl, s_min, s_max, e1, e2


react_lbl = tk.Label(right_frame)
press_lbl = tk.Label(right_frame)
gcd_lbl = tk.Label(right_frame)
r_min_sub = tk.Label(right_frame)
r_max_sub = tk.Label(right_frame)
p_min_sub = tk.Label(right_frame)
p_max_sub = tk.Label(right_frame)
g_min_sub = tk.Label(right_frame)
g_max_sub = tk.Label(right_frame)

react_lbl, r_min_sub, r_max_sub, r_min_entry, r_max_entry = add_min_max_row(
    right_frame, None, "Реакция", None, None, "0.03", "0.07", "h_react"
)
press_lbl, p_min_sub, p_max_sub, p_min_entry, p_max_entry = add_min_max_row(
    right_frame, None, "Нажатие", None, None, "0.03", "0.06", "h_pr"
)
gcd_lbl, g_min_sub, g_max_sub, g_min_entry, g_max_entry = add_min_max_row(
    right_frame, None, "ГКД", None, None, "0.1", "0.2", "h_g"
)

sf_hdr = tk.Frame(right_frame, bg=THEMES["pink"]["bg"])
sf_hdr.pack(fill=tk.X, pady=(4, 2))
bg_frames.append(sf_hdr)
safety_lbl = tk.Label(sf_hdr, text="Защита (мс)", font=("Arial", 10))
safety_lbl.pack(side=tk.LEFT)
text_labels.append(safety_lbl)
create_help_btn(sf_hdr, "h_sf").pack(side=tk.RIGHT)

sf_row = tk.Frame(right_frame, bg=THEMES["pink"]["bg"])
sf_row.pack(fill=tk.X, pady=(0, 6))
bg_frames.append(sf_row)
sf_brd, safety_entry = create_box_entry(sf_row, "50", width=10, justify="center")
sf_brd.pack(side=tk.LEFT)

tooltip_var = tk.StringVar(value="")
tooltip_bar = tk.Label(
    right_frame,
    textvariable=tooltip_var,
    font=("Arial", 8),
    wraplength=275,
    justify="left",
    padx=6,
    pady=4,
)
tooltip_bar.pack(fill=tk.X, side=tk.BOTTOM, pady=(4, 0))

credits_btn = tk.Button(
    left_frame,
    text="Dev: omgcast",
    font=("Arial", 8),
    borderwidth=0,
    cursor="hand2",
    command=lambda: webbrowser.open("https://github.com/omgcast"),
)
credits_btn.pack(side=tk.BOTTOM, anchor=tk.W, pady=(0, 2))

# --- НИЖНЯЯ ПАНЕЛЬ ---
status_label = tk.Label(
    bottom_frame,
    text="BOT STOPPED",
    bg=THEMES["pink"]["panel_bg"],
    fg=THEMES["pink"]["status_off"],
    font=("Arial", 16, "bold"),
)
status_label.pack(expand=True)

refresh_profile_combo()
apply_theme_and_lang()
apply_hotkey()
threading.Thread(target=bot_loop, daemon=True).start()
root.mainloop()