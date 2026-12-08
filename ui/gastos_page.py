"""
gastos_page.py
-----------------
Página "Gastos": tabla con el historial y un formulario simple para
registrar uno nuevo.
"""

import customtkinter as ctk
from tkinter import ttk, messagebox

from services import gastos_service as gs
from utils.validaciones import ValidacionError
from ui.ventanas import hacer_modal


def construir(frame_contenedor):
    for widget in frame_contenedor.winfo_children():
        widget.destroy()
    pagina = _PaginaGastos(frame_contenedor)
    pagina.pack(expand=True, fill="both")


class _PaginaGastos(ctk.CTkFrame):
    def __init__(self, padre):
        super().__init__(padre, fg_color="transparent")
        self._construir_encabezado()
        self._construir_tabla()
        self.refrescar()

    def _construir_encabezado(self):
        ctk.CTkLabel(
            self, text="Gastos", font=ctk.CTkFont(size=22, weight="bold")
        ).pack(anchor="w", padx=24, pady=(20, 10))

        ctk.CTkButton(
            self, text="+ Nuevo gasto", width=150, command=self._nuevo_gasto
        ).pack(anchor="w", padx=24, pady=(0, 10))

    def _construir_tabla(self):
        contenedor_tabla = ctk.CTkFrame(self, fg_color="transparent")
        contenedor_tabla.pack(expand=True, fill="both", padx=24, pady=(0, 15))

        columnas = ("fecha", "concepto", "categoria", "monto", "metodo", "usuario")
        encabezados = ("Fecha", "Concepto", "Categoría", "Monto", "Método", "Registrado por")

        self.tabla = ttk.Treeview(
            contenedor_tabla, columns=columnas, show="headings", selectmode="browse"
        )
        anchos = (140, 180, 140, 90, 80, 140)
        for col, encabezado, ancho in zip(columnas, encabezados, anchos):
            self.tabla.heading(col, text=encabezado)
            self.tabla.column(col, width=ancho, anchor="w")

        scroll = ttk.Scrollbar(contenedor_tabla, orient="vertical", command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=scroll.set)
        self.tabla.pack(side="left", expand=True, fill="both")
        scroll.pack(side="right", fill="y")

    def refrescar(self):
        gastos = gs.listar_gastos()
        for fila in self.tabla.get_children():
            self.tabla.delete(fila)
        for g in gastos:
            self.tabla.insert(
                "", "end",
                values=(g["fecha_hora"], g["concepto"], g["categoria"],
                        f"Bs {g['monto']:.2f}", g["metodo_pago"], g["nombre_usuario"]),
            )

    def _nuevo_gasto(self):
        _FormularioGasto(self, al_guardar=self.refrescar)


class _FormularioGasto(ctk.CTkToplevel):
    def __init__(self, padre, al_guardar):
        super().__init__(padre)
        self.al_guardar = al_guardar

        self.title("Nuevo gasto")
        self.geometry("400x520")
        self.minsize(360, 400)
        hacer_modal(self, padre)  # modal seguro (ver ui/ventanas.py)

        contenedor = ctk.CTkScrollableFrame(self, fg_color="transparent")
        contenedor.pack(expand=True, fill="both", padx=10, pady=10)

        ctk.CTkLabel(contenedor, text="Concepto *").pack(anchor="w", padx=30, pady=(10, 0))
        self.entrada_concepto = ctk.CTkEntry(contenedor, width=300)
        self.entrada_concepto.pack(padx=30)

        ctk.CTkLabel(contenedor, text="Categoría").pack(anchor="w", padx=30, pady=(10, 0))
        self.combo_categoria = ctk.CTkComboBox(contenedor, values=gs.CATEGORIAS_GASTO, width=300)
        self.combo_categoria.set(gs.CATEGORIAS_GASTO[0])
        self.combo_categoria.pack(padx=30)

        ctk.CTkLabel(contenedor, text="Monto *").pack(anchor="w", padx=30, pady=(10, 0))
        self.entrada_monto = ctk.CTkEntry(contenedor, width=300, placeholder_text="ej. 150.00")
        self.entrada_monto.pack(padx=30)

        ctk.CTkLabel(contenedor, text="Método de pago").pack(anchor="w", padx=30, pady=(10, 0))
        self.combo_metodo = ctk.CTkComboBox(contenedor, values=gs.METODOS_PAGO_GASTO, width=300)
        self.combo_metodo.set("efectivo")
        self.combo_metodo.pack(padx=30)

        ctk.CTkLabel(contenedor, text="Descripción / observación").pack(anchor="w", padx=30, pady=(10, 0))
        self.entrada_descripcion = ctk.CTkEntry(contenedor, width=300)
        self.entrada_descripcion.pack(padx=30)

        self.etiqueta_error = ctk.CTkLabel(contenedor, text="", text_color="#d64545", wraplength=300)
        self.etiqueta_error.pack(pady=(15, 0))

        ctk.CTkButton(
            contenedor, text="Registrar gasto", width=300, command=self._guardar
        ).pack(pady=(20, 10))

    def _guardar(self):
        try:
            gs.registrar_gasto(
                self.entrada_concepto.get(), self.combo_categoria.get(),
                self.entrada_monto.get(), self.combo_metodo.get(),
                self.entrada_descripcion.get(),
            )
        except ValidacionError as error:
            self.etiqueta_error.configure(text=str(error))
            return
        self.destroy()
        self.al_guardar()
