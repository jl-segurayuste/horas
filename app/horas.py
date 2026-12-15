#!/usr/bin/env python3
"""Horas: registro personal del tiempo real de trabajo.

  horas.py servidor   arranca el servidor local (lo usa el servicio de systemd)
  horas.py abrir      abre la ventana (y arranca el servicio si hace falta)
"""
import datetime as dt
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

AQUI = pathlib.Path(__file__).resolve().parent
BASE = pathlib.Path(os.environ.get("HORAS_BASE", pathlib.Path.home() / ".local/share/horas"))
DATOS = pathlib.Path(os.environ.get("HORAS_DATOS", BASE / "datos"))
PUERTO = int(os.environ.get("HORAS_PUERTO", "8766"))
URL = f"http://localhost:{PUERTO}/"
HOSTS = {f"localhost:{PUERTO}", f"127.0.0.1:{PUERTO}"}
CERROJO = threading.Lock()
HORA = re.compile(r"^([01]\d|2[0-3]):[0-5]\d(:[0-5]\d)?$")
FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
FIN_DIA = "23:59:59"


def ahora():
    return dt.datetime.now()


# ---------- datos ----------
def archivo():
    return DATOS / "horas.json"


def leer():
    try:
        d = json.loads(archivo().read_text("utf-8"))
    except FileNotFoundError:
        d = {}
    d.setdefault("objetivo", 40)
    d.setdefault("dias", {})
    return d


def guardar(d):
    DATOS.mkdir(parents=True, exist_ok=True)
    os.chmod(DATOS, 0o700)
    tmp = archivo().with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1, sort_keys=True), "utf-8")
    os.chmod(tmp, 0o600)
    os.replace(tmp, archivo())
    # Una copia por día, por si una corrección sale mal (se guardan 60).
    copias = DATOS / "copias"
    copias.mkdir(exist_ok=True)
    shutil.copy2(archivo(), copias / f"horas-{ahora():%Y-%m-%d}.json")
    for viejo in sorted(copias.glob("horas-*.json"))[:-60]:
        viejo.unlink()


def normal(h):
    return h if len(h) == 8 else h + ":00"


def estado(dia):
    if not dia or not dia["tramos"]:
        return "sin_empezar"
    if dia["tramos"][-1][1] is None:
        return "trabajando"
    if dia["pausas"] and dia["pausas"][-1][1] is None:
        return "pausa"
    return "terminado"


def cerrar_anteriores(d, hoy):
    """Un día anterior que se quedó abierto se cierra y se marca para revisar."""
    for fecha, dia in d["dias"].items():
        if fecha >= hoy:
            continue
        e = estado(dia)
        if e == "trabajando":
            dia["tramos"][-1][1] = FIN_DIA
        elif e == "pausa":
            dia["pausas"].pop()  # la jornada acabó cuando empezó esa pausa
        else:
            continue
        dia["fin"] = True
        dia["revisar"] = True


def accion(d, que, motivo=""):
    t = ahora()
    hoy, h = t.date().isoformat(), t.strftime("%H:%M:%S")
    cerrar_anteriores(d, hoy)
    dia = d["dias"].get(hoy) or {"tramos": [], "pausas": [], "fin": False}
    e = estado(dia)
    motivo = (motivo or "Otro").strip()[:40] or "Otro"
    if que == "empezar" and e == "sin_empezar":
        dia["tramos"].append([h, None])
    elif que == "pausar" and e == "trabajando":
        dia["tramos"][-1][1] = h
        dia["pausas"].append([h, None, motivo])
    elif que == "reanudar" and e == "pausa":
        dia["pausas"][-1][1] = h
        dia["tramos"].append([h, None])
    elif que == "terminar" and e in ("trabajando", "pausa"):
        if e == "trabajando":
            dia["tramos"][-1][1] = h
        else:
            dia["pausas"].pop()
        dia["fin"] = True
    elif que == "retomar" and e == "terminado":
        dia["pausas"].append([dia["tramos"][-1][1], h, "Retomada"])
        dia["tramos"].append([h, None])
        dia["fin"] = False
    else:
        raise ValueError(f"Ahora no se puede «{que}» (estado: {e.replace('_', ' ')}).")
    d["dias"][hoy] = dia
    return d


