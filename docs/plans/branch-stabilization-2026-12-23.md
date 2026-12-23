# Plan de estabilización de ramas — 2026-12-23

> Análisis y plan **solo de lectura**: no se ha fusionado, borrado ni empujado nada a ramas existentes.
> Estado medido en vivo contra git/PRs/CI el 2026-12-23. `main` = `2f87291`.
> Rama de este documento: `claude/project-thread-v18sd0`. Marcado **[DECISIÓN VICTOR]** = necesita tu OK.

## 1. Resumen en una frase
Todo el trabajo de código vive en **una sola cadena** (`#29 → #30 → fix/gaica-plan-and-test-evidence`, 271 commits, 9 000 líneas). Solo choca con `main` en `HANDOFF.md`. El resto son documentos, ramas ya fusionadas (borrables) y 4 ramas históricas que hay que decidir.

## 2. Mapa gráfico

```mermaid
flowchart LR
  main["main 2f87291"]
  subgraph CODIGO["Cadena de código (una sola línea)"]
    p29["#29 feature/gdc-balanced-enforcement<br/>GDC (draft, conflicto HANDOFF)"]
    p30["#30 fix/gaica-testing-enforcement<br/>P0.1 evidencia de tests (draft, limpio)"]
    p42["#42 fix/gaica-plan-and-test-evidence<br/>dependencias del plan + evidencia distinta<br/>(base equivocada: 8dwnji)"]
    p29 --> p30 --> p42
  end
  p42 -.-> main
  p25["#25 fix/claude-project-root<br/>(launcher/raíz, conflicto trivial)"] -.-> main
  p36["#36 wmbyxb<br/>docs+diagramas (limpio, CI ok)"] --> main
  p43["#43 5x2n9t<br/>correcciones HANDOFF (CI casi ok)"] --> main
  obs["claude/unified-handoff<br/>solo HANDOFF obsoleto"]:::old
  h8["claude/project-thread-8dwnji<br/>base de #42, solo logs HANDOFF"]:::old
  classDef old fill:#eee,stroke:#999,color:#555
```

## 3. Tabla por rama (ramas con trabajo propio)

| Rama | PR | Propósito | Contenido único | CI (head) | Choque con main | Estado |
|---|---|---|---|---|---|---|
| `feature/gdc-balanced-enforcement` | #29 draft | GDC: despacho determinista acotado | 17 archivos, +2433 | verde | **HANDOFF.md** | Listo salvo conflicto; es la base de la cadena |
| `fix/gaica-testing-enforcement` | #30 draft (base=#29) | P0.1 evidencia real de tests | +5402/-201, 51 archivos (incluye #29) | verde | HANDOFF.md | Contenida en #42 |
| `fix/gaica-plan-and-test-evidence` | #42 (base=`8dwnji`, **mal**) | Plan completo + no reutilizar evidencia (#35, #40) | +295/-30 sobre #30; incluye #29 y #30 | verde | HANDOFF.md | **Cabeza de la cadena; la que hay que integrar** |
| `claude/unified-handoff` | — | HANDOFF unificado antiguo | mismo código que #42; solo difiere HANDOFF.md (−23 líneas) | — | HANDOFF.md | Obsoleta (main manda) |
| `claude/project-thread-8dwnji` | base de #42 | Historial HANDOFF de Claude | 267 commits, casi todo HANDOFF + código ya duplicado en #42 | — | HANDOFF.md | Obsoleta tras integrar #42 |
| `fix/claude-project-root` | #25 | Reconocer raíz instalada + lanzador | 4 archivos, +53/-9 | verde | `CLAUDE.integration.md` (trivial) | Independiente; rebase y fusionar |
| `claude/project-thread-wmbyxb` | #36 | Notas, diagramas, P3-P5 | 135 archivos solo docs | verde | ninguno | Fusionable ya |
| `claude/project-thread-5x2n9t` | #43 | Correcciones de HANDOFF | 1 archivo | 1 check en curso | ninguno | Fusionar al terminar CI |
| `docs/claude-knowledge-transfer` | — | Paquete KT (traspaso) | 24 archivos de docs | — | ninguno | **Conservar** (traspaso 12-23) |
| `docs/gaica-alternatives-v1-5` | — | Investigación v1.5 de ChatGPT (SVG) | 36 archivos | — | ninguno | Conservar; la escribe ChatGPT |
| `feature/gve-trusted-snapshot` | — | `trusted_snapshot.py` + tests | 8 archivos, parte antigua de main | — | HANDOFF.md | **[DECISIÓN VICTOR]** ¿rescatar o archivar? Nunca tuvo PR |
| `feature/gcr-sqlite-index` | — | Evidencia de prueba GCR | 38 archivos: sqlite, trazas 1 MB, `.hms-state` | — | ninguno | **No fusionar** (artefactos). Archivar con tag |
| `refactor/repository-architecture` | — | 2 commits de HANDOFF antiguos | 1 archivo | — | HANDOFF.md | Histórica: archivar |

