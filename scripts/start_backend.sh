#!/bin/bash
# Script para iniciar el backend de VentasPOS
# Uso: ./scripts/start_backend.sh

echo "========================================"
echo "Iniciando Backend de VentasPOS..."
echo "========================================"
echo ""

# Navegar al directorio backend
cd "$(dirname "$0")/../backend"

# Verificar si hay entorno virtual
echo "Verificando entorno virtual..."
if [ -d ".venv" ]; then
    echo "Usando entorno virtual: .venv"
    source .venv/bin/activate
fi

# Verificar que las dependencias están instaladas
echo "Verificando dependencias..."
python -c "import fastapi; import uvicorn; import sqlalchemy" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "Error: Dependencias no instaladas. Intentando instalar..."
    pip install -r requirements.txt
fi

# Iniciar el servidor
echo ""
echo "Backend listo!"
echo "Servidor: http://localhost:8001"
echo "Documentación: http://localhost:8001/docs"
echo ""
echo "Presiona Ctrl+C para detener el servidor..."
echo ""

# Iniciar Uvicorn
if [ -d ".venv" ]; then
    .venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload
else
    python -m uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload
fi
