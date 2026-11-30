import tkinter as tk
from datetime import datetime, timedelta
from tkinter import messagebox, ttk

from app.processing.funciones import calcular_total_ingresos


class ReportesView(ttk.Frame):
    def __init__(self, parent, servicio=None):
        super().__init__(parent, style="Contenedor.TFrame")

        self.servicio = servicio
        self.fecha_inicio = tk.StringVar(master=self)
        self.fecha_fin = tk.StringVar(master=self)
        self.totales = {
            concepto: tk.StringVar(master=self, value="--")
            for concepto in ("minuto", "diaria", "mensual", "total")
        }
        self.contador = tk.StringVar(
            master=self, value="Movimientos: sin consultar"
        )

        self._crear_interfaz()
        self._crear_resumen()
        self._crear_tabla()

    def _crear_interfaz(self):
        ttk.Label(
            self, text="Recaudación", style="Titulo.TLabel"
        ).pack(anchor="w", padx=30, pady=(30, 10))

        ttk.Label(
            self,
            text="Consulte los pagos recibidos y sus montos en pesos chilenos.",
            style="Subtitulo.TLabel"
        ).pack(anchor="w", padx=30, pady=(0, 20))

        filtros = ttk.Frame(self, style="Contenedor.TFrame")
        filtros.pack(fill="x", padx=30)

        ttk.Label(
            filtros, text="Fecha inicial:", style="Subtitulo.TLabel"
        ).grid(row=0, column=0, sticky="w", pady=5)
        self.entrada_inicio = ttk.Entry(
            filtros, textvariable=self.fecha_inicio, width=22
        )
        self.entrada_inicio.grid(row=1, column=0, padx=(0, 20))

        ttk.Label(
            filtros, text="Fecha final:", style="Subtitulo.TLabel"
        ).grid(row=0, column=1, sticky="w", pady=5)
        ttk.Entry(
            filtros, textvariable=self.fecha_fin, width=22
        ).grid(row=1, column=1)

        ttk.Label(
            self,
            text=(
                "DD/MM/AAAA · Fechas de pago, ambos días incluidos.\n"
                "Deje una fecha vacía para consultar sin ese límite."
            ),
            style="Subtitulo.TLabel"
        ).pack(anchor="w", padx=30, pady=(10, 0))

        botones = ttk.Frame(self, style="Contenedor.TFrame")
        botones.pack(anchor="w", padx=30, pady=15)
        ttk.Button(
            botones,
            text="Consultar",
            command=self._consultar,
            style="Accion.TButton"
        ).pack(side="left", padx=(0, 10))
        ttk.Button(
            botones,
            text="Limpiar filtros",
            command=self._limpiar,
            style="Accion.TButton"
        ).pack(side="left")

    def _crear_resumen(self):
        resumen = ttk.Frame(self, style="Contenedor.TFrame")
        resumen.pack(fill="x", padx=30, pady=10)
        conceptos = (
            ("minuto", "Por minuto"),
            ("diaria", "Diario"),
            ("mensual", "Mensualidades"),
            ("total", "Total recaudado")
        )
        for columna, (clave, titulo) in enumerate(conceptos):
            resumen.columnconfigure(columna, weight=1, uniform="totales")
            tarjeta = tk.Frame(resumen, bg="#e2e8f0")
            tarjeta.grid(row=0, column=columna, sticky="nsew", padx=3)
            tk.Label(
                tarjeta,
                text=titulo,
                bg="#e2e8f0",
                fg="#334155",
                font=("Arial", 11, "bold")
            ).pack(padx=8, pady=(12, 5))
            tk.Label(
                tarjeta,
                textvariable=self.totales[clave],
                bg="#e2e8f0",
                fg="#15803d",
                font=("Arial", 17, "bold")
            ).pack(padx=8, pady=(0, 12))

    def _crear_tabla(self):
        ttk.Separator(self, orient="horizontal").pack(
            fill="x", padx=30, pady=10
        )
        ttk.Label(
            self,
            text="Movimientos de recaudación",
            style="Subtitulo.TLabel",
            font=("Arial", 15, "bold")
        ).pack(anchor="w", padx=30, pady=(0, 10))
        ttk.Label(
            self, textvariable=self.contador, style="Subtitulo.TLabel"
        ).pack(side="bottom", anchor="w", padx=30, pady=15)

        contenedor = ttk.Frame(self, style="Contenedor.TFrame")
        contenedor.pack(fill="both", expand=True, padx=30, pady=(0, 10))
        self.tabla = ttk.Treeview(
            contenedor,
            columns=("patente", "fecha", "concepto", "monto"),
            show="headings",
            height=6
        )
        for clave, titulo, ancho in (
            ("patente", "Patente", 100),
            ("fecha", "Fecha de pago", 180),
            ("concepto", "Concepto", 140),
            ("monto", "Monto (CLP)", 120)
        ):
            self.tabla.heading(clave, text=titulo)
            self.tabla.column(
                clave, width=ancho, anchor="e" if clave == "monto" else "center"
            )

        vertical = ttk.Scrollbar(
            contenedor, orient="vertical", command=self.tabla.yview
        )
        horizontal = ttk.Scrollbar(
            contenedor, orient="horizontal", command=self.tabla.xview
        )
        self.tabla.configure(
            yscrollcommand=vertical.set, xscrollcommand=horizontal.set
        )
        horizontal.pack(side="bottom", fill="x")
        vertical.pack(side="right", fill="y")
        self.tabla.pack(side="left", fill="both", expand=True)

    def _leer_periodo(self):
        fechas = []
        for nombre, variable in (
            ("inicial", self.fecha_inicio), ("final", self.fecha_fin)
        ):
            texto = variable.get().strip()
            try:
                fecha = datetime.strptime(texto, "%d/%m/%Y") if texto else None
            except ValueError as error:
                raise ValueError(
                    f"La fecha {nombre} debe ser válida y tener formato DD/MM/AAAA."
                ) from error
            fechas.append(fecha)

        inicio, fin = fechas
        if inicio is not None and fin is not None and inicio > fin:
            raise ValueError("La fecha inicial no puede ser posterior a la final.")
        if fin is not None:
            # El reporte usa un límite final exclusivo; la interfaz incluye el día.
            try:
                fin += timedelta(days=1)
            except OverflowError as error:
                raise ValueError(
                    "La fecha final debe ser anterior al 31/12/9999."
                ) from error
        return inicio, fin

    @staticmethod
    def _formatear_monto(monto):
        return "$" + f"{monto:,.0f}".replace(",", ".")

    def _mostrar_reporte(self, reporte):
        grupos = {"minuto": [], "diaria": [], "mensual": []}
        conceptos = {
            "minuto": "Por minuto",
            "diaria": "Diario",
            "mensual": "Mensualidad"
        }
        registros = []
        for pago in reporte["pagos"]:
            if pago.suscripcion_id is not None:
                clave = "mensual"
                patente = pago.suscripcion.vehiculo.patente
            else:
                clave = pago.estadia.modalidad
                patente = pago.estadia.vehiculo.patente
            grupos[clave].append(pago)
            registros.append((
                patente,
                pago.fecha_pago.strftime("%d/%m/%Y %H:%M:%S"),
                conceptos[clave],
                self._formatear_monto(pago.monto)
            ))

        montos = {
            clave: calcular_total_ingresos(pagos)
            for clave, pagos in grupos.items()
        }
        montos["total"] = reporte["ingresos_totales"]

        self._limpiar_resultados()
        for registro in registros:
            self.tabla.insert("", "end", values=registro)
        for clave, monto in montos.items():
            self.totales[clave].set(self._formatear_monto(monto))
        self.contador.set(f"Movimientos: {reporte['cantidad_pagos']}")

    def _limpiar_resultados(self):
        for fila in self.tabla.get_children():
            self.tabla.delete(fila)
        for variable in self.totales.values():
            variable.set("--")

    def _consultar(self):
        if self.servicio is None:
            self.actualizar()
            messagebox.showerror(
                "Error de conexión",
                "No se ha conectado el servicio de estacionamiento.",
                parent=self
            )
            return
        self.actualizar()

    def actualizar(self):
        if self.servicio is None:
            self._limpiar_resultados()
            self.contador.set("Movimientos: sin conexión")
            return
        try:
            inicio, fin = self._leer_periodo()
        except ValueError as error:
            self._limpiar_resultados()
            self.contador.set("Revise las fechas de consulta")
            messagebox.showerror("Fechas inválidas", str(error), parent=self)
            return

        try:
            reporte = self.servicio.generar_reporte_ingresos(inicio, fin)
            self._mostrar_reporte(reporte)
        except Exception as error:
            self._limpiar_resultados()
            self.contador.set("No se pudo consultar la recaudación")
            messagebox.showerror(
                "Error al consultar recaudación", str(error), parent=self
            )

    def _limpiar(self):
        self.fecha_inicio.set("")
        self.fecha_fin.set("")
        self.entrada_inicio.focus_set()
        self.actualizar()
