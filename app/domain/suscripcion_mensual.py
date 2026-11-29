import datetime

class SuscripcionMensual:
    def __init__(self, vehiculo, fecha_inicio, fecha_termino):
        self.__vehiculo = vehiculo
        self.__inicio = datetime()
        self.__termino = self.__inicio + 30