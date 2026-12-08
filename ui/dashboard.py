"""
dashboard.py (ventana principal)
-----------------------------------
Ventana principal de la aplicación, con:
- Menú lateral (distinto según el rol del usuario logueado)
- Un área de contenido que cambia de página sin abrir ventanas nuevas

El menú se arma en Python a partir del rol guardado en la sesión, así
que un empleado JAMÁS ve botones de administración, ni siquiera
ocultos: ni se crean.
"""

import customtkinter as ctk

from utils import sesion
from config import APP_NAME
from ui import (
    placeholder, dashboard_page, productos_page, proveedores_page,
    compras_page, ventas_page, clientes_page, venta_page,
    caja_page, gastos_page, reportes_page, usuarios_page,
    auditoria_page, backup_page,
)

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("green")


# (texto del botón, id de página, etapa donde se construye ese módulo)
MENU_ADMINISTRADOR = [
    ("🏠  Dashboard", "dashboard", None),
    ("💊  Productos", "productos", None),
    ("📦  Inventario / Entradas", "inventario", None),
    ("🚚  Proveedores", "proveedores", None),
    ("🧾  Compras", "compras", None),
    ("🛒  Ventas", "ventas", None),
    ("💰  Caja", "caja", None),
    ("💸  Gastos", "gastos", None),
    ("👥  Clientes", "clientes", None),
    ("🧑‍💼  Usuarios", "usuarios", None),
    ("💾  Respaldos", "respaldos", None),
    ("📊  Reportes", "reportes", None),
    ("🕵️  Auditoría", "auditoria", None),
]

MENU_EMPLEADO = [
    ("🏠  Inicio", "dashboard", None),
    ("🧾  Nueva venta", "nueva_venta", None),
    ("📦  Productos y stock", "productos_consulta", None),
]


class VentanaPrincipal(ctk.CTkFrame):
    """
    Pantalla principal. Es un FRAME dentro de la misma ventana del login
    (no una ventana aparte), para que la ventana de la app nunca quede
    oculta y los cuadros de diálogo siempre tengan una ventana visible
    a la que pertenecer (en macOS, si no, la app se congela o se cierra).
    """
    def __init__(self, ventana_login):
        super().__init__(ventana_login, corner_radius=0, fg_color="transparent")
        self.ventana_login = ventana_login
        ventana_login.title(f"{APP_NAME} — {sesion.usuario_actual['nombre_completo']}")

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._construir_sidebar()
        self._construir_area_contenido()

        self.ir_a_pagina("dashboard")

    # ---------- Sidebar ----------

    def _construir_sidebar(self):
        usuario = sesion.usuario_actual
        menu = MENU_ADMINISTRADOR if sesion.es_administrador() else MENU_EMPLEADO

        self.sidebar = ctk.CTkFrame(self, width=220, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsw")
        self.sidebar.grid_propagate(False)

        ctk.CTkLabel(
            self.sidebar,
            text="Farmacia Lauren",
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(padx=20, pady=(24, 0), anchor="w")

        ctk.CTkLabel(
            self.sidebar,
            text=f"{usuario['nombre_completo']} · {usuario['nombre_rol']}",
            font=ctk.CTkFont(size=11),
            text_color="gray",
            wraplength=180,
            justify="left",
        ).pack(padx=20, pady=(2, 20), anchor="w")

        self.botones_menu = {}
        for texto, id_pagina, etapa in menu:
            boton = ctk.CTkButton(
                self.sidebar,
                text=texto,
                anchor="w",
                fg_color="transparent",
                text_color=("black", "white"),
                hover_color=("gray85", "gray25"),
                command=lambda p=id_pagina, e=etapa, t=texto: self.ir_a_pagina(p, e, t),
            )
            boton.pack(fill="x", padx=12, pady=2)
            self.botones_menu[id_pagina] = boton

        ctk.CTkButton(
            self.sidebar,
            text="🚪  Cerrar sesión",
            fg_color="#c62828",
            hover_color="#8e1e1e",
            command=self._cerrar_sesion,
        ).pack(side="bottom", fill="x", padx=12, pady=20)

    # ---------- Área de contenido ----------

    def _construir_area_contenido(self):
        self.frame_contenido = ctk.CTkFrame(self, corner_radius=0, fg_color=("gray97", "gray14"))
        self.frame_contenido.grid(row=0, column=1, sticky="nsew")

    def ir_a_pagina(self, id_pagina, etapa_prevista=None, texto_menu=None):
        # resalta el botón activo en el menú
        for pid, boton in self.botones_menu.items():
            boton.configure(fg_color="#2e7d32" if pid == id_pagina else "transparent")

        if id_pagina == "dashboard":
            dashboard_page.construir(self.frame_contenido, ir_a_pagina=self.ir_a_pagina)
        elif id_pagina in ("productos", "inventario"):
            productos_page.construir(self.frame_contenido, solo_lectura=False)
        elif id_pagina == "productos_consulta":
            productos_page.construir(self.frame_contenido, solo_lectura=True)
        elif id_pagina == "proveedores":
            proveedores_page.construir(self.frame_contenido)
        elif id_pagina == "compras":
            compras_page.construir(self.frame_contenido)
        elif id_pagina == "ventas":
            ventas_page.construir(self.frame_contenido)
        elif id_pagina == "nueva_venta":
            venta_page.construir(self.frame_contenido)
        elif id_pagina == "clientes":
            clientes_page.construir(self.frame_contenido)
        elif id_pagina == "caja":
            caja_page.construir(self.frame_contenido)
        elif id_pagina == "gastos":
            gastos_page.construir(self.frame_contenido)
        elif id_pagina == "reportes":
            reportes_page.construir(self.frame_contenido)
        elif id_pagina == "usuarios":
            usuarios_page.construir(self.frame_contenido)
        elif id_pagina == "auditoria":
            auditoria_page.construir(self.frame_contenido)
        elif id_pagina == "respaldos":
            backup_page.construir(self.frame_contenido)
        else:
            nombre_modulo = (texto_menu or id_pagina).split("  ", 1)[-1]
            placeholder.construir(self.frame_contenido, nombre_modulo, etapa_prevista or "")

    # ---------- Cerrar sesión ----------

    def _cerrar_sesion(self):
        sesion.cerrar_sesion()
        self.ventana_login.mostrar_login()  # destruye esta pantalla y muestra el login


def abrir_dashboard(usuario, ventana_login):
    """Muestra el sistema dentro de la ventana del login (sin crear otra ventana)."""
    pantalla = VentanaPrincipal(ventana_login)
    pantalla.pack(expand=True, fill="both")
    return pantalla
