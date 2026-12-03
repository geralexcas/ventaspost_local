#!/bin/bash
# Script para iniciar el frontend de VentasPOS (PySide6)
# Uso: ./scripts/start_frontend.sh

set -e

echo "========================================"
echo "Iniciando Frontend de VentasPOS..."
echo "========================================"
echo ""

# Navegar al directorio raíz
cd "$(dirname "$0")/.."

# Verificar que el backend está disponible
echo "Verificando conexión con backend en http://127.0.0.1:8001..."
if ! curl -s http://127.0.0.1:8001/api/v1/health > /dev/null 2>&1; then
    echo "⚠️  Backend no está disponible en http://127.0.0.1:8001"
    echo "   Inicia primero el backend con: ./scripts/start_backend.sh"
    exit 1
fi

echo "✓ Backend está disponible!"
echo ""

# Verificar si hay entorno virtual
if [ -d "backend/.venv" ]; then
    echo "Usando entorno virtual: backend/.venv"
    source backend/.venv/bin/activate
fi

# Verificar que PySide6 está instalado
if ! python -c "import PySide6" 2>/dev/null; then
    echo "Error: PySide6 no está instalado."
    echo "Instálalo con: backend/.venv/bin/pip install -r frontend/requirements.txt"
    exit 1
fi

# El paquete frontend vive en la raíz del repositorio.
export PYTHONPATH="$PWD:$PYTHONPATH"
export BACKEND_URL="${BACKEND_URL:-http://127.0.0.1:8001}"

echo ""
echo "Frontend listo. Abriendo la ventana de VentasPOS..."
echo "Presiona Ctrl+C para detener la aplicación."
echo ""

exec python -m frontend.main
