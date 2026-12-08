"""
venta_page.py
----------------
Página completa de "Nueva venta", pensada como la pantalla principal
del empleado. Es solo un contenedor delgado alrededor del widget
reutilizable FrameVentaCarrito.
"""

from ui.venta_cart_widget import FrameVentaCarrito


def construir(frame_contenedor):
    for widget in frame_contenedor.winfo_children():
        widget.destroy()

    carrito = FrameVentaCarrito(frame_contenedor, al_completar=None)
    carrito.pack(expand=True, fill="both")
