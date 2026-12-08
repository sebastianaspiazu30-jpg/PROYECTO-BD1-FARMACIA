"""
proveedor_form.py
--------------------
Ventana modal para crear o editar un proveedor. Mismo patrón que
producto_form.py.
"""

import customtkinter as ctk

from services import proveedores_service as prov
from utils.validaciones import ValidacionError
from ui.ventanas import hacer_modal


class FormularioProveedor(ctk.CTkToplevel):
    def __init__(self, padre, al_guardar, proveedor_existente=None):
        super().__init__(padre)
        self.al_guardar = al_guardar
        self.proveedor_existente = proveedor_existente

        self.title("Editar proveedor" if proveedor_existente else "Nuevo proveedor")
        self.geometry("440x620")
        self.minsize(400, 400)
        hacer_modal(self, padre)  # modal seguro (ver ui/ventanas.py)

        self._construir_interfaz()
        if proveedor_existente:
            self._precargar_datos()

    def _campo(self, padre, etiqueta):
        ctk.CTkLabel(padre, text=etiqueta).pack(anchor="w", padx=30, pady=(10, 0))
        entrada = ctk.CTkEntry(padre, width=340)
        entrada.pack(padx=30)
        return entrada

    def _construir_interfaz(self):
        contenedor = ctk.CTkScrollableFrame(self, fg_color="transparent")
        contenedor.pack(expand=True, fill="both", padx=10, pady=10)

        self.entrada_nombre = self._campo(contenedor, "Nombre *")
        self.entrada_empresa = self._campo(contenedor, "Empresa")
        self.entrada_telefono = self._campo(contenedor, "Teléfono")
        self.entrada_correo = self._campo(contenedor, "Correo")
        self.entrada_direccion = self._campo(contenedor, "Dirección")
        self.entrada_nit = self._campo(contenedor, "NIT / documento")
        self.entrada_plazo = self._campo(contenedor, "Plazo de crédito (días, 0 = contado)")

        self.etiqueta_error = ctk.CTkLabel(
            contenedor, text="", text_color="#d64545", wraplength=340
        )
        self.etiqueta_error.pack(pady=(15, 0))

        ctk.CTkButton(
            contenedor, text="Guardar", width=340, command=self._guardar
        ).pack(pady=(20, 10))

    def _precargar_datos(self):
        p = self.proveedor_existente
        self.entrada_nombre.insert(0, p["nombre"])
        self.entrada_empresa.insert(0, p.get("empresa") or "")
        self.entrada_telefono.insert(0, p.get("telefono") or "")
        self.entrada_correo.insert(0, p.get("correo") or "")
        self.entrada_direccion.insert(0, p.get("direccion") or "")
        self.entrada_nit.insert(0, p.get("nit") or "")
        self.entrada_plazo.insert(0, str(p.get("plazo_credito_dias") or 0))

    def _guardar(self):
        try:
            if self.proveedor_existente:
                prov.editar_proveedor(
                    self.proveedor_existente["id_proveedor"],
                    self.entrada_nombre.get(), self.entrada_empresa.get(),
                    self.entrada_telefono.get(), self.entrada_correo.get(),
                    self.entrada_direccion.get(), self.entrada_nit.get(),
                    self.entrada_plazo.get(),
                )
            else:
                prov.crear_proveedor(
                    self.entrada_nombre.get(), self.entrada_empresa.get(),
                    self.entrada_telefono.get(), self.entrada_correo.get(),
                    self.entrada_direccion.get(), self.entrada_nit.get(),
                    self.entrada_plazo.get(),
                )
        except ValidacionError as error:
            self.etiqueta_error.configure(text=str(error))
            return

        self.destroy()
        self.al_guardar()
