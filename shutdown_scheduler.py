import customtkinter as ctk
import ctypes
import os
from datetime import datetime, timedelta
import threading
import asyncio
import websockets
import json
import math
import socket
import time
import tkinter as tk
from tkinter import messagebox

def asset(name):
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", name)

ctk.set_appearance_mode("dark")
ctk.FontManager.load_font(asset("Inter.ttf"))
ctk.FontManager.load_font(asset("Sora.ttf"))

# Cores da identidade "Desliga Aí".
NIGHT, DUSK, SUN, MOON = "#14161F", "#1D2030", "#FFB454", "#F2EFE9"
CONFIRMED, FAILURE = "#5FD0A0", "#FF8F80"
MUTED, LINE, OUTLINE = "#9A9DB0", "#2E3246", "#4A506B"

# ação: (botão, verbo, substantivo)
ACTIONS = {"shutdown": ("Desligar", "Desliga", "desligamento"),
           "restart": ("Reiniciar", "Reinicia", "reinício"),
           "hibernate": ("Hibernar", "Hiberna", "hibernação")}

COMMANDS = {"shutdown": "shutdown -s -f -t 0",
            "restart": "shutdown -r -f -t 0",
            "hibernate": "shutdown -h"}

job = None  # {"action", "seconds", "deadline"} do agendamento ativo
timer = None

def schedule(action, seconds):
    """Agenda a ação. Retorna a mensagem de erro, ou None se deu certo."""
    global job, timer
    if job:
        return "Já existe um agendamento. Cancele antes."
    if seconds > threading.TIMEOUT_MAX:
        return "Tempo inválido"
    # & 0xFF: a função devolve um BOOLEAN de 1 byte.
    if action == "hibernate" and not ctypes.windll.powrprof.IsPwrHibernateAllowed() & 0xFF:
        return "A hibernação está desativada neste PC."
    # O app conta o tempo porque o shutdown -t mostra avisos do Windows antes de desligar.
    # shortcut: só funciona com o app aberto; usar o Agendador de Tarefas se precisar fechar.
    deadline = time.time() + seconds
    timer = threading.Timer(seconds, fire, [action, deadline])
    timer.daemon = True
    timer.start()
    job = {"action": action, "seconds": seconds, "deadline": deadline}

def fire(action, deadline):
    global job
    job = None
    # Se o PC dormiu e passou da hora, não desliga de surpresa ao acordar.
    if time.time() < deadline + 60:
        os.system(COMMANDS[action])

def cancel():
    global job
    if timer:
        timer.cancel()
    job = None

async def ws_handler(websocket):
    async for message in websocket:
        try:
            data = json.loads(message)
            cmd_type = data.get("type")

            if cmd_type == "status":
                reply = {"ok": True, "scheduled": False}
                current = job
                if current:
                    reply.update(scheduled=True, action=current["action"], seconds=current["seconds"],
                                 remaining=max(0, math.ceil(current["deadline"] - time.time())))
                await websocket.send(json.dumps(reply))

            elif cmd_type == "shutdown":
                seconds = data.get("seconds", 0)
                action  = data.get("action", "shutdown")
                # type() e não isinstance(): True também é int.
                if type(seconds) is not int or seconds <= 0:
                    await websocket.send(json.dumps({"ok": False, "error": "Tempo inválido"}))
                    continue
                if action not in COMMANDS:
                    await websocket.send(json.dumps({"ok": False, "error": "Ação inválida"}))
                    continue
                error = schedule(action, seconds)
                if error:
                    await websocket.send(json.dumps({"ok": False, "error": error}))
                    continue
                await websocket.send(json.dumps({"ok": True, "seconds": seconds}))

            elif cmd_type == "cancel":
                cancel()
                await websocket.send(json.dumps({"ok": True}))

        except Exception as e:
            await websocket.send(json.dumps({"ok": False, "error": str(e)}))

async def start_ws():
    # Navegadores sempre enviam Origin; o app do celular não. Só aceita conexões sem ele.
    async with websockets.serve(ws_handler, "0.0.0.0", 5000, origins=[None]):
        await asyncio.Future()

def run_ws():
    asyncio.run(start_ws())

def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except OSError:
        return None
    finally:
        s.close()

def format_duration(seconds):
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return " ".join(f"{n} {unit}" for n, unit in ((h, "h"), (m, "min"), (s, "s")) if n)

def format_clock(timestamp):
    end = datetime.fromtimestamp(timestamp)
    return end.strftime("%H:%M" if timestamp - time.time() < 86400 else "%H:%M de %d/%m")

