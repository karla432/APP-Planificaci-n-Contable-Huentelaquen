"""Qué tiene que hacer cada persona: lo suyo (atrasado, de hoy, próximo), lo que revisa y lo que recibe."""
from datetime import date, timedelta

from nucleo import permisos
from dataclasses import dataclass, field

from nucleo.models import Feriado, Ocurrencia, Periodo
from nucleo.servicios import reloj
from nucleo.servicios import kpi
from nucleo.servicios.calendario import JORNADA_HORAS
from nucleo.servicios import gracia
from nucleo.servicios.feriados import calendario_confirmado

PENDIENTES = (Ocurrencia.PENDIENTE, Ocurrencia.DEVUELTA, Ocurrencia.BLOQUEADA)
DIAS_PROXIMOS = 7


def _abiertas():
    return Ocurrencia.objects.filter(periodo__estado="abierto").select_related("tarea__proceso", "cargo_ejecuta", "colaborador", "periodo")


def atraso_en_dias_habiles(o: Ocurrencia, hoy: date) -> int:
    return calendario_confirmado().dias_habiles_entre(o.fecha_limite, hoy) if o.exigible < hoy else 0


def agenda_de(colaborador, hoy: date | None = None) -> dict:
    hoy = hoy or reloj.hoy()
    mias = _abiertas().filter(colaborador=colaborador, estado__in=PENDIENTES)
    atrasadas = list(mias.filter(vence_el__lt=hoy))
    for o in atrasadas:
        o.atraso = atraso_en_dias_habiles(o, hoy)
    # En la gracia de arranque, lo que ya pasó de su fecha del plan pero aún no cuenta como atrasado va en «por registrar».
    por_registrar = list(mias.filter(fecha_limite__lt=hoy, vence_el__gte=hoy).order_by("fecha_limite", "tarea__codigo"))
    return {
        "atrasadas": atrasadas,
        "hoy": list(mias.filter(fecha_limite=hoy, vence_el__gte=hoy)),
        "proximas": list(mias.filter(fecha_limite__gt=hoy, fecha_limite__lte=hoy + timedelta(days=DIAS_PROXIMOS))),
        "por_registrar": por_registrar, "gracia_hasta": gracia.gracia_hasta() if por_registrar else None,
    }


def por_revisar(usuario, hoy: date | None = None) -> list[Ocurrencia]:
    cargos = permisos.cargos_vigentes_de(usuario)
    return list(_abiertas().filter(cargo_revisa_id__in=cargos, estado=Ocurrencia.HECHA, tipo_marca="HECHA").exclude(hecha_por=usuario))


def por_recibir(usuario, hoy: date | None = None) -> list[Ocurrencia]:
    hoy = hoy or reloj.hoy()
    cargos = permisos.cargos_vigentes_de(usuario)
    return list(_abiertas().filter(cargo_revisa_id__in=cargos, estado__in=PENDIENTES, tipo_marca="RECIBIDA", vence_el__lte=hoy + timedelta(days=DIAS_PROXIMOS)))


def _de_la_persona(colaborador):
    return Ocurrencia.objects.filter(colaborador=colaborador).select_related("tarea__proceso", "cargo_ejecuta", "periodo")


def _marcar_atraso(o: Ocurrencia, hoy: date):
    o.pendiente = o.estado in PENDIENTES
    o.atrasada = o.pendiente and o.exigible < hoy
    return o


@dataclass
class DiaSemana:
    fecha: date
    horas: int
    feriado: str = ""
    items: list = field(default_factory=list)


def primer_dia() -> date | None:
    """El primer día del primer mes abierto: el calendario no retrocede más atrás (hoy, noviembre de 2026)."""
    p = Periodo.objects.order_by("anio", "mes").first()
    return date(p.anio, p.mes, 1) if p else None


def semana_de(colaborador, referencia: date, hoy: date) -> list[DiaSemana]:
    """Lunes a viernes de la semana de `referencia`. Un feriado queda explícito y con 0 h de jornada."""
    lunes = referencia - timedelta(days=referencia.weekday())
    fechas = [lunes + timedelta(days=i) for i in range(5)]
    feriados = dict(Feriado.objects.filter(confirmado=True, fecha__in=fechas).values_list("fecha", "nombre"))
    por_dia: dict[date, list] = {f: [] for f in fechas}
    for o in _de_la_persona(colaborador).filter(fecha_limite__in=fechas).order_by("tarea__codigo"):
        por_dia[o.fecha_limite].append(_marcar_atraso(o, hoy))
    return [DiaSemana(f, 0 if f in feriados else JORNADA_HORAS[f.weekday()], feriados.get(f, ""), por_dia[f]) for f in fechas]


