"""
reportes_page.py
-------------------
Página "Reportes": elige el tipo de reporte, el rango de fecha (si
aplica), lo genera en una tabla, y permite exportarlo a CSV, Excel o
PDF usando el explorador de archivos de Windows para elegir dónde
guardarlo.
"""

import customtkinter as ctk
from tkinter import ttk, messagebox, filedialog

from services import reportes_service as rep
from utils.fechas import FILTROS_DISPONIBLES, rango_fecha
from utils import exportar


def construir(frame_contenedor):
    for widget in frame_contenedor.winfo_children():
        widget.destroy()
    pagina = _PaginaReportes(frame_contenedor)
    pagina.pack(expand=True, fill="both")


class _PaginaReportes(ctk.CTkFrame):
    def __init__(self, padre):
        super().__init__(padre, fg_color="transparent")
        self.columnas_actuales = []
        self.filas_actuales = []
        self.titulo_actual = ""

        self._construir_encabezado()
        self._construir_tabla()

    def _construir_encabezado(self):
        ctk.CTkLabel(
            self, text="Reportes", font=ctk.CTkFont(size=22, weight="bold")
        ).pack(anchor="w", padx=24, pady=(20, 10))

        barra = ctk.CTkFrame(self, fg_color="transparent")
        barra.pack(fill="x", padx=24, pady=(0, 6))

        ctk.CTkLabel(barra, text="Reporte").grid(row=0, column=0, sticky="w")
        self.combo_reporte = ctk.CTkComboBox(
            barra, values=list(rep.REPORTES_DISPONIBLES.keys()), width=220,
            command=lambda _: self._actualizar_visibilidad_fecha(),
        )
        self.combo_reporte.set("Ventas")
        self.combo_reporte.grid(row=1, column=0, padx=(0, 15), sticky="w")

        ctk.CTkLabel(barra, text="Rango").grid(row=0, column=1, sticky="w")
        self.combo_filtro_fecha = ctk.CTkComboBox(
            barra, values=FILTROS_DISPONIBLES, width=150,
            command=lambda _: self._actualizar_visibilidad_personalizado(),
        )
        self.combo_filtro_fecha.set("Hoy")
        self.combo_filtro_fecha.grid(row=1, column=1, padx=(0, 15), sticky="w")

        self.frame_personalizado = ctk.CTkFrame(barra, fg_color="transparent")
        ctk.CTkLabel(self.frame_personalizado, text="Desde (AAAA-MM-DD)").pack(anchor="w")
        self.entrada_desde = ctk.CTkEntry(self.frame_personalizado, width=120)
        self.entrada_desde.pack(side="left", padx=(0, 6))
        ctk.CTkLabel(self.frame_personalizado, text="Hasta").pack(side="left", padx=(6, 4))
        self.entrada_hasta = ctk.CTkEntry(self.frame_personalizado, width=120)
        self.entrada_hasta.pack(side="left")
        self.frame_personalizado.grid(row=1, column=2, padx=(0, 15), sticky="w")
        self.frame_personalizado.grid_remove()

        ctk.CTkButton(
            barra, text="Generar", width=110, command=self._generar
        ).grid(row=1, column=3, sticky="w")

        barra_exportar = ctk.CTkFrame(self, fg_color="transparent")
        barra_exportar.pack(fill="x", padx=24, pady=(6, 10))
        ctk.CTkButton(
            barra_exportar, text="⬇ Exportar CSV", width=140, fg_color="gray30",
            command=lambda: self._exportar("csv"),
        ).pack(side="left")
        ctk.CTkButton(
            barra_exportar, text="⬇ Exportar Excel", width=140, fg_color="gray30",
            command=lambda: self._exportar("excel"),
        ).pack(side="left", padx=10)
        ctk.CTkButton(
            barra_exportar, text="⬇ Exportar PDF", width=140, fg_color="gray30",
            command=lambda: self._exportar("pdf"),
        ).pack(side="left")

        self.etiqueta_error = ctk.CTkLabel(self, text="", text_color="#d64545")
        self.etiqueta_error.pack(anchor="w", padx=24)

    def _construir_tabla(self):
        self.contenedor_tabla = ctk.CTkFrame(self, fg_color="transparent")
        self.contenedor_tabla.pack(expand=True, fill="both", padx=24, pady=(0, 15))
        self.tabla = None

    def _actualizar_visibilidad_fecha(self):
        info = rep.REPORTES_DISPONIBLES[self.combo_reporte.get()]
        if info["usa_fecha"]:
            self.combo_filtro_fecha.configure(state="normal")
        else:
            self.combo_filtro_fecha.configure(state="disabled")

    def _actualizar_visibilidad_personalizado(self):
        if self.combo_filtro_fecha.get() == "Personalizado":
            self.frame_personalizado.grid()
        else:
            self.frame_personalizado.grid_remove()

    def _generar(self):
        nombre_reporte = self.combo_reporte.get()
        info = rep.REPORTES_DISPONIBLES[nombre_reporte]
        self.etiqueta_error.configure(text="")

        try:
            if info["usa_fecha"]:
                inicio, fin = rango_fecha(
                    self.combo_filtro_fecha.get(),
                    self.entrada_desde.get(), self.entrada_hasta.get(),
                )
                columnas, filas = info["funcion"](inicio, fin)
                self.titulo_actual = f"{nombre_reporte} ({inicio} a {fin})"
            else:
                columnas, filas = info["funcion"]()
                self.titulo_actual = nombre_reporte
        except ValueError as error:
            self.etiqueta_error.configure(text=str(error))
            return

        self.columnas_actuales = columnas
        self.filas_actuales = filas
        self._mostrar_tabla(columnas, filas)

    def _mostrar_tabla(self, columnas, filas):
        for widget in self.contenedor_tabla.winfo_children():
            widget.destroy()

        self.tabla = ttk.Treeview(
            self.contenedor_tabla, columns=list(range(len(columnas))),
            show="headings", selectmode="browse",
        )
        for i, nombre_col in enumerate(columnas):
            self.tabla.heading(i, text=nombre_col)
            self.tabla.column(i, width=130, anchor="w")

        scroll = ttk.Scrollbar(self.contenedor_tabla, orient="vertical", command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=scroll.set)
        self.tabla.pack(side="left", expand=True, fill="both")
        scroll.pack(side="right", fill="y")

        for fila in filas:
            self.tabla.insert("", "end", values=fila)

        if not filas:
            ctk.CTkLabel(
                self.contenedor_tabla, text="No hay datos en este rango.", text_color="gray"
            ).pack(pady=20)

    def _exportar(self, formato):
        if not self.filas_actuales and not self.columnas_actuales:
            messagebox.showinfo("Exportar", "Primero genera un reporte con el botón 'Generar'.")
            return

        extensiones = {"csv": ".csv", "excel": ".xlsx", "pdf": ".pdf"}
        tipos = {
            "csv": [("Archivo CSV", "*.csv")],
            "excel": [("Libro de Excel", "*.xlsx")],
            "pdf": [("Documento PDF", "*.pdf")],
        }
        ruta = filedialog.asksaveasfilename(
            defaultextension=extensiones[formato],
            filetypes=tipos[formato],
            initialfile=self.combo_reporte.get().replace(" ", "_"),
        )
        if not ruta:
            return

        try:
            if formato == "csv":
                exportar.exportar_csv(self.columnas_actuales, self.filas_actuales, ruta, self.titulo_actual)
            elif formato == "excel":
                exportar.exportar_excel(self.columnas_actuales, self.filas_actuales, ruta, self.titulo_actual)
            elif formato == "pdf":
                exportar.exportar_pdf(self.columnas_actuales, self.filas_actuales, ruta, self.titulo_actual)
        except ImportError:
            messagebox.showerror(
                "Falta una librería",
                f"Para exportar a {formato.upper()} necesitas instalar las dependencias: "
                f"pip install -r requirements.txt",
            )
            return
        except Exception as error:
            messagebox.showerror("Error al exportar", str(error))
            return

        messagebox.showinfo("Exportado", f"Reporte guardado en:\n{ruta}")
