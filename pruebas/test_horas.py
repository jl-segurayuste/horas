import datetime as dt
import json
import os
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "app"))
import horas as h

RELOJ = [dt.datetime(2026, 12, 15, 8, 0, 0)]


@pytest.fixture(autouse=True)
def entorno(monkeypatch, tmp_path):
    monkeypatch.setattr(h, "DATOS", tmp_path)
    monkeypatch.setattr(h, "ahora", lambda: RELOJ[0])
    RELOJ[0] = dt.datetime(2026, 12, 15, 8, 0, 0)


def a(d, que, hora, motivo="", nota=""):
    RELOJ[0] = RELOJ[0].replace(hour=int(hora[:2]), minute=int(hora[3:5]))
    return h.accion(d, que, motivo, nota)


def test_jornada_completa_con_pausa_y_retomada():
    d = h.leer()
    a(d, "empezar", "08:00")
    a(d, "pausar", "10:00", "Desayuno")
    a(d, "reanudar", "10:20")
    a(d, "terminar", "14:00")
    a(d, "retomar", "16:00")
    a(d, "terminar", "17:00")
    dia = d["dias"]["2026-12-15"]
    assert dia["tramos"] == [["08:00:00", "10:00:00"], ["10:20:00", "14:00:00"], ["16:00:00", "17:00:00"]]
    assert dia["pausas"] == [["10:00:00", "10:20:00", "Desayuno"], ["14:00:00", "16:00:00", "Retomada"]]
    assert dia["fin"] is True
    h.guardar(d)
    assert h.leer() == d
    if os.name != "nt":
        assert oct(os.stat(h.archivo()).st_mode & 0o777) == "0o600"


@pytest.mark.parametrize("que", ["pausar", "reanudar", "terminar", "retomar"])
def test_acciones_no_validas_sin_empezar(que):
    with pytest.raises(ValueError):
        a(h.leer(), que, "09:00")


def test_terminar_en_pausa_acaba_al_empezar_la_pausa():
    d = h.leer()
    a(d, "empezar", "08:00")
    a(d, "pausar", "13:00", "Comida")
    a(d, "terminar", "15:00")
    dia = d["dias"]["2026-12-15"]
    assert dia["tramos"] == [["08:00:00", "13:00:00"]] and dia["pausas"] == []
    with pytest.raises(ValueError):
        a(d, "empezar", "16:00")


def test_dia_anterior_olvidado_se_cierra_y_se_marca():
    d = h.leer()
    a(d, "empezar", "08:00")
    RELOJ[0] = dt.datetime(2026, 12, 16, 7, 0)
    a(d, "empezar", "07:00")
    assert d["dias"]["2026-12-15"]["tramos"][-1] == ["08:00:00", "23:59:59"]
    assert d["dias"]["2026-12-15"]["revisar"] is True
    assert d["dias"]["2026-12-16"]["tramos"] == [["07:00:00", None]]


def test_editar_recalcula_pausas_y_quita_revisar():
    d = h.leer()
    a(d, "empezar", "08:00")
    a(d, "pausar", "10:00", "Café")
    a(d, "reanudar", "10:15")
    a(d, "terminar", "15:00")
    d["dias"]["2026-12-15"]["revisar"] = True
    h.editar(d, "2026-12-15", [["07:30", "10:00"], ["10:15", "15:30"]])
    dia = d["dias"]["2026-12-15"]
    assert dia["pausas"] == [["10:00:00", "10:15:00", "Café"]] and "revisar" not in dia
    h.editar(d, "2026-12-15", [])
    assert "2026-12-15" not in d["dias"]


@pytest.mark.parametrize("tramos", [[["10:00", "09:00"]], [["08:00", "12:00"], ["11:00", "13:00"]], [["25:00", "26:00"]], [["08:00", None]], [["x", "y"]]])
def test_editar_rechaza_errores(tramos):
    with pytest.raises(ValueError):
        h.editar(h.leer(), "2026-12-14", tramos)


def test_editar_futuro_y_objetivo():
    with pytest.raises(ValueError):
        h.editar(h.leer(), "2026-12-20", [["08:00", "09:00"]])
    with pytest.raises(ValueError):
        h.ajustes(h.leer(), 0)
    assert h.ajustes(h.leer(), 37.5)["objetivo"] == 37.5


