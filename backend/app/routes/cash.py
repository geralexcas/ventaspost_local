"""Cash commands and read models for authenticated operators."""
from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.db import get_db
from backend.app.models import CashShift, CashRequest, User
from backend.app.routes.auth import get_usuario_actual
from backend.app.routes.users import verificar_admin
from backend.app.services import cash_shifts as ledger

router = APIRouter(prefix="/api/v1/cash", tags=["cash"])
Operator = Annotated[User, Depends(get_usuario_actual)]
Admin = Annotated[User, Depends(verificar_admin)]


def transaction(db: Session = Depends(get_db)):
    try:
        yield db
    except Exception:
        db.rollback()
        raise


Database = Annotated[Session, Depends(transaction)]
Text = Annotated[str, Field(max_length=250)]
Money = Annotated[str, Field(max_length=32)]


class Opening(BaseModel):
    amount: Money
    note: Text = ""


class Movement(BaseModel):
    amount: Money
    kind: Literal["deposit", "expense", "withdrawal", "correction_in", "correction_out"]
    reason: Text
    category: Text = ""
    beneficiary: Text = ""
    support: Text = ""
    previous_id: int | None = None


class Count(BaseModel):
    version: int
    counts: dict[str, Annotated[int, Field(strict=True, ge=0, le=99999999)]]


class Closure(BaseModel):
    version: int
    reserve: Money = "0"
    reason: Text = ""


class Decision(BaseModel):
    approve: bool
    comment: Text = ""


class Settings(BaseModel):
    business: Text
    tolerance: Money
    denominations: list[Money] = Field(min_length=1, max_length=40)
    categories: list[Text] = Field(min_length=1, max_length=60)


def save(db, user, shift):
    result = ledger.describe(db, shift, user)
    db.commit()
    return result


@router.get("/current")
def current(db: Database, user: Operator):
    shift = ledger.active(db, user.id)
    return ledger.describe(db, shift, user) if shift else {}


@router.get("/status")
def status(db: Database, user: Operator):
    shift = ledger.active(db, user.id)
    return {"phase": shift.phase if shift else "closed"}


@router.get("/settings")
def options(db: Database, user: Operator):
    last = db.query(CashShift).filter_by(user_id=user.id, phase="closed").order_by(CashShift.id.desc()).first()
    return dict(ledger.settings(db), suggested=(last.details or {}).get("reserve", "0.00") if last else "0.00")


@router.post("/settings")
def configure(data: Settings, db: Database, user: Admin):
    result = ledger.configure(db, data)
    db.commit()
    return result


@router.get("/history")
def history(db: Database, user: Operator, page: int = Query(1, ge=1), since: date | None = None,
            until: date | None = None, operator: Text = ""):
    return ledger.history(db, user, page, since, until, operator)


@router.get("/pending")
def pending(db: Database, user: Admin):
    items = db.query(CashRequest).filter_by(approved=None).order_by(CashRequest.id)
    shifts = db.query(CashShift).filter_by(closed_at=None).order_by(CashShift.id.desc())
    return {"items": [ledger.request_info(db, item) for item in items],
            "shifts": [ledger.describe(db, s, user, False) for s in shifts]}


@router.post("/requests/{request_id}")
def decide(request_id: int, data: Decision, db: Database, user: Admin):
    ledger.decision(db, user, request_id, data)
    db.commit()
    return {"ok": True}


@router.get("/{shift_id}")
def detail(shift_id: int, db: Database, user: Operator):
    shift = db.get(CashShift, shift_id)
    if not shift or (user.rol.nombre != "admin" and shift.user_id != user.id):
        raise HTTPException(404, "Turno no encontrado")
    return ledger.describe(db, shift, user)


@router.post("/open")
def open_shift(data: Opening, db: Database, user: Operator):
    return save(db, user, ledger.start(db, user.id, data.amount, data.note))


@router.post("/{shift_id}/entries")
def movement(shift_id: int, data: Movement, db: Database, user: Operator):
    ledger.manual(db, user, shift_id, data)
    return save(db, user, ledger.active(db, user.id))


@router.post("/{shift_id}/total")
def total(shift_id: int, data: Count, db: Database, user: Operator):
    return ledger.count_preview(db, user, shift_id, data)


@router.post("/{shift_id}/settlement")
def settlement(shift_id: int, data: Closure, db: Database, user: Operator):
    shift = ledger.active(db, user.id)
    if not shift or shift.id != shift_id or shift.version != data.version:
        raise HTTPException(409, ledger.CONFLICT)
    return ledger.settlement(shift, data)


@router.post("/{shift_id}/count")
def count(shift_id: int, data: Count, db: Database, user: Operator):
    return save(db, user, ledger.confirm_count(db, user, shift_id, data.version, data.counts))


@router.post("/{shift_id}/close")
def close_shift(shift_id: int, data: Closure, db: Database, user: Operator):
    return save(db, user, ledger.close(db, user, shift_id, data))
