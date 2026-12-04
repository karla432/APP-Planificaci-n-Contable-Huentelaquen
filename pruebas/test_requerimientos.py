"""Gestión de Requerimientos Extraordinarios (Karla, 04-12-2026): cada persona registra una tarea adicional del mes, solo en este proceso."""
from datetime import date

import pytest
from django.test import Client
from django.urls import reverse

from nucleo.models import EventoAuditoria, Ocurrencia, Proceso, RequerimientoExtraordinario, Tarea
from nucleo.servicios import ejecucion, kpi, periodos, plan_vigente, requerimientos
from nucleo.servicios.errores import ErrorDeNegocio, PermisoDenegado
from pruebas.ayudas import anio_abierto, cargo, persona, tarea, usuario_con_rol

pytestmark = pytest.mark.django_db

HOY = date(2026, 12, 4)  # viernes


@pytest.fixture
def equipo(monkeypatch):
    monkeypatch.setattr("nucleo.servicios.reloj.hoy", lambda: HOY)
    anio_abierto()
    cont, jefa = cargo("Contador Senior"), cargo("Jefa de Control")
    p = {"cont": persona("Contadora", cont), "jefa": persona("Jefa", jefa), "otra": persona("Otra", cargo("Analista Contable"))}
    u = {"cont": usuario_con_rol("cont", "COLABORADOR", p["cont"]), "jefa": usuario_con_rol("jefa", "JEFATURA", p["jefa"]),
         "otra": usuario_con_rol("otra", "COLABORADOR", p["otra"]), "lectura": usuario_con_rol("lectura", "LECTURA")}
    tarea("T-1", cont, "CIERRE_DIA_HABIL", revisa=jefa, n=3)
    periodos.abrir_mes(2026, 12, usuario=None)
    return {"u": u, "p": p}


def _crear(usuario, **cambios):
    datos = {"descripcion": "Análisis de anticipos para el auditor", "solicitado_por": "Auditor externo", "fecha_solicitud": date(2026, 12, 3),
             "fecha_respuesta": date(2026, 12, 10)}
    datos.update(cambios)
    return requerimientos.crear(usuario, **datos)


def test_crea_la_tarea_en_el_proceso_y_queda_en_el_check_list_de_quien_la_registra(equipo):
    r = _crear(equipo["u"]["cont"], horas_estimadas="1,5")
    o = r.ocurrencia
    assert r.tarea.proceso.nombre == "Gestión de Requerimientos Extraordinarios" and r.tarea.proceso.sigla == "REX"
    assert r.tarea.codigo.endswith("-REX.01.001") and r.tarea.tarea_principal == "Requerimientos de diciembre 2026"
    assert o.colaborador == equipo["p"]["cont"] and o.fecha_limite == date(2026, 12, 10) and o.estado == Ocurrencia.PENDIENTE
    assert o.minutos_estimados == 90 and o.cargo_revisa.nombre == "Jefa de Control"
    assert r.solicitado_por == "Auditor externo" and r.fecha_solicitud == date(2026, 12, 3)
    e = EventoAuditoria.objects.get(accion="requerimiento.creado")
    assert e.despues["solicitado_por"] == "Auditor externo" and e.despues["fecha_respuesta"] == "2026-12-10"


def test_el_segundo_requerimiento_usa_el_mismo_proceso_y_correlativo_siguiente(equipo):
    a, b = _crear(equipo["u"]["cont"]), _crear(equipo["u"]["otra"], fecha_respuesta=date(2026, 12, 10))
    assert Proceso.objects.filter(nombre__iexact=requerimientos.NOMBRE_PROCESO).count() == 1
    assert a.tarea.codigo.endswith(".001") and b.tarea.codigo.endswith(".002")


def test_no_entra_al_plan_ni_se_duplica_al_reabrir_el_mes(equipo):
    r = _crear(equipo["u"]["cont"])
    assert not r.tarea.activa and r.tarea.regla_tipo == "EVENTO"
    periodos.abrir_mes(2026, 12, usuario=None)
    assert Ocurrencia.objects.filter(tarea=r.tarea).count() == 1
    assert r.tarea not in Tarea.objects.filter(activa=True)


def test_cuenta_en_el_cumplimiento_como_cualquier_tarea(equipo, monkeypatch):
    r = _crear(equipo["u"]["cont"], fecha_respuesta=HOY)
    ejecucion.marcar_hecha(r.ocurrencia, equipo["u"]["cont"])
    k = kpi.de_persona(equipo["p"]["cont"], date(2026, 12, 7))
    assert k.vencidas >= 1 and k.a_tiempo >= 1