def dia_de(colaborador, fecha: date, hoy: date) -> DiaSemana:
    """Un día cualquiera de la persona (para navegar en «Mi día»): sus tareas que vencen ese día, con su estado."""
    feriado = Feriado.objects.filter(confirmado=True, fecha=fecha).values_list("nombre", flat=True).first() or ""
    items = [_marcar_atraso(o, hoy) for o in _de_la_persona(colaborador).filter(fecha_limite=fecha).order_by("tarea__codigo")]
    horas = 0 if feriado or fecha.weekday() > 4 else JORNADA_HORAS[fecha.weekday()]
    return DiaSemana(fecha, horas, feriado, items)


def navegacion_dia(fecha: date) -> dict:
    """Día hábil anterior y siguiente (se saltan fines de semana y feriados); no retrocede antes del primer mes abierto."""
    cal = calendario_confirmado()
    anterior = cal.anterior_habil(fecha - timedelta(days=1))
    siguiente = cal.siguiente_habil(fecha + timedelta(days=1))
    inicio = primer_dia()
    return {"fecha_dia": fecha, "dia_anterior": anterior.isoformat(), "dia_siguiente": siguiente.isoformat(),
            "hay_dia_anterior": inicio is None or anterior >= inicio}


@dataclass
class HitoMes:
    etiqueta: str
    fecha: date
    hechas: int = 0
    total: int = 0
    descripcion: str = ""


def mes_de(colaborador, anio: int, mes: int, hoy: date) -> dict:
    """Las tareas de la persona que vencen en el mes y su avance en los días clave del cierre."""
    ocurrencias = [_marcar_atraso(o, hoy) for o in _de_la_persona(colaborador).filter(fecha_limite__year=anio, fecha_limite__month=mes).order_by("fecha_limite", "tarea__codigo")]
    descripciones = kpi.descripciones_del_mes(anio, mes)
    hitos = {f: HitoMes(etiqueta, f, descripcion=descripciones.get(f, "")) for etiqueta, f in kpi.hitos_del_mes(anio, mes)}
    for o in ocurrencias:
        h = hitos.get(o.fecha_limite)
        if h is not None and o.tarea.regla_tipo in kpi.TIPOS_DE_CIERRE and o.estado != Ocurrencia.NO_APLICA:
            h.total += 1
            h.hechas += o.estado in kpi.HECHAS
    return {"ocurrencias": ocurrencias, "hitos": list(hitos.values())}


def cargos_de(colaborador, fecha: date) -> str:
    """Los cargos que ejerce la persona en esa fecha, como texto."""
    from nucleo.models import Asignacion
    nombres = Asignacion.objects.filter(colaborador=colaborador, desde__lte=fecha).exclude(hasta__lt=fecha).values_list("cargo__nombre", flat=True)
    return ", ".join(nombres)


def orden_de(colaborador, fecha: date) -> int:
    """Posición de la persona en las listas: la del menor `orden` entre los cargos que ejerce (100 si no tiene cargo)."""
    from nucleo.models import Asignacion
    ordenes = Asignacion.objects.filter(colaborador=colaborador, desde__lte=fecha).exclude(hasta__lt=fecha).values_list("cargo__orden", flat=True)
    return min(ordenes, default=100)


def _persona_vigente(cargo_id: int, hoy: date) -> str:
    from nucleo.models import Asignacion
    a = Asignacion.objects.filter(cargo_id=cargo_id, desde__lte=hoy).exclude(hasta__lt=hoy).select_related("colaborador").first()
    return a.colaborador.nombre if a else ""


