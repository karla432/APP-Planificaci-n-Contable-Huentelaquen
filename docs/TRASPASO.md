# Traspaso a la sesión local (03-11-2026)

Este archivo es para la sesión de Claude que corre **en el computador de Karla**. Lo anterior se hizo en una sesión en la nube; todo está en el repositorio y en esta carpeta. Lee también `CLAUDE.md` (cómo trabajamos con Karla).

## Quién es Karla y cómo hablarle
Karla Meneses, Gerente de Administración y Finanzas de Hacienda Huentelauquén. No es técnica: español de Chile, simple, **de a un paso**. Quiere trabajar **siempre en local** (su PC), nunca en la nube. No pedirle pasos técnicos largos: levantar la app y darle el link es trabajo tuyo.

## Qué es el proyecto
**Planificación Contable Huentelauquén**: app Django (SQLite, páginas del servidor) que planifica, reparte y controla las tareas contables del equipo (Gerente AyF, Jefa de Control, Contador Senior, Analista Contable) y mide el cumplimiento. Se construye primero en local con datos de ejemplo; después la despliega Eugenio en un servidor (OpenCloud).

## Reglas que no cambian
- **No se despliega, no se mandan correos reales ni se cargan datos o cuentas reales a un servidor** sin aprobación escrita de Karla (puerta G3) y de Eugenio.
- Seguridad e ingreso con claves (12 o más caracteres, bloqueo, 2FA, bitácora, respaldo probado) van en las **últimas etapas**. Mientras tanto: modo de prueba sin clave, solo en su computador.
- Nunca guardar claves, nombres reales ni correos reales en el repositorio.
- Decir con franqueza lo que no se pudo probar. **Nada se ha ejecutado en Windows ni se ha corrido `iniciar_local.bat` desde la sesión en la nube.**

## Cómo levantar la app en local
`iniciar_local.bat` (doble clic) o `python levantar_local.py`. Carga datos de EJEMPLO con la Planificación 2.0 ya cargada (se simula el lunes 09-11-2026). Usuarios: gerente, jefa, contadora, asistente. Si hay un `db_local.sqlite3` anterior, borrarlo para que se arme de nuevo. Pruebas: `python -m pytest -q` (676 pasan; settings en PRODUCCION salvo `PLANIFICACION_ENTORNO=desarrollo`).

## Dónde está cada cosa
- `docs/f1/00_decisiones_y_gates.md`: decisiones DEC-01…DEC-39, supuestos y puertas.
- `docs/f1/07_planificacion_2_0.md`: la Planificación 2.0 (cómo se carga y qué cambia).
- `docs/datos/Planificacion_2.0_contabilidad.xlsx`: el plan vigente (hojas Diario-Semanal y Mensual; Maestro es respaldo).
- `nucleo/servicios/plan2.py` (carga del plan), `matriz.py` (matriz del cierre), `importador.py`, `calendario.py`, `recurrencia.py`.
- `pruebas/test_plan2.py`: comprueba que la matriz de la app reproduce la tabla de carga del archivo de Karla, día por día.

## Reglas del negocio vigentes (resumen)
- DH08, DH09 y DH10 son **días hábiles** (reportes listos en la tarde, Gerente General, Directorio). DH00 = último día hábil del mes anterior. Semanas del cierre: DH01 a DH10.
- Jornada: lunes a jueves 9 h, viernes 5 h. Gerente AyF: máximo 80 h al mes para Huentelauquén.
- La **revisión va dentro de las horas de quien ejecuta** (no suma carga al revisor).
- Cargo: **Analista Contable** (antes «Asistente Contable»).
- Techo de planificación por día: 90 % (DH00–DH06), 80 % DH07, 75 % DH08, 85 % DH09, 95 % DH10.
- La pantalla «Matriz del cierre» muestra el plan vigente; la propuesta de equilibrio es opcional (`?ver=propuesta`).

## Estado al 17-11-2026
Hecho y con pruebas (726): Planificación 2.0 cargada, matriz con hitos/dependencias/techo, **Excel «Planificación vigente» descargable y recargable**, tareas trimestrales y anuales, **cualquier persona del equipo puede cambiar quién ejecuta una tarea** (DEC-41), mejoras de visibilidad de las listas de tareas, **segundo factor (TOTP) para Gerente y administrador** (DEC-42), **cambiar mi clave**, y los comandos de operación `crear_usuario`, `recuperar_acceso`, `verificar_bitacora`, `respaldar`, `verificar_respaldo` y `cargar_plan`. Kit de despliegue en `deploy/` y guía en `docs/f1/08_guia_de_despliegue.md` (para Eugenio).
Rama de trabajo: `claude/peaceful-ride-ysf0iw`.

