#!/usr/bin/env python3
"""Horas: registro personal del tiempo real de trabajo (Linux, Windows y macOS).

  horas.py instalar [--sin-abrir]   copia la aplicación, la arranca con la sesión y crea el lanzador
  horas.py abrir                    abre la ventana (y arranca el servidor si hace falta)
  horas.py servidor                 servidor local (lo usa el arranque automático)
  horas.py desinstalar              quita el arranque y los lanzadores; los datos se conservan
"""
import datetime as dt
import itertools
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import threading
import time
import unicodedata
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

AQUI = pathlib.Path(__file__).resolve().parent
WIN, MAC = os.name == "nt", sys.platform == "darwin"
CASA = pathlib.Path.home()


def base_por_defecto():
    if WIN:
        return pathlib.Path(os.environ.get("LOCALAPPDATA", CASA / "AppData/Local"), "Horas")
    if MAC:
        return CASA / "Library/Application Support/Horas"
    return pathlib.Path(os.environ.get("XDG_DATA_HOME", CASA / ".local/share"), "horas")


BASE = pathlib.Path(os.environ.get("HORAS_BASE") or base_por_defecto())
DATOS = pathlib.Path(os.environ.get("HORAS_DATOS", BASE / "datos"))
PUERTO = int(os.environ.get("HORAS_PUERTO", "8766"))
URL = f"http://localhost:{PUERTO}/"
HOSTS = {f"localhost:{PUERTO}", f"127.0.0.1:{PUERTO}"}
CERROJO = threading.Lock()
HORA = re.compile(r"([01]\d|2[0-3]):[0-5]\d(:[0-5]\d)?", re.ASCII)
FECHA = re.compile(r"\d{4}-\d{2}-\d{2}", re.ASCII)
FIN_DIA = "23:59:59"
# Valores de referencia de las pausas (minutos). Son una guía para el análisis, no una norma:
# «descanso» se compara con lo habitual; «obligacion» (guardería, recados) solo se vigila que no crezca.
REFERENCIAS = {
    "motivos": {
        "Baño": {"tipo": "descanso", "vez": 5, "dia": 20},
        "Café": {"tipo": "descanso", "vez": 15, "dia": 20},
        "Desayuno": {"tipo": "descanso", "vez": 15, "dia": 20},
        "Comida": {"tipo": "descanso", "vez": 60, "dia": 60},
        "Recado": {"tipo": "obligacion", "vez": None, "dia": None},
    },
    "cortas_dia": 60,
    "sin_parar": 120,
}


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
    except (OSError, ValueError) as e:
        raise RuntimeError(f"No se puede leer {archivo()}: {e}. Hay copias en {DATOS / 'copias'}.") from e
    if not isinstance(d, dict) or not isinstance(d.get("dias", {}), dict):
        raise RuntimeError(f"{archivo()} no tiene el formato esperado. Hay copias en {DATOS / 'copias'}.")
    d.setdefault("objetivo", 40)
    d.setdefault("dias", {})
    d.setdefault("comparar", "descansos")
    d.setdefault("libres", {})
    if "tareas" not in d:  # la primera vez, las tareas que ya estaban anotadas
        d["tareas"] = []
        for f in sorted(d["dias"]):
            for x in d["dias"][f].get("tramos", []):
                if len(x) > 2 and x[2]:
                    recordar(d, x[2])
    d.setdefault("referencias", json.loads(json.dumps(REFERENCIAS)))
    d.setdefault("dias", {})
    return d


def guardar(d):
    DATOS.mkdir(parents=True, exist_ok=True)
    os.chmod(DATOS, 0o700)
    # Copia de cómo estaba todo antes del primer cambio de cada día, por si una corrección sale mal (se guardan 60).
    copias = DATOS / "copias"
    copias.mkdir(exist_ok=True)
    copia = copias / f"horas-{ahora():%Y-%m-%d}.json"
    if archivo().exists() and not copia.exists():
        shutil.copy2(archivo(), copia)
    for viejo in sorted(copias.glob("horas-*.json"))[:-60]:
        viejo.unlink()
    tmp = archivo().with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.flush()
        os.fsync(f.fileno())
    os.chmod(tmp, 0o600)
    os.replace(tmp, archivo())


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


def texto(x, largo):
    return " ".join(str(x or "").split())[:largo]


def clave(x):
    return "".join(c for c in unicodedata.normalize("NFD", x) if not unicodedata.combining(c)).casefold()


