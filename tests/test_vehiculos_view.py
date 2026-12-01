import tkinter as tk
from unittest.mock import Mock, call

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database.base import Base
from app.gui.vehiculos_view import VehiculosView
from app.services.estacionamiento_service import EstacionamientoService


@pytest.fixture
def vista(monkeypatch):
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as sesion:
            interprete = tk.Tcl()
            vista = VehiculosView.__new__(VehiculosView)
            vista.servicio = EstacionamientoService(sesion)
            vista.patente = tk.StringVar(master=interprete)
            vista.contacto = tk.StringVar(master=interprete)
            vista.contador = tk.StringVar(master=interprete)
            vista.entrada_patente = Mock()
            vista.tabla = Mock()
            vista.tabla.get_children.return_value = ()
            vista.error = Mock()
            monkeypatch.setattr("app.gui.vehiculos_view.messagebox.showerror", vista.error)
            monkeypatch.setattr("app.gui.vehiculos_view.messagebox.showinfo", Mock())
            yield vista
    finally:
        engine.dispose()


def test_consulta_vehiculos_sin_estadia_y_contacto_antiguo(vista):
    vista.servicio.registrar_vehiculo("ABCD12", "012345678")
    vista.servicio.vehiculos.guardar("EFGH34")
    vista.servicio.session.commit()

    vista.actualizar()

    assert vista.tabla.insert.call_args_list == [
        call("", "end", values=("ABCD12", "012345678")),
        call("", "end", values=("EFGH34", "Sin contacto")),
    ]
    assert vista.contador.get() == "Vehículos registrados: 2"
    vista.error.assert_not_called()


def test_registrar_actualiza_la_consulta(vista):
    vista.patente.set("ABCD12")
    vista.contacto.set("912345678")

    vista._registrar()

    vista.tabla.insert.assert_called_once_with("", "end", values=("ABCD12", "912345678"))
    assert vista.contador.get() == "Vehículos registrados: 1"
    assert vista.patente.get() == vista.contacto.get() == ""
    vista.error.assert_not_called()
