# Corrige perfil y cargo de las personas y deja sus cargos vigentes desde FECHA (todo queda en la bitácora).
# Uso en el servidor: copiar a /root, completar ADMIN y PERSONAS (nunca en el repositorio), probar con APLICAR = False y luego True:
#   cp deploy/herramientas/corregir_perfiles.py /root/ && nano /root/corregir_perfiles.py
#   cd /srv/planificacion/app && sudo deploy/manage.sh shell < /root/corregir_perfiles.py
# Requiere que los cargos existan (cargar_plan --crear-cargos). Probado en local el 30-11-2026 con un escenario igual al del servidor.
APLICAR = False                      # primero en False (solo muestra); después True
ADMIN = "TU_USUARIO"                 # tu usuario administrador (queda como autor en la bitácora)
# usuario: (perfil, cargo, nombre). Nombre None = deja el que ya tiene. Perfiles: GERENTE, JEFATURA, COLABORADOR
PERSONAS = {
    "USUARIO_GERENTE": ("GERENTE", "Gerente AyF", "NOMBRE DE LA GERENTE"),
    "USUARIO_1": ("JEFATURA", "Jefa de Control", None),
    "USUARIO_2": ("COLABORADOR", "Contador Senior", None),
    "USUARIO_3": ("COLABORADOR", "Analista Contable", None),
}
from datetime import date
FECHA = date(2026, 1, 1)             # fecha de inicio de los cargos (antes del comienzo de la medición)
from collections import Counter
from django.contrib.auth import get_user_model
from django.db import transaction
from nucleo import permisos
from nucleo.models import Asignacion, Cargo, Colaborador
from nucleo.servicios import auditoria, mantenedor
U = get_user_model()
admin = U.objects.get(username=ADMIN)
assert permisos.rol_de(admin) == permisos.ADMIN_SISTEMA, "ADMIN no es administrador"
MOTIVO = "Pedido de la Gerente AyF (30-11-2026): perfil y cargo correctos, vigentes desde antes del inicio de la medición"
with transaction.atomic():
    for usuario, (rol, nombre_cargo, nombre) in PERSONAS.items():
        u = U.objects.get(username=usuario)
        cargo = Cargo.objects.get(nombre=nombre_cargo, activo=True)
        c = Colaborador.objects.filter(usuario=u).first()
        nombre = nombre or (c.nombre if c else u.first_name)
        assert nombre and "NOMBRE DE" not in nombre, f"Falta el nombre de {usuario}"
        asigs = list(Asignacion.objects.filter(colaborador=c)) if c else []
        if len(asigs) > 1:
            print(f"SE SALTA {usuario}: tiene {len(asigs)} cargos registrados, revisar a mano")
            continue
        print(f"{usuario}: {permisos.rol_de(u)} / {asigs[0].cargo.nombre + ' desde ' + format(asigs[0].desde, '%d-%m-%Y') if asigs else 'sin cargo'}"
              f"  ->  {rol} / {nombre_cargo} desde {FECHA:%d-%m-%Y}")
        if asigs and (asigs[0].cargo_id != cargo.pk or asigs[0].desde != FECHA or asigs[0].hasta):
            a = asigs[0]
            antes = {"cargo": a.cargo.nombre, "desde": str(a.desde), "hasta": str(a.hasta) if a.hasta else None}
            a.cargo, a.desde, a.hasta = cargo, FECHA, None
            a.save()
            auditoria.registrar("asignacion.corregida", usuario=admin, entidad="Asignacion", entidad_id=a.pk, antes=antes,
                                despues={"cargo": cargo.nombre, "desde": str(FECHA), "hasta": None}, motivo=MOTIVO)
        mantenedor.editar_usuario(admin, u, nombre, u.email, rol, cargo.pk, True)
        if not asigs:
            a = Asignacion.objects.get(colaborador__usuario=u)
            antes = {"cargo": a.cargo.nombre, "desde": str(a.desde)}
            a.desde = FECHA
            a.save(update_fields=["desde"])
            auditoria.registrar("asignacion.corregida", usuario=admin, entidad="Asignacion", entidad_id=a.pk, antes=antes,
                                despues={"cargo": cargo.nombre, "desde": str(FECHA)}, motivo=MOTIVO)
    vigentes = Counter(a.cargo.nombre for a in Asignacion.objects.filter(hasta__isnull=True, colaborador__activo=True))
    repetidos = {k: v for k, v in vigentes.items() if v > 1}
    print("Personas por cargo:", dict(vigentes))
    if repetidos:
        print("OJO, cargos con más de una persona (sus tareas no se generarían):", repetidos)
    if not APLICAR:
        transaction.set_rollback(True)
        print("PRUEBA: no se guardó nada. Si está bien, cambia APLICAR = True y vuelve a ejecutar.")
    else:
        print("APLICADO.")
