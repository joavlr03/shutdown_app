"""Testa o app sem executar o shutdown (a janela pisca na tela). Rode: py test_shutdown_scheduler.py"""
import asyncio
import json
import socket
from unittest.mock import patch

import websockets

import shutdown_scheduler as app

# Porta livre própria: na 5000 o teste poderia falar com o app aberto e desligar o PC de verdade.
SOCK = socket.create_server(("127.0.0.1", 0))
URL = f"ws://127.0.0.1:{SOCK.getsockname()[1]}"
serve = websockets.serve


def serve_local(handler, host, port, **kwargs):
    return serve(handler, sock=SOCK, **kwargs)


async def send(payload):
    async with websockets.connect(URL) as ws:
        await ws.send(json.dumps(payload))
        return json.loads(await asyncio.wait_for(ws.recv(), 5))


async def main(system):
    server = asyncio.create_task(app.start_ws())
    await asyncio.sleep(0.2)
    if server.done():
        server.result()

    for seconds in (0, -1, 2**32, 1.5, True, None, "60", "60 & calc", [60]):
        reply = await send({"type": "shutdown", "seconds": seconds, "action": "shutdown"})
        assert reply == {"ok": False, "error": "Tempo inválido"}, (seconds, reply)
    for action in ("", "xyz", None):
        reply = await send({"type": "shutdown", "seconds": 60, "action": action})
        assert reply == {"ok": False, "error": "Ação inválida"}, (action, reply)

    for origin in ("https://site.com", "http://localhost:5000", "null"):
        try:
            async with websockets.connect(URL, origin=origin):
                raise AssertionError(f"origem aceita: {origin}")
        except websockets.InvalidStatus as e:
            assert e.response.status_code == 403
    system.assert_not_called()

    # Mesmas mensagens que o app do celular envia.
    for action in ("shutdown", "restart", "hibernate"):
        reply = await send({"type": "shutdown", "seconds": 1800, "action": action})
        assert reply == {"ok": True, "seconds": 1800}, reply
        status = await send({"type": "status"})
        assert 1795 <= status.pop("remaining") <= 1800, status
        assert status == {"ok": True, "scheduled": True, "action": action, "seconds": 1800}
        assert not (await send({"type": "shutdown", "seconds": 60, "action": action}))["ok"]
        assert await send({"type": "cancel"}) == {"ok": True}
        assert await send({"type": "status"}) == {"ok": True, "scheduled": False}
    system.assert_not_called()  # o Windows só é chamado no fim do tempo
    server.cancel()


def test_timer(system):
    with patch.object(app.ctypes.windll.powrprof, "IsPwrHibernateAllowed", lambda: 0):
        assert "desativada" in app.schedule("hibernate", 1)
    assert not app.job

    assert app.schedule("shutdown", 1) is None
    app.cancel()
    app.timer.join(3)
    system.assert_not_called()

    for action, command in (("shutdown", "shutdown -s -f -t 0"),
                            ("restart", "shutdown -r -f -t 0"),
                            ("hibernate", "shutdown -h")):
        system.reset_mock()
        assert app.schedule(action, 1) is None and app.job
        system.assert_not_called()
        app.timer.join(3)
        system.assert_called_once_with(command)
        assert not app.job

    system.reset_mock()
    app.fire("shutdown", app.time.time() - 3600)  # o PC dormiu e acordou uma hora depois
    system.assert_not_called()


def test_window():
    with patch.object(app, "run_ws"), patch.object(app.socket.socket, "connect", side_effect=OSError):
        window = app.ShutdownScheduler()  # precisa abrir mesmo sem rede
    preview = lambda: "".join(label.cget("text") for label in window.preview)
    button = lambda: (window.btn_schedule.cget("text"), window.btn_schedule.cget("state"))

    assert preview().startswith("Desliga em 30 min, às ") and button() == ("Agendar desligamento", "normal")
    for hours in ("abc", "99999", "9" * 30):
        window.hours_var.set(hours)
        window._changed()
        assert preview() == "Digite um tempo para continuar" and button()[1] == "disabled", hours
        window._schedule()
        assert not app.job
    window.hours_var.set("2")
    window._set_action("restart")
    assert preview().startswith("Reinicia em 2 h 30 min, às ") and button()[0] == "Agendar reinício"

    window._set_mode("time")
    assert preview() == "Digite um horário, como 23:30" and button()[1] == "disabled"
    soon = app.datetime.now() + app.timedelta(minutes=90)
    window.time_entry.insert(0, soon.strftime("%H:%M"))
    window._changed()
    assert preview().startswith(soon.strftime("Reinicia às %H:%M, daqui a 1 h ")), preview()

    window._schedule()
    assert app.job["action"] == "restart" and button() == ("Agendado", "disabled")
    assert preview().startswith(soon.strftime("● Reinicia às %H:%M, faltam 01:")), preview()
    window._cancel()
    assert not app.job and button() == ("Agendar reinício", "normal")

    app.schedule("hibernate", 60)  # como se viesse do celular
    window._poll()
    assert preview().startswith("● Hiberna às ") and button()[0] == "Agendado"
    with patch.object(app.messagebox, "askokcancel", return_value=False) as ask, patch.object(window, "destroy") as destroy:
        window._on_close()
        ask.assert_called_once()
        destroy.assert_not_called()
        app.cancel()
        window._on_close()
        ask.assert_called_once()
        destroy.assert_called_once()
    window.destroy()


if __name__ == "__main__":
    allowed = patch.object(app.ctypes.windll.powrprof, "IsPwrHibernateAllowed", lambda: 1)
    with allowed, patch.object(app.os, "system", return_value=0) as system, patch.object(websockets, "serve", serve_local):
        asyncio.run(main(system))
        test_timer(system)
        test_window()
    print("ok")
