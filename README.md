# ⏻ Shutdown Scheduler

Agendador de desligamento para Windows com interface gráfica moderna. Automatiza o comando `shutdown` do Windows sem precisar converter o tempo manualmente ou abrir o CMD.

![Python](https://img.shields.io/badge/Python-3.8+-blue?logo=python&logoColor=white)
![CustomTkinter](https://img.shields.io/badge/CustomTkinter-5.x-green)
![Windows](https://img.shields.io/badge/Windows-10%2F11-blue?logo=windows)

---

## Funcionalidades

- **Temporizador** — define horas, minutos e segundos; o app converte tudo para segundos automaticamente
- **Horário fixo** — escolhe um horário (ex: `23:30`) e o app calcula quanto tempo falta
- **Múltiplas ações** — Desligar, Reiniciar ou Hibernar
- **Preview** — mostra o tempo em segundos antes de confirmar
- **Cancelar** — cancela qualquer agendamento ativo com um clique

---

## Como usar

### Pré-requisitos

- Python 3.8 ou superior — [python.org/downloads](https://www.python.org/downloads/)
  - Durante a instalação, marque **"Add Python to PATH"**

### Instalação

```bash
# Clone o repositório
git clone https://github.com/seu-usuario/shutdown-scheduler.git
cd shutdown-scheduler

# Instale as dependências
py -m pip install -r requirements.txt
```

### Executando

```bash
py shutdown_scheduler.py
```

### Gerando o `.exe` (opcional)

```bash
py -m pip install pyinstaller
py -m PyInstaller --onefile --windowed --name "ShutdownScheduler" shutdown_scheduler.py
```

O executável será gerado na pasta `dist/`.

---

## Tecnologias

| Tecnologia | Uso |
|---|---|
| Python 3 | Linguagem principal |
| CustomTkinter | Interface gráfica moderna |
| os.system | Execução do comando `shutdown` |
| PyInstaller | Geração do executável `.exe` |

---

## Licença

MIT — sinta-se livre para usar, modificar e distribuir.