def recordar(d, nota):
    """Guarda la tarea en la lista de tareas (la más reciente primero) y devuelve su nombre guardado."""
    if not nota:
        return nota
    lista = d.setdefault("tareas", [])
    previa = next((t for t in lista if clave(t) == clave(nota)), None)
    nota = previa or nota
    if previa:
        lista.remove(previa)
    lista.insert(0, nota)
    del lista[60:]
    return nota


def tareas(d, lista):
    """Sustituye la lista de tareas guardadas (para quitar o renombrar)."""
    if not isinstance(lista, list) or len(lista) > 60:
        raise ValueError("Lista de tareas no válida.")
    limpia = []
    for t in lista:
        t = texto(t, 80) if isinstance(t, str) else ""
        if t and all(clave(t) != clave(x) for x in limpia):
            limpia.append(t)
    d["tareas"] = limpia
    return d


def tramo(i, f, nota=""):
    return [i, f, nota] if nota else [i, f]


def accion(d, que, motivo="", nota=""):
    t = ahora()
    hoy, h = t.date().isoformat(), t.strftime("%H:%M:%S")
    cerrar_anteriores(d, hoy)
    dia = d["dias"].get(hoy) or {"tramos": [], "pausas": [], "fin": False}
    e = estado(dia)
    motivo = texto(motivo, 40) or "Otro"
    nota = recordar(d, texto(nota, 80))
    previa = dia["tramos"][-1][2] if dia["tramos"] and len(dia["tramos"][-1]) > 2 else ""
    if que == "empezar" and e == "sin_empezar":
        dia["tramos"].append(tramo(h, None, nota))
    elif que == "pausar" and e == "trabajando":
        dia["tramos"][-1][1] = h
        dia["pausas"].append([h, None, motivo])
    elif que == "reanudar" and e == "pausa":
        dia["pausas"][-1][1] = h
        dia["tramos"].append(tramo(h, None, nota or previa))
    elif que == "cambiar" and e == "trabajando":
        # Otra tarea desde ahora, sin pausa. Si el tramo acaba de empezar (o no tenía nota), solo se le pone la nota.
        ultimo = dia["tramos"][-1]
        if not nota:
            raise ValueError("Escribe en qué vas a trabajar.")
        if not previa or seg(h) - seg(ultimo[0]) < 120:
            dia["tramos"][-1] = tramo(ultimo[0], None, nota)
        elif nota != previa:
            ultimo[1] = h
            dia["tramos"].append(tramo(h, None, nota))
    elif que == "terminar" and e in ("trabajando", "pausa"):
        if e == "trabajando":
            dia["tramos"][-1][1] = h
        else:
            dia["pausas"].pop()
        dia["fin"] = True
    elif que == "retomar" and e == "terminado":
        dia["pausas"].append([dia["tramos"][-1][1], h, "Retomada"])
        dia["tramos"].append(tramo(h, None, nota))
        dia["fin"] = False
    else:
        raise ValueError(f"Ahora no se puede «{que}» (estado: {e.replace('_', ' ')}).")
    d["dias"][hoy] = dia
    return d


def seg(h):
    a, b, c = (h + ":00")[:8].split(":")
    return int(a) * 3600 + int(b) * 60 + int(c)


def anotar(d, fecha, tipo, n, txt):
    """Pone la nota de un tramo de trabajo o el motivo de una pausa."""
    dia = d["dias"].get(fecha) if isinstance(fecha, str) else None
    lista = dia and dia.get({"tramo": "tramos", "pausa": "pausas"}.get(tipo, ""))
    if not lista or isinstance(n, bool) or not isinstance(n, int) or not 0 <= n < len(lista):
        raise ValueError("No existe ese tramo.")
    if tipo == "tramo":
        lista[n] = tramo(lista[n][0], lista[n][1], recordar(d, texto(txt, 80)))
    else:
        lista[n][2] = texto(txt, 40) or "Otro"
    return d


