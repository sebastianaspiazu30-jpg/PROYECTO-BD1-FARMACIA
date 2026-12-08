"""
compra_form.py
-----------------
Formulario para registrar una compra completa a un proveedor, con
varias líneas de productos a la vez (cada una con su cantidad,
precio de compra y fecha de vencimiento -> cada línea se convierte
en un lote nuevo al guardar).
"""

import customtkinter as ctk
from tkinter import messagebox

from services import proveedores_service as prov
from services import productos_service as ps
from services import compras_service as cs
from utils.validaciones import ValidacionError
from ui.ventanas import hacer_modal


class _FilaProducto:
    """Una fila de la compra: producto + cantidad + precio + vencimiento + lote."""

    def __init__(self, contenedor, mapa_productos, al_cambiar, al_quitar):
        self.mapa_productos = mapa_productos
        self.al_cambiar = al_cambiar

        self.frame = ctk.CTkFrame(contenedor, fg_color=("gray90", "gray20"))
        self.frame.pack(fill="x", pady=4)

        opciones = list(mapa_productos.keys()) or ["(No hay productos)"]
        self.combo_producto = ctk.CTkComboBox(
            self.frame, values=opciones, width=200, command=lambda _: al_cambiar()
        )
        self.combo_producto.set(opciones[0])
        self.combo_producto.grid(row=0, column=0, padx=4, pady=6)

        self.entrada_cantidad = ctk.CTkEntry(self.frame, width=70, placeholder_text="cant.")
        self.entrada_cantidad.grid(row=0, column=1, padx=4)
        self.entrada_cantidad.bind("<KeyRelease>", lambda e: al_cambiar())

        self.entrada_precio = ctk.CTkEntry(self.frame, width=80, placeholder_text="precio")
        self.entrada_precio.grid(row=0, column=2, padx=4)
        self.entrada_precio.bind("<KeyRelease>", lambda e: al_cambiar())

        self.entrada_fecha = ctk.CTkEntry(self.frame, width=100, placeholder_text="AAAA-MM-DD")
        self.entrada_fecha.grid(row=0, column=3, padx=4)

        self.entrada_lote = ctk.CTkEntry(self.frame, width=80, placeholder_text="lote (opc.)")
        self.entrada_lote.grid(row=0, column=4, padx=4)

        ctk.CTkButton(
            self.frame, text="✕", width=30, fg_color="#c62828", hover_color="#8e1e1e",
            command=lambda: al_quitar(self),
        ).grid(row=0, column=5, padx=4)

    def destruir(self):
        self.frame.destroy()

    def subtotal(self) -> float:
        try:
            cantidad = float(self.entrada_cantidad.get())
            precio = float(self.entrada_precio.get())
            return cantidad * precio
        except ValueError:
            return 0.0

    def a_diccionario(self) -> dict:
        nombre_producto = self.combo_producto.get()
        return {
            "id_producto": self.mapa_productos.get(nombre_producto),
            "cantidad": self.entrada_cantidad.get(),
            "precio_compra_unitario": self.entrada_precio.get(),
            "fecha_vencimiento": self.entrada_fecha.get(),
            "numero_lote": self.entrada_lote.get(),
        }


