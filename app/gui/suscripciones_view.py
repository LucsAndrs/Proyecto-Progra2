import tkinter as tk
from tkinter import messagebox, ttk
from datetime import datetime, date

from app.domain.suscripcion_mensual import SuscripcionMensual


class SuscripcionesView(ttk.Frame):
    def __init__(self, parent, servicio=None):
        super().__init__(parent, style="Contenedor.TFrame")

        self.servicio = servicio
        self.patente = tk.StringVar()
        self.fecha_inicio = tk.StringVar(
            value=date.today().strftime("%d/%m/%Y")
        )

        self.detalle_patente = tk.StringVar(value="--")
        self.detalle_inicio = tk.StringVar(value="--")
        self.detalle_vencimiento = tk.StringVar(value="--")
        self.estado = tk.StringVar(value="--")
        self.monto = tk.StringVar(value="--")

        self._crear_interfaz()
        self._crear_detalle()

    def _crear_interfaz(self):
        ttk.Label(
            self,
            text="Contratación mensual",
            style="Titulo.TLabel"
        ).pack(anchor="w", padx=30, pady=(30, 10))

        ttk.Label(
            self,
            text="Contrate una mensualidad para un vehículo registrado.",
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
        ).grid(row=0, column=0, sticky="w", padx=(0, 15), pady=10)

        self.entrada_patente = ttk.Entry(
            formulario,
            textvariable=self.patente,
            width=25
        )
        self.entrada_patente.grid(row=0, column=1, pady=10)

        ttk.Label(
            formulario,
            text="Fecha de inicio:",
            style="Subtitulo.TLabel"
        ).grid(row=1, column=0, sticky="w", padx=(0, 15), pady=10)

        ttk.Entry(
            formulario,
            textvariable=self.fecha_inicio,
            state="readonly",
            width=25
        ).grid(row=1, column=1, pady=10)

        ttk.Label(
            formulario,
            text="DD/MM/AAAA · Inicio automático hoy",
            style="Subtitulo.TLabel"
        ).grid(row=1, column=2, padx=10)

        botones = ttk.Frame(
            self,
            style="Contenedor.TFrame"
        )
        botones.pack(anchor="w", padx=30, pady=20)

        ttk.Button(
            botones,
            text="Contratar mensualidad",
            command=self._contratar,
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
            text="Detalle de la suscripción",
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
            ("Fecha de inicio:", self.detalle_inicio),
            ("Fecha de vencimiento:", self.detalle_vencimiento),
            ("Estado:", self.estado)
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

        contenedor_monto = tk.Frame(
            self,
            bg="#e2e8f0"
        )
        contenedor_monto.pack(fill="x", padx=30, pady=20)

        tk.Label(
            contenedor_monto,
            text="Monto mensual:",
            bg="#e2e8f0",
            fg="#334155",
            font=("Arial", 15, "bold")
        ).pack(side="left", padx=15, pady=15)

        tk.Label(
            contenedor_monto,
            textvariable=self.monto,
            bg="#e2e8f0",
            fg="#15803d",
            font=("Arial", 25, "bold")
        ).pack(side="right", padx=15, pady=15)

    def _contratar(self):
        self.actualizar()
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
            "Confirmar mensualidad",
            f"¿Desea contratar una mensualidad para {patente}?",
            parent=self
        )

        if not respuesta:
            return

        self._limpiar_detalle()

        try:
            suscripcion, pago = self.servicio.contratar_mensualidad(
                patente
            )

        except ValueError as error:
            messagebox.showerror(
                "No se pudo contratar",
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
            self._mostrar_detalle(suscripcion, pago)

        except Exception as error:
            messagebox.showerror(
                "Error de visualización",
                "El servicio respondió, pero no se pudo mostrar "
                f"el detalle de la mensualidad:\n{error}",
                parent=self
            )
            return

        messagebox.showinfo(
            "Mensualidad contratada",
            f"Se registró la mensualidad del vehículo {patente}.",
            parent=self
        )

    def _mostrar_detalle(self, suscripcion, pago):
        self.detalle_patente.set(suscripcion.vehiculo.patente)
        inicio = suscripcion.fecha_inicio.strftime("%d/%m/%Y")
        self.fecha_inicio.set(inicio)
        self.detalle_inicio.set(inicio)
        self.detalle_vencimiento.set(
            suscripcion.fecha_fin.strftime("%d/%m/%Y")
        )

        contrato = SuscripcionMensual(
            suscripcion.vehiculo, suscripcion.fecha_inicio, suscripcion.fecha_fin
        )
        ahora = datetime.now()
        if contrato.esta_vigente(ahora):
            self.estado.set("Vigente")
        elif ahora < suscripcion.fecha_inicio:
            self.estado.set("Pendiente")
        else:
            self.estado.set("Vencida")

        monto = f"{pago.monto:,.0f}".replace(",", ".")
        self.monto.set(f"${monto}")

    def _limpiar_detalle(self):
        self.detalle_patente.set("--")
        self.detalle_inicio.set("--")
        self.detalle_vencimiento.set("--")
        self.estado.set("--")
        self.monto.set("--")

    def _limpiar(self):
        self.patente.set("")
        self.actualizar()
        self._limpiar_detalle()
        self.entrada_patente.focus_set()

    def actualizar(self):
        self.fecha_inicio.set(
            date.today().strftime("%d/%m/%Y")
        )
