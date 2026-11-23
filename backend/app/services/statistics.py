"""
Servicio para estadísticas de inventario.
RF-017: Estadísticas de Inventario
Constitución: Punto 5 - Lógica de negocio en servicios.
Constitución: Punto 8 - Cálculos monetarios con Decimal y redondeo a 2 decimales.
"""

from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session

from backend.app.models import Article


class StatisticsService:
    """Lógica de negocio para estadísticas del inventario."""

    @staticmethod
    def calcular_estadisticas(db: Session) -> Dict[str, Any]:
        """
        Calcula estadísticas del inventario.
        RF-017: GET /api/v1/articles/statistics.
        - valor_inventario: suma de stock * costo sobre artículos activos
          (monto en 2 decimales como string, con Decimal para precisión).
        - articulos_agotados: activos con stock = 0.
        - articulos_bajo_stock: activos con 0 < stock <= stock_minimo.
        - categoria_con_mas_articulos: categoría con más artículos activos;
          empate resuelto alfabéticamente; sin categorías -> {"categoria": null, "cantidad": 0}.
        """
        articles = db.query(Article).all()

        total_articles = len(articles)
        activos = [a for a in articles if a.active]
        total_active = len(activos)
        total_inactive = total_articles - total_active

        valor = Decimal("0")
        agotados = 0
        bajo_stock = 0
        conteo_categorias: Dict[str, int] = {}

        for art in activos:
            stock = Decimal(str(art.stock))
            cost = Decimal(str(art.cost))
            minimum_stock = Decimal(str(art.minimum_stock))

            valor += stock * cost

            if stock == Decimal("0"):
                agotados += 1
            elif stock <= minimum_stock:
                bajo_stock += 1

            if art.category:
                conteo_categorias[art.category] = conteo_categorias.get(art.category, 0) + 1

        inventory_value = valor.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        if conteo_categorias:
            # Mayor cantidad; ante empate, primera alfabéticamente
            categoria_top = sorted(
                conteo_categorias.items(),
                key=lambda par: (-par[1], par[0])
            )[0]
            top_category: Optional[Dict[str, Any]] = {
                "category": categoria_top[0],
                "quantity": categoria_top[1]
            }
        else:
            top_category = {"category": None, "quantity": 0}

        return {
            "total_articles": total_articles,
            "total_active": total_active,
            "total_inactive": total_inactive,
            "inventory_value": f"{inventory_value:.2f}",
            "out_of_stock_articles": agotados,
            "low_stock_articles": bajo_stock,
            "top_category": top_category
        }
