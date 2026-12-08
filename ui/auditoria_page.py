"""
auditoria_page.py
--------------------
Página "Auditoría": muestra el registro de quién hizo qué y cuándo.
Solo lectura.
"""

import customtkinter as ctk
from tkinter import ttk

from services import auditoria_service as aud


def construir(frame_contenedor):
    for widget in frame_contenedor.winfo_children():
        widget.destroy()
    pagina = _PaginaAuditoria(frame_contenedor)
    pagina.pack(expand=True, fill="both")


class _PaginaAuditoria(ctk.CTkFrame):
    def __init__(self, padre):
        super().__init__(padre, fg_color="transparent")
        self._construir_encabezado()
        self._construir_tabla()
        self.refrescar()

    def _construir_encabezado(self):
        ctk.CTkLabel(
            self, text="Auditoría", font=ctk.CTkFont(size=22, weight="bold")
        ).pack(anchor="w", padx=24, pady=(20, 4))
        ctk.CTkLabel(
            self, text="Registro de quién hizo cada operación en el sistema.",
            text_color="gray",
        ).pack(anchor="w", padx=24, pady=(0, 10))

    def _construir_tabla(self):
        contenedor_tabla = ctk.CTkFrame(self, fg_color="transparent")
        contenedor_tabla.pack(expand=True, fill="both", padx=24, pady=(0, 15))

        columnas = ("fecha", "usuario", "accion", "modulo", "descripcion")
        encabezados = ("Fecha y hora", "Usuario", "Acción", "Módulo", "Descripción")

        self.tabla = ttk.Treeview(
            contenedor_tabla, columns=columnas, show="headings", selectmode="browse"
        )
        anchos = (140, 130, 160, 100, 320)
        for col, encabezado, ancho in zip(columnas, encabezados, anchos):
            self.tabla.heading(col, text=encabezado)
            self.tabla.column(col, width=ancho, anchor="w")

        scroll = ttk.Scrollbar(contenedor_tabla, orient="vertical", command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=scroll.set)
        self.tabla.pack(side="left", expand=True, fill="both")
        scroll.pack(side="right", fill="y")

    def refrescar(self):
        registros = aud.listar_auditoria()
        for fila in self.tabla.get_children():
            self.tabla.delete(fila)
        for r in registros:
            self.tabla.insert(
                "", "end",
                values=(r["fecha_hora"], r["nombre_usuario"], r["accion"],
                        r["modulo"], r["descripcion"]),
            )
