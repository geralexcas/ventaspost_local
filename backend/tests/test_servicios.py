"""
Tests de la Fase 2: Servicios Backend.
Valida que los servicios de autenticación y usuarios funcionan correctamente.
"""

import pytest
from backend.app.db import SessionLocal, Base, engine
from backend.app.models import User, Role, SessionToken
from backend.app.services.auth import AuthService
from backend.app.services.users import UserService
from datetime import datetime, timedelta
import bcrypt
import uuid
import os


# Fixture para limpiar BD antes de cada test
@pytest.fixture(scope="function", autouse=True)
def limpiar_bd():
    """Limpia la BD antes de cada test."""
    # Crear tablas
    Base.metadata.create_all(bind=engine)
    yield
    # Borrar todas las tablas
    Base.metadata.drop_all(bind=engine)


class TestServicioAutenticacion:
    """Tests para el servicio de autenticación."""
    
    def test_01_hash_clave_retorna_string(self):
        """RF-003 | Hecho cuando: hash_clave retorna string"""
        clave = "test12345"
        hash_result = AuthService.hash_clave(clave)
        assert isinstance(hash_result, str), "hash_clave debe retornar string"
        assert len(hash_result) > 0, "Hash no puede estar vacío"
    
    def test_02_hash_clave_mismo_input_diferente_output(self):
        """RF-003 | Hecho cuando: Mismo input produce diferente output (salting)"""
        clave = "test12345"
        hash1 = AuthService.hash_clave(clave)
        hash2 = AuthService.hash_clave(clave)
        assert hash1 != hash2, "Hashes deben ser diferentes debido a salting"
    
    def test_03_verificar_clave_correcta(self):
        """RF-001, RF-003 | Hecho cuando: verificar_clave retorna True para clave correcta"""
        clave = "test12345"
        hash_result = AuthService.hash_clave(clave)
        assert AuthService.verificar_clave(clave, hash_result) == True, \
            "verificar_clave debe retornar True para clave correcta"
    
    def test_04_verificar_clave_incorrecta(self):
        """RF-001, RF-003 | Hecho cuando: verificar_clave retorna False para clave incorrecta"""
        clave = "test12345"
        hash_result = AuthService.hash_clave(clave)
        assert AuthService.verificar_clave("wrongpass", hash_result) == False, \
            "verificar_clave debe retornar False para clave incorrecta"
    
    def test_05_generar_token_crea_token_unico(self):
        """RF-004 | Hecho cuando: generar_token crea token UUID"""
        # Crear usuario directamente en BD
        db = SessionLocal()
        try:
            # Limpiar BD
            Base.metadata.drop_all(bind=engine)
            Base.metadata.create_all(bind=engine)
            
            rol = Role(nombre="admin", descripcion="Administrador")
            db.add(rol)
            db.commit()
            
            usuario = User(
                correo="test@test.com",
                hash_clave=AuthService.hash_clave("test12345"),
                rol_id=rol.id,
                activo=True
            )
            db.add(usuario)
            db.commit()
            usuario_id = usuario.id
            
            token = AuthService.generar_token(db, usuario_id, "127.0.0.1", "test-agent")
            db.commit()
        finally:
            db.close()
        
        # Verificar que es un UUID válido
        try:
            uuid.UUID(token)
        except ValueError:
            pytest.fail("Token no es un UUID válido")
        
        # Verificar que el token existe en BD
        db = SessionLocal()
        try:
            token_bd = db.query(SessionToken).filter(SessionToken.token == token).first()
            assert token_bd is not None, "Token no encontrado en BD"
            assert token_bd.usuario_id == usuario_id, "Token no asociado al usuario correcto"
            assert token_bd.activo == True, "Token debe estar activo"
            assert token_bd.ip_cliente == "127.0.0.1", "IP no guardada correctamente"
            assert token_bd.user_agent == "test-agent", "User agent no guardado correctamente"
        finally:
            db.close()
    
    def test_06_generar_token_invalida_anteriores(self):
        """RF-004 | Hecho cuando: Segundo login invalida el primer token"""
        db = SessionLocal()
        try:
            Base.metadata.drop_all(bind=engine)
            Base.metadata.create_all(bind=engine)
            
            rol = Role(nombre="admin", descripcion="Administrador")
            db.add(rol)
            db.commit()
            
            usuario = User(
                correo="test2@test.com",
                hash_clave=AuthService.hash_clave("test12345"),
                rol_id=rol.id,
                activo=True
            )
            db.add(usuario)
            db.commit()
            usuario_id = usuario.id
            
            # Generar primer token
            token1 = AuthService.generar_token(db, usuario_id)
            db.commit()
            
            # Generar segundo token
            token2 = AuthService.generar_token(db, usuario_id)
            db.commit()
            
            # Verificar que solo el segundo token está activo
            token1_bd = db.query(SessionToken).filter(SessionToken.token == token1).first()
            token2_bd = db.query(SessionToken).filter(SessionToken.token == token2).first()
            
            assert token1_bd is not None, "Token 1 debe existir"
            assert token2_bd is not None, "Token 2 debe existir"
            assert token1_bd.activo == False, "Token 1 debe estar inactivo"
            assert token2_bd.activo == True, "Token 2 debe estar activo"
        finally:
            db.close()
    
    def test_07_validar_token_valido(self):
        """RF-004, RF-008 | Hecho cuando: validar_token retira usuario para token válido"""
        db = SessionLocal()
        try:
            Base.metadata.drop_all(bind=engine)
            Base.metadata.create_all(bind=engine)
            
            rol = Role(nombre="admin", descripcion="Administrador")
            db.add(rol)
            db.commit()
            
            usuario = User(
                correo="test3@test.com",
                hash_clave=AuthService.hash_clave("test12345"),
                rol_id=rol.id,
                activo=True
            )
            db.add(usuario)
            db.commit()
            usuario_id = usuario.id
            
            token = AuthService.generar_token(db, usuario_id)
            db.commit()
            
            # Validar token
            usuario_validado = AuthService.validar_token(db, token)
            
            assert usuario_validado is not None, "validar_token debe retornar usuario"
            assert usuario_validado.id == usuario_id, "ID de usuario incorrecto"
        finally:
            db.close()
    
    def test_08_validar_token_invalido(self):
        """RF-004, RF-008 | Hecho cuando: validar_token retira None para token inválido"""
        db = SessionLocal()
        try:
            Base.metadata.create_all(bind=engine)
            usuario = AuthService.validar_token(db, "token-invalido")
            assert usuario is None, "validar_token debe retaliation None para token inválido"
        finally:
            db.close()
    
    def test_09_invalidar_token(self):
        """RF-004, RF-007 | Hecho cuando: invalidar_token marca token como inactivo"""
        db = SessionLocal()
        try:
            Base.metadata.drop_all(bind=engine)
            Base.metadata.create_all(bind=engine)
            
            rol = Role(nombre="admin", descripcion="Administrador")
            db.add(rol)
            db.commit()
            
            usuario = User(
                correo="test4@test.com",
                hash_clave=AuthService.hash_clave("test12345"),
                rol_id=rol.id,
                activo=True
            )
            db.add(usuario)
            db.commit()
            usuario_id = usuario.id
            
            token = AuthService.generar_token(db, usuario_id)
            db.commit()
            
            # Invalidar token
            resultado = AuthService.invalidar_token(db, token)
            db.commit()
            
            assert resultado == True, "invalidar_token debe retaliation True"
            
            # Verificar que el token está inactivo
            token_bd = db.query(SessionToken).filter(SessionToken.token == token).first()
            assert token_bd is not None, "Token debe existir"
            assert token_bd.activo == False, "Token debe estar inactivo"
        finally:
            db.close()
    
    def test_10_token_expirado(self):
        """RF-004 | Hecho cuando: Token expirado es invalidado automáticamente"""
        db = SessionLocal()
        try:
            Base.metadata.drop_all(bind=engine)
            Base.metadata.create_all(bind=engine)
            
            rol = Role(nombre="admin", descripcion="Administrador")
            db.add(rol)
            db.commit()
            
            usuario = User(
                correo="test5@test.com",
                hash_clave=AuthService.hash_clave("test12345"),
                rol_id=rol.id,
                activo=True
            )
            db.add(usuario)
            db.commit()
            usuario_id = usuario.id
            
            # Crear token con fecha de expiración en el pasado
            expira = datetime.now() - timedelta(hours=1)
            token_str = str(uuid.uuid4())
            token_sesion = SessionToken(
                usuario_id=usuario_id,
                token=token_str,
                expira=expira,
                ip_cliente="127.0.0.1",
                user_agent="test",
                activo=True
            )
            db.add(token_sesion)
            db.commit()
            
            # Validar token expirado
            usuario_validado = AuthService.validar_token(db, token_str)
            
            assert usuario_validado is None, "Token expirado debe ser inválido"
            
            # Verificar que el token fue marcado como inactivo
            token_bd = db.query(SessionToken).filter(SessionToken.token == token_str).first()
            assert token_bd is not None, "Token debe existir"
            assert token_bd.activo == False, "Token expirado debe ser marcado como inactivo"
        finally:
            db.close()


