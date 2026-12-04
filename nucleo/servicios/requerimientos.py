"""Gestión de Requerimientos Extraordinarios (Karla, 04-12-2026).

Las personas del equipo no crean tareas en el plan. La única excepción es esta: registrar una tarea adicional del mes
que alguien les pidió, con quién la pidió, la fecha de solicitud y la fecha de respuesta coordinada. Límites:
- Solo perfiles que ejecutan tareas (Colaborador, Jefatura, Gerente) y solo para sí mismos, con un cargo del equipo vigente.
- Siempre en el proceso «Gestión de Requerimientos Extraordinarios» (no se elige otro proceso).
- La fecha de respuesta es un día hábil, no anterior a hoy ni a la fecha de solicitud, y cae en un mes abierto.
- La fecha de solicitud no puede ser futura.
- No se borran: si no corresponde, se pide «no aplica» o se comenta, como cualquier tarea. Todo queda en la bitácora.
"""
import hashlib
import uuid
from datetime import date

from django.db import models, transaction

from nucleo import permisos
from nucleo.models import Ocurrencia, Periodo, Proceso, RequerimientoExtraordinario, Tarea
from nucleo.servicios import auditoria, reloj
from nucleo.servicios.ejecucion import _cargos_internos_vigentes, parsear_horas
from nucleo.servicios.errores import ErrorDeNegocio, PermisoDenegado
from nucleo.servicios.feriados import calendario_confirmado

