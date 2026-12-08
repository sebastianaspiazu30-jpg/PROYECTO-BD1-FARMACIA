"""
ventas_page.py
-----------------
Página "Ventas" del administrador: historial completo (quién vendió
qué, cuándo, cuánto y cómo se pagó), más un botón para abrir el
carrito de venta en una ventana emergente (el admin también puede
vender, no solo consultar).
"""

import customtkinter as ctk
from tkinter import ttk, messagebox

from services import ventas_service as vs
from ui.ventanas import hacer_modal


def construir(frame_contenedor):
    for widget in frame_contenedor.winfo_children():
        widget.destroy()
    pagina = _PaginaVentas(frame_contenedor)
    pagina.pack(expand=True, fill="both")


class _PaginaVentas(ctk.CTkFrame):
    def __init__(self, padre):
        super().__init__(padre, fg_color="transparent")
        self._construir_encabezado()
        self._construir_tabla()
        self.refrescar()

    def _construir_encabezado(self):
        ctk.CTkLabel(
            self, text="Ventas", font=ctk.CTkFont(size=22, weight="bold")
        ).pack(anchor="w", padx=24, pady=(20, 10))

        barra = ctk.CTkFrame(self, fg_color="transparent")
        barra.pack(fill="x", padx=24, pady=(0, 10))
        ctk.CTkButton(
            barra, text="+ Nueva venta", width=150, command=self._nueva_venta
        ).pack(side="left")
        ctk.CTkButton(
            barra, text="Ver detalle", width=140, fg_color="gray30",
            command=self._ver_detalle,
        ).pack(side="left", padx=10)

    def _construir_tabla(self):
        contenedor_tabla = ctk.CTkFrame(self, fg_color="transparent")
        contenedor_tabla.pack(expand=True, fill="both", padx=24, pady=(0, 15))

        columnas = ("id", "fecha", "cliente", "total", "metodo", "estado", "usuario")
        encabezados = ("#", "Fecha", "Cliente", "Total", "Método", "Estado", "Vendedor")

        self.tabla = ttk.Treeview(
            contenedor_tabla, columns=columnas, show="headings", selectmode="browse"
        )
        anchos = (40, 140, 140, 90, 80, 90, 140)
        for col, encabezado, ancho in zip(columnas, encabezados, anchos):
            self.tabla.heading(col, text=encabezado)
            self.tabla.column(col, width=ancho, anchor="w")

        scroll = ttk.Scrollbar(contenedor_tabla, orient="vertical", command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=scroll.set)
        self.tabla.pack(side="left", expand=True, fill="both")
        scroll.pack(side="right", fill="y")
        self.tabla.bind("<Double-1>", lambda e: self._ver_detalle())

    def refrescar(self):
        ventas = vs.listar_ventas()
        self._ventas_por_iid = {}

        for fila in self.tabla.get_children():
            self.tabla.delete(fila)

        for v in ventas:
            cliente = "—"
            if v["nombre_cliente"]:
                cliente = f"{v['nombre_cliente']} {v['apellido_cliente'] or ''}".strip()
            iid = self.tabla.insert(
                "", "end",
                values=(
                    v["id_venta"], v["fecha_hora"], cliente, f"Bs {v['total']:.2f}",
                    v["metodo_pago"], v["estado"], v["nombre_usuario"],
                ),
            )
            self._ventas_por_iid[iid] = v

    def _venta_seleccionada(self):
        seleccion = self.tabla.selection()
        return self._ventas_por_iid.get(seleccion[0]) if seleccion else None

    def _nueva_venta(self):
        ventana = ctk.CTkToplevel(self)
        ventana.title("Nueva venta")
        ventana.geometry("820x560")
        hacer_modal(ventana, self)

        from ui.venta_cart_widget import FrameVentaCarrito
        carrito = FrameVentaCarrito(ventana, al_completar=lambda: (self.refrescar(), ventana.destroy()))
        carrito.pack(expand=True, fill="both")

    def _ver_detalle(self):
        venta = self._venta_seleccionada()
        if not venta:
            messagebox.showinfo("Ver detalle", "Selecciona una venta de la tabla primero.")
            return

        lineas = vs.detalle_venta(venta["id_venta"])
        texto = f"Venta #{venta['id_venta']} — {venta['fecha_hora']}\n"
        texto += f"Método: {venta['metodo_pago']} | Estado: {venta['estado']}\n\n"
        for l in lineas:
            subtotal = l["cantidad"] * l["precio_unitario"]
            texto += (
                f"• {l['codigo']} - {l['nombre_producto']} "
                f"(vence {l['fecha_vencimiento']}): "
                f"{l['cantidad']} x Bs {l['precio_unitario']:.2f} = Bs {subtotal:.2f}\n"
            )
        texto += f"\nTOTAL: Bs {venta['total']:.2f}"

        messagebox.showinfo(f"Detalle de venta #{venta['id_venta']}", texto)
