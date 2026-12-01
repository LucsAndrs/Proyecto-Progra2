
from datetime import datetime

from app.domain.estadia import Estadia
from app.domain.modalidades_cobro import obtener_modalidad_cobro
from app.domain.vehiculo import Vehiculo
from app.processing.reportes import Reportes
from app.services.suscripcion_service import SuscripcionService
from app.repositories import (
    VehiculoRepository,
    EstadiaRepository,
    SuscripcionRepository,
    PagoRepository
)


class EstacionamientoService:

    def __init__(self, session):
        self.session = session

        self.vehiculos = VehiculoRepository(session)
        self.estadias = EstadiaRepository(session)
        self.suscripciones = SuscripcionRepository(session)
        self.pagos = PagoRepository(session)

    def listar_vehiculos_registrados(self):
        return self.vehiculos.listar_todos()

    def listar_vehiculos_activos(self):
        return self.estadias.listar_activas()

    def listar_historial(self):
        return self.estadias.listar_todas()

    def contratar_mensualidad(self, patente: str):
        return SuscripcionService(self.session).contratar(patente)

    def obtener_recaudacion(
        self,
        fecha_inicio: datetime | None = None,
        fecha_fin: datetime | None = None
    ) -> dict:
        reportes = Reportes(self.vehiculos, self.estadias, self.pagos)
        return reportes.generar_reporte_ingresos(fecha_inicio, fecha_fin)

    def generar_reporte_ingresos(
        self,
        fecha_inicio: datetime | None = None,
        fecha_fin: datetime | None = None
    ) -> dict:
        return self.obtener_recaudacion(fecha_inicio, fecha_fin)

    def registrar_vehiculo(self, patente: str, contacto: str):
        try:
            datos = Vehiculo(patente, contacto)
            existente = self.vehiculos.obtener_por_patente(datos.patente)

            if existente is not None:
                raise ValueError(
                    "Ya existe un vehículo registrado con esa patente."
                )

            vehiculo = self.vehiculos.guardar(
                patente=datos.patente,
                contacto=datos.contacto
            )

            self.session.commit()

            return vehiculo

        except Exception:
            self.session.rollback()
            raise


    def registrar_entrada(
        self,
        patente: str,
        modalidad: str | None = None
    ):
        try:
            vehiculo = self.vehiculos.obtener_por_patente(patente)

            if vehiculo is None:
                raise ValueError("El vehiculo no esta registrado.")

            estadia_activa = self.estadias.obtener_activa_por_vehiculo(
                vehiculo.id
            )

            if estadia_activa is not None:
                raise ValueError(
                    "El vehiculo ya tiene una estadia activa."
                )

            fecha_entrada = datetime.now()

            suscripcion = self.suscripciones.obtener_vigente(
                vehiculo.id,
                fecha_actual=fecha_entrada
            )

            if suscripcion is not None:
                # La suscripcion cubre la estadia.
                suscripcion_id = suscripcion.id
                modalidad = None
            else:
                # Los vehiculos sin suscripcion deben elegir modalidad.
                if modalidad not in ("minuto", "diaria"):
                    raise ValueError(
                        "Debe seleccionar modalidad minuto o diaria."
                    )

                suscripcion_id = None

            estadia = self.estadias.registrar_entrada(
                vehiculo_id=vehiculo.id,
                suscripcion_id=suscripcion_id,
                fecha_entrada=fecha_entrada,
                modalidad=modalidad
            )

            self.session.commit()

            return estadia

        except Exception:
            self.session.rollback()
            raise



    def registrar_salida(self, patente: str):
        try:
            vehiculo = self.vehiculos.obtener_por_patente(patente)

            if vehiculo is None:
                raise ValueError("El vehiculo no esta registrado.")

            estadia = self.estadias.obtener_activa_por_vehiculo(
                vehiculo.id
            )

            if estadia is None:
                raise ValueError(
                    "El vehiculo no tiene una estadia activa."
                )

            # Registrar la hora exacta de salida.
            estadia = self.estadias.registrar_salida(estadia)

            codigo = estadia.modalidad
            if estadia.suscripcion_id is not None:
                codigo = "mensual"
            estadia_dominio = Estadia(
                vehiculo=vehiculo,
                modalidad=obtener_modalidad_cobro(codigo),
                fecha_ingreso=estadia.fecha_entrada,
                fecha_salida=estadia.fecha_salida
            )
            monto = estadia_dominio.calcular_importe()

            pago = None
            if monto > 0:
                pago = self.pagos.guardar(monto=monto, estadia_id=estadia.id)

            self.session.commit()

            return estadia, pago

        except Exception:
            self.session.rollback()
            raise
