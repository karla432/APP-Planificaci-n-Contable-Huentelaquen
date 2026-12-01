# Diagnóstico de solo lectura (no cambia nada). Uso en el servidor:
#   cd /srv/planificacion/app && sudo deploy/manage.sh shell < deploy/herramientas/diagnostico_cuentas.py
from collections import Counter
from django.contrib.auth import get_user_model
from nucleo import permisos
from nucleo.models import Anio, Asignacion, Cargo, Colaborador, Ocurrencia, Periodo, SegundoFactor, Tarea
from nucleo.servicios import periodos
print("== Cargos:", ", ".join(c.nombre + ("" if c.activo else " (inactivo)") for c in Cargo.objects.all()) or "ninguno")
print("== Tareas activas:", Tarea.objects.filter(activa=True).count(), "de", Tarea.objects.count())
print("== Años:", ", ".join(f"{a.anio} {a.estado}" for a in Anio.objects.order_by("anio")) or "ninguno")
for p in Periodo.objects.order_by("anio", "mes"):
    print(f"== Mes {p.mes:02d}-{p.anio}: {p.estado}, medición desde {p.inicio_medicion}, {Ocurrencia.objects.filter(periodo=p).count()} tareas generadas")
print("== Usuarios:")
for u in get_user_model().objects.order_by("username"):
    sf = SegundoFactor.objects.filter(usuario=u).first()
    c = Colaborador.objects.filter(usuario=u).first()
    cargos = [f"{a.cargo.nombre} desde {a.desde:%d-%m-%Y}" + (f" hasta {a.hasta:%d-%m-%Y}" if a.hasta else "") for a in Asignacion.objects.filter(colaborador=c)] if c else []
    print(f"  {u.username}: rol={permisos.rol_de(u)} | activo={'sí' if u.is_active else 'NO'} | clave={'sí' if u.has_usable_password() else 'SIN CLAVE'}"
          f" | 2FA={'confirmado' if sf and sf.confirmado else ('pendiente' if sf else 'no')} | cargo: {'; '.join(cargos) or 'ninguno'}")
for c in Colaborador.objects.filter(usuario__isnull=True):
    print(f"  (sin cuenta) {c.nombre}: " + "; ".join(f"{a.cargo.nombre} desde {a.desde:%d-%m-%Y}" for a in Asignacion.objects.filter(colaborador=c)))
for anio, mes in [(2026, 11), (2026, 12)]:
    try:
        vp = periodos.vista_previa(anio, mes)
        print(f"== Si se abre/reabre {mes:02d}-{anio}: se crearían {len(vp.ocurrencias)} tareas; avisos: {dict(Counter(a.tipo for a in vp.avisos)) or 'ninguno'}")
    except Exception as e:
        print(f"== {mes:02d}-{anio}: {e}")
