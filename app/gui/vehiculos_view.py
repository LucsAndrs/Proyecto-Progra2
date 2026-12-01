import tkinter as tk
from tkinter import messagebox, ttk

from app.processing.funciones import preparar_filas_vehiculos


class VehiculosView(ttk.Frame):
    def __init__(self, parent, servicio=None):
        super().__init__(parent, style="Contenedor.TFrame")

        self.servicio = servicio
        self.patente = tk.StringVar()
        self.contacto = tk.StringVar()
        self.contador = tk.StringVar()

        self._crear_interfaz()

    def _crear_interfaz(self):
        ttk.Label(
            self,
            text="Registro de vehículos",
            style="Titulo.TLabel"
        ).pack(anchor="w", padx=30, pady=(30, 10))

        ttk.Label(
            self,
            text="Ingrese la patente y el teléfono de contacto.",
            style="Subtitulo.TLabel"
        ).pack(anchor="w", padx=30, pady=(0, 20))

        formulario = ttk.Frame(self, style="Contenedor.TFrame")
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
            text="Teléfono de contacto:",
            style="Subtitulo.TLabel"
        ).grid(row=1, column=0, sticky="w", padx=(0, 15), pady=10)

        ttk.Entry(
            formulario,
            textvariable=self.contacto,
            width=25
        ).grid(row=1, column=1, pady=10)

        botones = ttk.Frame(self, style="Contenedor.TFrame")
        botones.pack(anchor="w", padx=30, pady=20)

        ttk.Button(
            botones,
            text="Registrar",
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
        ttk.Separator(self, orient="horizontal").pack(fill="x", padx=30, pady=10)

        encabezado = ttk.Frame(self, style="Contenedor.TFrame")
        encabezado.pack(fill="x", padx=30, pady=10)
        ttk.Label(
            encabezado,
            text="Vehículos registrados",
            style="Subtitulo.TLabel",
            font=("Arial", 15, "bold")
        ).pack(side="left")
        ttk.Button(
            encabezado,
            text="Actualizar",
            command=self.actualizar,
            style="Accion.TButton"
        ).pack(side="right")

        contenedor = ttk.Frame(self)
        contenedor.pack(fill="both", expand=True, padx=30, pady=(0, 10))
        self.tabla = ttk.Treeview(
            contenedor, columns=("patente", "contacto"), show="headings", height=6
        )
        self.tabla.heading("patente", text="Patente")
        self.tabla.heading("contacto", text="Teléfono de contacto")
        self.tabla.column("patente", width=120, anchor="center")
        self.tabla.column("contacto", width=180, anchor="center")

        barra = ttk.Scrollbar(contenedor, orient="vertical", command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        self.tabla.pack(side="left", fill="both", expand=True)

        ttk.Label(
            self, textvariable=self.contador, style="Subtitulo.TLabel"
        ).pack(anchor="w", padx=30, pady=(0, 15))

    def _registrar(self):
        patente = self.patente.get().strip().upper()
        contacto = self.contacto.get().strip()

        if not patente or not contacto:
            messagebox.showerror(
                "Datos incompletos",
                "Debe completar todos los campos.",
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

        if len(contacto) != 9 or not (
            contacto.isascii() and contacto.isdigit()
        ):
            messagebox.showerror(
                "Contacto inválido",
                "El teléfono debe contener exactamente 9 dígitos.",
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
            vehiculo = self.servicio.registrar_vehiculo(
                patente,
                contacto
            )
        except ValueError as error:
            messagebox.showerror(
                "No se pudo registrar",
                str(error),
                parent=self
            )
            return
        except Exception as error:
            messagebox.showerror(
                "Error inesperado",
                f"Ocurrió un problema al guardar el vehículo:\n{error}",
                parent=self
            )
            return

        messagebox.showinfo(
            "Registro exitoso",
            f"Vehículo registrado correctamente.\n\n"
            f"Patente: {vehiculo.patente}\n"
            f"Contacto: {vehiculo.contacto}",
            parent=self
        )
        self._limpiar()
        self.actualizar()

    def actualizar(self):
        self.tabla.delete(*self.tabla.get_children())
        if self.servicio is None:
            self.contador.set("Vehículos registrados: sin conexión")
            return

        try:
            vehiculos = self.servicio.listar_vehiculos_registrados()
            filas = preparar_filas_vehiculos(vehiculos)
        except Exception as error:
            self.contador.set("No se pudo actualizar la tabla")
            messagebox.showerror(
                "Error de actualización", str(error), parent=self
            )
            return

        for fila in filas:
            self.tabla.insert("", "end", values=fila)
        self.contador.set(f"Vehículos registrados: {len(filas)}")

    def _limpiar(self):
        self.patente.set("")
        self.contacto.set("")
        self.entrada_patente.focus_set()
