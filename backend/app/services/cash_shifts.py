"""Cash postings participate in the caller's transaction. Amounts are integer cents."""
import json
from decimal import Decimal, InvalidOperation

from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from backend.app.models import (
    CashEntry, CashShift, CashRequest, CompanySetting, SalesReceiptPayment, User,
)

DEFAULTS = {
    "business": "VentasPOS", "tolerance": "0.00",
    "denominations": ["100000", "50000", "20000", "10000", "5000", "2000",
                      "1000", "500", "200", "100", "50"],
    "categories": ["Transporte", "Servicios públicos", "Papelería", "Alimentación",
                   "Mantenimiento", "Otros"],
}
CONFLICT = "Caja cerrada, en arqueo o modificada. Actualice la pantalla de Caja."


def cents(value):
    try:
        amount = Decimal(value)
        if (amount.is_finite() and 0 <= amount < 10**13
                and amount == amount.quantize(Decimal("0.01"))):
            return int(amount * 100)
    except (InvalidOperation, ValueError, TypeError):
        pass
    raise HTTPException(422, "Indique un importe no negativo con hasta dos decimales")


def money(value):
    return f"{Decimal(value) / 100:.2f}"


def settings(db):
    row = db.get(CompanySetting, "cash_settings")
    return json.loads(row.valor) if row else DEFAULTS.copy()


def configure(db, data):
    amounts = [cents(v) for v in data.denominations]
    names = [s.strip() for s in data.categories]
    if (not data.business.strip() or not all(amounts) or len(set(amounts)) != len(amounts)
            or not all(names) or len(set(names)) != len(names) or any(len(s) > 80 for s in names)):
        raise HTTPException(422, "Revise negocio, categorías y denominaciones positivas sin repetir")
    options = dict(business=data.business.strip(), tolerance=money(cents(data.tolerance)),
                   categories=names, denominations=[money(n) for n in sorted(amounts, reverse=True)])
    db.merge(CompanySetting(clave="cash_settings", valor=json.dumps(options)))
    db.flush()
    return options


def active(db, user_id):
    return db.query(CashShift).filter_by(user_id=user_id, closed_at=None).populate_existing().first()


def require_open(db, user_id):
    shift = active(db, user_id)
    if not shift or shift.phase != "open":
        raise HTTPException(409, CONFLICT)
    return shift


def start(db, user_id, opening, note=""):
    shift = CashShift(user_id=user_id, opening=cents(opening), automatic=False,
                      details=dict(options=settings(db), note=note.strip(),
                                   operator=db.get(User, user_id).correo))
    db.add(shift)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Ya existe un turno abierto") from exc
    return shift


def lock(db, user_id, shift_id=None, phase="open", version=None):
    # Atomic state/version check and SQLite write lock before reading ledger totals.
    query = db.query(CashShift).filter_by(user_id=user_id, closed_at=None, phase=phase)
    if shift_id is not None:
        query = query.filter_by(id=shift_id)
    if version is not None:
        query = query.filter_by(version=version)
    if not query.update({CashShift.version: CashShift.version + 1}, synchronize_session=False):
        raise HTTPException(409, CONFLICT)
    return active(db, user_id)


def post(db, user_id, kind, method, amount, reference_id=None, reason=None,
         shift_id=None, details=None):
    shift = lock(db, user_id, shift_id)
    db.add(CashEntry(shift_id=shift.id, kind=kind, method=method, cents=amount,
                     reason=reason, reference_id=reference_id, details=details))
    db.flush()