**Producción: instalada en el servidor, pero el plan aún no está cargado (ver «Servidor: estado al 01-12-2026» más abajo).** Karla pidió (17-11-2026) dejar todo listo para desplegar, con fecha de comienzo 01-11-2026. La lista de aceptación de la sección 7 de la guía sigue pendiente.

**Respuestas del 17-11-2026 (DEC-43):** cargo «Contador» para la persona nueva; tareas anuales en enero; inventario trimestral desde marzo; medición desde el 01-11 con 3 semanas de gracia (01-11 al 22-11-2026, confirmado por Karla; nada cuenta como atrasado en ese período).
**Pendiente:** la aprobación G3 de Karla y de Eugenio; y la prueba del kit en el servidor.

## Confirmaciones de Karla sobre la Planificación 2.0 (DEC-40)
Resueltas el 03-11-2026: (1) se desactivan las 8 tareas que el plan ya no trae; (2) la app asigna el código que corresponda; (3) «Cierre contable general» es proceso propio (36-CCG); (4) duraciones del archivo y las de 9 minutos pasan a 10; (5) el hito 00-CTL.03.001 es del DH04 (texto corregido).
Con esto quedaron resueltas las 6 confirmaciones; (6) la cuota de contribuciones 13-PBC.03.001 vence el día 15 (hábil siguiente si cae en día inhábil).

También sigue pendiente confirmar los supuestos de `00_decisiones_y_gates.md` (por ejemplo, los feriados 2027–2028 de la librería, que ella debe revisar en «Abrir mes»).

## Próximos pasos posibles (que decida Karla)
Exportar de vuelta el mismo formato de tres hojas; tabla de «lo que se acumula por las pausas» (hoja Diario-Semanal, tabla C); revisar la bandeja de «Mi día/Mi semana» con el plan nuevo; luego, etapa de seguridad y despliegue (con aprobación escrita).

## Documentación (17-11-2026)
- `docs/manual_usuario/manual_de_usuario.md`: manual de usuario con imágenes numeradas (datos de ejemplo).
- `docs/documentacion_tecnica.md`: documentación técnica completa (modelo de datos, reglas, seguridad, operación, hallazgos y límites).
- `docs/herramientas/construir_documentos.sh`: genera los PDF y Word de ambos (requiere pandoc y Playwright/Chromium).
- Corregido al revisar la documentación: `cargar_plan --crear-cargos` (base nueva), `crear_usuario --desde`, y el enlace «Salir» de la pantalla del segundo factor (era 405).
- Pendiente para Eugenio (ver sección 13.2 de la documentación técnica): `/admin/` publicado sin segundo factor, cuentas del Mantenedor sin clave, `qrcode` fuera del lock, README y algunos `docs/f1` desactualizados.

## Servidor: estado al 01-12-2026 (para la sesión que siga con Eugenio)
Lo hizo Eugenio con Claude entre el 17-11 y el 30-11-2026. Paso a paso de la instalación: `deploy/README_DESPLIEGUE.md`. Nada de esto guarda claves ni nombres reales: los usuarios se nombran por su rol.