class ShutdownScheduler(ctk.CTk):
    def __init__(self):
        super().__init__(fg_color=NIGHT)
        self.title("Desliga Aí")
        self.geometry("400x668")
        self.resizable(False, False)
        self.iconbitmap(asset("icon.ico"))
        self._build_ui()
        self.action = "shutdown"
        self._set_mode("timer")
        self._set_action(self.action)
        self._poll()
        self.after(300, self.mins_entry.focus_set)  # ao abrir, o customtkinter tira o foco do campo
        # Barra de título na cor do fundo (atributo 35, Windows 11; no 10 a chamada é ignorada).
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            ctypes.windll.user32.GetParent(self.winfo_id()), 35, ctypes.byref(ctypes.c_int(0x1F1614)), 4)
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        threading.Thread(target=run_ws, daemon=True).start()

    def _build_ui(self):
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=24, pady=(8, 24))

        header = ctk.CTkFrame(body, fg_color="transparent")
        header.pack(fill="x")
        scale = ctk.ScalingTracker.get_window_scaling(self)
        size = next((s for s in (36, 45, 54) if s >= 36 * scale), 72)
        self.logo = tk.PhotoImage(master=self, file=asset(f"logo-{size}.png"))
        tk.Label(header, image=self.logo, bg=NIGHT, bd=0).pack(side="left")
        ctk.CTkLabel(header, text="desliga aí", text_color=MOON,
                     font=ctk.CTkFont("Sora", 22, "bold")).pack(side="left", padx=8)
        ip = get_local_ip()
        ctk.CTkLabel(header, text=f"{ip}:5000" if ip else "Sem rede. Reabra ao conectar.",
                     text_color=MUTED, font=ctk.CTkFont("Inter", 12)).pack(side="right")

        modes = ctk.CTkFrame(body, fg_color=DUSK, corner_radius=12)
        modes.pack(fill="x", pady=(16, 0))
        self.mode_buttons = {}
        for i, (mode, label) in enumerate((("timer", "Temporizador"), ("time", "Horário fixo"))):
            button = ctk.CTkButton(modes, text=label, height=40, corner_radius=9, hover_color="#343950",
                                   command=lambda mode=mode: self._set_mode(mode))
            button.grid(row=0, column=i, sticky="ew", padx=(4, 0) if i == 0 else (0, 4), pady=4)
            modes.grid_columnconfigure(i, weight=1, uniform="mode")
            self.mode_buttons[mode] = button

        card = ctk.CTkFrame(body, fg_color=DUSK, corner_radius=16)
        card.pack(fill="x", pady=(16, 0))
        fields = ctk.CTkFrame(card, fg_color="transparent")
        fields.pack(fill="x", padx=20, pady=(16, 0))

        self.timer_frame = ctk.CTkFrame(fields, fg_color="transparent")
        self.hours_var = ctk.StringVar(value="00")
        self.mins_var = ctk.StringVar(value="30")
        self.secs_var = ctk.StringVar(value="00")
        for i, (label, var) in enumerate((("Horas", self.hours_var), ("Minutos", self.mins_var),
                                          ("Segundos", self.secs_var))):
            col = ctk.CTkFrame(self.timer_frame, fg_color="transparent")
            col.grid(row=0, column=i, sticky="ew", padx=(0, 12) if i < 2 else 0)
            self.timer_frame.grid_columnconfigure(i, weight=1)
            entry = self._entry(col, label, 64, 30, textvariable=var)
            if var is self.mins_var:
                self.mins_entry = entry

        self.time_frame = ctk.CTkFrame(fields, fg_color="transparent")
        self.time_entry = self._entry(self.time_frame, "", 72, 36, placeholder_text="--:--",
                                      placeholder_text_color="#757575")

        # Três partes porque só o horário vai em destaque.
        preview = ctk.CTkFrame(card, fg_color="transparent")
        preview.pack(pady=(12, 16))
        self.preview = [ctk.CTkLabel(preview, text="", font=ctk.CTkFont(family, 14))
                        for family in ("Inter", "Inter SemiBold", "Inter")]
        for label in self.preview:
            label.pack(side="left")

        actions = ctk.CTkFrame(body, fg_color="transparent")
        actions.pack(fill="x", pady=(16, 0))
        self.action_buttons = {}
        for i, (action, (label, _, _)) in enumerate(ACTIONS.items()):
            button = ctk.CTkButton(actions, text=label, height=56, corner_radius=12, border_width=2,
                                   hover_color="#2D2620", command=lambda action=action: self._set_action(action))
            button.grid(row=0, column=i, sticky="ew", padx=(0, 8) if i < 2 else 0)
            actions.grid_columnconfigure(i, weight=1)
            self.action_buttons[action] = button

        self.notice = ctk.CTkLabel(body, text="", wraplength=340, font=ctk.CTkFont("Inter", 13))
        self.notice.pack(pady=(16, 0))

        self.btn_cancel = ctk.CTkButton(body, text="Cancelar agendamento", command=self._cancel, height=48,
                                        corner_radius=12, border_width=1, border_color=OUTLINE,
                                        hover_color=LINE, font=ctk.CTkFont("Inter Medium", 14))
        self.btn_cancel.pack(side="bottom", fill="x")
        self.btn_schedule = ctk.CTkButton(body, command=self._schedule, height=52, corner_radius=12,
                                          text_color="#1A1206", text_color_disabled="#C9B692",
                                          hover_color="#F0A03C", font=ctk.CTkFont("Inter SemiBold", 16))
        self.btn_schedule.pack(side="bottom", fill="x", pady=(0, 16))

    def _entry(self, parent, label, height, size, **kwargs):
        title = ctk.CTkLabel(parent, text=label, text_color=MUTED, font=ctk.CTkFont("Inter", 12), height=20)
        title.pack()
        entry = ctk.CTkEntry(parent, width=60, height=height, corner_radius=12, justify="center",
                             fg_color=NIGHT, border_color=LINE, border_width=1, text_color=MOON,
                             font=ctk.CTkFont("Sora SemiBold", size), **kwargs)
        entry.title = title
        entry.pack(fill="x", pady=(4, 0))
        entry.bind("<FocusIn>", lambda e: entry.configure(border_color=SUN, border_width=2))
        entry.bind("<FocusOut>", lambda e: entry.configure(border_color=LINE, border_width=1))
        entry.bind("<KeyRelease>", lambda e: self._changed())
        return entry

    def _set_mode(self, mode):
        self.mode = mode
        for key, button in self.mode_buttons.items():
            on = key == mode
            button.configure(fg_color="#343950" if on else DUSK, text_color=MOON if on else MUTED,
                             font=ctk.CTkFont("Inter SemiBold" if on else "Inter Medium", 14))
        shown, hidden = self.timer_frame, self.time_frame
        if mode == "time":
            shown, hidden = hidden, shown
        hidden.pack_forget()
        shown.pack(fill="x")
        (self.mins_entry if mode == "timer" else self.time_entry).focus_set()
        self._changed()

    def _set_action(self, action):
        self.action = action
        for key, button in self.action_buttons.items():
            on = key == action
            button.configure(fg_color="#2D2620" if on else DUSK, border_color=SUN if on else LINE,
                             text_color=SUN if on else MOON,
                             font=ctk.CTkFont("Inter SemiBold" if on else "Inter Medium", 13))
        self.time_entry.title.configure(text=f"{ACTIONS[action][0]} às")
        self._changed()

    def _get_seconds(self):
        """Segundos até a ação, ou None se o que foi digitado ainda não serve."""
        try:
            if self.mode == "timer":
                h, m, s = (int(v.get() or 0) for v in (self.hours_var, self.mins_var, self.secs_var))
                secs = h * 3600 + m * 60 + s
            else:
                now = datetime.now()
                t = datetime.strptime(self.time_entry.get(), "%H:%M").replace(
                    year=now.year, month=now.month, day=now.day)
                if t <= now:
                    t += timedelta(days=1)
                secs = math.ceil((t - now).total_seconds())
        except ValueError:
            return None
        return secs if 0 < secs <= threading.TIMEOUT_MAX else None

    def _changed(self):
        self._update(self.notice, text="")
        self._refresh()

    def _refresh(self):
        current = job
        secs = self._get_seconds()
        _, verb, noun = ACTIONS[current["action"] if current else self.action]
        color, clock_color = MOON, SUN
        if current:
            left = max(0, math.ceil(current["deadline"] - time.time()))
            texts = (f"● {verb} às ", format_clock(current["deadline"]),
                     f", faltam {left // 3600:02}:{left // 60 % 60:02}:{left % 60:02}")
            color = clock_color = CONFIRMED
        elif secs is None:
            texts = ("Digite um tempo para continuar" if self.mode == "timer"
                     else "Digite um horário, como 23:30", "", "")
            color = MUTED
        elif self.mode == "timer":
            texts = (f"{verb} em {format_duration(secs)}, às ", format_clock(time.time() + secs), "")
        else:
            texts = (f"{verb} às ", format_clock(time.time() + secs),
                     f", daqui a {format_duration(secs - secs % 60 if secs >= 60 else secs)}")
        for label, text, c in zip(self.preview, texts, (color, clock_color, color)):
            self._update(label, text=text, text_color=c)

        enabled = secs is not None and not current
        self._update(self.btn_schedule, text="Agendado" if current else f"Agendar {noun}",
                     state="normal" if enabled else "disabled", fg_color=SUN if enabled else "#3A3428")
        self._update(self.btn_cancel, text_color=MOON if current else MUTED,
                     fg_color=DUSK if current else "transparent")

    def _update(self, widget, **options):
        # O _poll chama isto a toda hora: só redesenha o que mudou.
        if any(widget.cget(key) != value for key, value in options.items()):
            widget.configure(**options)

    def _poll(self):
        # O celular e o timer mudam o agendamento em outras threads, que não podem mexer no Tk.
        self._refresh()
        self.after(500, self._poll)

    def _schedule(self):
        secs = self._get_seconds()
        if secs is None:
            return
        error = schedule(self.action, secs)
        self._update(self.notice, text=error or "Deixe este app aberto até lá. Pode minimizar.",
                     text_color=FAILURE if error else MUTED)
        self._refresh()

    def _cancel(self):
        if job:
            cancel()
            self._update(self.notice, text="Agendamento cancelado.", text_color=MUTED)
            self._refresh()

    def _on_close(self):
        if not job or messagebox.askokcancel(
                "Cancelar agendamento?", "Fechar o app cancela o agendamento. Fechar mesmo assim?"):
            self.destroy()

if __name__ == "__main__":
    app = ShutdownScheduler()
    app.mainloop()