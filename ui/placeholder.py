"""
placeholder.py
----------------
Página genérica de "esto todavía no está construido". Se usa para
que TODOS los botones del menú lateral ya funcionen desde la Etapa 3
(no truenan al hacer clic), aunque el contenido real de cada módulo
se vaya agregando en etapas posteriores.
"""

import customtkinter as ctk


def construir(frame_contenedor, nombre_modulo: str, etapa_prevista: str = ""):
    for widget in frame_contenedor.winfo_children():
        widget.destroy()

    centro = ctk.CTkFrame(frame_contenedor, fg_color="transparent")
    centro.place(relx=0.5, rely=0.45, anchor="center")

    ctk.CTkLabel(
        centro,
        text=f"🚧 {nombre_modulo}",
        font=ctk.CTkFont(size=20, weight="bold"),
    ).pack(pady=(0, 8))

    texto = "Este módulo se construye en una próxima etapa."
    if etapa_prevista:
        texto = f"Este módulo se construye en la {etapa_prevista}."

    ctk.CTkLabel(
        centro, text=texto, text_color="gray"
    ).pack()
