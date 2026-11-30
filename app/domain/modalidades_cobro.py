from abc import ABC, abstractmethod
from datetime import timedelta


# Tarifas acordadas por el equipo (CLP).
TARIFA_POR_MINUTO = 30
TARIFA_DIARIA = 5000
TARIFA_MENSUAL = 60000


class ModalidadCobro(ABC):
    def __init__(self, tarifa):
        self.tarifa = tarifa

    @property
    def tarifa(self):
        return self.__tarifa

    @tarifa.setter
    def tarifa(self, tarifa):
        if type(tarifa) is not int or tarifa <= 0:
            raise ValueError("La tarifa debe ser un monto entero positivo en pesos.")
        self.__tarifa = tarifa

    @staticmethod
    def _validar_duracion(tiempo):
        if tiempo < timedelta(0):
            raise ValueError("La salida no puede ser anterior a la entrada.")

    def _unidades_cobrables(self, tiempo, unidad):
        self._validar_duracion(tiempo)
        bloques, fraccion = divmod(tiempo, unidad)
        return max(1, bloques + bool(fraccion))

    @abstractmethod
    def calcular_importe(self, tiempo):
        pass


class CobroPorMinuto(ModalidadCobro):
    def __init__(self, tarifa=TARIFA_POR_MINUTO):
        super().__init__(tarifa)

    def calcular_importe(self, tiempo):
        minutos = self._unidades_cobrables(tiempo, timedelta(minutes=1))
        return self.tarifa * minutos


class CobroDiario(ModalidadCobro):
    def __init__(self, tarifa=TARIFA_DIARIA):
        super().__init__(tarifa)

    def calcular_importe(self, tiempo):
        dias = self._unidades_cobrables(tiempo, timedelta(days=1))
        return self.tarifa * dias


class CobroMensual(ModalidadCobro):
    def __init__(self, tarifa=TARIFA_MENSUAL):
        super().__init__(tarifa)

    def calcular_importe(self, tiempo):
        self._validar_duracion(tiempo)
        return 0


def obtener_modalidad_cobro(codigo: str | None) -> ModalidadCobro:
    clases = {
        "minuto": CobroPorMinuto,
        "diaria": CobroDiario,
        "mensual": CobroMensual,
    }
    clase = clases.get(codigo)
    if clase is None:
        raise ValueError("La modalidad de cobro no es válida.")
    return clase()
