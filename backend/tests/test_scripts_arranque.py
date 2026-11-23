"""
Tests de los nombres de los scripts de arranque.
Spec 004: RF-019
"""

import pathlib

import pytest


RAIZ = pathlib.Path(__file__).resolve().parents[2]
SCRIPTS = RAIZ / "scripts"

NOMBRES_NUEVOS = ["start_all.sh", "start_backend.sh", "start_frontend.sh"]
NOMBRES_ANTIGUOS = ["iniciar_todo.sh", "iniciar_backend.sh", "iniciar_frontend.sh"]


@pytest.mark.parametrize("nombre", NOMBRES_NUEVOS)
def test_script_con_nombre_nuevo_existe(nombre):
    assert (SCRIPTS / nombre).is_file(), f"Falta scripts/{nombre}"


@pytest.mark.parametrize("nombre", NOMBRES_ANTIGUOS)
def test_script_con_nombre_antiguo_no_existe(nombre):
    assert not (SCRIPTS / nombre).exists(), f"scripts/{nombre} debe renombrarse (RF-019)"
