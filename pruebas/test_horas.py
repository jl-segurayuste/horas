import datetime as dt
import json
import os
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "app"))
import horas as h  # noqa: E402

RELOJ = [dt.datetime(2026, 12, 15, 8, 0, 0)]


@pytest.fixture(autouse=True)
def entorno(monkeypatch, tmp_path):
    monkeypatch.setattr(h, "DATOS", tmp_path)
    monkeypatch.setattr(h, "ahora", lambda: RELOJ[0])
    RELOJ[0] = dt.datetime(2026, 12, 15, 8, 0, 0)


def a(d, que, hora, motivo=""):
    RELOJ[0] = RELOJ[0].replace(hour=int(hora[:2]), minute=int(hora[3:5]))
    return h.accion(d, que, motivo)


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