## 4. Ramas ya integradas o vacías (candidatas a borrar, tras tu OK)
- **Contenidas en main (0 commits propios):** `design-systems`, `gaica-trial-efficiency`, `gde-atlas-parity`, `gde-case-use-examples`, `gde-flow-fidelity`, `gde-label-placement`, `gex-complete-cases`, `gex-contract-evidence`, `gex-step-activation`, `gex-technical-cases`, `guided-explorer`, `independent-evidence`, `independent-inventory`, `pages-verification`, `portable-collectors`, `ui-ux-atlas`, `verification-quality` (todas `feature/…`) y `fix/gaica-reliability-usability` (#27).
- **Fusionadas por squash (parches distintos pero contenido ya en main):** `feature/gcr-lite` (#22), `feature/claude-launcher` (#24, idéntico a main), `docs/gcr-proposal-svg` (#20). Verificado por diff de archivos: `claude-launcher` 0 diferencias; `gcr-lite` 9 de 33 y `gcr-proposal-svg` 3 de 22 difieren porque main las evolucionó después.
- Antes de borrar: crear tag `archive/<nombre>` en cada una (recuperable al instante).

## 5. Orden de integración recomendado
1. **#43** (HANDOFF, solo docs) cuando termine su check pendiente. Riesgo: ninguno.
2. **#36** (docs/diagramas, verde, sin choques). Riesgo: bajo (135 archivos, solo docs).
3. **Cadena de código.** Recomendada: integrar `fix/gaica-plan-and-test-evidence` a `main` (en un PR nuevo, o reorientando #42 a main) tras resolver **HANDOFF.md tomando la versión de main** (único archivo en conflicto, comprobado con `git merge-tree`). Cierra #29 y #30 como «incluidas» (sus commits ya están dentro). Riesgo: medio, cambio grande (+9 000); mitigación: CI exacto en el head de integración + `python -m unittest discover -s tests`. Alternativa más lenta: #29 → #30 → #42 uno a uno (3 resoluciones de HANDOFF). **[DECISIÓN VICTOR]**
4. **#25** (rebase sobre main; conflicto trivial en `CLAUDE.integration.md`: una línea en blanco). Riesgo: bajo. Hacerlo después de 3 para que sus tests corran sobre el estado final.
5. **Limpieza** (sección 4 y archivados) solo con tu aprobación, con tags previos.
6. HANDOFF de main: una entrada con rama/SHA de cada paso (reglas del proyecto).

## 6. Pasos concretos (no ejecutados)
1. `git fetch`; comprobar cabezas remotas y que ChatGPT no ha escrito (regla de una sola mano por rama).
2. Fusionar #43 y #36 (squash o merge, como prefieras).
3. Crear rama `integration/p0-gdc-testing-plan` desde `main`; `git merge origin/fix/gaica-plan-and-test-evidence`; resolver HANDOFF con `git checkout --ours HANDOFF.md`; ejecutar tests; abrir PR a `main`.
4. Con CI verde y tu OK: fusionar; cerrar #29/#30/#42 con comentario que enlaza el PR de integración.
5. Rebase de `fix/claude-project-root` sobre main; CI; fusionar #25.
6. Tags `archive/*` y borrado de ramas de la sección 4; archivar `unified-handoff`, `8dwnji`, `wmbyxb`, `5x2n9t` cuando sus PR estén fusionados.

## 7. Decisiones que necesita Victor
1. ¿Una sola integración (recomendada) o #29 → #30 → #42 por separado?
2. `feature/gve-trusted-snapshot`: ¿rescatar (rebase + PR) o archivar con tag?
3. ¿Borrar tras tag las ~21 ramas ya integradas y las históricas (`unified-handoff`, `refactor/repository-architecture`, `gcr-sqlite-index`)?
4. `docs/claude-knowledge-transfer`: ¿llevarla a main antes del traspaso del 23-12?

## 8. Comprobaciones hechas
- PRs, mergeability y CI: API de GitHub en vivo (head de cada PR).
- Conflictos: `git merge-tree --write-tree` de cada rama contra `main`.
- Ancestría: `git merge-base --is-ancestor` (#29 ⊂ #30 ⊂ #42 ⊂ unified-handoff). `unified-handoff` vs #42: solo HANDOFF.md.
- **Tests de la integración propuesta (simulada en local, sin push):** `main` 2f87291 + `fix/gaica-plan-and-test-evidence` (7a73d6f), HANDOFF.md de main: `python3 -m unittest discover -s tests` → **445 tests OK** (312 s). No sustituye al CI exacto del PR de integración.

---

# Anexo A — Plan por features (no solo por ramas)

Validado en vivo el 2026-12-23: `main` 2f87291; cabezas #29 `a85a341`, #30 `d725640`, #42 `7a73d6f`.
**Cómo leer «Verificado»:** ✅ = CI verde en el head exacto del PR **y** commits `test(...)` dedicados; la integración completa simulada pasa 445 tests en local. ⚠️ = hay código pero no he podido comprobar aceptación real en el arnés (los ensayos reales GAICA-001/P4/P5 viven en `gaica-validation` y en HANDOFF; aquí no los he reejecutado). ❌ = sin CI/tests en su rama.

## A.1 Features de la cadena de código (#29 → #30 → #42)

| # | Feature (capacidad concreta) | Entra por | Archivos principales | Verificado | Si no se integra, se pierde… |
|---|---|---|---|---|---|
| 1 | **GDC**: despacho determinista acotado (secuencias con allowlist, grafos DAG con joins/condiciones, ejecución paralela de nodos puros con plazo, checkpoints atómicos con bloqueos y recuperación, journal de reparaciones, bloqueo de repetición de operaciones inciertas) | #29 | `gdc.py`, `gdc_contracts.py`, `gdc_lock.py`, `workflow_repair_journal.py`, `tests/test_gdc*.py` | ✅ CI verde; ⚠️ sin aceptación en arnés real fuera del smoke GAICA-001 | Todo el enforcement transversal de herramientas (#28) |
| 2 | Hooks: acepta el envoltorio de parche nativo de Codex sin debilitar el alcance | #29 | `hooks.py` | ✅ | Compatibilidad Codex |
| 3 | GCR obligatorio opt-in por capacidad (sin debilitar modo estricto) | #29 | `gcr.py`, `gdc.py` | ✅ | Enrutado de contexto forzado |
| 4 | `status --summary` determinista (proyección compacta del estado) + `--text` en lenguaje claro + aviso por hook | #29 (summary), #30 (`--text`) | `workflow_summary.py` | ✅ | Estado sin que el modelo lo resuma |
| 5 | **Enforcement de tests (P0.1)**: evidencia de ejecución real, adaptador unittest, `add-test-check` sin editar `policy.json` | #30 | `verification_quality.py`, `templates/python_unittest_adapter.py`, `testing-enforcement.md`, `tests/test_verification_quality.py` | ✅ | Objetivo P0.1 de Victor |
| 6 | Evidencia de test **distinta** por cambio (no reutilizar), plan con dependencias completas (#35, #40) | #42 (+`ad55c7f` en #30) | `workflow_plan_lines.py`, `workflow_draft.py`, `tests/test_plan_and_evidence.py` (176 líneas) | ✅ CI verde en #42 | Bug reconocido; **solo está en #42 y en `unified-handoff` (en `8dwnji` faltan `ad55c7f` y `59cafab`)** |
| 7 | Clasificación greenfield/rework + `confirm-mode` humano obligatorio antes de `plan`; init exige stack en greenfield (P0.2–P0.4) | #30 | `workflow.py`, `workflow_catalog.py` | ✅ | P0 completo |
| 8 | Eficiencia de discovery/plan: catálogo condicionado por intención, decisiones duplicadas plegadas, preguntas agrupadas, facets que descartan opciones, autonomía adaptativa, `fill` de una línea por fila, medidor de complejidad | #30 | `workflow_facets.py`, `workflow_fill.py`, `workflow_complexity.py`, `workflow_questions.py` | ✅ | P1 (eficiencia) |
| 9 | **Aprobación humana de un clic** (`workflow.py approve`), textos y preguntas en lenguaje llano, reglas de lenguaje | #30 | `workflow_approval.py`, `workflow_messages.py` | ✅ | Requisito explícito de usabilidad de Victor |
| 10 | **Recuperación**: puntos de restauración con snapshots git, `doctor`, `amend` de plan sellado, vuelta atrás (reopen/back) con confirmación humana, clasificación de todos los bloqueos | #30 | `workflow_recover.py` (411 líneas), `tests` en `test_workflow.py` | ✅ ⚠️ Victor pidió cobertura de *todos* los bloqueos: no la he re-auditado | Modo Recovery (prioridad alta de Victor) |
| 11 | Salidas cortas al LLM: `init` por referencia, bloques que devuelven valor esperado + comando exacto, `help <cmd>`, `next_command`, DON'Ts por fase con ejecutores declarados (#33, #34, #37) | #30 | `workflow_help.py`, `workflow_hints.py`, `workflow_rules.py` | ✅ | Reducción de vueltas del LLM |
| 12 | Plan card en lenguaje llano; controlador ordena pasos por dependencias y deriva campos vacíos (#35, #38) | #30 | `plan_order.py`, `plan_derive.py` | ✅ | Plan legible y sin errores de orden |
| 13 | `init` crea git si falta + rollback real de archivos | #30 | `workflow_recover.py` | ✅ | Sin deshacer real |
| 14 | **JSON por referencia** (almacén por contenido, solo el contrato sellado se guarda entero, gobernanza por hash, salida `doctor` para referencias rotas) (#40) | #42 | `workflow_store.py`, `workflow_reference.py` | ✅ CI #42 | Reducción de duplicación #40 |
| 15 | Medición: `phase_log` UTC y contadores de omisión de GCR (P3.11, P3.13) | #30 | `workflow.py`, `gcr_observability.py` | ✅ | Métricas de proceso |
| 16 | Reconciliación de tareas nativas con hitos verificados (P2.9) | #30 | `workflow.py` | ✅ | Progreso visible fiable |
| 17 | Sello de versión: commit del instalador en `status` | #30 | `install.py` | ✅ | Saber qué versión corre |
| 18 | Skill `gaica-telemetry-upload` (solo Victor, no se instala) | #30 | `.claude/skills/gaica-telemetry-upload/` | ⚠️ herramienta local | Subida de telemetría de prueba |

## A.2 Features fuera de la cadena

| Feature | Rama / PR | Verificado | Solapes | Si no se integra |
|---|---|---|---|---|
| Lanzador reconoce la raíz del proyecto instalado (`BOOTSTRAP_CONTEXT`, valida `workflow.py` y `policy.json`) | `fix/claude-project-root` #25 | ✅ CI + `test_launcher_claude.py` | Toca `CLAUDE.integration.md` igual que #29/#30 (único conflicto, trivial) | El agente puede proponer otra raíz o reinstalar en proyectos greenfield |
| Notas de trabajo, diagramas v1–v4 y simulaciones reales (8ce3b9a, 764d954) | `…wmbyxb` #36 | ✅ solo docs, CI verde | Ninguno con código; los diagramas v4 de #40 también están en #42 (`f32ed23`) → posible duplicado de SVG | Evidencia visual y notas P3–P5 |
| Paquete de traspaso KT (24 documentos) | `docs/claude-knowledge-transfer` | ❌ sin PR ni CI | Ninguno con la cadena | Base del traspaso inverso del 23-12 |
| Investigación de alternativas v1.5 (36 SVG) | `docs/gaica-alternatives-v1-5` | ❌ sin PR ni CI | HANDOFF.md (solo informativo) | Referencia de ChatGPT ya citada desde main |
| Captura de instantánea protegida (`trusted_snapshot.py`, exportar contrato desde artefacto revisado) | `feature/gve-trusted-snapshot` | ❌ sin PR; base antigua | **Conflicto real con la cadena en el workflow CI** (`portable-architecture-tools.yml`) además de HANDOFF; toca `acceptance_contract.py` | Función de evidencia independiente: nunca se integró |
| Evidencia de ensayo GCR (sqlite, trazas) | `feature/gcr-sqlite-index` | ❌ artefactos, no producto | Ninguno | Nada de producto: solo evidencia |
| Corrección de HANDOFF | #43 | ✅ (1 check en curso al revisar) | — | Coherencia del handoff |

## A.3 Solapes y duplicados detectados
1. **#29 ⊂ #30 ⊂ #42** (ancestría comprobada): mismos commits en tres PR; integrar la cabeza basta.
2. **`claude/unified-handoff` ≡ #42** salvo HANDOFF.md. **`8dwnji`** (la «línea Claude» y base de #42) contiene todo el código de #42 **salvo 2 commits**: `ad55c7f` (dependencias del plan) y `59cafab` (evidencia de test distinta, #35/#40); #42 = `8dwnji` + esos 2 commits. Corrección de una versión anterior de este anexo: las features 6 y 14 de A.1 están ya en `8dwnji` en su mayor parte; solo faltan los dos commits citados.
3. **`CLAUDE.integration.md`** lo tocan #29/#30 y #25: se arregla al rebasar #25.
4. **`.github/workflows/portable-architecture-tools.yml`** lo tocan #29 y `gve-trusted-snapshot`: conflicto real si se rescata la rama gve → requiere trabajo, no solo rebase.
5. Diagramas v4: duplicados potenciales entre #36 y #42.

## A.4 Qué se pierde si cada rama NO se integra (resumen)
- **Cadena #42:** se pierde casi todo el trabajo de ingeniería de las últimas semanas (features 1–18). Es la única que no es opcional.
- **#25:** se pierde el arreglo de raíz (riesgo funcional bajo/medio).
- **#36, KT, alternativas v1.5:** se pierde documentación y evidencia, no funcionalidad.
- **gve-trusted-snapshot:** se pierde una función entera aún no revisada (decisión de Victor).
- **gcr-sqlite-index, unified-handoff, 8dwnji, refactor/repository-architecture:** nada que no esté ya en main o en #42 (tras archivar con tag).

## A.5 Huecos que el plan no resuelve (honestidad)
- No he reejecutado los ensayos reales en un arnés; «verificado» = CI + tests, no aceptación de Victor.
- La cobertura de «todos los bloqueos tienen salida `doctor`» pedida por Victor el 19-12 no la he auditado aquí; recomiendo comprobarla en el PR de integración.
- Cada feature de la tabla A.1 está atribuida por mensajes de commit y archivos; si Victor quiere trazabilidad exacta feature→commit, hay que generarla por script en el PR de integración.