def editar(d, fecha, tramos):
    """Sustituye los tramos de un día. Las pausas son los huecos entre tramos (conservan su motivo)."""
    if not FECHA.fullmatch(fecha or ""):
        raise ValueError("Fecha no válida.")
    dt.date.fromisoformat(fecha)
    hoy = ahora().date().isoformat()
    if fecha > hoy:
        raise ValueError("No se pueden anotar días futuros.")
    if not isinstance(tramos, list):
        raise ValueError("Faltan los tramos del día.")
    limpio = []
    for n, tr in enumerate(tramos):
        if not isinstance(tr, list) or len(tr) not in (2, 3):
            raise ValueError("Tramo no válido.")
        i, f = tr[:2]
        nota = recordar(d, texto(tr[2], 80)) if len(tr) == 3 else ""
        ultimo = n == len(tramos) - 1
        if not isinstance(i, str) or not HORA.fullmatch(i):
            raise ValueError(f"Hora de inicio no válida en el tramo {n + 1}.")
        if f is None and not (ultimo and fecha == hoy):
            raise ValueError(f"Falta la hora de fin en el tramo {n + 1}.")
        if f is not None and (not isinstance(f, str) or not HORA.fullmatch(f)):
            raise ValueError(f"Hora de fin no válida en el tramo {n + 1}.")
        i, f = normal(i), f and normal(f)
        if f is not None and f <= i:
            raise ValueError(f"En el tramo {n + 1} el fin debe ser posterior al inicio.")
        if limpio and i < limpio[-1][1]:
            raise ValueError(f"El tramo {n + 1} se solapa con el anterior o no está en orden.")
        limpio.append(tramo(i, f, nota))
    if not limpio:
        d["dias"].pop(fecha, None)
        return d
    viejo = d["dias"].get(fecha, {})
    antes = [p for p in viejo.get("pausas", []) if p[1] is not None]
    motivos = {p[0]: p[2] for p in antes}
    huecos = [(a[1], b[0]) for a, b in itertools.pairwise(limpio) if b[0] > a[1]]
    por_orden = len(antes) == len(huecos)
    pausas = [[i, f, motivos.get(i) or (antes[n][2] if por_orden else "Otro")] for n, (i, f) in enumerate(huecos)]
    fin = limpio[-1][1] is not None
    if fin and fecha == hoy and estado(viejo) == "pausa":  # corregir en plena pausa no termina la jornada
        pausas.append([limpio[-1][1], None, viejo["pausas"][-1][2]])
        fin = False
    d["dias"][fecha] = {"tramos": limpio, "pausas": pausas, "fin": fin}
    return d


def ajustes(d, objetivo=None, comparar=None):
    if comparar is not None:
        if comparar not in ("descansos", "neto"):
            raise ValueError("Se compara «con descansos» o «neto».")
        d["comparar"] = comparar
        if objetivo is None:
            return d
    if isinstance(objetivo, bool) or not isinstance(objetivo, (int, float)) or not 1 <= objetivo <= 80:
        raise ValueError("El objetivo semanal debe estar entre 1 y 80 horas.")
    d["objetivo"] = objetivo
    return d


def minutos(x, campo, maximo=600, vacio=True):
    if x is None and vacio:
        return None
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not 0 < x <= maximo:
        raise ValueError(f"{campo}: pon minutos entre 1 y {maximo}{' o déjalo vacío' if vacio else ''}.")
    return x


TIPOS_LIBRE = ("festivo", "vacaciones", "permiso")


def libres(d, fechas, tipo, nota=""):
    """Marca (o, con tipo None, desmarca) días libres: no se trabaja y el objetivo de esa semana baja."""
    if not isinstance(fechas, list) or not 1 <= len(fechas) <= 400:
        raise ValueError("Indica entre 1 y 400 días.")
    if tipo is not None and tipo not in TIPOS_LIBRE:
        raise ValueError("El tipo debe ser festivo, vacaciones o permiso.")
    for f in fechas:
        if not isinstance(f, str) or not FECHA.fullmatch(f):
            raise ValueError("Fecha no válida.")
        dt.date.fromisoformat(f)
    for f in fechas:
        if tipo is None:
            d["libres"].pop(f, None)
        else:
            d["libres"][f] = {"tipo": tipo, "nota": texto(nota, 60)}
    return d


