import customtkinter as ctk
import subprocess
import os
from datetime import datetime, timedelta

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class ShutdownScheduler(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Agendador de Desligamento")
        self.geometry("360x520")
        self.resizable(False, False)
        self.scheduled = False
        self.mode = "timer"  # ou "time"
        self.action = "shutdown"
        self._build_ui()

    def _build_ui(self):
        # Título
        ctk.CTkLabel(self, text="⏻  Agendador de Desligamento",
                     font=ctk.CTkFont(size=15, weight="bold")).pack(pady=(20, 10))

        # Modo
        self.mode_var = ctk.StringVar(value="timer")
        mode_frame = ctk.CTkFrame(self)
        mode_frame.pack(fill="x", padx=20, pady=(0, 10))
        ctk.CTkLabel(mode_frame, text="Modo", font=ctk.CTkFont(size=11),
                     text_color="gray").pack(anchor="w", padx=10, pady=(8, 2))
        seg = ctk.CTkSegmentedButton(mode_frame, values=["Temporizador", "Horário fixo"],
                                     command=self._on_mode_change, variable=self.mode_var)
        seg.pack(fill="x", padx=10, pady=(0, 10))

        # Frame temporizador
        self.timer_frame = ctk.CTkFrame(self)
        self.timer_frame.pack(fill="x", padx=20, pady=(0, 10))
        ctk.CTkLabel(self.timer_frame, text="Tempo para desligar",
                     font=ctk.CTkFont(size=11), text_color="gray").pack(anchor="w", padx=10, pady=(8, 4))

        spin_frame = ctk.CTkFrame(self.timer_frame, fg_color="transparent")
        spin_frame.pack(fill="x", padx=10, pady=(0, 10))

        self.hours_var = ctk.StringVar(value="0")
        self.mins_var  = ctk.StringVar(value="30")
        self.secs_var  = ctk.StringVar(value="0")

        for label, var in [("Horas", self.hours_var), ("Minutos", self.mins_var), ("Segundos", self.secs_var)]:
            col = ctk.CTkFrame(spin_frame, fg_color="transparent")
            col.pack(side="left", expand=True, fill="x", padx=4)
            ctk.CTkLabel(col, text=label, font=ctk.CTkFont(size=11), text_color="gray").pack()
            entry = ctk.CTkEntry(col, textvariable=var, width=70, justify="center",
                                 font=ctk.CTkFont(size=20, weight="bold"))
            entry.pack()
            entry.bind("<KeyRelease>", lambda e: self._update_preview())

        # Frame horário fixo
        self.time_frame = ctk.CTkFrame(self)
        ctk.CTkLabel(self.time_frame, text="Desligar às",
                     font=ctk.CTkFont(size=11), text_color="gray").pack(anchor="w", padx=10, pady=(8, 4))
        self.time_entry = ctk.CTkEntry(self.time_frame, placeholder_text="Ex: 23:30",
                                       width=120, justify="center",
                                       font=ctk.CTkFont(size=20, weight="bold"))
        self.time_entry.pack(padx=10, pady=(0, 10))
        self.time_entry.bind("<KeyRelease>", lambda e: self._update_preview())

        # Preview
        self.preview_frame = ctk.CTkFrame(self)
        self.preview_frame.pack(fill="x", padx=20, pady=(0, 10))
        self.preview_label = ctk.CTkLabel(self.preview_frame, text="",
                                          font=ctk.CTkFont(size=12), text_color="gray",
                                          wraplength=280)
        self.preview_label.pack(padx=14, pady=10)

        # Ação
        action_frame = ctk.CTkFrame(self)
        action_frame.pack(fill="x", padx=20, pady=(0, 10))
        ctk.CTkLabel(action_frame, text="Ação", font=ctk.CTkFont(size=11),
                     text_color="gray").pack(anchor="w", padx=10, pady=(8, 2))
        self.action_var = ctk.StringVar(value="Desligar")
        ctk.CTkSegmentedButton(action_frame,
                               values=["Desligar", "Reiniciar", "Hibernar"],
                               variable=self.action_var).pack(fill="x", padx=10, pady=(0, 10))

        # Botões
        self.btn_schedule = ctk.CTkButton(self, text="▶  Agendar", command=self._schedule,
                                          fg_color="#e05c5c", hover_color="#b84545",
                                          font=ctk.CTkFont(size=14, weight="bold"), height=40)
        self.btn_schedule.pack(fill="x", padx=20, pady=(0, 8))

        self.btn_cancel = ctk.CTkButton(self, text="✕  Cancelar agendamento",
                                        command=self._cancel, fg_color="transparent",
                                        border_width=1, text_color="gray",
                                        hover_color="#333", height=36)
        self.btn_cancel.pack(fill="x", padx=20)

        self._update_preview()

    def _on_mode_change(self, value):
        if value == "Temporizador":
            self.time_frame.pack_forget()
            self.timer_frame.pack(fill="x", padx=20, pady=(0, 10),
                                  before=self.preview_frame)
        else:
            self.timer_frame.pack_forget()
            self.time_frame.pack(fill="x", padx=20, pady=(0, 10),
                                 before=self.preview_frame)
        self._update_preview()

    def _get_seconds(self):
        if self.mode_var.get() == "Temporizador":
            h = int(self.hours_var.get() or 0)
            m = int(self.mins_var.get() or 0)
            s = int(self.secs_var.get() or 0)
            return h * 3600 + m * 60 + s
        else:
            target = self.time_entry.get()
            now = datetime.now()
            try:
                t = datetime.strptime(target, "%H:%M").replace(
                    year=now.year, month=now.month, day=now.day)
                if t <= now:
                    t += timedelta(days=1)
                return int((t - now).total_seconds())
            except ValueError:
                return None

    def _update_preview(self):
        secs = self._get_seconds()
        if secs is None or secs <= 0:
            self.preview_label.configure(text="⚠ Tempo inválido")
            return
        h, rem = divmod(secs, 3600)
        m, s = divmod(rem, 60)
        partes = []
        if h: partes.append(f"{h}h")
        if m: partes.append(f"{m}min")
        if s: partes.append(f"{s}s")
        tempo = " ".join(partes) if partes else "0s"
        self.preview_label.configure(
            text=f"O PC será desligado em {tempo} ({secs:,} segundos)")

    def _schedule(self):
        secs = self._get_seconds()
        if not secs or secs <= 0:
            self.preview_label.configure(text="⚠ Informe um tempo válido.")
            return

        action = self.action_var.get()
        if action == "Desligar":
            cmd = f"shutdown -s -f -t {secs}"
        elif action == "Reiniciar":
            cmd = f"shutdown -r -f -t {secs}"
        else:  # Hibernar
            cmd = f"shutdown -h -t {secs}"

        os.system(cmd)
        self.scheduled = True
        self.btn_schedule.configure(text="✓  Agendado!", state="disabled")
        self.preview_label.configure(text_color="#4caf50",
            text=self.preview_label.cget("text").replace("será", "vai ser"))

    def _cancel(self):
        os.system("shutdown -a")
        self.scheduled = False
        self.btn_schedule.configure(text="▶  Agendar", state="normal")
        self.preview_label.configure(text_color="gray",
                                     text="Agendamento cancelado.")

if __name__ == "__main__":
    app = ShutdownScheduler()
    app.mainloop()