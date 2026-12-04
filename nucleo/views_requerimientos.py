"""Pantalla «Requerimientos extraordinarios»: registrar una tarea adicional del mes y ver las registradas."""
from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import redirect, render

from nucleo import permisos
from nucleo.servicios import reloj, requerimientos
from nucleo.servicios.errores import ErrorDeNegocio, PermisoDenegado


def _fecha(texto):
    try:
        return date.fromisoformat(texto)
    except (TypeError, ValueError):
        return None


@login_required
def requerimientos_vista(request):
    rol = permisos.rol_de(request.user)
    if rol is None:
        return render(request, "nucleo/sin_perfil.html", status=403)
    hoy = reloj.hoy()
    v = {"fecha_solicitud": hoy.isoformat(), "fecha_respuesta": "", "descripcion": "", "solicitado_por": "", "horas": "", "cargo": ""}
    error = None
    if request.method == "POST":
        v.update({k: request.POST.get(k, "") for k in v})
        try:
            r = requerimientos.crear(request.user, v["descripcion"], v["solicitado_por"], _fecha(v["fecha_solicitud"]), _fecha(v["fecha_respuesta"]),
                                     cargo_id=v["cargo"] or None, horas_estimadas=v["horas"])
        except PermisoDenegado as e:
            return HttpResponseForbidden(str(e))
        except ErrorDeNegocio as e:
            error = str(e)
        else:
            messages.success(request, f"Requerimiento registrado: {r.tarea.codigo}. Ya aparece en tu check list el {r.fecha_respuesta:%d-%m-%Y}.")
            return redirect(f"{request.path}?mes={r.fecha_respuesta:%Y-%m}")
    try:
        anio, mes = (int(x) for x in request.GET.get("mes", "").split("-"))
        primero = date(anio, mes, 1)
    except ValueError:
        primero = hoy.replace(day=1)
    return render(request, "nucleo/requerimientos.html", {
        "v": v, "error": error, "hoy": hoy, "puede_crear": requerimientos.puede_crear(request.user), "cargos": requerimientos.cargos_para(request.user),
        "lista": requerimientos.listado(request.user, primero.year, primero.month), "primero": primero,
        "mes_anterior": (primero - timedelta(days=1)).strftime("%Y-%m"), "mes_siguiente": (primero + timedelta(days=32)).strftime("%Y-%m"),
        "ve_equipo": rol in (permisos.GERENTE, permisos.JEFATURA, permisos.ADMIN_SISTEMA, permisos.LECTURA),
        "nombre_proceso": requerimientos.NOMBRE_PROCESO,
    }, status=400 if error else 200)
