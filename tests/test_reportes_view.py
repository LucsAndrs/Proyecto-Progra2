from datetime import datetime
from unittest.mock import Mock, patch
import tkinter as tk

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app.database.base import Base
from app.gui.reportes_view import ReportesView
from app.services.estacionamiento_service import EstacionamientoService


class TablaSimulada:
    """Permite probar la vista sin requerir un servidor gráfico."""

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
            minuto = servicio.vehiculos.guardar("ABC123")
            diario = servicio.vehiculos.guardar("DEF456")
            mensual = servicio.vehiculos.guardar("GHI789")
            estadia_minuto = servicio.estadias.registrar_entrada(
                minuto.id, modalidad="minuto"
            )
            estadia_diaria = servicio.estadias.registrar_entrada(
                diario.id, modalidad="diaria"
            )
            suscripcion = servicio.suscripciones.guardar(
                mensual.id, datetime(2026, 11, 1), datetime(2026, 12, 1)
            )
            # Varias estadías cubiertas no deben multiplicar la mensualidad.
            for dia in (21, 22):
                estadia = servicio.estadias.registrar_entrada(
                    mensual.id,
                    suscripcion_id=suscripcion.id,
                    fecha_entrada=datetime(2026, 11, dia)
                )
                servicio.estadias.registrar_salida(estadia)

            for monto, estadia_id, suscripcion_id, fecha in (
                (60, estadia_minuto.id, None, datetime(2026, 11, 20)),
                (
                    5000, estadia_diaria.id, None,
                    datetime(2026, 11, 20, 23, 59, 59, 999999)
                ),
                (60000, None, suscripcion.id, datetime(2026, 11, 21, 12)),
                (90, estadia_minuto.id, None, datetime(2026, 11, 22))
            ):
                pago = servicio.pagos.guardar(monto, estadia_id, suscripcion_id)
                pago.fecha_pago = fecha
            session.commit()
            yield servicio
    finally:
        engine.dispose()


@pytest.fixture
def vista(servicio, monkeypatch):
    # Se ejecutan los métodos reales con StringVar de Tcl y una tabla simulada.
    interprete = tk.Tcl()
    vista = ReportesView.__new__(ReportesView)
    vista.servicio = servicio
    vista.fecha_inicio = tk.StringVar(master=interprete)
    vista.fecha_fin = tk.StringVar(master=interprete)
    vista.totales = {
        clave: tk.StringVar(master=interprete, value="--")
        for clave in ("minuto", "diaria", "mensual", "total")
    }
    vista.contador = tk.StringVar(master=interprete)
    vista.tabla = TablaSimulada()
    vista.entrada_inicio = Mock()
    vista.error = Mock()
    monkeypatch.setattr("app.gui.reportes_view.messagebox.showerror", vista.error)
    return vista


def test_reporte_completo_sin_duplicar_mensualidades(vista):
    with patch.object(
        vista.servicio.pagos, "listar_todos",
        wraps=vista.servicio.pagos.listar_todos
    ) as consulta:
        vista._consultar()
        consulta.assert_called_once_with()

    assert {clave: valor.get() for clave, valor in vista.totales.items()} == {
        "minuto": "$150", "diaria": "$5.000",
        "mensual": "$60.000", "total": "$65.150"
    }
    assert vista.contador.get() == "Movimientos: 4"
    assert list(vista.tabla.filas.values()) == [
        ("ABC123", "22/11/2026 00:00:00", "Por minuto", "$90"),
        ("GHI789", "21/11/2026 12:00:00", "Mensualidad", "$60.000"),
        ("DEF456", "20/11/2026 23:59:59", "Diario", "$5.000"),
        ("ABC123", "20/11/2026 00:00:00", "Por minuto", "$60")
    ]
    vista.actualizar()
    assert len(vista.tabla.filas) == 4
    vista.error.assert_not_called()


@pytest.mark.parametrize("inicio,fin,cantidad,total", [
    ("20/11/2026", "20/11/2026", 2, "$5.060"),
    ("21/11/2026", "21/11/2026", 1, "$60.000"),
    ("22/11/2026", "22/11/2026", 1, "$90"),
    ("21/11/2026", "", 2, "$60.090"),
    ("", "20/11/2026", 2, "$5.060"),
    ("23/11/2026", "24/11/2026", 0, "$0"),
    ("29/02/2024", "29/02/2024", 0, "$0")
])
def test_filtros_incluyen_dia_final(vista, inicio, fin, cantidad, total):
    vista.fecha_inicio.set(inicio)
    vista.fecha_fin.set(fin)
    vista._consultar()
    assert len(vista.tabla.filas) == cantidad
    assert vista.contador.get() == f"Movimientos: {cantidad}"
    assert vista.totales["total"].get() == total
    if cantidad == 0:
        assert all(valor.get() == "$0" for valor in vista.totales.values())
    vista.error.assert_not_called()


@pytest.mark.parametrize("inicio,fin", [
    ("31/02/2026", ""),
    ("", "29/02/2025"),
    ("2026-11-20", ""),
    ("texto", ""),
    ("22/11/2026", "20/11/2026"),
    ("", "31/12/9999")
])
def test_fechas_invalidas_no_consultan_y_limpian_resultados(vista, inicio, fin):
    vista.actualizar()
    vista.fecha_inicio.set(inicio)
    vista.fecha_fin.set(fin)
    with patch.object(vista.servicio, "generar_reporte_ingresos") as consulta:
        vista._consultar()
        consulta.assert_not_called()
    vista.error.assert_called_once()
    assert not vista.tabla.filas
    assert all(valor.get() == "--" for valor in vista.totales.values())


def test_limpiar_filtros_recupera_todos_los_pagos(vista):
    vista.fecha_inicio.set("21/11/2026")
    vista.fecha_fin.set("21/11/2026")
    vista.actualizar()
    vista._limpiar()
    assert vista.fecha_inicio.get() == vista.fecha_fin.get() == ""
    assert vista.totales["total"].get() == "$65.150"
    assert len(vista.tabla.filas) == 4
    vista.entrada_inicio.focus_set.assert_called_once_with()
    vista.error.assert_not_called()


def test_error_de_consulta_no_deja_totales_anteriores(vista):
    vista.actualizar()
    with patch.object(
        vista.servicio, "generar_reporte_ingresos",
        side_effect=RuntimeError("Error de prueba")
    ):
        vista._consultar()
    assert not vista.tabla.filas
    assert all(valor.get() == "--" for valor in vista.totales.values())
    assert vista.contador.get() == "No se pudo consultar la recaudación"
    vista.error.assert_called_once()


def test_sin_servicio(vista):
    vista.servicio = None
    vista.actualizar()
    assert vista.contador.get() == "Movimientos: sin conexión"
    vista.error.assert_not_called()
    vista._consultar()
    vista.error.assert_called_once()


def test_servicio_conserva_fin_exclusivo(servicio):
    reporte = servicio.generar_reporte_ingresos(
        datetime(2026, 11, 20), datetime(2026, 11, 21)
    )
    assert reporte["cantidad_pagos"] == 2
    assert reporte["ingresos_totales"] == 5060
