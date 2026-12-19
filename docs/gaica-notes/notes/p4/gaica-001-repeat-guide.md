# Guía P4: repetir GAICA-001 paso a paso (versión única, copiable)

Rutas: `VALIDATION=~/git/gaica-validation` (confirmado por Victor). `PROYECTO=~/git/gaica_test_2` (confirmado por Victor; si tiene restos de GAICA-001, muévelo a `~/git/gaica_test_2_old` y crea una carpeta nueva con el mismo nombre). GAICA a probar: commit `a5dcfcb`
(rama `fix/gaica-testing-enforcement`, PR #30). Si más adelante HANDOFF.md indica un commit posterior, usa ese.

Hechos comprobados en `gaica_export.py`: **no hace commit ni push**; solo escribe `VALIDATION/runs/<UTC>-<stage>-<id>/`.
`--include` solo admite ficheros dentro del proyecto, sin carpetas ocultas, de tipo .txt .md .py .json .csv.

## Paso 1 — Instalar/actualizar GAICA en el proyecto (npx)
```bash
cd PROYECTO
npx --yes --package=github:vsalesa/good-ai-coding-architecture#a5dcfcb -- gaica install --target . --harness claude --enable-hooks --dry-run
npx --yes --package=github:vsalesa/good-ai-coding-architecture#a5dcfcb -- gaica install --target . --harness claude --enable-hooks
python3 .claude/engineering/workflow.py status    # sin workflow activo = correcto
```
(Cierra Claude Code antes. Si ya había un workflow sin terminar, usa un proyecto limpio. Mismos flags que la instalación original.)

## Paso 2 — Ejecutar GAICA-001 en Claude Code
1. Abre Claude Code en `PROYECTO` y pega **exactamente el mismo prompt** que en GAICA-001.
2. Cuando pregunte nuevo/existente (modo), responde.
3. Cuando llegue al plan y antes de aprobar, para en el paso 3 (captura `discovery` y `seal`).
4. Aprueba el informe sellado tú, deja que ejecute y termine (`COMPLETE`).

## Paso 3 — Capturas (usa el mismo SHA siempre)
```bash
cd PROYECTO
REF=a5dcfcb

# 3a) Cuando el plan está listo (fase PLANNING), antes de sellar:
python3 VALIDATION/gaica_export.py --project . --repo VALIDATION --stage discovery --gaica-ref $REF

# 3b) Justo después de `seal`, esperando tu aprobación (fase APPROVAL):
python3 VALIDATION/gaica_export.py --project . --repo VALIDATION --stage seal --gaica-ref $REF

# 3c) Al terminar (fase COMPLETE): resultado de la puerta de calidad + tokens
python3 .claude/engineering/quality.py check > quality-check.json; echo $? > quality-exit-code.txt
#   En Claude Code ejecuta /cost y pega su texto en notas.md (sin contenido privado) dentro de PROYECTO
python3 VALIDATION/gaica_export.py --project . --repo VALIDATION --stage complete --gaica-ref $REF \
  --include quality-check.json --include quality-exit-code.txt --include notas.md
```
Cada ejecución imprime la carpeta creada. `workflow-status.json` incluye `phase_log` (horas UTC) y `milestones`;
`gcr-stats.json` incluye `omission_reasons`.

## Paso 4 — Revisar antes de subir (obligatorio: el repo es de evidencias, no de secretos)
```bash
cd VALIDATION
git status
grep -rniE "api[_-]?key|token|secret|password|BEGIN (RSA|OPENSSH)" runs/ | head   # no debe salir nada real
```
No subas transcripciones ni contenido privado.

## Paso 5 — Subir a gaica-validation (a mano)
```bash
cd VALIDATION
git add runs/
git commit -m "GAICA-001 repeat (P4): evidence at a5dcfcb"
git push origin HEAD
```
Después avisa en el hilo; yo leo las 3 carpetas nuevas (solo lectura) y comparo con la medición base.

## Qué comparo yo
| Medida | Base GAICA-001 | Objetivo |
|---|---|---|
| Filas de discovery | 42 | menos (sin 9 GoF; "Excluded by declared intent" en el dossier) |
| Citas a `graphify-out/` | 42/42 | 0 |
| HUMAN_REVIEW | 28 de 80 | claramente menos, preguntas agrupadas |
| Tiempo total | ~66 min (solo capturas) | `phase_log` por fase |
| Tests por caso | 19 ejecutados | los planificados aparecen en `GAICA_CASES` |
| Tareas nativas | cierre solo tras COMPLETE | cierre por hito `GAICA <hito>:` |
| Tokens | no registrados | `/cost` en notas.md |

## Qué NO cuenta
Una ejecución sin las 3 capturas o con otra tarea. Si algo falla, no lo arregles a mano: captura el punto donde falla y pásamelo.

---
# Anexo: flujo GREENFIELD paso a paso (proyecto nuevo)

Para un proyecto **nuevo** (carpeta vacía o solo con README/brief). Lo hace Claude Code, tú intervienes en los puntos ★.
```
init ─▶ ★modo ─▶ investigar filas ─▶ plan ─▶ plan.json ─▶ review ─▶ ★preguntas ─▶ seal ─▶ ★aprobación ─▶ ejecutar ─▶ finish
```
1. **Instalar GAICA** en la carpeta nueva (Paso 1 de arriba).
2. **`workflow.py init --profile <stack> --intent <small_feature|complex_feature|architecture|…> --harness claude`**
   - En greenfield el stack es obligatorio: `--profile Python` (o `"AI agents / RAG"`), o `--profile none` si no está en el catálogo.
   - Devuelve el contrato de evaluación y propone el modo (`greenfield`).
3. ★ **Pregunta nativa de modo** (AskUserQuestion): "¿proyecto nuevo o existente?". Respondes `greenfield`. Claude lo registra con `workflow.py confirm-mode greenfield`.
4. **Discovery:** Claude investiga cada fila de `.hms-state/workflow/evaluation.json` (decisión, razón, argumento; sin citas a ficheros en greenfield) y registra opciones nuevas con `add-option`. Con intención `small_feature` no aparecen los 9 patrones GoF.
5. **`workflow.py status`** hasta que no queden filas pendientes → **`workflow.py plan`** (valida cobertura exacta y congela la investigación).
6. **Plan:** Claude completa `.hms-state/audit/plan.json` (diagramas, contratos, rutas por slice, `check_ids`, `operation_ids`, casos de test con `test_ref` nativos).
7. **`workflow.py review --harness claude`** → ★ **preguntas agrupadas por tema** (una pregunta nativa por grupo). Respondes; Claude registra solo los IDs que reconociste.
8. **`workflow.py seal`** → genera el dossier paginado y los campos de `decision.json`. Aquí haces la captura `seal`.
9. ★ **Aprobación humana:** lees el dossier (`.claude/engineering/workflow/tasks/<id>/report.md`) y rellenas tú los campos de aprobación en `.claude/engineering/decision.json`. Claude nunca se autoaprueba.
10. **Ejecución:** `workflow.py run` (slices deterministas) o `start C1 / apply C1 / verify C1`… Cada tarea nativa se llama `GAICA C1: …` y se cierra al verificarse. Cada comando de test debe imprimir `GAICA_CASES {"passed": [...]}`.
11. **`workflow.py finish`** → puerta final independiente (`COMPLETE`). Haces la captura `complete`.
12. **Estado en cualquier momento:** `workflow.py status --summary` (filas del controlador, nada resumido por el modelo).

Greenfield vs rework: en greenfield las filas no citan ficheros y la base del argumento nunca es `OBSERVED_PROJECT`;
en rework (proyecto existente) cada fila cita un fichero real del proyecto, salvo las N/A basadas en requisitos.

---
# Anexo 2: el prompt para Claude (proceso E2E)

La tarea de GAICA-001, reconstruida del `plan.json` de tu ejecución anterior (`gaica-validation/runs/20261218T080727Z-complete-*`):
CLI Python `expense_summary.py` que lee un CSV (`categoria`, `importe_centimos`), valida filas, rechaza negativos y emite JSON.
Es **greenfield** (carpeta nueva). Si conservas el texto exacto del prompt original, úsalo; este es el equivalente.

```
Aplica GAICA en este proyecto, en modo estricto, de principio a fin. No te saltes ninguna fase del controlador
(.claude/engineering/workflow.py) y no te autoapruebes: la aprobación del informe sellado la hago yo.

Tarea (proyecto nuevo, carpeta vacía): una herramienta CLI en Python, solo biblioteca estándar, sin dependencias externas.
- Fichero expense_summary.py: lee un CSV con columnas "categoria" e "importe_centimos", valida cada fila,
  rechaza importes negativos y escribe por stdout un JSON con "total_centimos" (entero) y "categories"
  (diccionario ordenado alfabéticamente por categoría, cada una con su subtotal en céntimos).
- Debe salir con código distinto de cero y mensaje de error si la ruta del CSV falta o no se puede leer,
  si faltan columnas o si un importe no es entero.
- Tests con unittest en tests/, ejecutables con `python3 -m unittest`.

Proceso que espero:
1. Inicializa con init declarando el stack (Python) y la intención (small_feature), y pregúntame el modo con la herramienta nativa.
2. Investiga el discovery, valida con status y plan, completa el plan y los casos de test (cada comando de test debe imprimir GAICA_CASES).
3. Hazme las preguntas de revisión agrupadas por tema con la herramienta nativa. Nombra tus tareas "GAICA <hito>: ..." y ciérralas solo cuando el hito esté verificado.
4. Sella y espera mi aprobación. Después ejecuta los slices con el controlador y termina con finish.
5. Informa del estado solo con `workflow.py status --summary`; no resumas el estado por tu cuenta.
```

**Tus respuestas fijas** (para que sea comparable con GAICA-001): modo = `greenfield`; arquitectura = Layered / N-Tier (2 módulos:
`expenses.py` dominio, `expense_summary.py` CLI); scaffold = mínimo nativo, sin generadores; en cualquier otra pregunta elige la opción recomendada.

**Comprobación independiente al terminar** (no te fíes del resumen de Claude):
```bash
cd $P
printf 'categoria,importe_centimos\nb,200\na,100\nb,50\n' > /tmp/ok.csv
python3 expense_summary.py /tmp/ok.csv      # esperado: {"total_centimos": 350, "categories": {"a": 100, "b": 250}} (formato JSON equivalente)
printf 'categoria,importe_centimos\na,-1\n' > /tmp/neg.csv; python3 expense_summary.py /tmp/neg.csv; echo "exit=$?"   # esperado: exit != 0
python3 expense_summary.py /tmp/no-existe.csv; echo "exit=$?"                                                         # esperado: exit != 0
python3 -m unittest discover -s tests
```
