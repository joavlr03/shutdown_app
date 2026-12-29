# Desliga Aí

Seu PC encerra o dia na hora certa. Programa para Windows que agenda desligar, reiniciar ou hibernar, com controle pelo celular na mesma rede.

![Python](https://img.shields.io/badge/Python-3.13-blue?logo=python&logoColor=white)
![CustomTkinter](https://img.shields.io/badge/CustomTkinter-5.x-green)
![Windows](https://img.shields.io/badge/Windows-10%2F11-blue?logo=windows)

## Funcionalidades

- **Temporizador:** define horas, minutos e segundos
- **Horário fixo:** escolhe um horário, como `23:30`
- **Ações:** Desligar, Reiniciar ou Hibernar
- **Sem avisos do Windows:** o programa conta o tempo e só chama o Windows na hora
- **Controle pelo celular:** agenda e cancela pelo [app Flutter](https://github.com/joavlr03/flutter_shutdown_app)

## Antes de usar

- **Deixe o programa aberto até o fim do tempo.** Pode minimizar; fechar cancela o agendamento.
- **Salve seu trabalho.** Desligar e reiniciar fecham os programas à força, sem aviso.
- **Se o PC dormir e passar da hora**, a ação não é executada ao acordar.

> [!WARNING]
> O controle pelo celular não tem senha nem criptografia. Enquanto o programa estiver aberto, qualquer aparelho na mesma rede pode desligar o PC. Use apenas em redes de confiança.

## Executando pelo código

```bash
git clone https://github.com/joavlr03/shutdown_app.git
cd shutdown_app
py -m pip install customtkinter websockets
py shutdown_scheduler.py
```

Testes, que nunca desligam o PC:

```bash
py test_shutdown_scheduler.py
```

## Gerando o `.exe`

```bash
py -m pip install pyinstaller
py -m PyInstaller ShutdownScheduler.spec
```

O executável é gerado em `dist/`.

## Fontes

[Inter](https://github.com/rsms/inter) e [Sora](https://github.com/sora-xor/sora-font), sob a licença [SIL OFL 1.1](https://openfontlicense.org).
