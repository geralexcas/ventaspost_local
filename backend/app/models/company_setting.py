"""
Modelo SQLAlchemy para la tabla company_settings.
Spec 007, RF-070: configuración de la empresa (tasa de IVA y contador de recibos).
"""

from sqlalchemy import Column, String
from backend.app.db import Base


class CompanySetting(Base):
    """
    Modelo SQLAlchemy para la tabla company_settings.

    Atributos:
        clave: Nombre del ajuste (PK), p. ej. tasa_iva o ultimo_numero_recibo
        valor: Valor del ajuste en texto
    """
    __tablename__ = "company_settings"

    clave = Column(String, primary_key=True)
    valor = Column(String, nullable=False)

    def __repr__(self):
        return f"<CompanySetting(clave='{self.clave}', valor='{self.valor}')>"
