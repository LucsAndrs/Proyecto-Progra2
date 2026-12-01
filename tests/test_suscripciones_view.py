from datetime import date, datetime, timedelta
import tkinter as tk
from unittest.mock import Mock, patch

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app.database.base import Base
from app.gui.historial_view import HistorialView
from app.gui.ingresos_view import IngresosView
from app.gui.reportes_view import ReportesView
from app.gui.salidas_view import SalidasView
from app.gui.suscripciones_view import SuscripcionesView
from app.services.estacionamiento_service import EstacionamientoService


class TablaSimulada:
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
            servicio = EstacionamientoService(session)
            servicio.registrar_vehiculo("ABC123", "912345678")
            yield servicio
    finally:
        engine.dispose()


@pytest.fixture
def crear_vista(servicio, monkeypatch):
    interprete = tk.Tcl()
    error, aviso, confirmar = Mock(), Mock(), Mock(return_value=True)
    monkeypatch.setattr("tkinter.messagebox.showerror", error)
    monkeypatch.setattr("tkinter.messagebox.showinfo", aviso)
    monkeypatch.setattr("tkinter.messagebox.askyesno", confirmar)

    def crear(clase, **variables):
        vista = clase.__new__(clase)
        vista.servicio = servicio
        vista.error, vista.aviso, vista.confirmar = error, aviso, confirmar
        vista.entrada_patente = Mock()
        vista.tabla = TablaSimulada()
        for nombre, valor in variables.items():
            setattr(vista, nombre, tk.StringVar(master=interprete, value=valor))
        return vista

    crear.interprete = interprete
    return crear


@pytest.fixture
def vista(crear_vista):
    return crear_vista(
        SuscripcionesView,
        patente=" abc123 ", fecha_inicio="01/01/2000",
        detalle_patente="--", detalle_inicio="--",
        detalle_vencimiento="--", estado="--", monto="--"
    )


def test_contratacion_fecha_automatica_y_detalle(vista, servicio):
    antes = datetime.now()
    vista._contratar()
    despues = datetime.now()
    suscripcion, = servicio.suscripciones.listar_por_vehiculo(1)
    pago, = servicio.pagos.listar_todos()
    assert antes <= suscripcion.fecha_inicio <= despues
    assert suscripcion.fecha_fin - suscripcion.fecha_inicio == timedelta(days=30)
    assert vista.fecha_inicio.get() == suscripcion.fecha_inicio.strftime("%d/%m/%Y")
    assert vista.detalle_patente.get() == "ABC123"
    assert vista.detalle_inicio.get() == vista.fecha_inicio.get()
    assert vista.detalle_vencimiento.get() == suscripcion.fecha_fin.strftime("%d/%m/%Y")
    assert vista.estado.get() == "Vigente"
    assert vista.monto.get() == "$60.000"
    assert pago.suscripcion_id == suscripcion.id
    assert pago.estadia_id is None
    vista.error.assert_not_called()
    vista.aviso.assert_called_once()


def test_fecha_es_solo_lectura(vista):
    with (
        patch("app.gui.suscripciones_view.ttk.Frame"),
        patch("app.gui.suscripciones_view.ttk.Label"),
        patch("app.gui.suscripciones_view.ttk.Button"),
        patch("app.gui.suscripciones_view.ttk.Entry") as entrada
    ):
        vista._crear_interfaz()
    fechas = [
        llamada.kwargs for llamada in entrada.call_args_list
        if llamada.kwargs["textvariable"] is vista.fecha_inicio
    ]
    assert len(fechas) == 1
    assert fechas[0]["state"] == "readonly"


def test_monto_procede_del_pago(vista, monkeypatch):
    monkeypatch.setattr("app.services.suscripcion_service.TARIFA_MENSUAL", 73500)
    vista._contratar()
    assert vista.monto.get() == "$73.500"
    vista.error.assert_not_called()


def test_rechaza_duplicada_sin_nuevos_pagos(vista, servicio):
    vista._contratar()
    vista._contratar()
    assert len(servicio.suscripciones.listar_por_vehiculo(1)) == 1
    assert len(servicio.pagos.listar_todos()) == 1
    vista.error.assert_called_once()
    assert "superpuesto" in vista.error.call_args.args[1]
    assert vista.monto.get() == "--"


