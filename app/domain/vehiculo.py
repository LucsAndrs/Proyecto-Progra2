
class Vehiculo:
    def __init__(self, patente, contacto):
        self.patente = patente
        self.contacto = contacto

    @property
    def contacto(self):
        return self.__contacto

    @contacto.setter
    def contacto(self, contacto):
        if not isinstance(contacto, str):
            raise ValueError("El teléfono debe contener exactamente 9 dígitos.")
        contacto = contacto.strip()
        if len(contacto) != 9 or not (contacto.isascii() and contacto.isdigit()):
            raise ValueError("El teléfono debe contener exactamente 9 dígitos.")
        self.__contacto = contacto

    @property
    def patente(self):
        return self.__patente

    @patente.setter
    def patente(self, patente):
        if not isinstance(patente, str) or not patente.strip():
            raise ValueError("La patente es obligatoria.")
        patente = patente.strip().upper()
        if len(patente) != 6 or not patente.isalnum():
            raise ValueError("La patente debe tener 6 caracteres alfanuméricos.")
        self.__patente = patente
