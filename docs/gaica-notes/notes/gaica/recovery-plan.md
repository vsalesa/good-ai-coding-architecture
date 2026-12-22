# Plan de Recovery para GAICA (diseño, sin código)

Estado: **propuesta**. No se ha escrito código. Hace falta tu OK para empezar.
Base: notas de diseño en HANDOFF.md (entrada "Recovery") y el fallo real de P4.

## Qué problema resuelve
En P4 un proyecto quedó bloqueado en la fase C2 y la única salida era empezar de cero. 59% del tiempo se perdió rehaciendo trabajo.
Objetivo: **volver atrás o desbloquear sin perder lo que ya está bien**, sin escribir ficheros a mano ni lanzar comandos de Python.

## Principio
1. Primero **evitar** estados rotos (los 4 parches ya hechos y el trabajo de eficiencia).
2. Después **deshacer** con un clic (puntos de restauración).
3. Solo como último recurso, **editar** el plan (con aprobación nueva).

## Piezas, de menos a más riesgo

| Paso | Qué hace | Ejemplo en tu P4 | Riesgo |
|---|---|---|---|
| R1. `doctor` | Dice en lenguaje llano por qué está bloqueado y qué puedes hacer, con la opción recomendada | "Hay 2 ficheros que no estaban en el plan: `notas.md` y `run_tests.py`. ¿Los incluyo, los quito o paro?" | Bajo: solo lee |
| R2. Puntos de restauración | Guarda una copia del estado tras cada hito caro: plan hecho, plan sellado, cada paso verificado | Antes de C2 hay un punto "C1 verificado" | Bajo-medio |
| R3. `back` (deshacer) | Vuelve al punto anterior, con un clic de confirmación | Vuelves a "C1 verificado" y corriges `run_tests.py` | Medio |
| R4. `reopen` un paso | Descarta el sello de un paso y de los siguientes, sin tocar el plan ni la aprobación | Reabres C1, arreglas el fichero, vuelves a verificar C1 y C2 | Medio |
| R5. `amend` | Cambia rutas o comprobaciones de un paso: nuevo plan sellado con registro de la enmienda y nueva aprobación | Añades `run_tests.py` a C2 | Alto: toca el plan |

## Cómo se guardan los puntos (propuesta)
- **Con git:** refs ocultas `refs/gaica/<tarea>/<hito>` apuntando a commits de instantánea. No tocan tu rama ni tu historial.
- **Sin git:** un `.tar` con hash en `.hms-state/restore/`.
- Solo se guardan puntos en hitos caros: tras `plan`, tras `seal` y tras cada paso verificado. No tras confirmar el modo, que es barato de repetir.
- Nunca vuelve de EXECUTING a DISCOVERY o PLANNING: eso es un reinicio, que ya pide confirmación humana.

## Reglas de seguridad
- Todo `recover` lo confirma un humano con el aviso nativo (como `confirm-mode`); el agente no puede aprobarse solo.
- Cada recuperación queda en el registro (qué, cuándo UTC, de qué punto a qué punto, hash del plan).
- Número máximo de recuperaciones por tarea; luego exige reinicio.
- Si tienes cambios sin guardar en tu proyecto, se niega o te avisa antes de pisarlos.
- No se debilita ninguna regla: el plan sellado y la aprobación siguen siendo los mismos salvo en `amend`.

## Cómo lo vería el usuario (ejemplo)
> **El proyecto está parado.** Se cambiaron 2 ficheros que no estaban en el plan (`notas.md`, `run_tests.py`).
> **Opciones:** 1) Añadirlos al plan (recomendado si son tuyos). 2) Quitar los cambios. 3) Volver al último punto bueno: *"Paso C1 verificado, 23:50"*.
> [Opción 1] [Opción 2] [Opción 3]

## Orden de entrega y criterio de aceptación
1. **R1 `doctor`** (lectura): para cada motivo de bloqueo conocido, un mensaje y una acción. *Aceptación:* reproduce el bloqueo de P4 en un test y muestra las 3 opciones.
2. **R2 + R3**: puntos y `back`. *Aceptación:* test que rompe C2, vuelve a "C1 verificado" y completa sin repetir C1.
3. **R4 `reopen`**. *Aceptación:* test del caso `run_tests.py`.
4. **R5 `amend`**: solo si hace falta tras usar R1-R4 en un run real.
Cada paso: test rojo primero, suite completa, CI del head exacto, entrada en HANDOFF.

## Qué NO incluye
Wizard gráfico, GUI y servicio MCP (siguen en espera). Tampoco comandos de Python para el usuario: el agente los lanza, y tú solo confirmas con un clic.

## Preguntas abiertas
1. ¿Cuántos puntos conservar y durante cuánto tiempo?
2. ¿Quieres que al firmar el proyecto `.hms-state` deje de ignorarse en git (para auditoría)? Es decisión tuya.
3. ¿`doctor` debe poder arreglar solo lo seguro (por ejemplo, quitar un fichero temporal propio) o solo proponer?
