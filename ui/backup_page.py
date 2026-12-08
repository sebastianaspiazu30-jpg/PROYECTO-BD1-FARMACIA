"""
backup_page.py
-----------------
Página "Respaldos": crear un backup manual, ver el historial de
backups, y restaurar uno (con doble confirmación, porque sobrescribe
la base de datos actual).
"""

import customtkinter as ctk
from tkinter import ttk, messagebox

from services import backup_service as bk
from utils.validaciones import ValidacionError


def construir(frame_contenedor):
    for widget in frame_contenedor.winfo_children():
        widget.destroy()
    pagina = _PaginaBackups(frame_contenedor)
    pagina.pack(expand=True, fill="both")


class _PaginaBackups(ctk.CTkFrame):
    def __init__(self, padre):
        super().__init__(padre, fg_color="transparent")
        self._construir_encabezado()
        self._construir_tabla()
        self.refrescar()

    def _construir_encabezado(self):
        ctk.CTkLabel(
            self, text="Respaldos", font=ctk.CTkFont(size=22, weight="bold")
        ).pack(anchor="w", padx=24, pady=(20, 4))
        ctk.CTkLabel(
            self,
            text="Copia de seguridad de toda la base de datos (productos, ventas, todo).",
            text_color="gray",
        ).pack(anchor="w", padx=24, pady=(0, 10))

        ctk.CTkButton(
            self, text="💾 Crear respaldo ahora", width=200, command=self._crear_backup
        ).pack(anchor="w", padx=24, pady=(0, 10))

    def _construir_tabla(self):
        contenedor_tabla = ctk.CTkFrame(self, fg_color="transparent")
        contenedor_tabla.pack(expand=True, fill="both", padx=24, pady=(0, 10))

        columnas = ("nombre", "tamano")
        encabezados = ("Archivo", "Tamaño")

        self.tabla = ttk.Treeview(
            contenedor_tabla, columns=columnas, show="headings", selectmode="browse"
        )
        for col, encabezado in zip(columnas, encabezados):
            self.tabla.heading(col, text=encabezado)
            self.tabla.column(col, width=260, anchor="w")

        scroll = ttk.Scrollbar(contenedor_tabla, orient="vertical", command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=scroll.set)
        self.tabla.pack(side="left", expand=True, fill="both")
        scroll.pack(side="right", fill="y")

        barra_acciones = ctk.CTkFrame(self, fg_color="transparent")
        barra_acciones.pack(fill="x", padx=24, pady=(0, 15))
        ctk.CTkButton(
            barra_acciones, text="⟲ Restaurar seleccionado", width=200,
            fg_color="#c62828", hover_color="#8e1e1e", command=self._restaurar,
        ).pack(side="left")

    def refrescar(self):
        backups = bk.listar_backups()
        self._backups_por_iid = {}

        for fila in self.tabla.get_children():
            self.tabla.delete(fila)

        for b in backups:
            iid = self.tabla.insert("", "end", values=(b["nombre"], f"{b['tamano_kb']:.1f} KB"))
            self._backups_por_iid[iid] = b

    def _backup_seleccionado(self):
        seleccion = self.tabla.selection()
        return self._backups_por_iid.get(seleccion[0]) if seleccion else None

    def _crear_backup(self):
        try:
            ruta = bk.crear_backup()
        except ValidacionError as error:
            messagebox.showerror("Error", str(error))
            return
        messagebox.showinfo("Respaldo creado", f"Guardado en:\n{ruta}")
        self.refrescar()

    def _restaurar(self):
        backup = self._backup_seleccionado()
        if not backup:
            messagebox.showinfo("Restaurar", "Selecciona un respaldo de la lista primero.")
            return

        confirmar = messagebox.askyesno(
            "⚠️ Confirmar restauración",
            f"Esto va a REEMPLAZAR todos los datos actuales con el contenido de "
            f"'{backup['nombre']}'.\n\n"
            f"Se hará un respaldo de seguridad del estado actual antes de continuar.\n\n"
            f"¿Estás completamente seguro?",
        )
        if not confirmar:
            return

        try:
            bk.restaurar_backup(backup["ruta"])
        except ValidacionError as error:
            messagebox.showerror("Error", str(error))
            return

        messagebox.showinfo(
            "Restaurado",
            "Base de datos restaurada correctamente.\n\n"
            "Cierra y vuelve a abrir la aplicación para ver los datos restaurados.",
        )
        self.refrescar()
