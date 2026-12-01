from datetime import datetime
import tkinter as tk
from tkinter import messagebox, ttk

from app.processing.funciones import calcular_total_ingresos


class HistorialView(ttk.Frame):
    def __init__(self, parent, servicio=None):
        super().__init__(parent, style="Contenedor.TFrame")

        self.servicio = servicio

        self.patente = tk.StringVar()
        self.modalidad = tk.StringVar(value="Todas")
        self.estado = tk.StringVar(value="Todos")
        self.fecha_inicio = tk.StringVar()
        self.fecha_fin = tk.StringVar()

        self.contador = tk.StringVar(
            value="Registros encontrados: sin conexión"
        )

        self._crear_interfaz()
        self._crear_tabla()

    def _crear_interfaz(self):
        ttk.Label(
            self,
            text="Historial de vehículos",
            style="Titulo.TLabel"
        ).pack(anchor="w", padx=30, pady=(30, 10))

        ttk.Label(
            self,
            text="Consulte los registros de ingreso y salida del estacionamiento.",
            style="Subtitulo.TLabel"
        ).pack(anchor="w", padx=30, pady=(0, 20))

        filtros = ttk.Frame(
            self,
            style="Contenedor.TFrame"
        )
        filtros.pack(fill="x", padx=30)

        ttk.Label(
            filtros,
            text="Patente:",
            style="Subtitulo.TLabel"
        ).grid(row=0, column=0, sticky="w", pady=5)

        self.entrada_patente = ttk.Entry(
            filtros,
            textvariable=self.patente,
            width=22
        )
        self.entrada_patente.grid(
            row=1, column=0, padx=(0, 20)
        )

        ttk.Label(
            filtros,
            text="Modalidad:",
            style="Subtitulo.TLabel"
        ).grid(row=0, column=1, sticky="w", pady=5)

        ttk.Combobox(
            filtros,
            textvariable=self.modalidad,
            values=["Todas", "Por minuto", "Diario", "Mensual"],
            state="readonly",
            width=20
        ).grid(row=1, column=1, padx=(0, 20))

        ttk.Label(
            filtros,
            text="Estado:",
            style="Subtitulo.TLabel"
        ).grid(row=0, column=2, sticky="w", pady=5)

        ttk.Combobox(
            filtros,
            textvariable=self.estado,
            values=["Todos", "Activo", "Finalizado"],
            state="readonly",
            width=18
        ).grid(row=1, column=2)

        for columna, (etiqueta, valor) in enumerate((
            ("Ingreso desde (DD/MM/AAAA):", self.fecha_inicio),
            ("Ingreso hasta (DD/MM/AAAA):", self.fecha_fin),
        )):
            ttk.Label(
                filtros, text=etiqueta, style="Subtitulo.TLabel"
            ).grid(row=2, column=columna, sticky="w", pady=(10, 5))
            ttk.Entry(
                filtros, textvariable=valor, width=22
            ).grid(row=3, column=columna, sticky="w", padx=(0, 20))

        botones = ttk.Frame(
            self,
            style="Contenedor.TFrame"
        )
        botones.pack(anchor="w", padx=30, pady=20)

        ttk.Button(
            botones,
            text="Buscar",
            command=self._buscar,
            style="Accion.TButton"
        ).pack(side="left", padx=(0, 10))

        ttk.Button(
            botones,
            text="Limpiar filtros",
            command=self._limpiar,
            style="Accion.TButton"
        ).pack(side="left", padx=(0, 10))

        ttk.Button(
            botones,
            text="Actualizar",
            command=self.actualizar,
            style="Accion.TButton"
        ).pack(side="left")

    def _crear_tabla(self):
        ttk.Separator(
            self,
            orient="horizontal"
        ).pack(fill="x", padx=30, pady=10)

        ttk.Label(
            self,
            text="Registros históricos",
            style="Subtitulo.TLabel",
            font=("Arial", 15, "bold")
        ).pack(anchor="w", padx=30, pady=10)

        ttk.Label(
            self,
            textvariable=self.contador,
            style="Subtitulo.TLabel"
        ).pack(side="bottom", anchor="w", padx=30, pady=15)

        contenedor_tabla = ttk.Frame(
            self,
            style="Contenedor.TFrame"
        )
        contenedor_tabla.pack(
            fill="both",
            expand=True,
            padx=30,
            pady=10
        )

        columnas = (
            "patente",
            "ingreso",
            "salida",
            "modalidad",
            "estado",
            "monto"
        )

        self.tabla = ttk.Treeview(
            contenedor_tabla,
            columns=columnas,
            show="headings",
            height=8
        )

        self.tabla.heading("patente", text="Patente")
        self.tabla.heading("ingreso", text="Ingreso")
        self.tabla.heading("salida", text="Salida")
        self.tabla.heading("modalidad", text="Modalidad")
        self.tabla.heading("estado", text="Estado")
        self.tabla.heading("monto", text="Monto")

        self.tabla.column("patente", width=90, anchor="center")
        self.tabla.column("ingreso", width=145, anchor="center")
        self.tabla.column("salida", width=145, anchor="center")
        self.tabla.column("modalidad", width=100, anchor="center")
        self.tabla.column("estado", width=90, anchor="center")
        self.tabla.column("monto", width=90, anchor="center")

        barra_vertical = ttk.Scrollbar(
            contenedor_tabla,
            orient="vertical",
            command=self.tabla.yview
        )

        barra_horizontal = ttk.Scrollbar(
            contenedor_tabla,
            orient="horizontal",
            command=self.tabla.xview
        )

        self.tabla.configure(
            yscrollcommand=barra_vertical.set,
            xscrollcommand=barra_horizontal.set
        )

        barra_horizontal.pack(side="bottom", fill="x")
        barra_vertical.pack(side="right", fill="y")

        self.tabla.pack(
            side="left",
            fill="both",
            expand=True
        )

    def _buscar(self):
        patente = self.patente.get().strip().upper()

        if patente and (
            len(patente) > 6
            or not patente.isascii()
            or not patente.isalnum()
        ):
            messagebox.showerror(
                "Patente inválida",
                "Ingrese hasta 6 caracteres, solo letras y números.",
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

        self.actualizar()

    def _leer_periodo(self):
        fechas = []
        for nombre, variable in (
            ("inicial", self.fecha_inicio), ("final", self.fecha_fin)
        ):
            texto = variable.get().strip()
            try:
                fecha = datetime.strptime(texto, "%d/%m/%Y").date() if texto else None
            except ValueError as error:
                raise ValueError(
                    f"La fecha {nombre} debe ser válida y tener formato DD/MM/AAAA."
                ) from error
            fechas.append(fecha)

        inicio, fin = fechas
        if inicio is not None and fin is not None and inicio > fin:
            raise ValueError("La fecha inicial no puede ser posterior a la final.")
        return inicio, fin

    def _limpiar_tabla(self):
        for fila in self.tabla.get_children():
            self.tabla.delete(fila)

    def actualizar(self):
        if self.servicio is None:
            self.contador.set(
                "Registros encontrados: sin conexión"
            )
            return

        patente = self.patente.get().strip().upper()
        modalidad = self.modalidad.get()
        estado = self.estado.get()

        try:
            inicio, fin = self._leer_periodo()
        except ValueError as error:
            self._limpiar_tabla()
            self.contador.set("Revise las fechas de ingreso")
            messagebox.showerror("Fechas inválidas", str(error), parent=self)
            return

        try:
            historial = self.servicio.listar_historial()

            registros = []
            modalidades = {"minuto": "Por minuto", "diaria": "Diario"}

            for estadia in historial:
                fecha_ingreso = estadia.fecha_entrada.date()
                if inicio is not None and fecha_ingreso < inicio:
                    continue
                if fin is not None and fecha_ingreso > fin:
                    continue

                patente_vehiculo = estadia.vehiculo.patente
                modalidad_estadia = (
                    "Mensual" if estadia.suscripcion_id is not None
                    else modalidades.get(estadia.modalidad, "--")
                )
                estado_estadia = (
                    "Activo" if estadia.fecha_salida is None else "Finalizado"
                )

                if patente and patente not in patente_vehiculo.upper():
                    continue

                if modalidad != "Todas" and (
                    modalidad_estadia != modalidad
                ):
                    continue

                if estado != "Todos" and (
                    estado_estadia != estado
                ):
                    continue

                fecha_salida = (
                    estadia.fecha_salida.strftime("%d/%m/%Y %H:%M:%S")
                    if estadia.fecha_salida is not None
                    else "--"
                )

                # Solo se muestran pagos de esta estadía, no de su suscripción.
                pagos = estadia.pagos
                if (
                    not pagos
                    and estadia.fecha_salida is None
                    and estadia.suscripcion_id is None
                ):
                    monto = "--"
                else:
                    monto_total = calcular_total_ingresos(pagos)
                    monto = "$" + (
                        f"{monto_total:,.0f}"
                        .replace(",", ".")
                    )

                registros.append((
                    patente_vehiculo,
                    estadia.fecha_entrada.strftime("%d/%m/%Y %H:%M:%S"),
                    fecha_salida,
                    modalidad_estadia,
                    estado_estadia,
                    monto
                ))

            self._limpiar_tabla()
            for registro in registros:
                self.tabla.insert(
                    "",
                    "end",
                    values=registro
                )

            self.contador.set(
                f"Registros encontrados: {len(registros)}"
            )

        except Exception as error:
            self.contador.set(
                "No se pudo consultar el historial"
            )

            messagebox.showerror(
                "Error al consultar historial",
                str(error),
                parent=self
            )

    def _limpiar(self):
        self.patente.set("")
        self.modalidad.set("Todas")
        self.estado.set("Todos")
        self.fecha_inicio.set("")
        self.fecha_fin.set("")

        self.entrada_patente.focus_set()
        self.actualizar()
