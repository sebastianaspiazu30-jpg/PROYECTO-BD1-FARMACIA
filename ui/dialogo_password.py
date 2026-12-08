"""
dialogo_password.py
-------------------
Cuadro para pedir una contraseña nueva SIN mostrarla en pantalla
(CTkInputDialog muestra el texto tal cual y no permite ocultarlo).
"""

import customtkinter as ctk

from ui.ventanas import hacer_modal


class DialogoPassword(ctk.CTkToplevel):
    def __init__(self, padre, titulo, texto):
        super().__init__(padre)
        self._resultado = None
        self.title(titulo)
        self.geometry("360x280")
        self.resizable(False, False)
        hacer_modal(self, padre)

        ctk.CTkLabel(self, text=texto, wraplength=300, justify="left").pack(anchor="w", padx=30, pady=(20, 6))
        self.entrada1 = ctk.CTkEntry(self, width=300, show="•", placeholder_text="Nueva contraseña")
        self.entrada1.pack(padx=30, pady=4)
        self.entrada2 = ctk.CTkEntry(self, width=300, show="•", placeholder_text="Repetir contraseña")
        self.entrada2.pack(padx=30, pady=4)
        self.etiqueta_error = ctk.CTkLabel(self, text="", text_color="#d64545", wraplength=300)
        self.etiqueta_error.pack(pady=(6, 0))

        botones = ctk.CTkFrame(self, fg_color="transparent")
        botones.pack(pady=10)
        ctk.CTkButton(botones, text="Guardar", width=140, command=self._aceptar).pack(side="left", padx=5)
        ctk.CTkButton(botones, text="Cancelar", width=140, fg_color="gray40", command=self.destroy).pack(side="left", padx=5)

        self.bind("<Return>", lambda e: self._aceptar())
        self.bind("<Escape>", lambda e: self.destroy())
        self.after(100, self.entrada1.focus_set)

    def _aceptar(self):
        if not self.entrada1.get():
            self.etiqueta_error.configure(text="Escribe la nueva contraseña.")
            return
        if self.entrada1.get() != self.entrada2.get():
            self.etiqueta_error.configure(text="Las contraseñas no coinciden.")
            return
        self._resultado = self.entrada1.get()
        self.grab_release()
        self.destroy()

    def get_input(self):
        """Espera a que se cierre y devuelve la contraseña (o None si se canceló)."""
        self.master.wait_window(self)
        return self._resultado