def test_editar_sin_tramos_no_borra_el_dia():
    d = h.leer()
    a(d, "empezar", "08:00")
    with pytest.raises(ValueError):
        h.editar(d, "2026-12-15", None)
    assert "2026-12-15" in d["dias"]


def test_editar_sin_cambios_conserva_motivos_con_segundos():
    d = h.leer()
    h.editar(d, "2026-12-14", [["08:00", "11:39:15"], ["11:41:35", "15:00"]])
    d["dias"]["2026-12-14"]["pausas"][0][2] = "Baño"
    h.editar(d, "2026-12-14", [["08:00:00", "11:39:15"], ["11:41:35", "15:00:00"]])
    assert d["dias"]["2026-12-14"]["pausas"] == [["11:39:15", "11:41:35", "Baño"]]
    # si cambia la hora pero hay las mismas pausas, el motivo se mantiene por orden
    h.editar(d, "2026-12-14", [["08:00", "11:30"], ["11:45", "15:00"]])
    assert d["dias"]["2026-12-14"]["pausas"] == [["11:30:00", "11:45:00", "Baño"]]


def test_la_copia_del_dia_es_la_de_antes_del_primer_cambio():
    d = h.leer()
    a(d, "empezar", "08:00")
    h.guardar(d)
    RELOJ[0] = dt.datetime(2026, 12, 16, 9, 0)
    a(d, "empezar", "09:00")
    h.guardar(d)
    a(d, "pausar", "10:00")
    h.guardar(d)
    copia = json.loads((h.DATOS / "copias" / "horas-2026-12-16.json").read_text("utf-8"))
    assert "2026-12-16" not in copia["dias"]


def test_archivo_danado_da_un_error_claro():
    h.DATOS.mkdir(parents=True, exist_ok=True)
    h.archivo().write_text("{roto", "utf-8")
    with pytest.raises(RuntimeError, match="copias"):
        h.leer()


def test_ajustes_rechaza_booleanos():
    with pytest.raises(ValueError):
        h.ajustes(h.leer(), True)


@pytest.fixture
def servidor(monkeypatch):
    import http.client
    import threading
    from http.server import ThreadingHTTPServer
    srv = ThreadingHTTPServer(("127.0.0.1", 0), h.Peticion)
    puerto = srv.server_address[1]
    monkeypatch.setattr(h, "HOSTS", {f"localhost:{puerto}"})
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    def pedir(metodo, ruta, cuerpo=None, cabeceras=None):
        c = http.client.HTTPConnection("127.0.0.1", puerto, timeout=5)
        c.request(metodo, ruta, body=cuerpo, headers={"Host": f"localhost:{puerto}", **(cabeceras or {})})
        r = c.getresponse()
        return r.status, json.loads(r.read() or b"null") if r.getheader("Content-Type", "").startswith("application/json") else None
    yield pedir
    srv.shutdown()


def test_servidor_protege_y_valida(servidor):
    assert servidor("GET", "/api/datos")[0] == 200
    assert servidor("POST", "/api/accion", b'{"accion":"empezar"}')[0] == 403
    x = {"X-Horas": "1"}
    assert servidor("POST", "/api/accion", b"[1]", x)[0] == 400
    # Sin cuerpo: si se manda y el servidor no lo lee, Windows corta la conexión antes de la respuesta.
    assert servidor("POST", "/api/accion", None, {**x, "Content-Length": "-1"})[0] == 400
    codigo, datos = servidor("POST", "/api/accion", b'{"accion":"empezar"}', x)
    assert codigo == 200 and datos["dias"]["2026-12-15"]["tramos"] == [["08:00:00", None]]
    h.archivo().write_text("{roto", "utf-8")
    codigo, datos = servidor("GET", "/api/datos")
    assert codigo == 500 and "copias" in datos["error"]


