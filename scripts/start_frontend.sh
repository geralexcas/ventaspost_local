#!/bin/bash
# Script para iniciar el frontend de VentasPOS
# Uso: ./scripts/start_frontend.sh

echo "========================================"
echo "Iniciando Frontend de VentasPOS..."
echo "========================================"
echo ""

# Navegar al directorio raíz
cd "$(dirname "$0")/.."

# Verificar que el backend está disponible
echo "Verificando conexión con backend en http://localhost:8001..."
if ! curl -s http://localhost:8001/api/v1/health > /dev/null 2>&1; then
    echo "⚠️  Backend no está disponible en http://localhost:8001"
    echo "   Inicia primero el backend con: ./scripts/start_backend.sh"
    exit 1
fi

echo "✓ Backend está disponible!"
echo ""

# Añadir directorios al PYTHONPATH
export PYTHONPATH=./frontend:./backend:$PYTHONPATH

# Verificar si hay entorno virtual
echo "Verificando entorno virtual..."
if [ -d "backend/.venv" ]; then
    echo "Usando entorno virtual: backend/.venv"
    source backend/.venv/bin/activate
fi

# Verificar que flet está instalado
echo "Verificando dependencias..."
python -c "import flet" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "Error: Flet no instalado. Intentando instalar..."
    pip install flet
fi

# Iniciar la aplicación
echo ""
echo "Frontend listo!"
echo "Aplicación abrirá en tu navegador por defecto"
echo ""
echo "Presiona Ctrl+C para detener la aplicación..."
echo ""

# Iniciar Flet
if [ -d "backend/.venv" ]; then
    backend/.venv/bin/flet run frontend/main.py
else
    flet run frontend/main.py
fi
