
from sqlalchemy import inspect

from app.database.connection import engine


def actualizar_base_datos():
    inspector = inspect(engine)

    tablas = inspector.get_table_names()

    if "estadias" not in tablas or "vehiculos" not in tablas:
        raise RuntimeError(
            "Las tablas de la base de datos no existen. "
            "Ejecuta primero crear_tablas()."
        )

    columnas_estadias = [
        columna["name"]
        for columna in inspector.get_columns("estadias")
    ]

    columnas_vehiculos = [
        columna["name"]
        for columna in inspector.get_columns("vehiculos")
    ]

    with engine.begin() as conexion:

        if "suscripcion_id" not in columnas_estadias:
            conexion.exec_driver_sql(
                "ALTER TABLE estadias "
                "ADD COLUMN suscripcion_id INTEGER "
                "REFERENCES suscripciones(id)"
            )
            print("Columna suscripcion_id agregada.")

        if "modalidad" not in columnas_estadias:
            conexion.exec_driver_sql(
                "ALTER TABLE estadias "
                "ADD COLUMN modalidad VARCHAR(10)"
            )
            print("Columna modalidad agregada.")

        if "contacto" not in columnas_vehiculos:
            conexion.exec_driver_sql(
                "ALTER TABLE vehiculos "
                "ADD COLUMN contacto VARCHAR(9)"
            )
            print("Columna contacto agregada.")

    print("Actualización de base de datos finalizada.")


if __name__ == "__main__":
    actualizar_base_datos()
