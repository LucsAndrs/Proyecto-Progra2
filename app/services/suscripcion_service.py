from datetime import datetime

from app.domain.modalidades_cobro import TARIFA_MENSUAL
from app.domain.suscripcion_mensual import SuscripcionMensual
from app.repositories import (
    VehiculoRepository,
    SuscripcionRepository,
    PagoRepository
)


class SuscripcionService:

    def __init__(self, session):
        self.session = session

        self.vehiculos = VehiculoRepository(session)
        self.suscripciones = SuscripcionRepository(session)
        self.pagos = PagoRepository(session)


    def contratar(
        self,
        patente: str,
    ):
        try:
            vehiculo = self.vehiculos.obtener_por_patente(patente)

            if vehiculo is None:
                raise ValueError("El vehiculo no esta registrado.")

            contrato = SuscripcionMensual(vehiculo, datetime.now())

            # Comprobar cualquier periodo que se superponga.
            existe_solapamiento = (
                self.suscripciones.existe_solapamiento(
                    vehiculo_id=vehiculo.id,
                    fecha_inicio=contrato.fecha_inicio,
                    fecha_fin=contrato.fecha_termino
                )
            )

            if existe_solapamiento:
                raise ValueError(
                    "El vehiculo ya tiene una suscripcion "
                    "con un periodo superpuesto."
                )

            suscripcion = self.suscripciones.guardar(
                vehiculo_id=vehiculo.id,
                fecha_inicio=contrato.fecha_inicio,
                fecha_fin=contrato.fecha_termino
            )

            pago = self.pagos.guardar(
                monto=TARIFA_MENSUAL,
                suscripcion_id=suscripcion.id
            )

            self.session.commit()

            return suscripcion, pago

        except Exception:
            self.session.rollback()
            raise