def editar(d, fecha, tramos):
    """Sustituye los tramos de un día. Las pausas son los huecos entre tramos (conservan su motivo)."""
    if not FECHA.match(fecha or ""):
        raise ValueError("Fecha no válida.")
    dt.date.fromisoformat(fecha)
    hoy = ahora().date().isoformat()
    if fecha > hoy:
        raise ValueError("No se pueden anotar días futuros.")
    limpio = []
    for n, tr in enumerate(tramos or []):
        if not isinstance(tr, list) or len(tr) != 2:
            raise ValueError("Tramo no válido.")
        i, f = tr
        ultimo = n == len(tramos) - 1
        if not isinstance(i, str) or not HORA.match(i):
            raise ValueError(f"Hora de inicio no válida en el tramo {n + 1}.")
        if f is None and not (ultimo and fecha == hoy):
            raise ValueError(f"Falta la hora de fin en el tramo {n + 1}.")
        if f is not None and (not isinstance(f, str) or not HORA.match(f)):
            raise ValueError(f"Hora de fin no válida en el tramo {n + 1}.")
        i, f = normal(i), f and normal(f)
        if f is not None and f <= i:
            raise ValueError(f"En el tramo {n + 1} el fin debe ser posterior al inicio.")
        if limpio and i < limpio[-1][1]:
            raise ValueError(f"El tramo {n + 1} se solapa con el anterior o no está en orden.")
        limpio.append([i, f])
    if not limpio:
        d["dias"].pop(fecha, None)
        return d
    viejo = d["dias"].get(fecha, {})
    motivos = {p[0]: p[2] for p in viejo.get("pausas", [])}
    pausas = [[a[1], b[0], motivos.get(a[1], "Otro")] for a, b in zip(limpio, limpio[1:]) if b[0] > a[1]]
    d["dias"][fecha] = {"tramos": limpio, "pausas": pausas, "fin": limpio[-1][1] is not None}
    return d


def ajustes(d, objetivo):
    if not isinstance(objetivo, (int, float)) or not 1 <= objetivo <= 80:
        raise ValueError("El objetivo semanal debe estar entre 1 y 80 horas.")
    d["objetivo"] = objetivo
    return d


# ---------- servidor ----------
class Peticion(BaseHTTPRequestHandler):
    server_version = "Horas"

    def log_message(self, *a):
        pass

    def responder(self, codigo, cuerpo, tipo="application/json; charset=utf-8"):
        if not isinstance(cuerpo, bytes):
            cuerpo = json.dumps(cuerpo, ensure_ascii=False).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(cuerpo)

    def permitido(self):
        if self.headers.get("Host") not in HOSTS:
            self.responder(403, {"error": "Origen no permitido."})
            return False
        return True

    def todo(self):
        with CERROJO:
            d = leer()
            cerrar_anteriores(d, ahora().date().isoformat())
        return {**d, "ahora": ahora().isoformat(timespec="seconds")}

    def do_GET(self):
        if not self.permitido():
            return
        ruta = self.path.split("?")[0]
        if ruta == "/":
            return self.responder(200, (AQUI / "index.html").read_bytes(), "text/html; charset=utf-8")
        if ruta == "/logo.svg":
            return self.responder(200, (AQUI / "logo.svg").read_bytes(), "image/svg+xml")
        if ruta == "/api/datos":
            return self.responder(200, self.todo())
        self.responder(404, {"error": "No existe."})

    def do_POST(self):
        if not self.permitido():
            return
        if self.headers.get("X-Horas") != "1":
            return self.responder(403, {"error": "Petición no permitida."})
        try:
            largo = int(self.headers.get("Content-Length") or 0)
            if largo > 100_000:
                raise ValueError("Petición demasiado grande.")
            cuerpo = json.loads(self.rfile.read(largo) or b"{}")
            ruta = self.path.split("?")[0]
            with CERROJO:
                d = leer()
                if ruta == "/api/accion":
                    accion(d, cuerpo.get("accion"), cuerpo.get("motivo", ""))
                elif ruta == "/api/dia":
                    cerrar_anteriores(d, ahora().date().isoformat())
                    editar(d, cuerpo.get("fecha"), cuerpo.get("tramos"))
                elif ruta == "/api/ajustes":
                    ajustes(d, cuerpo.get("objetivo"))
                else:
                    return self.responder(404, {"error": "No existe."})
                guardar(d)
        except (ValueError, TypeError, json.JSONDecodeError) as e:
            return self.responder(400, {"error": str(e)})
        self.responder(200, self.todo())


def servidor():
    ThreadingHTTPServer.daemon_threads = True
    ThreadingHTTPServer(("127.0.0.1", PUERTO), Peticion).serve_forever()


# ---------- ventana ----------
def responde():
    try:
        with urllib.request.urlopen(URL + "api/datos", timeout=2):
            return True
    except OSError:
        return False


def abrir():
    if not responde():
        subprocess.run(["systemctl", "--user", "start", "horas.service"], check=False)
        for _ in range(20):
            if responde():
                break
            time.sleep(0.3)
    n = next(filter(None, map(shutil.which, ("google-chrome", "chromium", "chromium-browser", "microsoft-edge"))), None)
    if not n:
        return subprocess.Popen(["xdg-open", URL])
    # Perfil propio: ventana independiente; en Wayland se identifica como chrome-localhost__-Default.
    subprocess.Popen([n, f"--app={URL}", f"--user-data-dir={BASE / 'ventana'}", "--class=horas", "--no-first-run",
                      "--no-default-browser-check", "--window-size=980,860"], start_new_session=True,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


if __name__ == "__main__":
    orden = sys.argv[1] if len(sys.argv) > 1 else "abrir"
    {"servidor": servidor, "abrir": abrir}.get(orden, lambda: sys.exit(__doc__))()
