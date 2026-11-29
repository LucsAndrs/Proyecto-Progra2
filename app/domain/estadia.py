from datetime import datetime

class Estadia:
    def __init__(self, vehiculo, modalidad, fecha_ingreso, fecha_salida):
        self.__vehiculo = vehiculo
        self.__modalidad = modalidad
        self.__fecha_ingreso = datetime.now()
        self.__fecha_salida = datetime.now()