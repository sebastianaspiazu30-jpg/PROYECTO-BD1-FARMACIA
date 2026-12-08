"""
usuario_form.py
------------------
Formulario para crear un nuevo usuario (administrador o empleado).
"""

import customtkinter as ctk

from services import usuarios_service as us
from utils.validaciones import ValidacionError
from utils.permisos import PermisoDenegadoError
from config import ROL_ADMINISTRADOR, ROL_EMPLEADO
from ui.ventanas import hacer_modal


class FormularioUsuario(ctk.CTkToplevel):
    def __init__(self, padre, al_guardar):
        super().__init__(padre)
        self.al_guardar = al_guardar
        self._guardando = False

        self.title("Nuevo usuario")
        self.geometry("400x560")
        self.minsize(360, 460)
        hacer_modal(self, padre)  # modal seguro (ver ui/ventanas.py)

        contenedor = ctk.CTkScrollableFrame(self, fg_color="transparent")
        contenedor.pack(expand=True, fill="both", padx=10, pady=10)

        ctk.CTkLabel(contenedor, text="Nombre de usuario * (sin espacios)").pack(anchor="w", padx=30, pady=(10, 0))
        self.entrada_usuario = ctk.CTkEntry(contenedor, width=300)
        self.entrada_usuario.pack(padx=30)

        ctk.CTkLabel(contenedor, text="Nombre completo *").pack(anchor="w", padx=30, pady=(10, 0))
        self.entrada_nombre = ctk.CTkEntry(contenedor, width=300)
        self.entrada_nombre.pack(padx=30)

        ctk.CTkLabel(contenedor, text=f"Contraseña * (mínimo {us.LARGO_MINIMO_PASSWORD} caracteres)").pack(anchor="w", padx=30, pady=(10, 0))
        self.entrada_password = ctk.CTkEntry(contenedor, width=300, show="•")
        self.entrada_password.pack(padx=30)

        ctk.CTkLabel(contenedor, text="Repetir contraseña *").pack(anchor="w", padx=30, pady=(10, 0))
        self.entrada_password2 = ctk.CTkEntry(contenedor, width=300, show="•")
        self.entrada_password2.pack(padx=30)

        ctk.CTkLabel(contenedor, text="Rol").pack(anchor="w", padx=30, pady=(10, 0))
        # OptionMenu en vez de ComboBox: el ComboBox deja escribir cualquier texto
        self.combo_rol = ctk.CTkOptionMenu(contenedor, values=[ROL_EMPLEADO, ROL_ADMINISTRADOR], width=300)
        self.combo_rol.set(ROL_EMPLEADO)
        self.combo_rol.pack(padx=30)

        self.etiqueta_error = ctk.CTkLabel(contenedor, text="", text_color="#d64545", wraplength=300)
        self.etiqueta_error.pack(pady=(15, 0))

        self.boton_guardar = ctk.CTkButton(
            contenedor, text="Crear usuario", width=300, command=self._guardar
        )
        self.boton_guardar.pack(pady=(20, 10))

        self.bind("<Return>", lambda evento: self._guardar())
        self.bind("<Escape>", lambda evento: self.destroy())
        self.after(100, self.entrada_usuario.focus_set)

    def _guardar(self):
        if self._guardando:
            return  # evita crear el usuario dos veces con doble clic / Enter
        if self.entrada_password.get() != self.entrada_password2.get():
            self.etiqueta_error.configure(text="Las contraseñas no coinciden.")
            return
        self._guardando = True
        self.boton_guardar.configure(state="disabled")
        try:
            us.crear_usuario(
                self.entrada_usuario.get(), self.entrada_password.get(),
                self.entrada_nombre.get(), self.combo_rol.get(),
            )
        except (ValidacionError, PermisoDenegadoError) as error:
            self.etiqueta_error.configure(text=str(error))
            self._guardando = False
            self.boton_guardar.configure(state="normal")
            return
        except Exception:
            self._guardando = False
            self.boton_guardar.configure(state="normal")
            raise  # lo muestra el manejador de errores de la ventana principal
        # primero se libera el "grab" y se cierra el formulario,
        # después se refresca la lista de la página
        self.grab_release()
        self.destroy()
        self.al_guardar()
