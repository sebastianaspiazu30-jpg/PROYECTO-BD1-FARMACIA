"""
venta_cart_widget.py
-----------------------
El carrito de venta como un componente reutilizable (CTkFrame). Se
usa tal cual en dos lugares:
  - ui/venta_page.py: pantalla completa para el empleado ("Nueva venta")
  - ui/ventas_page.py: dentro de una ventana modal, cuando el admin
    da clic en "+ Nueva venta"

Así no hay dos copias del mismo código de carrito por mantener.
"""

import customtkinter as ctk
from tkinter import ttk, messagebox

from services import productos_service as ps
from services import clientes_service as cli
from services import ventas_service as vs
from utils.validaciones import ValidacionError
from config import METODOS_PAGO


class FrameVentaCarrito(ctk.CTkFrame):
    def __init__(self, padre, al_completar=None):
        super().__init__(padre, fg_color="transparent")
        self.al_completar = al_completar
        self.carrito = []  # [{id_producto, codigo, nombre, precio_venta, cantidad, stock_disponible}]

        self._construir_interfaz()
        self._buscar_productos()

    # ---------- Interfaz ----------

    def _construir_interfaz(self):
        ctk.CTkLabel(
            self, text="Nueva venta", font=ctk.CTkFont(size=22, weight="bold")
        ).pack(anchor="w", padx=24, pady=(20, 10))

        cuerpo = ctk.CTkFrame(self, fg_color="transparent")
        cuerpo.pack(expand=True, fill="both", padx=24)
        cuerpo.grid_columnconfigure(0, weight=1)
        cuerpo.grid_columnconfigure(1, weight=1)
        cuerpo.grid_rowconfigure(0, weight=1)

        # --- Columna izquierda: buscador de productos ---
        col_izq = ctk.CTkFrame(cuerpo, fg_color=("gray95", "gray15"), corner_radius=10)
        col_izq.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        ctk.CTkLabel(col_izq, text="Productos disponibles", font=ctk.CTkFont(weight="bold")).pack(
            anchor="w", padx=12, pady=(12, 4)
        )
        self.entrada_busqueda = ctk.CTkEntry(
            col_izq, placeholder_text="Buscar por nombre o código..."
        )
        self.entrada_busqueda.pack(fill="x", padx=12, pady=(0, 8))
        self.entrada_busqueda.bind("<KeyRelease>", lambda e: self._buscar_productos())

        self.tabla_productos = ttk.Treeview(
            col_izq, columns=("codigo", "nombre", "precio", "stock"),
            show="headings", selectmode="browse", height=10,
        )
        for col, texto, ancho in [
            ("codigo", "Código", 70), ("nombre", "Nombre", 160),
            ("precio", "Precio", 70), ("stock", "Stock", 60),
        ]:
            self.tabla_productos.heading(col, text=texto)
            self.tabla_productos.column(col, width=ancho)
        self.tabla_productos.pack(fill="both", expand=True, padx=12, pady=(0, 8))
        self.tabla_productos.bind("<Double-1>", lambda e: self._agregar_al_carrito())

        ctk.CTkButton(
            col_izq, text="Agregar al carrito ➜", command=self._agregar_al_carrito
        ).pack(fill="x", padx=12, pady=(0, 12))

        # --- Columna derecha: carrito ---
        col_der = ctk.CTkFrame(cuerpo, fg_color=("gray95", "gray15"), corner_radius=10)
        col_der.grid(row=0, column=1, sticky="nsew", padx=(10, 0))

        ctk.CTkLabel(col_der, text="Carrito", font=ctk.CTkFont(weight="bold")).pack(
            anchor="w", padx=12, pady=(12, 4)
        )

        self.tabla_carrito = ttk.Treeview(
            col_der, columns=("nombre", "cantidad", "subtotal"),
            show="headings", selectmode="browse", height=8,
        )
        for col, texto, ancho in [
            ("nombre", "Producto", 160), ("cantidad", "Cant.", 60), ("subtotal", "Subtotal", 80),
        ]:
            self.tabla_carrito.heading(col, text=texto)
            self.tabla_carrito.column(col, width=ancho)
        self.tabla_carrito.pack(fill="both", expand=True, padx=12, pady=(0, 6))

        ctk.CTkButton(
            col_der, text="Quitar línea seleccionada", fg_color="#c62828",
            hover_color="#8e1e1e", command=self._quitar_del_carrito,
        ).pack(fill="x", padx=12, pady=(0, 8))

        self.etiqueta_total = ctk.CTkLabel(
            col_der, text="Total: Bs 0.00", font=ctk.CTkFont(size=16, weight="bold")
        )
        self.etiqueta_total.pack(anchor="w", padx=12, pady=(0, 8))

        # Método de pago
        ctk.CTkLabel(col_der, text="Método de pago").pack(anchor="w", padx=12)
        self.combo_metodo = ctk.CTkComboBox(
            col_der, values=METODOS_PAGO + ["fiado"], width=200,
            command=lambda _: self._actualizar_visibilidad_cliente(),
        )
        self.combo_metodo.set("efectivo")
        self.combo_metodo.pack(anchor="w", padx=12, pady=(0, 8))

        # Cliente (solo visible si es fiado)
        self.frame_cliente = ctk.CTkFrame(col_der, fg_color="transparent")
        ctk.CTkLabel(self.frame_cliente, text="Cliente (obligatorio para fiado)").pack(anchor="w")
        self._refrescar_combo_clientes()
        self.combo_cliente.pack(fill="x", pady=(0, 4))
        ctk.CTkButton(
            self.frame_cliente, text="+ Nuevo cliente", fg_color="gray30",
            command=self._nuevo_cliente,
        ).pack(anchor="w")
        # no se hace .pack() del frame_cliente todavía: se muestra solo si eligen "fiado"

        self.etiqueta_error = ctk.CTkLabel(
            col_der, text="", text_color="#d64545", wraplength=260
        )
        self.etiqueta_error.pack(anchor="w", padx=12, pady=(6, 0))

        ctk.CTkButton(
            col_der, text="✅ Confirmar venta", height=44,
            font=ctk.CTkFont(size=14, weight="bold"), command=self._confirmar_venta,
        ).pack(fill="x", padx=12, pady=(10, 12))

    # ---------- Productos ----------

    def _buscar_productos(self):
        busqueda = self.entrada_busqueda.get().strip()
        productos = ps.listar_productos(busqueda=busqueda)
        self._productos_por_iid = {}

        for fila in self.tabla_productos.get_children():
            self.tabla_productos.delete(fila)

        for p in productos:
            if p["stock_actual"] <= 0:
                continue  # no mostramos productos sin stock disponible
            iid = self.tabla_productos.insert(
                "", "end",
                values=(p["codigo"], p["nombre"], f"Bs {p['precio_venta']:.2f}", p["stock_actual"]),
            )
            self._productos_por_iid[iid] = p

    def _agregar_al_carrito(self):
        seleccion = self.tabla_productos.selection()
        if not seleccion:
            self.etiqueta_error.configure(text="Selecciona un producto de la lista primero.")
            return
        producto = self._productos_por_iid[seleccion[0]]

        # si ya está en el carrito, solo aumentamos la cantidad
        for linea in self.carrito:
            if linea["id_producto"] == producto["id_producto"]:
                if linea["cantidad"] + 1 > producto["stock_actual"]:
                    self.etiqueta_error.configure(
                        text=f"No hay más stock de '{producto['nombre']}' "
                             f"(disponible: {producto['stock_actual']})."
                    )
                    return
                linea["cantidad"] += 1
                self._refrescar_carrito()
                return

        self.carrito.append({
            "id_producto": producto["id_producto"],
            "codigo": producto["codigo"],
            "nombre": producto["nombre"],
            "precio_venta": producto["precio_venta"],
            "cantidad": 1,
            "stock_disponible": producto["stock_actual"],
        })
        self.etiqueta_error.configure(text="")
        self._refrescar_carrito()

    def _quitar_del_carrito(self):
        seleccion = self.tabla_carrito.selection()
        if not seleccion:
            return
        indice = self.tabla_carrito.index(seleccion[0])
        del self.carrito[indice]
        self._refrescar_carrito()

    def _refrescar_carrito(self):
        for fila in self.tabla_carrito.get_children():
            self.tabla_carrito.delete(fila)

        total = 0.0
        for linea in self.carrito:
            subtotal = linea["cantidad"] * linea["precio_venta"]
            total += subtotal
            self.tabla_carrito.insert(
                "", "end",
                values=(linea["nombre"], linea["cantidad"], f"Bs {subtotal:.2f}"),
            )
        self.etiqueta_total.configure(text=f"Total: Bs {total:.2f}")

    # ---------- Cliente / fiado ----------

    def _refrescar_combo_clientes(self):
        clientes = cli.listar_clientes()
        self._mapa_clientes = {
            f"{c['nombre']} {c['apellido'] or ''}".strip(): c["id_cliente"] for c in clientes
        }
        opciones = list(self._mapa_clientes.keys()) or ["(No hay clientes registrados)"]
        if hasattr(self, "combo_cliente"):
            self.combo_cliente.configure(values=opciones)
            self.combo_cliente.set(opciones[0])
        else:
            self.combo_cliente = ctk.CTkComboBox(self.frame_cliente, values=opciones, width=200)
            self.combo_cliente.set(opciones[0])

    def _actualizar_visibilidad_cliente(self):
        if self.combo_metodo.get() == "fiado":
            self.frame_cliente.pack(fill="x", padx=12, pady=(0, 8), before=self.etiqueta_error)
        else:
            self.frame_cliente.pack_forget()

    def _nuevo_cliente(self):
        from ui.cliente_form import FormularioCliente
        FormularioCliente(self, al_guardar=self._refrescar_combo_clientes)

    # ---------- Confirmar ----------

    def _confirmar_venta(self):
        metodo = self.combo_metodo.get()
        id_cliente = None
        if metodo == "fiado":
            nombre_cliente = self.combo_cliente.get()
            id_cliente = self._mapa_clientes.get(nombre_cliente)
            if id_cliente is None:
                self.etiqueta_error.configure(text="Selecciona un cliente válido para el fiado.")
                return

        carrito_para_enviar = [
            {"id_producto": l["id_producto"], "cantidad": l["cantidad"]} for l in self.carrito
        ]

        try:
            id_venta = vs.registrar_venta(carrito_para_enviar, metodo, id_cliente=id_cliente)
        except ValidacionError as error:
            self.etiqueta_error.configure(text=str(error))
            return

        messagebox.showinfo("Venta registrada", f"Venta #{id_venta} registrada correctamente.")
        self.carrito = []
        self._refrescar_carrito()
        self._buscar_productos()
        self.etiqueta_error.configure(text="")

        if self.al_completar:
            self.al_completar()
