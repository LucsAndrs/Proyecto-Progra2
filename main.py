
from app.database.connection import crear_tablas, obtener_sesion
from app.services.estacionamiento_service import EstacionamientoService
from app.gui.main_window import MainWindow


def main():
    crear_tablas()

    session = obtener_sesion()

    try:
        servicio = EstacionamientoService(session)

        aplicacion = MainWindow(servicio)
        aplicacion.mainloop()

    finally:
        session.close()


if __name__ == "__main__":
    main()
