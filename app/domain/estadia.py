from datetime import datetime


class Estadia:
    def __init__(self, vehiculo, modalidad, fecha_ingreso, fecha_salida=None):
        if not isinstance(fecha_ingreso, datetime):
            raise ValueError("La fecha de ingreso es inválida.")
        self.__vehiculo = vehiculo
        self.__modalidad = modalidad
        self.__fecha_ingreso = fecha_ingreso
        self.fecha_salida = fecha_salida

    @property
    def vehiculo(self):
        return self.__vehiculo

    @property
    def modalidad(self):
        return self.__modalidad

    @property
    def fecha_ingreso(self):
        return self.__fecha_ingreso

    @property
    def fecha_salida(self):
        return self.__fecha_salida

    @fecha_salida.setter
    def fecha_salida(self, fecha_salida):
        if fecha_salida is not None:
            if not isinstance(fecha_salida, datetime):
                raise ValueError("La fecha de salida es inválida.")
            if fecha_salida < self.fecha_ingreso:
                raise ValueError("La salida no puede ser anterior a la entrada.")
        self.__fecha_salida = fecha_salida

    def calcular_importe(self):
        if self.fecha_salida is None:
            raise ValueError("La estadía todavía está activa.")
        duracion = self.fecha_salida - self.fecha_ingreso
        return self.modalidad.calcular_importe(duracion)
