"""
dashboard_page.py
-------------------
Contenido de la página "Dashboard" dentro de la ventana principal.
Se ve distinto según el rol: el administrador ve números del
negocio completo; el empleado ve un panel simple para trabajar.
"""

import customtkinter as ctk
from services import dashboard_service
from utils import sesion


def _tarjeta(padre, titulo, valor, color="#2e7d32"):
    tarjeta = ctk.CTkFrame(padre, corner_radius=12, fg_color=("gray92", "gray17"))
    ctk.CTkLabel(
        tarjeta, text=titulo, font=ctk.CTkFont(size=12), text_color="gray"
    ).pack(anchor="w", padx=16, pady=(14, 0))
    ctk.CTkLabel(
        tarjeta, text=valor, font=ctk.CTkFont(size=22, weight="bold"), text_color=color
    ).pack(anchor="w", padx=16, pady=(0, 14))
    return tarjeta


def construir(frame_contenedor, ir_a_pagina=None):
    for widget in frame_contenedor.winfo_children():
        widget.destroy()

    if sesion.es_administrador():
        _construir_admin(frame_contenedor)
    else:
        _construir_empleado(frame_contenedor, ir_a_pagina)


def _construir_admin(frame_contenedor):
    datos = dashboard_service.resumen_admin()

    ctk.CTkLabel(
        frame_contenedor,
        text="Dashboard",
        font=ctk.CTkFont(size=22, weight="bold"),
    ).pack(anchor="w", padx=24, pady=(20, 4))
    ctk.CTkLabel(
        frame_contenedor, text="Resumen de hoy", text_color="gray"
    ).pack(anchor="w", padx=24, pady=(0, 16))

    fila1 = ctk.CTkFrame(frame_contenedor, fg_color="transparent")
    fila1.pack(fill="x", padx=24, pady=6)
    for i in range(3):
        fila1.grid_columnconfigure(i, weight=1)

    _tarjeta(fila1, "Ventas de hoy", f"Bs {datos['ventas_hoy']:.2f}").grid(
        row=0, column=0, sticky="ew", padx=(0, 8)
    )
    _tarjeta(fila1, "Gastos de hoy", f"Bs {datos['gastos_hoy']:.2f}", "#c62828").grid(
        row=0, column=1, sticky="ew", padx=8
    )
    color_ganancia = "#2e7d32" if datos["ganancia_estimada_hoy"] >= 0 else "#c62828"
    _tarjeta(
        fila1, "Ganancia estimada", f"Bs {datos['ganancia_estimada_hoy']:.2f}", color_ganancia
    ).grid(row=0, column=2, sticky="ew", padx=(8, 0))

    fila2 = ctk.CTkFrame(frame_contenedor, fg_color="transparent")
    fila2.pack(fill="x", padx=24, pady=6)
    for i in range(3):
        fila2.grid_columnconfigure(i, weight=1)

    _tarjeta(fila2, "Productos activos", str(datos["total_productos"]), "#1565c0").grid(
        row=0, column=0, sticky="ew", padx=(0, 8)
    )
    color_stock = "#c62828" if datos["stock_bajo"] > 0 else "#2e7d32"
    _tarjeta(fila2, "Stock bajo", str(datos["stock_bajo"]), color_stock).grid(
        row=0, column=1, sticky="ew", padx=8
    )
    color_venc = "#c62828" if datos["proximos_a_vencer"] > 0 else "#2e7d32"
    _tarjeta(
        fila2, "Próximos a vencer", str(datos["proximos_a_vencer"]), color_venc
    ).grid(row=0, column=2, sticky="ew", padx=(8, 0))

    fila3 = ctk.CTkFrame(frame_contenedor, fg_color="transparent")
    fila3.pack(fill="x", padx=24, pady=6)
    for i in range(3):
        fila3.grid_columnconfigure(i, weight=1)

    _tarjeta(fila3, "Ventas en efectivo", f"Bs {datos['ventas_efectivo']:.2f}").grid(
        row=0, column=0, sticky="ew", padx=(0, 8)
    )
    _tarjeta(fila3, "Ventas QR", f"Bs {datos['ventas_qr']:.2f}").grid(
        row=0, column=1, sticky="ew", padx=8
    )
    _tarjeta(fila3, "Ventas con tarjeta", f"Bs {datos['ventas_tarjeta']:.2f}").grid(
        row=0, column=2, sticky="ew", padx=(8, 0)
    )

    if datos["total_productos"] == 0:
        ctk.CTkLabel(
            frame_contenedor,
            text="Todavía no hay productos cargados — eso se agrega en la Etapa 4.",
            text_color="gray",
            font=ctk.CTkFont(size=12),
        ).pack(anchor="w", padx=24, pady=(20, 0))


def _construir_empleado(frame_contenedor, ir_a_pagina):
    usuario = sesion.usuario_actual

    ctk.CTkLabel(
        frame_contenedor,
        text=f"Hola, {usuario['nombre_completo']}",
        font=ctk.CTkFont(size=22, weight="bold"),
    ).pack(anchor="w", padx=24, pady=(20, 4))
    ctk.CTkLabel(
        frame_contenedor, text="¿Qué quieres hacer?", text_color="gray"
    ).pack(anchor="w", padx=24, pady=(0, 20))

    botones = ctk.CTkFrame(frame_contenedor, fg_color="transparent")
    botones.pack(fill="x", padx=24)

    ctk.CTkButton(
        botones,
        text="🧾  Nueva venta",
        height=48,
        font=ctk.CTkFont(size=14),
        command=lambda: ir_a_pagina("nueva_venta") if ir_a_pagina else None,
    ).pack(fill="x", pady=6)

    ctk.CTkButton(
        botones,
        text="📦  Ver productos y stock",
        height=48,
        font=ctk.CTkFont(size=14),
        fg_color="gray30",
        command=lambda: ir_a_pagina("productos_consulta") if ir_a_pagina else None,
    ).pack(fill="x", pady=6)

    ctk.CTkLabel(
        frame_contenedor, text="Mis últimas ventas", font=ctk.CTkFont(weight="bold")
    ).pack(anchor="w", padx=24, pady=(24, 8))

    ventas = dashboard_service.mis_ventas_recientes(usuario["id_usuario"])
    if not ventas:
        ctk.CTkLabel(
            frame_contenedor, text="Todavía no registraste ninguna venta.", text_color="gray"
        ).pack(anchor="w", padx=24)
    else:
        for venta in ventas:
            ctk.CTkLabel(
                frame_contenedor,
                text=f"#{venta['id_venta']} · {venta['fecha_hora']} · Bs {venta['total']:.2f} · {venta['metodo_pago']}",
            ).pack(anchor="w", padx=24)
