"""Mantenedor de cargos: crear, editar y desactivar; permisos, validaciones y bitácora."""
from datetime import date

import pytest
from django.test import Client
from django.urls import reverse

from nucleo.models import Cargo, EventoAuditoria
from nucleo.servicios import mantenedor
from nucleo.servicios.errores import ErrorDeNegocio, PermisoDenegado
from pruebas.ayudas import cargo, persona, tarea, usuario_con_rol

pytestmark = pytest.mark.django_db
HOY = date(2026, 12, 4)
NUEVO = "Analista de Control de Procesos Productivos e Inventarios"


@pytest.fixture(autouse=True)
def reloj(monkeypatch):
    monkeypatch.setattr("nucleo.servicios.reloj.hoy", lambda: HOY)


@pytest.fixture
def mundo():
    jefa, ger, cont = cargo("Jefa de Control"), cargo("Gerente AyF"), cargo("Contador")
    return {"jefa_cargo": jefa, "cont": cont,
            "ger": usuario_con_rol("ger", "GERENTE", persona("Gerente", ger)), "admin": usuario_con_rol("admin", "ADMIN_SISTEMA"),
            "jefa": usuario_con_rol("jefa", "JEFATURA", persona("Jefa", jefa)), "lectura": usuario_con_rol("lectura", "LECTURA")}


def test_el_gerente_crea_un_cargo_y_queda_en_la_bitacora(mundo):
    c = mantenedor.crear_cargo(mundo["ger"], "  Analista   de Costos ", horas_mes_max=120, orden=6)
    assert c.nombre == "Analista de Costos" and c.horas_mes_max == 120 and c.orden == 6 and not c.es_externo
    assert EventoAuditoria.objects.filter(accion="cargo.creado", entidad_id=str(c.pk)).exists()


def test_el_administrador_tambien_crea_cargos(mundo):
    assert mantenedor.crear_cargo(mundo["admin"], "Bodega Norte", es_externo=True).es_externo


@pytest.mark.parametrize("quien", ["jefa", "lectura"])
def test_solo_gerente_y_administrador_gestionan_cargos(mundo, quien):
    with pytest.raises(PermisoDenegado):
        mantenedor.crear_cargo(mundo[quien], "Otro cargo")
    assert not Cargo.objects.filter(nombre="Otro cargo").exists()


@pytest.mark.parametrize("nombre,horas,orden", [("", None, None), ("contador", None, None), ("X" * 81, None, None), ("Ok", 0, None), ("Ok", 301, None), ("Ok", None, 0)])
def test_validaciones_al_crear(mundo, nombre, horas, orden):
    with pytest.raises(ErrorDeNegocio):
        mantenedor.crear_cargo(mundo["ger"], nombre, horas_mes_max=horas, orden=orden)


def test_renombrar_y_desactivar_un_cargo_sin_uso(mundo):
    c = mantenedor.crear_cargo(mundo["ger"], "Cargo temporal")
    mantenedor.editar_cargo(mundo["ger"], c, "Cargo de apoyo", False, None, 7, activo=False)
    c.refresh_from_db()
    assert c.nombre == "Cargo de apoyo" and not c.activo and c.orden == 7
    assert EventoAuditoria.objects.filter(accion="cargo.editado", entidad_id=str(c.pk)).exists()


def test_no_se_desactiva_un_cargo_con_tareas_o_personas(mundo):
    tarea("01-PRU.01.001", mundo["cont"], "SEMANAL", dia_semana=4)
    with pytest.raises(ErrorDeNegocio, match="tareas activas"):
        mantenedor.editar_cargo(mundo["ger"], mundo["cont"], "Contador", False, activo=False)
    otro = mantenedor.crear_cargo(mundo["ger"], "Con persona")
    persona("Persona de ejemplo", otro)
    with pytest.raises(ErrorDeNegocio, match="personas vigentes"):
        mantenedor.editar_cargo(mundo["ger"], otro, "Con persona", False, activo=False)
    with pytest.raises(ErrorDeNegocio, match="externo"):
        mantenedor.editar_cargo(mundo["ger"], otro, "Con persona", True)


def test_los_cargos_base_no_se_renombran_ni_desactivan_pero_si_cambian_horas(mundo):
    with pytest.raises(ErrorDeNegocio):
        mantenedor.editar_cargo(mundo["ger"], mundo["jefa_cargo"], "Jefa de Gestión", False)
    mantenedor.editar_cargo(mundo["ger"], mundo["jefa_cargo"], "Jefa de Control", False, 100, 2)
    mundo["jefa_cargo"].refresh_from_db()
    assert mundo["jefa_cargo"].horas_mes_max == 100


def test_pantallas_del_mantenedor_de_cargos(mundo):
    c = Client()
    c.force_login(mundo["ger"])
    r = c.post(reverse("mant_cargo_nuevo"), {"nombre": NUEVO, "horas_mes_max": "", "orden": "5"})
    assert r.status_code == 302 and not Cargo.objects.get(nombre=NUEVO).es_externo
    r = c.get(reverse("mant_cargos"))
    assert r.status_code == 200 and NUEVO in r.content.decode()
    r = c.post(reverse("mant_cargo_nuevo"), {"nombre": "Analista de Costos", "horas_mes_max": "", "orden": "6"})
    assert r.status_code == 302 and Cargo.objects.filter(nombre="Analista de Costos").exists()
    r = c.post(reverse("mant_cargo_nuevo"), {"nombre": "Analista de Costos", "orden": "6"})
    assert r.status_code == 200 and "Ya existe" in r.content.decode()
    jefa = mundo["jefa_cargo"]
    r = c.post(reverse("mant_cargo_editar", args=[jefa.pk]), {"nombre": "Jefa de Control", "horas_mes_max": "90", "orden": "2", "activo": "on"})
    assert r.status_code == 302
    # el cargo nuevo aparece para asignarlo en Usuarios
    assert NUEVO in c.get(reverse("mant_usuario_nuevo")).content.decode()


@pytest.mark.parametrize("quien", ["jefa", "lectura"])
def test_otros_perfiles_no_entran_a_cargos(mundo, quien):
    c = Client()
    c.force_login(mundo[quien])
    assert c.get(reverse("mant_cargos")).status_code in (302, 403)
