"""
Servicio para las alertas de stock mínimo.
RF-013: Alertas de Stock Mínimo
Constitución: Punto 5 - Lógica de negocio en servicios.
Constitución: Punto 8 - Montos y stocks con Decimal, serializados como string.
"""

from typing import Optional, Dict, Any
from decimal import Decimal
from sqlalchemy.orm import Session

from backend.app.models import Article


class AlertService:
    """Lógica de negocio para la consulta de artículos con stock bajo."""

    @staticmethod
    def consultar_alertas_stock(
        db: Session,
        category: Optional[str] = None,
        page: int = 1,
        per_page: int = 50
    ) -> Dict[str, Any]:
        """
        Lista artículos activos con stock <= stock_minimo (alertas de reposición).
        RF-013: GET /api/v1/articles/stock-alerts.
        Nota: si stock = 0 y stock_minimo = 0, la condición 0 <= 0 se cumple y el
        artículo aparece en las alertas.
        """
        query = db.query(Article).filter(
            Article.active.is_(True),
            Article.stock <= Article.minimum_stock
        )

        if category is not None:
            query = query.filter(Article.category == category)

        total = query.count()
        page = max(1, page)
        per_page = min(100, max(1, per_page))
        offset = (page - 1) * per_page

        articles = query.order_by(
            Article.id.asc()
        ).offset(offset).limit(per_page).all()

        alerts = [
            {
                "id": art.id,
                "code": art.code,
                "name": art.name,
                "stock": f"{Decimal(str(art.stock)):.3f}",
                "minimum_stock": f"{Decimal(str(art.minimum_stock)):.3f}",
                "unit_of_measure": art.unit_of_measure
            }
            for art in articles
        ]

        return {"alerts": alerts, "total": total}