def test_circuito_mensual_completo_sin_cobros_duplicados(vista, crear_vista, servicio):
    vista._contratar()
    suscripcion, = servicio.suscripciones.listar_por_vehiculo(1)
    ingresos = crear_vista(
        IngresosView, patente="ABC123", modalidad="Por minuto", contador=""
    )
    ingresos._registrar()
    estadia, = servicio.listar_vehiculos_activos()
    assert estadia.suscripcion_id == suscripcion.id
    assert estadia.modalidad is None
    assert list(ingresos.tabla.filas.values())[0][2:] == ("Mensual", "Activo")
    assert ingresos.contador.get() == "Vehículos dentro: 1"

    historial = crear_vista(
        HistorialView,
        patente="",
        modalidad="Todas",
        estado="Todos",
        fecha_inicio="",
        fecha_fin="",
        contador="",
    )
    historial.actualizar()
    assert list(historial.tabla.filas.values())[0][3:] == ("Mensual", "Activo", "$0")

    salidas = crear_vista(
        SalidasView, patente="ABC123", detalle_patente="", fecha_ingreso="",
        fecha_salida="", modalidad="", duracion="", total=""
    )
    salidas._registrar_salida()
    assert salidas.modalidad.get() == "Mensual"
    assert salidas.total.get() == "$0"
    assert estadia.fecha_salida is not None
    assert estadia.pagos == []
    assert servicio.listar_vehiculos_activos() == []
    ingresos.actualizar()
    assert ingresos.contador.get() == "Vehículos dentro: 0"
    historial.actualizar()
    assert list(historial.tabla.filas.values())[0][3:] == ("Mensual", "Finalizado", "$0")

    # Una segunda estadía cubierta tampoco debe crear otro pago.
    servicio.registrar_entrada("ABC123", "diaria")
    _, pago_salida = servicio.registrar_salida("ABC123")
    assert pago_salida is None
    pago, = servicio.pagos.listar_todos()
    assert pago.suscripcion_id == suscripcion.id
    assert pago.monto == 60000

    reportes = crear_vista(ReportesView, fecha_inicio="", fecha_fin="", contador="")
    reportes.totales = {
        clave: tk.StringVar(master=crear_vista.interprete)
        for clave in ("minuto", "diaria", "mensual", "total")
    }
    reportes.actualizar()
    assert reportes.totales["mensual"].get() == "$60.000"
    assert reportes.totales["total"].get() == "$60.000"
    assert reportes.totales["minuto"].get() == "$0"
    assert reportes.totales["diaria"].get() == "$0"
    assert reportes.contador.get() == "Movimientos: 1"
    fila, = reportes.tabla.filas.values()
    assert fila[0] == "ABC123"
    assert fila[2:] == ("Mensualidad", "$60.000")
    vista.error.assert_not_called()


def test_cancelar_no_contrata(vista, servicio):
    vista.confirmar.return_value = False
    vista._contratar()
    assert servicio.suscripciones.listar_por_vehiculo(1) == []
    assert servicio.pagos.listar_todos() == []
    vista.aviso.assert_not_called()
    vista.error.assert_not_called()


@pytest.mark.parametrize("patente", ["", "ABC12", "ABC-12", "ÁBC123", "ZZZ999"])
def test_patente_invalida_o_vehiculo_inexistente(vista, servicio, patente):
    vista.patente.set(patente)
    vista._contratar()
    assert servicio.pagos.listar_todos() == []
    assert servicio.suscripciones.listar_por_vehiculo(1) == []
    vista.error.assert_called_once()


def test_sin_servicio(vista):
    vista.servicio = None
    vista._contratar()
    vista.error.assert_called_once()
    vista.confirmar.assert_not_called()


def test_fallo_de_pago_revierte_suscripcion(vista, servicio):
    with patch(
        "app.services.suscripcion_service.PagoRepository.guardar",
        side_effect=RuntimeError("Fallo de prueba")
    ):
        vista._contratar()
    assert servicio.suscripciones.listar_por_vehiculo(1) == []
    assert servicio.pagos.listar_todos() == []
    vista.error.assert_called_once()
    vista.aviso.assert_not_called()


def test_limpiar_y_actualizar_fecha(vista):
    vista._contratar()
    vista._limpiar()
    assert vista.patente.get() == ""
    assert vista.fecha_inicio.get() == date.today().strftime("%d/%m/%Y")
    for nombre in ("detalle_patente", "detalle_inicio", "detalle_vencimiento", "estado", "monto"):
        assert getattr(vista, nombre).get() == "--"
    vista.entrada_patente.focus_set.assert_called_once()
    vista.fecha_inicio.set("01/01/2000")
    vista.actualizar()
    assert vista.fecha_inicio.get() == date.today().strftime("%d/%m/%Y")


@pytest.mark.parametrize("dias,estado", [(1, "Pendiente"), (-1, "Vigente"), (-30, "Vencida")])
def test_estado_segun_vigencia_real(vista, servicio, dias, estado):
    suscripcion, pago = servicio.contratar_mensualidad("ABC123")
    ahora = datetime.now()
    suscripcion.fecha_inicio = ahora + timedelta(days=dias)
    suscripcion.fecha_fin = suscripcion.fecha_inicio + timedelta(days=30)
    with patch("app.gui.suscripciones_view.datetime") as reloj:
        reloj.now.return_value = ahora
        vista._mostrar_detalle(suscripcion, pago)
    assert vista.estado.get() == estado
