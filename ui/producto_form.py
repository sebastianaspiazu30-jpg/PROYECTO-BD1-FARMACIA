"""
producto_form.py
-------------------
Ventana modal (Toplevel) para crear o editar un producto. Se usa la
misma ventana para ambos casos: si se le pasa `producto_existente`,
entra en modo edición y precarga los datos.
"""

import customtkinter as ctk
from tkinter import messagebox

from services import productos_service as ps
from services.productos_service import ValidacionError
from ui.ventanas import hacer_modal


class FormularioProducto(ctk.CTkToplevel):
    def __init__(self, padre, al_guardar, producto_existente=None):
        super().__init__(padre)
        self.al_guardar = al_guardar
        self.producto_existente = producto_existente

        self.title("Editar producto" if producto_existente else "Nuevo producto")
        self.geometry("440x620")
        self.resizable(False, False)
        hacer_modal(self, padre)  # modal seguro (ver ui/ventanas.py)

        self._construir_interfaz()
        if producto_existente:
            self._precargar_datos()

    def _campo(self, padre, etiqueta):
        ctk.CTkLabel(padre, text=etiqueta).pack(anchor="w", padx=30, pady=(10, 0))
        entrada = ctk.CTkEntry(padre, width=340)
        entrada.pack(padx=30)
        return entrada

    def _construir_interfaz(self):
        contenedor = ctk.CTkScrollableFrame(self, fg_color="transparent")
        contenedor.pack(expand=True, fill="both", padx=10, pady=10)

        self.entrada_codigo = self._campo(contenedor, "Código *")
        self.entrada_nombre = self._campo(contenedor, "Nombre *")

        ctk.CTkLabel(contenedor, text="Categoría").pack(anchor="w", padx=30, pady=(10, 0))
        categorias = ps.listar_categorias()
        self._map_categorias = {c["nombre"]: c["id_categoria"] for c in categorias}
        opciones = ["(Sin categoría)"] + list(self._map_categorias.keys())
        self.combo_categoria = ctk.CTkComboBox(contenedor, values=opciones, width=340)
        self.combo_categoria.set(opciones[0])
        self.combo_categoria.pack(padx=30)

        self.entrada_marca = self._campo(contenedor, "Marca")
        self.entrada_descripcion = self._campo(contenedor, "Descripción")
        self.entrada_precio_compra = self._campo(contenedor, "Precio de compra *")
        self.entrada_precio_venta = self._campo(contenedor, "Precio de venta *")
        self.entrada_stock_minimo = self._campo(contenedor, "Stock mínimo *")

        self.etiqueta_error = ctk.CTkLabel(
            contenedor, text="", text_color="#d64545", wraplength=340
        )
        self.etiqueta_error.pack(pady=(15, 0))

        ctk.CTkButton(
            contenedor, text="Guardar", width=340, command=self._guardar
        ).pack(pady=(20, 10))

    def _precargar_datos(self):
        p = self.producto_existente
        self.entrada_codigo.insert(0, p["codigo"])
        self.entrada_nombre.insert(0, p["nombre"])
        self.entrada_marca.insert(0, p.get("marca") or "")
        self.entrada_descripcion.insert(0, p.get("descripcion") or "")
        self.entrada_precio_compra.insert(0, str(p["precio_compra"]))
        self.entrada_precio_venta.insert(0, str(p["precio_venta"]))
        self.entrada_stock_minimo.insert(0, str(p["stock_minimo"]))

        if p.get("nombre_categoria"):
            self.combo_categoria.set(p["nombre_categoria"])

    def _guardar(self):
        nombre_categoria = self.combo_categoria.get()
        id_categoria = self._map_categorias.get(nombre_categoria)

        try:
            if self.producto_existente:
                ps.editar_producto(
                    self.producto_existente["id_producto"],
                    self.entrada_codigo.get(),
                    self.entrada_nombre.get(),
                    id_categoria,
                    self.entrada_descripcion.get(),
                    self.entrada_marca.get(),
                    self.entrada_precio_compra.get(),
                    self.entrada_precio_venta.get(),
                    self.entrada_stock_minimo.get(),
                )
            else:
                ps.crear_producto(
                    self.entrada_codigo.get(),
                    self.entrada_nombre.get(),
                    id_categoria,
                    self.entrada_descripcion.get(),
                    self.entrada_marca.get(),
                    self.entrada_precio_compra.get(),
                    self.entrada_precio_venta.get(),
                    self.entrada_stock_minimo.get(),
                )
        except ValidacionError as error:
            self.etiqueta_error.configure(text=str(error))
            return

        self.destroy()
        self.al_guardar()
