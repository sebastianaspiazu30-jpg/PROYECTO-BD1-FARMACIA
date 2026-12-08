"""
login.py
--------
Ventana de inicio de sesión. Es la primera pantalla que ve cualquier
usuario al abrir la aplicación.

IMPORTANTE (corrección de cierres en macOS):
La aplicación usa UNA SOLA ventana raíz (esta) durante toda la sesión.
Antes, al iniciar sesión esta ventana se ocultaba (withdraw) y el
sistema se abría en una ventana secundaria. Todos los cuadros de
diálogo sin "parent" (messagebox, CTkInputDialog...) quedaban colgados
de esa ventana OCULTA, y en macOS eso congela o cierra la aplicación.
Ahora el login y el sistema se intercambian DENTRO de la misma ventana,
que siempre está visible.
"""

import datetime
import os
import traceback

import customtkinter as ctk
from tkinter import messagebox

from services.auth_service import autenticar, LoginError
from utils import sesion
from config import APP_NAME, DATA_DIR

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("green")  # verde: asociado a farmacia/salud

ARCHIVO_ERRORES = os.path.join(DATA_DIR, "errores.log")

TAMANIO_LOGIN = "420x480"
TAMANIO_SISTEMA = "1000x640"


class VentanaLogin(ctk.CTk):
    def __init__(self, on_login_exitoso):
        """
        `on_login_exitoso` es una función que se llama automáticamente
        cuando el login funciona. Recibe el usuario logueado y esta
        ventana. Así, login.py no necesita saber qué pantalla viene
        después (dashboard, etc.) — eso se decide en main.py.
        """
        super().__init__()
        self.on_login_exitoso = on_login_exitoso
        self.pantalla_sistema = None  # el dashboard, cuando hay sesión

        self.title(APP_NAME)
        self.geometry(TAMANIO_LOGIN)
        self.minsize(380, 440)
        self.resizable(False, False)

        self._construir_interfaz()

    # ---------- Errores inesperados ----------

    def report_callback_exception(self, exc, val, tb):
        """
        Tkinter llama a esto cuando un botón/evento lanza una excepción no
        controlada. Antes solo se imprimía en la terminal (y en el .exe
        con --windowed no se veía nada). Ahora se muestra al usuario y se
        guarda en data/errores.log, sin cerrar la aplicación.
        """
        detalle = "".join(traceback.format_exception(exc, val, tb))
        try:
            with open(ARCHIVO_ERRORES, "a", encoding="utf-8") as f:
                f.write(f"\n===== {datetime.datetime.now():%Y-%m-%d %H:%M:%S} =====\n{detalle}")
        except OSError:
            pass
        print(detalle)
        messagebox.showerror(
            "Error inesperado",
            f"{val}\n\nLa operación no se completó. El detalle se guardó en:\n{ARCHIVO_ERRORES}",
            parent=self,
        )

    # ---------- Pantalla de login ----------

    def _construir_interfaz(self):
        self.frame_login = ctk.CTkFrame(self, corner_radius=16)
        self.frame_login.pack(expand=True, fill="both", padx=30, pady=30)
        contenedor = self.frame_login

        ctk.CTkLabel(
            contenedor,
            text="Farmacia Lauren",
            font=ctk.CTkFont(size=24, weight="bold"),
        ).pack(pady=(30, 0))

        ctk.CTkLabel(
            contenedor,
            text="Sistema de Gestión",
            font=ctk.CTkFont(size=13),
            text_color="gray",
        ).pack(pady=(0, 30))

        ctk.CTkLabel(contenedor, text="Usuario").pack(anchor="w", padx=40)
        self.entrada_usuario = ctk.CTkEntry(
            contenedor, placeholder_text="ej. admin", width=280
        )
        self.entrada_usuario.pack(pady=(0, 15), padx=40)

        ctk.CTkLabel(contenedor, text="Contraseña").pack(anchor="w", padx=40)
        self.entrada_password = ctk.CTkEntry(
            contenedor, placeholder_text="••••••••", show="•", width=280
        )
        self.entrada_password.pack(pady=(0, 10), padx=40)

        self.etiqueta_error = ctk.CTkLabel(
            contenedor, text="", text_color="#d64545", font=ctk.CTkFont(size=12),
            wraplength=280,
        )
        self.etiqueta_error.pack(pady=(0, 5))

        ctk.CTkButton(
            contenedor,
            text="Iniciar sesión",
            width=280,
            height=40,
            command=self._intentar_login,
        ).pack(pady=(15, 10))

        # Enter inicia sesión, pero SOLO desde los campos del login
        # (si se enlazara a toda la ventana, Enter en cualquier pantalla
        # del sistema volvería a intentar un login).
        for entrada in (self.entrada_usuario, self.entrada_password):
            entrada.bind("<Return>", lambda evento: self._intentar_login())

        # Foco inicial en el campo de usuario
        self.entrada_usuario.focus()

    def _intentar_login(self):
        if self.pantalla_sistema is not None:
            return  # ya hay una sesión abierta
        nombre_usuario = self.entrada_usuario.get().strip()
        password = self.entrada_password.get()

        try:
            usuario = autenticar(nombre_usuario, password)
        except LoginError as error:
            self.etiqueta_error.configure(text=str(error))
            self.entrada_password.delete(0, "end")
            return

        # la contraseña no se queda escrita en el campo
        self.entrada_password.delete(0, "end")
        self.etiqueta_error.configure(text="")

        sesion.iniciar_sesion(usuario)
        self.frame_login.pack_forget()
        self.resizable(True, True)
        self.minsize(860, 560)
        self.geometry(TAMANIO_SISTEMA)
        try:
            self.pantalla_sistema = self.on_login_exitoso(usuario, self)
        except Exception:
            # Si falla la apertura del dashboard, volver al login en vez
            # de dejar la ventana vacía.
            sesion.cerrar_sesion()
            self.mostrar_login()
            raise

    def mostrar_login(self):
        """Vuelve a la pantalla de login (al cerrar sesión)."""
        if self.pantalla_sistema is not None:
            self.pantalla_sistema.destroy()
            self.pantalla_sistema = None
        self.title(APP_NAME)
        self.minsize(380, 440)
        self.geometry(TAMANIO_LOGIN)
        self.resizable(False, False)
        self.entrada_password.delete(0, "end")
        self.etiqueta_error.configure(text="")
        self.frame_login.pack(expand=True, fill="both", padx=30, pady=30)
        self.lift()
        self.entrada_password.focus_set()


def abrir_login(on_login_exitoso):
    """Punto de entrada simple para abrir la ventana de login."""
    ventana = VentanaLogin(on_login_exitoso)
    ventana.mainloop()