def referencias(d, ref):
    """Sustituye los valores de referencia de las pausas."""
    if not isinstance(ref, dict) or not isinstance(ref.get("motivos"), dict) or len(ref["motivos"]) > 40:
        raise ValueError("Referencias no válidas.")
    motivos = {}
    for nombre, v in ref["motivos"].items():
        nombre = texto(nombre, 40)
        if not nombre or nombre in ("Otro", "Retomada") or not isinstance(v, dict):
            raise ValueError("Cada referencia necesita un motivo con nombre (no «Otro»).")
        if v.get("tipo") not in ("descanso", "obligacion"):
            raise ValueError(f"«{nombre}»: el tipo debe ser descanso u obligación.")
        motivos[nombre] = {"tipo": v["tipo"], "vez": minutos(v.get("vez"), f"«{nombre}», por vez"),
                           "dia": minutos(v.get("dia"), f"«{nombre}», al día")}
    d["referencias"] = {"motivos": motivos, "cortas_dia": minutos(ref.get("cortas_dia"), "Pausas cortas al día"),
                        "sin_parar": minutos(ref.get("sin_parar"), "Máximo sin parar")}
    return d


def celda(x):
    """Texto para el CSV: sin «;» ni saltos, y sin que una hoja de cálculo lo tome por fórmula."""
    x = texto(x, 200).replace(";", ",")
    return "'" + x if x[:1] in ("=", "+", "-", "@") else x


def exportar(d, anio=None):
    """CSV (separado por «;», como lo abre Excel en español) con cada tramo, pausa y día libre."""
    if anio is not None and not re.fullmatch(r"\d{4}", anio):
        raise ValueError("Año no válido.")
    hoy, momento = ahora().date().isoformat(), ahora().strftime("%H:%M:%S")
    filas = ["fecha;tipo;inicio;fin;minutos;tarea o motivo"]
    fechas = sorted(set(d["dias"]) | set(d["libres"]))
    for f in fechas:
        if anio and not f.startswith(anio):
            continue
        if f in d["libres"]:
            libre = d["libres"][f]
            filas.append(f"{f};{libre['tipo']};;;;{celda(libre.get('nota'))}")
        dia = d["dias"].get(f, {})
        partes = [("trabajo", x) for x in dia.get("tramos", [])] + [("pausa", x) for x in dia.get("pausas", [])]
        for tipo, x in sorted(partes, key=lambda p: p[1][0]):
            fin = x[1] or (momento if f == hoy else "")
            mins = round((seg(fin) - seg(x[0])) / 60) if fin else ""
            nota = x[2] if len(x) > 2 else ""
            filas.append(f"{f};{tipo};{x[0]};{x[1] or ''};{mins};{celda(nota)}")
    return "\ufeff" + "\r\n".join(filas) + "\r\n"


# ---------- servidor ----------
class Peticion(BaseHTTPRequestHandler):
    server_version = "Horas"
    timeout = 60  # una conexión a medias no se queda abierta para siempre

    def log_message(self, *a):
        pass

    def responder(self, codigo, cuerpo, tipo="application/json; charset=utf-8", descarga=None):
        if not isinstance(cuerpo, bytes):
            cuerpo = json.dumps(cuerpo, ensure_ascii=False).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        if descarga:
            self.send_header("Content-Disposition", f'attachment; filename="{descarga}"')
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
            try:
                return self.responder(200, self.todo())
            except RuntimeError as e:
                return self.responder(500, {"error": str(e)})
        if ruta == "/api/exportar.csv":
            anio = urllib.parse.parse_qs(self.path.partition("?")[2]).get("anio", [None])[0]
            try:
                csv = exportar(self.todo(), anio).encode()
            except ValueError as e:
                return self.responder(400, {"error": str(e)})
            except RuntimeError as e:
                return self.responder(500, {"error": str(e)})
            self.responder(200, csv, "text/csv; charset=utf-8", f"horas-{anio or 'todo'}.csv")
            return
        self.responder(404, {"error": "No existe."})

    def do_POST(self):
        if not self.permitido():
            return
        if self.headers.get("X-Horas") != "1":
            return self.responder(403, {"error": "Petición no permitida."})
        try:
            largo = int(self.headers.get("Content-Length") or 0)
            if not 0 <= largo <= 100_000:
                raise ValueError("Tamaño de petición no válido.")
            cuerpo = json.loads(self.rfile.read(largo) or b"{}")
            if not isinstance(cuerpo, dict):
                raise ValueError("Petición no válida.")
            ruta = self.path.split("?")[0]
            with CERROJO:
                d = leer()
                if ruta == "/api/accion":
                    accion(d, cuerpo.get("accion"), cuerpo.get("motivo", ""), cuerpo.get("nota", ""))
                elif ruta == "/api/nota":
                    anotar(d, cuerpo.get("fecha"), cuerpo.get("tipo"), cuerpo.get("n"), cuerpo.get("texto", ""))
                elif ruta == "/api/dia":
                    cerrar_anteriores(d, ahora().date().isoformat())
                    editar(d, cuerpo.get("fecha"), cuerpo.get("tramos"))
                elif ruta == "/api/ajustes":
                    ajustes(d, cuerpo.get("objetivo"), cuerpo.get("comparar"))
                elif ruta == "/api/libres":
                    libres(d, cuerpo.get("fechas"), cuerpo.get("tipo"), cuerpo.get("nota", ""))
                elif ruta == "/api/tareas":
                    tareas(d, cuerpo.get("tareas"))
                elif ruta == "/api/referencias":
                    referencias(d, cuerpo.get("referencias"))
                else:
                    return self.responder(404, {"error": "No existe."})
                guardar(d)
        except RecursionError:
            return self.responder(400, {"error": "Petición no válida."})
        except (ValueError, TypeError) as e:
            return self.responder(400, {"error": str(e)})
        except RuntimeError as e:
            return self.responder(500, {"error": str(e)})
        except OSError as e:
            return self.responder(500, {"error": f"No se pudo guardar en {archivo()}: {e}"})
        self.responder(200, self.todo())


