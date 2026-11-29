from abc import ABC, abstractmethod
from math import ceil

class ModalidadCobro(ABC):
    def __init__(self, tarifa):
        self.tarifa = tarifa

    @property
    def tarifa(self):
        return self.__tarifa
    
    @tarifa.setter
    def tarifa(self, tarifa=30):
        if tarifa <= 0:
            raise ValueError("La tarifa debe ser mayor a 0")
        self.__tarifa = tarifa

    @abstractmethod
    def calcular_importe(self, tiempo):
        pass

class CobroPorMinuto(ModalidadCobro):
    def __init__(self, tarifa):
        super().__init__(tarifa)

    def calcular_importe(self, tiempo):
        segundos = tiempo.total_seconds()
        redondeado =  max(1, ceil(segundos/60))
        return self.tarifa * redondeado

class CobroDiario(ModalidadCobro):
    def __init__(self, tarifa=5000):
        super().__init__(tarifa)

    def calcular_importe(self, tiempo):
        dias = max(1, ceil(tiempo.total_seconds()/86400))
        return self.tarifa * dias

class CobroMensual(ModalidadCobro):
    def __init__(self, tarifa=120000):
        super().__init__(tarifa)

    def calcular_importe(self, tiempo):
        return 0