def manual(db, user, shift_id, data):
    value = cents(data.amount)
    reason = data.reason.strip()
    if not reason or not value:
        raise HTTPException(422, "Indique importe positivo y motivo")
    shift = require_open(db, user.id)
    if shift.id != shift_id:
        raise HTTPException(409, CONFLICT)
    options = (shift.details or {}).get("options", DEFAULTS)
    if data.kind == "expense" and data.category not in options["categories"]:
        raise HTTPException(422, "Seleccione una categoría de gasto")
    details = dict(category=data.category if data.kind == "expense" else "",
                   beneficiary=data.beneficiary.strip(), support=data.support.strip())
    if data.kind == "withdrawal" and user.rol.nombre != "admin":
        lock(db, user.id, shift_id)
        db.add(CashRequest(shift_id=shift_id, kind="withdrawal",
                           details=dict(amount=money(value), reason=reason, **details)))
        db.flush()
        return
    if data.kind.startswith("correction"):
        if user.rol.nombre != "admin":
            raise HTTPException(403, "Solo el administrador puede corregir cierres")
        previous = db.get(CashShift, data.previous_id) if data.previous_id else None
        if not previous or not previous.closed_at:
            raise HTTPException(422, "Indique un turno cerrado de referencia")
        details["previous_id"] = previous.id
    signed = value if data.kind in ("deposit", "correction_in") else -value
    post(db, user.id, data.kind, "efectivo", signed, reason=reason,
         shift_id=shift_id, details=details)


def reverse_sale(db, receipt_id, user_id, refund):
    for payment in db.query(SalesReceiptPayment).filter_by(receipt_id=receipt_id):
        post(db, user_id, "void", payment.tipo, -cents(payment.amount), receipt_id)
    if refund:
        post(db, user_id, "refund", "efectivo", -cents(refund), receipt_id)


def entries(db, shift):
    return db.query(CashEntry).filter_by(shift_id=shift.id).order_by(CashEntry.id.desc()).all()


def requests_for(db, shift):
    return db.query(CashRequest).filter_by(shift_id=shift.id).order_by(CashRequest.id.desc())


def count_total(options, counts):
    if not counts or not set(counts).issubset(options["denominations"]):
        raise HTTPException(422, "Use las denominaciones configuradas")
    total = sum(cents(unit) * quantity for unit, quantity in counts.items())
    if total >= 10**15:
        raise HTTPException(422, "Conteo fuera de rango")
    return total


def count_preview(db, user, shift_id, data):
    shift = require_open(db, user.id)
    if shift.id != shift_id or shift.version != data.version:
        raise HTTPException(409, CONFLICT)
    options = (shift.details or {}).get("options", DEFAULTS)
    total = count_total(options, data.counts)
    return dict(counted=money(total), subtotals={
        unit: money(cents(unit) * count) for unit, count in data.counts.items()
    })


def confirm_count(db, user, shift_id, version, counts):
    shift = lock(db, user.id, shift_id, version=version)
    if requests_for(db, shift).filter_by(approved=None).first():
        raise HTTPException(409, "Hay retiros pendientes de autorización")
    options = (shift.details or {}).get("options", DEFAULTS)
    shift.counted = count_total(options, counts)
    shift.expected = shift.opening + sum(r.cents for r in entries(db, shift) if r.method == "efectivo")
    shift.phase = "counted"
    shift.details = dict(shift.details or {}, counts=counts, options=options)
    db.flush()
    return shift


def finish(db, shift):
    shift.phase = "closed"
    shift.closed_at = func.now()
    if cents(shift.details["delivery"]):
        db.add(CashRequest(shift_id=shift.id, kind="delivery",
                           details={"amount": shift.details["delivery"]}))
    db.flush()


def settlement(shift, data):
    if not shift or shift.phase != "counted":
        raise HTTPException(409, CONFLICT)
    reserve = cents(data.reserve)
    if reserve > shift.counted:
        raise HTTPException(422, "La reserva supera el efectivo contado")
    reason = data.reason.strip()
    difference = shift.counted - shift.expected
    if difference and not reason:
        raise HTTPException(422, "Justifique la diferencia de caja")
    return dict(reserve=money(reserve), reason=reason, delivery=money(shift.counted - reserve))


def close(db, user, shift_id, data):
    shift = lock(db, user.id, shift_id, "counted", data.version)
    result = settlement(shift, data)
    shift.details = dict(shift.details, **result)
    difference = shift.counted - shift.expected
    if user.rol.nombre != "admin" and abs(difference) > cents(shift.details["options"]["tolerance"]):
        shift.phase = "pending"
        db.add(CashRequest(shift_id=shift.id, kind="close",
                           details=dict(amount=money(difference), reason=result["reason"])))
        db.flush()
    else:
        finish(db, shift)
    return shift


