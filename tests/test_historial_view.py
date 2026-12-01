from datetime import datetime, timedelta
import tkinter as tk
from unittest.mock import Mock, patch

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app.database.base import Base
from app.gui.historial_view import HistorialView
from app.models.estadia_model import Estadia
from app.services.estacionamiento_service import EstacionamientoService


class TablaSimulada:
    """Sustituye únicamente el control gráfico para ejecutar sin pantalla."""

    def __init__(self):
        self.filas = {}
        self.siguiente_id = 0

    def get_children(self):
        return tuple(self.filas)

    def delete(self, fila):
        del self.filas[fila]

    def insert(self, padre, posicion, values):
        self.siguiente_id += 1
        self.filas[self.siguiente_id] = values


@pytest.fixture
def servicio():
    engine = create_engine("sqlite:///:memory:")

    @event.listens_for(engine, "connect")
    def activar_claves_foraneas(conexion, registro):
        conexion.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    try:
        with Session(engine) as session:
            yield EstacionamientoService(session)
    finally:
        engine.dispose()


@pytest.fixture
def historial(servicio):
    minuto = servicio.vehiculos.guardar("ABC123")
    diario = servicio.vehiculos.guardar("DEF456")
    mensual = servicio.vehiculos.guardar("GHI789")
    suscripcion = servicio.suscripciones.guardar(
        mensual.id, datetime(2026, 11, 1), datetime(2026, 12, 1)
    )
    servicio.pagos.guardar(60000, suscripcion_id=suscripcion.id)

    for vehiculo, modalidad, suscripcion_id, ingreso, salida, montos in (
        (
            minuto, "minuto", None, datetime(2026, 11, 21, 10),
            datetime(2026, 11, 21, 10, 2), (60,)
        ),
        (
            mensual, None, suscripcion.id, datetime(2026, 11, 22, 8),
            datetime(2026, 11, 22, 9), ()
        ),
        (mensual, None, suscripcion.id, datetime(2026, 11, 23, 8), None, ()),
        (
            diario, "diaria", None, datetime(2026, 11, 24, 8),
            datetime(2026, 11, 25, 8), (5000, 2500)
        ),
        (minuto, "minuto", None, datetime(2026, 11, 25, 8), None, ())
    ):
        estadia = servicio.estadias.registrar_entrada(
            vehiculo.id,
            suscripcion_id=suscripcion_id,
            fecha_entrada=ingreso,
            modalidad=modalidad
        )
        estadia.fecha_salida = salida
        for monto in montos:
            servicio.pagos.guardar(monto, estadia_id=estadia.id)
    servicio.session.commit()
    return servicio


@pytest.fixture
def vista(servicio, monkeypatch):
    interprete = tk.Tcl()
    vista = HistorialView.__new__(HistorialView)
    vista.servicio = servicio
    vista.patente = tk.StringVar(master=interprete)
    vista.modalidad = tk.StringVar(master=interprete, value="Todas")
    vista.estado = tk.StringVar(master=interprete, value="Todos")
    vista.fecha_inicio = tk.StringVar(master=interprete)
    vista.fecha_fin = tk.StringVar(master=interprete)
    vista.contador = tk.StringVar(master=interprete)
    vista.entrada_patente = Mock()
    vista.tabla = TablaSimulada()
    vista.error = Mock()
    monkeypatch.setattr("app.gui.historial_view.messagebox.showerror", vista.error)
    return vista


def test_servicio_delega_y_devuelve_estadias_ordenadas(historial):
    with patch.object(
        historial.estadias, "listar_todas", wraps=historial.estadias.listar_todas
    ) as consulta:
        estadias = historial.listar_historial()
        consulta.assert_called_once_with()
    assert len(estadias) == 5
    assert all(isinstance(estadia, Estadia) for estadia in estadias)
    assert [estadia.fecha_entrada.day for estadia in estadias] == [25, 24, 23, 22, 21]


