"""
ventanas.py
-----------
Utilidades para ventanas emergentes (formularios) de forma segura en
Windows y macOS.
"""

import tkinter as tk


def hacer_modal(ventana, padre):
    """
    Convierte `ventana` (un CTkToplevel) en modal respecto a la ventana
    de `padre`.

    - transient() se hace sobre la VENTANA del padre (winfo_toplevel), no
      sobre un frame.
    - grab_set() se hace cuando la ventana ya es visible: en macOS
      llamarlo antes puede fallar ("grab failed: window not viewable")
      o dejar la app bloqueada.
    """
    ventana.transient(padre.winfo_toplevel())

    def tomar_control(intentos=40):
        try:
            if not ventana.winfo_exists():
                return
            if not ventana.winfo_viewable():
                # todavía no se muestra: reintentar en 50 ms (máx. ~2 s)
                # (no se usa wait_visibility(): si la ventana ya era
                # visible, se queda esperando para siempre)
                if intentos > 0:
                    ventana.after(50, lambda: tomar_control(intentos - 1))
                return
            ventana.grab_set()
            ventana.lift()
            ventana.focus_force()
        except tk.TclError:
            pass  # la ventana se cerró antes de mostrarse

    ventana.after(50, tomar_control)