def test_servidor_rechaza_horas_y_fechas_con_salto_y_json_muy_anidado(servidor):
    x = {"X-Horas": "1"}
    malos = [("dia", {"fecha": "2026-12-14\n", "tramos": [["08:00", "09:00"]]}),
             ("dia", {"fecha": "2026-12-14", "tramos": [["08:00\n", "09:00"]]}),
             ("dia", {"fecha": "2026-12-14", "tramos": [["08:00", "09:00:00\n"]]}),
             ("dia", {"fecha": "2026-12-14", "tramos": [["0٨:00", "09:00"]]}),
             ("libres", {"fechas": ["2026-12-14\n"], "tipo": "festivo"})]
    for ruta, cuerpo in malos:
        assert servidor("POST", f"/api/{ruta}", json.dumps(cuerpo).encode(), x)[0] == 400, cuerpo
    assert servidor("POST", "/api/dia", b"[" * 90_000, x)[0] == 400
    assert servidor("GET", "/api/datos")[1]["dias"] == {}


def test_notas_cambio_de_tarea_y_reanudar_sigue_con_la_misma():
    d = h.leer()
    a(d, "empezar", "08:00")
    h.accion(d, "cambiar", nota="Correo")  # recién empezado: solo pone la nota
    a(d, "cambiar", "09:00", nota="Informe")
    a(d, "cambiar", "09:01", nota="Informe")  # misma tarea: nada
    a(d, "pausar", "10:00", "Café")
    a(d, "reanudar", "10:10")
    a(d, "terminar", "11:00")
    dia = d["dias"]["2026-12-15"]
    assert dia["tramos"] == [["08:00:00", "09:00:00", "Correo"], ["09:00:00", "10:00:00", "Informe"], ["10:10:00", "11:00:00", "Informe"]]
    assert dia["pausas"] == [["10:00:00", "10:10:00", "Café"]]
    with pytest.raises(ValueError):
        a(d, "cambiar", "12:00", nota="Otra")


def test_anotar_tramos_y_pausas_y_editar_conserva_notas():
    d = h.leer()
    a(d, "empezar", "08:00")
    a(d, "pausar", "10:00", "Otro")
    a(d, "reanudar", "10:30")
    a(d, "terminar", "12:00")
    h.anotar(d, "2026-12-15", "tramo", 1, "  Reunión   de equipo ")
    h.anotar(d, "2026-12-15", "pausa", 0, "Guardería")
    dia = d["dias"]["2026-12-15"]
    assert dia["tramos"][1] == ["10:30:00", "12:00:00", "Reunión de equipo"] and dia["pausas"][0][2] == "Guardería"
    h.anotar(d, "2026-12-15", "tramo", 1, "")
    assert dia["tramos"][1] == ["10:30:00", "12:00:00"]
    for malo in [("tramo", 5), ("pausa", True), ("nada", 0)]:
        with pytest.raises(ValueError):
            h.anotar(d, "2026-12-15", malo[0], malo[1], "x")
    h.editar(d, "2026-12-15", [["08:00", "10:00", "Correo"], ["10:30", "12:15"]])
    dia = d["dias"]["2026-12-15"]
    assert dia["tramos"] == [["08:00:00", "10:00:00", "Correo"], ["10:30:00", "12:15:00"]] and dia["pausas"][0][2] == "Guardería"


def test_referencias_por_defecto_y_validacion():
    d = h.leer()
    assert d["referencias"]["motivos"]["Baño"] == {"tipo": "descanso", "vez": 5, "dia": 20}
    h.referencias(d, {"motivos": {" Guardería ": {"tipo": "obligacion", "vez": 90, "dia": None}}, "cortas_dia": 45, "sin_parar": None})
    assert d["referencias"] == {"motivos": {"Guardería": {"tipo": "obligacion", "vez": 90, "dia": None}}, "cortas_dia": 45, "sin_parar": None}
    h.guardar(d)
    assert h.leer()["referencias"]["cortas_dia"] == 45
    for malo in [{"motivos": {"Otro": {"tipo": "descanso"}}}, {"motivos": {"Café": {"tipo": "x"}}},
                 {"motivos": {"Café": {"tipo": "descanso", "vez": 0}}}, {"motivos": {"Café": {"tipo": "descanso", "dia": True}}},
                 {"motivos": []}, None]:
        with pytest.raises(ValueError):
            h.referencias(d, malo)


def test_comparar_con_descansos_o_neto():
    d = h.leer()
    assert d["comparar"] == "descansos"
    assert h.ajustes(d, comparar="neto")["comparar"] == "neto" and d["objetivo"] == 40
    with pytest.raises(ValueError):
        h.ajustes(d, comparar="bruto")
    with pytest.raises(ValueError):
        h.ajustes(d)


