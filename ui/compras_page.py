"""
compras_page.py
------------------
Página "Compras": tabla con el historial de compras registradas, y
un botón para ver el detalle (qué productos, cantidades y precios
trajo cada compra).
"""

import customtkinter as ctk
from tkinter import ttk, messagebox

from services import compras_service as cs


def construir(frame_contenedor):
    for widget in frame_contenedor.winfo_children():
        widget.destroy()
    pagina = _PaginaCompras(frame_contenedor)
    pagina.pack(expand=True, fill="both")


class _PaginaCompras(ctk.CTkFrame):
    def __init__(self, padre):
        super().__init__(padre, fg_color="transparent")
        self._construir_encabezado()
        self._construir_tabla()
        self.refrescar()

    def _construir_encabezado(self):
        ctk.CTkLabel(
            self, text="Compras", font=ctk.CTkFont(size=22, weight="bold")
        ).pack(anchor="w", padx=24, pady=(20, 10))

        barra = ctk.CTkFrame(self, fg_color="transparent")
        barra.pack(fill="x", padx=24, pady=(0, 10))
        ctk.CTkButton(
            barra, text="+ Nueva compra", width=160, command=self._nueva_compra
        ).pack(side="left")
        ctk.CTkButton(
            barra, text="Ver detalle", width=140, fg_color="gray30",
            command=self._ver_detalle,
        ).pack(side="left", padx=10)

    def _construir_tabla(self):
        contenedor_tabla = ctk.CTkFrame(self, fg_color="transparent")
        contenedor_tabla.pack(expand=True, fill="both", padx=24, pady=(0, 15))

        columnas = ("id", "proveedor", "factura", "fecha", "total", "estado", "usuario")
        encabezados = ("#", "Proveedor", "Factura", "Fecha", "Total", "Estado", "Registrado por")

        self.tabla = ttk.Treeview(
            contenedor_tabla, columns=columnas, show="headings", selectmode="browse"
        )
        anchos = (40, 160, 100, 140, 90, 90, 140)
        for col, encabezado, ancho in zip(columnas, encabezados, anchos):
            self.tabla.heading(col, text=encabezado)
            self.tabla.column(col, width=ancho, anchor="w")

        scroll = ttk.Scrollbar(contenedor_tabla, orient="vertical", command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=scroll.set)
        self.tabla.pack(side="left", expand=True, fill="both")
        scroll.pack(side="right", fill="y")

        self.tabla.bind("<Double-1>", lambda e: self._ver_detalle())

    def refrescar(self):
        compras = cs.listar_compras()
        self._compras_por_iid = {}

        for fila in self.tabla.get_children():
            self.tabla.delete(fila)

        for c in compras:
            iid = self.tabla.insert(
                "", "end",
                values=(
                    c["id_compra"], c["nombre_proveedor"], c["numero_factura"] or "—",
                    c["fecha"], f"Bs {c['total']:.2f}", c["estado"], c["nombre_usuario"],
                ),
            )
            self._compras_por_iid[iid] = c

    def _compra_seleccionada(self):
        seleccion = self.tabla.selection()
        return self._compras_por_iid.get(seleccion[0]) if seleccion else None

    def _nueva_compra(self):
        from ui.compra_form import FormularioCompra
        FormularioCompra(self, al_guardar=self.refrescar)

    def _ver_detalle(self):
        compra = self._compra_seleccionada()
        if not compra:
            messagebox.showinfo("Ver detalle", "Selecciona una compra de la tabla primero.")
            return

        lineas = cs.detalle_compra(compra["id_compra"])
        texto = f"Compra #{compra['id_compra']} — {compra['nombre_proveedor']}\n"
        texto += f"Factura: {compra['numero_factura'] or '—'} | Estado: {compra['estado']}\n\n"
        for l in lineas:
            subtotal = l["cantidad"] * l["precio_compra_unitario"]
            texto += (
                f"• {l['codigo']} - {l['nombre_producto']}: "
                f"{l['cantidad']} x Bs {l['precio_compra_unitario']:.2f} = Bs {subtotal:.2f}\n"
            )
        texto += f"\nTOTAL: Bs {compra['total']:.2f}"

        messagebox.showinfo(f"Detalle de compra #{compra['id_compra']}", texto)
