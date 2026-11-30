
import tkinter as tk
from tkinter import messagebox, ttk


class IngresosView(ttk.Frame):
    def __init__(self, parent, servicio=None):
        super().__init__(parent, style="Contenedor.TFrame")

        self.servicio = servicio
        self.patente = tk.StringVar()
        self.modalidad = tk.StringVar(value="Por minuto")
        self.contador = tk.StringVar(
            value="Vehículos dentro: sin conexión"
        )

        self._crear_interfaz()

    def _crear_interfaz(self):
        ttk.Label(
            self,
            text="Ingreso de vehículos",
            style="Titulo.TLabel"
        ).pack(anchor="w", padx=30, pady=(30, 10))

        ttk.Label(
            self,
            text="Registre la entrada de un vehículo al estacionamiento.",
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
            text="Modalidad de cobro:",
            style="Subtitulo.TLabel"
        ).grid(row=1, column=0, sticky="w", padx=(0, 15), pady=10)

        ttk.Combobox(
            formulario,
            textvariable=self.modalidad,
            values=["Por minuto", "Diario"],
            state="readonly",
            width=23
        ).grid(row=1, column=1, pady=10)

        botones = ttk.Frame(
            self,
            style="Contenedor.TFrame"
        )
        botones.pack(anchor="w", padx=30, pady=20)

        ttk.Button(
            botones,
            text="Registrar ingreso",
            command=self._registrar,
            style="Accion.TButton"
        ).pack(side="left", padx=(0, 10))

        ttk.Button(
            botones,
            text="Limpiar",
            command=self._limpiar,
            style="Accion.TButton"
        ).pack(side="left")

        self._crear_tabla()

    def _crear_tabla(self):
        ttk.Separator(
            self,
            orient="horizontal"
        ).pack(fill="x", padx=30, pady=10)

        encabezado = ttk.Frame(
            self,
            style="Contenedor.TFrame"
        )
        encabezado.pack(fill="x", padx=30, pady=10)

        ttk.Label(
            encabezado,
            text="Vehículos en el estacionamiento",
            style="Subtitulo.TLabel",
            font=("Arial", 15, "bold")
        ).pack(side="left")

        ttk.Button(
            encabezado,
            text="Actualizar",
            command=self.actualizar,
            style="Accion.TButton"
        ).pack(side="right")

        contenedor_tabla = ttk.Frame(self)
        contenedor_tabla.pack(
            fill="both",
            expand=True,
            padx=30,
            pady=10
        )

        columnas = (
            "patente",
            "ingreso",
            "modalidad",
            "estado"
        )

        self.tabla = ttk.Treeview(
            contenedor_tabla,
            columns=columnas,
            show="headings",
            height=8
        )

        self.tabla.heading(
            "patente",
            text="Patente"
        )

        self.tabla.heading(
            "ingreso",
            text="Fecha y hora de ingreso"
        )

        self.tabla.heading(
            "modalidad",
            text="Modalidad"
        )

        self.tabla.heading(
            "estado",
            text="Estado"
        )

        self.tabla.column(
            "patente",
            width=100,
            anchor="center"
        )

        self.tabla.column(
            "ingreso",
            width=180,
            anchor="center"
        )

        self.tabla.column(
            "modalidad",
            width=120,
            anchor="center"
        )

        self.tabla.column(
            "estado",
            width=100,
            anchor="center"
        )

        barra = ttk.Scrollbar(
            contenedor_tabla,
            orient="vertical",
            command=self.tabla.yview
        )

        self.tabla.configure(
            yscrollcommand=barra.set
        )

        barra.pack(side="right", fill="y")
        self.tabla.pack(
            side="left",
            fill="both",
            expand=True
        )

        ttk.Label(
            self,
            textvariable=self.contador,
            style="Subtitulo.TLabel"
        ).pack(anchor="w", padx=30, pady=(0, 15))

    def _registrar(self):
        patente = self.patente.get().strip().upper()
        modalidades = {
            "Por minuto": "minuto",
            "Diario": "diaria"
        }
        modalidad = modalidades.get(self.modalidad.get())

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

        try:
            self.servicio.registrar_entrada(
                patente,
                modalidad
            )

            messagebox.showinfo(
                "Ingreso exitoso",
                f"Vehículo {patente} ingresado correctamente.",
                parent=self
            )

            self._limpiar()

        except ValueError as error:
            messagebox.showerror(
                "No se pudo registrar el ingreso",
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

        self.actualizar()

    def _limpiar(self):
        self.patente.set("")
        self.modalidad.set("Por minuto")
        self.entrada_patente.focus_set()

    def actualizar(self):
        if self.servicio is None:
            self.contador.set(
                "Vehículos dentro: sin conexión"
            )
            return

        try:
            estadias = self.servicio.listar_vehiculos_activos()
            modalidades = {
                "minuto": "Por minuto",
                "diaria": "Diario"
            }

            registros = [
                (
                    estadia.vehiculo.patente,
                    estadia.fecha_entrada.strftime("%d/%m/%Y %H:%M:%S"),
                    "Mensual" if estadia.suscripcion_id is not None
                    else modalidades[estadia.modalidad],
                    "Activo"
                )
                for estadia in estadias
            ]

            for fila in self.tabla.get_children():
                self.tabla.delete(fila)

            for registro in registros:
                self.tabla.insert(
                    "",
                    "end",
                    values=registro
                )

            cantidad = len(self.tabla.get_children())

            self.contador.set(
                f"Vehículos dentro: {cantidad}"
            )

        except Exception as error:
            self.contador.set(
                "No se pudo actualizar la tabla"
            )

            messagebox.showerror(
                "Error de actualización",
                str(error),
                parent=self
            )
