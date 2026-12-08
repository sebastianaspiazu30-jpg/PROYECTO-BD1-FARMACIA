"""
usuarios_page.py
-------------------
Página "Usuarios": lista de usuarios del sistema, con botones para
crear, activar/desactivar, y resetear contraseña.
"""

import customtkinter as ctk
from tkinter import ttk, messagebox

from services import usuarios_service as us
from utils.validaciones import ValidacionError
from utils.permisos import PermisoDenegadoError
from ui.dialogo_password import DialogoPassword


def construir(frame_contenedor):
    for widget in frame_contenedor.winfo_children():
        widget.destroy()
    pagina = _PaginaUsuarios(frame_contenedor)
    pagina.pack(expand=True, fill="both")


class _PaginaUsuarios(ctk.CTkFrame):
    def __init__(self, padre):
        super().__init__(padre, fg_color="transparent")
        self._construir_encabezado()
        self._construir_tabla()
        self.refrescar()

    def _construir_encabezado(self):
        ctk.CTkLabel(
            self, text="Usuarios", font=ctk.CTkFont(size=22, weight="bold")
        ).pack(anchor="w", padx=24, pady=(20, 10))
        ctk.CTkButton(
            self, text="+ Nuevo usuario", width=160, command=self._nuevo_usuario
        ).pack(anchor="w", padx=24, pady=(0, 10))

    def _construir_tabla(self):
        contenedor_tabla = ctk.CTkFrame(self, fg_color="transparent")
        contenedor_tabla.pack(expand=True, fill="both", padx=24, pady=(0, 10))

        columnas = ("usuario", "nombre", "rol", "estado", "creado")
        encabezados = ("Usuario", "Nombre completo", "Rol", "Estado", "Creado")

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
            barra_acciones, text="Cambiar contraseña", width=160,
            command=self._cambiar_password,
        ).pack(side="left")
        ctk.CTkButton(
            barra_acciones, text="Activar / desactivar", width=170,
            fg_color="gray30", command=self._alternar_estado,
        ).pack(side="left", padx=10)

    def refrescar(self):
        usuarios = us.listar_usuarios()
        self._usuarios_por_iid = {}

        for fila in self.tabla.get_children():
            self.tabla.delete(fila)

        for u in usuarios:
            estado = "Activo" if u["activo"] else "Desactivado"
            iid = self.tabla.insert(
                "", "end",
                values=(u["nombre_usuario"], u["nombre_completo"], u["nombre_rol"],
                        estado, u["fecha_creacion"]),
            )
            self._usuarios_por_iid[iid] = u

    def _usuario_seleccionado(self):
        seleccion = self.tabla.selection()
        return self._usuarios_por_iid.get(seleccion[0]) if seleccion else None

    def _nuevo_usuario(self):
        from ui.usuario_form import FormularioUsuario
        FormularioUsuario(self, al_guardar=self.refrescar)

    def _cambiar_password(self):
        usuario = self._usuario_seleccionado()
        if not usuario:
            messagebox.showinfo("Cambiar contraseña", "Selecciona un usuario primero.", parent=self.winfo_toplevel())
            return
        dialogo = DialogoPassword(
            self, "Cambiar contraseña",
            f"Nueva contraseña para '{usuario['nombre_usuario']}':",
        )
        nueva = dialogo.get_input()
        if not nueva:
            return
        try:
            us.cambiar_password(usuario["id_usuario"], nueva)
        except (ValidacionError, PermisoDenegadoError) as error:
            messagebox.showerror("Error", str(error), parent=self.winfo_toplevel())
            return
        messagebox.showinfo("Listo", "Contraseña actualizada correctamente.", parent=self.winfo_toplevel())

    def _alternar_estado(self):
        usuario = self._usuario_seleccionado()
        if not usuario:
            messagebox.showinfo("Activar/desactivar", "Selecciona un usuario primero.", parent=self.winfo_toplevel())
            return
        nuevo_estado = not usuario["activo"]
        verbo = "activar" if nuevo_estado else "desactivar"
        if not messagebox.askyesno("Confirmar", f"¿Seguro que quieres {verbo} a '{usuario['nombre_usuario']}'?", parent=self.winfo_toplevel()):
            return
        try:
            us.cambiar_estado_activo(usuario["id_usuario"], nuevo_estado)
        except (ValidacionError, PermisoDenegadoError) as error:
            messagebox.showerror("Error", str(error), parent=self.winfo_toplevel())
            return
        self.refrescar()
