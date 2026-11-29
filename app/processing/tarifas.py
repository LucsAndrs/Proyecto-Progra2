from datetime import datetime

from app.domain.modalidades_cobro import (
    CobroDiario,
    CobroPorMinuto,
    TARIFA_DIARIA as TARIFA_DIARIA,
    TARIFA_MENSUAL as TARIFA_MENSUAL,
    TARIFA_POR_MINUTO as TARIFA_POR_MINUTO,
    obtener_modalidad_cobro,
)


def calcular_cobro_minuto(
    fecha_entrada: datetime,
    fecha_salida: datetime
) -> int:
    return CobroPorMinuto().calcular_importe(fecha_salida - fecha_entrada)


def calcular_cobro_diario(
    fecha_entrada: datetime,
    fecha_salida: datetime
) -> int:
    return CobroDiario().calcular_importe(fecha_salida - fecha_entrada)


def calcular_cobro_estadia(
    modalidad: str,
    fecha_entrada: datetime,
    fecha_salida: datetime
) -> int:
    cobro = obtener_modalidad_cobro(modalidad)
    return cobro.calcular_importe(fecha_salida - fecha_entrada)
