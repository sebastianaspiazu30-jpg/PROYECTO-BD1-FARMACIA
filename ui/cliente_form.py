"""
cliente_form.py
------------------
Ventana modal para crear o editar un cliente. Cualquier usuario
logueado puede CREAR clientes (se necesita al vender fiado), pero
solo el administrador puede editar o desactivar.
"""

import customtkinter as ctk

from services import clientes_service as cli
from utils.validaciones import ValidacionError
from ui.ventanas import hacer_modal


class FormularioCliente(ctk.CTkToplevel):
    def __init__(self, padre, al_guardar, cliente_existente=None):
        super().__init__(padre)
        self.al_guardar = al_guardar
        self.cliente_existente = cliente_existente

        self.title("Editar cliente" if cliente_existente else "Nuevo cliente")
        self.geometry("400x500")
        self.minsize(360, 380)
        hacer_modal(self, padre)  # modal seguro (ver ui/ventanas.py)

        self._construir_interfaz()
        if cliente_existente:
            self._precargar_datos()

    def _campo(self, padre, etiqueta):
        ctk.CTkLabel(padre, text=etiqueta).pack(anchor="w", padx=30, pady=(10, 0))
        entrada = ctk.CTkEntry(padre, width=300)
        entrada.pack(padx=30)
        return entrada

    def _construir_interfaz(self):
        contenedor = ctk.CTkScrollableFrame(self, fg_color="transparent")
        contenedor.pack(expand=True, fill="both", padx=10, pady=10)

        self.entrada_nombre = self._campo(contenedor, "Nombre *")
        self.entrada_apellido = self._campo(contenedor, "Apellido")
        self.entrada_telefono = self._campo(contenedor, "Teléfono")
        self.entrada_direccion = self._campo(contenedor, "Dirección")
        self.entrada_ci = self._campo(contenedor, "CI / NIT")

        self.etiqueta_error = ctk.CTkLabel(
            contenedor, text="", text_color="#d64545", wraplength=300
        )
        self.etiqueta_error.pack(pady=(15, 0))

        ctk.CTkButton(
            contenedor, text="Guardar", width=300, command=self._guardar
        ).pack(pady=(20, 10))

    def _precargar_datos(self):
        c = self.cliente_existente
        self.entrada_nombre.insert(0, c["nombre"])
        self.entrada_apellido.insert(0, c.get("apellido") or "")
        self.entrada_telefono.insert(0, c.get("telefono") or "")
        self.entrada_direccion.insert(0, c.get("direccion") or "")
        self.entrada_ci.insert(0, c.get("ci_nit") or "")

    def _guardar(self):
        try:
            if self.cliente_existente:
                cli.editar_cliente(
                    self.cliente_existente["id_cliente"],
                    self.entrada_nombre.get(), self.entrada_apellido.get(),
                    self.entrada_telefono.get(), self.entrada_direccion.get(),
                    self.entrada_ci.get(),
                )
            else:
                cli.crear_cliente(
                    self.entrada_nombre.get(), self.entrada_apellido.get(),
                    self.entrada_telefono.get(), self.entrada_direccion.get(),
                    self.entrada_ci.get(),
                )
        except ValidacionError as error:
            self.etiqueta_error.configure(text=str(error))
            return

        self.destroy()
        self.al_guardar()