**Instalado y comprobado**
- VPS compartido con el Arqueo de Caja (Ubuntu 22.04, 1 vCPU, 2 GB). La app vive en `/srv/planificacion` (usuario de sistema `planificacion`), servicio `planificacion` con gunicorn en `127.0.0.1:8002` y 2 workers, variables en `/etc/planificacion/planificacion.env`. El Arqueo no se tocó (sigue en el 8001).
- Python 3.12 instalado aparte con el repositorio `deadsnakes`: Django 6.1 no corre en el Python 3.10 de Ubuntu 22.04. El `python3` del sistema sigue siendo 3.10.
- HTTPS en `planificacion.finanzashuentelauquen.cl` (Let's Encrypt, vence el 24-02-2027, se renueva solo). `/admin/` cerrado con 404 en nginx. `check --deploy` deja solo W021 (a propósito).
- **DNS movido a Cloudflare el 26-11-2026** (servidores `diana` y `piotr.ns.cloudflare.com`; el dominio está inscrito en NIC Chile). Motivo: los DNS de Haulmer bloqueaban a Let's Encrypt y ni el certificado nuevo ni la renovación del Arqueo funcionaban. Registros: `@`, `arqueo` y `planificacion` → IP del servidor, todos en **«Solo DNS» (nube gris)**. No activar el proxy (nube naranja) ni «solo permitir IPs de Cloudflare»: bloquearía a los usuarios. La zona antigua de Haulmer quedó intacta (volver atrás = poner de nuevo `ns1/ns2.dns-premium.net` en NIC Chile).
- Respaldo diario propio a las 03:15 (`planificacion-respaldo.timer`) y `verificar_respaldo` OK, **pero con la base vacía**: repetirlo con datos reales para G3.
- La base del Arqueo era legible para cualquier usuario del servidor; se dejó en 640 (sin afectar al Arqueo).

**Cuentas y datos en el servidor (30-11-2026)**
- 2 administradores creados por consola: Eugenio y la Gerente (Karla). Todos los administradores y gerentes tienen segundo factor; si alguien no lo registró, `recuperar_acceso USUARIO --reiniciar-2fa` y en su siguiente ingreso la app le muestra la clave (no hay QR porque `qrcode` no está en el lock).
- 3 personas creadas por Karla desde el Mantenedor, **todas con cargo «Contador» desde el 27-11-2026 y sin clave**.
- **El plan NO está cargado**: 0 tareas y solo existe el cargo «Contador». Diciembre se abrió (medición desde el 01-12) con 0 tareas. Noviembre no está abierto.

**Lo que pidió Karla el 30-11-2026 y falta hacer** (requiere que ella entregue tres cosas)
1. Cargar la planificación definitiva con `cargar_plan --crear-cargos`. **Ya está en el repositorio** (01-12-2026, sin nombres de personas): `docs/datos/Planificacion_vigente_2026-12.xlsx`. Probado en local con base vacía: 213 tareas, 0 por revisar, crea 11 cargos (4 del equipo + 7 externos); «Contador» ya existe. No hace falta `scp`.
2. Pasar su usuario de administrador a **GERENTE con cargo «Gerente AyF»** y poner a cada una de las 3 personas en su perfil y cargo (Jefa de Control, Contador Senior, Analista Contable o Contador): **ella debe decir quién es quién**. Una persona por cargo: si dos personas comparten cargo, la app se salta todas sus tareas (aviso «más de una persona»).
3. Cargos vigentes desde antes de la medición: el Mantenedor deja el cargo vigente **desde el día en que se crea o edita** y no tiene campo de fecha; si en alguna fecha del mes el cargo no tiene persona, la tarea completa se salta (aviso «Sin persona responsable»). El script de abajo los deja desde el 01-01-2026.
   - Probado en local el 01-12-2026 con un escenario igual al del servidor: queda 1 persona por cargo y diciembre genera 637 tareas; reabrir no duplica. Ojo: el administrador creado por consola no guarda nombre, así que para la Gerente hay que escribir su nombre en PERSONAS.
   - **Pendiente de Karla:** la tarea diaria `08-COM.04.001` (Ordenar y revisar los DTE de compras, 2 h al día) quedó en el cargo «Contador», que nadie ocupa: no se genera (aviso «Sin persona responsable»). Decidir si se crea la persona con cargo «Contador» o se pasa la tarea a otro cargo en el Excel y se vuelve a cargar.
4. Dar clave a las 3 personas con `recuperar_acceso USUARIO` (entregarla en privado; que la cambien en «Cambiar mi clave»).
5. **Noviembre — DECIDIDO (01-12-2026): opción b, no se abre noviembre; se mide solo desde el 01-12-2026.** Antes decía: **Decisión de Karla sobre noviembre:** la gracia acordada terminó el 22-11. Si se abre noviembre desde el 01-11, lo del 01 al 29-11 queda atrasado de inmediato. Opciones: desde el 01-11 con una gracia nueva (`--inicio-uso` y `--dias-de-gracia`, o `configurar_gracia`), o medir solo desde el 30-11/01-12.
6. Después: reabrir diciembre (pantalla «Abrir mes»: crea solo lo que falta y no duplica; noviembre no se abre), repetir `verificar_respaldo` con datos y completar la lista G3.

**Orden de comandos en el servidor** (siempre en `/srv/planificacion/app`)
```bash
sudo deploy/manage.sh respaldar
sudo -u planificacion git pull --ff-only                       # trae deploy/herramientas (no hace falta reiniciar)
sudo deploy/manage.sh shell < deploy/herramientas/diagnostico_cuentas.py     # solo lee
sudo deploy/manage.sh cargar_plan docs/datos/Planificacion_vigente_2026-12.xlsx --crear-cargos   # vista previa
sudo deploy/manage.sh cargar_plan docs/datos/Planificacion_vigente_2026-12.xlsx --crear-cargos --aplicar --confirmo-desactivar
cp deploy/herramientas/corregir_perfiles.py /root/ && nano /root/corregir_perfiles.py   # completar ADMIN y PERSONAS
sudo deploy/manage.sh shell < /root/corregir_perfiles.py       # APLICAR = False (prueba); luego True
sudo deploy/manage.sh recuperar_acceso USUARIO                 # por cada persona sin clave
rm /root/corregir_perfiles.py
```
Ojo: `manage.py shell < archivo` funciona en Linux, no en Windows (para probar en local usar `shell -c "$(cat archivo)"`).

**Otros pendientes del servidor**
- Copia de los respaldos **fuera del servidor**, cifrada (líneas ◆ de `deploy/respaldo_diario.sh`): Eugenio aún no define el destino.
- Eliminar el usuario temporal `soporte-haulmer` si todavía existe (`sudo deluser --remove-home soporte-haulmer`) y cerrar el ticket con Haulmer.
- Revisar si SSH permite entrar como `root` con clave (sin urgencia).

## Correcciones visuales pedidas por Eugenio (02-12-2026)
Comparadas con el Arqueo de Caja. Probadas en la nube con Playwright (no en Windows ni en el servidor); 734 pruebas pasan.
- Ingreso: caja centrada con espacio entre campos, el error va en un recuadro y se conserva el usuario escrito.
- Segundo factor: caja centrada; la primera vez muestra «Activa la verificación en dos pasos» con **QR** y la clave manual. Para el QR se agregó `qrcode==8.2` a `requirements.lock.txt` (en el servidor se instala con `deploy/actualizar.sh`).
- Panel del cierre: los indicadores (avance, revisadas, por revisar, pendientes, bloqueadas, atrasadas) van en cajas.
- Mi día: botones «Día anterior / Día siguiente» (se saltan fines de semana y feriados; no retrocede antes del primer mes abierto) y «Volver a hoy». Un día distinto de hoy muestra sus tareas con su estado, igual que la semana.
- Pendiente: el manual de usuario tiene capturas antiguas de estas pantallas.

## Gestión de Requerimientos Extraordinarios (04-12-2026, rama `claude/requerimientos-extraordinarios`)
Pedido de Karla: que cada persona pueda registrar una tarea adicional del mes, pero **solo** por este proceso, con quién lo pidió, fecha de solicitud y fecha de respuesta coordinada.
- Pantalla nueva: menú Check List → **Requerimientos extraordinarios** (`/checklist/requerimientos/`). Formulario + lista del mes (cada uno ve los suyos; Gerencia, Jefatura y Lectura ven los de todo el equipo).
- El proceso «Gestión de Requerimientos Extraordinarios» (sigla REX) se crea solo la primera vez, al final del orden. Cada requerimiento es una subtarea `OO-REX.TT.SSS` bajo la tarea «Requerimientos de <mes> <año>», con regla EVENTO y **inactiva en el plan** (no sale en la matriz, la carga, el Excel del plan ni el Mantenedor de tareas), más una sola ocurrencia que vence el día de respuesta coordinada.
- Límites (servidor): solo perfiles que ejecutan tareas, solo para sí y con un cargo propio del equipo; solicitud no futura; respuesta día hábil, no antes de hoy ni de la solicitud, en un mes abierto. Lo revisa la Jefa de Control (la Gerente AyF si lo registra la propia Jefa de Control; confirmado por Karla el 04-12-2026). No se borran. Queda en la bitácora (`requerimiento.creado`).
- **Cuenta en el cumplimiento (KPI) de la persona** como cualquier tarea (confirmado por Karla el 04-12-2026).
- Migración `0020_requerimientos_extraordinarios`. Pruebas: `pruebas/test_requerimientos.py` (20). Probado en la nube con Playwright; no en Windows ni en el servidor.
- Karla aprobó llevarlo al servidor el 04-12-2026: unido a `claude/peaceful-ride-ysf0iw`. Falta que Eugenio corra `deploy/actualizar.sh` en el servidor (aplica la migración 0020).