@pytest.mark.parametrize("cambios, mensaje", [
    ({"descripcion": "  "}, "qué te pidieron"),
    ({"solicitado_por": ""}, "quién lo pidió"),
    ({"fecha_solicitud": date(2026, 12, 5)}, "no puede ser futura"),
    ({"fecha_solicitud": date(2026, 12, 4), "fecha_respuesta": date(2026, 12, 3)}, "anterior a la fecha de solicitud"),
    ({"fecha_solicitud": date(2026, 12, 1), "fecha_respuesta": date(2026, 12, 3)}, "anterior a hoy"),
    ({"fecha_respuesta": date(2026, 12, 8)}, "no es día hábil"),
    ({"fecha_respuesta": date(2026, 12, 12)}, "no es día hábil"),
    ({"fecha_respuesta": date(2027, 1, 5)}, "no está abierto"),
    ({"fecha_respuesta": None}, "fecha de respuesta"),
    ({"horas_estimadas": "abc"}, "horas"),
])
def test_limites(equipo, cambios, mensaje):
    with pytest.raises(ErrorDeNegocio, match=mensaje):
        _crear(equipo["u"]["cont"], **cambios)
    assert not RequerimientoExtraordinario.objects.exists()


def test_solo_perfiles_que_ejecutan_y_solo_con_un_cargo_propio(equipo):
    with pytest.raises(PermisoDenegado):
        _crear(equipo["u"]["lectura"])
    jefa = Tarea.objects.get(codigo="T-1").cargo_revisa
    with pytest.raises(PermisoDenegado):
        _crear(equipo["u"]["cont"], cargo_id=jefa.pk)  # no puede cargárselo a otro cargo
    assert not RequerimientoExtraordinario.objects.exists()


def test_cada_uno_ve_los_suyos_y_la_jefatura_los_de_todo_el_equipo(equipo):
    _crear(equipo["u"]["cont"]), _crear(equipo["u"]["otra"])
    assert len(requerimientos.listado(equipo["u"]["cont"], 2026, 12)) == 1
    assert len(requerimientos.listado(equipo["u"]["jefa"], 2026, 12)) == 2


def test_la_pantalla_registra_y_lista(equipo):
    c = Client()
    c.force_login(equipo["u"]["cont"])
    url = reverse("requerimientos")
    assert "Nuevo requerimiento" in c.get(url).content.decode()
    r = c.post(url, {"descripcion": "Certificado para el banco", "solicitado_por": "Gerente General", "fecha_solicitud": "2026-12-04", "fecha_respuesta": "2026-12-09"})
    assert r.status_code == 302 and "mes=2026-12" in r["Location"]
    html = c.get(r["Location"]).content.decode()
    assert "Certificado para el banco" in html and "Gerente General" in html
    o = RequerimientoExtraordinario.objects.get().ocurrencia
    detalle = c.get(reverse("detalle_ocurrencia", args=[o.pk])).content.decode()
    assert "Lo pidió" in detalle and "Respuesta coordinada" in detalle
    error = c.post(url, {"descripcion": "x", "solicitado_por": "y", "fecha_solicitud": "2026-12-04", "fecha_respuesta": "2026-12-12"})
    assert error.status_code == 400 and "no es día hábil" in error.content.decode()


def test_lectura_ve_la_pantalla_sin_formulario(equipo):
    c = Client()
    c.force_login(equipo["u"]["lectura"])
    html = c.get(reverse("requerimientos")).content.decode()
    assert "Nuevo requerimiento" not in html and "no puede registrar" in html
    assert c.post(reverse("requerimientos"), {"descripcion": "x", "solicitado_por": "y", "fecha_solicitud": "2026-12-04", "fecha_respuesta": "2026-12-09"}).status_code == 403


def test_el_excel_del_plan_vigente_no_lo_trae(equipo):
    _crear(equipo["u"]["cont"])
    from io import BytesIO
    from openpyxl import load_workbook
    libro = load_workbook(BytesIO(plan_vigente.exportar(2026, 12)))
    textos = [str(c.value) for ws in libro.worksheets for fila in ws.iter_rows() for c in fila if c.value]
    assert not any("Análisis de anticipos" in t for t in textos)


def test_el_mantenedor_de_tareas_no_lo_muestra_ni_deja_editarlo(equipo):
    r = _crear(equipo["u"]["cont"])
    ger = usuario_con_rol("ger", "GERENTE", persona("Gerente", cargo("Gerente AyF")))
    c = Client()
    c.force_login(ger)
    assert "Análisis de anticipos" not in c.get(reverse("mant_tareas") + "?estado=inactivas").content.decode()
    assert c.get(reverse("mant_tarea_editar", args=[r.tarea.pk])).status_code == 404


def test_la_jefa_de_control_revisa_y_si_ella_lo_registra_revisa_la_gerente(equipo):
    cargo("Gerente AyF")
    r = _crear(equipo["u"]["cont"], fecha_respuesta=HOY)
    ejecucion.marcar_hecha(r.ocurrencia, equipo["u"]["cont"])
    from nucleo.servicios import agenda
    assert r.ocurrencia in agenda.por_revisar(equipo["u"]["jefa"])
    ejecucion.revisar(r.ocurrencia, equipo["u"]["jefa"])
    r.ocurrencia.refresh_from_db()
    assert r.ocurrencia.estado == Ocurrencia.REVISADA
    propio = _crear(equipo["u"]["jefa"])
    assert propio.ocurrencia.cargo_revisa.nombre == "Gerente AyF"