def servidor():
    ThreadingHTTPServer.daemon_threads = True
    ThreadingHTTPServer(("127.0.0.1", PUERTO), Peticion).serve_forever()


# ---------- ventana y arranque ----------
APP = BASE / "app"
ID_WIN = "Horas.App"  # identificador de Windows: agrupa la ventana con su acceso en la barra
SIN_CONSOLA = 0x08000000
DESACOPLADO = 0x00000008
SERVICIO_LINUX = CASA / ".config/systemd/user/horas.service"
LANZADOR_LINUX = CASA / ".local/share/applications/horas.desktop"
AGENTE_MAC = CASA / "Library/LaunchAgents/app.horas.servidor.plist"
APP_MAC = CASA / "Applications/Horas.app"


def python(consola=False):
    p = pathlib.Path(sys.executable)
    if WIN and not consola and p.with_name("pythonw.exe").exists():
        return str(p.with_name("pythonw.exe"))
    return str(p)


def responde():
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PUERTO}/api/datos", timeout=2):
            return True
    except OSError:
        return False


def arrancar():
    """Arranca el servidor si no está en marcha."""
    if responde():
        return True
    if WIN:
        subprocess.Popen([python(), str(APP / "horas.py"), "servidor"], creationflags=DESACOPLADO | SIN_CONSOLA,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=str(BASE))
    elif MAC:
        subprocess.run(["launchctl", "kickstart", f"gui/{os.getuid()}/app.horas.servidor"], check=False, capture_output=True)
    else:
        subprocess.run(["systemctl", "--user", "start", "horas.service"], check=False)
    for _ in range(30):
        if responde():
            return True
        time.sleep(0.3)
    return False


def navegador():
    if WIN:
        raices = [os.environ.get(v, "") for v in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")]
        rutas = [pathlib.Path(r, s) for s in (r"Google\Chrome\Application\chrome.exe", r"Microsoft\Edge\Application\msedge.exe") for r in raices if r]
    elif MAC:
        rutas = [pathlib.Path(r, f"{n}.app/Contents/MacOS/{n}") for n in ("Google Chrome", "Microsoft Edge", "Brave Browser", "Chromium")
                 for r in ("/Applications", CASA / "Applications")]
    else:
        return next(filter(None, map(shutil.which, ("google-chrome", "chromium", "chromium-browser", "microsoft-edge", "brave-browser"))), None)
    return next((str(r) for r in rutas if r.exists()), None)


def abrir():
    if not arrancar():
        sys.exit("No se pudo arrancar el servidor de Horas.")
    n = navegador()
    if not n:  # sin Chrome ni Edge: se abre en el navegador normal
        return subprocess.run(["open", URL] if MAC else ["xdg-open", URL], check=False) if not WIN else os.startfile(URL)
    # Perfil propio: ventana independiente, sin pestañas ni extensiones.
    # En Linux (Wayland) se identifica como chrome-localhost__-Default, que es el StartupWMClass del lanzador.
    subprocess.Popen([n, f"--app={URL}", f"--user-data-dir={BASE / 'ventana'}", "--class=horas", "--no-first-run",
                      "--no-default-browser-check", "--window-size=980,860"], start_new_session=not WIN,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if WIN:
        identidad_windows("ventana", Perfil=str(BASE / "ventana"), Orden=f'"{python()}" "{APP / "horas.py"}" abrir',
                          Icono=f"{APP / 'logo.ico'},0", Nombre="Horas", esperar=False)


# ---------- Windows ----------
def identidad_windows(modo, esperar=True, **datos):
    orden = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(APP / "ventana-windows.ps1"),
             "-Modo", modo, "-Id", ID_WIN] + [x for k, v in datos.items() for x in (f"-{k}", v)]
    if esperar:
        return subprocess.run(orden, check=False, creationflags=SIN_CONSOLA).returncode == 0
    subprocess.Popen(orden, creationflags=SIN_CONSOLA, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def accesos_windows():
    menu = pathlib.Path(os.environ["APPDATA"], r"Microsoft\Windows\Start Menu\Programs")
    return menu / "Horas.lnk", menu / "Startup" / "Horas.lnk"


def acceso_directo(destino, argumentos):
    ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:H_LNK);$s.TargetPath=$env:H_EXE;"
          "$s.Arguments=$env:H_ARG;$s.IconLocation=$env:H_ICO;$s.WorkingDirectory=$env:H_DIR;$s.Save()")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, creationflags=SIN_CONSOLA,
                   env={**os.environ, "H_LNK": str(destino), "H_EXE": python(), "H_ARG": f'"{APP / "horas.py"}" {argumentos}',
                        "H_ICO": str(APP / "logo.ico"), "H_DIR": str(BASE)})