def test_columnas_estados_fechas_y_pagos_reales(vista, historial):
    vista.actualizar()
    assert list(vista.tabla.filas.values()) == [
        ("ABC123", "25/11/2026 08:00:00", "--", "Por minuto", "Activo", "--"),
        (
            "DEF456", "24/11/2026 08:00:00", "25/11/2026 08:00:00",
            "Diario", "Finalizado", "$7.500"
        ),
        ("GHI789", "23/11/2026 08:00:00", "--", "Mensual", "Activo", "$0"),
        (
            "GHI789", "22/11/2026 08:00:00", "22/11/2026 09:00:00",
            "Mensual", "Finalizado", "$0"
        ),
        (
            "ABC123", "21/11/2026 10:00:00", "21/11/2026 10:02:00",
            "Por minuto", "Finalizado", "$60"
        )
    ]
    assert vista.contador.get() == "Registros encontrados: 5"
    vista.error.assert_not_called()


@pytest.mark.parametrize("patente,modalidad,estado,cantidad", [
    (" abc ", "Todas", "Todos", 2),
    ("", "Por minuto", "Todos", 2),
    ("", "Diario", "Todos", 1),
    ("", "Mensual", "Todos", 2),
    ("", "Todas", "Activo", 2),
    ("", "Todas", "Finalizado", 3),
    ("ghi", "Mensual", "Finalizado", 1),
    ("ABC123", "Por minuto", "Activo", 1),
    ("ABC123", "Diario", "Todos", 0),
    ("XYZ999", "Todas", "Todos", 0)
])
def test_filtros_y_contador(vista, historial, patente, modalidad, estado, cantidad):
    vista.patente.set(patente)
    vista.modalidad.set(modalidad)
    vista.estado.set(estado)
    vista._buscar()
    assert len(vista.tabla.filas) == cantidad
    assert vista.contador.get() == f"Registros encontrados: {cantidad}"
    vista.error.assert_not_called()


def test_actualizar_y_limpiar_filtros(vista, historial):
    vista.patente.set("GHI")
    vista.modalidad.set("Mensual")
    vista.estado.set("Activo")
    vista.fecha_inicio.set("23/11/2026")
    vista.fecha_fin.set("23/11/2026")
    vista._buscar()
    assert len(vista.tabla.filas) == 1
    vista.actualizar()
    assert len(vista.tabla.filas) == 1
    vista._limpiar()
    assert vista.patente.get() == ""
    assert vista.modalidad.get() == "Todas"
    assert vista.estado.get() == "Todos"
    assert vista.fecha_inicio.get() == vista.fecha_fin.get() == ""
    assert len(vista.tabla.filas) == 5
    assert vista.contador.get() == "Registros encontrados: 5"
    vista.entrada_patente.focus_set.assert_called_once_with()


@pytest.mark.parametrize("inicio,fin,ingresos", [
    ("24/11/2026", "24/11/2026", [24]),
    ("24/11/2026", "25/11/2026", [25, 24]),
    ("24/11/2026", "", [25, 24]),
    ("", "22/11/2026", [22, 21]),
    ("26/11/2026", "31/12/9999", []),
])
def test_filtra_por_fechas_de_ingreso(vista, historial, inicio, fin, ingresos):
    vista.fecha_inicio.set(inicio)
    vista.fecha_fin.set(fin)
    vista._buscar()

    dias = [
        datetime.strptime(fila[1], "%d/%m/%Y %H:%M:%S").day
        for fila in vista.tabla.filas.values()
    ]
    assert dias == ingresos
    vista.error.assert_not_called()


