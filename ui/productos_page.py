"""
productos_page.py
--------------------
Página de "Productos". Muestra una tabla con todos los productos,
su stock (calculado desde los lotes) y su vencimiento más próximo.

Se usa TANTO para el módulo "Productos" del administrador (con
botones para crear/editar/desactivar) COMO para "Productos y stock"
del empleado (sin esos botones, solo lectura) — se controla con el
parámetro `solo_lectura`.
"""

import customtkinter as ctk
from tkinter import ttk, messagebox

from services import productos_service as ps
from utils import sesion


def construir(frame_contenedor, solo_lectura: bool = False):
    for widget in frame_contenedor.winfo_children():
        widget.destroy()

    pagina = _PaginaProductos(frame_contenedor, solo_lectura)
    pagina.pack(expand=True, fill="both")


class _PaginaProductos(ctk.CTkFrame):
    def __init__(self, padre, solo_lectura):
        super().__init__(padre, fg_color="transparent")
        self.solo_lectura = solo_lectura or not sesion.es_administrador()

        self._construir_encabezado()
        self._construir_tabla()
        self.refrescar()

    # ---------- Encabezado: título, buscador, filtro, botones ----------

    def _construir_encabezado(self):
        titulo = "Productos y stock" if self.solo_lectura else "Productos"
        ctk.CTkLabel(
            self, text=titulo, font=ctk.CTkFont(size=22, weight="bold")
        ).pack(anchor="w", padx=24, pady=(20, 10))

        barra = ctk.CTkFrame(self, fg_color="transparent")
        barra.pack(fill="x", padx=24, pady=(0, 10))

        self.entrada_busqueda = ctk.CTkEntry(
            barra, placeholder_text="Buscar por nombre o código...", width=260
        )
        self.entrada_busqueda.pack(side="left")
        self.entrada_busqueda.bind("<KeyRelease>", lambda e: self.refrescar())

        categorias = ps.listar_categorias()
        self._map_categorias = {c["nombre"]: c["id_categoria"] for c in categorias}
        opciones_categoria = ["Todas las categorías"] + list(self._map_categorias.keys())
        self.combo_categoria = ctk.CTkComboBox(
            barra, values=opciones_categoria, width=200,
            command=lambda _: self.refrescar(),
        )
        self.combo_categoria.set(opciones_categoria[0])
        self.combo_categoria.pack(side="left", padx=10)

        if not self.solo_lectura:
            ctk.CTkButton(
                barra, text="+ Nueva categoría", width=140,
                fg_color="gray30", command=self._nueva_categoria,
            ).pack(side="left", padx=(0, 10))
            ctk.CTkButton(
                barra, text="+ Nuevo producto", width=140,
                command=self._nuevo_producto,
            ).pack(side="left", padx=(0, 10))
            ctk.CTkButton(
                barra, text="📦 Registrar entrada", width=160,
                fg_color="#1565c0", hover_color="#0d47a1",
                command=self._registrar_entrada,
            ).pack(side="left")

    # ---------- Tabla ----------

    def _construir_tabla(self):
        contenedor_tabla = ctk.CTkFrame(self, fg_color="transparent")
        contenedor_tabla.pack(expand=True, fill="both", padx=24, pady=(0, 10))

        columnas = ("codigo", "nombre", "categoria", "precio_venta", "stock", "vencimiento")
        encabezados = ("Código", "Nombre", "Categoría", "Precio venta", "Stock", "Próx. vencimiento")

        estilo = ttk.Style()
        estilo.theme_use("default")
        estilo.configure("Treeview", rowheight=28, font=("Helvetica", 11))
        estilo.configure("Treeview.Heading", font=("Helvetica", 11, "bold"))

        self.tabla = ttk.Treeview(
            contenedor_tabla, columns=columnas, show="headings", selectmode="browse"
        )
        for col, encabezado in zip(columnas, encabezados):
            self.tabla.heading(col, text=encabezado)
            self.tabla.column(col, width=120, anchor="w")
        self.tabla.column("nombre", width=200)

        scroll = ttk.Scrollbar(contenedor_tabla, orient="vertical", command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=scroll.set)
        self.tabla.pack(side="left", expand=True, fill="both")
        scroll.pack(side="right", fill="y")

        if not self.solo_lectura:
            self.tabla.bind("<Double-1>", lambda e: self._editar_producto())

        barra_acciones = ctk.CTkFrame(self, fg_color="transparent")
        barra_acciones.pack(fill="x", padx=24, pady=(0, 15))

        if not self.solo_lectura:
            ctk.CTkButton(
                barra_acciones, text="Editar seleccionado", width=160,
                command=self._editar_producto,
            ).pack(side="left")
            ctk.CTkButton(
                barra_acciones, text="Desactivar seleccionado", width=170,
                fg_color="#c62828", hover_color="#8e1e1e",
                command=self._desactivar_producto,
            ).pack(side="left", padx=10)
        else:
            ctk.CTkLabel(
                barra_acciones,
                text="Solo consulta: para crear o modificar productos, pide a un administrador.",
                text_color="gray", font=ctk.CTkFont(size=11),
            ).pack(side="left")

    # ---------- Datos ----------

    def refrescar(self):
        busqueda = self.entrada_busqueda.get().strip()
        nombre_cat = self.combo_categoria.get()
        id_categoria = self._map_categorias.get(nombre_cat)

        productos = ps.listar_productos(busqueda=busqueda, id_categoria=id_categoria)
        self._productos_por_iid = {}

        for fila in self.tabla.get_children():
            self.tabla.delete(fila)

        for p in productos:
            venc = p["proximo_vencimiento"] or "—"
            iid = self.tabla.insert(
                "", "end",
                values=(
                    p["codigo"], p["nombre"], p["nombre_categoria"] or "—",
                    f"Bs {p['precio_venta']:.2f}", p["stock_actual"], venc,
                ),
            )
            self._productos_por_iid[iid] = p

    def _producto_seleccionado(self):
        seleccion = self.tabla.selection()
        if not seleccion:
            return None
        return self._productos_por_iid.get(seleccion[0])

    # ---------- Acciones ----------

    def _nueva_categoria(self):
        dialogo = ctk.CTkInputDialog(text="Nombre de la nueva categoría:", title="Nueva categoría")
        nombre = dialogo.get_input()
        if not nombre:
            return
        from services.productos_service import crear_categoria, ValidacionError
        try:
            crear_categoria(nombre)
        except ValidacionError as error:
            messagebox.showerror("Error", str(error))
            return
        # refresca opciones del combo y de la tabla
        self._construir_encabezado_categoria_actualizada()
        self.refrescar()

    def _construir_encabezado_categoria_actualizada(self):
        categorias = ps.listar_categorias()
        self._map_categorias = {c["nombre"]: c["id_categoria"] for c in categorias}
        opciones = ["Todas las categorías"] + list(self._map_categorias.keys())
        self.combo_categoria.configure(values=opciones)

    def _nuevo_producto(self):
        from ui.producto_form import FormularioProducto
        FormularioProducto(self, al_guardar=self.refrescar)

    def _editar_producto(self):
        producto = self._producto_seleccionado()
        if not producto:
            messagebox.showinfo("Editar producto", "Selecciona un producto de la tabla primero.")
            return
        from ui.producto_form import FormularioProducto
        FormularioProducto(self, al_guardar=self.refrescar, producto_existente=producto)

    def _desactivar_producto(self):
        producto = self._producto_seleccionado()
        if not producto:
            messagebox.showinfo("Desactivar producto", "Selecciona un producto de la tabla primero.")
            return
        confirmar = messagebox.askyesno(
            "Confirmar",
            f"¿Desactivar '{producto['nombre']}'? Ya no aparecerá disponible para la venta.",
        )
        if confirmar:
            ps.desactivar_producto(producto["id_producto"])
            self.refrescar()

    def _registrar_entrada(self):
        from ui.entrada_stock_form import FormularioEntradaStock
        FormularioEntradaStock(self, al_guardar=self.refrescar)
