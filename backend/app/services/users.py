"""
Servicio de gestión de usuarios para VentasPOS.
Implementa operaciones CRUD para usuarios.
"""

from typing import List, Optional, Dict, Any
from datetime import datetime
from sqlalchemy.orm import Session
from backend.app.models import User, Role, SessionToken
from backend.app.services.auth import AuthService
import re
import string


class UserService:
    """Servicio para manejar operaciones de usuarios."""
    
    # Expresión regular para validar correo electrónico
    EMAIL_REGEX = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    
    @staticmethod
    def _validar_correo(correo: str) -> bool:
        """Valida que el correo tenga un formato válido."""
        return bool(re.match(UserService.EMAIL_REGEX, correo))
    
    @staticmethod
    def validar_clave(clave: str) -> List[str]:
        """
        Devuelve los requisitos de clave incumplidos. Lista vacía = clave válida.
        Spec 004: RF-012 | Spec 001: RF-009

        Args:
            clave: Clave en texto plano a validar

        Returns:
            Lista de mensajes en español, uno por requisito incumplido
        """
        errores = []
        if not (8 <= len(clave) <= 16):
            errores.append("La clave debe tener entre 8 y 16 caracteres")
        if not any("A" <= c <= "Z" for c in clave):
            errores.append("Debe contener al menos una mayúscula")
        if not any("0" <= c <= "9" for c in clave):
            errores.append("Debe contener al menos un número")
        if not any(c in string.punctuation for c in clave):
            errores.append("Debe contener al menos un carácter especial")
        if any(c.isspace() for c in clave):
            errores.append("No puede contener espacios")
        return errores
    
    @staticmethod
    def listar_usuarios(db: Session) -> List[Dict[str, Any]]:
        """
        Lista todos los usuarios con sus datos básicos.
        RF-002, RF-006: Gestión de usuarios
        
        Args:
            db: Sesión de base de datos
            
        Returns:
            Lista de diccionarios con datos de usuarios
        """
        usuarios = db.query(User).all()
        return [
            {
                "id": u.id,
                "correo": u.correo,
                "rol": u.rol.nombre if u.rol else None,
                "rol_id": u.rol_id,
                "activo": u.activo,
                "fecha_creacion": u.fecha_creacion.isoformat() if u.fecha_creacion else None,
                "fecha_actualiza": u.fecha_actualiza.isoformat() if u.fecha_actualiza else None
            }
            for u in usuarios
        ]
    
    @staticmethod
    def obtener_usuario(db: Session, usuario_id: int) -> Optional[Dict[str, Any]]:
        """
        Obtiene un usuario por su ID.
        RF-006: Consulta de usuarios
        
        Args:
            db: Sesión de base de datos
            usuario_id: ID del usuario
            
        Returns:
            Diccionario con datos del usuario o None si no existe
        """
        usuario = db.query(User).filter(User.id == usuario_id).first()
        
        if usuario is None:
            return None
        
        return {
            "id": usuario.id,
            "correo": usuario.correo,
            "rol_id": usuario.rol_id,
            "rol": usuario.rol.nombre if usuario.rol else None,
            "activo": usuario.activo,
            "fecha_creacion": usuario.fecha_creacion.isoformat() if usuario.fecha_creacion else None,
            "fecha_actualiza": usuario.fecha_actualiza.isoformat() if usuario.fecha_actualiza else None
        }
    
    @staticmethod
    def crear_usuario(db: Session, correo: str, clave: str, rol_nombre: str) -> Dict[str, Any]:
        """
        Crea un nuevo usuario.
        RF-002, RF-006, RF-009: Creación de usuarios con validación
        
        Args:
            db: Sesión de base de datos
            correo: Correo electrónico del usuario
            clave: Contraseña del usuario
            rol_nombre: Nombre del rol (admin o vendedor)
            
        Returns:
            Diccionario con datos del usuario creado
            
        Raises:
            ValueError: Si el correo ya existe, el rol no es válido o los datos son inválidos
        """
        # Validar formato de correo
        if not UserService._validar_correo(correo):
            raise ValueError("Correo electrónico inválido")
        
        # Validar política de clave (Spec 004, RF-012)
        errores_clave = UserService.validar_clave(clave)
        if errores_clave:
            raise ValueError("La contraseña no cumple los requisitos: " + "; ".join(errores_clave))
        
        # Verificar que el correo no exista
        usuario_existente = db.query(User).filter(User.correo == correo).first()
        if usuario_existente is not None:
            raise ValueError("El correo ya está en uso")
        
        # Obtener el rol
        rol = db.query(Role).filter(Role.nombre == rol_nombre).first()
        if rol is None:
            raise ValueError(f"Rol '{rol_nombre}' no existe")
        
        # Hash de la contraseña
        hash_clave = AuthService.hash_clave(clave)
        
        # Crear usuario
        usuario = User(
            correo=correo,
            hash_clave=hash_clave,
            rol_id=rol.id,
            activo=True
        )
        
        db.add(usuario)
        db.commit()
        db.refresh(usuario)
        
        return {
            "id": usuario.id,
            "correo": usuario.correo,
            "rol_id": usuario.rol_id,
            "rol": rol.nombre,
            "activo": usuario.activo,
            "fecha_creacion": usuario.fecha_creacion.isoformat() if usuario.fecha_creacion else None
        }
    
    @staticmethod
    def restablecer_admin(db: Session, correo: str, clave: str) -> Dict[str, Any]:
        """
        Restablece la clave de un usuario existente, lo reactiva y lo deja como admin.
        Invalida sus sesiones activas.
        Spec 004: RF-013, RF-004

        Args:
            db: Sesión de base de datos
            correo: Correo del usuario a restablecer
            clave: Nueva clave en texto plano

        Returns:
            Diccionario con datos del usuario actualizado

        Raises:
            ValueError: Si la clave no cumple la política, el correo no existe o el usuario no es admin
        """
        errores_clave = UserService.validar_clave(clave)
        if errores_clave:
            raise ValueError("La contraseña no cumple los requisitos: " + "; ".join(errores_clave))

        usuario = db.query(User).filter(User.correo == correo).first()
        if usuario is None:
            raise ValueError("El usuario no existe")

        rol_admin = db.query(Role).filter(Role.nombre == "admin").first()
        if rol_admin is None:
            raise ValueError("Rol 'admin' no existe")

        if usuario.rol_id != rol_admin.id and usuario.rol is not None:
            raise ValueError(
                f"No se puede restablecer un usuario con rol '{usuario.rol.nombre}'; use otro correo"
            )

        usuario.hash_clave = AuthService.hash_clave(clave)
        usuario.rol_id = rol_admin.id
        usuario.activo = True
        usuario.fecha_actualiza = datetime.now()

        db.query(SessionToken).filter(
            SessionToken.usuario_id == usuario.id,
            SessionToken.activo == True
        ).update({SessionToken.activo: False})

        db.commit()
        db.refresh(usuario)

        return {
            "id": usuario.id,
            "correo": usuario.correo,
            "rol_id": usuario.rol_id,
            "rol": rol_admin.nombre,
            "activo": usuario.activo,
            "fecha_creacion": usuario.fecha_creacion.isoformat() if usuario.fecha_creacion else None
        }

    @staticmethod
    def actualizar_usuario(
        db: Session,
        usuario_id: int,
        correo: str,
        rol: str,
        activo: bool,
        usuario_actual_id: int
    ) -> Dict[str, Any]:
        """
        Actualiza un usuario existente.
        RF-006, RF-009: Actualización de usuarios con validación
        
        No permite cambiar el rol del último admin.
        
        Args:
            db: Sesión de base de datos
            usuario_id: ID del usuario a actualizar
            correo: Nuevo correo electrónico
            rol: Nuevo nombre de rol
            activo: Estado del usuario
            usuario_actual_id: ID del usuario que realiza la acción (para validaciones)
            
        Returns:
            Diccionario con datos del usuario actualizado
            
        Raises:
            ValueError: Si el correo ya existe, el rol no es válido o no se puede modificar
        """
        # Validar formato de correo
        if not UserService._validar_correo(correo):
            raise ValueError("Correo electrónico inválido")
        
        # Obtener el usuario a actualizar
        usuario = db.query(User).filter(User.id == usuario_id).first()
        if usuario is None:
            return None
        
        # Verificar si se está actualizando a sí mismo
        es_propio = usuario_id == usuario_actual_id
        
        # Obtener el nuevo rol
        nuevo_rol = db.query(Role).filter(Role.nombre == rol).first()
        if nuevo_rol is None:
            raise ValueError(f"Rol '{rol}' no existe")
        
        # Verificar si el usuario es admin y se está cambiando su rol
        usuario_actual = db.query(User).filter(User.id == usuario_actual_id).first()
        es_admin_actual = usuario_actual and usuario_actual.rol and usuario_actual.rol.nombre == "admin"
        
        # Si es admin y se está actualizando el rol de otro usuario a admin/vendedor
        # Verificar que no sea el último admin
        if nuevo_rol.nombre != usuario.rol.nombre:
            # Contar admins actuales
            admin_count = db.query(User).join(Role).filter(
                Role.nombre == "admin",
                User.activo == True,
                User.id != usuario_id  # Excluir el usuario que se está actualizando
            ).count()
            
            # Si estamos quitando el rol admin al usuario y es el último admin
            if usuario.rol.nombre == "admin" and nuevo_rol.nombre != "admin" and admin_count == 0:
                raise ValueError("No se puede quitar el rol admin: es el último administrador")
        
        # Verificar correo único (excluyendo el usuario actual)
        usuario_correo = db.query(User).filter(
            User.correo == correo,
            User.id != usuario_id
        ).first()
        if usuario_correo is not None:
            raise ValueError("El correo ya está en uso por otro usuario")
        
        # Actualizar usuario
        usuario.correo = correo
        usuario.rol_id = nuevo_rol.id
        usuario.activo = activo
        usuario.fecha_actualiza = datetime.now()
        
        db.commit()
        db.refresh(usuario)
        
        return {
            "id": usuario.id,
            "correo": usuario.correo,
            "rol_id": usuario.rol_id,
            "rol": nuevo_rol.nombre,
            "activo": usuario.activo,
            "fecha_creacion": usuario.fecha_creacion.isoformat() if usuario.fecha_creacion else None,
            "fecha_actualiza": usuario.fecha_actualiza.isoformat() if usuario.fecha_actualiza else None
        }
    
    @staticmethod
    def eliminar_usuario(db: Session, usuario_id: int, usuario_actual_id: int) -> bool:
        """
        Elimina un usuario.
        RF-006: Eliminación de usuarios
        
        No permite eliminar al último admin ni a sí mismo.
        
        Args:
            db: Sesión de base de datos
            usuario_id: ID del usuario a eliminar
            usuario_actual_id: ID del usuario que realiza la acción
            
        Returns:
            True si el usuario fue eliminado, False en caso contrario
            
        Raises:
            ValueError: Si no se puede eliminar el usuario
        """
        # Obtener el usuario a eliminar
        usuario = db.query(User).filter(User.id == usuario_id).first()
        if usuario is None:
            return False
        
        # No se puede eliminar a sí mismo
        if usuario_id == usuario_actual_id:
            raise ValueError("No se puede eliminar a sí mismo")
        
        # Verificar que no es el último admin
        usuario_actual = db.query(User).filter(User.id == usuario_actual_id).first()
        if usuario.rol and usuario.rol.nombre == "admin":
            admin_count = db.query(User).join(Role).filter(
                Role.nombre == "admin",
                User.activo == True,
                User.id != usuario_id
            ).count()
            
            if admin_count == 0:
                raise ValueError("No se puede eliminar el último administrador")
        
        # Eliminar usuario
        db.delete(usuario)
        db.commit()
        return True
    
    @staticmethod
    def contar_admins(db: Session) -> int:
        """
        Cuenta el número de usuarios con rol admin.
        RF-002, RF-006: Gestión de usuarios
        
        Args:
            db: Sesión de base de datos
            
        Returns:
            Número de administradores activos
        """
        return db.query(User).join(Role).filter(
            Role.nombre == "admin",
            User.activo == True
        ).count()