NOMBRE_PROCESO = "Gestión de Requerimientos Extraordinarios"
SIGLA = "REX"
CARGO_REVISA = "Jefa de Control"  # Karla, 04-12-2026: la Jefa de Control revisa los requerimientos
CARGO_REVISA_SUPLENTE = "Gerente AyF"  # cuando quien lo registra es la Jefa de Control (nadie revisa lo suyo)
MAX_DESCRIPCION = 500
MAX_SOLICITANTE = 120
MESES = ["", "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def proceso() -> Proceso:
    """El proceso se crea solo la primera vez (al final del orden). Si la sigla REX ya la usa otro proceso, la app deriva otra."""
    existente = Proceso.objects.filter(nombre__iexact=NOMBRE_PROCESO).first()
    if existente:
        return existente
    sigla = "" if Proceso.objects.filter(sigla=SIGLA).exists() else SIGLA
    return Proceso.objects.create(nombre=NOMBRE_PROCESO, sigla=sigla)


def puede_crear(usuario) -> bool:
    c = permisos.colaborador_de(usuario)
    return permisos.rol_de(usuario) in permisos.QUE_MARCAN and c is not None and bool(_cargos_internos_vigentes(c, reloj.hoy()))


def cargos_para(usuario) -> list:
    c = permisos.colaborador_de(usuario)
    return _cargos_internos_vigentes(c, reloj.hoy()) if c else []


def revisor_para(cargo_ejecuta):
    """Jefa de Control; si ella es quien lo hace, la Gerente AyF. Si el cargo no existe en la base, queda sin revisor."""
    from nucleo.models import Cargo
    nombre = CARGO_REVISA_SUPLENTE if cargo_ejecuta.nombre.casefold() == CARGO_REVISA.casefold() else CARGO_REVISA
    return Cargo.objects.filter(nombre__iexact=nombre, activo=True).first()


def _limpio(texto, maximo: int) -> str:
    return " ".join(str(texto or "").split())[:maximo]


@transaction.atomic
def crear(usuario, descripcion: str, solicitado_por: str, fecha_solicitud: date | None, fecha_respuesta: date | None,
          cargo_id=None, horas_estimadas: str = "") -> RequerimientoExtraordinario:
    if permisos.rol_de(usuario) not in permisos.QUE_MARCAN:
        raise PermisoDenegado("Tu perfil no ejecuta tareas: no puede registrar requerimientos.")
    yo = permisos.colaborador_de(usuario)
    hoy = reloj.hoy()
    cargos = _cargos_internos_vigentes(yo, hoy) if yo else []
    if not cargos:
        raise ErrorDeNegocio("No tienes un cargo del equipo vigente hoy. Pídele a la Gerencia que te lo asigne.")
    cargo = cargos[0] if not cargo_id else next((c for c in cargos if str(c.pk) == str(cargo_id)), None)
    if cargo is None:
        raise PermisoDenegado("Solo puedes registrar requerimientos con un cargo tuyo.")

    descripcion, solicitado_por = _limpio(descripcion, MAX_DESCRIPCION), _limpio(solicitado_por, MAX_SOLICITANTE)
    if not descripcion:
        raise ErrorDeNegocio("Escribe qué te pidieron.")
    if not solicitado_por:
        raise ErrorDeNegocio("Indica quién lo pidió.")
    if fecha_solicitud is None or fecha_respuesta is None:
        raise ErrorDeNegocio("Indica la fecha de solicitud y la fecha de respuesta coordinada.")
    if fecha_solicitud > hoy:
        raise ErrorDeNegocio("La fecha de solicitud no puede ser futura.")
    if fecha_respuesta < fecha_solicitud:
        raise ErrorDeNegocio("La fecha de respuesta no puede ser anterior a la fecha de solicitud.")
    if fecha_respuesta < hoy:
        raise ErrorDeNegocio("La fecha de respuesta no puede ser anterior a hoy.")
    if not calendario_confirmado().es_habil(fecha_respuesta):
        raise ErrorDeNegocio(f"El {fecha_respuesta:%d-%m-%Y} no es día hábil. Elige un día de lunes a viernes que no sea feriado.")
    periodo = Periodo.objects.filter(anio=fecha_respuesta.year, mes=fecha_respuesta.month, estado="abierto").first()
    if periodo is None:
        raise ErrorDeNegocio(f"El mes {fecha_respuesta:%m-%Y} no está abierto. Pídele a la Gerencia que lo abra o coordina una fecha de este mes.")
    minutos = parsear_horas(str(horas_estimadas or ""))

    p = proceso()
    revisa = revisor_para(cargo)
    tarea = Tarea.objects.create(
        codigo="", clave_estable=hashlib.sha256(f"REX:{uuid.uuid4()}".encode()).hexdigest(), proceso=p,
        tarea_principal=f"Requerimientos de {MESES[fecha_respuesta.month]} {fecha_respuesta.year}", subtarea=descripcion,
        cargo_ejecuta=cargo, cargo_revisa=revisa, regla_tipo="EVENTO", periodicidad_excel="Por evento", minutos_estimados=minutos,
        ejecuciones_mes=1, fuente_horas="estimacion", tipo_control="Requerimiento extraordinario",
        activa=False,  # no es parte del plan: no aparece en la matriz, la carga ni los Excel del plan; vive solo en su ocurrencia
        secuencia=(Tarea.objects.aggregate(m=models.Max("secuencia"))["m"] or 0) + 1,
    )
    o = Ocurrencia.objects.create(
        tarea=tarea, periodo=periodo, fecha_limite=fecha_respuesta, vence_el=fecha_respuesta, cargo_ejecuta=cargo, colaborador=yo,
        cargo_revisa=revisa, regla_copia={"tipo": "EVENTO"}, minutos_estimados=minutos, tipo_marca="HECHA",
    )
    r = RequerimientoExtraordinario.objects.create(tarea=tarea, ocurrencia=o, solicitado_por=solicitado_por, fecha_solicitud=fecha_solicitud,
                                                   fecha_respuesta=fecha_respuesta, creado_por=usuario)
    auditoria.registrar("requerimiento.creado", usuario=usuario, entidad="RequerimientoExtraordinario", entidad_id=r.pk, despues={
        "codigo": tarea.codigo, "descripcion": descripcion, "solicitado_por": solicitado_por, "fecha_solicitud": str(fecha_solicitud),
        "fecha_respuesta": str(fecha_respuesta), "cargo": cargo.nombre, "revisa": revisa.nombre if revisa else None, "colaborador": yo.nombre, "minutos_estimados": minutos,
    })
    return r


def listado(usuario, anio: int, mes: int):
    """Gerencia y Jefatura ven los de todo el equipo; el resto, solo los suyos."""
    qs = (RequerimientoExtraordinario.objects.filter(fecha_respuesta__year=anio, fecha_respuesta__month=mes)
          .select_related("tarea", "ocurrencia__colaborador", "ocurrencia__cargo_ejecuta").order_by("fecha_respuesta", "id"))
    if permisos.rol_de(usuario) not in (permisos.GERENTE, permisos.JEFATURA, permisos.ADMIN_SISTEMA, permisos.LECTURA):
        yo = permisos.colaborador_de(usuario)
        qs = qs.filter(ocurrencia__colaborador=yo) if yo else qs.none()
    hoy = reloj.hoy()
    lista = list(qs)
    for r in lista:
        o = r.ocurrencia
        o.atrasada = o.estado in (Ocurrencia.PENDIENTE, Ocurrencia.DEVUELTA, Ocurrencia.BLOQUEADA) and o.exigible < hoy
    return lista
