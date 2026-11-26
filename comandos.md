# Comandos para Levantar la Aplicación VentasPOS

## Requisitos Previos

- Python 3.12+
- Entorno virtual creado en `backend/.venv`
- Todas las dependencias instaladas

## Iniciar el Backend

El backend es un servidor FastAPI que se ejecuta en el puerto 8001:

```bash
cd /home/geralexcas/ventaspos_local
source backend/.venv/bin/activate
uvicorn backend.app.main:app --host 0.0.0.0 --port 8001 --reload
```

O en segundo plano:

```bash
cd /home/geralexcas/ventaspos_local
source backend/.venv/bin/activate
uvicorn backend.app.main:app --host 0.0.0.0 --port 8001 --reload > /tmp/backend.log 2>&1 &
```

**Verificar que el backend esté funcionando:**
```bash
curl http://localhost:8001/api/v1/health
# Debería responder: {"status":"ok","version":"1.0.0"}
```

## Iniciar el Frontend

El frontend es una aplicación Flet que se ejecuta en el navegador:

```bash
cd /home/geralexcas/ventaspos_local
export PYTHONPATH=/home/geralexcas/ventaspos_local:$PYTHONPATH
export BACKEND_URL=http://localhost:8001
source backend/.venv/bin/activate
python -m frontend.main
```

O en segundo plano:

```bash
cd /home/geralexcas/ventaspos_local
PYTHONPATH=/home/geralexcas/ventaspos_local:$PYTHONPATH \
BACKEND_URL=http://localhost:8001 \
/backend/.venv/bin/python -m frontend.main > /tmp/frontend.log 2>&1 &
```

## Iniciar Todo el Sistema

Para iniciar ambos componentes (backend + frontend) de una vez:

```bash
#!/bin/bash

# Iniciar backend
cd /home/geralexcas/ventaspos_local
source backend/.venv/bin/activate
uvicorn backend.app.main:app --host 0.0.0.0 --port 8001 --reload > /tmp/backend.log 2>&1 &
BACKEND_PID=$!
echo "Backend iniciado (PID: $BACKEND_PID)"

# Esperar a que el backend esté listo
sleep 6
echo "Backend listo: $(curl -s http://localhost:8001/api/v1/health)"

# Iniciar frontend
PYTHONPATH=/home/geralexcas/ventaspos_local:$PYTHONPATH \
BACKEND_URL=http://localhost:8001 \
/home/geralexcas/ventaspos_local/backend/.venv/bin/python -m frontend.main > /tmp/frontend.log 2>&1 &
FRONTEND_PID=$!
echo "Frontend iniciado (PID: $FRONTEND_PID)"

echo "Aplicación VentasPOS en ejecución!"
echo "Backend: http://localhost:8001"
echo "Frontend: Abriendo en el navegador..."
```

## Detener la Aplicación

```bash
# Detener frontend
pkill -f "python -m frontend.main"

# Detener backend
pkill -f "uvicorn backend.app.main:app --host 0.0.0.0 --port 8001"
```

## Verificar Estado

**Backend:**
```bash
curl http://localhost:8001/api/v1/health
```

**Frontend:**
```bash
tail -f /tmp/frontend.log
```

## Credenciales de Prueba

- **Usuario:** `admin@ventaspos.local`
- **Contraseña:** `admin123`
- **Rol:** admin

## Endpoints del Backend

- **Health Check:** `GET /api/v1/health`
- **Login:** `POST /api/v1/login`
- **Documentación Swagger:** `http://localhost:8001/docs`

## Notas

1. El frontend se abre automáticamente en una pestaña del navegador
2. Los mensajes de error "Tubería rota" en el log del frontend son normales en Linux
3. Asegúrate de que el backend esté en ejecución antes de iniciar el frontend
4. El frontend usa la variable de entorno `BACKEND_URL` para conectarse al backend