def parar_windows():
    ps = ("Get-CimInstance Win32_Process | Where-Object { $_.Name -like 'python*.exe' -and $_.CommandLine -and "
          "$_.CommandLine.Contains($env:H_APP) -and $_.CommandLine -match 'servidor' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -EA SilentlyContinue }")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=False, creationflags=SIN_CONSOLA, env={**os.environ, "H_APP": str(APP)})


# ---------- macOS ----------
def app_mac():
    """Crea ~/Applications/Horas.app, un lanzador con su icono para el Dock y Spotlight."""
    if APP_MAC.exists():
        shutil.rmtree(APP_MAC)
    (APP_MAC / "Contents/MacOS").mkdir(parents=True)
    (APP_MAC / "Contents/Resources").mkdir()
    (APP_MAC / "Contents/Info.plist").write_text("""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleName</key><string>Horas</string><key>CFBundleDisplayName</key><string>Horas</string>
<key>CFBundleIdentifier</key><string>app.horas.lanzador</string><key>CFBundleExecutable</key><string>Horas</string>
<key>CFBundleIconFile</key><string>horas</string><key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>1.0</string><key>LSUIElement</key><false/>
</dict></plist>
""", encoding="utf-8")
    ejecutable = APP_MAC / "Contents/MacOS/Horas"
    ejecutable.write_text(f'#!/bin/sh\nexec "{python()}" "{APP / "horas.py"}" abrir\n', encoding="utf-8")
    ejecutable.chmod(0o755)
    # Icono: iconutil viene con macOS; si falla, el lanzador funciona con el icono genérico.
    set_ = BASE / "horas.iconset"
    shutil.rmtree(set_, ignore_errors=True)
    set_.mkdir()
    try:
        for lado in (16, 32, 128, 256):
            for escala, sufijo in ((1, ""), (2, "@2x")):
                subprocess.run(["sips", "-z", str(lado * escala), str(lado * escala), str(APP / "logo.png"), "--out",
                                str(set_ / f"icon_{lado}x{lado}{sufijo}.png")], check=True, capture_output=True)
        subprocess.run(["iconutil", "-c", "icns", str(set_), "-o", str(APP_MAC / "Contents/Resources/horas.icns")], check=True, capture_output=True)
    except (OSError, subprocess.CalledProcessError):
        print("Aviso: no se pudo crear el icono; el lanzador usará el genérico.")
    finally:
        shutil.rmtree(set_, ignore_errors=True)


def agente_mac():
    AGENTE_MAC.parent.mkdir(parents=True, exist_ok=True)
    AGENTE_MAC.write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>Label</key><string>app.horas.servidor</string>
