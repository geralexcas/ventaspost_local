"""
modelo Proveedor para la base de datos.
RF-010: Sistema de proveedores
Spec 006, RF-060 y RF-061: tabla suppliers, con nit y cuenta_bancaria.
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Index, func
from backend.app.db import Base


class Proveedor(Base):
    """
    Modelo SQLAlchemy para la tabla suppliers.

    Atributos:
        id: Identificador único (PK, autoincremental)
        nombre: Nombre del proveedor (único)
        contacto: Persona de contacto
        telefono: Teléfono del proveedor
        email: Correo electrónico del proveedor
        direccion: Dirección del proveedor
        condiciones_pago: Condiciones de pago (ej: "30 dias")
        nit: NIT capturado tal como se escribió
        nit_normalizado: NIT solo con dígitos; único cuando existe
        cuenta_bancaria: Cuenta bancaria o IBAN en mayúsculas
        activo: Indica si el proveedor está activo
        fecha_creacion: Fecha de creación del proveedor
    """
    __tablename__ = "suppliers"
    __table_args__ = (
        Index(
            "idx_suppliers_nit",
            "nit_normalizado",
            unique=True,
            sqlite_where=Column("nit_normalizado").isnot(None),
        ),
    )

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    nombre = Column(String(255), unique=True, nullable=False, index=True)
    contacto = Column(String(255), nullable=True)
    telefono = Column(String(50), nullable=True)
    email = Column(String(255), nullable=True)
    direccion = Column(String(500), nullable=True)
    condiciones_pago = Column(String(100), nullable=True)
    nit = Column(String(20), nullable=True)
    nit_normalizado = Column(String(20), nullable=True)
    cuenta_bancaria = Column(String(34), nullable=True)
    activo = Column(Boolean, default=True, nullable=False)
    fecha_creacion = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    def __repr__(self):
        return f"<Proveedor(id={self.id}, nombre='{self.nombre}')>"
