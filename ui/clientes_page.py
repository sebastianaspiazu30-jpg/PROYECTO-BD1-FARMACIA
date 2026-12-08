"""
clientes_page.py
-------------------
Página "Clientes": lista de clientes con su deuda total (fiado), y
un botón para ver/pagar los créditos pendientes de cada uno.
"""

import customtkinter as ctk
from tkinter import ttk, messagebox

from services import clientes_service as cli
from utils.validaciones import ValidacionError
from ui.ventanas import hacer_modal


def construir(frame_contenedor):
    for widget in frame_contenedor.winfo_children():
        widget.destroy()
    pagina = _PaginaClientes(frame_contenedor)
    pagina.pack(expand=True, fill="both")


class _PaginaClientes(ctk.CTkFrame):
    def __init__(self, padre):
        super().__init__(padre, fg_color="transparent")
        self._construir_encabezado()
        self._construir_tabla()
        self.refrescar()

    def _construir_encabezado(self):
        ctk.CTkLabel(
            self, text="Clientes", font=ctk.CTkFont(size=22, weight="bold")
        ).pack(anchor="w", padx=24, pady=(20, 10))

        barra = ctk.CTkFrame(self, fg_color="transparent")
        barra.pack(fill="x", padx=24, pady=(0, 10))

        self.entrada_busqueda = ctk.CTkEntry(
            barra, placeholder_text="Buscar por nombre o CI...", width=260
        )
        self.entrada_busqueda.pack(side="left")
        self.entrada_busqueda.bind("<KeyRelease>", lambda e: self.refrescar())

        ctk.CTkButton(
            barra, text="+ Nuevo cliente", width=150, command=self._nuevo_cliente
        ).pack(side="left", padx=10)

    def _construir_tabla(self):
        contenedor_tabla = ctk.CTkFrame(self, fg_color="transparent")
        contenedor_tabla.pack(expand=True, fill="both", padx=24, pady=(0, 10))

        columnas = ("nombre", "telefono", "ci", "deuda")
        encabezados = ("Nombre", "Teléfono", "CI/NIT", "Deuda pendiente")

        self.tabla = ttk.Treeview(
            contenedor_tabla, columns=columnas, show="headings", selectmode="browse"
        )
        for col, encabezado in zip(columnas, encabezados):
            self.tabla.heading(col, text=encabezado)
            self.tabla.column(col, width=160, anchor="w")

        scroll = ttk.Scrollbar(contenedor_tabla, orient="vertical", command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=scroll.set)
        self.tabla.pack(side="left", expand=True, fill="both")
        scroll.pack(side="right", fill="y")

        barra_acciones = ctk.CTkFrame(self, fg_color="transparent")
        barra_acciones.pack(fill="x", padx=24, pady=(0, 15))
        ctk.CTkButton(
            barra_acciones, text="Editar seleccionado", width=160,
            command=self._editar_cliente,
        ).pack(side="left")
        ctk.CTkButton(
            barra_acciones, text="Ver / pagar créditos", width=170,
            fg_color="#1565c0", hover_color="#0d47a1", command=self._ver_creditos,
        ).pack(side="left", padx=10)

    def refrescar(self):
        busqueda = self.entrada_busqueda.get().strip()
        clientes = cli.listar_clientes(busqueda=busqueda)
        self._clientes_por_iid = {}

        for fila in self.tabla.get_children():
            self.tabla.delete(fila)

        for c in clientes:
            iid = self.tabla.insert(
                "", "end",
                values=(
                    f"{c['nombre']} {c['apellido'] or ''}".strip(),
                    c["telefono"] or "—", c["ci_nit"] or "—",
                    f"Bs {c['deuda_total']:.2f}" if c["deuda_total"] > 0 else "Sin deuda",
                ),
            )
            self._clientes_por_iid[iid] = c

    def _cliente_seleccionado(self):
        seleccion = self.tabla.selection()
        return self._clientes_por_iid.get(seleccion[0]) if seleccion else None

    def _nuevo_cliente(self):
        from ui.cliente_form import FormularioCliente
        FormularioCliente(self, al_guardar=self.refrescar)

    def _editar_cliente(self):
        cliente = self._cliente_seleccionado()
        if not cliente:
            messagebox.showinfo("Editar cliente", "Selecciona un cliente primero.")
            return
        from ui.cliente_form import FormularioCliente
        FormularioCliente(self, al_guardar=self.refrescar, cliente_existente=cliente)

    def _ver_creditos(self):
        cliente = self._cliente_seleccionado()
        if not cliente:
            messagebox.showinfo("Créditos", "Selecciona un cliente primero.")
            return
        _VentanaCreditos(self, cliente, al_cambiar=self.refrescar)


class _VentanaCreditos(ctk.CTkToplevel):
    def __init__(self, padre, cliente, al_cambiar):
        super().__init__(padre)
        self.cliente = cliente
        self.al_cambiar = al_cambiar

        self.title(f"Créditos de {cliente['nombre']}")
        self.geometry("460x420")
        hacer_modal(self, padre)  # modal seguro (ver ui/ventanas.py)

        ctk.CTkLabel(
            self, text=f"Créditos pendientes — {cliente['nombre']} {cliente['apellido'] or ''}",
            font=ctk.CTkFont(size=15, weight="bold"), wraplength=420,
        ).pack(padx=20, pady=(20, 10), anchor="w")

        self.frame_lista = ctk.CTkScrollableFrame(self)
        self.frame_lista.pack(expand=True, fill="both", padx=20, pady=(0, 15))

        self._refrescar_lista()

    def _refrescar_lista(self):
        for widget in self.frame_lista.winfo_children():
            widget.destroy()

        creditos = cli.listar_creditos_pendientes(self.cliente["id_cliente"])
        if not creditos:
            ctk.CTkLabel(self.frame_lista, text="Este cliente no tiene deudas pendientes. 🎉").pack(pady=20)
            return

        for credito in creditos:
            fila = ctk.CTkFrame(self.frame_lista, fg_color=("gray90", "gray20"))
            fila.pack(fill="x", pady=4)

            ctk.CTkLabel(
                fila,
                text=(f"Venta #{credito['id_venta']} · {credito['fecha']}\n"
                      f"Saldo: Bs {credito['saldo_pendiente']:.2f} "
                      f"(de Bs {credito['monto_total']:.2f}) · {credito['estado']}"),
                justify="left",
            ).pack(side="left", padx=10, pady=8)

            ctk.CTkButton(
                fila, text="Registrar pago", width=110,
                command=lambda c=credito: self._registrar_pago(c),
            ).pack(side="right", padx=10)

    def _registrar_pago(self, credito):
        dialogo = ctk.CTkInputDialog(
            text=f"Monto a pagar (saldo pendiente: Bs {credito['saldo_pendiente']:.2f}):",
            title="Registrar pago",
        )
        monto = dialogo.get_input()
        if not monto:
            return
        try:
            cli.registrar_pago_credito(credito["id_credito"], monto)
        except ValidacionError as error:
            messagebox.showerror("Error", str(error))
            return

        self._refrescar_lista()
        self.al_cambiar()
