"""
proveedores_page.py
----------------------
Página "Proveedores": tabla con búsqueda y botones para crear,
editar y desactivar. Solo la ve el administrador (el menú del
empleado ni siquiera tiene esta opción).
"""

import customtkinter as ctk
from tkinter import ttk, messagebox

from services import proveedores_service as prov


def construir(frame_contenedor):
    for widget in frame_contenedor.winfo_children():
        widget.destroy()
    pagina = _PaginaProveedores(frame_contenedor)
    pagina.pack(expand=True, fill="both")


class _PaginaProveedores(ctk.CTkFrame):
    def __init__(self, padre):
        super().__init__(padre, fg_color="transparent")
        self._construir_encabezado()
        self._construir_tabla()
        self.refrescar()

    def _construir_encabezado(self):
        ctk.CTkLabel(
            self, text="Proveedores", font=ctk.CTkFont(size=22, weight="bold")
        ).pack(anchor="w", padx=24, pady=(20, 10))

        barra = ctk.CTkFrame(self, fg_color="transparent")
        barra.pack(fill="x", padx=24, pady=(0, 10))

        self.entrada_busqueda = ctk.CTkEntry(
            barra, placeholder_text="Buscar por nombre o empresa...", width=280
        )
        self.entrada_busqueda.pack(side="left")
        self.entrada_busqueda.bind("<KeyRelease>", lambda e: self.refrescar())

        ctk.CTkButton(
            barra, text="+ Nuevo proveedor", width=160, command=self._nuevo_proveedor
        ).pack(side="left", padx=10)

    def _construir_tabla(self):
        contenedor_tabla = ctk.CTkFrame(self, fg_color="transparent")
        contenedor_tabla.pack(expand=True, fill="both", padx=24, pady=(0, 10))

        columnas = ("nombre", "empresa", "telefono", "nit", "plazo")
        encabezados = ("Nombre", "Empresa", "Teléfono", "NIT", "Plazo crédito")

        self.tabla = ttk.Treeview(
            contenedor_tabla, columns=columnas, show="headings", selectmode="browse"
        )
        for col, encabezado in zip(columnas, encabezados):
            self.tabla.heading(col, text=encabezado)
            self.tabla.column(col, width=140, anchor="w")

        scroll = ttk.Scrollbar(contenedor_tabla, orient="vertical", command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=scroll.set)
        self.tabla.pack(side="left", expand=True, fill="both")
        scroll.pack(side="right", fill="y")

        barra_acciones = ctk.CTkFrame(self, fg_color="transparent")
        barra_acciones.pack(fill="x", padx=24, pady=(0, 15))
        ctk.CTkButton(
            barra_acciones, text="Editar seleccionado", width=160,
            command=self._editar_proveedor,
        ).pack(side="left")
        ctk.CTkButton(
            barra_acciones, text="Desactivar seleccionado", width=170,
            fg_color="#c62828", hover_color="#8e1e1e",
            command=self._desactivar_proveedor,
        ).pack(side="left", padx=10)

    def refrescar(self):
        busqueda = self.entrada_busqueda.get().strip()
        proveedores = prov.listar_proveedores(busqueda=busqueda)
        self._proveedores_por_iid = {}

        for fila in self.tabla.get_children():
            self.tabla.delete(fila)

        for p in proveedores:
            plazo = f"{p['plazo_credito_dias']} días" if p["plazo_credito_dias"] else "Contado"
            iid = self.tabla.insert(
                "", "end",
                values=(p["nombre"], p["empresa"] or "—", p["telefono"] or "—",
                        p["nit"] or "—", plazo),
            )
            self._proveedores_por_iid[iid] = p

    def _proveedor_seleccionado(self):
        seleccion = self.tabla.selection()
        return self._proveedores_por_iid.get(seleccion[0]) if seleccion else None

    def _nuevo_proveedor(self):
        from ui.proveedor_form import FormularioProveedor
        FormularioProveedor(self, al_guardar=self.refrescar)

    def _editar_proveedor(self):
        proveedor = self._proveedor_seleccionado()
        if not proveedor:
            messagebox.showinfo("Editar proveedor", "Selecciona un proveedor primero.")
            return
        from ui.proveedor_form import FormularioProveedor
        FormularioProveedor(self, al_guardar=self.refrescar, proveedor_existente=proveedor)

    def _desactivar_proveedor(self):
        proveedor = self._proveedor_seleccionado()
        if not proveedor:
            messagebox.showinfo("Desactivar proveedor", "Selecciona un proveedor primero.")
            return
        if messagebox.askyesno("Confirmar", f"¿Desactivar '{proveedor['nombre']}'?"):
            prov.desactivar_proveedor(proveedor["id_proveedor"])
            self.refrescar()
