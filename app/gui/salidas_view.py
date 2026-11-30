
import tkinter as tk
from tkinter import messagebox, ttk


class SalidasView(ttk.Frame):
    def __init__(self, parent, servicio=None):
        super().__init__(parent, style="Contenedor.TFrame")

        self.servicio = servicio
        self.patente = tk.StringVar()

        self.detalle_patente = tk.StringVar(value="--")
        self.fecha_ingreso = tk.StringVar(value="--")
        self.fecha_salida = tk.StringVar(value="--")
        self.modalidad = tk.StringVar(value="--")
        self.duracion = tk.StringVar(value="--")
        self.total = tk.StringVar(value="--")

        self._crear_interfaz()
        self._crear_detalle()

    def _crear_interfaz(self):
        ttk.Label(
            self,
            text="Salida de vehículos",
            style="Titulo.TLabel"
        ).pack(anchor="w", padx=30, pady=(30, 10))

        ttk.Label(
            self,
            text="Registre la salida del vehículo y consulte el cobro.",
            style="Subtitulo.TLabel"
        ).pack(anchor="w", padx=30, pady=(0, 20))

        formulario = ttk.Frame(
            self,
            style="Contenedor.TFrame"
        )
        formulario.pack(anchor="w", padx=30)

        ttk.Label(
            formulario,
            text="Patente:",
            style="Subtitulo.TLabel"
        ).grid(row=0, column=0, padx=(0, 15), pady=10)

        self.entrada_patente = ttk.Entry(
            formulario,
            textvariable=self.patente,
            width=25
        )
        self.entrada_patente.grid(row=0, column=1, pady=10)

        botones = ttk.Frame(
            self,
            style="Contenedor.TFrame"
        )
        botones.pack(anchor="w", padx=30, pady=20)

        ttk.Button(
            botones,
            text="Registrar salida",
            command=self._registrar_salida,
            style="Accion.TButton"
        ).pack(side="left", padx=(0, 10))

        ttk.Button(
            botones,
            text="Limpiar",
            command=self._limpiar,
            style="Accion.TButton"
        ).pack(side="left")

    def _crear_detalle(self):
        ttk.Separator(
            self,
            orient="horizontal"
        ).pack(fill="x", padx=30, pady=10)

        ttk.Label(
            self,
            text="Detalle del cobro",
            style="Subtitulo.TLabel",
            font=("Arial", 15, "bold")
        ).pack(anchor="w", padx=30, pady=10)

        detalle = ttk.Frame(
            self,
            style="Contenedor.TFrame"
        )
        detalle.pack(anchor="w", padx=30, pady=10)

        campos = [
            ("Patente:", self.detalle_patente),
            ("Fecha y hora de ingreso:", self.fecha_ingreso),
            ("Fecha y hora de salida:", self.fecha_salida),
            ("Modalidad:", self.modalidad),
            ("Duración:", self.duracion)
        ]

        for fila, (texto, variable) in enumerate(campos):
            ttk.Label(
                detalle,
                text=texto,
                style="Subtitulo.TLabel"
            ).grid(
                row=fila,
                column=0,
                sticky="w",
                padx=(0, 30),
                pady=8
            )

            ttk.Label(
                detalle,
                textvariable=variable,
                style="Subtitulo.TLabel",
                font=("Arial", 11, "bold")
            ).grid(
                row=fila,
                column=1,
                sticky="w",
                pady=8
            )

        contenedor_total = tk.Frame(
            self,
            bg="#e2e8f0"
        )
        contenedor_total.pack(
            fill="x",
            padx=30,
            pady=20
        )

        tk.Label(
            contenedor_total,
            text="Total a pagar:",
            bg="#e2e8f0",
            fg="#334155",
            font=("Arial", 15, "bold")
        ).pack(side="left", padx=15, pady=15)

        tk.Label(
            contenedor_total,
            textvariable=self.total,
            bg="#e2e8f0",
            fg="#15803d",
            font=("Arial", 25, "bold")
        ).pack(side="right", padx=15, pady=15)

    def _registrar_salida(self):
        patente = self.patente.get().strip().upper()

        if not patente:
            messagebox.showerror(
                "Datos incompletos",
                "Debe ingresar la patente.",
                parent=self
            )
            return

        if len(patente) != 6 or not (
            patente.isascii() and patente.isalnum()
        ):
            messagebox.showerror(
                "Patente inválida",
                "La patente debe tener 6 caracteres, solo letras y números.",
                parent=self
            )
            return

        if self.servicio is None:
            messagebox.showerror(
                "Error de conexión",
                "No se ha conectado el servicio de estacionamiento.",
                parent=self
            )
            return

        respuesta = messagebox.askyesno(
            "Confirmar salida",
            f"¿Desea registrar la salida del vehículo {patente}?",
            parent=self
        )

        if not respuesta:
            return

        self._limpiar_detalle()

        try:
            estadia, pago = self.servicio.registrar_salida(patente)

        except ValueError as error:
            messagebox.showerror(
                "No se pudo registrar la salida",
                str(error),
                parent=self
            )
            return

        except Exception as error:
            messagebox.showerror(
                "Error inesperado",
                str(error),
                parent=self
            )
            return

        try:
            self._mostrar_detalle(estadia, pago)

        except Exception as error:
            messagebox.showerror(
                "Error de visualización",
                "El servicio respondió, pero no se pudo mostrar "
                f"el detalle del cobro:\n{error}",
                parent=self
            )
            return

        messagebox.showinfo(
            "Salida registrada",
            f"El vehículo {patente} salió correctamente.",
            parent=self
        )

    def _mostrar_detalle(self, estadia, pago):
        self.detalle_patente.set(estadia.vehiculo.patente)

        self.fecha_ingreso.set(
            estadia.fecha_entrada.strftime("%d/%m/%Y %H:%M:%S")
        )

        self.fecha_salida.set(
            estadia.fecha_salida.strftime("%d/%m/%Y %H:%M:%S")
        )

        modalidades = {
            "minuto": "Por minuto",
            "diaria": "Diario"
        }

        if estadia.suscripcion_id is not None:
            self.modalidad.set("Mensual")
        else:
            self.modalidad.set(modalidades[estadia.modalidad])

        duracion = estadia.fecha_salida - estadia.fecha_entrada
        minutos = duracion.total_seconds() / 60

        self.duracion.set(f"{minutos:.1f} minutos")

        monto = pago.monto if pago is not None else 0

        self.total.set(
            "$" + f"{monto:,.0f}".replace(",", ".")
        )

    def _limpiar_detalle(self):
        self.detalle_patente.set("--")
        self.fecha_ingreso.set("--")
        self.fecha_salida.set("--")
        self.modalidad.set("--")
        self.duracion.set("--")
        self.total.set("--")

    def _limpiar(self):
        self.patente.set("")
        self._limpiar_detalle()
        self.entrada_patente.focus_set()
