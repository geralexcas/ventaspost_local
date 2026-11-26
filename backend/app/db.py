"""
Configuración de la base de datos SQLite para VentasPOS.
Constitución: Punto 3 - Datos en SQLite con migraciones versionadas.
"""

from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os
from dotenv import load_dotenv
from datetime import datetime, timedelta
import uuid

# Cargar variables de entorno
load_dotenv()

# Determinar ruta de la base de datos
RUTA_DATOS = os.getenv("RUTA_DATOS")
if RUTA_DATOS:
    # Usar ruta personalizada
    DB_PATH = os.path.join(RUTA_DATOS, "inventario.sqlite")
else:
    # Ruta por defecto según SO
    if os.name == "nt":  # Windows
        import ctypes
        CSIDL_APPDATA = 26
        buf = ctypes.create_unicode_buffer(1024)
        ctypes.windll.shell32.SHGetFolderPathW(None, CSIDL_APPDATA, None, 0, buf)
        appdata = buf.value
        DB_PATH = os.path.join(appdata, "VentasPOS", "inventario.sqlite")
    else:  # Linux/Mac
        DB_PATH = os.path.expanduser("~/.local/share/VentasPOS/inventario.sqlite")

# Asegurar que el directorio existe
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

# Configurar SQLAlchemy
SQLALCHEMY_DATABASE_URL = f"sqlite:///{DB_PATH}?check_same_thread=False"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False  # Cambiar a True para debug
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """
    Dependencia para inyección en endpoints.
    Cierra la sesión automáticamente.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def inicializar_bd():
    """
    Inicializa la base de datos: crea tablas, aplica migraciones y siembra datos iniciales.
    RF-002: Roles admin y vendedor
    Spec 004, RF-018: no se crea ningún usuario; el admin lo crea scripts/create_admin.py
    Constitución Punto 3: Migraciones versionadas
    
    Se ejecuta al iniciar la aplicación.
    """
    from backend.app.models import Role, Article, InventoryMovement, Proveedor, Cliente
    from backend.app.migrations import aplicar_migraciones_con_respaldo
    
    # Respaldo previo a migrar (Spec 006, RF-060) y luego migraciones pendientes
    # (antes de create_all para renombrar tablas legadas)
    aplicar_migraciones_con_respaldo(DB_PATH)

    # Crear las tablas que aún no existen
    Base.metadata.create_all(bind=engine)
    
    # Sembrar roles
    db = SessionLocal()
    try:
        # Verificar si ya existen roles
        roles_existentes = db.query(Role).all()
        
        if len(roles_existentes) == 0:
            # Crear roles admin y vendedor
            rol_admin = Role(
                nombre="admin",
                descripcion="Administrador del sistema con todos los permisos"
            )
            rol_vendedor = Role(
                nombre="vendedor",
                descripcion="Vendedor con permisos limitados"
            )
            db.add_all([rol_admin, rol_vendedor])
            db.commit()
            print("✓ Roles sembrados: admin, vendedor")
        
    except Exception as e:
        db.rollback()
        print(f"✗ Error al inicializar BD: {e}")
        raise
    finally:
        db.close()
