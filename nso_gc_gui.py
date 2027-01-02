"""
nso_gc_gui.py - Friendly Windows GUI for NSO GameCube Controller Bridge.
Built with standard-library tkinter (zero extra dependencies).
"""
import datetime
import os
import queue
import sys
import threading
import tkinter as tk
from tkinter import ttk
import webbrowser

import nso_gc_bridge as br
import driver_setup as ds
import tray_icon as ti

# Theme colors (GameCube Indigo + Dark Slate)
BG = "#1b1a26"
CARD = "#262436"
CARD_EDGE = "#3b3854"
ACCENT = "#7c65e0"
ACCENT_HOVER = "#927df0"
TEXT = "#f0eef8"
MUTED = "#a5a0bf"
GREEN = "#39d98a"
AMBER = "#f5c542"
RED = "#ff5c6c"
CSTICK_Y = "#f5d02a"
BTN_A_ON = "#22cc66"
BTN_B_ON = "#e63946"


def _asset_path(rel):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)


class ControllerCanvas(tk.Canvas):
    """Live visual input monitor for sticks, analog triggers, buttons, and D-pad."""

    def __init__(self, parent, **kw):
        super().__init__(parent, width=540, height=205, bg=CARD, highlightthickness=1,
                         highlightbackground=CARD_EDGE, **kw)
        self._state = (0, 0, 0, 0, 0, 0, 0)
        self._deadzone = 0.05
        self._connected = False
        self._build()

    def _build(self):
        # Left & Right Trigger Bars
        self.create_text(88, 18, text="L TRIGGER", fill=MUTED, font=("Segoe UI", 8, "bold"))
        self.create_rectangle(24, 28, 134, 44, fill="#171622", outline=CARD_EDGE, width=1)
        self.lt_bar = self.create_rectangle(25, 29, 25, 43, fill=ACCENT, outline="")
        self.lt_txt = self.create_text(140, 36, text="0", fill=MUTED, font=("Consolas", 8), anchor="w")

        self.create_text(460, 18, text="R TRIGGER", fill=MUTED, font=("Segoe UI", 8, "bold"))
        self.create_rectangle(406, 28, 516, 44, fill="#171622", outline=CARD_EDGE, width=1)
        self.rt_bar = self.create_rectangle(407, 29, 407, 43, fill=ACCENT, outline="")
        self.rt_txt = self.create_text(400, 36, text="0", fill=MUTED, font=("Consolas", 8), anchor="e")

        # Shoulder / Center indicators (clear gap from trigger readouts)
        self.btn_items = {}
        self.btn_items[br.X_LB] = self._pill(184, 28, 220, 44, "ZL")
        self.btn_items[br.X_BACK] = self._pill(226, 28, 262, 44, "CAP")
        self.btn_items[br.X_GUIDE] = self._pill(268, 28, 314, 44, "HOME")
        self.btn_items[br.X_RB] = self._pill(320, 28, 356, 44, "Z")

        # Left Analog Stick (octagonal gate style)
        self.lx_c, self.ly_c, self.stick_r = 92, 118, 46
        self.create_oval(self.lx_c - 50, self.ly_c - 50, self.lx_c + 50, self.ly_c + 50,
                         fill="#171622", outline=CARD_EDGE, width=2)
        self.l_dz = self.create_oval(self.lx_c - 6, self.ly_c - 6, self.lx_c + 6, self.ly_c + 6,
                                     outline="#464266", dash=(2, 2))
        self.create_line(self.lx_c - 46, self.ly_c, self.lx_c + 46, self.ly_c, fill="#2e2c44")
        self.create_line(self.lx_c, self.ly_c - 46, self.lx_c, self.ly_c + 46, fill="#2e2c44")
        self.l_dot = self.create_oval(self.lx_c - 10, self.ly_c - 10, self.lx_c + 10, self.ly_c + 10,
                                      fill="#d8d5e8", outline="#000", width=1)
        self.create_text(self.lx_c, 182, text="CONTROL STICK", fill=MUTED, font=("Segoe UI", 8, "bold"))

        # D-Pad
        dx, dy = 198, 122
        self.btn_items[br.X_UP] = self._pill(dx - 12, dy - 34, dx + 12, dy - 12, "▲")
        self.btn_items[br.X_DOWN] = self._pill(dx - 12, dy + 12, dx + 12, dy + 34, "▼")
        self.btn_items[br.X_LEFT] = self._pill(dx - 34, dy - 12, dx - 12, dy + 12, "◄")
        self.btn_items[br.X_RIGHT] = self._pill(dx + 12, dy - 12, dx + 34, dy + 12, "►")
        self.create_rectangle(dx - 12, dy - 12, dx + 12, dy + 12, fill="#1e1c2b", outline=CARD_EDGE)
        self.create_text(dx, 182, text="D-PAD", fill=MUTED, font=("Segoe UI", 8, "bold"))

        # Center Start & C button
        self.btn_items[br.X_START] = self._circle_btn(270, 108, 14, "ST")
        self.btn_items[br.X_RTHUMB] = self._circle_btn(270, 146, 12, "C")

        # Face Buttons (GameCube layout: big A, B bottom-left, X right, Y top)
        self.btn_items[br.X_A] = self._circle_btn(342, 118, 19, "A", BTN_A_ON)
        self.btn_items[br.X_B] = self._circle_btn(310, 142, 13, "B", BTN_B_ON)
        self.btn_items[br.X_Y] = self._circle_btn(336, 84, 12, "Y", "#cfcce0")
        self.btn_items[br.X_X] = self._circle_btn(374, 112, 12, "X", "#cfcce0")
        self.create_text(342, 182, text="FACE BUTTONS", fill=MUTED, font=("Segoe UI", 8, "bold"))

        # Right C-Stick (yellow)
        self.rx_c, self.ry_c = 452, 118
        self.create_oval(self.rx_c - 44, self.ry_c - 44, self.rx_c + 44, self.ry_c + 44,
                         fill="#171622", outline=CARD_EDGE, width=2)
        self.r_dz = self.create_oval(self.rx_c - 6, self.ry_c - 6, self.rx_c + 6, self.ry_c + 6,
                                     outline="#464266", dash=(2, 2))
        self.create_line(self.rx_c - 40, self.ry_c, self.rx_c + 40, self.ry_c, fill="#2e2c44")
        self.create_line(self.rx_c, self.ry_c - 40, self.rx_c, self.ry_c + 40, fill="#2e2c44")
        self.r_dot = self.create_oval(self.rx_c - 9, self.ry_c - 9, self.rx_c + 9, self.ry_c + 9,
                                      fill=CSTICK_Y, outline="#000", width=1)
        self.create_text(self.rx_c, 182, text="C-STICK", fill=MUTED, font=("Segoe UI", 8, "bold"))

    def _pill(self, x0, y0, x1, y1, label):
        r = self.create_rectangle(x0, y0, x1, y1, fill="#171622", outline=CARD_EDGE, width=1)
        t = self.create_text((x0 + x1) / 2, (y0 + y1) / 2, text=label, fill=MUTED, font=("Segoe UI", 7, "bold"))
        return (r, t, ACCENT)

    def _circle_btn(self, cx, cy, rad, label, active_color=ACCENT):
        r = self.create_oval(cx - rad, cy - rad, cx + rad, cy + rad, fill="#171622", outline=CARD_EDGE, width=2)
        t = self.create_text(cx, cy, text=label, fill=MUTED, font=("Segoe UI", 9 if rad >= 16 else 7, "bold"))
        return (r, t, active_color)

    def update_state(self, vals, deadzone=0.05, connected=True):
        self._state = vals
        self._deadzone = deadzone
        self._connected = connected
        b, lt, rt, lx, ly, rx, ry = vals

        # Update deadzone ring sizes
        dz_lr = max(3, int(46 * deadzone))
        self.coords(self.l_dz, self.lx_c - dz_lr, self.ly_c - dz_lr, self.lx_c + dz_lr, self.ly_c + dz_lr)
        dz_rr = max(3, int(40 * deadzone))
        self.coords(self.r_dz, self.rx_c - dz_rr, self.ry_c - dz_rr, self.rx_c + dz_rr, self.ry_c + dz_rr)

        # Analog trigger bars
        lw = int(108 * (lt / 255.0))
        self.coords(self.lt_bar, 25, 29, 25 + lw, 43)
        self.itemconfig(self.lt_bar, fill=AMBER if lt >= 255 else ACCENT)
        self.itemconfig(self.lt_txt, text=f"{lt}" + ("!" if lt >= 255 else ""), fill=AMBER if lt >= 255 else MUTED)

        rw = int(108 * (rt / 255.0))
        self.coords(self.rt_bar, 407, 29, 407 + rw, 43)
        self.itemconfig(self.rt_bar, fill=AMBER if rt >= 255 else ACCENT)
        self.itemconfig(self.rt_txt, text=f"{rt}" + ("!" if rt >= 255 else ""), fill=AMBER if rt >= 255 else MUTED)

        # Left stick position (Y inverted for screen coords)
        ldx = (lx / 32767.0) * 38
        ldy = -(ly / 32767.0) * 38
        self.coords(self.l_dot, self.lx_c + ldx - 10, self.ly_c + ldy - 10,
                    self.lx_c + ldx + 10, self.ly_c + ldy + 10)
        self.itemconfig(self.l_dot, fill="#ffffff" if connected else "#88859b")

        # Right C-stick position
        rdx = (rx / 32767.0) * 33
        rdy = -(ry / 32767.0) * 33
        self.coords(self.r_dot, self.rx_c + rdx - 9, self.ry_c + rdy - 9,
                    self.rx_c + rdx + 9, self.ry_c + rdy + 9)
        self.itemconfig(self.r_dot, fill=CSTICK_Y if connected else "#8f7e34")

        # Buttons
        for mask, (shape, txt, active_col) in self.btn_items.items():
            on = bool(b & mask)
            self.itemconfig(shape, fill=active_col if on else "#171622",
                            outline="#ffffff" if on else CARD_EDGE)
            txt_col = "#111118" if on and active_col in (BTN_A_ON, "#cfcce0", AMBER) else ("#ffffff" if on else MUTED)
            self.itemconfig(txt, fill=txt_col)


