from datetime import datetime, timedelta


class SuscripcionMensual:
    def __init__(self, vehiculo, fecha_inicio, fecha_termino=None):
        if not isinstance(fecha_inicio, datetime):
            raise ValueError("La fecha de inicio es inválida.")
        termino = fecha_inicio + timedelta(days=30)
        if fecha_termino is not None and fecha_termino != termino:
            raise ValueError("La suscripción debe durar 30 días.")

        self.__vehiculo = vehiculo
        self.__inicio = fecha_inicio
        self.__termino = termino

    @property
    def vehiculo(self):
        return self.__vehiculo

    @property
    def fecha_inicio(self):
        return self.__inicio

    @property
    def fecha_termino(self):
        return self.__termino

    def esta_vigente(self, fecha_referencia):
        return self.fecha_inicio <= fecha_referencia < self.fecha_termino
