"""
entrada_stock_form.py
------------------------
Ventana modal para registrar una entrada de mercadería: elegir
producto, cantidad, número de lote (opcional) y fecha de vencimiento.
Esto es lo que crea un LOTE nuevo y hace subir el stock disponible.
"""

import customtkinter as ctk

from services import productos_service as ps
from services import inventario_service as inv
from services.productos_service import ValidacionError
from ui.ventanas import hacer_modal


class FormularioEntradaStock(ctk.CTkToplevel):
    def __init__(self, padre, al_guardar):
        super().__init__(padre)
        self.al_guardar = al_guardar

        self.title("Registrar entrada de mercadería")
        self.geometry("440x560")
        self.minsize(400, 400)
        hacer_modal(self, padre)  # modal seguro (ver ui/ventanas.py)

        self._construir_interfaz()

    def _construir_interfaz(self):
        contenedor = ctk.CTkScrollableFrame(self, fg_color="transparent")
        contenedor.pack(expand=True, fill="both", padx=10, pady=10)

        ctk.CTkLabel(
            contenedor, text="Nueva entrada de stock",
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(anchor="w", pady=(0, 15))

        ctk.CTkLabel(contenedor, text="Producto *").pack(anchor="w")
        productos = ps.listar_productos()
        self._map_productos = {
            f"{p['codigo']} - {p['nombre']}": p["id_producto"] for p in productos
        }
        opciones = list(self._map_productos.keys()) or ["(No hay productos creados)"]
        self.combo_producto = ctk.CTkComboBox(contenedor, values=opciones, width=340)
        self.combo_producto.set(opciones[0])
        self.combo_producto.pack(pady=(0, 10))

        ctk.CTkLabel(contenedor, text="Cantidad que ingresa *").pack(anchor="w")
        self.entrada_cantidad = ctk.CTkEntry(contenedor, width=340, placeholder_text="ej. 50")
        self.entrada_cantidad.pack(pady=(0, 10))

        ctk.CTkLabel(contenedor, text="Fecha de vencimiento * (AAAA-MM-DD)").pack(anchor="w")
        self.entrada_fecha = ctk.CTkEntry(contenedor, width=340, placeholder_text="ej. 2026-12-31")
        self.entrada_fecha.pack(pady=(0, 10))

        ctk.CTkLabel(contenedor, text="Número de lote (opcional)").pack(anchor="w")
        self.entrada_numero_lote = ctk.CTkEntry(contenedor, width=340)
        self.entrada_numero_lote.pack(pady=(0, 10))

        self.etiqueta_error = ctk.CTkLabel(
            contenedor, text="", text_color="#d64545", wraplength=340
        )
        self.etiqueta_error.pack(pady=(5, 0))

        ctk.CTkButton(
            contenedor, text="Registrar entrada", width=340, command=self._guardar
        ).pack(pady=(20, 0))

    def _guardar(self):
        nombre_producto = self.combo_producto.get()
        id_producto = self._map_productos.get(nombre_producto)

        if id_producto is None:
            self.etiqueta_error.configure(text="Selecciona un producto válido.")
            return

        try:
            inv.registrar_entrada(
                id_producto,
                self.entrada_cantidad.get(),
                self.entrada_fecha.get(),
                numero_lote=self.entrada_numero_lote.get(),
            )
        except ValidacionError as error:
            self.etiqueta_error.configure(text=str(error))
            return

        self.destroy()
        self.al_guardar()
