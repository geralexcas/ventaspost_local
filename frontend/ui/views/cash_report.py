"""Printable shift statements from authorized API data."""
from datetime import datetime, timezone
from html import escape

from PySide6.QtGui import QTextDocument
from PySide6.QtPrintSupport import QPrinter

KINDS = {"sale": "Venta", "void": "Anulación", "payment": "Abono", "refund": "Devolución",
         "deposit": "Entrada", "withdrawal": "Retiro", "expense": "Gasto",
         "correction_in": "Corrección positiva", "correction_out": "Corrección negativa",
         "close": "Cierre", "delivery": "Entrega"}
METHODS = {"efectivo": "Efectivo", "plastico": "Plástico", "credito": "Crédito"}


def local_time(value):
    if not value:
        return "—"
    return datetime.fromisoformat(value).replace(tzinfo=timezone.utc).astimezone().strftime("%d/%m/%Y %H:%M")


def entry_detail(entry):
    parts = [entry.get(k) for k in ("category", "reason", "beneficiary", "support")]
    if entry.get("reference_id"):
        label = {"payment": "Abono", "withdrawal": "Solicitud"}.get(entry["kind"], "Recibo")
        parts.insert(0, f"{label} #{entry['reference_id']}")
    if entry.get("previous_id"):
        parts.insert(0, f"Turno #{entry['previous_id']}")
    return " · ".join(filter(None, parts))


def request_text(item):
    state = {True: "Aprobada", False: "Rechazada", None: "Pendiente"}[item["approved"]]
    return " · ".join(filter(None, [KINDS[item["kind"]], item["amount"], item.get("reason"),
                                    state, item.get("reviewer"), local_time(item.get("decided_at"))
                                    if item.get("decided_at") else "", item.get("comment")]))


def statement(shift):
    def table(rows):
        return '<table width="100%" cellspacing="2" cellpadding="3">' + "".join(
            '<tr bgcolor="#eff4f9">' + "".join(f"<td>{escape(str(v))}</td>" for v in row)
            + "</tr>" for row in rows) + "</table>"

    title = "Cierre" if shift.get("closed_at") else "Turno activo"
    header = (f"<h2>{escape(shift['options']['business'])} · {title} #{shift['id']}</h2>"
              f"<p>Caja de {escape(shift['operator'])} · {local_time(shift['opened_at'])}"
              f" — {local_time(shift.get('closed_at'))}</p>")
    lines = [
        ("Fondo inicial", "opening", "Ventas netas", "net_sales"),
        ("Recibos emitidos", "sale_count", "Anulaciones", "void_count"),
        ("Ventas en efectivo", "sales_efectivo", "Ventas con tarjeta", "sales_plastico"),
        ("Ventas a crédito", "sales_credito", "Anulaciones", "void"),
        ("Abonos", "payment", "Devoluciones", "refund"),
        ("Entradas", "deposit", "Retiros", "withdrawal"),
        ("Gastos", "expense", "Tarjeta neta", "plastico"),
        ("Correcciones positivas", "correction_in", "Correcciones negativas", "correction_out"),
        ("Esperado", "expected", "Contado", "counted"),
        ("Diferencia", "difference", "Reserva", "reserve"),
        ("Entrega", "delivery", "Tolerancia", "tolerance"),
    ]
    values = dict(shift, tolerance=shift["options"]["tolerance"] if "counts" in shift else "—")
    content = table([(a, values.get(k, "—"), b, values.get(j, "—")) for a, k, b, j in lines])
    counts = ", ".join(f"{k} × {n}" for k, n in shift.get("counts", {}).items() if n)
    content += "<p>Denominaciones · " + escape(counts or ("0" if "counts" in shift else "Sin desglose")) + "</p>"
    for label, key in (("Apertura", "note"), ("Observaciones", "reason")):
        if shift.get(key):
            content += f"<p>{label} · {escape(shift[key])}</p>"
    for request in shift["requests"]:
        content += f"<p>{escape(request_text(request))}</p>"
    content += "<h3>Movimientos</h3>" + table([
        (local_time(e["date"]), KINDS[e["kind"]], METHODS[e["method"]],
         e["amount"] or "—", entry_detail(e)) for e in shift["entries"]])
    if shift.get("closed_at"):
        content += "<br><br><p>____________________ Cajero &nbsp; &nbsp; ____________________ Administrador</p>"
    return header + content


def print_statement(shift, printer):
    document = QTextDocument()
    document.setHtml(statement(shift))
    document.print_(printer)


def export_pdf(shift, filename):
    printer = QPrinter(QPrinter.HighResolution)
    printer.setOutputFormat(QPrinter.PdfFormat)
    printer.setOutputFileName(filename)
    print_statement(shift, printer)