<key>ProgramArguments</key><array><string>{python()}</string><string>{APP / "horas.py"}</string><string>servidor</string></array>
<key>RunAtLoad</key><true/><key>KeepAlive</key><true/>
<key>WorkingDirectory</key><string>{BASE}</string>
</dict></plist>
""", encoding="utf-8")
    dominio = f"gui/{os.getuid()}"
    subprocess.run(["launchctl", "bootout", dominio, str(AGENTE_MAC)], check=False, capture_output=True)
    subprocess.run(["launchctl", "bootstrap", dominio, str(AGENTE_MAC)], check=False, capture_output=True)


# ---------- instalar y desinstalar ----------
def copiar_app():
    """Copia la aplicación a su carpeta, para que la descarga se pueda borrar después."""
    origen = AQUI
    if origen.resolve() == APP.resolve():
        return
    BASE.mkdir(parents=True, exist_ok=True)
    if not WIN:
        BASE.chmod(0o700)
    nuevo = BASE / "app.nueva"
    shutil.rmtree(nuevo, ignore_errors=True)
    shutil.copytree(origen, nuevo, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.rmtree(APP, ignore_errors=True)
    nuevo.rename(APP)


def instalar(sin_abrir=False):
    if sys.version_info < (3, 10):  # noqa: UP036 (aviso claro a quien lo lance con un Python antiguo)
        sys.exit("Horas necesita Python 3.10 o posterior.")
    if WIN:
        parar_windows()
    copiar_app()
    if WIN:
        menu, inicio = accesos_windows()
        acceso_directo(menu, "abrir")
        acceso_directo(inicio, "servidor")
        if not identidad_windows("acceso", Ruta=str(menu)):
            print("Aviso: no se pudo preparar el acceso para anclarlo a la barra de tareas.")
    elif MAC:
        agente_mac()
        app_mac()
    else:
        SERVICIO_LINUX.parent.mkdir(parents=True, exist_ok=True)
        LANZADOR_LINUX.parent.mkdir(parents=True, exist_ok=True)
        SERVICIO_LINUX.write_text(f'[Unit]\nDescription=Horas (registro personal de jornada)\n[Service]\nExecStart="{python()}" "{APP / "horas.py"}" servidor\n'
                                  "Restart=always\nRestartSec=3\n[Install]\nWantedBy=default.target\n", encoding="utf-8")
        LANZADOR_LINUX.write_text(f'[Desktop Entry]\nType=Application\nName=Horas\nComment=Tiempo real de trabajo: jornada, pausas y resúmenes\n'
                                  f'Exec="{python()}" "{APP / "horas.py"}" abrir\nIcon={APP / "logo.png"}\nStartupWMClass=chrome-localhost__-Default\n'
                                  "Categories=Office;Utility;\n", encoding="utf-8")
        for orden in (["daemon-reload"], ["enable", "horas.service"], ["restart", "horas.service"]):
            subprocess.run(["systemctl", "--user", *orden], check=False)
        subprocess.run(["update-desktop-database", str(LANZADOR_LINUX.parent)], check=False, capture_output=True)
    if not arrancar():
        sys.exit("Instalado, pero el servidor no responde. Prueba a cerrar sesión y volver a entrar.")
    donde = "el menú Inicio" if WIN else "Aplicaciones (en tu carpeta de usuario)" if MAC else "tus aplicaciones"
    print(f"Horas instalada. Búscala en {donde}. Tus datos se guardan en {DATOS}")
    if not sin_abrir:
        abrir()


def desinstalar():
    if WIN:
        for x in accesos_windows():
            x.unlink(missing_ok=True)
        parar_windows()
    elif MAC:
        subprocess.run(["launchctl", "bootout", f"gui/{os.getuid()}", str(AGENTE_MAC)], check=False, capture_output=True)
        AGENTE_MAC.unlink(missing_ok=True)
        shutil.rmtree(APP_MAC, ignore_errors=True)
    else:
        subprocess.run(["systemctl", "--user", "disable", "--now", "horas.service"], check=False)
        SERVICIO_LINUX.unlink(missing_ok=True)
        LANZADOR_LINUX.unlink(missing_ok=True)
        subprocess.run(["systemctl", "--user", "daemon-reload"], check=False)
    print(f"Horas desinstalada. Tus datos siguen en {DATOS}; bórralos si ya no los quieres.")


if __name__ == "__main__":
    orden = sys.argv[1] if len(sys.argv) > 1 else "abrir"
    if orden == "instalar":
        instalar("--sin-abrir" in sys.argv)
    elif orden in ("servidor", "abrir", "desinstalar"):
        {"servidor": servidor, "abrir": abrir, "desinstalar": desinstalar}[orden]()
    else:
        sys.exit(__doc__)
