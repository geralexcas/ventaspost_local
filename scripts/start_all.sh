#!/bin/bash
# Script para iniciar la aplicación completa de VentasPOS (Backend + Frontend)
# Uso: ./scripts/start_all.sh

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="$ROOT/backend/.venv/bin/python"

echo "========================================"
echo "VentasPOS Local - Inicio Completo"
echo "========================================"
echo ""

# Opción 1: Iniciar backend y frontend en terminales separados
# Opción 2: Iniciar backend y frontend en segundo plano

read -p "¿Cómo deseas iniciar la aplicación? [1=Separados, 2=Segundo plano, 3=Solo Backend, 4=Solo Frontend]: " OPCION

echo ""

case $OPCION in
    1)
        echo "Iniciando backend en esta terminal..."
        echo "Luego abre otra terminal y ejecuta: ./scripts/start_frontend.sh"
        echo ""
        cd "$ROOT/backend"
        PYTHONPATH="$ROOT/backend:$ROOT" "$PY" -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8001 --reload
        ;;
    2)
        echo "Iniciando servicios en segundo plano..."
        
        # Navegar a directorio raíz
        cd "$ROOT"
        
        # Iniciar backend en segundo plano
        echo "[1/2] Iniciando backend..."
        cd "$ROOT/backend"
        PYTHONPATH="$ROOT/backend:$ROOT" "$PY" -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8001 --reload > /tmp/backend.log 2>&1 &
        BACKEND_PID=$!
        echo "   Backend PID: $BACKEND_PID"
        echo "   Log: /tmp/backend.log"
        
        # Esperar a que el backend esté listo
        echo "   Esperando que backend esté listo..."
        sleep 3
        
        # Verificar backend
        if curl -s http://localhost:8001/api/v1/health > /dev/null 2>&1; then
            echo "   ✓ Backend iniciado correctamente!"
        else
            echo "   ✗ Error al iniciar backend. Revisa /tmp/backend.log"
            kill $BACKEND_PID 2>/dev/null
            exit 1
        fi
        
        # Iniciar frontend en segundo plano
        echo "[2/2] Iniciando frontend..."
        cd "$ROOT"
        BACKEND_URL="http://localhost:8001" PYTHONPATH="$ROOT/frontend:$ROOT/backend" "$ROOT/backend/.venv/bin/flet" run frontend/main.py > /tmp/frontend.log 2>&1 &
        FRONTEND_PID=$!
        echo "   Frontend PID: $FRONTEND_PID"
        echo "   Log: /tmp/frontend.log"
        
        echo ""
        echo "========================================"
        echo "✓ Aplicación VentasPOS iniciada!"
        echo "========================================"
        echo "Backend:  http://localhost:8001"
        echo "API Docs: http://localhost:8001/docs"
        echo "Frontend: Se abrirá automáticamente en tu navegador"
        echo ""
        echo "Para detener la aplicación:"
        echo "  kill $BACKEND_PID $FRONTEND_PID"
        echo ""
        echo "Presiona cualquier tecla para continuar..."
        read -n 1 -s
        ;;
    3)
        echo "Iniciando solo el backend..."
        cd "$ROOT/backend"
        PYTHONPATH="$ROOT/backend:$ROOT" "$PY" -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8001 --reload
        ;;
    4)
        echo "Iniciando solo el frontend..."
        echo "Asegúrate de que el backend esté corriendo en http://localhost:8001"
        echo ""
        cd "$ROOT"
        BACKEND_URL="http://localhost:8001" PYTHONPATH="$ROOT/frontend:$ROOT/backend" "$ROOT/backend/.venv/bin/flet" run frontend/main.py
        ;;
    *)
        echo "Opción no válida. Usando opción 2 (segundo plano)..."
        echo ""
        cd "$ROOT"
        
        # Iniciar backend en segundo plano
        echo "[1/2] Iniciando backend..."
        cd "$ROOT/backend"
        PYTHONPATH="$ROOT/backend:$ROOT" "$PY" -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8001 --reload > /tmp/backend.log 2>&1 &
        BACKEND_PID=$!
        echo "   Backend PID: $BACKEND_PID"
        
        # Esperar
        sleep 3
        
        if curl -s http://localhost:8001/api/v1/health > /dev/null 2>&1; then
            echo "   ✓ Backend listo!"
        else
            echo "   ✗ Error en backend"
            kill $BACKEND_PID 2>/dev/null
            exit 1
        fi
        
        # Iniciar frontend
        echo "[2/2] Iniciando frontend..."
        cd "$ROOT"
        BACKEND_URL="http://localhost:8001" PYTHONPATH="$ROOT/frontend:$ROOT/backend" "$ROOT/backend/.venv/bin/flet" run frontend/main.py > /tmp/frontend.log 2>&1 &
        FRONTEND_PID=$!
        echo "   Frontend PID: $FRONTEND_PID"
        
        echo ""
        echo "✓ VentasPOS iniciada en segundo plano!"
        echo "Backend: http://localhost:8001"
        echo "Frontend: Se abrirá en tu navegador"
        echo ""
        echo "Para detener: kill $BACKEND_PID $FRONTEND_PID"
        ;;
esac