def test_tareas_guardadas_sin_duplicados():
    d = h.leer()
    assert d["tareas"] == []
    a(d, "empezar", "08:00", nota="Revisión de código")
    a(d, "cambiar", "09:00", nota="Correo")
    a(d, "cambiar", "10:00", nota="revision de CODIGO")
    dia = d["dias"]["2026-12-15"]
    assert dia["tramos"][-1] == ["10:00:00", None, "Revisión de código"]
    assert d["tareas"] == ["Revisión de código", "Correo"]
    h.anotar(d, "2026-12-15", "tramo", 1, "Informe")
    assert d["tareas"][0] == "Informe"
    h.tareas(d, ["Correo", " correo ", "", 5, "Informe"])
    assert d["tareas"] == ["Correo", "Informe"]
    with pytest.raises(ValueError):
        h.tareas(d, "Correo")


def test_tareas_se_rellenan_con_las_ya_anotadas(tmp_path):
    (tmp_path / "horas.json").write_text(json.dumps({"dias": {"2026-12-14": {"tramos": [["08:00:00", "09:00:00", "A"], ["09:00:00", "10:00:00", "B"]], "pausas": [], "fin": True}}}))
    assert h.leer()["tareas"] == ["B", "A"]


def test_dias_libres():
    d = h.leer()
    assert d["libres"] == {}
    h.libres(d, ["2026-12-24", "2026-12-25"], "vacaciones", "  Navidad ")
    assert d["libres"]["2026-12-25"] == {"tipo": "vacaciones", "nota": "Navidad"}
    h.libres(d, ["2026-12-25"], "festivo")
    assert d["libres"]["2026-12-25"]["tipo"] == "festivo"
    h.libres(d, ["2026-12-24"], None)
    assert list(d["libres"]) == ["2026-12-25"]
    for malo in [([], "festivo"), (["2026-02-30"], "festivo"), (["2026-12-24"], "puente"), ("2026-12-24", "festivo")]:
        with pytest.raises(ValueError):
            h.libres(d, *malo)


def test_corregir_horas_en_pausa_conserva_la_pausa_abierta():
    d = h.leer()
    a(d, "empezar", "08:00")
    a(d, "pausar", "10:00", "Desayuno")
    RELOJ[0] = RELOJ[0].replace(hour=10, minute=10)
    h.editar(d, "2026-12-15", [["07:45", "10:00"]])
    dia = d["dias"]["2026-12-15"]
    assert h.estado(dia) == "pausa" and dia["pausas"] == [["10:00:00", None, "Desayuno"]]
    a(d, "reanudar", "10:20")
    assert d["dias"]["2026-12-15"]["pausas"] == [["10:00:00", "10:20:00", "Desayuno"]]


def test_exportar_csv_con_tramos_pausas_y_libres():
    d = h.leer()
    a(d, "empezar", "08:00", nota="=Informe")
    a(d, "pausar", "10:00", "Café")
    a(d, "reanudar", "10:15")
    a(d, "terminar", "12:00")
    h.libres(d, ["2026-12-08"], "festivo", "Inmaculada")
    h.libres(d, ["2025-12-25"], "festivo", "Navidad")
    csv = h.exportar(d, "2026")
    assert csv.startswith("\ufefffecha;tipo;inicio;fin;minutos;tarea o motivo\r\n")
    filas = csv.lstrip("\ufeff").splitlines()[1:]
    assert filas == [
        "2026-12-08;festivo;;;;Inmaculada",
        "2026-12-15;trabajo;08:00:00;10:00:00;120;'=Informe",
        "2026-12-15;pausa;10:00:00;10:15:00;15;Café",
        "2026-12-15;trabajo;10:15:00;12:00:00;105;'=Informe",
    ]
    assert "2025-12-25" in h.exportar(d)
    with pytest.raises(ValueError):
        h.exportar(d, "2026; x")


def test_exportar_csv_dia_en_marcha_cuenta_hasta_ahora():
    d = h.leer()
    a(d, "empezar", "08:00")
    RELOJ[0] = RELOJ[0].replace(hour=9, minute=30)
    assert h.exportar(d).splitlines()[1] == "2026-12-15;trabajo;08:00:00;;90;"