class FormularioCompra(ctk.CTkToplevel):
    def __init__(self, padre, al_guardar):
        super().__init__(padre)
        self.al_guardar = al_guardar
        self.filas = []

        self.title("Nueva compra")
        self.geometry("640x600")
        self.minsize(560, 450)
        hacer_modal(self, padre)  # modal seguro (ver ui/ventanas.py)

        self._construir_interfaz()
        self._agregar_fila()  # arranca con una línea vacía

    def _construir_interfaz(self):
        contenedor = ctk.CTkFrame(self, fg_color="transparent")
        contenedor.pack(expand=True, fill="both", padx=15, pady=15)

        # --- datos generales ---
        fila_general = ctk.CTkFrame(contenedor, fg_color="transparent")
        fila_general.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(fila_general, text="Proveedor *").grid(row=0, column=0, sticky="w")
        proveedores = prov.listar_proveedores()
        self._mapa_proveedores = {p["nombre"]: p["id_proveedor"] for p in proveedores}
        opciones_prov = list(self._mapa_proveedores.keys()) or ["(No hay proveedores)"]
        self.combo_proveedor = ctk.CTkComboBox(fila_general, values=opciones_prov, width=220)
        self.combo_proveedor.set(opciones_prov[0])
        self.combo_proveedor.grid(row=1, column=0, sticky="w", padx=(0, 15))

        ctk.CTkLabel(fila_general, text="N° de factura").grid(row=0, column=1, sticky="w")
        self.entrada_factura = ctk.CTkEntry(fila_general, width=180)
        self.entrada_factura.grid(row=1, column=1, sticky="w")

        # --- encabezados de las líneas ---
        encabezados = ctk.CTkFrame(contenedor, fg_color="transparent")
        encabezados.pack(fill="x", pady=(15, 2))
        for texto, ancho in [("Producto", 200), ("Cant.", 70), ("Precio", 80),
                              ("Vencimiento", 100), ("Lote", 80), ("", 30)]:
            ctk.CTkLabel(encabezados, text=texto, font=ctk.CTkFont(size=11, weight="bold"),
                         width=ancho).pack(side="left", padx=4)

        # --- líneas (scrollable) ---
        self.frame_lineas = ctk.CTkScrollableFrame(contenedor, height=220)
        self.frame_lineas.pack(fill="both", expand=True)

        ctk.CTkButton(
            contenedor, text="+ Agregar línea", width=140,
            fg_color="gray30", command=self._agregar_fila,
        ).pack(anchor="w", pady=(8, 0))

        # --- total y guardar ---
        pie = ctk.CTkFrame(contenedor, fg_color="transparent")
        pie.pack(fill="x", pady=(15, 0))

        self.etiqueta_total = ctk.CTkLabel(
            pie, text="Total: Bs 0.00", font=ctk.CTkFont(size=15, weight="bold")
        )
        self.etiqueta_total.pack(side="left")

        self.etiqueta_error = ctk.CTkLabel(contenedor, text="", text_color="#d64545")
        self.etiqueta_error.pack(anchor="w", pady=(5, 0))

        ctk.CTkButton(
            pie, text="Registrar compra", width=180, command=self._guardar
        ).pack(side="right")

    def _agregar_fila(self):
        productos = ps.listar_productos()
        mapa_productos = {f"{p['codigo']} - {p['nombre']}": p["id_producto"] for p in productos}
        fila = _FilaProducto(
            self.frame_lineas, mapa_productos,
            al_cambiar=self._actualizar_total, al_quitar=self._quitar_fila,
        )
        self.filas.append(fila)
        self._actualizar_total()

    def _quitar_fila(self, fila):
        if len(self.filas) == 1:
            messagebox.showinfo("Aviso", "La compra debe tener al menos una línea.")
            return
        fila.destruir()
        self.filas.remove(fila)
        self._actualizar_total()

    def _actualizar_total(self):
        total = sum(f.subtotal() for f in self.filas)
        self.etiqueta_total.configure(text=f"Total: Bs {total:.2f}")

    def _guardar(self):
        nombre_proveedor = self.combo_proveedor.get()
        id_proveedor = self._mapa_proveedores.get(nombre_proveedor)

        if id_proveedor is None:
            self.etiqueta_error.configure(text="Selecciona un proveedor válido.")
            return

        lineas = [f.a_diccionario() for f in self.filas]

        try:
            cs.registrar_compra(id_proveedor, self.entrada_factura.get(), lineas)
        except ValidacionError as error:
            self.etiqueta_error.configure(text=str(error))
            return

        self.destroy()
        self.al_guardar()
