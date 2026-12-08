"""
caja_page.py
---------------
Página "Caja". Tiene dos estados:
  - Si NO hay caja abierta: muestra un formulario simple para abrirla.
  - Si SÍ hay caja abierta: muestra el resumen del día estilo
    "CAJA DEL DÍA" (efectivo / QR / tarjeta / total), con botones
    para registrar un retiro o cerrar la caja.
"""

import customtkinter as ctk
from tkinter import ttk, messagebox

from services import caja_service as cajas
from utils.validaciones import ValidacionError


def construir(frame_contenedor):
    for widget in frame_contenedor.winfo_children():
        widget.destroy()
    pagina = _PaginaCaja(frame_contenedor)
    pagina.pack(expand=True, fill="both")


def _tarjeta(padre, titulo, valor, color="#2e7d32"):
    tarjeta = ctk.CTkFrame(padre, corner_radius=12, fg_color=("gray92", "gray17"))
    ctk.CTkLabel(tarjeta, text=titulo, font=ctk.CTkFont(size=12), text_color="gray").pack(
        anchor="w", padx=16, pady=(14, 0)
    )
    ctk.CTkLabel(
        tarjeta, text=valor, font=ctk.CTkFont(size=22, weight="bold"), text_color=color
    ).pack(anchor="w", padx=16, pady=(0, 14))
    return tarjeta


class _PaginaCaja(ctk.CTkFrame):
    def __init__(self, padre):
        super().__init__(padre, fg_color="transparent")
        self.refrescar()

    def refrescar(self):
        for widget in self.winfo_children():
            widget.destroy()

        caja_abierta = cajas.obtener_caja_abierta()
        if caja_abierta:
            self._mostrar_caja_abierta(caja_abierta)
        else:
            self._mostrar_formulario_apertura()

    # ---------- Sin caja abierta ----------

    def _mostrar_formulario_apertura(self):
        centro = ctk.CTkFrame(self, fg_color="transparent")
        centro.place(relx=0.5, rely=0.4, anchor="center")

        ctk.CTkLabel(
            centro, text="No hay ninguna caja abierta",
            font=ctk.CTkFont(size=18, weight="bold"),
        ).pack(pady=(0, 4))
        ctk.CTkLabel(
            centro, text="Abre una caja para empezar a registrar los movimientos del día.",
            text_color="gray",
        ).pack(pady=(0, 20))

        ctk.CTkLabel(centro, text="Monto de apertura (efectivo inicial)").pack(anchor="w")
        self.entrada_apertura = ctk.CTkEntry(centro, width=260, placeholder_text="ej. 100.00")
        self.entrada_apertura.pack(pady=(0, 10))

        self.etiqueta_error = ctk.CTkLabel(centro, text="", text_color="#d64545")
        self.etiqueta_error.pack()

        ctk.CTkButton(
            centro, text="Abrir caja", width=260, command=self._abrir_caja
        ).pack(pady=(15, 0))

    def _abrir_caja(self):
        try:
            cajas.abrir_caja(self.entrada_apertura.get())
        except ValidacionError as error:
            self.etiqueta_error.configure(text=str(error))
            return
        self.refrescar()

    # ---------- Con caja abierta ----------

    def _mostrar_caja_abierta(self, caja):
        resumen = cajas.resumen_caja(caja["id_caja"])

        ctk.CTkLabel(
            self, text="Caja del día", font=ctk.CTkFont(size=22, weight="bold")
        ).pack(anchor="w", padx=24, pady=(20, 2))
        ctk.CTkLabel(
            self,
            text=f"Abierta por {caja['nombre_usuario']} · {caja['fecha_apertura']}",
            text_color="gray",
        ).pack(anchor="w", padx=24, pady=(0, 16))

        fila1 = ctk.CTkFrame(self, fg_color="transparent")
        fila1.pack(fill="x", padx=24, pady=6)
        for i in range(4):
            fila1.grid_columnconfigure(i, weight=1)

        _tarjeta(fila1, "Efectivo", f"Bs {resumen['efectivo']:.2f}").grid(
            row=0, column=0, sticky="ew", padx=(0, 8)
        )
        _tarjeta(fila1, "QR", f"Bs {resumen['qr']:.2f}").grid(row=0, column=1, sticky="ew", padx=8)
        _tarjeta(fila1, "Tarjeta", f"Bs {resumen['tarjeta']:.2f}").grid(
            row=0, column=2, sticky="ew", padx=8
        )
        _tarjeta(
            fila1, "Total ingresos", f"Bs {resumen['total_ingresos']:.2f}", "#1565c0"
        ).grid(row=0, column=3, sticky="ew", padx=(8, 0))

        fila2 = ctk.CTkFrame(self, fg_color="transparent")
        fila2.pack(fill="x", padx=24, pady=6)
        for i in range(3):
            fila2.grid_columnconfigure(i, weight=1)

        _tarjeta(fila2, "Apertura", f"Bs {resumen['caja']['monto_apertura']:.2f}").grid(
            row=0, column=0, sticky="ew", padx=(0, 8)
        )
        _tarjeta(fila2, "Egresos (gastos + retiros)", f"Bs {resumen['total_egresos']:.2f}", "#c62828").grid(
            row=0, column=1, sticky="ew", padx=8
        )
        _tarjeta(
            fila2, "Debería haber en caja", f"Bs {resumen['monto_esperado']:.2f}", "#2e7d32"
        ).grid(row=0, column=2, sticky="ew", padx=(8, 0))

        barra_acciones = ctk.CTkFrame(self, fg_color="transparent")
        barra_acciones.pack(fill="x", padx=24, pady=(20, 10))

        ctk.CTkButton(
            barra_acciones, text="💵 Registrar retiro", width=170,
            fg_color="gray30", command=self._registrar_retiro,
        ).pack(side="left")

        ctk.CTkButton(
            barra_acciones, text="🔒 Cerrar caja", width=170,
            fg_color="#c62828", hover_color="#8e1e1e", command=self._cerrar_caja,
        ).pack(side="left", padx=10)

    def _registrar_retiro(self):
        dialogo = ctk.CTkInputDialog(text="Monto del retiro:", title="Registrar retiro")
        monto = dialogo.get_input()
        if not monto:
            return
        try:
            cajas.registrar_retiro(monto, "Retiro manual desde caja")
        except ValidacionError as error:
            messagebox.showerror("Error", str(error))
            return
        self.refrescar()

    def _cerrar_caja(self):
        dialogo = ctk.CTkInputDialog(
            text="Cuenta el efectivo físico en caja y escribe el monto:",
            title="Cerrar caja",
        )
        monto_cierre = dialogo.get_input()
        if not monto_cierre:
            return
        try:
            cierre = cajas.cerrar_caja(monto_cierre, "")
        except ValidacionError as error:
            messagebox.showerror("Error", str(error))
            return

        diferencia = cierre["diferencia"]
        if abs(diferencia) < 0.01:
            mensaje = "✅ La caja cuadró exacta."
        elif diferencia > 0:
            mensaje = f"⚠️ Sobran Bs {diferencia:.2f} respecto a lo esperado."
        else:
            mensaje = f"⚠️ Faltan Bs {abs(diferencia):.2f} respecto a lo esperado."

        messagebox.showinfo("Caja cerrada", mensaje)
        self.refrescar()
