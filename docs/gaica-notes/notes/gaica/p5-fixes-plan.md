# Plan de fixes P5 (prueba pequeña en `gaica_test_3`, GAICA `e734adb`)

Fuente: lo que Victor ha ido pasando del chat de Claude Code (19 dic, 09:27 a 09:53). Estado: **vivo, se amplía con cada aporte**.
Leyenda: HECHO = implementado en rama, aún no aceptado por Victor. PENDIENTE = sin hacer.

## Lo que funcionó (medido)
- Las 5 preguntas de sí/no resolvieron 11 de 45 filas sin modelo (en P4: 0). `Task size = light`.
- `fill` resolvió 23 filas en una llamada. Discovery completo en pocos minutos (el agente tardó unos 15 en total hasta el plan, ver F4).

## Hallazgos y arreglos
| # | Hallazgo (evidencia) | Causa | Arreglo | Estado |
|---|---|---|---|---|
| F1 | Pregunta de modo con jerga ("greenfield/rework") | El controlador daba instrucciones en jerga y el agente las copió | `mode_confirmation.native_question` ya redactada en llano, con `mode` por opción | HECHO |
| F2 | Las 5 facetas se comprimieron en 1 pregunta de 4 opciones: se perdieron 2 | La herramienta nativa admite 4 opciones | `facet_questions.native_questions`: 2 preguntas, 5 facetas alcanzables, test | HECHO |
| F3 | Pregunta de revisión con jerga ("non-delegable execution definition", `commands:unit`) | El agente redactó desde datos técnicos | `native_selection.plain_questions` redactadas por el controlador (muestra el comando real) | HECHO |
| F4 | Plan: ~15 min y 6-7 `review` fallidos (candidates como textos, `not_applicable` por técnica, C3 sin contratos) | El borrador no mostraba las formas exactas | Borrador con filas en blanco con los campos exactos; contrato documenta `not_applicable` | HECHO (8f92f45) |
| F5 | Tarjeta de aprobación final inventada por el agente (SHA, jerga) y doble aviso | La fase APPROVAL no decía "no preguntes tú" | Ayuda de fase + reglas `speaking` (en init, status y hook) | HECHO |
| F6 | Texto del hook en DISCOVERY: "Complete discovery and seal the plan first" al escribir un fichero auxiliar; el agente lo esquivó con Python inline | Mensaje técnico y sin salida | Mensaje llano + decir dónde escribir (stdin / fuera del proyecto) | PENDIENTE |
| F7 | Fila con `automation.status NONE` y `decision NOT_APPLICABLE` en conflicto; 2 intentos | Dos campos que deben coincidir los rellena el agente | `fill` o una herramienta fijan `automation` coherente; mensaje de error con el valor esperado | PENDIENTE |
| F8 | Filas de criterio (APPLY/EVALUATE/DEFER, 11) se editan reescribiendo JSON con Python | `fill` solo admite REJECT/N-A | Extender `fill` a APPLY/EVALUATE/DEFER con línea `ref|DEC|BASIS|source|reason|tradeoff|...` | PENDIENTE |
| F9 | El texto libre del agente entre llamadas sigue técnico (no controlable por hook) | Instrucciones, no control | Opción: hook Stop que revise el mensaje final y pida reescribir (coste de tokens, riesgo de bucles) | PENDIENTE, decisión de Victor |
| F10 | `status --summary --text` no muestra tamaño de la tarea | El texto llano no lo incluye | Añadir línea de tamaño al mensaje | PENDIENTE |
| F11 | Error 403 por modelo Opus 4.6 (`ANTHROPIC_MODEL`) | Entorno de Victor, no GAICA | Quitar la variable o fijar `/model` | Ajeno a GAICA |

| F12 | Tras aprobar, el agente buscó cómo arrancar (`doctor`, `--help`) y probó `start --name C1` | `next` decía "Run start" sin comando exacto; el id es posicional | `approve` devuelve el comando exacto; `status` añade `next_command`; `--name` se acepta como alias; los `next` ambiguos llevan comando completo | HECHO |
| F13 | El agente programa para leer estado (`status | python3 -c ...`) y eso pide clic | Falta de guía y de bloqueo | Hook deniega la tubería hacia intérpretes y señala la sección "Asking the controller for information"; esa sección se lista en `read_now` de todas las fases | HECHO |
| F14 | Clic por cada comando rutinario | Sin reglas de permiso | `permissions.allow` solo para comandos rutinarios; nunca approve/reopen/back/init | HECHO (requiere reinstalar) |
| F15 | Aviso de aprobar mostraba `AGENT_DELEGATED 66, HUMAN_REVIEW 1` | Texto del resumen con nombres internos | Frase en llano | HECHO |

## Orden propuesto (todo no aparcado)
1. F7 y F8 (menos edición manual de JSON por el agente): mayor ganancia de tiempo restante.
2. F6 y F10 (mensajes).
3. F9 solo si Victor lo aprueba tras ver los datos finales de la prueba.

## Medidas pendientes de la prueba
Tiempo discovery → plan → sellado → fin (phase_log), tokens (`/cost`), nº de intentos fallidos de `review`.