@pytest.mark.parametrize("inicio,fin", [
    ("31/11/2026", ""),
    ("", "2026-11-25"),
    ("25/11/2026", "24/11/2026"),
])
def test_rechaza_fechas_invalidas_sin_consultar(vista, historial, inicio, fin):
    vista.actualizar()
    vista.fecha_inicio.set(inicio)
    vista.fecha_fin.set(fin)

    with patch.object(vista.servicio, "listar_historial") as consulta:
        vista._buscar()
        consulta.assert_not_called()

    assert not vista.tabla.filas
    assert vista.contador.get() == "Revise las fechas de ingreso"
    vista.error.assert_called_once()
    assert vista.error.call_args.args[0] == "Fechas inválidas"


def test_consulta_solo_lee_y_no_duplica_cobros_mensuales(vista, historial):
    motor = historial.session.get_bind()
    sentencias = []

    def registrar_sql(conexion, cursor, sentencia, parametros, contexto, varios):
        sentencias.append(sentencia)

    event.listen(motor, "before_cursor_execute", registrar_sql)
    try:
        vista.actualizar()
        vista.actualizar()
    finally:
        event.remove(motor, "before_cursor_execute", registrar_sql)
    assert sentencias
    assert all(sql.lstrip().upper().startswith("SELECT") for sql in sentencias)
    assert len(vista.tabla.filas) == 5
    mensualidades = [fila for fila in vista.tabla.filas.values() if fila[3] == "Mensual"]
    assert [fila[5] for fila in mensualidades] == ["$0", "$0"]
    pagos = historial.pagos.listar_todos()
    assert len(pagos) == 4
    assert sum(pago.monto for pago in pagos) == 67560


def test_refleja_salida_e_ingreso_reales(vista, historial):
    activa = historial.estadias.obtener_activa_por_vehiculo(
        historial.vehiculos.obtener_por_patente("ABC123").id
    )
    activa.fecha_entrada = datetime.now() - timedelta(seconds=10)
    historial.session.commit()
    historial.registrar_salida("ABC123")
    vista.patente.set("ABC123")
    vista._buscar()
    assert len(vista.tabla.filas) == 2
    assert all(fila[4] == "Finalizado" for fila in vista.tabla.filas.values())
    assert "$30" in [fila[5] for fila in vista.tabla.filas.values()]

    historial.registrar_entrada("ABC123", "diaria")
    vista.actualizar()
    assert len(vista.tabla.filas) == 3
    assert vista.contador.get() == "Registros encontrados: 3"
    assert any(
        fila[3:] == ("Diario", "Activo", "--")
        for fila in vista.tabla.filas.values()
    )
    vista.error.assert_not_called()


def test_finalizada_sin_pagos_no_inventa_cobros(vista, historial):
    estadia = historial.estadias.obtener_activa_por_vehiculo(
        historial.vehiculos.obtener_por_patente("ABC123").id
    )
    estadia.fecha_salida = estadia.fecha_entrada + timedelta(hours=1)
    historial.session.commit()
    vista.actualizar()
    assert list(vista.tabla.filas.values())[0][4:] == ("Finalizado", "$0")


def test_historial_vacio(vista):
    vista.actualizar()
    assert not vista.tabla.filas
    assert vista.contador.get() == "Registros encontrados: 0"
    vista.error.assert_not_called()


@pytest.mark.parametrize("patente", ["ABCDEFG", "ABC-12", "ÁBC123"])
def test_buscar_valida_patente(vista, patente):
    vista.patente.set(patente)
    with patch.object(vista.servicio, "listar_historial") as consulta:
        vista._buscar()
        consulta.assert_not_called()
    vista.error.assert_called_once()


def test_sin_conexion(vista):
    vista.servicio = None
    vista.actualizar()
    assert vista.contador.get() == "Registros encontrados: sin conexión"
    vista.error.assert_not_called()
    vista._buscar()
    vista.error.assert_called_once()


def test_error_de_consulta(vista):
    with patch.object(
        vista.servicio, "listar_historial", side_effect=RuntimeError("Error de prueba")
    ):
        vista.actualizar()
    assert vista.contador.get() == "No se pudo consultar el historial"
    vista.error.assert_called_once()