def atencion_por_responsable(usuario, periodo, hoy: date, por_responsable: int = 6) -> tuple[str, list]:
    """«Requiere tu atención» como lista ordenada por responsable (en el orden de los cargos), con la tarea pendiente de cada uno.
    Un colaborador ve solo lo suyo; Gerencia y Jefatura ven a todo el equipo. Quien debe actuar es: el que ejecuta (atrasadas, bloqueadas) o el que revisa (por revisar / por recibir)."""
    base = _abiertas().filter(periodo=periodo, tarea__regla_tipo__in=("CIERRE_DIA_HABIL", "CIERRE_HITO")).select_related("tarea__proceso", "colaborador", "cargo_ejecuta", "cargo_revisa")
    propio = permisos.rol_de(usuario) == permisos.COLABORADOR
    c = permisos.colaborador_de(usuario) if propio else None
    items = []  # (cargo que debe actuar, ocurrencia, etiqueta)
    for o in base:
        if o.estado == Ocurrencia.HECHA and o.tipo_marca == "HECHA" and o.cargo_revisa_id is not None:
            items.append((o.cargo_revisa, o, "Por revisar"))
        elif o.estado in PENDIENTES and o.tipo_marca == "RECIBIDA" and o.exigible <= hoy and o.cargo_revisa_id is not None:
            items.append((o.cargo_revisa, o, "Por recibir"))
        elif o.estado == Ocurrencia.BLOQUEADA:
            items.append((o.cargo_ejecuta, o, "Bloqueada"))
        elif o.estado in PENDIENTES and o.exigible < hoy:
            items.append((o.cargo_ejecuta, o, "Atrasada"))
    if propio:
        mios = permisos.cargos_vigentes_de(usuario)
        items = [i for i in items if i[0].pk in mios and (i[2] in ("Por revisar", "Por recibir") or (c is not None and i[1].colaborador_id == c.pk))]
    grupos: dict[int, dict] = {}
    for cargo, o, etiqueta in sorted(items, key=lambda i: (i[0].orden, i[0].nombre, i[1].tarea.proceso.orden, i[1].fecha_limite, i[1].tarea.codigo)):
        g = grupos.setdefault(cargo.pk, {"cargo": cargo, "persona": _persona_vigente(cargo.pk, hoy), "items": [], "total": 0})
        g["total"] += 1
        if len(g["items"]) < por_responsable:
            g["items"].append((o, etiqueta))
    for g in grupos.values():
        g["mas"] = g["total"] - len(g["items"])
    return ("Mis pendientes" if propio else "Requiere atención"), list(grupos.values())


def atencion(usuario, periodo, hoy: date, limite: int = 8) -> tuple[str, list]:
    """Lo que esta persona debe mirar en el cierre: si es colaborador, sus tareas abiertas; si no, lo que revisa o recibe, lo bloqueado y lo atrasado."""
    base = _abiertas().filter(periodo=periodo, tarea__regla_tipo__in=("CIERRE_DIA_HABIL", "CIERRE_HITO"))
    if permisos.rol_de(usuario) == permisos.COLABORADOR:
        c = permisos.colaborador_de(usuario)
        propias = base.filter(colaborador=c, estado__in=PENDIENTES).order_by("fecha_limite", "tarea__secuencia")[:limite] if c else []
        return "Mis tareas abiertas", [(o, "Atrasada" if o.exigible < hoy else ("Bloqueada" if o.estado == Ocurrencia.BLOQUEADA else "Abierta")) for o in propias]
    cargos = permisos.cargos_vigentes_de(usuario)
    lista, vistos = [], set()

    def agregar(qs, etiqueta):
        for o in qs:
            if o.pk not in vistos and len(lista) < limite:
                vistos.add(o.pk)
                lista.append((o, etiqueta))

    agregar(base.filter(cargo_revisa_id__in=cargos, estado=Ocurrencia.HECHA, tipo_marca="HECHA").exclude(hecha_por=usuario).order_by("fecha_limite"), "Por revisar")
    agregar(base.filter(cargo_revisa_id__in=cargos, estado__in=PENDIENTES, tipo_marca="RECIBIDA", vence_el__lte=hoy).order_by("fecha_limite"), "Por recibir")
    agregar(base.filter(estado=Ocurrencia.BLOQUEADA).order_by("fecha_limite"), "Bloqueada")
    agregar(base.filter(estado__in=PENDIENTES, vence_el__lt=hoy).order_by("fecha_limite", "tarea__secuencia"), "Atrasada")
    return "Requiere tu atención", lista