class BridgeApp:
    def __init__(self, root):
        self.root = root
        self.root.title(f"NSO GameCube Controller Bridge v{br.__version__}")
        self.root.configure(bg=BG)
        self.root.geometry("820x695")
        self.root.minsize(780, 620)

        ico = _asset_path(os.path.join("assets", "app.ico"))
        if os.path.exists(ico):
            try:
                self.root.iconbitmap(ico)
            except Exception:
                pass

        self.ui_queue = queue.Queue()
        self.stop_event = threading.Event()
        self.worker = None
        self.rumble_test_flag = threading.Event()
        self.running = False
        self.connected = False

        # Live settings
        self.player_var = tk.IntVar(value=1)
        self.deadzone_var = tk.DoubleVar(value=0.05)
        self.rumble_var = tk.BooleanVar(value=True)
        self.minimal_var = tk.BooleanVar(value=False)
        self.tray_mode_var = tk.BooleanVar(value=True)
        self._tray_hint_shown = False
        self._closing = False
        self.tray = None

        self._style_ttk()
        self._build_ui()
        self._init_tray(ico)
        self._poll_queue()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.bind("<Unmap>", self._on_unmap)
        self._log(f"Ready. NSO GameCube Controller Bridge v{br.__version__}")
        self._log("Click 'Start Bridge' after plugging in your controller over USB-C.")
        self._check_setup_banner()
        # Auto-start bridge thread gently so users just launch & play
        self.root.after(250, self.start_bridge)

    def _style_ttk(self):
        s = ttk.Style()
        try:
            s.theme_use("clam")
        except Exception:
            pass
        s.configure("GC.Horizontal.TScale", background=CARD, troughcolor="#171622",
                    bordercolor=CARD_EDGE, lightcolor=ACCENT, darkcolor=ACCENT)

    def _build_ui(self):
        # Header
        hdr = tk.Frame(self.root, bg="#14131d", padx=16, pady=12)
        hdr.pack(fill="x")

        title_col = tk.Frame(hdr, bg="#14131d")
        title_col.pack(side="left", fill="x", expand=True)
        tk.Label(title_col, text="NSO GameCube Controller Bridge",
                 bg="#14131d", fg=TEXT, font=("Segoe UI", 14, "bold")).pack(anchor="w")
        tk.Label(title_col, text=f"v{br.__version__}  •  USB-C → Virtual Xbox 360 (XInput) with Rumble & Analog Triggers",
                 bg="#14131d", fg=MUTED, font=("Segoe UI", 8)).pack(anchor="w", pady=(1, 0))

        self.status_pill = tk.Label(hdr, text="● Stopped", bg="#2d2940", fg=MUTED,
                                    font=("Segoe UI", 9, "bold"), padx=10, pady=4)
        self.status_pill.pack(side="right", pady=4)

        tk.Frame(self.root, bg=ACCENT, height=2).pack(fill="x")

        wrap = tk.Frame(self.root, bg=BG, padx=16, pady=12)
        wrap.pack(fill="both", expand=True)

        # Subtle one-time setup banner (shown only if ViGEmBus is missing)
        self.setup_banner = tk.Frame(wrap, bg="#352a16", highlightbackground=AMBER, highlightthickness=1, padx=12, pady=6)
        tk.Label(self.setup_banner, text="First-time setup needed: ViGEmBus driver is not installed yet.",
                 bg="#352a16", fg=AMBER, font=("Segoe UI", 9, "bold")).pack(side="left")
        tk.Button(self.setup_banner, text="One-Click Setup", command=self.open_setup,
                  bg=AMBER, fg="#171622", relief="flat", bd=0,
                  font=("Segoe UI", 8, "bold"), padx=10, pady=3, cursor="hand2").pack(side="right")

        # Live input monitor (centered inside card so canvas keeps clean proportions at any DPI)
        mon_wrap = tk.Frame(wrap, bg=CARD, highlightbackground=CARD_EDGE, highlightthickness=1)
        mon_wrap.pack(fill="x", pady=(0, 10))
        self.monitor = ControllerCanvas(mon_wrap)
        self.monitor.configure(highlightthickness=0)
        self.monitor.pack(anchor="center", padx=6, pady=4)

        # Controls card
        ctrl = tk.Frame(wrap, bg=CARD, highlightbackground=CARD_EDGE, highlightthickness=1, padx=14, pady=10)
        ctrl.pack(fill="x", pady=(0, 10))

        # Row 1: Action buttons
        r1 = tk.Frame(ctrl, bg=CARD)
        r1.pack(fill="x", pady=(0, 10))
        self.btn_toggle = tk.Button(r1, text="Start Bridge", command=self.toggle_bridge,
                                    bg=ACCENT, fg="#ffffff", activebackground=ACCENT_HOVER,
                                    activeforeground="#ffffff", relief="flat", bd=0,
                                    font=("Segoe UI", 10, "bold"), padx=18, pady=7, cursor="hand2")
        self.btn_toggle.pack(side="left")

        self.btn_test = tk.Button(r1, text="Test Rumble", command=self.test_rumble,
                                  bg="#34314a", fg=TEXT, activebackground="#454161",
                                  activeforeground=TEXT, relief="flat", bd=0,
                                  font=("Segoe UI", 9, "bold"), padx=12, pady=7, cursor="hand2")
        self.btn_test.pack(side="left", padx=(8, 0))

        tk.Button(r1, text="Setup Guide", command=self.open_setup,
                  bg="#34314a", fg=TEXT, activebackground="#454161",
                  activeforeground=TEXT, relief="flat", bd=0,
                  font=("Segoe UI", 9), padx=12, pady=7, cursor="hand2").pack(side="right")
        tk.Button(r1, text="Scan Devices", command=self.scan_devices,
                  bg="#34314a", fg=TEXT, activebackground="#454161",
                  activeforeground=TEXT, relief="flat", bd=0,
                  font=("Segoe UI", 9), padx=12, pady=7, cursor="hand2").pack(side="right", padx=(0, 6))
        if ti.is_supported():
            tk.Button(r1, text="To Tray", command=self.hide_to_tray,
                      bg="#34314a", fg=TEXT, activebackground="#454161",
                      activeforeground=TEXT, relief="flat", bd=0,
                      font=("Segoe UI", 9), padx=10, pady=7, cursor="hand2").pack(side="right", padx=(0, 6))

        # Row 2: Settings
        r2 = tk.Frame(ctrl, bg=CARD)
        r2.pack(fill="x")

        tk.Label(r2, text="Player LED:", bg=CARD, fg=MUTED, font=("Segoe UI", 9)).pack(side="left")
        for p in (1, 2, 3, 4):
            tk.Radiobutton(r2, text=str(p), variable=self.player_var, value=p,
                           bg=CARD, fg=TEXT, selectcolor="#171622", activebackground=CARD,
                           activeforeground=TEXT, font=("Segoe UI", 9, "bold")).pack(side="left", padx=(2, 2))

        tk.Label(r2, text="Deadzone:", bg=CARD, fg=MUTED, font=("Segoe UI", 9)).pack(side="left", padx=(14, 0))
        self.dz_label = tk.Label(r2, text="5%", bg=CARD, fg=TEXT, width=4, font=("Consolas", 9, "bold"))
        self.dz_scale = ttk.Scale(r2, from_=0.0, to=0.30, orient="horizontal", length=110,
                                  variable=self.deadzone_var, style="GC.Horizontal.TScale",
                                  command=lambda _v: self.dz_label.config(text=f"{int(round(self.deadzone_var.get()*100))}%"))
        self.dz_scale.pack(side="left", padx=(6, 2))
        self.dz_label.pack(side="left")

        tk.Checkbutton(r2, text="Rumble", variable=self.rumble_var,
                       bg=CARD, fg=TEXT, selectcolor="#171622", activebackground=CARD,
                       activeforeground=TEXT, font=("Segoe UI", 9)).pack(side="right")
        tk.Checkbutton(r2, text="Minimal init", variable=self.minimal_var,
                       bg=CARD, fg=MUTED, selectcolor="#171622", activebackground=CARD,
                       activeforeground=TEXT, font=("Segoe UI", 8)).pack(side="right", padx=(0, 10))

        # Activity Log
        log_hdr = tk.Frame(wrap, bg=BG)
        log_hdr.pack(fill="x", pady=(0, 4))
        tk.Label(log_hdr, text="ACTIVITY LOG", bg=BG, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(side="left")
        tk.Button(log_hdr, text="Copy Log", command=self.copy_log,
                  bg="#2d2940", fg=MUTED, activebackground="#3e3957", activeforeground=TEXT,
                  relief="flat", bd=0, font=("Segoe UI", 8), padx=8, pady=2, cursor="hand2").pack(side="right")
        tk.Button(log_hdr, text="Clear", command=lambda: self.log_box.delete("1.0", "end"),
                  bg="#2d2940", fg=MUTED, activebackground="#3e3957", activeforeground=TEXT,
                  relief="flat", bd=0, font=("Segoe UI", 8), padx=8, pady=2, cursor="hand2").pack(side="right", padx=(0, 4))

        log_frame = tk.Frame(wrap, bg=CARD_EDGE, padx=1, pady=1)
        log_frame.pack(fill="both", expand=True)
        self.log_box = tk.Text(log_frame, bg="#14131d", fg="#cfcadf", font=("Consolas", 8),
                               relief="flat", wrap="word", padx=8, pady=6, height=9,
                               insertbackground=TEXT)
        sb = tk.Scrollbar(log_frame, command=self.log_box.yview)
        self.log_box.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.log_box.pack(side="left", fill="both", expand=True)

        # Footer
        ftr = tk.Frame(self.root, bg="#14131d", padx=16, pady=6)
        ftr.pack(fill="x")
        tk.Label(ftr, text="Wired USB only • Unofficial tool, not affiliated with Nintendo",
                 bg="#14131d", fg=MUTED, font=("Segoe UI", 8)).pack(side="left")
        if ti.is_supported():
            tk.Checkbutton(ftr, text="Minimize/close to tray", variable=self.tray_mode_var,
                           bg="#14131d", fg=MUTED, selectcolor="#171622", activebackground="#14131d",
                           activeforeground=TEXT, font=("Segoe UI", 8)).pack(side="left", padx=(14, 0))
        link = tk.Label(ftr, text="nickeydiorio.com", bg="#14131d", fg="#9a86f2",
                        font=("Segoe UI", 8, "underline"), cursor="hand2")
        link.pack(side="right")
        link.bind("<Button-1>", lambda _e: webbrowser.open("https://nickeydiorio.com"))

    def _init_tray(self, icon_path):
        if not ti.is_supported():
            return
        self.tray = ti.TrayIcon(
            icon_path=icon_path,
            tooltip=f"NSO GameCube Bridge v{br.__version__} - Stopped",
            on_restore=lambda: self.root.after(0, self.restore_from_tray),
            on_toggle_bridge=lambda: self.root.after(0, self.toggle_bridge),
            on_exit=lambda: self.root.after(0, self._force_quit),
        )
        if not self.tray.start():
            self.tray = None

    def _on_unmap(self, event):
        if event.widget is not self.root or self._closing or not self.tray:
            return
        if not self.tray_mode_var.get():
            return
        if self.root.state() == "iconic":
            self.root.after(10, self._hide_if_iconic)

    def _hide_if_iconic(self):
        if not self._closing and self.tray and self.tray_mode_var.get() and self.root.state() == "iconic":
            self.hide_to_tray()

    def hide_to_tray(self):
        if self._closing or not self.tray:
            return
        self.root.withdraw()
        if not self._tray_hint_shown:
            self._tray_hint_shown = True
            self.tray.show_balloon(
                "NSO GameCube Controller Bridge",
                "Still running in the system tray (^). Click the icon to reopen, or right-click to Exit.",
            )

    def restore_from_tray(self):
        if self._closing:
            return
        self.root.deiconify()
        self.root.state("normal")
        self.root.lift()
        self.root.focus_force()

    def _set_status(self, text, color=MUTED):
        self.status_pill.config(text=f"● {text}", fg=color)
        if self.tray:
            self.tray.set_tooltip(f"NSO GameCube Bridge - {text}")

    def _log(self, msg):
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        self.log_box.insert("end", f"[{ts}] {msg}\n")
        self.log_box.see("end")

    def _poll_queue(self):
        latest_state = None
        while True:
            try:
                kind, payload = self.ui_queue.get_nowait()
            except queue.Empty:
                break
            if kind == "log":
                self._log(payload)
            elif kind == "status":
                txt, col, is_conn = payload
                self.connected = is_conn
                self._set_status(txt, col)
            elif kind == "state":
                latest_state = payload
            elif kind == "stopped":
                self.running = False
                self.connected = False
                if self.tray:
                    self.tray.set_running(False)
                self.btn_toggle.config(text="Start Bridge", bg=ACCENT)
                self._set_status("Stopped", MUTED)
                self.monitor.update_state((0, 0, 0, 0, 0, 0, 0), self.deadzone_var.get(), False)
        if latest_state is not None:
            self.monitor.update_state(latest_state, self.deadzone_var.get(), self.connected)
        self.root.after(25, self._poll_queue)

    def toggle_bridge(self):
        if self.running:
            self.stop_bridge()
        else:
            self.start_bridge()

    def start_bridge(self):
        if self.running:
            return
        self.running = True
        if self.tray:
            self.tray.set_running(True)
        self.stop_event.clear()
        self.btn_toggle.config(text="Stop Bridge", bg="#b83244")
        self._set_status("Starting...", AMBER)

        def get_opts():
            return {
                "player": self.player_var.get(),
                "deadzone": self.deadzone_var.get(),
                "rumble": self.rumble_var.get(),
                "minimal_init": self.minimal_var.get(),
                "rumble_interval_ms": 4.0,
            }

        def bg_target():
            try:
                br.run_bridge_gui(
                    stop_event=self.stop_event,
                    get_opts=get_opts,
                    rumble_test_event=self.rumble_test_flag,
                    on_log=lambda m: self.ui_queue.put(("log", m)),
                    on_status=lambda t, c, conn: self.ui_queue.put(("status", (t, c, conn))),
                    on_state=lambda s: self.ui_queue.put(("state", s)),
                )
            except Exception as e:
                self.ui_queue.put(("log", f"Error: {e}"))
            finally:
                self.ui_queue.put(("stopped", None))

        self.worker = threading.Thread(target=bg_target, daemon=True)
        self.worker.start()

    def stop_bridge(self):
        if not self.running:
            return
        self._set_status("Stopping...", AMBER)
        self.stop_event.set()

    def test_rumble(self):
        if not self.connected:
            self._log("Connect a controller first, then click 'Test Rumble'.")
            return
        self.rumble_test_flag.set()
        self._log("Sending rumble test pulse...")

    def scan_devices(self):
        self._log("Scanning USB/HID devices for 057E:2073...")
        threading.Thread(
            target=lambda: [self.ui_queue.put(("log", line)) for line in br.scan_devices_lines()],
            daemon=True,
        ).start()

    def copy_log(self):
        txt = self.log_box.get("1.0", "end").strip()
        self.root.clipboard_clear()
        self.root.clipboard_append(txt)
        self._log("(Log copied to clipboard.)")

    def _check_setup_banner(self):
        try:
            if not ds.is_vigembus_installed():
                self.setup_banner.pack(fill="x", pady=(0, 8), before=self.setup_banner.master.winfo_children()[1])
            else:
                self.setup_banner.pack_forget()
        except Exception:
            pass

    def open_setup(self):
        dlg = tk.Toplevel(self.root)
        dlg.title("One-Click Driver Setup (Beta)")
        dlg.configure(bg=BG)
        dlg.geometry("720x610")
        ico = _asset_path(os.path.join("assets", "app.ico"))
        if os.path.exists(ico):
            try:
                dlg.iconbitmap(ico)
            except Exception:
                pass
        dlg.transient(self.root)
        dlg.grab_set()

        box = tk.Frame(dlg, bg=CARD, padx=16, pady=14, highlightbackground=CARD_EDGE, highlightthickness=1)
        box.pack(fill="both", expand=True, padx=12, pady=12)

        tk.Label(box, text="One-Click Driver Setup (Windows 10/11)", bg=CARD, fg=TEXT,
                 font=("Segoe UI", 12, "bold")).pack(anchor="w")
        tk.Label(box, text="Checks what your PC still needs and launches official signed installers.",
                 bg=CARD, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(2, 10))

        # Status rows
        rows = tk.Frame(box, bg="#1e1c2b", highlightbackground=CARD_EDGE, highlightthickness=1, padx=12, pady=10)
        rows.pack(fill="x", pady=(0, 10))

        def mk_row(title, btn_text=None, cmd=None):
            f = tk.Frame(rows, bg="#1e1c2b")
            f.pack(fill="x", pady=5)
            lbl_st = tk.Label(f, text="…", bg="#1e1c2b", fg=AMBER, width=3, font=("Segoe UI", 10, "bold"))
            lbl_st.pack(side="left")
            btn = None
            if btn_text and cmd:
                btn = tk.Button(f, text=btn_text, command=cmd, bg=ACCENT, fg="#fff",
                                relief="flat", bd=0, font=("Segoe UI", 8, "bold"),
                                padx=12, pady=5, cursor="hand2")
                btn.pack(side="right", padx=(10, 0))
            txt_col = tk.Frame(f, bg="#1e1c2b")
            txt_col.pack(side="left", fill="x", expand=True)
            tk.Label(txt_col, text=title, bg="#1e1c2b", fg=TEXT, font=("Segoe UI", 9, "bold")).pack(anchor="w")
            lbl_sub = tk.Label(txt_col, text="Checking...", bg="#1e1c2b", fg=MUTED, font=("Segoe UI", 8))
            lbl_sub.pack(anchor="w")
            return lbl_st, lbl_sub, btn

        msg_var = tk.StringVar(value="")

        def do_install_vigem():
            try:
                ds.install_vigembus()
                msg_var.set("Launched bundled signed ViGEmBus installer. Finish it, then wait a second or click Recheck.")
                self._log("Launched bundled ViGEmBusSetup_x64.msi.")
            except Exception as e:
                msg_var.set(f"Could not launch ViGEmBus installer: {e}")

        def do_open_zadig():
            msg_var.set("Downloading & verifying official zadig-2.9.exe (SHA-256 check)...")
            btn_zadig.config(state="disabled")

            def work():
                try:
                    exe = ds.download_and_verify_zadig()
                    ds.launch_zadig(exe)
                    self.root.after(0, lambda: (
                        msg_var.set("Zadig opened! In Zadig: Options > List All Devices > pick Interface 1 (057E:2073) > WinUSB > Install Driver."),
                        btn_zadig.config(state="normal")
                    ))
                    self._log("Verified and launched official zadig-2.9.exe.")
                except Exception as e:
                    self.root.after(0, lambda err=e: (
                        msg_var.set(f"Zadig error: {err}"),
                        btn_zadig.config(state="normal")
                    ))

            threading.Thread(target=work, daemon=True).start()

        s1_icon, s1_sub, btn_vigem = mk_row("1. ViGEmBus virtual controller driver", "Install ViGEmBus", do_install_vigem)
        s2_icon, s2_sub, _ = mk_row("2. NSO GameCube controller plugged in (USB-C)")
        s3_icon, s3_sub, btn_zadig = mk_row("3. WinUSB on Interface 1 (057E:2073, MI_01)", "Open Zadig", do_open_zadig)

        # Quick Zadig cheat sheet
        cheat = tk.Label(
            box,
            text=(
                "When Zadig opens:\n"
                "  • Click Options → List All Devices\n"
                "  • Pick ONLY the entry ending in Interface 1 (VID 057E, PID 2073)\n"
                "  • Leave Interface 0 alone! Target driver = WinUSB → Install / Replace Driver\n"
                "  • Unplug and replug the controller once finished"
            ),
            bg=CARD, fg=MUTED, justify="left", font=("Segoe UI", 8)
        )
        cheat.pack(anchor="w", pady=(0, 8))

        status_lbl = tk.Label(box, textvariable=msg_var, bg=CARD, fg=AMBER,
                              wraplength=560, justify="left", font=("Segoe UI", 8))
        status_lbl.pack(anchor="w", pady=(0, 8))

        alive = {"open": True}

        def apply_status(st):
            if not alive["open"] or not dlg.winfo_exists():
                return
            if st["vigembus"]:
                s1_icon.config(text="✓", fg=GREEN)
                s1_sub.config(text="Installed (virtual Xbox 360 driver ready)", fg=GREEN)
                btn_vigem.config(text="Reinstall", bg="#34314a")
            else:
                s1_icon.config(text="✗", fg=AMBER)
                s1_sub.config(text="Missing (bundled signed installer ready)" if st["vigembus_msi"] else "Missing (use manual link below)", fg=AMBER)
                btn_vigem.config(text="Install ViGEmBus", bg=ACCENT)

            if st["present"]:
                s2_icon.config(text="✓", fg=GREEN)
                s2_sub.config(text="Detected (057E:2073 connected over USB)", fg=GREEN)
            else:
                s2_icon.config(text="•", fg=AMBER)
                s2_sub.config(text="Not detected yet (plug in with a USB-C data cable)", fg=MUTED)

            if st["mi00_wrong_driver"]:
                s3_icon.config(text="!", fg=RED)
                s3_sub.config(text="Warning: Interface 0 looks replaced with WinUSB! Revert MI_00 to HID.", fg=RED)
            elif st["mi01_winusb_ready"]:
                s3_icon.config(text="✓", fg=GREEN)
                s3_sub.config(text=f"Ready ({st['mi01_driver'] or 'WinUSB'} bound to Interface 1)", fg=GREEN)
            elif st["present"]:
                s3_icon.config(text="✗", fg=AMBER)
                s3_sub.config(text=f"Needs WinUSB (currently: {st['mi01_driver'] or 'unbound'})", fg=AMBER)
            else:
                s3_icon.config(text="•", fg=MUTED)
                s3_sub.config(text="Plug in the controller first to check Interface 1", fg=MUTED)
            self._check_setup_banner()

        def refresh_async():
            if not alive["open"]:
                return
            threading.Thread(
                target=lambda: self.root.after(0, lambda st=ds.check_all_status(): apply_status(st)),
                daemon=True,
            ).start()

        def poll():
            if not alive["open"] or not dlg.winfo_exists():
                return
            refresh_async()
            dlg.after(2500, poll)

        def on_close_dlg():
            alive["open"] = False
            dlg.destroy()

        dlg.protocol("WM_DELETE_WINDOW", on_close_dlg)

        links = tk.Frame(box, bg=CARD)
        links.pack(fill="x", pady=(6, 0))
        tk.Button(links, text="Recheck", command=refresh_async,
                  bg="#34314a", fg=TEXT, relief="flat", padx=10, pady=5, cursor="hand2").pack(side="left")
        tk.Button(links, text="Manual ViGEmBus ↗", command=lambda: webbrowser.open("https://github.com/nefarius/ViGEmBus/releases"),
                  bg="#34314a", fg=MUTED, relief="flat", padx=8, pady=5, cursor="hand2").pack(side="left", padx=(6, 0))
        tk.Button(links, text="Manual Zadig ↗", command=lambda: webbrowser.open("https://zadig.akeo.ie/"),
                  bg="#34314a", fg=MUTED, relief="flat", padx=8, pady=5, cursor="hand2").pack(side="left", padx=(6, 0))
        tk.Button(links, text="Close", command=on_close_dlg,
                  bg="#34314a", fg=TEXT, relief="flat", padx=12, pady=5, cursor="hand2").pack(side="right")

        poll()

    def _on_close(self):
        if self.tray and self.tray_mode_var.get():
            self.hide_to_tray()
            return
        self._force_quit()

    def _force_quit(self):
        if self._closing:
            return
        self._closing = True
        self.stop_event.set()
        if self.tray:
            self.tray.stop()
            self.tray = None
        self.root.after(120, self.root.destroy)


def launch_gui():
    root = tk.Tk()
    BridgeApp(root)
    root.mainloop()


if __name__ == "__main__":
    launch_gui()
