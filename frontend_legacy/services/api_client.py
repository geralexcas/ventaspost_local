"""
Cliente de API para VentasPOS Frontend.
Implementa llamadas HTTP a los endpoints del backend.
RF-001, RF-004, RF-006, RF-007, RF-008
"""

import httpx
import os
from typing import Optional, Dict, Any, List
import json


class ApiClient:
    """
    Cliente HTTP para comunicarse con el backend de VentasPOS.
    
    Atributos:
        BASE_URL: URL base del backend (configurable desde entorno)
        client: Cliente HTTP reutilizable
    """
    
    def __init__(self, base_url: str = None):
        """
        Inicializa el cliente de API.
        
        Args:
            base_url: URL base del backend. Si no se proporciona, usa la variable
                     de entorno BACKEND_URL o http://localhost:8001
        """
        self.BASE_URL = base_url or os.getenv("BACKEND_URL", "http://localhost:8001")
        self.client = httpx.Client(base_url=self.BASE_URL, timeout=30.0)
    
    def _handle_error(self, response: httpx.Response):
        """
        Maneja errores de respuesta HTTP.
        
        Args:
            response: Respuesta HTTP del servidor
            
        Raises:
            Exception: Con mensaje de error del servidor o status code
        """
        if response.is_success:
            return
        
        error_msg = f"Error {response.status_code}: {response.text}"
        raise Exception(error_msg)
    
    def login(self, correo: str, clave: str) -> Dict[str, Any]:
        """
        Autentica un usuario y obtiene token.
        RF-001: Autenticación de usuarios
        
        Args:
            correo: Correo electrónico del usuario
            clave: Contraseña del usuario
            
        Returns:
            Dict con token y datos del usuario
            
        Raises:
            Exception: Si las credenciales son inválidas o hay error de red
        """
        response = self.client.post(
            "/api/v1/login",
            json={"correo": correo, "clave": clave}
        )
        self._handle_error(response)
        return response.json()
    
    def logout(self, token: str) -> Dict[str, Any]:
        """
        Cierra la sesión del usuario.
        RF-004, RF-007: Cierre de sesión
        
        Args:
            token: Token de sesión a invalidar
            
        Returns:
            Dict con mensaje de éxito
            
        Raises:
            Exception: Si hay error de red
        """
        response = self.client.post(
            "/api/v1/logout",
            headers={"Authorization": f"Bearer {token}"}
        )
        self._handle_error(response)
        return response.json()
    
    def get_me(self, token: str) -> Optional[Dict[str, Any]]:
        """
        Obtiene datos del usuario autenticado.
        RF-008: Obtener información del usuario
        
        Args:
            token: Token de sesión
            
        Returns:
            Dict con datos del usuario o None si falla
            
        Raises:
            Exception: Si el token es inválido o hay error de red
        """
        response = self.client.get(
            "/api/v1/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        if response.status_code == 401:
            return None
        
        self._handle_error(response)
        return response.json()
    
    def listar_usuarios(self, token: str) -> List[Dict[str, Any]]:
        """
        Lista todos los usuarios.
        RF-002, RF-006: Gestión de usuarios (solo admin)
        
        Args:
            token: Token de sesión (debe ser admin)
            
        Returns:
            Lista de usuarios
            
        Raises:
            Exception: Si no hay permiso o error de red
        """
        response = self.client.get(
            "/api/v1/users",
            headers={"Authorization": f"Bearer {token}"}
        )
        self._handle_error(response)
        return response.json()
    
    def crear_usuario(self, token: str, correo: str, clave: str, rol: str) -> Dict[str, Any]:
        """
        Crea un nuevo usuario.
        RF-002, RF-006, RF-009: Creación de usuarios (solo admin)
        
        Args:
            token: Token de sesión (debe ser admin)
            correo: Correo del nuevo usuario
            clave: Contraseña del nuevo usuario
            rol: Rol del nuevo usuario (admin o vendedor)
            
        Returns:
            Dict con datos del usuario creado
            
        Raises:
            Exception: Si no hay permiso, datos inválidos o error de red
        """
        response = self.client.post(
            "/api/v1/users",
            json={"correo": correo, "clave": clave, "rol_nombre": rol},
            headers={"Authorization": f"Bearer {token}"}
        )
        self._handle_error(response)
        return response.json()
    
    def eliminar_usuario(self, token: str, user_id: int) -> bool:
        """
        Elimina un usuario.
        RF-006: Eliminación de usuarios (solo admin)
        
        Args:
            token: Token de sesión (debe ser admin)
            usuario_id: ID del usuario a eliminar
            
        Returns:
            True si la eliminación fue exitosa
            
        Raises:
            Exception: Si no hay permiso o error de red
        """
        response = self.client.delete(
            f"/api/v1/users/{user_id}",
            headers={"Authorization": f"Bearer {token}"}
        )
        self._handle_error(response)
        return response.status_code == 200
    
    def close(self):
        """Cierra el cliente HTTP."""
        self.client.close()

    # ----- Métodos de Proveedores (Spec 003, Fase 5) -----

    def listar_proveedores(self, token: str, activo: bool = None, nombre: str = None,
                           nit: str = None) -> Dict[str, Any]:
        """
        Lista proveedores.
        RF-010: GET /api/v1/proveedores (admin).
        
        Args:
            token: Token de sesión (admin).
            activo: Filtrar por estado activo.
            nombre: Filtrar por nombre (búsqueda parcial).
            nit: Filtrar por NIT (exacto, sobre la forma normalizada).
            
        Returns:
            Lista de proveedores.
        """
        params: Dict[str, Any] = {}
        if activo is not None:
            params["activo"] = activo
        if nombre:
            params["nombre"] = nombre
        if nit:
            params["nit"] = nit
        response = self.client.get(
            "/api/v1/proveedores",
            params=params,
            headers={"Authorization": f"Bearer {token}"}
        )
        self._handle_error(response)
        return response.json()

    def crear_proveedor(self, token: str, nombre: str, contacto: str = None,
                        telefono: str = None, email: str = None,
                        direccion: str = None, condiciones_pago: str = None,
                        nit: str = None, cuenta_bancaria: str = None) -> Dict[str, Any]:
        """
        Crea un nuevo proveedor (solo admin).
        RF-010: POST /api/v1/proveedores.
        
        Args:
            token: Token de sesión (admin).
            nombre: Nombre del proveedor (obligatorio).
            contacto: Persona de contacto (opcional).
            telefono: Teléfono (opcional).
            email: Correo electrónico (opcional).
            direccion: Dirección (opcional).
            condiciones_pago: Condiciones de pago (opcional).
            nit: NIT del proveedor (opcional, RF-061).
            cuenta_bancaria: Cuenta bancaria o IBAN (opcional, RF-061).
            
        Returns:
            Datos del proveedor creado.
        """
        datos: Dict[str, Any] = {"nombre": nombre}
        if contacto is not None:
            datos["contacto"] = contacto
        if telefono is not None:
            datos["telefono"] = telefono
        if email is not None:
            datos["email"] = email
        if direccion is not None:
            datos["direccion"] = direccion
        if condiciones_pago is not None:
            datos["condiciones_pago"] = condiciones_pago
        if nit is not None:
            datos["nit"] = nit
        if cuenta_bancaria is not None:
            datos["cuenta_bancaria"] = cuenta_bancaria
        response = self.client.post(
            "/api/v1/proveedores",
            json=datos,
            headers={"Authorization": f"Bearer {token}"}
        )
        self._handle_error(response)
        return response.json()

    def obtener_proveedor(self, token: str, proveedor_id: int) -> Dict[str, Any]:
        """
        Obtiene un proveedor por ID (solo admin).
        RF-010: GET /api/v1/proveedores/{id}.
        """
        response = self.client.get(
            f"/api/v1/proveedores/{proveedor_id}",
            headers={"Authorization": f"Bearer {token}"}
        )
        self._handle_error(response)
        return response.json()

    def actualizar_proveedor(self, token: str, proveedor_id: int, nombre: str = None,
                             contacto: str = None, telefono: str = None,
                             email: str = None, direccion: str = None,
                             condiciones_pago: str = None, activo: bool = None,
                             nit: str = None, cuenta_bancaria: str = None) -> Dict[str, Any]:
        """
        Actualiza un proveedor (solo admin).
        RF-010: PUT /api/v1/proveedores/{id}.
        
        Args:
            token: Token de sesión (admin).
            proveedor_id: ID del proveedor a actualizar.
            nombre: Nuevo nombre (opcional).
            contacto: Nueva persona de contacto (opcional).
            telefono: Nuevo teléfono (opcional).
            email: Nuevo email (opcional).
            direccion: Nueva dirección (opcional).
            condiciones_pago: nuevas condiciones de pago (opcional).
            activo: Nuevo estado activo/inactivo (opcional).
            nit: Nuevo NIT (opcional). Cadena vacía lo borra (RF-062).
            cuenta_bancaria: Nueva cuenta bancaria (opcional). Cadena vacía la borra (RF-062).
            
        Returns:
            Datos del proveedor actualizado.
        """
        datos: Dict[str, Any] = {}
        if nombre is not None:
            datos["nombre"] = nombre
        if contacto is not None:
            datos["contacto"] = contacto
        if telefono is not None:
            datos["telefono"] = telefono
        if email is not None:
            datos["email"] = email
        if direccion is not None:
            datos["direccion"] = direccion
        if condiciones_pago is not None:
            datos["condiciones_pago"] = condiciones_pago
        if nit is not None:
            datos["nit"] = nit
        if cuenta_bancaria is not None:
            datos["cuenta_bancaria"] = cuenta_bancaria
        if activo is not None:
            datos["activo"] = activo
        response = self.client.put(
            f"/api/v1/proveedores/{proveedor_id}",
            json=datos,
            headers={"Authorization": f"Bearer {token}"}
        )
        self._handle_error(response)
        return response.json()

    def eliminar_proveedor(self, token: str, proveedor_id: int) -> Dict[str, Any]:
        """
        Elimina un proveedor (solo admin).
        RF-010: DELETE /api/v1/proveedores/{id}.
        Restricción: No se puede eliminar si tiene artículos asociados.
        
        Args:
            token: Token de sesión (admin).
            proveedor_id: ID del proveedor a eliminar.
            
        Returns:
            Mensaje de éxito.
        """
        response = self.client.delete(
            f"/api/v1/proveedores/{proveedor_id}",
            headers={"Authorization": f"Bearer {token}"}
        )
        self._handle_error(response)
        return response.json()

# ----- Métodos de Clientes (Spec 003, Fase 5) -----

    def listar_clientes(self, token: str, activo: bool = None, nombre: str = None) -> Dict[str, Any]:
        """
        Lista clientes.
        RF-011: GET /api/v1/clientes (admin y vendedor).
        
        Args:
            token: Token de sesión (admin o vendedor).
            activo: Filtrar por estado activo.
            nombre: Filtrar por nombre (búsqueda parcial).
            
        Returns:
            Lista de clientes.
        """
        params: Dict[str, Any] = {}
        if activo is not None:
            params["activo"] = activo
        if nombre:
            params["nombre"] = nombre
        response = self.client.get(
            "/api/v1/clientes",
            params=params,
            headers={"Authorization": f"Bearer {token}"}
        )
        self._handle_error(response)
        return response.json()

    def crear_cliente(self, token: str, nombre: str, contacto: str = None,
                      telefono: str = None, email: str = None,
                      direccion: str = None, limite_credito: float = 0.0) -> Dict[str, Any]:
        """
        Crea un nuevo cliente (solo admin).
        RF-011: POST /api/v1/clientes.
        
        Args:
            token: Token de sesión (admin).
            nombre: Nombre del cliente (obligatorio).
            contacto: Persona de contacto (opcional).
            telefono: Teléfono (opcional).
            email: Correo electrónico (opcional).
            direccion: Dirección (opcional).
            limite_credito: Límite de crédito (opcional, default 0.0).
            
        Returns:
            Datos del cliente creado.
        """
        datos: Dict[str, Any] = {"nombre": nombre, "limite_credito": limite_credito}
        if contacto is not None:
            datos["contacto"] = contacto
        if telefono is not None:
            datos["telefono"] = telefono
        if email is not None:
            datos["email"] = email
        if direccion is not None:
            datos["direccion"] = direccion
        response = self.client.post(
            "/api/v1/clientes",
            json=datos,
            headers={"Authorization": f"Bearer {token}"}
        )
        self._handle_error(response)
        return response.json()

    def obtener_cliente(self, token: str, cliente_id: int) -> Dict[str, Any]:
        """
        Obtiene un cliente por ID (admin y vendedor).
        RF-011: GET /api/v1/clientes/{id}.
        """
        response = self.client.get(
            f"/api/v1/clientes/{cliente_id}",
            headers={"Authorization": f"Bearer {token}"}
        )
        self._handle_error(response)
        return response.json()

    def actualizar_cliente(self, token: str, cliente_id: int, nombre: str = None,
                           contacto: str = None, telefono: str = None,
                           email: str = None, direccion: str = None,
                           limite_credito: float = None, activo: bool = None) -> Dict[str, Any]:
        """
        Actualiza un cliente (solo admin).
        RF-011: PUT /api/v1/clientes/{id}.
        
        Args:
            token: Token de sesión (admin).
            cliente_id: ID del cliente a actualizar.
            nombre: Nuevo nombre (opcional).
            contacto: Nueva persona de contacto (opcional).
            telefono: Nuevo teléfono (opcional).
            email: Nuevo email (opcional).
            direccion: Nueva dirección (opcional).
            limite_credito: Nuevo límite de crédito (opcional).
            activo: Nuevo estado activo/inactivo (opcional).
            
        Returns:
            Datos del cliente actualizado.
        """
        datos: Dict[str, Any] = {}
        if nombre is not None:
            datos["nombre"] = nombre
        if contacto is not None:
            datos["contacto"] = contacto
        if telefono is not None:
            datos["telefono"] = telefono
        if email is not None:
            datos["email"] = email
        if direccion is not None:
            datos["direccion"] = direccion
        if limite_credito is not None:
            datos["limite_credito"] = limite_credito
        if activo is not None:
            datos["activo"] = activo
        response = self.client.put(
            f"/api/v1/clientes/{cliente_id}",
            json=datos,
            headers={"Authorization": f"Bearer {token}"}
        )
        self._handle_error(response)
        return response.json()

    def eliminar_cliente(self, token: str, cliente_id: int) -> Dict[str, Any]:
        """
        Elimina un cliente (solo admin).
        RF-011: DELETE /api/v1/clientes/{id}.
        
        Args:
            token: Token de sesión (admin).
            cliente_id: ID del cliente a eliminar.
            
        Returns:
            Mensaje de éxito.
        """
        response = self.client.delete(
            f"/api/v1/clientes/{cliente_id}",
            headers={"Authorization": f"Bearer {token}"}
        )
        self._handle_error(response)
        return response.json()

# ----- Métodos de artículos e inventario (Spec 002, Fase 9 / T22) -----

    def listar_articulos(self, token: str, **filtros) -> Dict[str, Any]:
        """
        Lista artículos con paginación y filtros.
        RF-011: GET /api/v1/articles (admin y vendedor).
        """
        response = self.client.get(
            "/api/v1/articles",
            params=filtros,
            headers={"Authorization": f"Bearer {token}"}
        )
        self._handle_error(response)
        return response.json()

    def crear_articulo(self, token: str, datos: Dict[str, Any]) -> Dict[str, Any]:
        """
        Crea un artículo nuevo (solo admin).
        RF-010: POST /api/v1/articles.
        """
        response = self.client.post(
            "/api/v1/articles",
            json=datos,
            headers={"Authorization": f"Bearer {token}"}
        )
        self._handle_error(response)
        return response.json()

    def listar_seriales(self, token: str, article_id: int,
                        status: Optional[str] = None) -> Dict[str, Any]:
        """
        Lista los números de serie de un artículo (admin y vendedor).
        RF-021: GET /api/v1/articles/{id}/serials.
        """
        params: Dict[str, Any] = {}
        if status:
            params["status"] = status
        response = self.client.get(
            f"/api/v1/articles/{article_id}/serials",
            params=params,
            headers={"Authorization": f"Bearer {token}"}
        )
        self._handle_error(response)
        return response.json()

    def agregar_seriales(self, token: str, article_id: int,
                         seriales: List[str]) -> Dict[str, Any]:
        """
        Agrega seriales a un artículo rastreable (solo admin).
        RF-021: POST /api/v1/articles/{id}/serials.
        """
        response = self.client.post(
            f"/api/v1/articles/{article_id}/serials",
            json={"serial_numbers": seriales},
            headers={"Authorization": f"Bearer {token}"}
        )
        self._handle_error(response)
        return response.json()

    def retirar_serial(self, token: str, serial_id: int) -> Dict[str, Any]:
        """
        Retira un serial en estado in_stock (solo admin).
        RF-021: DELETE /api/v1/serials/{serial_id}.
        """
        response = self.client.delete(
            f"/api/v1/serials/{serial_id}",
            headers={"Authorization": f"Bearer {token}"}
        )
        self._handle_error(response)
        return response.json()

    def obtener_articulo(self, token: str, article_id: int) -> Dict[str, Any]:
        """
        Obtiene un artículo por ID.
        RF-010: GET /api/v1/articles/{id}.
        """
        response = self.client.get(
            f"/api/v1/articles/{article_id}",
            headers={"Authorization": f"Bearer {token}"}
        )
        self._handle_error(response)
        return response.json()

    def actualizar_articulo(self, token: str, article_id: int, datos: Dict[str, Any]) -> Dict[str, Any]:
        """
        Actualiza campos mutables de un artículo (solo admin).
        RF-010: PUT /api/v1/articles/{id}.
        """
        response = self.client.put(
            f"/api/v1/articles/{article_id}",
            json=datos,
            headers={"Authorization": f"Bearer {token}"}
        )
        self._handle_error(response)
        return response.json()

    def eliminar_articulo(self, token: str, article_id: int, forzar_fisico: bool = False) -> Dict[str, Any]:
        """
        Elimina un artículo (solo admin).
        RF-010: DELETE /api/v1/articles/{id}.
        """
        response = self.client.delete(
            f"/api/v1/articles/{article_id}",
            params={"forzar_fisico": forzar_fisico},
            headers={"Authorization": f"Bearer {token}"}
        )
        self._handle_error(response)
        return response.json()

    def ajustar_inventario(
        self, token: str, article_id: int,
        purchase_cost: str, quantity: str, reference: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Ajusta inventario con promedio ponderado (solo admin).
        RF-012: POST /api/v1/articles/{id}/adjust-inventory.
        """
        datos: Dict[str, Any] = {"purchase_cost": purchase_cost, "quantity": quantity}
        if reference:
            datos["reference"] = reference
        response = self.client.post(
            f"/api/v1/articles/{article_id}/adjust-inventory",
            json=datos,
            headers={"Authorization": f"Bearer {token}"}
        )
        self._handle_error(response)
        return response.json()

    def movimientos_articulo(
        self, token: str, article_id: int,
        page: int = 1, per_page: int = 50
    ) -> Dict[str, Any]:
        """
        Lista los movimientos de un artículo.
        RF-014: GET /api/v1/articles/{id}/movements.
        """
        response = self.client.get(
            f"/api/v1/articles/{article_id}/movements",
            params={"page": page, "per_page": per_page},
            headers={"Authorization": f"Bearer {token}"}
        )
        self._handle_error(response)
        return response.json()

    def listar_movimientos(self, token: str, **filtros) -> Dict[str, Any]:
        """
        Lista todos los movimientos de inventario (solo admin).
        RF-014: GET /api/v1/inventory-movements.
        """
        response = self.client.get(
            "/api/v1/inventory-movements",
            params=filtros,
            headers={"Authorization": f"Bearer {token}"}
        )
        self._handle_error(response)
        return response.json()

    def alertas_stock(
        self, token: str, category: Optional[str] = None,
        page: int = 1, per_page: int = 50
    ) -> Dict[str, Any]:
        """
        Lista artículos activos con stock <= stock_minimo.
        RF-013: GET /api/v1/articles/stock-alerts (admin y vendedor).
        """
        params: Dict[str, Any] = {"page": page, "per_page": per_page}
        if category:
            params["category"] = category
        response = self.client.get(
            "/api/v1/articles/stock-alerts",
            params=params,
            headers={"Authorization": f"Bearer {token}"}
        )
        self._handle_error(response)
        return response.json()

    def estadisticas(self, token: str) -> Dict[str, Any]:
        """
        Obtiene estadísticas de inventario.
        RF-017: GET /api/v1/articles/statistics (admin y vendedor).
        """
        response = self.client.get(
            "/api/v1/articles/statistics",
            headers={"Authorization": f"Bearer {token}"}
        )
        self._handle_error(response)
        return response.json()

    def buscar_por_barras(self, token: str, barcode: str) -> Dict[str, Any]:
        """
        Busca un artículo por código de barras EAN-13.
        RF-015: GET /api/v1/articles/search-by-barcode/{codigo_barras}.
        """
        response = self.client.get(
            f"/api/v1/articles/search-by-barcode/{barcode}",
            headers={"Authorization": f"Bearer {token}"}
        )
        self._handle_error(response)
        return response.json()

    def generar_codigo_barras(self, token: str) -> Dict[str, Any]:
        """
        Genera un código de barras EAN-13 aleatorio único (solo admin).
        RF-015: POST /api/v1/articles/generate-barcode.
        """
        response = self.client.post(
            "/api/v1/articles/generate-barcode",
            headers={"Authorization": f"Bearer {token}"}
        )
        self._handle_error(response)
        return response.json()
    
    def _cabeceras(self, token: str) -> Dict[str, str]:
        return {"Authorization": f"Bearer {token}"}

    def listar_clientes_venta(self, token: str) -> Dict[str, Any]:
        """Lista clientes activos para el selector de la venta (RF-079)."""
        response = self.client.get("/api/v1/clientes", headers=self._cabeceras(token))
        self._handle_error(response)
        return response.json()

    def buscar_articulo_venta(self, token: str, termino: str) -> Dict[str, Any]:
        """
        Busca un artículo para el recibo (RF-073). Un EAN-13 usa la búsqueda por código de
        barras; cualquier otro texto busca por nombre (parcial) con el filtro `name`.
        """
        if termino.isdigit() and len(termino) == 13:
            response = self.client.get(
                f"/api/v1/articles/search-by-barcode/{termino}",
                headers=self._cabeceras(token),
            )
        else:
            response = self.client.get(
                "/api/v1/articles",
                params={"name": termino},
                headers=self._cabeceras(token),
            )
        self._handle_error(response)
        return response.json()

    def crear_venta(self, token: str, datos: Dict[str, Any]) -> Dict[str, Any]:
        """Emite un recibo de venta (RF-072). La UI envía datos; el backend calcula los importes."""
        response = self.client.post("/api/v1/sales", json=datos, headers=self._cabeceras(token))
        self._handle_error(response)
        return response.json()

    def listar_ventas(self, token: str, **filtros) -> Dict[str, Any]:
        """Lista recibos con filtros status, customer_id, date_from y date_to (RF-079)."""
        params = {k: v for k, v in filtros.items() if v is not None}
        response = self.client.get("/api/v1/sales", params=params, headers=self._cabeceras(token))
        self._handle_error(response)
        return response.json()

    def obtener_venta(self, token: str, venta_id: int) -> Dict[str, Any]:
        """Obtiene un recibo con sus líneas y cobros (RF-079)."""
        response = self.client.get(f"/api/v1/sales/{venta_id}", headers=self._cabeceras(token))
        self._handle_error(response)
        return response.json()

    def cancelar_venta(self, token: str, venta_id: int) -> Dict[str, Any]:
        """Anula un recibo (RF-077)."""
        response = self.client.post(f"/api/v1/sales/{venta_id}/cancel", headers=self._cabeceras(token))
        self._handle_error(response)
        return response.json()

    def registrar_abono(self, token: str, cliente_id: int, amount: str, method: str) -> Dict[str, Any]:
        """Registra un abono al saldo del cliente (RF-075)."""
        response = self.client.post(
            f"/api/v1/clientes/{cliente_id}/abonos",
            json={"amount": amount, "method": method},
            headers=self._cabeceras(token),
        )
        self._handle_error(response)
        return response.json()

    def consultar_saldo(self, token: str, cliente_id: int) -> Dict[str, Any]:
        """Consulta el saldo pendiente y los recibos con crédito del cliente (RF-075)."""
        response = self.client.get(f"/api/v1/clientes/{cliente_id}/saldo", headers=self._cabeceras(token))
        self._handle_error(response)
        return response.json()

    def cambiar_taxable(self, token: str, article_id: int, taxable: bool) -> Dict[str, Any]:
        """Cambia el indicador de IVA de un artículo (RF-071, admin y vendedor)."""
        response = self.client.put(
            f"/api/v1/articles/{article_id}/taxable",
            json={"taxable": taxable},
            headers=self._cabeceras(token),
        )
        self._handle_error(response)
        return response.json()

    def obtener_tasa_iva(self, token: str) -> Dict[str, Any]:
        """Lee la tasa de IVA vigente (RF-070)."""
        response = self.client.get("/api/v1/settings/tax-rate", headers=self._cabeceras(token))
        self._handle_error(response)
        return response.json()

    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