def decision(db, admin, request_id, data):
    query = db.query(CashRequest).filter_by(id=request_id, approved=None)
    if not query.update(dict(approved=data.approve, decided_by=admin.id, decided_at=func.now(),
                             comment=data.comment.strip()), synchronize_session=False):
        raise HTTPException(409, "Solicitud inexistente o ya resuelta")
    request = db.query(CashRequest).populate_existing().filter_by(id=request_id).one()
    shift = db.get(CashShift, request.shift_id)
    if request.kind == "delivery":
        if not data.approve:
            raise HTTPException(422, "Solo confirme una entrega recibida")
    elif request.kind == "withdrawal":
        if data.approve:
            details = dict(request.details)
            post(db, shift.user_id, "withdrawal", "efectivo", -cents(details.pop("amount")),
                 reason=details.pop("reason"), shift_id=shift.id, reference_id=request.id,
                 details=details)
    elif request.kind == "close":
        shift = lock(db, shift.user_id, shift.id, "pending")
        if data.approve:
            finish(db, shift)
        else:
            shift.phase = "counted"
    db.flush()


def request_info(db, row):
    return dict(id=row.id, shift_id=row.shift_id, kind=row.kind, created_at=row.created_at,
                approved=row.approved, decided_at=row.decided_at, comment=row.comment,
                reviewer=db.get(User, row.decided_by).correo if row.decided_by else "",
                **row.details)


def describe(db, shift, viewer, detail=True):
    info = shift.details or {}
    blind = viewer.rol.nombre != "admin" and shift.phase == "open"
    result = dict(id=shift.id, operator=info.get("operator") or db.get(User, shift.user_id).correo,
                  opened_at=shift.opened_at, closed_at=shift.closed_at, phase=shift.phase,
                  opening=money(shift.opening), automatic=shift.automatic, version=shift.version)
    if shift.counted is not None:
        result.update(counted=money(shift.counted), difference=money(shift.counted - shift.expected),
                      expected=money(shift.expected))
    if not detail:
        return result
    rows = entries(db, shift)
    result.update(info)
    result.setdefault("options", DEFAULTS)
    result["requests"] = [request_info(db, r) for r in requests_for(db, shift)]
    result["entries"] = [
        dict(kind=row.kind, method=row.method,
             amount=None if blind and row.method == "efectivo" else money(row.cents),
             reason=row.reason, reference_id=row.reference_id, date=row.created_at,
             **(row.details or {})) for row in rows
    ]
    for method in ("plastico", "credito", "efectivo"):
        if method != "efectivo" or not blind:
            result[method] = money(sum(row.cents for row in rows if row.method == method))
    if not blind:
        result["expected"] = money(shift.expected if shift.expected is not None else
                                   shift.opening + sum(r.cents for r in rows if r.method == "efectivo"))
        for kind in ("sale", "void", "payment", "refund", "deposit", "expense", "withdrawal",
                     "correction_in", "correction_out"):
            result[kind] = money(sum(r.cents for r in rows if r.kind == kind))
        result["net_sales"] = money(sum(r.cents for r in rows if r.kind in ("sale", "void")))
        for method in ("efectivo", "plastico", "credito"):
            result["sales_" + method] = money(sum(r.cents for r in rows
                                                  if r.method == method and r.kind in ("sale", "void")))
    for kind in ("sale", "void"):
        result[kind + "_count"] = len({r.reference_id for r in rows if r.kind == kind})
    return result


def history(db, user, page, since=None, until=None, operator=""):
    query = db.query(CashShift).filter(CashShift.closed_at.isnot(None))
    if user.rol.nombre != "admin":
        query = query.filter_by(user_id=user.id)
    if operator.strip():
        query = query.join(User).filter(User.correo.contains(operator.strip(), autoescape=True))
    if since and until and since > until:
        raise HTTPException(422, "El intervalo de fechas no es válido")
    if since:
        query = query.filter(func.date(CashShift.closed_at, "localtime") >= since.isoformat())
    if until:
        query = query.filter(func.date(CashShift.closed_at, "localtime") <= until.isoformat())
    shifts = query.order_by(CashShift.closed_at.desc(), CashShift.id.desc()).offset((page-1)*20).limit(21).all()
    return {"items": [describe(db, shift, user, False) for shift in shifts[:20]], "more": len(shifts) > 20}
