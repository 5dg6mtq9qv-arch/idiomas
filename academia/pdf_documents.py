from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas


def generar_factura_pdf(factura, academia):
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    verde = colors.HexColor("#0d5c46")
    dorado = colors.HexColor("#e09f2d")
    gris_texto = colors.HexColor("#4b5b56")
    gris_linea = colors.HexColor("#dce5e1")
    fondo_suave = colors.HexColor("#f4f8f6")

    # Barra superior decorativa
    pdf.setFillColor(verde)
    pdf.rect(0, height - 18 * mm, width, 18 * mm, fill=1, stroke=0)
    pdf.setFillColor(dorado)
    pdf.rect(0, height - 20 * mm, width, 2 * mm, fill=1, stroke=0)

    # Encabezado academia
    pdf.setFillColor(colors.white)
    pdf.setFont("Helvetica-Bold", 15)
    nombre_academia = academia.nombre if academia else "Jeito Brasileiro · Academia de Português"
    pdf.drawString(20 * mm, height - 12 * mm, nombre_academia)

    pdf.setFillColor(colors.HexColor("#183029"))
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawRightString(width - 20 * mm, height - 32 * mm, f"FACTURA N.º {factura.numero}")

    pdf.setFont("Helvetica", 9.5)
    pdf.setFillColor(gris_texto)
    y = height - 32 * mm
    if academia:
        pdf.drawString(20 * mm, y, f"RUC: {academia.ruc or 'N/D'}")
        pdf.drawString(20 * mm, y - 5 * mm, f"Dirección: {academia.direccion or ''}")
        pdf.drawString(
            20 * mm,
            y - 10 * mm,
            f"Tel: {academia.telefono or ''} · Correo: {academia.correo or ''}",
        )
    pdf.drawRightString(width - 20 * mm, y - 6 * mm, f"Fecha emisión: {factura.fecha_emision:%d/%m/%Y}")
    pdf.drawRightString(width - 20 * mm, y - 11 * mm, f"Estado: {factura.get_estado_display().upper()}")

    # Caja datos del cliente
    box_y = height - 74 * mm
    pdf.setFillColor(fondo_suave)
    pdf.setStrokeColor(gris_linea)
    pdf.roundRect(20 * mm, box_y, width - 40 * mm, 24 * mm, 4 * mm, fill=1, stroke=1)

    pdf.setFillColor(verde)
    pdf.setFont("Helvetica-Bold", 9)
    pdf.drawString(25 * mm, box_y + 18 * mm, "DATOS DE FACTURACIÓN")

    pdf.setFillColor(colors.HexColor("#183029"))
    pdf.setFont("Helvetica", 10)
    pdf.drawString(25 * mm, box_y + 12 * mm, f"Cliente / Razón Social: {factura.razon_social}")
    pdf.drawString(25 * mm, box_y + 6.5 * mm, f"Identificación: {factura.identificacion_fiscal}")
    pdf.drawRightString(width - 25 * mm, box_y + 12 * mm, f"Correo: {factura.correo_facturacion or '-'}")
    pdf.drawRightString(
        width - 25 * mm,
        box_y + 6.5 * mm,
        f"Dirección: {(factura.direccion_facturacion or '-')[:40]}",
    )

    # Tabla de detalle
    table_top = box_y - 14 * mm
    pdf.setFillColor(verde)
    pdf.rect(20 * mm, table_top, width - 40 * mm, 9 * mm, fill=1, stroke=0)
    pdf.setFillColor(colors.white)
    pdf.setFont("Helvetica-Bold", 9.5)
    pdf.drawString(24 * mm, table_top + 3 * mm, "CONCEPTO / DESCRIPCIÓN")
    pdf.drawRightString(width - 55 * mm, table_top + 3 * mm, "CANT.")
    pdf.drawRightString(width - 24 * mm, table_top + 3 * mm, "SUBTOTAL")

    row_y = table_top - 12 * mm
    pdf.setFillColor(colors.HexColor("#183029"))
    pdf.setFont("Helvetica", 10.5)
    pdf.drawString(24 * mm, row_y + 2 * mm, factura.concepto[:70])
    pdf.drawRightString(width - 55 * mm, row_y + 2 * mm, "1")
    pdf.drawRightString(width - 24 * mm, row_y + 2 * mm, f"${factura.subtotal:.2f}")
    pdf.setStrokeColor(gris_linea)
    pdf.line(20 * mm, row_y - 3 * mm, width - 20 * mm, row_y - 3 * mm)

    # Totales
    tot_y = row_y - 16 * mm
    pdf.setFont("Helvetica", 10)
    pdf.setFillColor(gris_texto)
    pdf.drawRightString(width - 55 * mm, tot_y + 10 * mm, "Subtotal:")
    pdf.drawRightString(width - 24 * mm, tot_y + 10 * mm, f"${factura.subtotal:.2f}")

    pdf.drawRightString(width - 55 * mm, tot_y + 4 * mm, f"IVA ({factura.porcentaje_iva:.2f}%):")
    pdf.drawRightString(width - 24 * mm, tot_y + 4 * mm, f"${factura.iva:.2f}")

    pdf.setFillColor(verde)
    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawRightString(width - 55 * mm, tot_y - 4 * mm, "TOTAL:")
    pdf.drawRightString(width - 24 * mm, tot_y - 4 * mm, f"${factura.total:.2f}")

    if factura.observaciones:
        pdf.setFillColor(gris_texto)
        pdf.setFont("Helvetica", 9)
        pdf.drawString(20 * mm, tot_y - 20 * mm, f"Observaciones: {factura.observaciones[:100]}")

    # Pie de página
    pdf.setStrokeColor(gris_linea)
    pdf.line(20 * mm, 24 * mm, width - 20 * mm, 24 * mm)
    pdf.setFillColor(gris_texto)
    pdf.setFont("Helvetica", 8.5)
    pdf.drawCentredString(
        width / 2,
        18 * mm,
        f"Obrigado por estudar conosco! · {nombre_academia}",
    )

    pdf.showPage()
    pdf.save()
    buffer.seek(0)
    return buffer
