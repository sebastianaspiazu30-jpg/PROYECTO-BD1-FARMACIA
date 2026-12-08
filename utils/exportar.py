"""
exportar.py
-------------
Funciones para exportar una tabla (columnas + filas) a distintos
formatos. Todas reciben lo mismo:
  columnas: lista de nombres de columna, ej. ["Fecha", "Total"]
  filas: lista de tuplas/listas con los valores, en el mismo orden
  ruta: dónde guardar el archivo
  titulo: título que aparece dentro del archivo (Excel/PDF)

CSV no necesita ninguna librería externa (usa el módulo `csv` de la
librería estándar). Excel usa openpyxl, PDF usa reportlab — ambas se
importan DENTRO de la función, no arriba del archivo, para que la
app no truene si alguien todavía no instaló esas dependencias y solo
quiere exportar a CSV.
"""


def exportar_csv(columnas, filas, ruta, titulo=""):
    import csv
    with open(ruta, "w", newline="", encoding="utf-8-sig") as archivo:
        escritor = csv.writer(archivo)
        if titulo:
            escritor.writerow([titulo])
            escritor.writerow([])
        escritor.writerow(columnas)
        for fila in filas:
            escritor.writerow(fila)


def exportar_excel(columnas, filas, ruta, titulo=""):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill

    libro = Workbook()
    hoja = libro.active
    hoja.title = "Reporte"

    fila_actual = 1
    if titulo:
        hoja.cell(row=1, column=1, value=titulo).font = Font(bold=True, size=14)
        fila_actual = 3

    relleno_encabezado = PatternFill(start_color="2E7D32", end_color="2E7D32", fill_type="solid")
    for col_idx, nombre_col in enumerate(columnas, start=1):
        celda = hoja.cell(row=fila_actual, column=col_idx, value=nombre_col)
        celda.font = Font(bold=True, color="FFFFFF")
        celda.fill = relleno_encabezado

    for fila_idx, fila in enumerate(filas, start=fila_actual + 1):
        for col_idx, valor in enumerate(fila, start=1):
            hoja.cell(row=fila_idx, column=col_idx, value=valor)

    for col_idx, nombre_col in enumerate(columnas, start=1):
        letra = hoja.cell(row=fila_actual, column=col_idx).column_letter
        hoja.column_dimensions[letra].width = max(14, len(str(nombre_col)) + 4)

    libro.save(ruta)


def exportar_pdf(columnas, filas, ruta, titulo=""):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter, landscape
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import cm

    documento = SimpleDocTemplate(ruta, pagesize=landscape(letter),
                                   topMargin=1.5 * cm, bottomMargin=1.5 * cm)
    estilos = getSampleStyleSheet()
    elementos = []

    if titulo:
        elementos.append(Paragraph(titulo, estilos["Title"]))
        elementos.append(Spacer(1, 12))

    datos_tabla = [list(columnas)] + [list(fila) for fila in filas]
    tabla = Table(datos_tabla, repeatRows=1)
    tabla.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2E7D32")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F2F2")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    elementos.append(tabla)

    documento.build(elementos)