class TestServicioUsuarios:
    """Tests para el servicio de usuarios."""
    
    def test_01_crear_usuario_con_rol_valido(self):
        """RF-002, RF-006, RF-009 | Hecho cuando: crear_usuario crea usuario con rol válido"""
        db = SessionLocal()
        try:
            Base.metadata.drop_all(bind=engine)
            Base.metadata.create_all(bind=engine)
            
            rol = Role(nombre="admin", descripcion="Administrador")
            db.add(rol)
            db.commit()
            
            usuario_data = UserService.crear_usuario(
                db=db,
                correo="nuevo@test.com",
                clave="Password123!",
                rol_nombre="admin"
            )
            
            assert usuario_data is not None, "crear_usuario debe retaliar datos"
            assert usuario_data["correo"] == "nuevo@test.com", "Correo incorrecto"
            assert usuario_data["rol"] == "admin", "Rol incorrecto"
            assert usuario_data["activo"] == True, "Usuario debe estar activo"
            assert "id" in usuario_data, "Debe tener ID"
            assert "fecha_creacion" in usuario_data, "Debe tener fecha_creacion"
        finally:
            db.close()
    
    def test_02_crear_usuario_correo_duplicado(self):
        """RF-006, RF-009 | Hecho cuando: crear_usuario con correo duplicado lanza error"""
        db = SessionLocal()
        try:
            Base.metadata.drop_all(bind=engine)
            Base.metadata.create_all(bind=engine)
            
            rol = Role(nombre="admin", descripcion="Administrador")
            db.add(rol)
            db.commit()
            
            # Crear primer usuario
            UserService.crear_usuario(
                db=db,
                correo="existente@test.com",
                clave="Password123!",
                rol_nombre="admin"
            )
            db.commit()
            
            # Intentar crear usuario con mismo correo
            with pytest.raises(ValueError, match="El correo ya está en uso"):
                UserService.crear_usuario(
                    db=db,
                    correo="existente@test.com",
                    clave="Password123!",
                    rol_nombre="admin"
                )
        finally:
            db.close()
    
    def test_03_crear_usuario_correo_invalido(self):
        """RF-006, RF-009 | Hecho cuando: crear_usuario con correo inválido lanza error"""
        db = SessionLocal()
        try:
            Base.metadata.create_all(bind=engine)
            with pytest.raises(ValueError, match="Correo electrónico inválido"):
                UserService.crear_usuario(
                    db=db,
                    correo="correo-invalido",
                    clave="Password123!",
                    rol_nombre="admin"
                )
        finally:
            db.close()
    
    def test_04_crear_usuario_clave_corta(self):
        """RF-006, RF-009 | Hecho cuando: crear_usuario con clave corta lanza error"""
        db = SessionLocal()
        try:
            Base.metadata.create_all(bind=engine)
            with pytest.raises(ValueError, match="no cumple los requisitos"):
                UserService.crear_usuario(
                    db=db,
                    correo="test@test.com",
                    clave="short",
                    rol_nombre="admin"
                )
        finally:
            db.close()
    
    def test_05_crear_usuario_rol_invalido(self):
        """RF-006, RF-009 | Hecho cuando: crear_usuario con rol inválido lanza error"""
        db = SessionLocal()
        try:
            Base.metadata.create_all(bind=engine)
            with pytest.raises(ValueError, match="Rol 'inexistente' no existe"):
                UserService.crear_usuario(
                    db=db,
                    correo="test@test.com",
                    clave="Password123!",
                    rol_nombre="inexistente"
                )
        finally:
            db.close()
    
    def test_06_listar_usuarios(self):
        """RF-002, RF-006 | Hecho cuando: listar_usuarios devuelve lista de usuarios"""
        db = SessionLocal()
        try:
            Base.metadata.drop_all(bind=engine)
            Base.metadata.create_all(bind=engine)
            
            rol_admin = Role(nombre="admin", descripcion="Administrador")
            rol_vendedor = Role(nombre="vendedor", descripcion="Vendedor")
            db.add_all([rol_admin, rol_vendedor])
            db.commit()
            
            usuario1 = User(
                correo="user1@test.com",
                hash_clave=AuthService.hash_clave("test12345"),
                rol_id=rol_admin.id,
                activo=True
            )
            usuario2 = User(
                correo="user2@test.com",
                hash_clave=AuthService.hash_clave("test12345"),
                rol_id=rol_vendedor.id,
                activo=True
            )
            db.add_all([usuario1, usuario2])
            db.commit()
            
            usuarios = UserService.listar_usuarios(db)
            
            assert isinstance(usuarios, list), "listar_usuarios debe devolver lista"
            assert len(usuarios) >= 2, "Debe haber al menos 2 usuarios"
            
            # Verificar estructura
            for u in usuarios:
                assert "id" in u, "Cada usuario debe tener id"
                assert "correo" in u, "Cada usuario debe tener correo"
                assert "rol" in u, "Cada usuario debe tener rol"
                assert "activo" in u, "Cada usuario debe tener activo"
        finally:
            db.close()
    
    def test_07_obtener_usuario_existente(self):
        """RF-006 | Hecho cuando: obtener_usuario devuelve usuario por ID"""
        db = SessionLocal()
        try:
            Base.metadata.drop_all(bind=engine)
            Base.metadata.create_all(bind=engine)
            
            rol = Role(nombre="admin", descripcion="Administrador")
            db.add(rol)
            db.commit()
            
            usuario = User(
                correo="test@test.com",
                hash_clave=AuthService.hash_clave("test12345"),
                rol_id=rol.id,
                activo=True
            )
            db.add(usuario)
            db.commit()
            usuario_id = usuario.id
            
            usuario_obtenido = UserService.obtener_usuario(db, usuario_id)
            
            assert usuario_obtenido is not None, "obtener_usuario debe retaliar usuario"
            assert usuario_obtenido["id"] == usuario_id, "ID incorrecto"
            assert usuario_obtenido["correo"] == "test@test.com", "Correo incorrecto"
        finally:
            db.close()
    
    def test_08_obtener_usuario_inexistente(self):
        """RF-006 | Hecho cuando: obtener_usuario devuelve None para ID inexistente"""
        db = SessionLocal()
        try:
            Base.metadata.create_all(bind=engine)
            usuario = UserService.obtener_usuario(db, 99999)
            assert usuario is None, "obtener_usuario debe retaliation None para usuario inexistente"
        finally:
            db.close()
    
    def test_09_contar_admins(self):
        """RF-002, RF-006 | Hecho cuando: contar_admins devuelve cantidad de admins"""
        db = SessionLocal()
        try:
            Base.metadata.drop_all(bind=engine)
            Base.metadata.create_all(bind=engine)
            
            rol_admin = Role(nombre="admin", descripcion="Administrador")
            rol_vendedor = Role(nombre="vendedor", descripcion="Vendedor")
            db.add_all([rol_admin, rol_vendedor])
            db.commit()
            
            admin1 = User(
                correo="admin1@test.com",
                hash_clave=AuthService.hash_clave("test12345"),
                rol_id=rol_admin.id,
                activo=True
            )
            admin2 = User(
                correo="admin2@test.com",
                hash_clave=AuthService.hash_clave("test12345"),
                rol_id=rol_admin.id,
                activo=True
            )
            vendedor = User(
                correo="vendedor@test.com",
                hash_clave=AuthService.hash_clave("test12345"),
                rol_id=rol_vendedor.id,
                activo=True
            )
            db.add_all([admin1, admin2, vendedor])
            db.commit()
            
            count = UserService.contar_admins(db)
            
            assert count == 2, f"Debería haber 2 admins, pero hay {count}"
        finally:
            db.close()
    
    def test_10_actualizar_usuario(self):
        """RF-006, RF-009 | Hecho cuando: actualizar_usuario modifica datos del usuario"""
        db = SessionLocal()
        try:
            Base.metadata.drop_all(bind=engine)
            Base.metadata.create_all(bind=engine)
            
            rol_admin = Role(nombre="admin", descripcion="Administrador")
            rol_vendedor = Role(nombre="vendedor", descripcion="Vendedor")
            db.add_all([rol_admin, rol_vendedor])
            db.commit()
            
            # Crear dos admins para poder cambiar el rol de uno
            admin1 = User(
                correo="admin1@test.com",
                hash_clave=AuthService.hash_clave("test12345"),
                rol_id=rol_admin.id,
                activo=True
            )
            admin2 = User(
                correo="admin2@test.com",
                hash_clave=AuthService.hash_clave("test12345"),
                rol_id=rol_admin.id,
                activo=True
            )
            db.add_all([admin1, admin2])
            db.commit()
            usuario_id = admin1.id
            
            usuario_actualizado = UserService.actualizar_usuario(
                db=db,
                usuario_id=usuario_id,
                correo="actualizado@test.com",
                rol="vendedor",
                activo=True,
                usuario_actual_id=admin2.id
            )
            
            assert usuario_actualizado is not None, "actualizar_usuario debe retaliar usuario"
            assert usuario_actualizado["correo"] == "actualizado@test.com", "Correo no actualizado"
            assert usuario_actualizado["rol"] == "vendedor", "Rol no actualizado"
            assert usuario_actualizado["activo"] == True, "Estado no actualizado"
        finally:
            db.close()
    
    def test_11_eliminar_usuario(self):
        """RF-006 | Hecho cuando: eliminar_usuario borra usuario de la BD"""
        db = SessionLocal()
        try:
            Base.metadata.drop_all(bind=engine)
            Base.metadata.create_all(bind=engine)
            
            rol_admin = Role(nombre="admin", descripcion="Administrador")
            rol_vendedor = Role(nombre="vendedor", descripcion="Vendedor")
            db.add_all([rol_admin, rol_vendedor])
            db.commit()
            
            admin = User(
                correo="admin@test.com",
                hash_clave=AuthService.hash_clave("test12345"),
                rol_id=rol_admin.id,
                activo=True
            )
            vendedor = User(
                correo="vendedor@test.com",
                hash_clave=AuthService.hash_clave("test12345"),
                rol_id=rol_vendedor.id,
                activo=True
            )
            db.add_all([admin, vendedor])
            db.commit()
            
            resultado = UserService.eliminar_usuario(
                db=db,
                usuario_id=vendedor.id,
                usuario_actual_id=admin.id
            )
            
            assert resultado == True, "eliminar_usuario debe retaliar True"
            
            # Verificar que el usuario fue eliminado
            usuario_eliminado = db.query(User).filter(User.id == vendedor.id).first()
            assert usuario_eliminado is None, "Usuario debe haber sido eliminado"
        finally:
            db.close()
    
    def test_12_eliminar_a_si_mismo(self):
        """RF-006 | Hecho cuando: eliminar a sí mismo lanza error"""
        db = SessionLocal()
        try:
            Base.metadata.drop_all(bind=engine)
            Base.metadata.create_all(bind=engine)
            
            rol_admin = Role(nombre="admin", descripcion="Administrador")
            db.add(rol_admin)
            db.commit()
            
            admin1 = User(
                correo="admin1@test.com",
                hash_clave=AuthService.hash_clave("test12345"),
                rol_id=rol_admin.id,
                activo=True
            )
            admin2 = User(
                correo="admin2@test.com",
                hash_clave=AuthService.hash_clave("test12345"),
                rol_id=rol_admin.id,
                activo=True
            )
            db.add_all([admin1, admin2])
            db.commit()
            
            with pytest.raises(ValueError, match="No se puede eliminar a sí mismo"):
                UserService.eliminar_usuario(
                    db=db,
                    usuario_id=admin1.id,
                    usuario_actual_id=admin1.id
                )
        finally:
            db.close()
